---
name: ovid-navigate-pages
description: Navigate Ovid result pages, change results-per-page, change sort order, or switch display format.
argument-hint: "next | prev | page:N | show:50 | sort:date | view:abstract"
---

# Ovid Result Navigation

Use this skill on an Ovid results page.

## Supported Arguments

- `next`
- `prev` or `previous`
- `page:N`
- `show:10`, `show:25`, `show:50`, `show:100`
- `sort:date`, `sort:relevance`, `sort:author`, `sort:title`, `sort:journal`
- `view:citation`, `view:abstract`, `view:complete`

## Step 1: Perform Navigation

Run `evaluate_script`:

```javascript
async (action) => {
  const arg = String(action || 'next').trim().toLowerCase();

  function visible(el) {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
  }

  function textOf(el) {
    return (el.innerText || el.value || el.getAttribute('aria-label') || el.title || '').replace(/\s+/g, ' ').trim();
  }

  const controls = [...document.querySelectorAll('a, button, input[type="button"], input[type="submit"]')].filter(visible);

  let target = null;
  if (/^next$/.test(arg)) {
    target = controls.find(el => /^(next|>)$/i.test(textOf(el)) || /next page/i.test(textOf(el)));
  } else if (/^(prev|previous)$/.test(arg)) {
    target = controls.find(el => /^(previous|prev|<)$/i.test(textOf(el)) || /previous page/i.test(textOf(el)));
  } else if (/^page:\d+/.test(arg)) {
    const n = arg.match(/\d+/)[0];
    target = controls.find(el => textOf(el) === n || new RegExp(`page\\s+${n}`, 'i').test(textOf(el)));
  } else if (/^show:\d+/.test(arg)) {
    const n = arg.match(/\d+/)[0];
    const selects = [...document.querySelectorAll('select')].filter(visible);
    const select = selects.find(sel => [...sel.options].some(o => cleanOption(o) === n));
    function cleanOption(o) { return (o.textContent || o.value || '').replace(/\D+/g, ''); }
    if (select) {
      const option = [...select.options].find(o => cleanOption(o) === n);
      select.value = option.value;
      select.dispatchEvent(new Event('change', { bubbles: true }));
      target = { synthetic: true, label: `show:${n}` };
    }
  } else if (/^sort:/.test(arg)) {
    const sort = arg.replace(/^sort:/, '');
    const controlsText = {
      date: /date|newest|publication year|year/i,
      relevance: /relevance|score/i,
      author: /author/i,
      title: /title/i,
      journal: /journal|source/i
    }[sort] || new RegExp(sort, 'i');
    target = controls.find(el => controlsText.test(textOf(el)));
    if (!target) {
      const select = [...document.querySelectorAll('select')].find(sel => /sort/i.test([sel.name, sel.id, sel.title].join(' ')));
      if (select) {
        const option = [...select.options].find(o => controlsText.test(o.textContent || o.value || ''));
        if (option) {
          select.value = option.value;
          select.dispatchEvent(new Event('change', { bubbles: true }));
          target = { synthetic: true, label: `sort:${sort}` };
        }
      }
    }
  } else if (/^view:/.test(arg)) {
    const view = arg.replace(/^view:/, '');
    const viewRe = {
      citation: /citation/i,
      abstract: /abstract/i,
      complete: /complete reference|full record|complete/i
    }[view] || new RegExp(view, 'i');
    target = controls.find(el => viewRe.test(textOf(el)));
  }

  if (!target) return { success: false, error: `No Ovid navigation control matched: ${arg}` };
  if (!target.synthetic) target.click();

  for (let i = 0; i < 20; i++) {
    await new Promise(r => setTimeout(r, 500));
    if (/results|records|search history|abstract|complete reference/i.test(document.body?.innerText || '')) break;
  }

  return { success: true, action: arg, clicked: target.label || textOf(target), url: location.href, title: document.title };
}
```

## Step 2: Parse Updated Results

Call `ovid-parse-results` after navigation.

## Notes

- Ovid controls vary by display mode and institution.
- If the control cannot be found, use `take_snapshot` to identify the exact visible label, then retry with `click(uid)`.
