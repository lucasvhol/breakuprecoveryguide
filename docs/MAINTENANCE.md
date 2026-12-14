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

## Phase 7 — visual refinement

Run `python scripts/refine.py` after editing restored HTML. This normalizes heading hierarchy and moves only standalone trailing illustrations into editorial figures, checking that article text and image inventories are unchanged. The reading layout is intentionally single-column with optional floated illustrations on wider viewports, rather than fragmented newspaper columns. The original textures, typefaces, URLs and artwork remain.

CI verifies all 82 pages in Chromium at four viewport widths and representative pages in Firefox and WebKit. It checks heading hierarchy, local fonts, image decoding and aspect ratios, excessive illustration height, overflow and severe accessibility issues. Three viewport screenshot sets plus selected article-focused screenshots are uploaded as the `visual-review` artifact. These are visual review references, not a pixel-diff baseline or proof of complete WCAG conformance.

### Invalid archive image captures

Five .jpg paths were found to contain HTML error or redirect responses instead of image bytes. Their original blobs remain in repository history (base commit `684176d822dbe89248b1ef55519df7bbe1f23419`); they are removed from the served tree. The affected HTML retains the original path in `data-original-src` and references an explicitly unavailable illustration or a neutral avatar placeholder. No substitute historical artwork is represented as original. The static validator now checks referenced raster image integrity and valid direct list children.
