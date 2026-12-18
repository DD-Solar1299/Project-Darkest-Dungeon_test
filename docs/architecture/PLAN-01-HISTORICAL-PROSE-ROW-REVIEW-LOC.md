# Localization historical prose row review
Historical Draft: https://app.notion.com/p/418c68f5db4c814c8d44ef3dd9312fad ; current Draft: https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8 ; UI Master https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1 ; confirmed DEC https://app.notion.com/p/424c68f5db4c816d9a5ae61032342277 ; confirmed Name https://app.notion.com/p/424c68f5db4c8146a765c7e18efce99e ; common https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79 . Approval categories identify documentary evidence, not independent chat verification. CURRENT_BASELINE does not promote Draft. No code/test or status promotion. Partial is a management gap, not confirmed functional omission.
{"counts":{"RETAINED":10,"NON_REQUIREMENT":4,"EXPANDED":1,"PARTIAL":1,"SUPERSEDED":4,"UNRESOLVED":2,"RELOCATED":2},"approval":{"CURRENT_BASELINE":10,"HISTORY_ONLY":4,"HISTORICAL_DECISION":4,"OPEN":2,"HISTORICAL_APPROVAL":3,"LEGACY_CONFIRMED":1}}
| Row | Historical clause | Approval basis | Current correspondence | Disposition | Gap/note |
|---|---|---|---|---|---|
| LOC-P001 | CFG-03 L-01\~27 우선. UI 언어와 게임 언어 독립. UI 누락 영어→내부 키; 게임 누락 선택 언어→참조 언어→영어→data\_id, 중복 단계 생략. 기존 단일 ID fallback은 최종 단계로 해석. UI 파일 최신 수정 시각 우선/중복 차단/검증 후 전환, 게임 번역 충돌에는 적용 금지. 게임 번역 편집은 Workspace만; User Custom 보관본 직접 편집 금지. 번역 도구 독립 검색, 공통 LocalizationService 재사용 방향. 영웅 기본 이름 표시 번역과 원문 분리 유지. | CURRENT_BASELINE | INT-06; CFG-03 L-01~27; UI Master 독립 검색; COMMON-HERO §10; LOC v1.1 기존 기준 | RETAINED | UI/게임 fallback 분리, UI 파일 충돌 정책은 게임에 적용 금지; 공통 원문 우선. LOC v1.1 자체에는 UI 세부 규칙이 축약됨. |
| LOC-P002 | 근거: <mention url="https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1">UI-MASTER-001 — 프로그램 전체 UI 프레임 — v1.1</mention> 및 <mention url="https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79">COMMON-HERO-001 — 영웅 공통 데이터·서비스 설계 — v2.0</mention>. 기존 ID·버전·승인·검증 상태 유지. 최신 사용자 확정 사항만 우선 적용하며 서비스 명칭/구현 방식은 설계 후보. 기존 이력은 보존한다. | HISTORY_ONLY | INT-06; v1.1 변경 이력 | NON_REQUIREMENT | 출처 및 승인 상태 유지 기록 |
| LOC-P003 | 다국어 텍스트 탐색·비교, 누락 ID 탐지, 번역 후보 및 검토 후 출력 요구를 정의한다. | CURRENT_BASELINE | LOC-003~013,021~027; v1.1 목적 | EXPANDED | 탐색/비교/누락/후보/검수 출력 유지 및 확장 |
| LOC-P004 | LOC-001\~004, 한국어/영어/기타 언어, 다른 Source·loc2·게임 설정 기반 참조. | CURRENT_BASELINE | v1.1 기존 기준 LOC-001~004; LOC-015~020; CFG-03 L-14~20 | RETAINED | 기존 ID 유지; 실제 형식 검증 별도 |
| LOC-P005 | 자동 생성 후보는 사용자 검토를 거쳐 저장한다. | CURRENT_BASELINE | LOC-008/013; v1.1 알고리즘 및 수용 기준 | RETAINED | 사용자 검수 후 Workspace 저장 |
| LOC-P006 | - 요구사항과 실제 구현 여부를 구분한다. | CURRENT_BASELINE | v1.1 목적 및 상태; CL-A; 검증 및 수용 기준 | RETAINED | 명세와 구현 분리 |
| LOC-P007 | - 원본 자료 근거와 관련 문서 ID를 명시한다. | CURRENT_BASELINE | LOC-019/025; v1.1 기존 기준 및 문맥 분석 | RETAINED | 출처 및 근거 보존; 문서 ID 추적은 PLAN-01 |
| LOC-P008 | - 입력, 처리, 출력, 제약·우선순위 및 수용 기준을 문서 종류에 맞게 구체화한다. | CURRENT_BASELINE | v1.1 기능표 및 수용 기준; CL-A | RETAINED | 입력/처리/출력/우선순위 명시; 개별 AC 연결 별도 |
| LOC-P009 | - 변경 시 문서 버전과 변경 이유를 기록한다. | CURRENT_BASELINE | v1.1 변경 이력; PLAN-001 | PARTIAL | 개별 요구사항 revision 및 변경 이유 필드 미완 |
| LOC-P010 | - v1.0: 기존 자료에서 주제·문서 역할을 분리한 최초 이관 초안. | HISTORY_ONLY | v1.1 변경 이력 | NON_REQUIREMENT | 최초 이관 이력 |
| LOC-P011 | - UI 기본 언어에 해당하는 표시 문자열이 없으면 해당 <code>data_id</code>를 fallback으로 표시한다. | HISTORICAL_DECISION | INT-06; CFG-03 L-10/18 | SUPERSEDED | UI 영어→내부 키; 게임 선택→참조→영어→data_id. 기존 단일 fallback 대체 |
| LOC-P012 | - 데이터 ID와 Localization ID가 중복 또는 충돌할 경우 Source와 원본 파일을 표시하며 ID를 무단으로 바꾸지 않는다. | CURRENT_BASELINE | v1.1 기존 기준; LOC-009/019/020; CFG-03 L-19/20 | RETAINED | 출처/파일/ID 보존; 정상 복수 대사 구분 |
| LOC-P013 | - 번역 후보를 자동 생성하더라도 사용자 검토 후 저장 및 Export한다. | CURRENT_BASELINE | LOC-008/013; 검증 및 수용 기준 | RETAINED | 검수 후 저장/Export; 별도 Export 승인 공통 정책 |
| LOC-P014 | - Base Game·Steam·Local은 읽기 전용, Workspace 또는 User Custom 복사본에서만 편집. | HISTORICAL_DECISION | INT-06; v1.1 기존 기준 | SUPERSEDED | User Custom 보관본 직접 편집 금지; Workspace만 |
| LOC-P015 | - 프로그램 자체의 .txt 언어 파일 등록 요구(REQ-GLOBAL-001)와 DD1의 .loc2 Localization 관리는 분리한다. .txt의 실제 문법은 미확정. | HISTORICAL_DECISION | CFG-03 L-03; v1.1 기존 기준 | SUPERSEDED | TXT 등록안 JSON UTF-8로 대체; UI와 게임 파일 분리 유지 |
| LOC-P016 | - 실제 loc2 키-문자열 매핑, 한국어 버전 차이와 기존 문자열 보존, 여러 Source 동일 ID 처리의 확정 규칙. | OPEN | LOC-009/010/011/019/020; XML 처리 기준 | UNRESOLVED | 기존 번역 보존 명세 유지; 실제 키/Hash/복수 대사 매칭 및 출처 충돌 검증 미완 |
| LOC-P017 | - 데이터 ID의 현지화 값이 아예 없을 때 Source·다른 언어·게임 데이터에서 후보를 만드는 우선순위. | OPEN | LOC-004/018/020; 알고리즘 초안 | UNRESOLVED | 표시 fallback과 생성 후보 우선순위는 별개; 후보 충돌 우선순위 미확정 |
| LOC-P018 | 출처: 원본 LOC-001\~004, 통합 요구사항 v1.0 §8, 개발 계획 B-07. | HISTORY_ONLY | v1.1 기존 기준; 원문 LOC-001~004 | NON_REQUIREMENT | 출처 기록; 통합 요구사항 §8/B-07 독립 원문 재조회 미수행 |
| LOC-P019 | - 프로그램 UI 언어 파일과 DD1 게임 .loc2는 분리 유지. | HISTORICAL_APPROVAL | DEC-UI-002; v1.1 기존 기준; CFG-03 | RETAINED | UI/게임 분리 |
| LOC-P020 | - 언어 선택 Dropdown에 UI 언어 파일 드롭 → 검증·등록 성공 시 해당 언어로 자동 전환. | HISTORICAL_APPROVAL | DEC-UI-002; UI Master 언어 설정; CFG-03 L-06/11 | RELOCATED | 검증 등록 성공 후 자동 전환; 실패 기존 언어 유지 |
| LOC-P021 | - 언어 설정에서 영웅 기본 이름의 언어별 표시 번역(예: Reynauld → 레이널드)을 수정 가능. 원문 기본 이름은 보존. | LEGACY_CONFIRMED | DATA-HERO-NAME-001; DEC-UI-002; COMMON-HERO §10 | RETAINED | 표시 번역 편집, 원문 보존 |
| LOC-P022 | - 상태바 사용자 표시 문구는 선택한 프로그램 UI 언어에 맞춰 갱신. | HISTORICAL_APPROVAL | DEC-UI-002; UI Master 상태바/언어 설정 | RELOCATED | 선택 UI 언어에 따라 상태바 문구 갱신 |
| LOC-P023 | - 언어 파일 .txt 문법, 누락 번역 fallback, 중복 언어 코드 처리 방식은 미확정. | HISTORICAL_DECISION | CFG-03 L-03/10/11/18 및 INT-06 | SUPERSEDED | TXT→JSON; UI fallback/중복 정책 현행 우선; 언어 충돌 T-06 동률 기존 유지/신규 적용/취소 선택. 게임 번역 충돌에는 적용 금지 |
| LOC-P024 | 영웅 이름 데이터: <mention url="https://app.notion.com/p/424c68f5db4c8146a765c7e18efce99e">DATA-HERO-NAME-001 — 영웅 기본 이름·표시 번역 기준 — v1.0</mention>. 확정 기록: <mention url="https://app.notion.com/p/424c68f5db4c816d9a5ae61032342277">DEC-UI-002 — UI·검색·즐겨찾기 확정 결정 — v1.0</mention>. | HISTORY_ONLY | DATA-HERO-NAME-001; DEC-UI-002 | NON_REQUIREMENT | 참조 문서 기록 |
2026-12-04 독립 원문 재대조: UI Master 언어 충돌 T-06에서 수정 시각 동률 선택 규칙을 확인하여 LOC-P023 note를 정정했다. [조건별 재검사](PLAN-01-SUPERSESSION-RECHECK.md).
