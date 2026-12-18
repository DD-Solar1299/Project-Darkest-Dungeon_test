# Project-Darkest-Dungeon_Viewer

다키스트 던전 1 **Data Viewer & Mod Tool**

- 원본 게임/모드 파일은 **읽기 전용**
- 편집은 Workspace / User Custom만
- 설계·계약: Notion · 구현: 이 저장소

## Status

| 항목 | 상태 |
|------|------|
| 문서 (Notion) | Hero 계약 등 Confirmed 진행 중 |
| 코드 | **폴더 스캐폴드만** (`feature/backend-scaffold`) — 로직 미구현 |

## Layout (Notion BE-HERO-001 정렬)

```text
src/
  main.py
  shared/           # models, types, constants
  backend/
    discovery/      # SourceDiscovery
    path_resolver/
    resource_resolver/
    parser/
    loader/
    normalizer/     # DataNormalizer
    index/
    localization/
    services/       # HeroService, WorkspaceService
    errors/
  frontend/         # app, views, components, runtime, resources
  app_config/
tests/
docs/
```

## Branch

- `main` — 초기 LICENSE/README
- `feature/backend-scaffold` — 본 스캐폴드 (비즈니스 로직 없음)

## Next (Notion Planned)

- BE-002 Models + File Discovery
- BE-003 darkest Parser (crusader sample)
- BE-004 HeroService Phase 1 API
