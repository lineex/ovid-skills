#!/usr/bin/env python3
"""Push Ovid citation data to Zotero through the local Connector API.

Supported inputs:
  --ris-file PATH
  --ris-data TEXT
  --json PATH
  --list

The script is intentionally provider-neutral enough for Ovid exports. JSON may be
a single record, a list of records, or {"items": [...]} in Zotero item format.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

ZOTERO_API = "http://127.0.0.1:23119/connector"
TIMEOUT = 20


def request(endpoint: str, data: Any | None = None, timeout: int = TIMEOUT) -> tuple[int, Any | None]:
    body = json.dumps(data or {}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{ZOTERO_API}/{endpoint}",
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-Zotero-Connector-API-Version": "3",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            text = resp.read().decode("utf-8", errors="replace")
            return resp.status, json.loads(text) if text else None
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8", errors="replace")
        try:
            return exc.code, json.loads(text) if text else {"error": text}
        except json.JSONDecodeError:
            return exc.code, {"error": text}
    except urllib.error.URLError:
        return 0, None
    except TimeoutError:
        return -1, {"error": f"Timed out after {timeout}s"}


def session_id(content: str) -> str:
    return hashlib.md5(content.encode("utf-8", errors="surrogateescape")).hexdigest()[:12]


def selected_collection() -> dict[str, Any] | None:
    status, data = request("getSelectedCollection")
    return data if status == 200 and isinstance(data, dict) else None


def push_ris(ris: str) -> dict[str, Any]:
    if not ris.strip():
        return {"success": False, "message": "Empty RIS input."}

    sid = session_id(ris.strip())
    url = f"{ZOTERO_API}/import?session={sid}"
    payload = json.dumps(ris).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            text = resp.read().decode("utf-8", errors="replace")
            return {"success": True, "message": f"Saved to Zotero (session {sid}). {text}"}
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8", errors="replace")
        if exc.code == 409:
            return {"success": True, "message": f"Already saved in this Zotero session ({sid})."}
        return {"success": False, "message": f"HTTP {exc.code}: {text}"}
    except urllib.error.URLError as exc:
        return {"success": False, "message": f"Cannot connect to Zotero. Is Zotero running? {exc.reason}"}
    except TimeoutError:
        return {"success": False, "message": f"Timed out after {TIMEOUT}s."}


def as_list(value: Any) -> list[Any]:
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        return [x.strip() for x in value.split(";") if x.strip()] or [value]
    return [value]


def creators(authors: Any) -> list[dict[str, str]]:
    people = []
    for author in as_list(authors):
        if isinstance(author, dict):
            name = author.get("name") or " ".join(
                p for p in [author.get("firstName"), author.get("lastName")] if p
            )
        else:
            name = str(author)
        if name.strip():
            people.append({"creatorType": "author", "name": name.strip()})
    return people


def zotero_item(record: dict[str, Any]) -> dict[str, Any]:
    if record.get("itemType"):
        return record

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    tags = []
    for key in ("keywords", "subjectHeadings"):
        for tag in as_list(record.get(key)):
            if isinstance(tag, str) and tag.strip():
                tags.append({"tag": tag.strip(), "type": 1})

    extra_lines = []
    for key, label in [
        ("pmidOrUi", "PMID/UI"),
        ("accessionNumber", "Ovid Accession"),
        ("database", "Ovid Database"),
        ("publicationType", "Publication Type"),
    ]:
        if record.get(key):
            extra_lines.append(f"{label}: {record[key]}")

    return {
        "itemType": "journalArticle",
        "title": record.get("title", ""),
        "creators": creators(record.get("authors")),
        "publicationTitle": record.get("journal") or record.get("source", ""),
        "date": str(record.get("year") or record.get("date") or ""),
        "volume": str(record.get("volume") or ""),
        "issue": str(record.get("issue") or ""),
        "pages": str(record.get("pages") or ""),
        "DOI": record.get("doi", ""),
        "url": record.get("url", ""),
        "abstractNote": record.get("abstract", ""),
        "libraryCatalog": "Ovid",
        "accessDate": now,
        "tags": tags,
        "extra": "\n".join(extra_lines),
    }


def save_items(items: list[dict[str, Any]], uri: str = "") -> tuple[int, str]:
    if not items:
        return 1, "No items to save."

    key = "|".join(sorted(item.get("title", "") for item in items)) or json.dumps(items, sort_keys=True)
    sid = session_id(key)
    for i, item in enumerate(items):
        item.setdefault("id", f"ovid_{sid}_{i}")

    status, data = request("saveItems", {"sessionID": sid, "uri": uri, "items": items})
    if status == 201:
        return 0, f"Saved {len(items)} item(s) to Zotero (session {sid})."
    if status == 409:
        return 0, f"Already saved in this Zotero session ({sid}); no duplicates added."
    if status == 0:
        return 2, "Zotero is not running or refused the connection."
    if status == -1:
        return 3, "Zotero request timed out."
    return 4, f"Zotero save failed with HTTP {status}: {data}"


def load_json(path: str) -> list[dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, list):
        records = data
    elif isinstance(data, dict) and isinstance(data.get("items"), list):
        return data["items"]
    elif isinstance(data, dict) and isinstance(data.get("records"), list):
        records = data["records"]
    elif isinstance(data, dict):
        records = [data]
    else:
        records = []
    return [zotero_item(r) for r in records if isinstance(r, dict)]


def main() -> int:
    parser = argparse.ArgumentParser(description="Push Ovid citation data to Zotero")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--ris-file")
    group.add_argument("--ris-data")
    group.add_argument("--json")
    group.add_argument("--list", action="store_true")
    args = parser.parse_args()

    ping_status, _ = request("ping")
    if ping_status == 0:
        print("Error: Zotero desktop is not running.")
        return 1

    if args.list:
        collection = selected_collection()
        if not collection:
            print("No selected collection reported by Zotero.")
            return 0
        print(f"Current collection: {collection.get('name', '?')} ({collection.get('id', '?')})")
        for target in collection.get("targets", []):
            indent = "  " * int(target.get("level", 0))
            print(f"{indent}- {target.get('name', '?')} ({target.get('id', '?')})")
        return 0

    if args.ris_file:
        with open(args.ris_file, "r", encoding="utf-8") as handle:
            result = push_ris(handle.read())
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["success"] else 1

    if args.ris_data:
        result = push_ris(args.ris_data)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["success"] else 1

    items = load_json(args.json)
    code, message = save_items(items, uri=items[0].get("url", "") if items else "")
    print(message)
    for item in items:
        print(f"- {item.get('title', '?')}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
