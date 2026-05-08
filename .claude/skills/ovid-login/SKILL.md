---
name: ovid-login
description: Open Ovid, detect the current Ovid login/session state, and guide manual institutional authentication without collecting credentials.
argument-hint: "[optional Ovid URL or institution/proxy URL]"
---

# Ovid Login and Session Check

Use this skill before any Ovid search/export/download workflow.

## Goal

Reuse the user's real browser session. Do not ask for usernames, passwords, MFA codes, cookies, or institutional secrets. If Ovid or an institution asks for login, pause and let the user complete it in the browser.

## Step 1: Find or Open Ovid

Use `list_pages` first.

Choose an existing tab if its URL or title contains one of:

- `ovid`
- `ovidsp`
- `ovidweb.cgi`
- `wolterskluwer`
- an institutional proxy page that clearly routes to Ovid

If `$ARGUMENTS` contains a URL, navigate there. Otherwise navigate to:

```text
https://ovidsp.ovid.com/ovidweb.cgi
```

Always include:

```text
initScript: "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
```

## Step 2: Detect Page State

Run this compact page-state probe with `evaluate_script`:

```javascript
() => {
  const text = document.body?.innerText || '';
  const lower = text.toLowerCase();
  const url = location.href;
  const title = document.title || '';
  const inputs = [...document.querySelectorAll('input, textarea, select, button, a')]
    .slice(0, 300)
    .map(el => ({
      tag: el.tagName.toLowerCase(),
      type: el.getAttribute('type') || '',
      name: el.getAttribute('name') || '',
      id: el.id || '',
      label: (el.getAttribute('aria-label') || el.getAttribute('title') || el.value || el.textContent || '').trim().slice(0, 120)
    }));

  const hasPassword = !!document.querySelector('input[type="password"]');
  const authWords = /(login|log in|sign in|username|password|openathens|shibboleth|ezproxy|institution|remote access|session expired)/i;
  const dbWords = /(select resource|select database|choose database|database selection|resources available)/i;
  const searchWords = /(advanced search|search history|search fields|map term to subject heading|command line)/i;
  const resultWords = /(results|display|records|export|results manager)/i;
  const mappingWords = /(mapping display|subject heading|explode|focus|scope note)/i;
  const recordWords = /(abstract|complete reference|full text|doi|unique identifier|publication type)/i;
  const errorWords = /(no access|license|maximum users|session has expired|problem|unavailable|error)/i;

  let state = 'unknown';
  if (hasPassword || authWords.test(text) || /login|auth|shibboleth|openathens|ezproxy/i.test(url)) state = 'auth';
  else if (dbWords.test(text)) state = 'resource_select';
  else if (mappingWords.test(text)) state = 'mapping';
  else if (resultWords.test(text) && /result|records|export/i.test(lower)) state = 'results';
  else if (searchWords.test(text)) state = 'search';
  else if (recordWords.test(text)) state = 'record';
  if (errorWords.test(text) && state === 'unknown') state = 'error';

  return {
    state,
    url,
    title,
    hasPassword,
    sampleText: text.replace(/\s+/g, ' ').slice(0, 1200),
    controls: inputs
  };
}
```

## Step 3: Act on State

- `auth`: tell the user `请在浏览器中完成 Ovid 或机构认证后告知我。` Then stop and wait.
- `resource_select`: call `ovid-database-select` if the user named a database. Otherwise ask the user which Ovid database/resource to use.
- `search`: proceed to search.
- `results`: proceed to parse results.
- `record`: proceed to detail/export/download.
- `mapping`: parse the mapping options and ask the user whether to explode/focus/select headings, unless they requested automatic mapping.
- `error`: report the message and suggest re-authentication or choosing another resource.

## Step 4: Store Workflow Context

Remember:

- `OVID_BASE_URL`: the active Ovid/proxy origin or page URL
- `OVID_STATE`: detected state
- `OVID_DATABASES`: selected resources if visible

## Notes

- Ovid may keep important session parameters in forms, not just URLs. Prefer the current tab after authentication.
- Do not use isolated browser contexts unless the user explicitly needs a separate login.
- If the Ovid page opens but says access is unavailable, do not try to bypass it.
