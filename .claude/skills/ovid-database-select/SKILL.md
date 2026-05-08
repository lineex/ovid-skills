---
name: ovid-database-select
description: Select Ovid databases/resources such as MEDLINE, Embase, PsycINFO, Journals@Ovid, books, or institutional resource groups.
argument-hint: "[database/resource names or Ovid short codes]"
---

# Ovid Database Selection

Use this skill when Ovid is on a resource/database selection page or when the user asks to switch databases.

## Inputs

`$ARGUMENTS` may include database names, resource labels, or Ovid short codes:

- `MEDLINE`
- `Embase`
- `PsycINFO`
- `Journals@Ovid`
- `EBMR`
- `use medl`
- `..c/psyc`

## Step 1: Detect Available Resources

Run `evaluate_script`:

```javascript
() => {
  const rows = [...document.querySelectorAll('tr, li, div, label')]
    .map((el, index) => {
      const text = (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim();
      const checkbox = el.querySelector?.('input[type="checkbox"], input[type="radio"]');
      if (!text || text.length < 3 || text.length > 300) return null;
      if (!checkbox && !/medline|embase|psyc|ovid|database|journal|resource/i.test(text)) return null;
      return {
        index,
        text,
        inputName: checkbox?.name || '',
        inputId: checkbox?.id || '',
        checked: !!checkbox?.checked
      };
    })
    .filter(Boolean);

  const buttons = [...document.querySelectorAll('button, input[type="submit"], input[type="button"], a')]
    .map((el, index) => ({
      index,
      text: (el.innerText || el.value || el.getAttribute('aria-label') || el.title || '').replace(/\s+/g, ' ').trim(),
      id: el.id || '',
      name: el.getAttribute('name') || ''
    }))
    .filter(b => b.text);

  return { url: location.href, title: document.title, resources: rows.slice(0, 120), buttons: buttons.slice(0, 80) };
}
```

Present the available resources if the user did not specify which to choose.

## Step 2: Select Matching Resources

When database names were supplied, run:

```javascript
(wanted) => {
  const terms = wanted.map(s => String(s).toLowerCase()).filter(Boolean);
  const matches = [];

  function labelText(input) {
    const labels = [];
    if (input.id) {
      const explicit = document.querySelector(`label[for="${CSS.escape(input.id)}"]`);
      if (explicit) labels.push(explicit.innerText || explicit.textContent || '');
    }
    const parent = input.closest('label, tr, li, div');
    if (parent) labels.push(parent.innerText || parent.textContent || '');
    return labels.join(' ').replace(/\s+/g, ' ').trim();
  }

  const inputs = [...document.querySelectorAll('input[type="checkbox"], input[type="radio"]')];
  for (const input of inputs) {
    const text = labelText(input).toLowerCase();
    if (!text) continue;
    if (terms.some(t => text.includes(t))) {
      if (!input.checked) input.click();
      matches.push({ text: labelText(input), id: input.id || '', name: input.name || '' });
    }
  }

  const controls = [...document.querySelectorAll('button, input[type="submit"], input[type="button"], a')];
  const continueControl = controls.find(el => {
    const t = (el.innerText || el.value || el.getAttribute('aria-label') || el.title || '').trim();
    return /(continue|open selected|start searching|run search|search|select|ok|submit)/i.test(t);
  });
  if (continueControl) continueControl.click();

  return { selected: matches, clickedContinue: !!continueControl };
}
```

Pass `$ARGUMENTS` parsed into an array of requested resource terms.

## Step 3: Switch by Command Line When Already in Search

If Ovid is already on the Advanced Search page and the user supplied an Ovid short code, use documented Ovid commands in the command line:

```text
..c/<dbshortcode>
```

or

```text
use <dbshortcode>
```

Then parse the page state again.

## Step 4: Confirm

After selection or switching, run the `ovid-login` page-state probe. Proceed only if state is `search`, `results`, or `record`.

## Notes

- Ovid database names and short codes vary by institutional subscription.
- If multiple similarly named resources appear, present the choices and ask the user to choose.
- Do not deselect existing databases unless the user explicitly asked to change the database set.
