# Historical recovery (Phase 8)

The target inventory is grounded in original archived HTML at commit
`27f51552985a527f99e66e59c048466f46e1fa25` and the existing restoration report.

- Ten missing/invalid illustrations: nine Portuguese comment images and one shared article illustration.
- Spanish comments: the original page labels and pagination indicate 32 pages. Targets 2–32 are candidates, not confirmed captures. Page 1 is a control.
- English and Portuguese comment pages: seek captured public comment HTML; the English capture currently contains a dynamic shell. The Portuguese route and missing-image paths are hypotheses to verify through the availability API, not claims that snapshots exist.
- No private submissions, live backend, authentication or external original-domain requests are attempted.

Run `python -m unittest discover -s tests -p 'test_recover_archive.py'` and then
`python scripts/recover_archive.py --out /tmp/recovery-review` locally, or use the Historical recovery workflow.

The workflow checks exact original resource identity, the final replay timestamp, MIME type, image decoding, response size and pagination labels. It saves candidate images and plain-text public comments with SHA-256 hashes in an artifact, not in the deployed site. A three-error circuit breaker limits requests when the archive service is inaccessible. Never execute original scripts or publish replay HTML. Inspect the artifact locally; review provenance, duplicate entries, public/private boundaries, personal identifying details, permissions and editorial integrity before integrating any candidate. Unavailable and unattempted targets stay explicitly recorded. Historical source text and current placeholders are not changed in this phase until verified material is available.

## Integrated Spanish comments

Eight public comments from Spanish page 2 were recovered from the 20160222233039 capture of `http://www.breakuprecoveryguide.com/Comments_es?page=2` and added as a separately labelled older capture. The source HTML SHA-256 is `4ffd2f14b56c2b2b38f6f383c866591f7b6305edfeb0e85e0c08c7fd0f91139a`; the extracted review artifact SHA-256 is `936e63d4221fbb73bb40f6d4a253b8555ebfe84652374427550f85a770f1eaca`. Page 1 was already present. Pagination differs between the 2016 and 2018 captures, so page numbers do not establish a continuous chronological archive.
