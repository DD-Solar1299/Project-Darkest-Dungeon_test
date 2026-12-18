# Hero Settings historical prose review
Historical source https://app.notion.com/p/42ac68f5db4c8160b39eccb19556bc24 ; current SDD https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc . Approval evidence: historical SET-01 approval and SET-02 individual 10/10; SET-03~10 delegated recommendations, current §1/9 and Dec 3/4 amendments. Earlier historical decisions are documentary evidence, not individual chat approvals. Partial means explicit trace gap in reviewed documents, not global omission. P050 and P034 resolved by reopened viewer, common and codex sources: https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926 ; https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049 ; https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7 . No code/test.
{"counts":{"NON_REQUIREMENT":9,"RELOCATED":1,"RETAINED":60,"UNRESOLVED":1,"PARTIAL":5,"SUPERSEDED":5,"EXPANDED":3},"approval":{"HISTORY_ONLY":9,"HISTORICAL_DECISION":19,"DELEGATED_DECISION":47,"OPEN":1,"HISTORICAL_APPROVAL":8}}
| Row | Historical clause | Approval basis | Current correspondence | Disposition | Gap/note |
|---|---|---|---|---|---|
| SETTING-P001 | 현행 요구사항은 <mention url="https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc">영웅 설정 — SDD 요구사항 정의서</mention>에서 단일 관리한다. 이 페이지는 기존 논의 및 결정 이력으로 보존하며 신규 요구사항은 SDD 기준 문서에서 수정한다. 기존 내용과 ID는 삭제하지 않는다. | HISTORY_ONLY | §1/9 | NON_REQUIREMENT | 단일 기준 및 이력 보존 |
| SETTING-P002 | 기존 확정 요구사항의 재분류 초안. 신규 기능 승인 또는 구현 완료를 의미하지 않는다. 공통 원칙은 REQ-HERO-001 v1.1 참조. | HISTORY_ONLY | §1/9 | NON_REQUIREMENT | 초안 이관 기록 |
| SETTING-P003 | 영웅 대분류의 마지막 소분류로서 앞선 영웅 목록·뷰어·구성·도감·스킨에서 확인한 데이터를 활용하여 기존 영웅을 수정하거나 신규 영웅을 제작하고, 게임 적용 가능한 Custom Mod로 출력한다. 기존 소분류의 역할과 순서는 유지한다. | HISTORICAL_DECISION | SET-01/08; CORE-009 | RELOCATED | 직접 패키징은 Export 담당, 소분류 순서는 공통 기준 |
| SETTING-P004 | - 필수 기본 구조와 디폴트 데이터를 제공하고 추가 가능한 옵션을 표시한다. | HISTORICAL_DECISION | SET-02-01/04; SET-03 | RETAINED | 검증된 기본 구조와 선택 옵션 |
| SETTING-P005 | - 기본 정보, 능력치·저항력, 전투·야영 스킬, 장비, Art 연결, 스킨, 애니메이션, Localization 및 모드 메타데이터를 기본 구성 후보로 관리한다. 실제 필수 여부와 기본값은 기술 검증 후 확정한다. | HISTORICAL_DECISION | NEW-001~014; HSET-001~014; §8 | RETAINED | 필수 여부 및 기본값 검증 유지 |
| SETTING-P006 | - 기존 리소스 참조 또는 사용자 제공 리소스 등록을 지원한다. 스킨·Spine 애니메이션·사운드 자체를 자동 제작하는 기능은 범위에서 제외한다. | HISTORICAL_DECISION | SET-02-07; §5 | RETAINED | 자동 제작 제외 |
| SETTING-P007 | - 사용자가 외부에서 직접 제작할 수 있도록 파일 형식·버전, 파일명·경로, 필수 파일, 제작 도구, 데이터 연결 방법, 실제 작성 예시 및 검증 방법을 안내한다. | DELEGATED_DECISION | SET-06 | RETAINED | 형식/버전/경로/도구/예시/검증 안내 |
| SETTING-P008 | 영웅 도감의 전용 마을 이벤트와 전용 특수 이벤트를 별도 유형으로 유지한다. 영웅 도감은 조회, 영웅 설정은 생성·수정·번역·구성 및 모드 출력을 담당한다. | HISTORICAL_DECISION | SET-01/03; CORE-004 | RETAINED | 조회와 편집 분리 |
| SETTING-P009 | - 전용 마을 이벤트: 영입 및 영웅 전용 마을 이벤트. | DELEGATED_DECISION | SET-03 | RETAINED | 영입 및 전용 마을 이벤트 |
| SETTING-P010 | - 전용 특수 이벤트: 방패파괴자 악몽과 같은 전용 야영·전투·던전 이벤트. | DELEGATED_DECISION | SET-03 | RETAINED | 야영/전투/던전 특수 이벤트 |
| SETTING-P011 | - 신규 영웅 제작 시 두 이벤트를 각각 추가 가능한 옵션으로 제공한다. | DELEGATED_DECISION | SET-03 | RETAINED | 각각 선택 옵션 |
| SETTING-P012 | - 이벤트 이름·설명·발동 조건·진행·결과·보상 및 관련 몬스터·인카운터·일지·효과 등을 실제 데이터 근거에 따라 구성한다. 전용 스킬과 특수 메커니즘은 이벤트와 구분한다. | DELEGATED_DECISION | SET-03 | RETAINED | 조건/진행/결과/보상 및 관련 데이터, 메커니즘 분리 |
| SETTING-P013 | - 파티 이름 생성·수정·관리는 앞서 확정한 원본 규칙 준용 원칙을 유지한다. | HISTORICAL_DECISION | CORE-005; HSET-009 | RETAINED | 원본 규칙 준용 |
| SETTING-P014 | - 원본 게임·모드·세이브는 읽기 전용. 실제 편집은 Workspace Copy에서 수행하고 Export를 통해 Custom Mod를 생성한다. | HISTORICAL_DECISION | §5; SET-01/08 | RETAINED | 원본 불변, Workspace 및 Export |
| SETTING-P015 | - 필수 파일·등록 규칙·기본값·ID 범위·중복 및 병합 규칙·Localization 출력 형식·리소스 호환성·의존성·특수 이벤트별 파일 구조와 발동 규칙은 실제 DD1 데이터 및 게임 동작 검증이 필요하다. | HISTORICAL_DECISION | §8 | RETAINED | 필수 파일/등록/ID/병합/형식/호환/이벤트 검증 유지 |
| SETTING-P016 | - 특수 이벤트 전체를 하나의 공통 파일 형식으로 가정하지 않는다. 데이터 탐색 실패와 미존재를 구분하고 근거 없는 관계를 생성하지 않는다. | HISTORICAL_DECISION | §5 | RETAINED | 단일 형식 가정 금지, 미존재/탐색 실패 분리 |
| SETTING-P017 | - 기존 DDTools 및 SkinPacker의 재사용 범위는 실제 소스·호환성·라이선스 확인 후 결정한다. | OPEN | §8 | UNRESOLVED | 소스 재사용/라이선스 미검증 |
| SETTING-P018 | - UI 탭·패널·컴포넌트, 상세 서비스 계약, 임의 수치 및 화면 예시는 이번 확정 범위에서 제외한다. | HISTORICAL_DECISION | §8; SET-09 | RETAINED | 상세 UI/API/임의 예시 확정 제외 |
| SETTING-P019 | - 2026-11-27 (KST): 영웅 설정의 기존 영웅 수정·신규 영웅 제작·번역·리소스 가이드·중복 관리·모드 출력 및 전용 특수 이벤트 연동 요구사항 추가. 기존 v1.0/Draft 및 검증 상태 유지. 사용자 승인 요구사항과 설계 후보를 분리하며 구현 완료를 의미하지 않는다. | HISTORY_ONLY | §9 | NON_REQUIREMENT | 변경 이력 |
| SETTING-P020 | - 게임 UI 편집기와 이미지 편집기를 영웅 전용으로 중복 구현하지 않고 공통 편집 엔진으로 설계한다. 영웅 설정에서 편집 대상과 규격, 데이터 참조 및 Workspace 정보를 전달하여 호출한다. 이후 다른 Viewer 및 모드 제작 도구에서 재사용할 수 있도록 한다. | DELEGATED_DECISION | SET-09; CORE-007/008 | RETAINED | 공통 엔진 호출, 중복 구현 금지 |
| SETTING-P021 | - 게임 UI 편집: 문자·Localization 출력 위치, 색상, 이미지 위치·크기, 능력치 변수 출력 위치, Hover 설명 영역 및 게임이 지원하는 기능 연결을 시각적으로 조정하고 미리보기한다. | DELEGATED_DECISION | SET-09 Game UI Editor | RETAINED | 문자/이미지/변수/Tooltip/Interaction |
| SETTING-P022 | - 이미지 편집: 사용자 이미지 등록, 대상 리소스 규격 자동 확인, 원하는 영역 자르기, 확대·축소, 위치 조정, 비율 유지, 출력 크기 자동 변환 및 미리보기. 영웅 설정창, 스킬 아이콘, 영웅 배경, 초상화 등 규격이 정해진 리소스에 적용한다. | DELEGATED_DECISION | SET-09 Image Editor | RETAINED | 등록/규격/자르기/위치/비율/변환/미리보기 |
| SETTING-P023 | - 원본 파일은 읽기 전용으로 유지한다. 편집 결과는 Workspace에 저장하고 Validation 및 Export를 거쳐 모드로 출력한다. | HISTORICAL_DECISION | §5; SET-08/09 | RETAINED | Workspace 결과 및 검증/Export |
| SETTING-P024 | - 프로그램 자체의 편집·미리보기 기능과 실제 게임 엔진에서 지원하는 UI 변수·동작·배치 기능을 구분한다. 게임 미지원 기능을 게임 적용 가능으로 표시하지 않는다. | DELEGATED_DECISION | SET-09; §5 | RETAINED | 지원 속성만 게임 출력 |
| SETTING-P025 | - 실제 DD1 UI 파일 형식, 좌표·색상·변수·Hover·클릭 동작 지원 범위, 영웅별/공용 UI 적용 범위와 충돌 규칙을 검증한다. | DELEGATED_DECISION | §8; SET-09 | PARTIAL | UI 좌표/색상/변수/동작 검증은 포괄 유지; 영웅별/공용 UI 적용 범위 및 충돌 검증 명시 부족 |
| SETTING-P026 | - 원본 이미지 크기가 곧 엔진의 필수 규격이라는 가정은 금지한다. 실제 허용 규격과 참조 구조를 검증한다. | DELEGATED_DECISION | SET-09 Image Editor | RETAINED | 원본 크기 필수 규격 가정 금지 |
| SETTING-P027 | - Spine 및 FX Atlas는 일반 이미지와 구분하며 좌표·텍스처·애니메이션 호환성 검증 없이 임의 자르기 또는 크기 변경을 적용하지 않는다. 기존 사용자 직접 제작 및 가이드 제공 원칙 유지. | DELEGATED_DECISION | SET-09; SET-06; §5 | RETAINED | Atlas 임의 변형 금지 및 제작 안내 |
| SETTING-P028 | - GIF 등 움직이는 이미지의 게임 직접 적용은 지원이 확인되기 전까지 범위에서 제외한다. 프로그램 내부 GIF 미리보기, 선택 프레임 PNG 변환 및 전체 프레임 추출은 추가 검토 후보이며 사용자 승인 전 확정하지 않는다. GIF 자동 Spine 변환은 확정 범위에 포함하지 않는다. | DELEGATED_DECISION | SET-10 | SUPERSEDED | SET-10 위임 채택: 내부 재생/정지/프레임 선택, 선택·전체 PNG 추출, 순서·타이밍 관리; 직접 게임 적용/자동 Spine 제외; 기술 미검증 |
| SETTING-P029 | - 실제 이미지 규격, 화면 예시의 수치, 구체적인 엔진 API 및 컴포넌트 계약은 미확정. | DELEGATED_DECISION | §8; SET-09 | RETAINED | 규격/API/컴포넌트 후속 설계 |
| SETTING-P030 | - 2026-11-27: 공통 편집 엔진을 영웅 설정에서 호출하는 구조와 UI·이미지 편집 기능 요구사항 추가. 기존 v1.0/Draft 및 검증 상태 유지. 기존 내용 보존. | HISTORY_ONLY | §9 | NON_REQUIREMENT | 변경 이력 |
| SETTING-P031 | - 기존 공통 편집 엔진을 영웅 설정에서 호출하는 구조를 유지한다. | DELEGATED_DECISION | SET-09 | RETAINED | 공통 엔진 재사용 |
| SETTING-P032 | - Canvas에서 문자, 이미지, 변수, Tooltip 영역 등 개별 요소를 마우스로 직접 선택·이동하고 경계선 및 모서리 핸들로 크기를 조절한다. Properties에서 좌표와 크기를 정밀하게 입력할 수 있도록 한다. | DELEGATED_DECISION | SET-09 | RETAINED | 직접 선택/이동/Resize/정밀 입력 |
| SETTING-P033 | - 복잡한 게임 UI를 Screen → Group → Element → Properties 계층으로 관리한다. 그룹과 개별 요소를 독립적으로 선택·편집할 수 있도록 한다. | DELEGATED_DECISION | SET-09 | RETAINED | 계층 및 그룹/개별 편집 |
| SETTING-P034 | - 영웅 상태창(게임 화면)의 이름·초상화·배경·기벽·질병·장신구·장비·기본 능력치·저항력·스킬·설명 영역 등을 그룹화한다. 프로그램 소분류 명칭인 영웅 구성(Hero Build)은 변경하지 않는다. | DELEGATED_DECISION | SET-09; common §03 Hero Build | RETAINED | 상태창 그룹 및 공통 Hero Build 명칭 확인 |
| SETTING-P035 | - Group/Ungroup, Collapse/Expand, 그룹·개별 요소 Visibility 및 Lock. | DELEGATED_DECISION | SET-09 | RETAINED | 그룹/접기/가시성/잠금 |
| SETTING-P036 | - Isolation Mode(선택 요소/그룹만 표시), 이름·ID·유형 검색, 문자·이미지·변수·Tooltip 유형 필터. | DELEGATED_DECISION | SET-09 | PARTIAL | Isolation/검색/유형 필터 유지; 이름·ID 검색 및 문자/이미지/변수/Tooltip 필터 종류 축약 |
| SETTING-P037 | - Multi Selection(Ctrl/Shift), Box Selection, Outline Mode, Focus Selection, 그룹별 Color Label. | DELEGATED_DECISION | SET-09 | RETAINED | 복수/박스/Outline/Focus/Color Label; Ctrl/Shift는 후속 단축키 설계 |
| SETTING-P038 | - Align/Distribute, Grid/Snap/Guide, Undo/Redo, 원본 복원. | DELEGATED_DECISION | SET-09 | RETAINED | 정렬/격자/Undo/복원 |
| SETTING-P039 | - 편집용 숨김·잠금·식별 색상은 실제 게임 출력 속성과 구분한다. | DELEGATED_DECISION | SET-09 | RETAINED | 편집 보조 속성 분리 |
| SETTING-P040 | - Edit Mode에서는 경계선과 Hover 발동 영역을 표시하고 설명 팝업이 편집을 방해하지 않도록 한다. Preview Mode에서는 편집 보조 표시를 제거하고 변수 출력, Hover 및 지원되는 클릭 동작을 확인한다. | DELEGATED_DECISION | SET-09 | PARTIAL | Edit/Preview 존재; 경계/Hover 영역 표시, 팝업 방해 방지, Preview 보조 표시 제거 및 지원 동작 확인 명시 부족 |
| SETTING-P041 | - 실제 DD1 UI의 계층, 좌표계, 편집 가능 속성, 변수 및 이벤트 지원 범위를 검증한다. 편집기 내부 그룹 구조를 게임의 실제 파일 계층으로 가정하지 않는다. | DELEGATED_DECISION | SET-09; §8 | PARTIAL | 실제 UI 검증 유지; 편집기 그룹과 게임 파일 계층 동일시 금지 명시 부족 |
| SETTING-P042 | - 공용 UI와 영웅별 UI의 적용 범위 및 충돌을 확인한다. 원본 읽기 전용, Workspace 저장, Validation 및 Export 원칙을 유지한다. | DELEGATED_DECISION | SET-04/08/09; §5/8 | PARTIAL | 원본/저장/검증 유지; 공용/영웅별 UI 적용 범위 및 충돌 확인 축약(P025 중복) |
| SETTING-P043 | - 화면 구성·컴포넌트 명칭·단축키는 설계안이며 상세 계약과 최종 배치는 미확정이다. 대화의 조작 예시 및 임의 좌표·능력치 수치는 요구사항으로 저장하지 않는다. 예시에는 복수 선택 및 실제 게임 데이터 연결이 구현되지 않았다. | DELEGATED_DECISION | SET-09; §8 | RETAINED | 배치/단축키/API 후속, 예시 구현 증거 아님 |
| SETTING-P044 | - 2026-11-27: 마우스 직접 조작과 복잡한 UI의 계층형 관리 및 가시성 개선 요구사항 추가. 기존 v1.0/Draft 및 검증 상태 유지. 기존 내용 보존. | HISTORY_ONLY | §9 | NON_REQUIREMENT | 변경 이력 |
| SETTING-P045 | 기존 영웅 수정·신규 제작·번역·리소스 등록·전용 이벤트 구성·중복 검사·Workspace 저장 및 Export 흐름을 검증한다. 공통 편집 엔진 호출과 게임 지원 범위 구분 확인. 우선순위 미지정. | HISTORICAL_DECISION | §2/3/6/7 | SUPERSEDED | 기능 AC 유지, 우선순위 확정 |
| SETTING-P046 | - <mention url="https://app.notion.com/p/418c68f5db4c81f39f68dbbd195822bd">REQ-HERO-001 — Hero Viewer 요구사항 — v1.0</mention> | HISTORY_ONLY | §1 | NON_REQUIREMENT | 원문 참조 |
| SETTING-P047 | - 2026-12-02: 기존 요구사항 소분류별 재통합. 원본 기록 보존. 수락 기준은 검토 초안. | HISTORY_ONLY | §9 | NON_REQUIREMENT | 이관 기록 |
| SETTING-P048 | - 파티 이름 및 구성원을 생성·수정·관리한다. | HISTORICAL_DECISION | HSET-009; CORE-005 | RETAINED | 파티 이름/구성원 편집 |
| SETTING-P049 | - DD1 원본 파일 형식, 식별자, 영웅 조합 및 배치 규칙, Localization 구조를 그대로 준용한다. 임의 게임 규칙을 만들지 않는다. | HISTORICAL_DECISION | CORE-005; §8 | RETAINED | 원본 ID/조합/배치/언어 규칙 |
| SETTING-P050 | - 사용자 추가·수정은 Workspace에서 처리한다. 영웅 뷰어는 원본 규칙에 일치하는 파티 이름을 표시하고 도감은 조회한다. | HISTORICAL_DECISION | CORE-005; HV-PARTY-001; HD-003 | RETAINED | Workspace 편집, 뷰어 원본 규칙 매칭, 도감 조회 확인 |
| SETTING-P051 | - 정확한 파일 위치·문법·순서·중복 영웅 매칭 규칙은 기술 검증 필요. | HISTORICAL_DECISION | §8 | RETAINED | 파티 매칭/문법 기술 검증 유지 |
| SETTING-P052 | - 근거: <mention url="https://app.notion.com/p/418c68f5db4c81f39f68dbbd195822bd">REQ-HERO-001 — Hero Viewer 요구사항 — v1.0</mention>. | HISTORY_ONLY | §1 | NON_REQUIREMENT | 근거 링크 |
| SETTING-P053 | 기존 확정 제작·수정 기능을 구체화한다. 아래 세부 필드 및 편집 가능 범위는 승인·게임 검증 전 후보로 유지한다. ID는 HSET 접두사를 사용하여 스킨 HS ID와 구분한다. | HISTORICAL_DECISION | §2; SET-01 | SUPERSEDED | HSET 후보 승인, HS와 ID 분리 |
| SETTING-P054 | 수락 기준 후보: 각 항목의 입력·출력·검증 오류·원본 불변을 개별 ID로 확인하고, 실제 게임 지원 필드만 Export한다. 영웅 구성의 가상 변경과 실제 Workspace 편집을 구분한다. 공통 편집 엔진 및 기존 이벤트 요구사항 유지. 우선순위 및 필수 필드 미확정. | HISTORICAL_DECISION | §2/3/6/7/8 | SUPERSEDED | AC/우선순위 확정, 실제 필수 필드 미검증 |
| SETTING-P055 | 기존 수락 기준을 추적 가능한 표로 구체화한다. 아래 표를 검토 기준으로 사용하고 이전 기록은 보존한다. 모든 행은 미검증이며 후보 행은 승인 전 구현 완료 판정에서 제외한다. HB/HD/HSET-CORE는 신규 추적 ID이며 원본 기능 승인 상태를 변경하지 않는다. 공통 원본 보호·실제 데이터·Backend 정규화 기준 적용. 기술 검증이 필요한 항목은 검증 전 통과 처리하지 않는다. | HISTORICAL_DECISION | §2/6/9 | RETAINED | 원본/Backend/미검증 및 이력 유지 |
| SETTING-P056 | 이 절은 이전 세부 편집 검토안 및 충돌하는 Export 책임 설명보다 우선한다. HSET-001\~014 모두 사용자 승인 완료. 실제 DD1 지원 필드·파일 형식·기본값·게임 동작은 미검증이며 구현 완료를 의미하지 않는다. | HISTORICAL_APPROVAL | SET-01; §2/8 | RETAINED | HSET-001~014 승인, 기술 미검증 |
| SETTING-P057 | - 영웅 설정: 기존/신규 영웅 편집, 영웅 단위 Workspace 저장·데이터/참조 검증, 제작용 기본 메타데이터. | HISTORICAL_APPROVAL | SET-01; CORE-001/002/006 | RETAINED | 영웅 편집/저장/검증/기본 메타 |
| SETTING-P058 | - 영웅 스킨: 동일 영웅의 스킨 팔레트·슬롯·Spine/FX 구성 및 병합. 영웅 설정에서 재사용. | HISTORICAL_APPROVAL | SET-01; HSET-014 | RETAINED | 스킨 재사용 |
| SETTING-P059 | - 모드 생성: 여러 모드/영웅 통합, 모드 구성·의존성 관리, 모드 간 충돌 해결, 최종 모드 메타데이터 구성. | HISTORICAL_APPROVAL | SET-01 | RETAINED | 모드 생성 책임 |
| SETTING-P060 | - 모드 내보내기: 최종 출력 검증 및 Custom Mod 파일 출력. | HISTORICAL_APPROVAL | SET-01; CORE-009 | RETAINED | Export 최종 검증/출력 |
| SETTING-P061 | - 기본 흐름: 영웅 설정 → Workspace 저장 → 영웅 단위 검증 → 모드 내보내기 → 최종 검증 → Custom Mod. 추가 병합·관리가 필요할 때만 모드 생성 경유. 검증 실패 시 수정으로 복귀. | HISTORICAL_APPROVAL | SET-08; 12-03 보강 | EXPANDED | 직접 Export 유지, 명시 저장 자동 등록 추가 |
| SETTING-P062 | - HSET-CORE-006은 영웅 단위 충돌 관리로 제한. HSET-CORE-009는 직접 출력이 아닌 검증된 제작 결과 전달로 변경. SET-07/08은 이 원칙을 재논의하지 않는다. | HISTORICAL_APPROVAL | CORE-006/009; SET-01 | RETAINED | 영웅 충돌 및 전달 책임 |
| SETTING-P063 | SET-02는 사용자 개별 동의 10/10. SET-03\~10은 사용자 요청(Clarify 끝까지 추천내용으로 작업)에 따라 권장안을 채택한 위임 결정이며 개별 사용자 검토와 구분한다. 본 절 및 SET-01 승인 절을 현행 요구사항 기준으로 사용하고 이전 후보·수락 기준은 이력으로 보존한다. 기술 지원 여부는 미검증. | HISTORY_ONLY | §1/9 | NON_REQUIREMENT | 직접 승인/위임 결정 구분 |
| SETTING-P064 | NEW-001\~014는 위 기능의 구성 체크리스트( ID, 폴더, 기본 정보, 능력치, 전투, 야영, 장비, Art, 스킨, 애니메이션, Localization, 메타데이터, 가이드, Validation)로 관리하며 중복 요구 ID를 만들지 않는다. 실제 필수 여부·기본값·파일 구조는 검증 후 확정. | HISTORICAL_APPROVAL | SET-02; NEW-001~014 | RETAINED | 체크리스트 유지 |
| SETTING-P065 | - HSET-007\~011의 전용 장신구/세트/기벽/질병/아이템, 마을 이벤트/특수 이벤트, 몬스터/보스/인카운터/퀘스트, 대사/만화/일지/파티 이름, Effect/Buff/Debuff/특수 스킬/메커니즘, 추가 스킨/Spine/FX/사운드/언어를 선택 옵션으로 제공한다. | DELEGATED_DECISION | SET-03; HSET-007~011/014 | RETAINED | 선택 콘텐츠 목록은 HSET 참조로 보존 |
| SETTING-P066 | - 기본 필수 구성과 선택 콘텐츠를 분리한다. 선택하지 않은 콘텐츠의 빈 파일을 임의 생성하지 않는다. 추가/제거 시 의존성과 참조를 검사하고 필요한 항목을 안내한다. | DELEGATED_DECISION | SET-03 | RETAINED | 미선택 빈 파일 금지, 의존성 검사 |
| SETTING-P067 | - 영웅 설정은 영웅 관련 구성·연결을 담당하며 독립 콘텐츠 편집기는 공통 도구 호출로 재사용한다. 실제 데이터 근거 없는 전용 관계 생성 금지. | DELEGATED_DECISION | SET-03; 12-04 RES-01/02 | EXPANDED | 공통 편집기 재사용 및 미지원 안내 |
| SETTING-P068 | - 검증된 게임 규칙에 따라 단일/복수/조건부 복수 적용/미확인으로 분류한다. 동일 ID·필드·언어·경로·팔레트·공용 Spine/FX·참조를 검사한다. | DELEGATED_DECISION | SET-04 | RETAINED | 단일/복수/조건부/미확인 및 검사 대상 |
| SETTING-P069 | - 충돌 위치·출처·원본/변경값·영향·해결 선택지를 표시한다. 지원되는 경우에만 유지/교체/ID 변경/병합/제외를 제공하며 참조 재검증한다. 자동 덮어쓰기 금지. 오류 및 필수 규칙 미확인 시 전달 차단, 비차단 경고는 사용자 확인. | DELEGATED_DECISION | SET-04 | RETAINED | 해결 선택지/재검증/차단/경고 |
| SETTING-P070 | - 영웅 단위만 처리하고 모드 간 충돌은 모드 생성에 위임한다. 스킨 슬롯/병합은 영웅 스킨 재사용. | DELEGATED_DECISION | SET-04; SET-01 | RETAINED | 영웅/모드/스킨 책임 |
| SETTING-P071 | - 원본 읽기 전용 참조, Workspace 복사, 사용자 Import, 외부 모드 의존성을 구분한다. 소스·경로·ID·필요 여부·존재/호환성·참조 관계를 기록한다. | DELEGATED_DECISION | SET-05 | RETAINED | 참조/복사/Import/외부 의존성 구분 |
| SETTING-P072 | - 게임이 지원하는 참조만 유지하고 수정 대상은 Workspace 복사. 외부 의존성 누락·순환·경로 이탈·파일 충돌 검사. 독립 출력 가능 여부와 필요한 외부 모드를 표시한다. 재배포 권한 불명확 리소스는 자동 포함하지 않는다. | DELEGATED_DECISION | SET-05 | RETAINED | 누락/순환/경로/충돌/권한 |
| SETTING-P073 | - 필드별 의미·게임 동작·형식/버전·허용값·기본값·필수 여부·중복 규칙·의존성·파일명/경로·도구·검증된 예시·오류 해결 안내를 제공한다. | DELEGATED_DECISION | SET-06 | RETAINED | 필드별 가이드 |
| SETTING-P074 | - 입력 항목 문맥 도움말 및 전체 제작 체크리스트를 제공한다. 누락 리소스는 외부 제작/등록 방법 안내. 미검증 값은 명시하고 임의 예시를 게임 규격으로 확정하지 않는다. | DELEGATED_DECISION | SET-06 | RETAINED | 문맥 도움말/체크리스트/미검증 |
| SETTING-P075 | - Rework, Rebalance, Localization, Skin Pack, Addon, Compatibility Patch, Integrated Mod, New Hero Mod는 작업 목적 분류로 사용한다. 실제 DD1 고유 파일 형식이라고 가정하지 않는다. | DELEGATED_DECISION | SET-07 | RETAINED | 8개 작업 목적, 고유 형식 아님 |
| SETTING-P076 | - 영웅 설정은 작업 목적·변경 데이터·리소스·의존성·검증 결과를 전달한다. 독립 제작은 모드 내보내기로 직접 전달, 여러 모드 통합 및 추가 관리는 모드 생성 경유. 최종 메타데이터/패키징 상세는 담당 도구 설계에서 결정. | DELEGATED_DECISION | SET-07/08; 12-03 보강 | EXPANDED | 직접/통합 전달 유지, 자동 등록 및 이슈 이동 추가 |
| SETTING-P077 | - 기존 영웅 선택 또는 신규 생성→Workspace→데이터/번역/리소스/콘텐츠 편집→User Changes 비교→저장→영웅 단위 Validation→제작 완료→기본 모드 내보내기 또는 선택적 모드 생성→최종 검증/출력. | DELEGATED_DECISION | SET-08 | RETAINED | 전체 작업 흐름 |
| SETTING-P078 | - 중간 저장·재개·취소·원본 복원 지원. 저장 실패 시 기존 저장본 보호, 검증 실패 시 해당 항목으로 복귀. 전달 후 변경 시 검증 상태 갱신 및 재전달. 최종 출력 책임은 SET-01 유지. | DELEGATED_DECISION | SET-08 | RETAINED | 저장 실패 보호/복귀/재검증 |
| SETTING-P079 | - 기존 확정 UI 편집 기능 및 Screen→Group→Element→Properties, Canvas 직접 조작, 계층/가시성/잠금/선택/정렬/Undo/Redo/Edit·Preview 유지. Anchor, Layer, Tooltip, Interaction은 실제 지원 속성만 게임 출력. | DELEGATED_DECISION | SET-09 | RETAINED | 편집 기능 및 지원 속성 유지 |
| SETTING-P080 | - 이미지 편집: Import/Drag & Drop, Crop/Resize/Fit/Fill/Zoom/Rotate/Flip/투명도/여백/원본 비교/미리보기, 대상 프로파일 기반 규격·파일명·경로 확인 및 출력용 변환. | DELEGATED_DECISION | SET-09 Image Editor | RETAINED | 이미지 편집 및 프로파일 |
| SETTING-P081 | - 영웅 설정은 대상·규격·참조·Workspace를 전달하고 결과를 수신한다. 별도 엔진 중복 구현 금지. Spine/FX Atlas 일반 이미지 임의 변형 금지. 상세 화면 배치·단축키·API는 후속 설계. | DELEGATED_DECISION | SET-09; §8 | RETAINED | 공통 호출/Atlas 보호/후속 계약 |
| SETTING-P082 | - 프로그램 내부 GIF 미리보기(재생/정지/프레임 선택), 선택 프레임 PNG 변환, 전체 프레임 추출을 지원한다. 원본 보존, Workspace 저장, 대상 이미지 규격 검증. 프레임 순서 및 타이밍 정보 유지 가능한 형태로 관리. | DELEGATED_DECISION | SET-10 | RETAINED | GIF 재생/추출/순서/타이밍 |
| SETTING-P083 | - GIF 게임 직접 적용 및 자동 Spine 변환은 제외한다. 추출 PNG도 실제 대상 규격 검증 후에만 사용한다. | DELEGATED_DECISION | SET-10 | RETAINED | 직접 적용/자동 Spine 제외 |
| SETTING-P084 | SET-01\~10 Clarify 요구사항 논의 종료. SET-01/02 개별 사용자 승인, SET-03\~10 위임 결정. 기존 문서 내 후보 및 이전 수락 기준은 이력이며 최신 결정 절 우선. 문서 v1.0/Draft 및 미검증 유지(최종 기준 문서 통합·버전 승인 별도). 구현 우선순위 권장: P0 원본 보호/Workspace/검증/전달/기본 편집·템플릿, P1 전용 콘텐츠·의존성·가이드·공통 편집 연동, P2 GIF 및 고급 편집 보조. 실제 필수 파일/문법/기본값/충돌/게임 UI 지원/리소스 호환성/코드 라이선스는 Backend 기술 검증, 화면·단축키는 Frontend, 서비스/전달 계약은 Interface, 개별 테스트 및 게임 적용은 Test로 이관. 다른 소분류 및 모드 생성/내보내기 자체 문서는 수정하지 않는다. | DELEGATED_DECISION | §1/7/8/9 | SUPERSEDED | 현행 Confirmed 기준, 우선순위 및 후속 단계 유지 |
## 2026-12-04 독립 검토 반영

사용자 추천안 적용 요청에 따라 근거 및 GIF 결정 표현을 보완했다. 승인 근거의 문서 기록과 원 대화 검증을 구별한다. [보완 검토](PLAN-01-CODEX-REVIEW-SUPPLEMENT-2026-12-04.md). PLAN-01 진행 중.
