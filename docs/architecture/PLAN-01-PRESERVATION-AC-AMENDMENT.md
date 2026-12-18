# PLAN-01 보존 조건 및 GAP 수락 계약 보완

개정 PLAN01-AMD-20261204-01 · 2026-12-04 KST. 변경 근거는 사용자의 추천안 적용 및 PLAN-01 잔여 보완 지시와 HERO-VIS 처분이다. 기존 원문에 있던 조건의 누락·축약을 보완하고 기존 승인 변경은 최신 결정에 연결한다. 아래 AC-REM 식별자는 추적 및 계획 검사 식별자다. 실제 실행은 NOT_RUN이며 새 구현 계약/게임 규칙은 해당 기능 수락 전 게이트를 따른다.

| GAP | 역사 조건 | 책임 | 정상 수락 조건 | 실패·예외 및 출력 제약 | 문서 처분 |
|---|---|---|---|---|---|
| GAP-001 | HERO-P016, LOC-P009, VIEW-P156~161 | 変更관리 | 관리 문서별 원문 버전/Notion ID, 변경 커밋, 변경 전후 조건·사유·영향·적용 결정 및 테스트 상태를 기록한다. | 임의 버전 승격·이력 삭제 금지; 미실행을 통과로 표시하지 않음 | DOC_CONTRACT |
| GAP-002 | HERO-P019, VIEW-P040 | Viewer/Resources | Dropdown 기본 식별 리소스는 {HeroID}_portrait_roster.png이며 Source/영웅/스킨/상대경로를 함께 해결한다. 목록의 서 있는 이미지→Viewer 렌더→대체 이미지 정책과 분리한다. | 파일 누락·손상은 Placeholder/상태로 표시하며 타 출처 파일을 임의 선택하지 않음 | DOC_RESTORED |
| GAP-003 | VIEW-P063~065 | Viewer/Resources | 선택 스킨의 실제 {hero}_portrait_roster.png를 조회하고 스킨 A/B 및 Base/Workshop의 같은 파일명을 개별 후보로 유지한다. | 스킨 변경 후 오래된 초상화 결과 적용 금지; 누락은 명시 대체 표시 | DOC_RESTORED |
| GAP-004 | HERO-P033 | Viewer/Frontend | 상단 영웅 선택은 Select/Dropdown이며 Portrait·Localized Name·Skin Selector를 제공한다. 이름 누락은 공통 언어 fallback을 적용한다. | 없는 영웅/스킨을 가짜 선택지로 생성하지 않음. 최종 좌표·크기는 UI 설계 대상 | DOC_RESTORED |
| GAP-005 | HERO-P040 | Hero Skin | 팔레트 배열/배정/병합은 HS-06~10/HS-07 및 HS-12~20의 기존 조건을 적용한다. 영웅별 독립 계획·보호 슬롯·잠금·충돌·UNKNOWN을 유지한다. | 미확인 슬롯 정책·필수 충돌·참조 오류는 출력 차단. 자동 Spine 변환 제외 | DOC_LINKED_TECH_GATE |
| GAP-006 | HERO-P098, BUILD-P015 | Build/Save | Save 캐릭터→해당 클래스·출처 정의를 연결하고 저장값·계산값을 구분한다. 관련 RecordRef 링크와 Viewer 최종값 전달을 제공한다. | 누락값 임의 생성 금지; 클래스 불명/파서 실패를 미보유로 단정하지 않음; 원본 Save 불변 | DOC_RESTORED_TECH_GATE |
| GAP-007 | HERO-P145, SETTING-P040 | 공통 UI Editor | Edit에서는 경계·Hover 발동 영역을 표시하고 설명 팝업이 편집 입력을 가로막지 않게 한다. Preview에서는 편집 보조 표시를 제거하고 변수·Hover·지원 클릭 동작을 확인한다. | Preview 입력이 편집 값을 변경하지 않음; 게임 미지원 이벤트는 지원한다고 표시하지 않음 | DOC_RESTORED |
| GAP-008 | HERO-P146, SETTING-P041 | UI Editor/Export | 편집기 그룹과 실제 DD1 파일 계층·좌표·속성·변수·이벤트 매핑을 별도로 관리하고 지원 필드만 출력한다. | 내부 그룹을 게임 계층으로 가정하지 않음. 매핑 미확인 필수 속성은 출력 차단 | DOC_RESTORED_TECH_GATE |
| GAP-009 | VIEW-P042 | Localization/Viewer | UI는 선택 언어→영어→내부 번역키, 게임 표시는 선택 언어→참조 언어→영어→data_id를 적용한다. 동일 언어 중복 단계를 생략한다. | Viewer 요약의 ID fallback을 최종 단계로 해석. 파싱 실패와 실제 누락을 구분하고 레코드 숨김 금지 | DOC_LINKED |
| GAP-010 | BUILD-P010 | Build/설명 | 해당 데이터에 존재하는 이름·설명·효과 수치·발동 조건·지속 시간·사용 위치·대상 범위·이용 제한·출처·관련 링크를 표시한다. | 미존재 필드를 임의 수치로 채우지 않음. Hover OFF에도 클릭 상세/링크, Pin/ESC의 기존 정책 유지 | DOC_RESTORED |
| GAP-011 | SETTING-P025, SETTING-P042 | UI Editor/Validation | 공용 UI와 영웅별 UI의 대상·변경 출처·적용 범위·충돌 근거를 표시하고 영웅 전용 변경과 공용 변경의 영향을 구분한다. | 동일 파일명만으로 실제 적용 충돌을 확정하지 않음. 지원 범위 미확인 필수 규칙은 출력 차단 | DOC_RESTORED_TECH_GATE |
| GAP-012 | SETTING-P036 | UI Editor | Isolation, 이름·ID·유형 검색 및 문자/이미지/변수/Tooltip 유형 필터를 제공하고 결과 변경 후 유효 선택을 유지한다. | 일치 없음과 탐색 실패를 구분. 숨겨진 요소에 편집 입력을 오적용하지 않음 | DOC_RESTORED |
| GAP-013 | CODEX-P005 | Codex/Navigation | 등록 관계의 관련 영웅과 일지·콘텐츠에 실제 근거가 있으면 Source/RecordRef로 직접 이동하고 원래 선택·조회 상태를 복원한다. | 미등록 관계 자동 생성 금지; 미구현 목적지는 안내·문맥 유지; 동일 ID 타 출처 오이동 금지 | DOC_RESTORED |
| GAP-014 | HERO-P011 | 영웅 공통 | HERO-VIS001~005는 사용자 결정으로 개별 요구사항이 없는 역사 참조로 처분한다. HERO-010 역할·태그의 사용자 분류는 HB-U01/U02, 실제 모드 메타는 HSET-001 Workspace 책임이다. | 원 번호별 기능 추정 배정 금지. 가상 분류 변경이 실제 모드 정의를 수정하지 않음 | USER_DISPOSITION_AND_OWNER_CONTRACT |
| GAP-015 | HERO-P100, HERO-P122, BUILD-P017, SETTING-P017 | 참조 소스/Save | 프로그램별 소스 버전·호환성·자체 라이선스와 제3자 고지를 확인한 뒤 재사용 범위를 결정한다. Save 파서의 필드별 추출·누락·개체 식별은 별도 검증한다. | 제3자 고지 존재를 자체 코드 사용 허가로 추론하지 않음. 코드 이관·배포 전 RIGHTS 게이트, Save 기능 수락 전 SAVE 게이트 | EXPLICIT_PREIMPLEMENTATION_GATE |
| GAP-016 | LOC-P016, LOC-P017 | Localization | 실제 XML/LOC2 키·Hash·복수 대사·언어 버전 및 출처를 보존한다. 생성 후보는 기존 승인 번역 보존·공식 참조·선택 출처/언어 문맥을 함께 제시하고 충돌 후보를 사용자 검수로 결정한다. | 후보를 자동 적용하지 않음. 표시 fallback과 생성 후보 결정을 구분하며 UI 수정시각 정책을 게임 번역 충돌에 적용하지 않음 | DOC_CONTRACT_TECH_GATE |
| GAP-017 | BUILD-P011 | 공통 UI | Description Toggle/Tooltip/Popover/Related Link/Rank Indicator는 공통 동작 계약을 재사용하는 설계 후보로 관리한다. 위치 표시는 실제 launch/target 데이터와 연결한다. | 후보 컴포넌트명을 새 승인 기능으로 승격하지 않음. 상세 타입·구조는 설계, 게임 위치 토큰은 GAME 게이트 | CANDIDATE_SCOPE_AND_GATE |

## 수락 역연결

각 GAP의 검사 ID는 AC-REM-GAP-번호다. 역사행→GAP→동일 번호 AC→정상/실패 조건→역사행을 양방향으로 읽는다. 입력은 표에 명시된 정상 대상, 미존재/손상/미지원 대상, 동일 ID 복수 출처, 필요한 경우 실패 단계별 Workspace 복사본이다. 기존 승인 AC 및 스킨/비스킨 기술 게이트를 함께 적용한다.

## 개정·승인 근거

- 추천안 적용 및 종료 조건까지 문서 보완하라는 현재 사용자 요청에 근거한다.
- HERO-VIS 개별 ID는 사용자의 ‘그건 없는 걸로 처리하자’ 결정으로 복원 종료한다.
- 기존 우선순위와 v1 제외 범위는 현행 기준선에서 추적한다. 게임 검증·코드 재사용·실행 수락은 미검증 게이트다.

[26개 대체·제외 조건](PLAN-01-SUPERSESSION-RECHECK.md) · [808개 AC·TV](PLAN-01-808-AC-TV-RECONCILIATION.md) · [7개 그룹 AC](PLAN-01-GROUPED-SEVEN-AC.md)
