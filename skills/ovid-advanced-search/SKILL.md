---
name: ovid-advanced-search
description: Build and run Ovid Advanced Search command-line syntax with fields, authors, journals, DOI/PMID, publication years, Boolean sets, proximity, and database limits.
argument-hint: "[terms and filters, or literal Ovid syntax]"
---

# Ovid Advanced Search

Use this skill for precise Ovid searches.

## Ovid Syntax Reference

Common patterns:

| User intent | Ovid syntax |
|-------------|-------------|
| Keyword/default fields | `(term).mp.` |
| Title | `(term).ti.` |
| Abstract | `(term).ab.` |
| Title or abstract | `(term).ti,ab.` |
| Title/abstract/keyword text | `(term).ti,ab,kf.` |
| Author | `surname initial.au.` |
| Journal/source | `journal.so.` |
| DOI | `"10.xxxx/xxxxx".do.` |
| PMID or unique ID | `"12345678".ui.` |
| Proximity | `(term1 adj3 term2).ti,ab.` |
| Exploded subject heading | `exp subject heading/` |
| Focused subject heading | `*subject heading/` |
| Combine sets | `1 or 2`, `3 and 4`, `5 not 6` |
| Year limit after set N | `..l/N yr=2020-2024` |
| Switch database | `..c/<dbshortcode>` or `use <dbshortcode>` |

## Step 1: Parse User Input

If `$ARGUMENTS` already looks like Ovid syntax, submit it literally.

Otherwise map filters:

- `title:` -> `.ti.`
- `abstract:` -> `.ab.`
- `topic:` / `keyword:` -> `.mp.`
- `tiab:` -> `.ti,ab.`
- `tak:` -> `.ti,ab,kf.`
- `author:` -> `.au.`
- `journal:` / `source:` -> `.so.`
- `doi:` -> `.do.`
- `pmid:` / `ui:` -> `.ui.`
- `year:` -> a second command `..l/{latestSet} yr=...`
- `limit:` -> a second command `limit {latestSet} to ...`

For unlabelled text, use `.mp.`.

## Step 2: Build Commands

Examples:

User:

```text
title: sepsis author: Singer year: 2020-2025
```

Submit:

```text
(sepsis).ti. and Singer.au.
```

Then find the latest search set number and submit:

```text
..l/{latestSet} yr=2020-2025
```

User:

```text
(sepsis adj3 shock).ti,ab. and randomized controlled trial.pt.
```

Submit unchanged.

## Step 3: Submit One Command

Use the same command-line submit logic as `ovid-search`.

Important: if a command starts with `..` or is a set combination, do not wrap it in `.mp.`.

## Step 4: Apply Year or Limit Commands

After the first command posts, extract latest set number:

```javascript
() => {
  const text = document.body?.innerText || '';
  const setNumbers = [...text.matchAll(/(?:^|\n|\s)(\d+)\.?\s+[^\\n]*(?:results|records|retrieved|retrieve|found)/gi)]
    .map(m => Number(m[1]))
    .filter(n => Number.isFinite(n));
  return { latestSet: setNumbers.length ? Math.max(...setNumbers) : null, sample: text.replace(/\s+/g, ' ').slice(0, 1000) };
}
```

If a `year:` filter was requested and `latestSet` is found, submit:

```text
..l/{latestSet} yr={YEAR_OR_RANGE}
```

If a `limit:` was requested, submit:

```text
limit {latestSet} to {LIMIT}
```

Then parse results.

## Step 5: Return Search History and Records

Call `ovid-parse-results` and include the final command(s) submitted.

## Notes

- Preserve explicit Boolean parentheses from the user.
- Quote numeric field searches when needed, for example `"2024".yr.`.
- Mapping screens are expected for subject-heading searches. Present choices instead of silently selecting.
- For systematic reviews, prefer building one line per concept, then combine sets.
