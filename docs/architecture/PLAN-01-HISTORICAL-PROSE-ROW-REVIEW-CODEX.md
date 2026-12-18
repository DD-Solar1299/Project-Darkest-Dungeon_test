# Hero Codex historical prose review
Historical Draft https://app.notion.com/p/42ac68f5db4c81cc892ad4cc53d222b7 ; current Confirmed https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7 ; settings https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc ; common https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049 . Approval evidence: historical 2026-12-02 HC-C01~04/10 and HD-U01~04 user decision sections; current REV-01~09 and priority approval; 12-03 CL-A delegated decision for P039 expansion. Documentary evidence not independently recovered chat. Partial is trace gap, not global omission. No code/test.
{"counts":{"NON_REQUIREMENT":5,"RELOCATED":2,"SUPERSEDED":5,"PARTIAL":1,"RETAINED":28,"EXPANDED":1},"approval":{"HISTORY_ONLY":5,"HISTORICAL_DECISION":26,"HISTORICAL_APPROVAL":11}}
| Row | Historical clause | Approval basis | Current correspondence | Disposition | Gap/note |
|---|---|---|---|---|---|
| CODEX-P001 | 기존 확정 요구사항의 재분류 초안. 신규 기능 승인 또는 구현 완료를 의미하지 않는다. 공통 원칙은 REQ-HERO-001 v1.1 참조. | HISTORY_ONLY | §1/6 | NON_REQUIREMENT | 이관 기록 |
| CODEX-P002 | - 스토리 만화는 독립 소분류가 아닌 영웅 관계 내부 기능으로 제공한다. 원본 영웅의 사용자 제공 만화 및 모드 추가 영웅의 만화 등록·조회·관리를 지원한다. | HISTORICAL_DECISION | HD-U01; HC-C01/10; §4 | RELOCATED | 만화 조회 유지, 등록 관리 설정 이관 |
| CODEX-P003 | - 전투, 야영, 상호작용, 이동, 소개, 강화 등 상황별 대사를 조회·관리한다. | HISTORICAL_DECISION | HD-001; HC-C02 | RELOCATED | 조회 검색 유지, 작성 번역 수정 설정 이관 |
| CODEX-P004 | - 원작에서 확인되는 영웅 간 관계 및 설명, 관련 일지와 스토리 콘텐츠를 조회한다. 근거 없는 관계를 확정하지 않는다. | HISTORICAL_DECISION | HD-002/U02; §4 | SUPERSEDED | 스토리 일지 유지, 기본 관계 자동 제공 제외 |
| CODEX-P005 | - 관련 영웅, 일지 및 콘텐츠가 존재하면 해당 위치로 직접 이동할 수 있다. | HISTORICAL_DECISION | HD-002/U02/U03; 공통 Viewer | PARTIAL | 일지 콘텐츠 링크 유지, 등록 관계의 관련 영웅 직접 이동 명시 부족 |
| CODEX-P006 | - 대사 화자 표시 형식은 기본 이름(Default Name)을 우선하고 괄호 안에 영웅 클래스 이름을 표시한다. 예: 디스마스(노상강도). 두 이름은 별도 데이터로 관리하며 현재 언어 설정을 적용한다. | HISTORICAL_DECISION | HD-001 | RETAINED | 기본 이름(클래스), 별도 데이터 및 현재 언어 |
| CODEX-P007 | - 해당 영웅이 포함된 원작 파티 이름과 구성원을 조회한다. | HISTORICAL_DECISION | HD-003 | RETAINED | 원작 파티 이름 및 구성원 |
| CODEX-P008 | - 영웅 전용 마을 이벤트 및 관련 마을 건물을 표시하고 해당 데이터로 이동할 수 있도록 한다. 영웅 구성의 건물 이용 조건·효과와 동일 원본 데이터를 참조한다. | HISTORICAL_DECISION | HD-004; §4 | RETAINED | 이벤트 건물 링크 및 동일 원본 |
| CODEX-P009 | - 영웅 전용·관련 추가 콘텐츠를 짧게 요약하여 확인하는 읽기 전용 영역이다. 별도 상세 편집 기능을 제공하지 않는다. | HISTORICAL_DECISION | HD-007 | RETAINED | 읽기 전용 요약 |
| CODEX-P010 | - 방패파괴자처럼 영웅과 함께 추가된 몬스터, 보스, 인카운터, 일지, 퀘스트, 버프·디버프, 효과, 아이템, 장신구, 기벽, 질병 등 실제 관련 콘텐츠를 유형별로 표시한다. | HISTORICAL_DECISION | HD-007 | RETAINED | 관련 콘텐츠 유형 목록 유지 |
| CODEX-P011 | - 각 관련 항목의 이름과 짧은 요약, 해당 데이터 위치로 이동하는 바로가기를 제공한다. 상세 조회 및 편집은 해당 Viewer 또는 Workspace에서 처리한다. | HISTORICAL_DECISION | HD-007; §4; 공통 Viewer | RETAINED | 이름 요약 링크, 상세 편집 담당 분리 |
| CODEX-P012 | - 근거가 확인된 관계만 전용·관련 콘텐츠로 표시한다. 동일 모드에 포함되었다는 사실만으로 영웅 전용 콘텐츠로 판정하지 않는다. | HISTORICAL_DECISION | HD-U03; HD-007 | RETAINED | 실제 근거, 동일 모드만으로 판정 금지 |
| CODEX-P013 | - 두 항목은 영웅 도감 내부의 독립 영역으로 구분하며, 각각 해당 이벤트가 확인된 영웅에게만 표시한다. 존재하지 않는 유형의 영역은 숨긴다. | HISTORICAL_DECISION | HD-004/005/006 | RETAINED | 별도 유형, 미존재 영역 숨김 |
| CODEX-P014 | - 이벤트 이름, 설명, 발동 조건, 진행 내용, 결과 및 보상 중 근거가 있는 정보를 표시한다. | HISTORICAL_DECISION | HD-004/005 | RETAINED | 근거 있는 이름 설명 조건 진행 결과 보상 |
| CODEX-P015 | - 관련 몬스터, 일지, 인카운터, 효과 등의 바로가기를 제공한다. 기존 더보기는 짧은 요약과 바로가기 중심의 읽기 전용 영역으로 유지한다. | HISTORICAL_DECISION | HD-005/007; §3 | RETAINED | 관련 링크 및 더보기 읽기 전용 |
| CODEX-P016 | - 원본 및 모드 영웅에 동일 기준을 적용한다. 전용 스킬·특수 메커니즘은 이벤트와 구분한다. | HISTORICAL_DECISION | HD-005/006; SM-010; SET-03 | RETAINED | 원본 모드 동일, 특수 스킬 및 메커니즘과 이벤트 구분은 설정 SET-03 명시 |
| CODEX-P017 | - 데이터 탐색 실패와 이벤트 미존재를 구분한다. 실제 이벤트 탐색·분류·연결 규칙 및 원작 영웅별 이벤트 목록은 기술 검토 대상으로 유지한다. | HISTORICAL_DECISION | HD-006; §5 | RETAINED | 실패/미존재 및 기술 검증 |
| CODEX-P018 | 기존 v1.0/Draft 및 검증 상태 유지. 구성 화면 예시는 제외하며 실제 게임 파일 검증이나 구현 완료를 의미하지 않는다. | HISTORICAL_DECISION | §1/5/6 | SUPERSEDED | Confirmed로 변경, 미검증 유지 |
| CODEX-P019 | - 파티 이름 조회는 도감, 매칭 표시는 뷰어, 생성·수정은 설정. 원본 규칙 준용. | HISTORICAL_DECISION | HD-003; §4/5 | RETAINED | 조회 매칭 편집 분리, 원본 규칙 |
| CODEX-P020 | - 마을 건물은 구성과 동일 원본 참조. 전용 콘텐츠의 상세 편집은 영웅 설정 또는 해당 Viewer/Workspace. | HISTORICAL_DECISION | HD-004; §4 | RETAINED | 동일 건물 원본 및 담당 편집 |
| CODEX-P021 | - 대분류 도감과 영웅 도감은 별도. | HISTORICAL_DECISION | §1 | RETAINED | 대분류 도감 별도 |
| CODEX-P022 | 상황별 대사 및 기본 이름(클래스) 표시, 관련 일지·만화·파티 조회, 전용 마을/특수 이벤트 분리 및 조건부 표시, 더보기 요약·링크, 탐색 실패와 미존재 구분. | HISTORICAL_DECISION | HD-001~007/U01 | RETAINED | 기존 AC 의미 유지 |
| CODEX-P023 | 관계 자동 추출·이벤트 파일 구조·파티 매칭 규칙·만화 등록 저장 방식, 특수 메커니즘 담당 위치. 우선순위 미지정. | HISTORICAL_DECISION | HD-U01/U02; SM-010; §5/7 | SUPERSEDED | 자동 관계 제외, 담당/우선순위 확정, 기술 검증 유지 |
| CODEX-P024 | - <mention url="https://app.notion.com/p/418c68f5db4c81f39f68dbbd195822bd">REQ-HERO-001 — Hero Viewer 요구사항 — v1.0</mention> | HISTORY_ONLY | §1 | NON_REQUIREMENT | 원문 참조 |
| CODEX-P025 | - 2026-12-02: 기존 요구사항 소분류별 재통합. 원본 기록 보존. 수락 기준은 검토 초안. | HISTORY_ONLY | §1/7 | NON_REQUIREMENT | 이관 이력 |
| CODEX-P026 | 기존 스토리 만화 요구사항의 '영웅 관계 내부'는 확정 명칭인 영웅 도감 내부를 의미한다. 기능 범위 변경 없음. | HISTORICAL_APPROVAL | §1; HC-C10 | RETAINED | 영웅 도감 명칭 |
| CODEX-P027 | 도감은 만화·대사·일지·파티 이름·이벤트·특수 메커니즘의 조회 및 관련 데이터 이동, 설정은 생성·수정·번역·Workspace 저장 담당으로 분리하는 후보를 기록한다. 도감의 기존 만화 등록·관리 및 대사 관리 요구는 삭제하지 않으며 공통 편집 호출 방식으로 유지할지 승인 후 결정한다. | HISTORICAL_DECISION | §4/7; HC-C01/02 | SUPERSEDED | 후보 대체, 도감 직접 편집 제외 |
| CODEX-P028 | 기존 수락 기준을 추적 가능한 표로 구체화한다. 아래 표를 검토 기준으로 사용하고 이전 기록은 보존한다. 모든 행은 미검증이며 후보 행은 승인 전 구현 완료 판정에서 제외한다. HB/HD/HSET-CORE는 신규 추적 ID이며 원본 기능 승인 상태를 변경하지 않는다. 공통 원본 보호·실제 데이터·Backend 정규화 기준 적용. 기술 검증이 필요한 항목은 검증 전 통과 처리하지 않는다. | HISTORICAL_DECISION | §2/공통 제약/§7 | RETAINED | AC 미검증 및 원본 보호 |
| CODEX-P029 | 이 결정은 앞선 조회·편집 책임 검토안 및 상충하는 문구보다 우선한다. 기존 기록은 이력으로 보존한다. | HISTORY_ONLY | §7 | NON_REQUIREMENT | 최신 결정 우선 기록 |
| CODEX-P030 | - HC-C01: 스토리 만화는 도감에서 조회만 제공한다. 등록·수정·삭제는 영웅 설정 담당. | HISTORICAL_APPROVAL | HD-U01; §4 | RETAINED | 만화 조회/편집 분리 |
| CODEX-P031 | - HC-C02: 대사는 도감에서 조회·검색한다. 작성·번역·수정은 영웅 설정 담당. | HISTORICAL_APPROVAL | HD-001; §4 | RETAINED | 대사 조회 검색/편집 분리 |
| CODEX-P032 | - HC-C03: 전용 장신구 및 세트는 관련 콘텐츠 요약·링크만 제공한다. 장착·효과·세트 조건은 영웅 구성 담당. | HISTORICAL_APPROVAL | HD-007; §4 | RETAINED | 전용 장신구 세트 요약, 구성 담당 |
| CODEX-P033 | - HC-C04 / HB-C07: 특수 메커니즘의 배경·스토리·관련 콘텐츠 조회 및 연결은 도감 담당(SM-010). 게임 동작·조건·효과·상태·계산은 구성 담당. 실제 데이터 수정은 도감에서 제공하지 않는다. | HISTORICAL_APPROVAL | SM-010; §4 | RETAINED | 배경과 동작 계산 분리 |
| CODEX-P034 | - HC-C10: 현행 명칭은 영웅 도감(Hero Codex)이며 과거 영웅 관계 표기는 역사 기록으로만 해석한다. | HISTORICAL_APPROVAL | §1/7 | RETAINED | Hero Codex 명칭 |
| CODEX-P035 | 특수 메커니즘 SM-001\~012는 <mention url="https://app.notion.com/p/42ac68f5db4c81d2a202d4406c6829a9">REQ-HERO-BUILD-001 — 영웅 구성 요구사항 — v1.0</mention>의 확정 요구사항을 참조한다. 일반 효과·특수 메커니즘·특수 이벤트는 구분한다. 근거 없는 배경·관계 생성 금지, 공통 Backend 데이터 사용. | HISTORICAL_APPROVAL | SM-010; HD-005; 공통 제약 | RETAINED | 구성 공통 참조, 실제 근거 |
| CODEX-P036 | 미확정 검토 유지: 만화 저장·등록 연동 방식, 관계 판정 및 자동 추출, 상세 UI, 기술 검증. 문서 Draft/미검증 유지. | HISTORICAL_DECISION | HD-U01/U02; §5/6 | SUPERSEDED | 자동 추출 제외, 저장/UI 검증 후속 |
| CODEX-P037 | 아래 결정은 이전 후보·미확정 문구 및 영웅 간 관계 자동 탐색 요구보다 우선한다. | HISTORY_ONLY | §7 | NON_REQUIREMENT | 최신 결정 우선 |
| CODEX-P038 | - HD-U01: 영웅 배경 만화(Hero Background Comic)는 공식 배경 만화를 기준으로 사용자 업로드 또는 지정 폴더의 영웅이름.cartoon 명명 규칙으로 등록한다. 프로그램 내부 저장만 지원하고 외부 경로 참조 방식은 제외한다. 도감은 조회, 등록·수정·삭제는 설정 담당. 등록된 영웅만 표시. 영웅과 만화 매칭을 확인하며 검증되지 않은 이미지 예시는 사용하지 않는다. | HISTORICAL_APPROVAL | HD-U01; §5 | RETAINED | 내부 저장, 명명 규칙, 매칭, 예시 제한 |
| CODEX-P039 | - HD-U02: 영웅 간 관계는 기본 제공하지 않으며 자동 추론하지 않는다. 사용자 추가 기능만 마련한다. 사용자가 등록하는 관계의 분류로 공식·데이터·분석·사용자 유형을 구분하고 근거 및 설명을 연결할 수 있다. 등록 관계가 없으면 조회 영역을 숨긴다. 등록·수정·삭제 연동의 상세 위치 및 저장 구조는 설계 검토. | HISTORICAL_APPROVAL | HD-U02; 12-03 CL-A | EXPANDED | 사용자 관계만, 설정 담당 확정; 저장/UI 후속 |
| CODEX-P040 | - HD-U03: 전용 콘텐츠와 관련 콘텐츠를 구분하고 실제 연결 근거를 표시한다. 동일 모드 포함만으로 관계 판정하지 않는다. 영웅 간 관계와 콘텐츠 데이터 연결은 별개이며 관련 콘텐츠 탐색은 유지한다. | HISTORICAL_APPROVAL | HD-U03; §7 | RETAINED | 전용/관련 구분, P2 확장 |
| CODEX-P041 | - HD-U04: 관계 조회는 목록형 기본, 관계도 추가 지원. 등록된 관계만 표시한다. | HISTORICAL_APPROVAL | HD-U04 | RETAINED | 목록 기본 관계도 추가, 등록만 |
| CODEX-P042 | 기술 검토: .cartoon이 파일·폴더·컨테이너인지, 안정적 영웅 식별자 매칭, 이미지 형식, 관계 저장 및 편집 연동, 콘텐츠 연결·이벤트·파티 규칙. 모든 수락 기준 미검증. 기존 대사·일지·스토리·파티·건물·전용 이벤트·더보기 요구 유지. | HISTORICAL_DECISION | §2/5/7 | RETAINED | 기술 검증 유지, AC 미검증 |