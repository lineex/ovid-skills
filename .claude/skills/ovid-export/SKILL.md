---
name: ovid-export
description: Export Ovid citations as RIS, BibTeX, text, or structured JSON, and optionally push records to Zotero through the local Connector API.
argument-hint: "selected | all | rank:1,2,3 | format:ris|bibtex|text|zotero"
---

# Ovid Citation Export

Export records from the active Ovid session. Ovid export controls are session and subscription dependent, so the skill uses browser interaction plus fallback structured metadata.

## Supported Formats

- `ris`
- `bibtex`
- `text`
- `json`
- `zotero`

Default: `ris`.

## Step 1: Determine Selection

Arguments:

- `selected`: use records already selected in Ovid
- `all`: use all records on the current page or Ovid export manager selection
- `rank:1,2,3`: select visible result ranks
- `current`: export current record page metadata

If no selection is given, use `selected` if any records are checked; otherwise use `current` on a record page or rank 1 on a results page.

## Step 2: Select Records by Rank

For `rank:` arguments, run:

```javascript
(rankCsv) => {
  const wanted = new Set(String(rankCsv || '').match(/\d+/g) || []);
  const rows = [...document.querySelectorAll('.result-row, .titles-record, .citation, .record, li, tr')]
    .filter(el => {
      const text = (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim();
      return text.length > 80 && /abstract|source|journal|author|doi|full text|records?/i.test(text);
    });

  const selected = [];
  rows.forEach((row, i) => {
    const rank = String(i + 1);
    if (!wanted.has(rank)) return;
    const cb = row.querySelector('input[type="checkbox"]');
    if (cb && !cb.checked) cb.click();
    selected.push({ rank, text: (row.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 200), checkbox: !!cb });
  });

  return { selected };
}
```

## Step 3: Use Ovid Export Manager When Available

Run:

```javascript
async (format) => {
  const fmt = String(format || 'ris').toLowerCase();
  const visible = el => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden';
  };
  const textOf = el => (el.innerText || el.value || el.getAttribute('aria-label') || el.title || '').replace(/\s+/g, ' ').trim();

  const controls = [...document.querySelectorAll('a, button, input[type="button"], input[type="submit"]')].filter(visible);
  const exportButton = controls.find(el => /export|citation manager|results manager|save/i.test(textOf(el)));
  if (!exportButton) return { success: false, error: 'No visible Ovid export control was found.' };
  exportButton.click();

  for (let i = 0; i < 20; i++) {
    await new Promise(r => setTimeout(r, 300));
    if (/export|citation|ris|bibtex|fields|manager/i.test(document.body?.innerText || '')) break;
  }

  const selectors = [...document.querySelectorAll('select, input[type="radio"], input[type="checkbox"]')].filter(visible);
  const formatRe = {
    ris: /ris|reference manager|endnote|citation manager/i,
    bibtex: /bibtex|bib te?x/i,
    text: /text|txt|plain/i,
    json: /text|txt|plain/i
  }[fmt] || /ris|reference manager/i;

  for (const el of selectors) {
    if (el.tagName.toLowerCase() === 'select') {
      const option = [...el.options].find(o => formatRe.test(o.textContent || o.value || ''));
      if (option) {
        el.value = option.value;
        el.dispatchEvent(new Event('change', { bubbles: true }));
      }
    } else {
      const parent = el.closest('label, tr, div, li');
      const text = [el.name, el.id, parent?.innerText || ''].join(' ');
      if (formatRe.test(text) && !el.checked) el.click();
    }
  }

  const fieldsRe = /complete reference|citation.*abstract|abstract|all fields|full record/i;
  for (const el of selectors) {
    const parent = el.closest('label, tr, div, li');
    const text = [el.name, el.id, parent?.innerText || ''].join(' ');
    if (fieldsRe.test(text) && !el.checked && el.type !== 'radio') el.click();
  }

  const submit = [...document.querySelectorAll('a, button, input[type="button"], input[type="submit"]')]
    .filter(visible)
    .find(el => /export|download|save|continue|submit|create file/i.test(textOf(el)));
  if (!submit) return { success: false, error: 'Export dialog opened, but no submit/download control was found.' };
  submit.click();

  return { success: true, format: fmt, clicked: textOf(submit), url: location.href, title: document.title };
}
```

Browser downloads normally go to the browser's configured Downloads folder.

## Step 4: Zotero Push

If the user requests `format:zotero`:

1. Prefer Ovid's RIS export if a downloaded RIS file is available.
2. Otherwise run `ovid-record-detail` on selected/current records and save structured metadata as JSON.
3. Run:

```bash
python {SKILL_DIR}/scripts/push_to_zotero.py --json "{JSON_FILE_PATH}"
```

or:

```bash
python {SKILL_DIR}/scripts/push_to_zotero.py --ris-file "{RIS_FILE_PATH}"
```

Zotero desktop must be running.

## Step 5: Fallback Structured Export

If Ovid's export manager is unavailable, extract visible record metadata via `ovid-parse-results` or `ovid-record-detail` and return JSON. For Zotero, pass that JSON to `scripts/push_to_zotero.py`.

## Notes

- Export rights depend on the user's Ovid subscription and active session.
- Do not bypass institutional limits.
- Ovid export dialogs differ across products; use a fresh `take_snapshot` if the generic script cannot find the controls.
