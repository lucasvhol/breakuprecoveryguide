# Restoration audit — phases 8–11

Review date: 19 December 2026. Reviewed deployment source:
[`3b7d178a024abec32c82cef8e4b48a6bfe8db445`](https://github.com/lucasvhol/breakuprecoveryguide/tree/3b7d178a024abec32c82cef8e4b48a6bfe8db445).
The prior archive source is `27f51552985a527f99e66e59c048466f46e1fa25`;
where this source is the evidence, the audit does not claim an independent
fresh Wayback retrieval of each article.

## Historical recovery

The illustration's exact SHA-256, dimensions, original URL, capture and both
artifacts were verified; all three language articles reference the same file.
The 61 newly restored Spanish comment/reply texts match the reviewed candidate
records from 2016. The 8 existing Spanish page-1 entries match the repository
source; a later extraction differs by one character in one entry, so the
existing source snapshot was preserved rather than silently replaced. The
92 English entries match the 2013/2014 candidates; the 13 entries from English
pages 18–19 duplicate those already included. The 14 previously archived
Portuguese entries remain unchanged and the three entries captured in 2014
are already present. The two explicitly labelled Portuguese translated
exchanges add four displayed comment/reply blocks.

No additional public comments, personal images or replay scripts were imported
during this review. All nine unresolved Portuguese comment-image targets had
no HTTP 200 capture in both reviewed attempts. See
[HISTORICAL_RECOVERY.md](HISTORICAL_RECOVERY.md) and
[recovery-results.json](recovery-results.json) for exact evidence and known gaps.

## Editorial integrity

The 81 localized HTML pages were downloaded at the exact reviewed commit
and compared with the corresponding 81 files from the archive source commit.
Normalized article text, titles and home/topic card copy were compared in
181 source-derived scopes. Whitespace was normalized without folding case,
punctuation or accents. The original prose matched. The restored comment
introduction omits one English obsolete submission-link phrase; the historical
search display was intentionally converted from a live widget into a static
snapshot; archive notices and new translations are separately identified.
The root language chooser and 404 are modern restoration pages, not
original authored articles.

[editorial-baseline.json](editorial-baseline.json) records 341 reviewed text
scope hashes, including restored comments in order, without copying article
or comment prose into the inventory. The integrity check rejects missing
or changed scopes, new/missing localized pages and duplicate comment text.
Hash comparison is an integrity guard, not a linguistic evaluation of
translations or proof of every historical capture's completeness.

## Visual regression

The full-size PNG artifact
[`visual-review` from run 49927622807](https://github.com/lucasvhol/breakuprecoveryguide/actions/runs/49927622807)
(ID `17059306122`) contains 300 captures: 100 screenshots at each of 390, 768
and 1440 pixels. The sets were inspected as contact sheets, alongside full-size
desktop/mobile home and topic views and the affected tablet article views.
The mastheads, active language controls, cards, reading columns, images and
topic navigation were visually reviewed. The existing full browser matrix
reported zero failures; the artifact does not contain full-page captures of
every scroll position or interactive state.

The screenshots revealed intermittent empty image frames in some tablet
captures; a subsequent capture on the same page showed the illustration.
This is consistent with a capture/paint race rather than a missing source
image. The browser suite now requires two animation frames followed by
consecutive identical screenshots before saving each reference. The original
blank-frame captures were deliberately excluded from the baseline.

[visual-baseline.json](visual-baseline.json) stores 57 representative
reviewed screenshots as compressed 64 × 48 RGB samples with original
dimensions. It covers the language selector, localized home/topic pages,
article and no-contact views, recovered illustration pages, and topic
navigation at all three widths. The comparison allows small rasterization
differences: maximum mean absolute channel difference 6/255 and at most
10% of sampled pixels with any channel difference greater than 32/255.
This is a compact visual-regression guard, not a full-resolution exact
pixel comparison; fine defects and later scroll positions still require
review. The thresholds are conservative starting tolerances and must not
be widened merely to silence a failed run.

## Resources and provenance

[resource-inventory.json](resource-inventory.json) lists all 132 files
in assets, css, images and js at the reviewed commit with exact byte lengths,
Git blob identities and archive-source classification. An unchanged blob
means it was preserved from the recorded archived repository source, not
that an original-domain capture has been independently proven. Recovered
artwork has its separate original URL, capture and SHA-256. Unavailable
resources and negative results are recorded in the restoration report and
the recovery inventory.

No article wording, resource bytes or navigation routes were changed by this
audit. Ongoing availability of the original archive service, public Pages
endpoint and historical workflow artifacts is not guaranteed. See
[MAINTENANCE.md](MAINTENANCE.md) for reproducible local checks and reviewed
baseline-update procedure.
