# Hero Build historical prose review
Old Draft https://app.notion.com/p/42ac68f5db4c81d2a202d4406c6829a9 ; current approved SDD https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c ; viewer https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926 . Approval evidence: old existing confirmed requirements, 2026-12-02 conflict and unresolved decisions, current §8/9 REV-01~09 and priority approval. Documentary evidence, not independently recovered chat. P040/041 exact text excluded from 41. Partial means explicit trace/field gap, not proven global omission. No code/test.
{"counts":{"NON_REQUIREMENT":5,"RETAINED":23,"PARTIAL":2,"UNRESOLVED":2,"SUPERSEDED":6,"EXPANDED":3},"approval":{"HISTORY_ONLY":5,"HISTORICAL_DECISION":18,"OPEN":2,"HISTORICAL_APPROVAL":16}}
| Row | Historical clause | Approval basis | Current correspondence | Disposition | Gap/note |
|---|---|---|---|---|---|
| BUILD-P001 | 기존 확정 요구사항의 재분류 초안. 신규 기능 승인 또는 구현 완료를 의미하지 않는다. 공통 원칙은 REQ-HERO-001 v1.1 참조. | HISTORY_ONLY | §1,8 | NON_REQUIREMENT | 재분류 기록 |
| BUILD-P002 | - 기본 능력치·저항력·영웅 레벨·무기/방어구 강화·전투/야영 스킬 및 스킬 레벨 조회·관리. | HISTORICAL_DECISION | HB-001/002 | RETAINED | 레벨 및 강화 단계 가상 변경 |
| BUILD-P003 | - 장신구·전용 장신구·세트·기벽·질병·버프/디버프 조회 및 적용 조건 구성. | HISTORICAL_DECISION | HB-003~005; §9 | RETAINED | 가상 적용·해제 |
| BUILD-P004 | - 적용 조건을 반영한 최종 능력치 확인 및 영웅 뷰어 전달. 관련 데이터 바로가기. | HISTORICAL_DECISION | HB-003/006/007/008; HV-RESULT-002 | RETAINED | 최종값 전달 및 관련 링크 |
| BUILD-P005 | - 공통 능력치 기준: Max HP, DMG, Protection, DODGE, SPD, ACC, CRIT, Virtue Chance. 저항력: Stun, Debuff, Move, Blight, Disease, Bleed, Deathblow, Trap. | HISTORICAL_DECISION | HB-001 | RETAINED | 8 스탯 및 8 저항력 명시 |
| BUILD-P006 | - Checkbox(Description Toggle): Hover 설명 활성화·비활성화. | HISTORICAL_DECISION | HB-008; HB-C05 | RETAINED | 토글 유지, Checkbox 배치는 Plan |
| BUILD-P007 | - Tooltip: 능력치 및 용어의 짧은 설명. Rich Tooltip: 스킬·장신구·기벽·버프 등의 효과 및 조건 요약. | HISTORICAL_DECISION | HB-008; HV-DESC-001~008 | RETAINED | 짧은/상세 설명; Rich Tooltip 구체 계약 후속 |
| BUILD-P008 | - Popover 또는 상세 패널: 클릭 시 긴 설명과 관련 데이터 바로가기 제공. Hover 비활성화 상태에서도 클릭 상세 조회 가능. | HISTORICAL_DECISION | HB-008; HV-DESC-001~008 | RETAINED | OFF에서도 클릭 상세 |
| BUILD-P009 | - Hover 진입 후 설명 표시, 이탈 시 자동 닫기. 상세 설명 Pin 시 유지, ESC로 닫기. | HISTORICAL_DECISION | HB-008 | RETAINED | 이탈/Pin/ESC |
| BUILD-P010 | - 설명 내용은 이름, 설명, 효과 수치, 발동 조건, 지속 시간, 사용 위치, 대상 범위, 이용 제한, 데이터 출처, 관련 데이터 링크 중 해당 데이터에 존재하는 항목을 표시한다. | HISTORICAL_DECISION | HB-008; HB-002/007 | PARTIAL | 이용 제한은 HB-007, 설명 이름·본문 및 전체 필드별 표시 계약 명시 보완 |
| BUILD-P011 | - 공통 재사용 컴포넌트 후보: Description Toggle, Data Tooltip, Rich Data Tooltip, Data Popover, Related Data Link, Rank Indicator. 다른 Viewer에도 재사용할 수 있도록 설계한다. 명칭은 임시이며 구체적인 컴포넌트 계약은 미확정. | OPEN | HB-008; HV-DESC-001~008; §6 | UNRESOLVED | 공통 컴포넌트 계약 후보, Rank Indicator 구체 계약 미확정 |
| BUILD-P012 | - 영웅 구성 내부에서 기본 데이터, 사용자 구성, 게임 세이브 조회 모드를 지원한다. 별도 사이드바 소분류는 추가하지 않는다. | HISTORICAL_DECISION | HB-009 | RETAINED | 3 모드, 별도 사이드바 없음 |
| BUILD-P013 | - 세이브 슬롯 → 영웅 클래스 → 실제 고용 캐릭터 순으로 선택한다. 동일 클래스의 복수 캐릭터를 Dropdown으로 선택하며 이름·레벨을 표시하고 내부 식별자로 구분한다. | HISTORICAL_DECISION | HB-009 | RETAINED | 슬롯/클래스/캐릭터, 이름·레벨·ID |
| BUILD-P014 | - 조회 목표: 이름, 캐릭터 ID, 클래스, 레벨, 경험치, HP, 스트레스, 무기·방어구 단계, 전투·야영 스킬, 장신구, 기벽, 질병, 버프·디버프, 스킨 및 특수 상태. 실제 저장 여부와 추출 가능 범위는 검증한다. | HISTORICAL_DECISION | HB-010; §7 SAVE-01~09 | RETAINED | 전체 조회 목표 유지, 추출 가능 범위 미검증 |
| BUILD-P015 | - 세이브의 캐릭터 데이터와 해당 게임·모드 정의를 연결하여 영웅 구성에 표시하고 영웅 뷰어 전투 결과 계산에 전달한다. 저장값과 계산값을 구분하며 누락값을 임의 생성하지 않는다. 관련 데이터 바로가기를 지원한다. | HISTORICAL_DECISION | HB-010/006; §6; HV-RESULT-002 | PARTIAL | 저장/계산 구분 및 전달 유지; 세이브 레코드별 관련 링크와 누락값 임의 생성 금지의 명시 연결 보완 |
| BUILD-P016 | - 세이브는 읽기 전용이며 모드 Data Sources와 별도 영역으로 관리한다. 세이브 기반 사용자 구성 복사 및 가상 변경은 원본 세이브에 영향을 주지 않는다. | HISTORICAL_DECISION | HB-010/U03; §6; 공통 제약 | RETAINED | Save 별도 읽기 전용 |
| BUILD-P017 | - 기존 프로그램 소스(제공된 DDTools, SkinPacker 등)는 활용 가능하다. 실제 세이브 탐색·디코딩·캐릭터 추출 코드의 존재 여부, 호환성 및 라이선스를 확인한 뒤 재사용 범위를 결정한다. 재사용 가능 여부는 아직 검증하지 않았다. | OPEN | §7 SAVE-01~09 | UNRESOLVED | 소스 재사용·라이선스 미검증 |
| BUILD-P018 | 기존 버전 및 Draft 상태 유지. 구성 화면 예시와 임의 수치 제외. 기능 요구사항 확정이며 구현 및 소스 검증 완료를 의미하지 않는다. | HISTORICAL_DECISION | §1/8/9 | SUPERSEDED | 현행 기능 명세 승인, 기술 검증 별도; 임의 수치 금지 유지 |
| BUILD-P019 | 기본/사용자/세이브 모드 구분, 사용 위치와 대상 유형 표시, 현재 효과와 부여 가능 효과 분리, 건물 조건 근거 표시, 최종 능력치 전달, 원본 세이브 불변. | HISTORICAL_DECISION | HB-002/005~010 | RETAINED | 기존 AC 묶음 유지 |
| BUILD-P020 | 계산식, 스킬 위치 파싱, 건물 관계 자동 추출, 설명 설정 전역/화면 범위, 추천 역할군·태그·특수 메커니즘 배치. 세이브 필드별 추출 가능 여부 검증. 우선순위 미지정. | HISTORICAL_APPROVAL | HB-008/U01/U02; SM-001~012; §7/9 | SUPERSEDED | 우선순위·기능 범위 확정, 계산/파싱/추출/UI 세부 미확정 |
| BUILD-P021 | - <mention url="https://app.notion.com/p/418c68f5db4c81f39f68dbbd195822bd">REQ-HERO-001 — Hero Viewer 요구사항 — v1.0</mention> | HISTORY_ONLY | §1 | NON_REQUIREMENT | 원문 참조 |
| BUILD-P022 | - 2026-12-02: 기존 요구사항 소분류별 재통합. 원본 기록 보존. 수락 기준은 검토 초안. | HISTORY_ONLY | §1/8 | NON_REQUIREMENT | 재통합 이력 |
| BUILD-P023 | 스킬 사용 위치·대상 범위·대상 유형과 최종 능력치를 <mention url="https://app.notion.com/p/42ac68f5db4c81e582e3cce7cfaf86bf">REQ-HERO-VIEWER-001 — 영웅 뷰어 요구사항 — v1.0</mention>에 전달하여 현재 배치 사용 가능 여부, 유효 대상 및 전투 결과 확인에 사용한다. 기존 데이터 관리 및 효과 구분 요구는 유지한다. 파싱·계산식 검증은 별도. | HISTORICAL_DECISION | HB-002/006; HV-RANGE-003; HV-RESULT-001 | RETAINED | 배치/유효 대상/전투 결과 연동 |
| BUILD-P024 | - 추천 역할군, 영웅 태그, 전용 스킬·특수 메커니즘을 구성 화면에서 조회하는 후보를 명시한다. 원본 태그와 사용자 분류·추론을 구분하고 근거 없는 역할군을 확정하지 않는다. | HISTORICAL_APPROVAL | HB-U01/U02; SM-001~012; §9 | SUPERSEDED | 후보에서 기능 확정, 분석 근거 및 검증 유지 |
| BUILD-P025 | - 실제 클래스 데이터 수정은 영웅 설정, 가상 구성 및 계산은 영웅 구성 담당으로 구분하는 설계안. 담당 위치와 계산 규칙은 승인·검증 필요. | HISTORICAL_APPROVAL | HB-C04; §1/6/9 | SUPERSEDED | 담당 확정, 계산 규칙 미검증 |
| BUILD-P026 | 기존 수락 기준을 추적 가능한 표로 구체화한다. 아래 표를 검토 기준으로 사용하고 이전 기록은 보존한다. 모든 행은 미검증이며 후보 행은 승인 전 구현 완료 판정에서 제외한다. HB/HD/HSET-CORE는 신규 추적 ID이며 원본 기능 승인 상태를 변경하지 않는다. 공통 원본 보호·실제 데이터·Backend 정규화 기준 적용. 기술 검증이 필요한 항목은 검증 전 통과 처리하지 않는다. | HISTORICAL_DECISION | §2/8/9; 공통 제약 | RETAINED | AC 미검증, 원본/Backend 기준, 추적 ID 보존 |
| BUILD-P027 | 이 결정은 앞선 검토안 및 상충하는 문구보다 우선한다. 기존 기록은 이력으로 보존한다. | HISTORY_ONLY | §9 | NON_REQUIREMENT | 최신 결정 우선 기록 |
| BUILD-P028 | - HB-C04: 가상 구성만 변경하며 실제 모드 수정은 영웅 설정에서 처리한다. 원본 및 Workspace 실제 편집과 가상 변경을 분리한다. | HISTORICAL_APPROVAL | HB-C04; §1/6/9 | RETAINED | 가상/실제 편집 분리 |
| BUILD-P029 | - HB-C05: Hover 설명은 프로그램 전역 기본값과 화면별 개별 설정을 지원한다. 화면별 설정이 우선하며 Hover OFF에서도 클릭 상세 조회를 유지한다. 구체 UI는 설계 단계에서 결정한다. | HISTORICAL_APPROVAL | HB-008; HB-C05 | RETAINED | 화면별 우선, 클릭 유지 |
| BUILD-P030 | - HB-C07: 특수 메커니즘의 게임 동작·조건·효과·상태·계산은 구성 담당. 도감은 배경 및 관련 콘텐츠 담당. | HISTORICAL_APPROVAL | SM-004~010; HB-C07; §6/9 | RETAINED | 구성 동작, 도감 배경 |
| BUILD-P031 | - HC-C03 연동: 전용 장신구 장착·효과·세트 조건은 구성 담당, 도감은 요약·링크. | HISTORICAL_APPROVAL | HB-003/004; HC-C03; §6/9 | RETAINED | 구성 장착·효과, 도감 요약 |
| BUILD-P032 | 공통 Backend 데이터를 참조하고 실제 근거가 있는 규칙만 처리한다. 조회 가능과 시뮬레이션 가능을 구분한다. 게임 지원 범위·파싱·계산·모드 호환성은 미검증. 특수 이벤트와 일반 효과는 별도 분류한다. 관련 문서: <mention url="https://app.notion.com/p/42ac68f5db4c81cc892ad4cc53d222b7">REQ-HERO-CODEX-001 — 영웅 도감 요구사항 — v1.0</mention>. | HISTORICAL_APPROVAL | SM-001~012; §9; 공통 제약 | RETAINED | 조회/시뮬레이션 분리, 실제 근거, 특수 이벤트/일반 효과 구분 |
| BUILD-P033 | 미확정 검토 유지: 추천 역할군, 영웅 태그, 사용자 구성 저장 방식, 세부 UI 및 기술 검증. 문서 Draft/미검증 유지. | HISTORICAL_APPROVAL | HB-U01~03; §7/8 | SUPERSEDED | 기능 확정, 저장 스키마/UI/기술 검증 후속 |
| BUILD-P034 | 아래 결정은 이전 후보·미확정 문구보다 우선한다. | HISTORY_ONLY | §9 | NON_REQUIREMENT | 결정 우선 기록 |
| BUILD-P035 | - HB-U01: 딜러, 탱커(보호), 힐러, 스트레스 힐러, 서포터(기절·표식·도트)의 5가지 기본 역할군. 원본 정보 및 자동 분석 기반 복수 역할군, 주력/보조 역할, 추천 배치 열을 제공한다. 화면 하단 해시태그 형태로 사용자 역할군을 지정·저장한다. | HISTORICAL_APPROVAL | HB-U01; §4 | RETAINED | 5 역할군, 복수, 주력/보조/배치/해시태그 |
| BUILD-P036 | - HB-U02: 원본·분석·사용자 태그를 구분한다. 원본 불변, 사용자 태그 추가·수정·삭제 및 저장. | HISTORICAL_APPROVAL | HB-U02 | RETAINED | 태그 출처 및 CRUD |
| BUILD-P037 | - HB-U03: 기벽·질병·장신구·장비·스킬·효과 등을 조합한 특화 구성의 복수 저장·불러오기·복사·삭제 및 사용자 간 공유. 기본 데이터 및 세이브 복사 기반 가상 구성 지원. | HISTORICAL_APPROVAL | HB-U03 | EXPANDED | 특수 상태 및 의존성 표시 추가 |
| BUILD-P038 | - HB-U04: 동일 영웅의 기본/사용자 구성 간 능력치·저항력·장비·스킬·장신구·기벽·질병·효과 비교. 차이 표시. | HISTORICAL_APPROVAL | HB-U04 | EXPANDED | 사용자↔사용자 비교 명시 |
| BUILD-P039 | - HB-U05: 일반 구성의 조건 기반 계산과 별도 직접 수치 변경 모드. 정상 계산값과 직접 변경값을 구분하며 원본 및 실제 모드 편집에 영향을 주지 않는다. | HISTORICAL_APPROVAL | HB-U05 | EXPANDED | 초기화 및 정상 계산 복귀 추가 |
| BUILD-P042 | 구성 공유는 Custom Mod Export와 별개다. 파일 Import/Export, 데이터 ID 및 모드 의존성 확인, 누락 표시를 설계 기준으로 삼되 파일 확장자·스키마·버전 호환·충돌 정책은 미확정. 온라인 서버는 확정 범위에 포함하지 않는다. 직접 수치 변경의 적용 순서도 기술 검증 필요. | HISTORICAL_APPROVAL | HB-U03/U05; §6/7 | RETAINED | 공유 별도, 온라인 제외, 스키마 및 적용 순서 미확정 |
| BUILD-P043 | 모든 수락 기준 미검증. HB-011 후보의 역할군·태그·특수 메커니즘은 기능 방향 승인 완료로 해석한다. 세부 ID 및 구현 계약은 SDD 단계에서 정리한다. | HISTORICAL_APPROVAL | §8/9; HB-U01/U02; SM-001~012 | SUPERSEDED | HB-011 통합, AC 미검증 |