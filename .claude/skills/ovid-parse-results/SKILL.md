---
name: ovid-parse-results
description: Re-parse the current Ovid result page or search history and return compact structured records. Usually used internally after ovid-search or ovid-advanced-search.
argument-hint: "[optional: max records]"
---

# Ovid Result Parsing

Parse the active Ovid page without using `wait_for` or screenshots.

## Step 1: Run Compact Extractor

Use `evaluate_script`:

```javascript
(maxRecords = 25) => {
  const clean = s => String(s || '').replace(/\s+/g, ' ').trim();
  const bodyText = clean(document.body?.innerText || '');

  function fieldFromText(text, labels) {
    for (const label of labels) {
      const re = new RegExp(`${label}[:\\s]+([^\\n\\r]+)`, 'i');
      const m = text.match(re);
      if (m) return clean(m[1]);
    }
    return '';
  }

  function parseRecord(container, rank) {
    const text = clean(container.innerText || container.textContent || '');
    const links = [...container.querySelectorAll('a')]
      .map(a => ({ text: clean(a.textContent), href: a.href || '' }))
      .filter(a => a.text || a.href);

    const titleLink = links.find(a =>
      a.text.length > 12 &&
      !/abstract|full text|pdf|find similar|export|email|print|complete reference|view/i.test(a.text)
    ) || links[0] || {};

    const doi = (text.match(/\b10\.\d{4,9}\/[-._;()/:A-Z0-9]+/i) || [''])[0];
    const pmid = fieldFromText(text, ['PMID', 'PubMed ID', 'Unique Identifier', 'UI']);
    const year = (text.match(/\b(19|20)\d{2}\b/) || [''])[0];
    const source = fieldFromText(text, ['Source', 'Journal', 'Journal Name', 'SO']);
    const authors = fieldFromText(text, ['Author', 'Authors', 'AU']);
    const ovidId = fieldFromText(text, ['Accession Number', 'AN', 'Ovid Unique Identifier', 'UI']) || pmid;

    return {
      rank,
      title: titleLink.text || fieldFromText(text, ['Title', 'TI']),
      href: titleLink.href || '',
      authors,
      source,
      year,
      doi,
      pmidOrUi: pmid,
      ovidId,
      hasAbstract: /abstract/i.test(text),
      hasFullText: /full text|pdf/i.test(text),
      snippet: text.slice(0, 600)
    };
  }

  const candidateSelectors = [
    '.result-row',
    '.titles-record',
    '.citation',
    '.record',
    'li[id*="result"]',
    'div[id*="result"]',
    'tr[id*="result"]',
    'li',
    'tr'
  ];

  let containers = [];
  for (const selector of candidateSelectors) {
    const found = [...document.querySelectorAll(selector)]
      .filter(el => {
        const text = clean(el.innerText || el.textContent || '');
        if (text.length < 80 || text.length > 5000) return false;
        return /abstract|source|journal|author|doi|full text|ovid|records?|publication/i.test(text) &&
          [...el.querySelectorAll('a')].some(a => clean(a.textContent).length > 8);
      });
    if (found.length >= 1) {
      containers = found;
      break;
    }
  }

  const records = containers
    .slice(0, Number(maxRecords) || 25)
    .map((el, i) => parseRecord(el, i + 1))
    .filter(r => r.title || r.doi || r.pmidOrUi || r.snippet);

  const historyRows = [...document.querySelectorAll('tr, li, div')]
    .map(el => clean(el.innerText || el.textContent || ''))
    .filter(text =>
      text.length >= 8 &&
      text.length <= 500 &&
      /(^|\s)\d+\.?\s+/.test(text) &&
      /(records|results|retrieved|retrieve|found|\bAND\b|\bOR\b|\bNOT\b|\.mp\.|\.ti\.|\.ab\.)/i.test(text)
    )
    .slice(0, 50);

  const totalMatch = bodyText.match(/(?:displaying|showing)?\s*([\d,]+)\s*(?:results|records)/i) ||
    bodyText.match(/([\d,]+)\s*(?:results|records)\s*(?:found|retrieved)/i);

  const pageMatch = bodyText.match(/(?:page|display)\s+(\d+)\s+(?:of|\/)\s+(\d+)/i);

  return {
    url: location.href,
    title: document.title || '',
    totalResults: totalMatch ? totalMatch[1] : '',
    pageInfo: pageMatch ? { page: pageMatch[1], pages: pageMatch[2] } : null,
    searchHistory: [...new Set(historyRows)],
    records,
    sampleText: bodyText.slice(0, 1200)
  };
}
```

Pass `maxRecords` from `$ARGUMENTS` if provided; otherwise use 25.

## Step 2: Present Results

Use concise output:

```text
Ovid results: {totalResults || "unknown"} records

1. {title}
   Authors: {authors}
   Source: {source} | {year}
   DOI: {doi} | PMID/UI: {pmidOrUi}
   Full text: {yes/no}
```

Also show recent search history if it helps the user choose sets.

## Step 3: If Extraction Is Weak

If records are empty but the page clearly has results:

1. Take a fresh `take_snapshot`.
2. Identify the visible result item structure.
3. Re-run a selector-specific `evaluate_script`.

Do not use screenshots for text extraction unless the DOM is unusable.

## Notes

- Ovid page markup differs across products and institutions. This parser intentionally combines CSS selectors and text heuristics.
- Keep output small. Do not paste full abstracts unless requested.
