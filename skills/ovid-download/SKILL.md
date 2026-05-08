---
name: ovid-download
description: Open or download accessible Ovid PDF/full-text content from the active authenticated browser session.
argument-hint: "[result rank, current, DOI, PMID/UI, or title]"
---

# Ovid Full Text and PDF Download

Use this skill only for content available to the user's active Ovid/institutional session. Do not bypass access controls.

## Step 1: Open Record

If `$ARGUMENTS` is not `current`, use `ovid-record-detail` to open the requested result or identifier.

## Step 2: Extract Full-Text Links

Run:

```javascript
() => {
  const clean = s => String(s || '').replace(/\s+/g, ' ').trim();
  const links = [...document.querySelectorAll('a, button')]
    .map((el, index) => ({
      index,
      text: clean(el.innerText || el.textContent || el.value || el.getAttribute('aria-label') || el.title || ''),
      href: el.href || el.getAttribute('data-href') || '',
      id: el.id || '',
      name: el.getAttribute('name') || '',
      tag: el.tagName.toLowerCase()
    }))
    .filter(x => x.text || x.href);

  const candidates = links.filter(x =>
    /pdf|full text|html full text|ovid full text|find it|article as pdf|download/i.test(x.text + ' ' + x.href)
  );

  return {
    url: location.href,
    title: document.title,
    candidates,
    allLinks: links.slice(0, 100),
    sampleText: clean(document.body?.innerText || '').slice(0, 1200)
  };
}
```

## Step 3: Open Preferred Link

Prefer in this order:

1. PDF
2. Article as PDF
3. Ovid Full Text / HTML Full Text
4. Link resolver / Find It

Run:

```javascript
async (preferred = 'pdf') => {
  const visible = el => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden';
  };
  const textOf = el => (el.innerText || el.textContent || el.value || el.getAttribute('aria-label') || el.title || '').replace(/\s+/g, ' ').trim();
  const controls = [...document.querySelectorAll('a, button, input[type="button"], input[type="submit"]')].filter(visible);

  const pdf = controls.find(el => /pdf|article as pdf|download pdf/i.test(textOf(el) + ' ' + (el.href || '')));
  const html = controls.find(el => /html full text|ovid full text|full text/i.test(textOf(el)));
  const resolver = controls.find(el => /find it|link resolver|get full text|request full text/i.test(textOf(el)));
  const target = pdf || html || resolver;
  if (!target) return { success: false, error: 'No accessible PDF or full-text control was found on this Ovid record.' };

  const before = location.href;
  target.click();
  for (let i = 0; i < 20; i++) {
    await new Promise(r => setTimeout(r, 500));
    if (location.href !== before || /pdf|full text|download|save/i.test(document.body?.innerText || '')) break;
  }
  return { success: true, clicked: textOf(target), before, after: location.href, title: document.title };
}
```

If a PDF opens in the browser, the user can save it from Chrome. If the browser downloads it automatically, it goes to Chrome's configured Downloads folder.

## Step 4: Report Access State

- If Ovid says no full text is available, report that the current session lacks full text for the record.
- If a link resolver opens, tell the user which resolver page opened and whether additional institutional login is needed.
- If a PDF was opened, provide the opened URL and record title.

## Notes

- DevTools MCP does not always control Chrome's download destination.
- Some Ovid records link to publisher pages rather than hosting PDFs directly.
- Never automate around authentication or entitlement checks.
