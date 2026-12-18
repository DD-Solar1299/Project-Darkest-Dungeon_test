# Backend Phase 1 — Work Status

Last updated from Notion **05.07 — Hero Backend 작업 지시 및 필요 자료** (2026-11-05).

Legend:

- `[TODO]` — must implement for Phase 1
- `[NEEDED]` — required input / decision / sample data before coding can finish
- `[OUT]` — explicitly out of Phase 1
- `[REF]` — reuse / verify against existing DDTools 0.2.0

---

## 0. First materials Backend AI must check

| Item | Status |
|------|--------|
| Notion 05.06 — Backend Technical Notes | `[NEEDED]` fetch & align |
| Notion 06 — Interface Contract (Request/Response/Error) | `[NEEDED]` |
| Notion 12 — Tech Decisions (Runtime / Overlay / Playback / Skin) | `[NEEDED]` |
| Real DD1 `heroes/{id}/` tree (info / art / anim / fx / skins) | `[NEEDED]` local install path |
| `{hero}.info.darkest`, `{hero}.art.darkest` samples (e.g. crusader) | `[NEEDED]` |
| `.skel` / `.atlas` / skin PNG | `[NEEDED]` |
| DDTools 0.2.0 `installation.py`, `spine21.py`, `web/renderer.js` | `[REF]` under artifacts/이전 프로그램 소스 |

---

## 1. Implementation order & completion conditions

### STEP 1 — File Discovery  `[TODO]`

- [ ] Hero root + SourceType path discovery (`base_game` / `local_mod` / `steam_mod` / `user_custom` / `workspace`)
- [ ] Register only **existing** files into Index
- [ ] Track relative path, absolute path (when possible), `file_type`, `source`, `exists`

**Done when:**

- Can find info / art / anim / fx / skin / portrait related files under a Hero folder
- Never invent fake paths for missing files

**NEEDED:** confirmed game install root detection (reuse DDTools `game_root` pattern).

---

### STEP 2 — Parser / Loader  `[TODO]`

Parse targets:

- [ ] `.info.darkest`
- [ ] `.art.darkest`
- [ ] Hero folder tree
- [ ] Spine `.skel` **meta only** (version, animation_names, bones list presence)

Extract:

- Hero ID, Combat Skill ID / level, art icon/anim/fx keys
- Weapon / Armour (if present)
- Real skin folders, real action / animation names
- Spine `animation_names` when parseable

**Done when:** Frontend does not need to read original files; `raw_data` is preserved.

**OUT:** inventing skill↔animation links by name similarity.

---

### STEP 3 — Normalize / Data Processing  `[TODO]`

Minimum `HeroData` shape (see `backend/models/hero.py`):

- record_id, data_id, source, localization, default_skin_id
- portraits, skins, combat_skills, actions, weapons, armours
- art_resources, related_files, raw_data, user_changes

Rules:

- [ ] `default_skin_id` decided by **Service**, not Frontend guess
- [ ] `skins[].is_default` true only for the matching id
- [ ] Portrait = `{hero}_portrait_roster.png` inside that skin folder

---

### STEP 4 — Hero Service  `[TODO]`

Minimum API surface (signatures in `backend/services/hero_service.py`):

- get_hero_list / get_hero / get_hero_by_data_id
- get_hero_portraits / get_hero_skins / get_hero_combat_skills
- get_hero_actions / get_hero_art_resources / get_related_files
- get_spine_resources(record_id, action_key, skin_id?)

**Done when:** list, detail, skin/action/skill, related files, spine preview resources all work on real data.

---

### STEP 5 — Spine Resource / Runtime support  `[TODO]`

`SpineResourceSet`: skel, atlas, texture, fx_skel, fx_atlas, fx_texture, animation_names[], spine_version

- Runtime target: Spine **2.1.25 / 2.1.27**
- Prefer reuse/adapt of existing WebGL renderer path
- Backend supplies paths + meta; actual pose evaluate is Runtime area

**NEEDED:** real `.skel` load test on installed game data.

---

### STEP 6 — Bone / Playback  `[TODO]` path only in Phase 1

Support surface (time-based, not frame-index API):

- Bone overlay data: name, wx, wy, length, world_rotation
- Play / Pause / Stop / Reset / Loop / Speed / Timeline Seek / Horizontal Flip

Previous/Next Frame only when fixed Δt or keyframe time list exists.

**NEEDED:** alignment with Notion 12 tech decisions + 05.06 notes.

---

### STEP 7 — Related Files  `[TODO]`

- [ ] `get_related_files(record_id)` → read-only `FileRef[]` only
- No original-file write API

---

### STEP 8 — Workspace Import  `[TODO]` (separate service)

- **Do not** put File Drop API inside HeroService
- Flow: Viewer Drop → `WorkspaceService.import_files` → conflict policy → Index refresh → UI

Phase 1 conflict policy: default **skip + notify**; overwrite only after explicit UI confirm.

---

## Phase 1 OUT of scope `[OUT]`

- Vector Overlay arbitrary implementation
- Synthetic Vector data with no DD1 evidence
- Skill ↔ Animation linking by name similarity only
- Fake Relation generation
- Direct modification of Base / Local / Steam originals
- Mixing Workspace Import inside HeroService

---

## Remaining verification `[NEEDED]`

1. Real game-install `.skel` runtime load test
2. Localization key → display string mapping evidence
3. PySide6 + QWebEngineView package size / license check
4. Final Source Manager paths + Workspace / User Custom storage location

---

## Report format after work (Backend AI)

### 완료
- Implemented items
- Files / evidence actually checked
- Test results

### 보류
- Items that cannot be confirmed with current materials
- Extra files or info required

### 변경 제안
- Frontend contract changes needed
- Conflicts with existing docs

**Important:** Do not finalize by guessing. Insufficient evidence → 보류.
