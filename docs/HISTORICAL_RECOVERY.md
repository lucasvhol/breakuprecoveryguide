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

The 16 December 2026 recovery run checked all 44 targets. It identified 61 distinct public comments and responses from Spanish pages 2–7 and 25–26, captured on 22–23 February 2016. These are displayed separately from the newer page 1 capture because page numbering changed over time. Exact text hashes were checked for duplicates across these recovered pages. Spanish page 1 and Portuguese page 1 matched comments already on the site. No capture was found for the nine missing Portuguese comment images; the English comment capture did not contain the public comment container. An unavailable result records what this run found, not proof that no capture exists.

The source pages use `http://www.breakuprecoveryguide.com/Comments_es?page=N`. Capture timestamps and SHA-256 hashes of source HTML:

- Page 2: capture `20160222233039`, 8 comments, source SHA-256 `4ffd2f14b56c2b2b38f6f383c866591f7b6305edfeb0e85e0c08c7fd0f91139a`.
- Page 3: capture `20160223031927`, 8 comments, source SHA-256 `0a5a9ba3716e0d3954245abd0edb32da8cb3128e2ef0c4860f803c8f6d8f7a87`.
- Page 4: capture `20160223032205`, 8 comments, source SHA-256 `ae623365223075a69814775a41635d4f14561799c4cb3c2da7d36ba7ee55860e`.
- Page 5: capture `20160223031958`, 8 comments, source SHA-256 `5d9cdafead5a09c840df2b55926ee2272e69052c1a425173cc1280455a78c24a`.
- Page 6: capture `20160223032014`, 8 comments, source SHA-256 `68154c7efa415db31cdb2da7c9c69cb29ee4e8b9dfac8e26730a6d79ccc8b08c`.
- Page 7: capture `20160223031906`, 8 comments, source SHA-256 `93dc347ca87c3293860e4219fa59ebb108c696bf66b302ff1057a2e7210dbf10`.
- Page 25: capture `20160223031911`, 8 comments, source SHA-256 `dde07961db06ff51b91d1c56b31a8dc261a3c84a49b0800fee9155198c63e7b9`.
- Page 26: capture `20160223031922`, 5 comments, source SHA-256 `53834ab501c38a97ad4acd25db042c3725f308ff4c3d3fa0f88029769cb34210`.

The review artifact from [recovery run 49213394646](https://github.com/lucasvhol/breakuprecoveryguide/actions/runs/49213394646) contains per-target provenance and candidate hashes. The run's second attempt produced these results.
