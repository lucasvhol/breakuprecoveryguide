# Historical recovery (Phase 8)

The target inventory is grounded in original archived HTML at commit
`27f51552985a527f99e66e59c048466f46e1fa25` and the existing restoration report.

- The original inventory identified ten missing/invalid illustrations: nine Portuguese comment images and one shared article illustration. The shared illustration is now recovered; the nine comment images remain unavailable.
- Spanish comments: the original page labels and pagination indicate 32 pages. Targets 2–32 are candidates, not confirmed captures. Page 1 is a control.
- English and Portuguese comment pages: seek captured public comment HTML; the English capture currently contains a dynamic shell. The Portuguese route and missing-image paths are hypotheses to verify through the availability API, not claims that snapshots exist.
- No private submissions, live backend, authentication or external original-domain requests are attempted.

Run `python -m unittest discover -s tests -p 'test_recover_archive.py'` and then
`python scripts/recover_archive.py --out /tmp/recovery-review` locally, or use the Historical recovery workflow.

The workflow checks exact original resource identity, the final replay timestamp, MIME type, image decoding, response size and pagination labels. It saves candidate images and plain-text public comments with SHA-256 hashes in an artifact, not in the deployed site. A three-error circuit breaker limits requests when the archive service is inaccessible. Never execute original scripts or publish replay HTML. Inspect the artifact locally; review provenance, duplicate entries, public/private boundaries, personal identifying details, permissions and editorial integrity before integrating any candidate. Unavailable and unattempted targets stay explicitly recorded. Historical source text and current placeholders are not changed until verified material is available.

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

## Additional English and Portuguese captures

A later search of the public Wayback CDX index identified English comment captures from 2013 and 2014 and a Portuguese capture from 2014. The English page from 2013 contains 32 entries; pages 2–7 from 2014 contribute 60 additional entries. Pages 18–19 of the 2014 capture duplicate entries already in the 2013 page and were omitted by exact text hash. The three entries in the older Portuguese capture were already present. The 2017 English capture mentioned above remains a dynamic shell, but these older captures contain public comments.

The English page now displays 92 distinct archived comments and replies, with capture labels. Two selected exchanges are translated into Brazilian Portuguese and explicitly labelled as new translations, with links to their English originals; they are not represented as original Portuguese submissions. The archive remains incomplete and older captures do not establish that every original comment was preserved.

Source provenance:

- en-1: capture `20131210044043`, 32 entries, source SHA-256 `8d8b1f6176e0b77c1a1f635cbdcea227984ef4bd0525194977cee57c05ed5f99`.
- en-2: capture `20141031234639`, 10 entries, source SHA-256 `73f8fc4567f010885cbfb8a2956b513ffa1364453ce07fdb13c5671541f54020`.
- en-3: capture `20141031234805`, 10 entries, source SHA-256 `a130a91d3b56d5aefbd37e6fe887c98ef4726344cefc7970b4897b6f9ed8ce46`.
- en-4: capture `20141031234814`, 10 entries, source SHA-256 `3d550d2169c2f8eb0675a9fdc7b6c495cb901526c1cad6123d035086e2f6ab55`.
- en-5: capture `20141031234820`, 10 entries, source SHA-256 `871c17b39443c9d666fa2bdb0f8b1eb39bb12a9534d7e057c7d002bc1e0ebe6d`.
- en-6: capture `20141031234643`, 10 entries, source SHA-256 `9c661b7f52d829338d65ad4b4a94b780d96eaede1d6121ffdfd65dc522436e3e`.
- en-7: capture `20141031234649`, 10 entries, source SHA-256 `ba5594c2c64e46f925352a7467613bcb0a3d7b4e00c19fccb67ad1ed580bfe94`.
- en-18: capture `20141031234749`, 10 entries, source SHA-256 `56cb3505872cf04435597d68e8ee52875114703254a82af60d04ac646dfc6ce3`.
- en-19: capture `20141031234753`, 3 entries, source SHA-256 `f6f45ec702bee3b59142544d89d5df39ff1132aa9706a63bfba3f8a84ef2d514`.
- pt-2014: capture `20140617061328`, 3 entries, source SHA-256 `c576afa9f077ad05ab38dc4d299484e21d958527436bb09a690a8a1a076f831e`.

The review artifact was produced by [investigation run 49926781198](https://github.com/lucasvhol/breakuprecoveryguide/actions/runs/49926781198). The indexed original URLs and capture timestamps are recorded in the run and its artifact; the source hashes above identify the retrieved HTML.

## Shared illustration — recovered and verified

The original JPEG is already integrated at `images/interpreting_contact_from_ex.jpg`
and referenced by all three `InterpretationOfCommunication.html` pages. It was
reverified on 19 December 2026 against **both** recovery artifacts from run
`49213394646` (IDs `16718016253` and `17056193693`):

- Original URL: `http://www.breakuprecoveryguide.com/images/interpreting_contact_from_ex.jpg`.
- Capture: `20160927164304`; JPEG, 1028 × 699 pixels, 72,426 bytes.
- SHA-256: `679db90a8e0c3469257233f1ac97c5b4be0ae55530c2e4d9ee84b7e88a2b6940`.
- Git blob: `3fb123713579af3d81529508c9523eb5e32bc582`.

The actual file was visually inspected and its bytes, provenance and references
were checked against main at `3b7d178a024abec32c82cef8e4b48a6bfe8db445`.
No duplicate import was made.

## Remaining unavailable material

Both recovery attempts returned no HTTP 200 capture for each of the nine
Portuguese comment images. The first attempt encountered a service-error
circuit breaker; the second checked all 44 targets. These are bounded
negative results, not proof that a capture can never be found. The static
neutral placeholders remain, and no new photos or inferred comments have
been created. Spanish pages without a recoverable capture remain incomplete.
The 2018 Spanish page 1 is kept as its own snapshot; the recovered 2016
comments remain separately labelled.

The [machine-readable recovery results](recovery-results.json) preserve both
attempts, the later English/Portuguese investigation, capture timestamps,
source and candidate hashes, statuses and integration decisions. They record
metadata only; raw replay HTML, personal submissions and candidate payloads
are not imported into the site.
