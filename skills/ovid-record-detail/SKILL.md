---
name: ovid-record-detail
description: Extract complete metadata from an Ovid record page or open a selected result by rank, title, DOI, PMID/UI, or Ovid identifier.
argument-hint: "[result rank, DOI, PMID/UI, title, or current]"
---

# Ovid Record Detail

Use this skill to open and extract a single Ovid record.

## Step 1: Open the Record

If `$ARGUMENTS` is `current`, skip opening and parse the active record page.

If `$ARGUMENTS` is a result rank, run:

```javascript
async (rank) => {
  const n = Number(String(rank).match(/\d+/)?.[0] || 1);
  const links = [...document.querySelectorAll('a')]
    .map(a => ({ el: a, text: (a.textContent || '').replace(/\s+/g, ' ').trim(), href: a.href || '' }))
    .filter(a =>
      a.text.length > 12 &&
      !/abstract|full text|pdf|export|email|print|find similar|complete reference/i.test(a.text)
    );
  const target = links[n - 1];
  if (!target) return { error: `Could not find result link at rank ${n}.` };
  target.el.click();
  for (let i = 0; i < 20; i++) {
    await new Promise(r => setTimeout(r, 500));
    if (/abstract|complete reference|doi|source|publication type|subject heading/i.test(document.body?.innerText || '')) break;
  }
  return { opened: true, rank: n, title: target.text, url: location.href };
}
```

If `$ARGUMENTS` is a DOI, PMID/UI, or title and the record is not on the current page, run `ovid-advanced-search` first:

- DOI: `"10.xxxx/xxxxx".do.`
- PMID/UI: `"12345678".ui.`
- Title: `(title words).ti.`

Then open the first result.

## Step 2: Extract Metadata

Run:

```javascript
() => {
  const clean = s => String(s || '').replace(/\s+/g, ' ').trim();
  const text = document.body?.innerText || '';

  function byLabel(labels) {
    for (const label of labels) {
      const re = new RegExp(`${label}\\s*[:\\n]\\s*([^\\n]+(?:\\n(?![A-Z][A-Za-z ]{1,40}:).*)*)`, 'i');
      const m = text.match(re);
      if (m) return clean(m[1]);
    }
    return '';
  }

  function collectTableFields() {
    const out = {};
    for (const row of document.querySelectorAll('tr, dl, div')) {
      const cells = [...row.querySelectorAll('th, dt, td, dd, span, strong, b')].map(el => clean(el.textContent));
      if (cells.length >= 2) {
        const key = cells[0].replace(/:$/, '');
        const value = cells.slice(1).join(' ');
        if (key.length > 1 && key.length < 40 && value.length > 0 && value.length < 3000) out[key] = value;
      }
    }
    return out;
  }

  const fields = collectTableFields();
  const links = [...document.querySelectorAll('a')]
    .map(a => ({ text: clean(a.textContent), href: a.href || '' }))
    .filter(a => a.text || a.href);

  const heading = [...document.querySelectorAll('h1, h2, h3, .title, [class*="title"]')]
    .map(el => clean(el.textContent))
    .find(s => s.length > 15 && !/ovid|search|results|login/i.test(s));

  const doi = (text.match(/\b10\.\d{4,9}\/[-._;()/:A-Z0-9]+/i) || [''])[0];
  const pdfLinks = links.filter(a => /pdf|full text/i.test(a.text + ' ' + a.href));

  const record = {
    title: heading || byLabel(['Title', 'TI']) || fields.Title || '',
    authors: byLabel(['Authors', 'Author', 'AU']) || fields.Authors || fields.Author || '',
    source: byLabel(['Source', 'Journal', 'Journal Name', 'SO']) || fields.Source || fields.Journal || '',
    abstract: byLabel(['Abstract', 'AB']) || fields.Abstract || '',
    doi,
    pmidOrUi: byLabel(['PMID', 'PubMed ID', 'Unique Identifier', 'UI']) || fields.PMID || fields.UI || '',
    publicationType: byLabel(['Publication Type', 'PT']) || fields['Publication Type'] || '',
    subjectHeadings: byLabel(['Subject Headings', 'MeSH Subject Headings', 'SH']) || fields['Subject Headings'] || '',
    keywords: byLabel(['Keywords', 'Key Concepts', 'KF']) || fields.Keywords || '',
    accessionNumber: byLabel(['Accession Number', 'AN']) || fields['Accession Number'] || '',
    database: byLabel(['Database', 'DB']) || fields.Database || '',
    url: location.href,
    pdfLinks,
    allLinks: links.slice(0, 80)
  };

  return record;
}
```

## Step 3: Present Record

Return concise metadata first. Include the abstract only if the user asked for it or if it is short.

## Notes

- Ovid field labels differ by database. MEDLINE, Embase, PsycINFO, and Journals@Ovid may expose different field names.
- Preserve DOI, PMID/UI, accession number, and full-text links because export/download skills reuse them.
