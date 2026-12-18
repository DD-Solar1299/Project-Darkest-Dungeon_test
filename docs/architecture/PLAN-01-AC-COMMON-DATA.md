# PLAN-01-08-B — Data and common service AC mapping (Draft)
기준: DATA-001 v1.0 (418c68f5db4c8120805ec33a3a862dad), API-COM-001 최종 승인 및 논리 계약 (418c68f5db4c818c96ecf0c0581f5def), DATA-002 (418c68f5db4c813d9fb7ddcec37d12e0), SDD-DATA-001 FIN, SDD-DS-001 FIN, SDD-VIEW-001 FIN, SDD-TEST-001, COMMON-HERO-001 공통 분리. GitHub PLAN-01-TRACEABILITY-COMMON.md @ca196c8786e68841313daafb2b70a24c050dbfd9 대조. 기존 COM-AC01~12 승인 유지, 아래 시험 시나리오는 후보이며 모두 미실행. 각 행은 합성 fixture 또는 DATA-002 기록 표본을 입력으로 사용; 실제 게임 파일 재검증 아님. AC ID는 신규 시험 식별자이지 요구사항 ID가 아님. A의 P/L/Q/VIEW 및 E/D 소유 항목은 중복 집계 금지.
| 후보 ID | 원문 ID/계약 | 사전 조건 및 입력 | 기대 결과 | 예외/보류 | 기존 COM-AC 관련 |
|---|---|---|---|---|---|
| AC-B-001 | DATA-001 RecordID/DataID | 두 출처에 crusader 등록 | 별개 RecordID, 동일 DataID 보존 | 출처 생략 조회는 후보; 임의 선택 금지 | 01 |
| AC-B-002 | DATA-001 DataRecord | 필드 일부 없는 레코드 정규화 | 유형·ID·출처·원문·참조 보존, 미확보 null/생략 | 0과 누락 혼동 금지 | 12 |
| AC-B-003 | DATA-001 RawData/UserChanges | Workspace에서 값 변경 | 원문과 변경값 분리 | 원본 SHA256 불변 | 05 |
| AC-B-004 | API RecordRef | 같은 ID의 두 RecordRef 조회 | 정확한 출처 및 revision 참조 | entity_type/data_type 불일치 거부 후보 | 01/07 |
| AC-B-005 | API SourceRef | 같은 유형의 두 등록 루트 | 각 source_id 및 상태 구분 | Save 별도 RO | 01/05 |
| AC-B-006 | API FileRef | 동일 상대 경로 두 루트, 하나 삭제 | 출처별 참조 및 exists 구분 | 절대경로 외부 노출 제한 | 12 |
| AC-B-007 | API Query | 필터 미지정과 빈 선택 비교 | 두 조건 구분, scope 유지 | 빈 선택 전체 조회 금지 | 03 |
| AC-B-008 | API Result | 정상 빈 목록/부분 실패/전체 실패 호출 | 결과와 검증 상태 분리 | 가짜 값 금지 | 12 |
| AC-B-009 | API Page | 동률 레코드 여러 페이지 조회 후 index 변경 | 안정 정렬, 중복 방지, 변경 시 재조회 | stale cursor 처리 방식 보류 | 01/07 |
| AC-B-010 | API ChangePreview | revision r에서 미리보기 후 r+1 변경 | 승인 전 쓰기 없음, stale 거부 | 승인 재사용 차단 | 07 |
| AC-B-011 | API NavigationContext | 검색·필터·스크롤 상태에서 이동/복귀 | 이전 상태 복원 | MCP 호출은 UI 이동 없음 | 04 |
| AC-B-012 | API Evidence | 직접 파일 참조와 AI 제안 입력 | 근거 유형 및 위치 구분 | 제안 자동 확정 금지 | 12 |
| AC-B-013 | SRC-001 | 기본 게임 및 DLC 루트 스캔 | Base Game과 DLC 문맥 보존 | 설치 판별 미확정 | 02 |
| AC-B-014 | SRC-002 | 로컬 모드 두 개, 하나 메타 누락 | 재귀 탐색, 누락 상태 표시 | 정상 모드 유지 | 02 |
| AC-B-015 | SRC-003 | Steam 라이브러리 두 개 및 삭제된 모드 | 출처별 Workshop ID, 삭제/실패 구분 | 탐색 알고리즘 검증 필요 | 02 |
| AC-B-016 | SRC-004 | 사용자 지정 파일/폴더 등록 | User Custom 출처 조회 | 편집은 Workspace만 | 05 |
| AC-B-017 | COM-X01 / ScannerService | 동일 파일명 DLC/feature/mode 및 두 출처 스캔 | 상대경로와 문맥 보존 | 중첩/실경로 중복 및 탈출 차단 | 02/05 |
| AC-B-018 | COM-X02 / ParserService | 반복 필드, 인용 문자열, 복수 값, 빈 값, 미지원 토큰 파싱 | raw·정규화 후보·근거·진단 분리 | 미지원 값 추측 금지, 정상 파일 유지 | 12 |
| AC-B-019 | DATA-002 info/art | smite info 레벨 0~4 및 art ID 연결 | ID 기준 연결, 레벨 및 아이콘 문자열 보존 | 순서 기반 연결 금지 | 12 |
| AC-B-020 | DATA-002 effect/buff | break_guard 복수 effect 및 buff_ids | 모든 참조 보존, 실제 대상 근거 연결 | 누락/복수 후보 구분 | 01/12 |
| AC-B-021 | DATA-002 launch/target | divine_grace launch 43 target @4321 | 원문 토큰 및 검증 상태 보존 | 엔진 검증 전 의미 확정 금지 | 12 |
| AC-B-022 | COM-X03 / IndexService | 동일 data_id 복수 출처 resolve 및 정확 record_id get | 후보 또는 정확 레코드 반환 | Override 임의 적용 금지 | 01 |
| AC-B-023 | COM-X04 / RelationService | 직접 참조와 역참조, 사용자/AI 제안 혼합 | 근거 및 방향 분리 | 존재하지 않는 관계 생성 금지 | 04/12 |
| AC-B-024 | COM-X05 / LocalizationService | 선택 언어 누락, 참조 언어 존재; 이후 모두 누락 | 선택→참조→영어→DataID, 실제 언어/근거 표시 | 파싱 실패와 누락 분리, UI 번역 별도 | 03/12 |
| AC-B-025 | COM-X06 / SearchService | 같은 검색어 Global/Favorite/Viewer/Translation 호출 | scope 및 출처 필터 유지 | 모드 관리 독립 필터, 빈 선택 보존 | 03 |
| AC-B-026 | COM-X07 / NavigationService | 메뉴 재배치 후 RecordRef 이동/복귀 | 정확한 대상 및 이전 상태 복원 | 미구현 안내, 가짜 화면 금지 | 04 |
| AC-B-027 | COM-X08 / ViewerService | 정상/누락/오류/미지원 레코드 상세 조회 | Basic/Source/Raw/Localization/UserChanges/Related 및 상태 구분 | 원본 직접 파싱 금지 | 12 |
| AC-B-028 | COM-X09 / Workspace/Validation/Export | 원본 쓰기 및 미승인 출력 요청 | 거부, 원본 불변 | 상세 E 참조 | 05/08 |
| AC-B-029 | COM-X10 / MCP Adapter | OFF 및 UI/MCP 동일 조회 | OFF 거부, 허용 조회 동일 근거 | 상세 E 참조 | 09/10 |
| AC-B-030 | COM-X11 / IndexService | 한 파일 변경·삭제·실패 후 refresh | 관련 데이터 갱신, 오래된 결과 표시 | 정상 인덱스 보호 | 02 |
| AC-B-031 | COM-X12 / verification | 폴더만 확인된 리소스 검증 기록 | 폴더/파일/엔진/구현 상태 독립 | 미실행 통과 금지 | 12 |
| AC-B-032 | NAV-001 | 구현된 관련 Viewer 선택 | 등록 목적지 이동 | v2 상세 강제 구현 금지 | 04 |
| AC-B-033 | NAV-002 | 동일 ID 두 출처 중 하나 선택 | 정확 record_id 자동 선택 | 이름 기반 선택 금지 | 01/04 |
| AC-B-034 | NAV-003 | 미구현 목적지 호출 | 안내 또는 비활성 | 미확인 관계와 구분 | 04 |
| AC-B-035 | NAV-004 | 검색 및 선택 후 이동·복귀 | 검색/필터/정렬/스크롤/선택 복원 | 미저장 이탈 확인 | 04 |
| AC-B-036 | NAV-005 | 두 Viewer에서 동일 연결 컴포넌트 사용 | 공통 route 계약 재사용 | 대상 구현과 분리 | 04 |
| AC-B-037 | NAV-006 | 근거 없는 관계 선택 | 특정 데이터 이동 금지 | AI 제안 자동 연결 금지 | 04 |
| AC-B-038 | VIEW-COM-001 | 복수 출처 목록 정렬 | 이름/ID/Source 정렬 | 동일 ID 보존 | 01 |
| AC-B-039 | VIEW-COM-002 | 출처별 Pin 등록 후 재조회 | 일반/고정 구분, 유지 가능 구조 | Favorite 독립; 저장 형식 보류 | 01 |
| AC-B-040 | VIEW-COM-003 | Name/ID/Localization 검색 | 조건에 맞는 결과 | scope 유지 | 03 |
| AC-B-041 | VIEW-COM-004 | 선택 Record 상세 요청 | 원문·변경값·관련 데이터 분리 | 누락 상태 구분 | 12 |
| AC-B-042 | VIEW-COM-005 | 근거 있는 관련 Record 선택 | 정확한 route 반환 | 미구현/미확인 구분 | 04 |
| AC-B-043 | API SourceService | 복수 설치 후보 발견 후 등록/검증 | 후보와 상태 반환, 설정만 변경 | 원본 쓰기 금지 | 02/05 |
| AC-B-044 | API FavoriteService / Pin | 메뉴 및 레코드 등록 후 재클릭 | 등록/해제 및 상태 동기화 | Pin 독립, A 참조 | 01 |
| AC-B-045 | API SettingsService | 유효/잘못된 설정 patch 적용 | CFG 정책 검증 및 적용 결과 | 비밀정보 제외, A 참조 | 12 |
| AC-B-046 | API ResourceService | smite anim/FX FileRef 및 누락 PNG 조회 | 실파일 참조 및 지원 상태 | 파일 존재와 재생 성공 분리 | 12 |
| AC-B-047 | API RuntimeAdapter | 지원 리소스 재생 후 해제 | 재생/해제 책임 분리 | Spine 호환 미검증, 가짜 성공 금지 | 12 |
| AC-B-048 | API DiagnosticsService | 같은 원인 오류 반복 및 해결 | 코드/표시 메시지/근거 분리 | 민감정보 제거, A LG 참조 | 12 |
| AC-B-049 | API ModManagementService | 동일 ID 모드 비교 | 차이 및 충돌 후보 반환 | 실제 적용과 분리, D 참조 | 01 |
| AC-B-050 | API ModCreationService | 병합 preview 및 승인 staging | 새 Workspace, 입력 불변 | ModBuilderService 별도 구현 금지, D/E 참조 | 06/07 |
| AC-B-051 | API DocumentExportService | 동일 dataset 네 형식 요청 | PPTX/XLSX/DOCX/TXT 일관성 | PDF/MD 제외, D 참조 | 11 |
| AC-B-052 | API error contract | 없는 ID/복수 후보/잘못된 경로/권한 거부/취소 각각 호출 | 오류 의미 구분, 빈 정상 목록과 분리 | 구체 코드명 후보, 원본 불변 | 12/05 |

## 승인 AC 연결
COM-AC01~12 전부 위 행에 참조. COM-AC06/07/08/09/10/11의 전체 실행 시나리오는 D/E 소유. AC-G01~05/10/15 관련; 그룹 AC는 개별 후보 승인으로 간주하지 않음.

## 기술 검증 / 미확정
- TV-H01~06 DATA-002 기록상 부분 확인: info/art, 위치 토큰, 효과 참조, 리소스 존재, DLC 중첩, XML/LOC2 존재. 실제 파서/엔진/재생 미실행. TV-H07~09 미실행 또는 구현 이후.
- PLAN-03: SourceID/RecordID 영속화, 실제 경로 안전 및 GOG, 파일 포맷/인코딩, DD1 Override/로드 순서, LOC2 바이너리, 변경 감지/SQLite FTS5 및 성능.
- PLAN-04: DTO 타입/직렬화, 오류 코드, cursor, IPC/내부 호출, 스레딩/캐시, revision 및 서비스 경계. 실제 시그니처 미확정.
- PLAN-05/07: RouteRegistry 저장, Pin 저장, Spine 버전/Atlas/FX/해제, HeroRecord/HeroData projection, 레벨 매핑 및 기본 스킨 fallback 검증. DATA-001의 스킨 정렬 규칙을 게임 규칙으로 확정 금지.
- PLAN-06/08/09: 저장 원자성/Import 복구, 패키징, MCP 인증/권한 및 문서 출력. D/E 상세 매핑.
- 최신 API 승인 문구 우선: 공용 Effect/Buff 편집을 v2 도감 설정으로 강제 이동하지 않음; 과거 DataID 직접 fallback 대신 선택→참조→영어→DataID. 즐겨찾기 해제 확정. 기존 문서 변경 없음.
- 잔여: API Mod Builder 세부 17 호출 및 8 타입은 D/E에서 개별화; HeroData 하위 필드 C; 오류별 세부 케이스와 무번호 계약의 의미 중복 및 인벤토리 전수 대조 F. 본 파일은 52 시험 후보 행이며 실제 고유 요구사항 수 아님.
