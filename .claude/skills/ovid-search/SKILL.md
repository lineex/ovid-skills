---
name: ovid-search
description: Search Ovid using the active browser session and Ovid Advanced Search command line. Use for basic keyword searches on selected Ovid database(s).
argument-hint: "[search terms]"
---

# Ovid Basic Search

Run a keyword search in Ovid through Chrome DevTools MCP.

## Before Searching

Use `ovid-login` if no active Ovid session has been checked. If Ovid asks for a database/resource, use `ovid-database-select` first.

## Search Semantics

For a simple query, search the Ovid default multi-purpose fields:

```text
({QUERY}).mp.
```

If the user typed explicit Ovid syntax such as `.ti.`, `.ab.`, `.mp.`, `adj3`, `exp`, `..l/`, or `1 or 2`, submit it unchanged.

## Step 1: Submit the Search

Use `evaluate_script`. Do not use `wait_for`.

```javascript
async (query) => {
  const raw = String(query || '').trim();
  if (!raw) return { error: 'Empty Ovid search query.' };

  const looksLikeOvidSyntax = /(\.[a-z]{2,4}\.|\.mp\.|adj\d*|^\d+\s+(and|or|not)\s+\d+|^\.\.|^exp\s+|\/$)/i.test(raw);
  const command = looksLikeOvidSyntax ? raw : `(${raw}).mp.`;

  function visible(el) {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
  }

  const inputs = [...document.querySelectorAll('textarea, input[type="text"], input:not([type])')]
    .filter(visible);

  const searchBox = inputs.find(el => {
    const meta = [el.name, el.id, el.placeholder, el.getAttribute('aria-label'), el.title].join(' ');
    return /(search|keyword|command|term|find|query)/i.test(meta);
  }) || inputs[0];

  if (!searchBox) {
    return { error: 'Could not find the Ovid search command line. Run /ovid-login or open Advanced Search.' };
  }

  searchBox.focus();
  searchBox.value = command;
  searchBox.dispatchEvent(new Event('input', { bubbles: true }));
  searchBox.dispatchEvent(new Event('change', { bubbles: true }));

  const mapCheckbox = [...document.querySelectorAll('input[type="checkbox"]')]
    .find(el => {
      const parent = el.closest('label, tr, div, li');
      const text = [el.name, el.id, parent?.innerText || ''].join(' ');
      return /map.*subject|subject.*heading/i.test(text);
    });

  // For explicit .mp. command-line searches, mapping can interrupt extraction.
  if (mapCheckbox && mapCheckbox.checked && /\.mp\./i.test(command)) {
    mapCheckbox.click();
  }

  const buttons = [...document.querySelectorAll('button, input[type="submit"], input[type="button"], a')]
    .filter(visible);
  const searchButton = buttons.find(el => {
    const text = (el.innerText || el.value || el.getAttribute('aria-label') || el.title || '').trim();
    return /^search$/i.test(text) || /run search|perform search|submit search/i.test(text);
  }) || buttons.find(el => /search/i.test(el.innerText || el.value || el.getAttribute('aria-label') || ''));

  if (!searchButton) return { error: 'Could not find the Ovid Search button.', command };
  searchButton.click();

  for (let i = 0; i < 30; i++) {
    await new Promise(r => setTimeout(r, 500));
    const text = document.body?.innerText || '';
    if (/search history|results|records|mapping display|subject heading|no results|error/i.test(text)) break;
  }

  return { submitted: true, command, url: location.href, title: document.title };
}
```

Pass `$ARGUMENTS` as `query`.

## Step 2: Handle Mapping

If Ovid opens a Mapping Display:

1. Extract the suggested subject headings and counts.
2. Present them to the user.
3. Ask whether to select/explode/focus terms.

Do not silently pick a mapping unless the user requested automatic mapping.

## Step 3: Parse Results

Call `ovid-parse-results` immediately after the search submission.

## Output Format

Show:

```text
Searched Ovid: {command}

Found {totalResults} records.

1. {title}
   Authors: {authors}
   Source: {source}
   Year: {year}
   DOI: {doi} | PMID/UI: {pmidOrUi}
   Ovid ID: {ovidId}
```

## Notes

- Ovid is session-driven. Prefer command-line form submission over direct URL construction.
- Keep result extraction compact; do not return full snapshots.
- If authentication or resource selection appears, return to `ovid-login` / `ovid-database-select`.
