# I10 generic-detail v1 — layout review candidate

Status: isolated candidate, not approved final template or publication contract.

- One export UI and one frozen selection of records, ordered fields, language and document type. Resolve each format from the same dataset; no per-extension reselection. Plan-set is an internal review helper; multiple destination writes and transaction semantics are not enabled.
- Same content contract: template/version, dataset schema, scope, index revision, language, record ordinal and verification, source/record/workspace revision, selected field key/form/unit/status/value. No hidden/unselected identity or raw data. Missing/unknown/unsupported are distinct from zero, false and present empty text. Preserve exact scalar representation even when Excel cannot store full numeric precision.
- PPTX: 16:9 card/continuation; include document and record context. XLSX: Info + Data sheets, typed value and encoding, fixed headers/filter. DOCX: title, metadata, record headings and tables. TXT: UTF-8 no BOM, LF, structured text, no images.
- Visual candidate direction: consistent neutral navy heading, light body, explicit status labels, field/value hierarchy. User-supplied 20 x 11.25 inch PPT reference establishes canvas and card direction only; original object-level style unavailable. No V2 two-card/domain templates enabled.
- Known limitations: existing PPTX raw JSON chunks and separate metadata slides are proof-of-content layout, not final cards; DOCX table pagination, Excel width/row height, localized labels, glyphs, actual Office rendering and image rights remain verification gates. No silent truncation or unverified image inclusion. Actual A06 trusted projection and safe publish remain blocked. Multi-format batch save requires separate contract review.
- Stage 9 review uses synthetic data only; no assertions about actual game probabilities.
