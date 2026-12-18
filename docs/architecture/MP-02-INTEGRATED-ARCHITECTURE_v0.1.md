# MP-02 — V1~V6 전체 아키텍처 및 논리 모듈 책임 통합 설계 v0.1
2026-12-06 KST | LOGICAL_DESIGN_REVIEW_COMPLETE / PHYSICAL_DESIGN_OPEN
사용자 지시 MP-02 진행. 기존 승인 V1 아키텍처 보존 및 V2~V6 논리 기능 배치. 신규 물리 모듈/호출 간선/REQ/AC/TV/코드 변경 승인 아님.

## 1. 권위 및 범위
- [MASTER-PLAN-001](https://app.notion.com/p/42ec68f5db4c81539054f0075a3a7709), [MP-01 종료 기록](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/829a3ce92ef8728689a7a1c28443433e4aedf360/docs/architecture/MP-01-AUDIT-CLOSURE_2026-12-06.md).
- [PLAN-02-02](https://app.notion.com/p/42cc68f5db4c8101865fd736a6b29421), [PLAN-02-03](https://app.notion.com/p/42cc68f5db4c8179ab63ccd03a317b53), [PLAN-02-04](https://app.notion.com/p/42cc68f5db4c81caa96ae875a181ecb7), [PLAN-02-10](https://app.notion.com/p/42dc68f5db4c8141b90af7b4fec43202). 최신 HB-U03, HD-U01/U02, D08-A/B 보완 우선. [ENV-06 고정본](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/0556db4f9af13310451b4e768351a3c40df53ca3/docs/architecture/ENV-06-LAYOUT.md)은 승인 이관 방향이며 실제 전체 트리 검사 아님.
- [V2 RESP](https://app.notion.com/p/42dc68f5db4c8128af90d744cd2f5d91), [V3 논리 PLAN](https://app.notion.com/p/42ec68f5db4c815f98c8d7e0d23a7691), [V4](https://app.notion.com/p/42ec68f5db4c8130a0ead38b5901524c), [V5](https://app.notion.com/p/42ec68f5db4c810987cee2117dcdb27b), [V6](https://app.notion.com/p/42ec68f5db4c818f8b91c0aefd37b154). 해당 JSON과 최신 승인 변경 세트는 증거 맵에 고정.
- [기계 판독 책임·추적 매핑](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/6b0c228cbe9bb8a9173f66dcd294f20974d39e93/docs/architecture/MP-02-ARCHITECTURE-RESPONSIBILITY-MAP_v0.1.json) — blob f00f113db3bedf0dfd752c028c677d8bce698ec0. 40개 기존 모듈 원문과 97개 허용 간선, 43개 후속 영역 및 507개 등록 ID(93+414), V2 별도 그룹 범위 포함. 별도 요구사항 인벤토리가 아니라 계획 참조 맵.

## 2. 시스템 경계
5계층(Presentation / Application / Domain / Infrastructure / Data Sources), Shared/Bootstrap은 공통 계약/DI 연결점이며 업무 계층 아님. Modular Monolith 유지; 신규 서버/마이크로서비스/엔진/DB/SDK 승인 없음. Qt 표시·실제 지원 엔진 구분. 물리 구현은 기존 ENV-06 이관 및 각 Detail Plan 검토.
```
Presentation: P01 AppShell | P02 Views | P03 Runtime display
                 | shared public contracts
Application: A01~A19 (V1) + V2~V4 logical capability candidates
                 | pure domain policies / ports
Domain: D01 Identity | D02 Evidence | D03 Game Rules
                 | adapter implementations (DI at X01)
Infrastructure: I01~I13
                 | S01 read-only sources / isolated owned outputs
Data Sources: Base, Local, Steam, Custom, Save (Save separate)
Research boundary: V5 engine / V6 external I/O (OFF, separate gates)
```
그림은 논리 책임과 데이터 흐름이며 모든 계층 간 직접 호출 허용 아님. V5/V6는 제품 핵심의 필수 의존성으로 두지 않음; 격리 실험 방식 및 배치/프로세스 경계는 검증 후 승인.

## 3. V1 모듈 책임 및 보완
| ID | 이름 | 기존 책임 | 허용 직접 대상 |
| --- | --- | --- | --- |
| P01 | AppShell / Components | UI 상태·공통 화면 | A01, A02, A05, A09, A10, A11, A19 |
| P02 | Viewer / Tool Views | 기능별 화면 | P03, A05, A06, A07, A08, A09, A10, A11, A12, A13, A14, A15, A16, A17, A18 |
| P03 | Runtime Adapter | 재생·해제 | A12 |
| A01 | SourceService | 출처 등록·검증 조율 | I01, A11 |
| A02 | ScannerService | 스캔 요청 조율 | I02, I12 |
| A03 | ParserService | 파싱 요청 계약 | I03 |
| A04 | IndexService | 갱신·정확 조회 | A02, A03, I04, I05, I06, I07, I12 |
| A05 | SearchService | 범위별 검색 | A04, A07 |
| A06 | ViewerService / Hero | 목록·상세 projection 및 영웅 기능 조율 | A04, A08, A12, A07, D03 |
| A07 | LocalizationService | 문자열 해석·번역 작업 조율 | I06, A13, I05 |
| A08 | RelationService | 직접·역참조 조회 | I05, D02 |
| A09 | NavigationService | UI route·복귀 결정 | 없음/공통 계약만 |
| A10 | FavoriteService / Pin | 등록·해제·고정 조율 | I11 |
| A11 | SettingsService | 설정 검증·적용 | I11 |
| A12 | ResourceService | 리소스 해석 계약 | I07, D03 |
| A13 | WorkspaceService | 복사·편집·저장·복구 조율 | I08, A14, A04 |
| A14 | ValidationService | 검증 실행·보고 | D03, I05, I08 |
| A15 | ModManagementService | 목록·diff·충돌·내부 순서 계획 | A04, A08 |
| A16 | ModCreationService | 구성·병합 계획·승인 staging | A13, A14, A08 |
| A17 | ModExportService | 출력 preview·승인 조율 | A14, I08, I09 |
| A18 | DocumentExportService | 문서 출력 조율 | A06, I10 |
| A19 | DiagnosticsService | 오류 조회·기록 계약 | I12 |
| D01 | Entity / Identity | ID·출처·revision 의미 | 없음/공통 계약만 |
| D02 | Relation / Evidence | 관계 의미·근거 구분 | D01 |
| D03 | Game Rules / Validation Policy | 검증된 게임 규칙·검증 판정 | D01, D02 |
| I01 | Discovery | 경로 탐색·정규화 | S01 |
| I02 | Scanner | 파일 열거·manifest 비교 | S01 |
| I03 | Parser | 형식별 원문 파싱 | S01 |
| I04 | Normalization | 후보를 공통 모델로 변환 | D01, D02 |
| I05 | Index / Relation Store | SQLite 저장·조회·관계 인덱스 | D01, D02 |
| I06 | Localization Adapter | XML/LOC/LOC2 읽기·지원 상태 | I03 |
| I07 | Resource Resolver / Runtime Metadata | 리소스 세트 탐색·메타데이터 | S01 |
| I08 | Workspace Adapter | 편집 파일·revision 저장·복구 | D01 |
| I09 | Mod Export Adapter | 검증된 출력 생성 | D01 |
| I10 | Document Writer | 지원 형식 직렬화 | 없음/공통 계약만 |
| I11 | Settings / Favorite Store | 앱 설정·즐겨찾기 저장 | 없음/공통 계약만 |
| I12 | Worker / Logging | 작업 실행·취소·진단 저장 | 없음/공통 계약만 |
| I13 | MCP Adapter | 외부 호출 권한·변환 | A01, A02, A04, A05, A06, A07, A08, A12, A13, A14, A15, A16, A17, A18, A19 |
| S01 | Data Sources | 원본 및 Save 참조 | 없음/공통 계약만 |
| X01 | Shared / Bootstrap | 공통 계약 및 구성 연결 | 없음/공통 계약만 |
- D01 A07 read/edit Protocol; A05 actual A04-only; A05→A07 max allowlist only
- D02 caller explicit RefreshSource through I12 fixed handler, no new direct edge
- D03 A16→A13 committed registry; no A13→A16
- HB-U03 A11/I11 app Build CRUD, P02 independent calls A06/A11, .ddbuild.json approved limited handling
- HD-U01/U02 A11/I11 app-owned comics/custom hero relations; A06/A08 no reverse call
- D08-A A11/I11 app translation reference/TM and internal mod plan; A07 and A15 independent
- D08-B A13/I08 approved Workspace serialization and image conversion, A14/D03 validation, P03 playback remains

기존 공개 Protocol·DTO, constructor DI, backend→frontend import 금지, domain 순수 정책, shared models→contracts 역의존 금지, bootstrap은 조립만. X01/ I12 복합 책임은 실제 import/dispatch 검증 시 분리. A05→A07은 최대 허용표에만 남고 현행 실행 A04-only. 모든 참조의 존재와 호출 허용을 구분.
 
## 4. 후속 버전 논리 책임 정의
아래 참조 모듈은 관련 기존 능력의 재사용/검토 후보이며, 호출자→피호출자 간선이나 개별 물리 소유자 확정이 아니다. 논리 신규 책임은 새 클래스/서비스/DB 수를 뜻하지 않는다. 실제 책임 할당·의존성 변경은 버전 Detail Plan의 명시 승인 및 검증 대상.
### V2
| 영역 | 등록 항목 | 논리 책임 | 기존 능력 참조 후보 | 보호 및 범위 |
| --- | ---: | --- | --- | --- |
| CSET | 24 | 공용 콘텐츠 설정·미디어 R002 | A06, A07, A08, A09, A12, A13, A14, A16, A17 | 공용 정의 편집/전문 소유 정의·참조 분리, 지원 필드만; A13 단일 쓰기 |
| RPT | 26 | Report/Save 집계·비교·챌린지 | A06, A08, A14, A18, D01, D03, S01 | Report/Save 독립 논리 책임 후보; Save 수동 RO, DocumentExport 별개 |
| EXP-CUR | 14 | 골동품 전용 문서 출력 | A06, A18, I10 | 공통 출력 projection/템플릿 재사용, Custom Mod Export와 분리 |
| CUR | 7 | 골동품 및 상호작용 조회 | A04, A06, A07, A08, A12, D02 | 실제 정의·출처·관계 및 대사 근거 유지 |
| QUIRK | 6 | 기벽 조회 및 관계 | A04, A06, A08, D02, D03 | 도감/전문 참조, 확인된 발동만 |
| MON | 5 | 몬스터 조회 및 출현 관계 | A04, A06, A07, A08, A12, D02 | Encounter 정의/참조 근거 구분 |
| CV | 11 | 전체 유형 도감 조회 | A04, A06, A07, A08, A12, A09 | RO 도감, CV-11 개별 원문 미확보; 공용 설정 별도 |

### V3
| 영역 | 등록 항목 | 논리 책임 | 기존 능력 참조 후보 | 보호 및 범위 |
| --- | ---: | --- | --- | --- |
| COM | 13 | 분석 snapshot·근거·가상 상태·작업 계약 | A04, A14, A19, D01, D02, I12, X01 | 분석 입력 고정/출처/revision, 가상값과 실제값 분리 |
| MA | 13 | 모드 구성·차이·충돌 분석 | A04, A08, A15, D01, D02 | 파일·데이터 비교와 근거; 자동 병합/설치 금지 |
| DRE | 15 | 정·역 관계 및 영향 분석 | A04, A08, D02 | 추론과 입증된 관계 분리; 참조 존재≠필수 선행 |
| GSE | 16 | 조건·순서·게임 규칙 연구 | A04, A08, D02, D03 | 실증 없는 규칙 확정 금지 |
| MTL | 16 | 모딩 기법 라이브러리 연구 | A06, A08, A11, A19, D02 | 기법·근거·revision·권리; 저장 위치 및 스키마 미확정 |
| CS | 22 | 가상 전투 계산 | A06, A08, D01, D03 | 실제 게임/Save 변경 금지; 공식 계산식 실증 |
| BA | 22 | 밸런스 비교·통계 | A04, A06, D01, D03, A18 | 분모·조건·계산 근거; 가상 비교 결과 |
| AMM | 24 | 고급 모드 관리 | A15, A04, A08, A14, A19 | 프로필/순서/동기화 계획과 실제 적용 분리; A05 기술 게이트와 혼동 금지 |
| BAA | 26 | 일괄 작업·가상 실행·승인 | A13, A14, A15, A16, I12, D03 | A0~A5 승인 경계, Dry-run→재검증→명시 승인; 예약/상주/무인 금지 |
| AL | 26 | 고급 번역 분석·후보·검수 | A07, A11, A13, A14, I06, I13 | 후보 자동 적용 금지, 보호 토큰/권한/외부 전송 분리 |
| PH | 26 | 수동 Save 기반 플레이 분석 | A06, A18, D01, D03, S01 | V2 Report/Save 계약 소비; PH-TV15 보류, 지속 수집 금지 |
| PERF | 24 | 내부 측정·Benchmark·회귀 | A19, I12, D03 | 측정/제품 기능 수락 분리, 게임 프로세스 계측 미승인 |
| NAV | 16 | 메뉴·Route·문맥 연계 | P01, P02, A09, A10, A11 | 기존 승인 메뉴 10/57, route/구체 상태 상세 별도 |

### V4
| 영역 | 등록 항목 | 논리 책임 | 기존 능력 참조 후보 | 보호 및 범위 |
| --- | ---: | --- | --- | --- |
| COM | 8 | 공통 창작 계획·지원 판정 | A16, A13, A14, A08, D01, D03 | 공통 창작 계획 유형, 기획≠실제 변경; 기존 Workspace |
| THM | 12 | 테마 기반 복합 콘텐츠 제작 | A16, A06, A08, A12, A13, A14, A17 | THM R002, 기존 형식 및 단일 승인 Workspace 출력; 새 DB/엔진 금지 |
| AIC | 12 | AI 콘텐츠 사전 생성 | I13, A07, A16, A13, A14 | 외부 MCP만 선택, 텍스트/구조 초안; 자체 Provider/Orchestrator/자동 비용 금지 |
| STY | 12 | 스토리·시네마틱·회고록 제작 | A16, A06, A08, A07, A12, A13, A14 | CM R002 완료 영상/내장 오디오, 기존 등록; 편집/인코딩/별도 동기화 제외 |
| SYS | 12 | 기존 형식 기반 상태·시스템 제작 | A16, A08, A13, A14, D02, D03 | SYS 조건·상태 표현 공통 소비; 신규 Save 필드/런타임 변수 금지 |
| ECO | 12 | 마을 경제 기획 | A16, A06, A08, A13, A14, D03 | 기존 시설/이벤트/자원 표현만; 신규 통화/엔진/정기 처리 V5 연구 |
| DUN | 12 | 던전·캠페인 제작 | A16, A06, A08, A13, A14, D03 | 기존 Quest/Encounter/검증 기법, 임의 실시간 재구성 금지 |
| UCT | 12 | 사용자 정의 구성형 제작 도구 | A16, A11, A13, A14, I12 | V3 BAA/템플릿 재사용, 정의 Import≠실행 권한, SDK/임의 코드 보류 |
| NAV | 4 | 창작 메뉴 및 기능 연계 | P01, P02, A09, A11 | 도구>모드 생성 내부 우선; 실제 Route/메뉴 수 미확정 |

### V5
| 영역 | 등록 항목 | 논리 책임 | 기존 능력 참조 후보 | 보호 및 범위 |
| --- | ---: | --- | --- | --- |
| COM | 5 | 엔진 연구 분류·보호·실행 승인 | A14, A19, D01, D03 | 정적/가상 우선, 권리·독립 승인, G14 OPEN |
| ENG | 5 | 엔진 접근 및 관측 후보 | A12, A19, D01, D02 | 허가 API/기존 형식 우선; DLL/ABI/로드 방식 미선정, 격리본만 별도 승인 |
| AI | 4 | 게임 실시간 대사 연구 | A07, A11, I13, A19 | 기존 MCP와 구별; 대사만, OFF/수동, 비용·전송·실행 승인 별도 |
| SYS | 4 | 신규 상태·지속성 연구 | D01, D02, D03, A14 | 임시 상태 우선, 실제 Save RO, 별도 저장/엔진 미승인 |
| ECO | 3 | 엔진 의존 경제 연구 | D01, D03, A14 | 신규 통화/주기 처리 지원 미확정; V4 기존 형식과 분리 |
| DUN | 4 | 동적 던전·캠페인 엔진 연구 | D01, D02, D03, A14 | 기존 V4 기획과 런타임 변화 구분, 재로드/복구 증거 |
| GFX | 10 | 게임 런타임 그래픽·표시 연구 | P03, A12, I07, A14 | V1 프리뷰와 실제 게임 렌더 분리; G11 대체 우선, 신규 재생 엔진 미승인 |

### V6
| 영역 | 등록 항목 | 논리 책임 | 기존 능력 참조 후보 | 보호 및 범위 |
| --- | ---: | --- | --- | --- |
| COM | 4 | 외부 I/O 분류·보호·승인 | A14, A19, D01, D03 | 기본 OFF; 연결/실행/전송/비용/보존/배포 별도 |
| BRG | 4 | 외부 Bridge 및 관측/수신/송신 | A19, D01, D02, I12 | 모의/허가 API 우선, V5 실제 관측 의존 시 기술 검증; MCP adapter와 동일시 금지 |
| EVT | 4 | 이벤트 매핑·조건·행동 후보 | D02, D03, A14, A19 | 인증/재전송 검사→후보→미리보기→독립 승인→실행 연구; 자동 재실행 금지 |
| G2G | 3 | 게임 간 데이터·경제 공유 | D01, D02, D03, A14 | 권위/방향/단위/revision; 단방향 모의 우선, 자동 덮어쓰기/지급 금지 |
| STR | 3 | 방송·후원 연동 | D02, A14, A19 | 입력 후보와 실제 동작·출력 분리; 별도 승인 |
| DEV | 3 | 외부 기기 및 IoT | D03, A14, A19 | 안전 범위/사용자 한도/긴급 정지 검증; 위해 기기 제외, 실제 출력 OFF |
| OPS | 3 | 연동 설정·감사·격리 검증 | A11, A14, A19, I12 | 비밀 최소화; 보존·권한·비용 별도, 실제 저장 위치 미확정 |

### V2 그룹 범위 별도 (93개가 전체 V2가 아님)
| 영역 | 기존 능력 참조 후보 | 책임 |
| --- | --- | --- |
| SCOPE/COM/DATA/REL | A01, A02, A03, A04, A05, A08, A14, D01, D02 | 출처/모델/공통 기능/특수 관계; 기존 서비스/검증 재사용 |
| HERO | A06, A11, A12, A13 | V1 영웅 6기능 유지 및 V2 적용 범위 확장 |
| MON/CUR/DUN/HAM | A06, A08, A12, A13, A14 | 전문 정의/참조·스킨·배치; 공용 정의는 CSET, 보상 예외 |
| CDX/CDX-SETTING | A06, A08, A09, A13, A14 | 도감 RO 및 도감 설정, 공용 Loot 독립 편집기 보류 |
| MM/MINT | A15, A14, A19 | 공식 매니저 연동 논리 경계 별도, 실제 적용 지원 미확정 |
| MC | A16, A13, A14, A17 | committed registry/구성·병합·분리·수동 패치 |
| LOC | A07, A11, A13, I06, I13 | 자료·번역·검수, LOC-014 보류 |
| RPT/EXP | A06, A18, I10, S01 | Report/Save 논리 후보 및 5 문서 계약, 수동 Save |
| MENU/RESP/TRACE/GATE | P01, P02, A09, A14, A19 | 49 메뉴/책임표/추적성/기술 게이트; G13~15 OPEN |

## 5. 핵심 실행 경계 및 충돌 방지
| 경계 | 설계 방향 |
| --- | --- |
| 조회 | A04가 승인된 snapshot 조율, A05 A04-only, A06 projection, A08 정/역 근거, A07 표시 fallback 분리. 별도 authoritative DB 금지. |
| 실제 게임 데이터 편집 | A13→I08 staging/commit, A14 검증, revision/권한 재검증. A16→A13 committed registry, A13→A16 금지. S01 RO, 신규 User Custom 최초 보관 acquisition 예외만 기존 계약. |
| 출력 | A17/I09 Custom Mod와 A18/I10 문서 분리. A17의 기존 검증/저장 snapshot 계약 사용; A17→A13 신규 호출 금지. 실제 설치·활성화 별도. |
| 사용자 앱 자료 | A11/I11 승인 범위의 가상 Build/관계/번역 자료/내부 순서 계획만. 다른 도메인의 새 저장 책임은 승인 전 가정하지 않음. |
| 분석/자동화/창작 | V3 분석·가상 결과/승인 작업, V4 기획·초안/기존 형식. 실제 변경은 승인 A13. 예약·상주·무인 적용 보류. |
| 미디어 | V1 P03 프리뷰, V2 CSET-012 R002 공용 리소스, V4 STY R002 완료 영상 등록, V5 게임 내 렌더 연구. 새 엔진/편집기 임의 도입 금지. |
| Save/Report | V2 수동 RO 및 ReportDataset, V3 PH 분석, V5 지속성 연구, V6 별도 관측 후보. PH-TV15 보류; 지속 수집/감시/새 Save 필드 금지. |
| AI/MCP | I13 승인 공통 계약만 호출, 기본 OFF. V4 사전 생성은 외부 MCP, V5 실시간 대사 별도 연구, V6 Bridge는 MCP와 동일하지 않음. 권리/전송/비용/실행 승인 분리. |
| 외부 시스템 | V6 모의→권리 확인 허가 API→실증; 인증/중복/미리보기/독립 승인, 자동 재실행/지급 금지. 기기 안전/긴급 중단 불명 시 차단. |

## 6. 버전 의존성 방향(논리 소비, 실제 호출표 아님)
V1 공통 기반 → V2 기존 형식 조회/편집/Report → V3 분석·연구 및 승인된 작업 → V4 기존 형식 창작. V5는 기존 형식 불충분/엔진 의존 증거가 있을 때만 연구 후보이며 V4 전체 선행 완료를 무조건 강제하지 않음. V6는 모의·허가 API 우선, DD1 엔진 관측/동작이 필요한 능력만 V5 ENG 기술 게이트 의존. 기존 제품 버전 개발 우선순위 V1→V2→V3→V4→V5→V6 유지. 뒤 버전 미지원은 앞 버전 실행을 막지 않도록 설계; 미구현 capability는 별도 지원 상태 표시. 실제 module graph는 MP-04/05 및 Detail Plan에서 확인. 
   
## 7. 구조 검증 및 판정
| 검사 | 결과 |
| --- | --- |
| V1 모듈/직접 호출 | 40/97, 위상 정렬 방문 40, 순환 0 |
| 후속 논리 영역 | 43 = V2 7 + V3 13 + V4 9 + V5 7 + V6 7 |
| 등록 ID 배치 | V2 93/93, V3 259/259, V4 96/96, V5 35/35, V6 24/24; 507/507. 영역 분류에 의한 참조 연결이며 개별 의미/물리 책임 확정 아님 |
| 등록 ID 누락/중복 | 버전별 0/0 |
| 기존 참조 모듈 미등록 | 0 |
| 신규 승인 물리 모듈/간선 | 0/0 |

V1 실제 code/import 및 dispatch/회귀 시험은 미수행. V2 G13~15, BL-R04 PARTIAL, BL-R05 82/16, IA-15 전역 실제 의존성, PH-TV15, V5 G14/V6 D06·D18, 7 위험+RIGHTS OPEN, 제품 NOT_RUN 유지. V4 8 R002 및 V2 CSET-012 R002 보존. Master Plan 전체 Review; MP-02 논리 설계 산출물 작성/구조 검토 완료, 물리 모듈 배치·호출 승인 및 제품 시험 아님. T04 FOUNDATION_COMPLETE_WITH_GATES 및 T05-01 진행은 TASKS-001 조회 기록이며 최신 CI 직접 검증 아님. V1 Tasks 계속 진행. 다음 MP-03 데이터 아키텍처(원본 권위·정규화·Index·snapshot·Workspace 데이터 경계), 이후 MP-04 관계/MP-05 서비스 상세 상위 계약. 코드/main 변경 없음.
