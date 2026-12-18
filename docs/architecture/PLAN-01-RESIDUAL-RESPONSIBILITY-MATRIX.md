# REM-07 responsibility and semantic overlap review
2026-12-04. 24 responsibility groups, not 24 unique features. AUD-D01–17 retained; first 17 correspond to prior audit. Additional seven candidate groups. No source ID deletion or merge. Shared implementation does not remove screen acceptance criteria. Logical service names from API-COM; unspecified concrete classes/engines are candidates.
| Group | Owner/boundary | Related requirement families | Shared responsibility | Distinct conditions/open |
|---|---|---|---|---|
| 01 | SourceService/ScannerService | COM-X01; MOD-002; CFG-02 | 등록/탐색 분리, 출처별 오류 | 게임 적용 순서 별도 |
| 02 | ParserService/IndexService | COM-X02/03/11; HDATA | raw/정규화/인덱스 분리 | 동일 ID 병합 금지 |
| 03 | ViewerService/HeroService | COM-X08; HERO; HL/HC/HV/HD | 공통 projection, 영웅 고유 데이터 확장 | 화면별 상세 조건 보존 |
| 04 | 공통 편집기/영웅 설정 | HSET-005; RES-01; MB-19 | 지원 공용 Effect/Buff 재사용, 영웅 소유 정의/연결 | v2 강제 이동 금지 |
| 05 | 공통 UI/Image Editor | HSET-CORE-007/008; SET-09/10 | 규격 기반 편집, Workspace 쓰기 | Atlas 변형 금지, GIF 직접 적용 제외 |
| 06 | ResourceService/RuntimeAdapter | HV; HS; HSET-010/014 | 공통 리소스/재생/해제 | 스킨 병합 전문 규칙 독립 |
| 07 | WorkspaceService Import | IMP; HSET-013; HS17; COM-X09 | 복사/충돌/항목별 결과 공통 | 전체 모드와 영웅 선택 복사 구분 |
| 08 | ValidationService | SET-04/05; MB-15/20; HS20; LOC-009 | 공통 실행/상태, 도메인 규칙 플러그인 후보 | 검증 범위/필수 규칙 보존 |
| 09 | WorkspaceService save/recovery | W; HSET-012; MB-13 | revision/저장/복구 단일 책임 | 가상 구성 저장과 게임 편집 분리 |
| 10 | ModExportService | EXPORT-001; MB-16; HSET-CORE-009; HS20; LOC-013 | 직접/통합 동일 최종 게이트 | 문서 출력 분리 |
| 11 | SearchService/FavoriteService | COM-X06; FAV; HL; LOC-021 | 검색 scope 공통, Pin/Favorite 독립 | 번역 검색 UI 및 Mod Manager 필터 유지 |
| 12 | LocalizationService | COM-X05; LOC; HSET-011 | 게임 문자열 해석/검증 재사용 | UI JSON 및 번역 자료 관리 별도 |
| 13 | RelationService | COM-X04; HD-U02; MB-05/06/14 | 직접/역참조/근거 공통 | 사용자 관계와 모드 의존성 별도 projection |
| 14 | NavigationService | NAV-001~006; COM-X07; MB-19; LOC-026 | 지원 route/복귀/문맥 | 미지원 안내, MCP 화면 이동 없음 |
| 15 | ModCreationService | MB-01; HSET-CORE-009; SET-07/08 | 명시 Workspace 저장 등록, upsert | 자동저장 및 가상 Build 제외 |
| 16 | MCP Adapter | COM-X10; MCP-001~015 | 동일 Backend, 권한/승인/revision | 별도 엔진 금지 |
| 17 | Hero 특수 메커니즘 | SM-010; HB; HD | 동일 근거 및 참조 재사용 | 도감 조회와 구성 가상 계산 분리 |
| 18 | ModManagementService/ModCreationService | MOD-003~005; MB-03/10/11; ADV-001/002 | 관리 상태/실제 적용과 제작 계획 분리 | 충돌 분석 공통 규칙 후보 |
| 19 | DocumentExportService | SDD-DOC-004; COM-AC11 | 공통 문서 모델/형식 출력 | Custom Mod 출력과 분리 |
| 20 | 역할군 메타 | HERO-010; HB-U01/U02; HSET-001 | 사용자 분류/가상 구성과 실제 게임 메타 분리 | 필드별 소유/저장 미확정 |
| 21 | DiagnosticsService | COM-X12; LG; MCP 로그 | 오류 코드/근거 공통 | UI 표시 언어 및 민감정보 제한 |
| 22 | SettingsService | CFG-01~09; W-01; MCP 설정 | 전역 정책 단일 기준 | 도메인 편집 설정 별도 |
| 23 | Hero 계산 | HB-002/006; HV-RANGE/RESULT; SM | 구성 계산 및 뷰어 결과 공유 후보 | 검증된 계산만, 실제 Save RO |
| 24 | 스킨 전문 병합 | HS12/15/20; HSET-014; ADV-003; MB-AC06 | 동일 영웅 슬롯/FX 전문 엔진 재사용 | 동률 충돌 차단, 미확인 호환 제외 |
## Alias and historical mapping
- ModBuilderService → ModCreationService explicit alias, no second implementation.
- data_type → entity_type logical field alias; no conflicting values.
- HB-011 → HB-U01/U02 + SM001–012 per approved Build source; preserve historical ID.
- HERO001–004 → HB001–004 source crosswalk; preserve other consumer requirements.
- HERO010 → HB-U01/U02 + SM group historical trace; HSET001 actual metadata separate; field mapping unresolved.
- MB19 historical forced Codex route superseded by RES02; HSET005 common editing RES01.
- ADV001–003 reuse existing MOD/MB/HS, ADV004 v2; no independent implementation.
- NEW001–014 checklist, MCP-D01–12 audit, not extra feature IDs.
- FAV004 absent; HERO-VIS originals unresolved. No inferred alias merges.
## Frontend/backend boundary
FE presentation, selection, interaction, navigation context and localized messages; BE source/parse/index/evidence/calculation/validation/write/export. Runtime adapter lifecycle shared, actual process placement pending. MCP calls same BE. No FE direct parsing or bypass writes.
## Remaining
Full per-ID semantic comparison of 1340 lexical entries, alias normalization with exact source, field-level HERO010, exact AC/TV, implementation duplicate inspection. NOT_RUN. No main/code/Figma change.
Sources: API-COM https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def; COMMON-HERO https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79; BUILD https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c; SETTING https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc; integrated inventory and AUD-DATA/API and AUD-D.