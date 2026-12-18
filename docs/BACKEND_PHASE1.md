# Hero Backend Phase 1 — Implementation Handoff (from Notion 05.07)

This file mirrors the official handoff so Backend work stays grounded in confirmed docs only.

## Purpose

Single place for **actual work list, input materials, completion conditions** when starting Hero Viewer Backend.

API field contracts live in Notion **06**. Tech rationale lives in **12**.

## Confirmed principles

- Use only real DD1 files + existing DDTools evidence.
- No guessed relations, no arbitrary data fabrication.
- Base Game / Local Mod / Steam Mod = **read-only**.
- Edits only on Workspace / User Custom copies.
- Frontend never parses game files; it consumes Backend-normalized data.
- Phase 1 Relation = Direct ID / actual file refs only, confidence **1.0**.

## Materials to check first

1. Notion 05.06 Backend Technical Notes
2. Notion 06 Interface Contract
3. Notion 12 Tech Decisions
4. Real inputs: Hero folder tree, info/art.darkest, skel/atlas/PNG, DDTools spine21 + renderer

## Implementation order (summary)

1. **File Discovery** — SourceType roots, existing files only
2. **Parser / Loader** — info, art, tree, skel meta
3. **Normalize / Data Processing** — HeroData with Service-owned default_skin_id
4. **Hero Service** — list/detail/skin/skill/action/related/spine resources
5. **Spine Resource / Runtime** — SpineResourceSet + 2.1.25/2.1.27
6. **Bone / Playback** — time-based; bone min fields; path prepared
7. **Related Files** — FileRef read-only
8. **Workspace Import** — WorkspaceService only; skip-by-default conflict policy

## Phase 1 completion criteria

All of the following possible:

- Real Hero file discovery
- info/art parsing
- HeroData normalization
- Hero list + single get
- Skin / Portrait query
- Skill / Action query
- Related File query
- SpineResourceSet provision
- Default Skin rule applied by Service
- Bone data path ready
- Time-based Playback path ready
- Workspace Import separated from HeroService

## Related Notion pages

- 05.01 Architecture (BE-HERO-002 modules)
- 05.02 File Discovery
- 05.03 Parser / Loader
- 05.04 Data Processing
- 05.05 Service Implementation (BE-HERO-001 Confirmed v1)
- 05.06 Technical Notes
- 05.07 This handoff
- 06 Interface, 07 Data Flow, 12 Tech Decisions
