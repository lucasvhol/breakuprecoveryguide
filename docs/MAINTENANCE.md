# Static archive maintenance

The restoration preserves public article URLs and the original author’s prose. It replaces obsolete forms, browser tracking, Wayback replay dependencies and live-search widgets with static, localized archive functionality. Missing source material is documented rather than invented.

## Run locally

```sh
python -m pip install -r requirements-dev.txt
python scripts/restore.py
python scripts/validate.py
python scripts/check_integrity.py
python -m unittest discover -s tests
python -m http.server 8000
```

Browser checks (optional): install Playwright and axe-playwright with npm, install the three browser engines, then run `node tests/browser.cjs` while the server is running, followed by `python scripts/check_visual.py visual-artifacts`.

The restoration script is intended for the original archive sources and is idempotent for already-restored HTML. The generated HTML is committed on the modernization branch by the materialization workflow, subject to repository Actions permissions. The validation workflow checks the static archive on PRs and pushes. The original files are available in Git history. The automated checks do not establish full WCAG conformance or editorial accuracy; external historical links and unrecovered comment pages require separate review.

The source report records unavailable local resources and retained historical search entries. No contact or visitor data is collected by the restored pages.

## Phase 7 — visual refinement

Run `python scripts/refine.py` after editing restored HTML. This normalizes heading hierarchy and moves only standalone trailing illustrations into editorial figures, checking that article text and image inventories are unchanged. The reading layout is intentionally single-column with optional floated illustrations on wider viewports, rather than fragmented newspaper columns. The original textures, typefaces, URLs and artwork remain.

CI verifies all 82 pages in Chromium at four viewport widths and representative pages in Firefox and WebKit. It checks heading hierarchy, local fonts, image decoding and aspect ratios, excessive illustration height, overflow and severe accessibility issues. Three viewport screenshot sets plus selected article-focused screenshots are uploaded as the `visual-review` artifact. These captures are review references and the source of the representative visual regression baseline described below. They are not proof of complete WCAG conformance.

### Invalid archive image captures

Five .jpg paths were found to contain HTML error or redirect responses instead of image bytes. Their original blobs remain in repository history (base commit `684176d822dbe89248b1ef55519df7bbe1f23419`); they are removed from the served tree. The affected HTML retains the original path in `data-original-src` and references an explicitly unavailable illustration or a neutral avatar placeholder. No substitute historical artwork is represented as original. The static validator now checks referenced raster image integrity and valid direct list children.

## Phases 9–11 — integrity and review

See [RESTORATION_AUDIT.md](RESTORATION_AUDIT.md) for the scope and limitations
of the editorial, visual and provenance audit.

- `python scripts/check_integrity.py` compares 81 localized pages and all
  132 tracked asset files against reviewed inventories. It reports changed
  editorial scopes, duplicate comment text, added or missing pages/assets, and
  mismatched Git blob identities. It does not contact the Internet Archive.
- `python scripts/check_visual.py visual-artifacts` compares 57 representative
  screenshots at 390, 768 and 1440 pixels against reviewed 64 × 48 RGB samples.
  Screenshot dimensions must match; each sample is checked for mean channel
  differences and the proportion of materially changed pixels. The full-size
  original and new renders are available in workflow artifacts while retained.
- The browser suite waits for paint and two consecutive matching screenshots
  before saving a capture. It continues to enforce responsive layout,
  image decoding, accessibility and browser compatibility independently.

### Updating a baseline

Do not regenerate inventories automatically to make a failing check pass.
For an intentional editorial correction, compare the original captured source
or reviewed candidate, document its capture and exact correction, and update
only the affected text hashes. For a new or restored resource, record the
source, capture, hash and integration decision, then update the asset inventory.
For intended design changes, inspect before/after full-size screenshots, update
only affected samples with the same RGB sampling algorithm, and record the
exact source commit and Actions artifact used. An unreviewed difference is
not a reason to relax thresholds.
