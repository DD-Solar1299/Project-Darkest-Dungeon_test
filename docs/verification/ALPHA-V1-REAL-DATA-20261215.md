# Alpha V1 actual-data retest — 2026-12-15 KST

Status: IMPLEMENTED / PARTIAL verification / RELEASE BLOCKED / DO NOT MERGE.

User-authorized base `6f1bd948a70059cfbe36d43576b16f6a3560346c`, branch
`test/v1-alpha-real-data-20261214`. Scoped implementation `52fa7c4`.
Existing PR102 is the review destination; Main, PR85 and other owner branches
remain unchanged. This is author verification, not independent review or UAT.
Current Notion SDD-BASELINE-001, WORK-AREA-001 and TASKS-001 were read.
Sources: DATA-001, FLOW-DATA-001, T02/I02-I05, SRC001-004, hero-list/read contracts;
existing requirement/AC IDs and safety gates are retained.

## Environment and scope

Native Windows x64, CPython 3.14.10, PySide6 6.11.3, pytest 9.2.0.
Import location verified against isolated Git worktree `src`, not the old installed
package. Reused the original PR102 installation locally; no actual installation
path, game content, Save, DB, binary or credentials are included in this report.
No game/Steam process was observed during the initial process check; this is not
a guarantee that background activity cannot occur later. No security settings,
account billing, game activation or source files were changed.

## Implemented corrections

- Scanner re-enumerates every previously visited directory and compares exact
  membership, device/inode and mtime before/after re-enumeration. Directory size
  alone is not treated as file-content length. File hashes, identity/reparse/link
  checks, root identity, cancellation and complete-scan publication remain.
  A replacement directory is not deliberately re-enumerated after detection.
- Parser v7 accepts only whole Effect separator lines matching an optional slash
  followed by three or more dashes. Raw bytes, node line numbers and token spans
  remain intact; mixed separator/content and malformed records still fail.
  Parser cache version was advanced.
- Buff diagnostics report all duplicate ID occurrence pairs in a file, including
  array indices. Candidates remain empty and normalization incomplete on any
  conflict. No first/last winner, deduplication or occurrence-based identity added.

## Measured observations

- Exact base scan: 18,720 files, 9,131,279,900 bytes, 97.104839 seconds, PARTIAL.
  29 observed directory diagnostics reported size-only changes with zero added or
  removed names. This direct diagnostic had no exclusions; registered Base Game
  uses the existing `mods` ownership exclusion. Final product scan has 18,658 files,
  matching the historical registered scope. The 62-file difference is the local
  `mods` subtree, not evidence of installation mutation or discarded failed input.
  Windows internal metadata/cache
  mechanism and handle-level TOCTOU certification remain unproven.
- Current supported-domain diagnostic: 307 files. Before this correction 10 files
  were incomplete; after separator support 9 remain incomplete. This is not the
  same denominator as the earlier 1,352 parsable-file diagnostic / 51 failures.
  Generic JSON/DARKEST files are retained as parsed observations, not forced
  through unsupported domain normalization.
- First product read-session rerun: PREVIEW OK 0.006780s, REGISTER OK 0.007321s;
  REFRESH PARTIAL 366.004797s, normalize 3.404450s, publication attempt 0.622491s,
  published=false. Nine incomplete domain inputs reached the existing publication
  barrier. The first local probe's scan interceptor did not intercept the imported
  service alias and its memory API call failed; those two readings are unavailable,
  not zero cost/zero memory. Final-commit instrumentation rerun is recorded below.
- VIEW_LIST returned an empty Page at index revision 0, total unknown; SEARCH
  returned PARTIAL/coverage_unknown. Actual hero detail, Service Localization and
  skin/image queries are BLOCKED without a published exact hero reference.
- Independent checked readers: 11 actual Localization XML files / 26,330 entries
  parsed OK, koreana.loc2 UNSUPPORTED. Five actual PNGs parsed as 72x72 and hashes
  remained equal. Reader total 0.557682s; this is not Service/GUI or binary LOC2
  acceptance, translation roundtrip, Spine playback or game rendering.
- First Service rerun: 30 base hero Info/Art SHA256 samples unchanged. Separate
  diagnostic: 57 Info/Art samples unchanged. Neither is whole-tree protection
  proof. Code opens originals for reading; no source writes were requested.

## Remaining exact domain barriers

Paths below are relative to the registered source. The local installation has both
`dlc/<id>/...` and `dlc/dlc/<id>/...` copies; they are kept distinct.

| Domain | Relative location | Observed barrier / required next decision |
| --- | --- | --- |
| Buff | `shared/buffs/base.buffs.json` | `QUIRK_in_camp_HPRECOVERY_D` indices 518/531 differ; `TB_DMG_B_2_H` 1934/1936 and `TB_DMG_B_2_L` 1935/1937 are equal definitions. Both kinds remain ambiguous under current identity contract. |
| Buff | both COM `shared/buffs/com.buffs.json` copies | `TRINKET_com_ant_smoking_skull_blight_res_D15` indices 121/122 differ. No safe automatic winner. |
| Effect | both COM `effects/color_of_madness.effects.darkest` copies | line 47 has a closed quoted target followed by `. chance`; malformed field boundary is preserved, not guessed as `.chance`. |
| Effect | both Crimson Court `features/crimson_court/effects/crimson_court.effects.darkest` copies | Separator syntax now parses; normalization exposes duplicate contexts on lines 96/97/518. No duplicate collapse. |
| Arena | both `1117860_arena_mp/trinkets/arena.entries.trinkets.json` copies | Non-UTF8/non-text input, header hex `750e570557608e65826e2e21de72ecbd`. Actual format UNKNOWN; no guessed decoder or excluded input. |
| Save template | `scripts/starting_save/*.json` | Seven actual templates classified generic JSON and parsed OK, including `persist.upgrades.json`. Prior Data correction retained; not live Save/domain arrays. No actual Save writes or live Save registration. |

Resolution of conflicting identities requires the existing Data owner/contract
decision; unknown Arena format requires verified format evidence. Weakening the
complete supported-scope publication gate would conceal these errors and was not
performed. Failed inputs were not omitted to manufacture hero-list success.

## Tests and coordination

Core command: `python -m pytest tests/unit/test_data_pipeline.py
tests/unit/test_parser_normalization.py tests/integration/test_t02_data_service_contract.py
-q -p no:cacheprovider` with worktree PYTHONPATH.

- Exact base: 99 PASS / 6.24s under normal native permissions. Initial restricted
  attempt: 98 PASS / 1 hardlink PermissionError / 11.21s; preserved as an environment
  failure, then repeated without changing machine/security configuration.
- Final scoped implementation: 108 PASS / 5.99s. Includes size-only stability,
  added-member detection with unchanged mtime, no partial publication, raw separator
  preservation, malformed separator controls and all Buff conflicts.
- Whole Windows regression was started on the earlier intermediate implementation;
  subsequent changes are diagnostic reporting and extra regression controls.
  Result: **989 PASS / 1 FAIL / 13 SKIP, 985.52s, 1,003 cases**. Failed
  `test_shared_models_import_in_isolated_process`: `-I` used the old shared venv
  installed package, causing `ModuleNotFoundError: dd_viewer.shared`. Independent
  reproduction: 2 PASS/1 FAIL/2.65s. Not a green whole suite, and not an exact-final-
  tree full-run claim. Final changes were followed by the 108-case subset above.
- Environment resolution: built final-code wheel using the existing declared
  `setuptools>=80,<90` isolated build contract, installed it offline/no-deps in a
  separate local venv, reused existing pinned Qt/pytest dependencies, and confirmed
  `-I` import comes from that installed wheel with parser version 7. No shared venv,
  requirements or project dependencies changed. Package-boundary rerun 3 PASS /
  2.43s; installed `python -I -m dd_viewer --smoke` exit 0. No whole-suite rerun
  after environment correction is claimed. An initial no-build-isolation attempt
  failed because the shared venv lacks setuptools; normal declared isolated build
  succeeded. Local wheel SHA256
  `a761f5b8f34544e5e349c2e117f816f4acf36bfb091c2176d7d7e0fd1d2d617a`.
  Existing `scripts/verify_installed_wheel.py` also passed in its own clean venv:
  pure DTO/model/contracts, pipeline imports and synthetic registration/search/
  rebuild E2E. This does not replace the blocked actual-game publication.
- Data coordination was recorded on existing PR102 comment 7704159015 and, after
  explicit user approval of that destination, PR85 comment 7704582069. No Data
  owner response is claimed. Automatic approval review initially rejected a separate
  PR85 status comment as an additional destination; user then explicitly approved
  the handoff, and the authorized comment succeeded.
  PR85 branch/files remain untouched; fixes live only on the integration test branch.

## Final measured rerun and regression

Final product code `52fa7c46c8c0814a4aff66bae30159ad9a31cb56` native rerun:

| Stage | Seconds / result |
| --- | --- |
| Preview / register | 0.007111 / 0.007063, both OK |
| Verified scan | 120.878493, SUCCEEDED / complete / no diagnostics |
| Inventory | 18,658 files / 9,119,597,370 bytes, registered Base scope |
| Parser calls, cumulative | 19.770124 |
| Normalize calls, cumulative | 3.185993 |
| Publish call | 0.639517, attempted once / rejected / revision remains 0 |
| Full refresh | 376.037361, PARTIAL / source.refresh_not_published |
| Hero list / search | 0.005144 / 0.008686, PARTIAL / empty hero page / total unknown |
| Process working set / peak | 307,568,640 / 377,532,416 bytes (293.32 / 360.04 MiB) |
| Protected sample | 30 base hero Info/Art SHA256 values unchanged |

The remaining 231.563234 refresh seconds are uninstrumented orchestration,
Localization/resource observations and projections collectively; no per-function
attribution or standalone benchmark claim. Full regression ran concurrently.
These are observations, not approval of an unspecified performance threshold.
Nine incomplete domain files and exact diagnostics were reproduced on final code;
publication, actual hero detail and skin/Image Service acceptance remain BLOCKED.
No automatic push workflow run was returned for this exact product commit; no
manual rerun was requested and no CI success is claimed.

Local evidence SHA256 (not uploaded as game assets or paths): final service JSON
`b1c565ecaedf02e007abc48cadd85900b9cbf6bcb3f7ac80c9a70718c29027e3`;
whole regression log
`3bb54cfa0df2ebb66f3b3e8bc32d34dd6723fb3ba30bd9d55e60e33bef51f517`.

All-or-nothing Index publication, raw/provenance, source/Save read-only protection,
last-good revision and disabled unverified Workspace/Export/MCP gates remain.
No Main merge, release approval, CI rerun or billing change was performed.

