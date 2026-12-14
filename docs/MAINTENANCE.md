# Static archive maintenance

The restoration preserves public article URLs and the original author’s prose. It replaces obsolete forms, browser tracking, Wayback replay dependencies and live-search widgets with static, localized archive functionality. Missing source material is documented rather than invented.

## Run locally

```sh
python -m pip install -r requirements-dev.txt
python scripts/restore.py
python scripts/validate.py
python -m http.server 8000
```

Browser checks (optional): install Playwright and axe-playwright with npm, install the three browser engines, then run `node tests/browser.cjs` while the server is running.

The restoration script is intended for the original archive sources and is idempotent for already-restored HTML. The generated HTML is committed on the modernization branch by the materialization workflow, subject to repository Actions permissions. The validation workflow checks the static archive on PRs and pushes. The original files are available in Git history. The automated checks do not establish full WCAG conformance or editorial accuracy; external historical links and unrecovered comment pages require separate review.

The source report records unavailable local resources and retained historical search entries. No contact or visitor data is collected by the restored pages.
