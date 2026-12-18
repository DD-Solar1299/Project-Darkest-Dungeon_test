# REM-08 body crosswalk
Exact table-first-cell comparison, not semantic equivalence. Old-only rows are review candidates, not omissions. Preserve all original conditions.
## HERO
Old https://app.notion.com/p/418c68f5db4c81f39f68dbbd195822bd
Current https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049
Old rows 10; current 10
### Old-only
- | REQ-HERO-020 | Hero Record | 실제 기본정보, Source, Skill, 장비, 관련 파일 조회 | Hero 상세 |
- | SAVE-01 | Steam 및 로컬 세이브 경로 탐색 |
- | SAVE-02 | 세이브 바이너리 형식과 디코딩 |
- | SAVE-03 | 캐릭터 고유 식별 및 클래스 매핑 |
- | SAVE-04 | 세이브의 모드 구성 및 데이터 연결 |
- | SAVE-05 | 수동 갱신 또는 자동 변경 감지 |
- | SAVE-06 | 던전 진행, 사망, 마을 시설 이용 등 특수 상태 |
- | SAVE-07 | 저장값과 계산값 구분 및 계산 검증 |
- | SAVE-08 | 사용자 구성 복사 방식 |
- | SAVE-09 | 게임 실행 중 일관된 읽기 및 원본 보호 |
### Shared ID source comparison

## LOC
Old https://app.notion.com/p/418c68f5db4c814c8d44ef3dd9312fad
Current https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8
Old rows 4; current 23
### Old-only
- | LOC-001 | 게임·모드 Localization | 한국어/영어 및 확장 언어 문자열 표시 | 현지화 이름·문장 |
- | LOC-002 | 프로그램 UI 언어 파일 | UI 자체의 다국어 선택, 별도 번역 파일 확장 | UI 텍스트 |
- | LOC-003 | 실제 Data ID | Localization 키/값 누락 탐지 | Missing 목록 |
- | LOC-004 | 게임 설정·기존/타 언어 loc2·다른 Source | Localization 생성 후보 및 사용자 검토 | 사용자 변경/Export |
### Shared ID source comparison

## VIEWER
Old https://app.notion.com/p/42ac68f5db4c81e582e3cce7cfaf86bf
Current https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926
Old rows 8; current 25
### Old-only

### Shared ID source comparison
- REQ-HERO-020
  - old | REQ-HERO-020 | Hero Record | 기본정보, Source, Skill, 장비, Art Resource, 관련 파일 |
  - current | REQ-HERO-020 | 기본 | Data ID, Source, Localization, Skin, Combat Skill, Action/Animation, Weapon/Armour, Art Resource, Related Files; Basic/Source/Raw/Localization/User Changes/Related 조회 | 기존 |
- HV-RANGE-001
  - old | HV-RANGE-001 | 사용 위치 | 선택 스킬의 아군 1\~4열 중 사용 가능한 위치를 표시한다. |
  - current | HV-RANGE-001 | 기본/확장 | 선택 스킬 사용 가능 아군 1\~4열 표시 | 기존 |
- HV-RANGE-002
  - old | HV-RANGE-002 | 대상 범위 | 공격·회복·지원 대상 위치, 아군·적군·자신·무작위 및 단일·다중 대상 유형을 실제 데이터 기준으로 구분한다. |
  - current | HV-RANGE-002 | 기본/확장 | 공격·회복·지원 대상 위치, 단일/다중, 자신/아군/적군/무작위 유형 표시 | 기존 |
- HV-RANGE-003
  - old | HV-RANGE-003 | 배치 판정 | 현재 배치에서 스킬 사용 가능 여부 및 유효 대상을 판별한다. 원작 열 표시 방식 참고. |
  - current | HV-RANGE-003 | 확장 | 현재 배치 기반 스킬 사용 가능 여부 및 유효 대상 판별 | 기존 |
- HV-RESULT-001
  - old | HV-RESULT-001 | 전투 결과 | 영웅 구성의 최종 능력치, 선택 스킬, 대상 몬스터 방어력·HP 등을 연동하여 피해량 및 대상 잔여 HP를 표시한다. |
  - current | HV-RESULT-001 | 확장 | 구성 최종 능력치·선택 스킬·대상 방어력/HP 기반 피해량 및 잔여 HP | 기존 |
- HV-RESULT-002
  - old | HV-RESULT-002 | 관련 데이터 | Skill, Effect, Monster 바로가기 및 기존 애니메이션 조회 유지. |
  - current | HV-RESULT-002 | 확장 | Skill/Effect/Monster 바로가기 및 기존 애니메이션 유지 | 기존 |
- HV-PARTY-001
  - old | HV-PARTY-001 | 파티 이름 | 구성된 파티가 DD1 원본 규칙에 일치하면 해당 파티 이름 표시. |
  - current | HV-PARTY-001 | 확장 | 원본 규칙 일치 시 파티 이름 표시 | 기존 |
- HV-PARTY-001
  - old | HV-PARTY-001 | 파티 조합 | 원본 규칙 매칭 | 일치하는 파티 이름 표시 | 미검증 |
  - current | HV-PARTY-001 | 확장 | 원본 규칙 일치 시 파티 이름 표시 | 기존 |
## BUILD
Old https://app.notion.com/p/42ac68f5db4c81d2a202d4406c6829a9
Current https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c
Old rows 32; current 44
### Old-only
- | SAVE-01 | Steam 및 로컬 세이브 경로 탐색 |
- | SAVE-02 | 세이브 바이너리 형식과 디코딩 |
- | SAVE-03 | 캐릭터 고유 식별 및 클래스 매핑 |
- | SAVE-04 | 세이브의 모드 구성 및 데이터 연결 |
- | SAVE-05 | 수동 갱신 또는 자동 변경 감지 |
- | SAVE-06 | 던전 진행, 사망, 마을 시설 이용 등 특수 상태 |
- | SAVE-07 | 저장값과 계산값 구분 및 계산 검증 |
- | SAVE-08 | 사용자 구성 복사 방식 |
- | SAVE-09 | 게임 실행 중 일관된 읽기 및 원본 보호 |
### Shared ID source comparison
- HB-005
  - old | HB-005 | 기벽·질병·효과 | 적용/부여 구분 | 현재 효과와 부여 가능 효과 분리 | 미검증 |
  - current | HB-005 | 기벽·질병·효과·스킬 | 가상 적용 및 효과 구분 | 현재 적용 효과와 부여 가능 효과 분리; 기절·출혈·중독·표식·이동 등 표시 | P0 |
- HB-006
  - old | HB-006 | 구성·조건 | 최종 스탯 계산 | 검증된 계산값 및 뷰어 전달 | 미검증 |
  - current | HB-006 | 기본 스탯 및 가상 구성 | 검증된 조건·효과 기반 계산 | 기본값·최종값 구분, 영웅 뷰어에 최종값·스킬 범위·대상 유형 전달; 미검증 값 명시 | P0 |
- HB-007
  - old | HB-007 | 건물·영웅 조건 | 관계 조회 | 이용 제한·비용·회복량 등 근거 표시 | 미검증 |
  - current | HB-007 | 건물·영웅·기벽·효과 | 관련 건물 조회 | 장비/스킬 강화·치료·스트레스 해소, 이용 제한·비용·회복량·조건 중 근거 있는 값 및 링크 | P1 |
- HB-008
  - old | HB-008 | 설명 Toggle·Hover·클릭 | 설명 조작 | Tooltip/상세/Pin/ESC 및 관련 링크 | 미검증 |
  - current | HB-008 | 전역/화면별 설정·Hover·클릭 | 설명 토글·짧은/상세 설명·Pin·ESC | 화면별 설정 우선; Hover 이탈 닫힘, Pin 유지, ESC 닫힘, OFF에서도 클릭 상세 및 관련 링크; 존재하는 수치·조건·지속·범위·출처 표시 | P1 |
- HB-009
  - old | HB-009 | 기본/사용자/세이브 | 모드 선택 | 모드 구분, 슬롯→클래스→캐릭터 선택 | 미검증 |
  - current | HB-009 | 기본/사용자/세이브 모드 | 모드 선택 및 슬롯→클래스→캐릭터 선택 | 동일 클래스 복수 캐릭터 Dropdown, 이름·레벨 및 고유 ID 구분; 별도 사이드바 없음 | P0 |
- HB-010
  - old | HB-010 | 실제 세이브 | 조회·가상 복사 | 저장값/계산값 구분, 누락 임의 생성 금지, 원본 불변 | 미검증 |
  - current | HB-010 | 세이브 및 게임/모드 정의 | 읽기 전용 조회·가상 복사 | 이름·ID·클래스·레벨·XP·HP·스트레스·장비·스킬·장신구·기벽·질병·효과·스킨·특수 상태 중 추출 가능한 값; 저장값/계산값 구분, 원본 불변, 뷰어 전달 | P1 |
- SM-001
  - old | SM-001 | 메커니즘 및 관련 데이터 탐색 |
  - current | SM-001 | 고유 규칙 및 관련 데이터 탐색 | ; | SM-001 | 고유 규칙이 있는 데이터에서 근거와 관련 참조를 반환 | P2 |
- SM-002
  - old | SM-002 | 존재하는 영웅만 조건부 표시 |
  - current | SM-002 | 존재하는 영웅만 표시 | ; | SM-002 | 존재 확인 시 표시, 미존재 시 숨김, 탐색 실패 별도 표시 | P2 |
- SM-003
  - old | SM-003 | 복수 메커니즘 지원 |
  - current | SM-003 | 복수 메커니즘 지원 | ; | SM-003 | 복수 규칙이 존재하면 각각 조회 가능 | P2 |
- SM-004
  - old | SM-004 | 형태·태세·자원·단계 상태 표시 |
  - current | SM-004 | 형태·태세·자원·단계 상태 표시 | ; | SM-004 | 실제 지원 상태와 현재 값을 표시 | P2 |
- SM-005
  - old | SM-005 | 발동 조건 및 사용 제한 |
  - current | SM-005 | 발동 조건·사용 제한 표시 | ; | SM-005 | 실제 발동 조건 및 제한 표시 | P2 |
- SM-006
  - old | SM-006 | 지원 가능한 가상 상태 변경 |
  - current | SM-006 | 지원 가능한 가상 상태 변경 | ; | SM-006 | 지원 상태만 가상 변경, 원본 불변 | P2 |
- SM-007
  - old | SM-007 | 최종 능력치 연동 |
  - current | SM-007 | 최종 능력치 연동 | ; | SM-007 | 검증된 상태 변화에 따른 최종 스탯 반영 | P2 |
- SM-008
  - old | SM-008 | 사용 가능 스킬 연동 |
  - current | SM-008 | 사용 가능 스킬 연동 | ; | SM-008 | 검증된 상태에 따른 사용 가능 스킬 반영 | P2 |
- SM-009
  - old | SM-009 | 뷰어에 상태 및 관련 데이터 전달 |
  - current | SM-009 | 뷰어에 상태 및 관련 데이터 전달 | ; | SM-009 | 가상 상태 및 관련 데이터를 뷰어에 전달 | P2 |
- SM-010
  - old | SM-010 | 도감에 배경·스토리·전용 콘텐츠 연결 |
  - current | SM-010 | 도감 배경·스토리·전용 콘텐츠 연결 | ; | SM-010 | 동일 메커니즘 참조로 도감 배경 및 콘텐츠 연결, 중복 파싱 금지 | P2 |
- SM-011
  - old | SM-011 | 원본 및 모드 영웅 동일 기준 |
  - current | SM-011 | 원본·모드 동일 기준 | ; | SM-011 | 원본 및 모드에 동일 근거 기준 적용 | P2 |
- SM-012
  - old | SM-012 | 분석 불가·미지원 구분 |
  - current | SM-012 | 분석 불가·미지원 구분 | ; | SM-012 | 분석 불가와 미지원 구분, 임의 계산 금지 | P2 |
- HB-U01
  - old | HB-U01 | 영웅 선택 및 역할군 지정·저장 | 복수 역할, 주력/보조, 추천 열, 사용자 해시태그 표시 및 재조회 |
  - current | HB-U01 | 초기 추천표·원본 정보·분석·사용자 선택 | 딜러/탱커(보호)/힐러/스트레스 힐러/서포터(기절·표식·도트) 복수 분류 | 주력·보조·추천 배치 표시, 화면 하단 사용자 역할군 해시태그 지정·저장·재조회; 추천과 공식 원본 구분 | P1 |
- HB-U02
  - old | HB-U02 | 원본/분석/사용자 태그 조회 | 출처 구분 및 원본 불변 |
  - current | HB-U02 | 원본·분석·사용자 태그 | 출처별 분류 및 사용자 태그 관리 | 원본 불변, 사용자 태그 추가·수정·삭제·저장, 분석 태그 구분 | P1 |
- HB-U03
  - old | HB-U03 | 특화 구성 저장·복사·공유·불러오기·삭제 | 독립 구성 관리 및 원본 불변, 누락 참조 식별 |
  - current | HB-U03 | 기본 또는 세이브 복사 구성 | 기벽·질병·장신구·장비·스킬·효과·특수 상태 등 가상 구성 저장/불러오기/복사/삭제/공유 | 복수 독립 구성 관리; 공유 Import/Export 및 누락 의존성 표시; Custom Mod와 구분 | P1 |
- HB-U04
  - old | HB-U04 | 두 구성 선택 | 능력치 및 구성 항목 차이 표시 |
  - current | HB-U04 | 동일 영웅의 두 구성 | 기본↔사용자 및 사용자↔사용자 구성 비교 | 능력치·저항력·장비·스킬·장신구·기벽·질병·효과 및 차이 표시 | P1 |
- HB-U05
  - old | HB-U05 | 직접 수치 변경 모드 선택 | 정상 계산값과 변경값 분리, 원본 불변 |
  - current | HB-U05 | 가상 구성 및 직접 수치 입력 | 일반 계산 모드와 별도 직접 변경 모드 | 정상 계산값과 직접 변경값 구분, 직접 변경값 초기화 및 정상 계산 모드 복귀 가능, 원본·실제 모드 불변 | P1 |
## SETTING
Old https://app.notion.com/p/42ac68f5db4c8160b39eccb19556bc24
Current https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc
Old rows 57; current 41
### Old-only

### Shared ID source comparison
- HSET-001
  - old | HSET-001 | 기본 정보 | ID, 클래스 이름, 기본 이름, 태그, 역할군 |
  - current | HSET-001 | 기본 정보 | Hero ID/클래스명/기본 이름/태그/역할군/설명/제작 메타데이터; 게임 태그와 프로그램 분류 구분 | P0 |
- HSET-002
  - old | HSET-002 | 능력치 | 기본 수치, 저항력, 성장 단계 |
  - current | HSET-002 | 능력치 | HP/ACC/DMG 최소·최대/CRIT/DODGE/PROT/SPD, 기절·중독·출혈·이동·질병·약화·죽음의 일격·함정 저항, 성장 및 지원 특수 능력치; 실제 원본 필드와 계산값 구분 | P0 |
- HSET-003
  - old | HSET-003 | 전투 스킬 | 사용 위치, 대상 범위, 공격 유형, 레벨별 수치 |
  - current | HSET-003 | 전투 스킬 | ID/이름/설명/아이콘, 공격 유형, 사용 위치 1\~4, 아군·적군·자신 및 단일/복수/무작위 대상, 명중/피해/치명타, 이동, 제한/조건, 효과, 강화, Animation/FX/Sound, 지원 특수 메커니즘 | P0 |
- HSET-004
  - old | HSET-004 | 야영 스킬 | 비용, 대상, 조건, 효과 |
  - current | HSET-004 | 야영 스킬 | ID/이름/설명/아이콘, 시간 비용, 대상, HP/스트레스 회복, 효과, 조건, 제한, 대사 | P0 |
- HSET-005
  - old | HSET-005 | 효과 | 발동 조건, Effect 연결, 버프·디버프 |
  - current | HSET-005 | 효과 | Effect ID 생성/수정/참조, 발동 조건/대상/확률/지속/중첩, Buff/Debuff/상태 변화 및 관련 데이터 연결 | P0 |
- HSET-006
  - old | HSET-006 | 장비 | 무기·방어구 강화 단계, 수치, 이미지 |
  - current | HSET-006 | 장비 | 무기/방어구 이름·설명·이미지·수치, 강화 단계·비용·조건·리소스 | P0 |
- HSET-007
  - old | HSET-007 | 전용 콘텐츠 | 장신구·세트·전용 조건·특수 메커니즘 |
  - current | HSET-007 | 전용 콘텐츠 | 장신구/세트/기벽/질병/아이템, 마을/특수 이벤트, 몬스터/보스/인카운터/퀘스트, 특수 메커니즘 구성·연결 | P1 |
- HSET-008
  - old | HSET-008 | 마을 건물 | 이용 제한, 비용, 회복량, 조건 |
  - current | HSET-008 | 마을 건물 | 영웅별 이용 가능 여부/제한/비용/회복/효과/대사; 공용 건물 설정 구분 | P1 |
- HSET-009
  - old | HSET-009 | 대사·스토리 | 상황별 대사, 만화, 일지 등록·수정·번역 |
  - current | HSET-009 | 대사·스토리 | 전투/야영/탐험/마을/특수 대사, 만화 등록·교체·순서, 일지, 파티 이름·구성·배치, 번역 | P1 |
- HSET-010
  - old | HSET-010 | 리소스 연결 | Skill·Action·Animation·FX·Icon·사운드 연결 |
  - current | HSET-010 | 리소스 | Skill/Action/Animation/Spine Skeleton·Atlas·Texture/FX/Icon/Portrait/Background/Sound 등록·참조·연결 | P1 |
- HSET-011
  - old | HSET-011 | Localization | 누락 문자열 생성, 다른 언어 참조 |
  - current | HSET-011 | Localization | 문자열 ID, 언어별 편집, 누락 생성, 타 언어 참조, 검색, 중복 검사, 변경 비교, 지원 형식 출력용 데이터 | P0 |
- HSET-012
  - old | HSET-012 | 변경 관리 | Raw Data와 User Changes 비교 |
  - current | HSET-012 | 변경 관리 | Raw Data/User Changes, 비교, 이력, Undo/Redo, Reset, 검증 | P0 |
- HSET-013
  - old | HSET-013 | 파일 관리 | 전체/선택 복사, Import, 충돌 처리 |
  - current | HSET-013 | 파일 관리 | 전체/선택 복사, Import, Workspace 파일 생성/수정/삭제, 경로·의존성·충돌 검사 | P0 |
- HSET-014
  - old | HSET-014 | 스킨 연동 | 팔레트·병합 구성은 영웅 스킨 기능 재사용 |
  - current | HSET-014 | 스킨 연동 | 등록/선택/팔레트/병합/기본 스킨/호환성/미리보기 공통 기능 재사용 | P1 |
- HSET-CORE-001
  - old | HSET-CORE-001 | 기존 영웅 | 수정 | Workspace 변경 데이터 | 미검증 |
  - current | HSET-CORE-001 | 기존 영웅 | 수정 | Workspace 변경 데이터 | P0 |
- HSET-CORE-002
  - old | HSET-CORE-002 | 신규 영웅 | 생성 | 검증된 기본 폴더·파일·디폴트 및 제작 가이드 | 미검증 |
  - current | HSET-CORE-002 | 신규 정보 | 생성 | 검증된 기본 구조·데이터·가이드 (SET-02) | P0 |
- HSET-CORE-003
  - old | HSET-CORE-003 | 문자열·리소스 | 번역·등록·연결 | Localization 및 참조 구성, 자동 Spine/스킨/사운드 제작 제외 | 미검증 |
  - current | HSET-CORE-003 | 문자열·리소스 | 번역·등록 | Localization 및 참조 구성 | P0/P1 |
- HSET-CORE-004
  - old | HSET-CORE-004 | 전용 콘텐츠·이벤트 | 생성·수정 | 마을/특수 이벤트 구분, 근거 있는 조건·결과·관계 | 미검증 |
  - current | HSET-CORE-004 | 전용 콘텐츠 | 생성·수정 | 마을/특수 이벤트 구분, 근거 있는 조건·결과·관계 | P1 |
- HSET-CORE-005
  - old | HSET-CORE-005 | 파티 이름·구성원 | 생성·수정 | 원본 규칙 준용, Workspace 저장 | 미검증 |
  - current | HSET-CORE-005 | 파티 이름·구성원 | 생성·수정 | 원본 ID/조합/배치/Localization 규칙 준용 | P1 |
- HSET-CORE-006
  - old | HSET-CORE-006 | 복수 소스·변경값 | 충돌 검사·해결 | 중복 가능 여부 및 검증 결과 | 미검증 |
  - current | HSET-CORE-006 | 영웅 Workspace | 충돌 검사 | 영웅 단위 데이터·참조 충돌 결과 및 해결 | P0 |
- HSET-CORE-007
  - old | HSET-CORE-007 | UI 편집 대상 | 공통 엔진 호출·조작 | 문자/이미지/변수/Tooltip 조정, 계층·선택·정렬·가시성·Undo/Redo·Edit/Preview 구분 | 미검증 |
  - current | HSET-CORE-007 | UI 대상 | 공통 편집기 호출 | 지원 속성 편집 및 미리보기 | P1 |
- HSET-CORE-008
  - old | HSET-CORE-008 | 이미지·대상 규격 | 공통 이미지 편집 | Crop/Zoom/위치/비율/출력 크기/미리보기, Atlas 임의 변경 금지 | 미검증 |
  - current | HSET-CORE-008 | 이미지 대상 | 공통 편집기 호출 | 규격에 맞는 Workspace 결과, Atlas 보호 | P1 |
- HSET-CORE-009
  - old | HSET-CORE-009 | 검증 Workspace | Export | 게임 지원 범위 내 Custom Mod, 원본 불변 | 미검증 |
  - current | HSET-CORE-009 | 검증 Workspace | 제작 완료 | 기본 모드 내보내기 전달, 추가 통합 시 모드 생성 경유 | P0 |
- HSET-001
  - old | HSET-001 | ID 및 참조 검사, 클래스명, 기본 이름, 태그, 역할군(게임 태그와 프로그램 분류 구분), 설명, 제작용 메타데이터 |
  - current | HSET-001 | 기본 정보 | Hero ID/클래스명/기본 이름/태그/역할군/설명/제작 메타데이터; 게임 태그와 프로그램 분류 구분 | P0 |
- HSET-002
  - old | HSET-002 | HP, ACC, DMG 최소/최대, CRIT, DODGE, PROT, SPD, 저항력, 성장 및 지원되는 특수 능력치; 실제 발생 원본 필드 구분 |
  - current | HSET-002 | 능력치 | HP/ACC/DMG 최소·최대/CRIT/DODGE/PROT/SPD, 기절·중독·출혈·이동·질병·약화·죽음의 일격·함정 저항, 성장 및 지원 특수 능력치; 실제 원본 필드와 계산값 구분 | P0 |
- HSET-003
  - old | HSET-003 | 전투 스킬 ID/이름/설명/아이콘, 공격 유형, 사용 위치, 아군·적군·자신 대상 및 단일/복수/무작위 범위, 명중/피해/치명타, 이동, 사용 제한/조건, 효과, 강화 단계, Animation/FX/Sound, 지원되는 특수 메커니즘 |
  - current | HSET-003 | 전투 스킬 | ID/이름/설명/아이콘, 공격 유형, 사용 위치 1\~4, 아군·적군·자신 및 단일/복수/무작위 대상, 명중/피해/치명타, 이동, 제한/조건, 효과, 강화, Animation/FX/Sound, 지원 특수 메커니즘 | P0 |
- HSET-004
  - old | HSET-004 | 야영 스킬 ID/이름/설명/아이콘, 시간 비용, 대상, 체력/스트레스 회복, 효과, 조건, 제한, 대사 |
  - current | HSET-004 | 야영 스킬 | ID/이름/설명/아이콘, 시간 비용, 대상, HP/스트레스 회복, 효과, 조건, 제한, 대사 | P0 |
- HSET-005
  - old | HSET-005 | Effect ID 생성/수정/참조, 발동 조건, 대상, 확률, 지속, 중첩, Buff/Debuff, 상태 변화, 관련 데이터 연결 |
  - current | HSET-005 | 효과 | Effect ID 생성/수정/참조, 발동 조건/대상/확률/지속/중첩, Buff/Debuff/상태 변화 및 관련 데이터 연결 | P0 |
- HSET-006
  - old | HSET-006 | 무기/방어구 이름·설명·이미지·수치, 강화 단계·비용·조건 및 리소스 |
  - current | HSET-006 | 장비 | 무기/방어구 이름·설명·이미지·수치, 강화 단계·비용·조건·리소스 | P0 |
- HSET-007
  - old | HSET-007 | 전용 장신구/세트/기벽/질병/아이템, 마을/특수 이벤트, 몬스터/보스/인카운터/퀘스트 및 특수 메커니즘 구성·연결 |
  - current | HSET-007 | 전용 콘텐츠 | 장신구/세트/기벽/질병/아이템, 마을/특수 이벤트, 몬스터/보스/인카운터/퀘스트, 특수 메커니즘 구성·연결 | P1 |
- HSET-008
  - old | HSET-008 | 영웅별 건물 이용 가능 여부/제한/비용/회복/효과/대사; 공용 건물 설정과 구분 |
  - current | HSET-008 | 마을 건물 | 영웅별 이용 가능 여부/제한/비용/회복/효과/대사; 공용 건물 설정 구분 | P1 |
- HSET-009
  - old | HSET-009 | 전투/야영/탐험/마을/특수 대사, 만화 등록·교체·순서, 일지, 파티 이름·구성·배치, 번역 |
  - current | HSET-009 | 대사·스토리 | 전투/야영/탐험/마을/특수 대사, 만화 등록·교체·순서, 일지, 파티 이름·구성·배치, 번역 | P1 |
- HSET-010
  - old | HSET-010 | Skill/Action/Animation/Spine Skeleton·Atlas·Texture/FX/Icon/Portrait/Background/Sound 등록·참조·연결; 자동 리소스 제작 제외 |
  - current | HSET-010 | 리소스 | Skill/Action/Animation/Spine Skeleton·Atlas·Texture/FX/Icon/Portrait/Background/Sound 등록·참조·연결 | P1 |
- HSET-011
  - old | HSET-011 | 문자열 ID, 언어별 편집, 누락 생성, 타 언어 참조, 검색, 중복 검사, 변경 비교, 지원 형식 출력용 데이터 구성 |
  - current | HSET-011 | Localization | 문자열 ID, 언어별 편집, 누락 생성, 타 언어 참조, 검색, 중복 검사, 변경 비교, 지원 형식 출력용 데이터 | P0 |
- HSET-012
  - old | HSET-012 | 영웅 Workspace의 Raw Data/User Changes, 비교, 이력, Undo/Redo, Reset, 검증 |
  - current | HSET-012 | 변경 관리 | Raw Data/User Changes, 비교, 이력, Undo/Redo, Reset, 검증 | P0 |
- HSET-013
  - old | HSET-013 | 영웅 제작 범위 내 전체/선택 복사, Import, 파일 생성/수정/삭제, 경로·의존성·충돌 검사 |
  - current | HSET-013 | 파일 관리 | 전체/선택 복사, Import, Workspace 파일 생성/수정/삭제, 경로·의존성·충돌 검사 | P0 |
- HSET-014
  - old | HSET-014 | 영웅 스킨 등록/선택/팔레트/병합/기본 스킨/호환성/미리보기 기능 재사용 |
  - current | HSET-014 | 스킨 연동 | 등록/선택/팔레트/병합/기본 스킨/호환성/미리보기 공통 기능 재사용 | P1 |
- HSET-CORE-006
  - old | HSET-CORE-006 | 영웅 Workspace | 데이터·참조 검증 | 영웅 단위 충돌 결과 표시; 모드 간 통합 충돌은 모드 생성 담당 | 미검증 |
  - current | HSET-CORE-006 | 영웅 Workspace | 충돌 검사 | 영웅 단위 데이터·참조 충돌 결과 및 해결 | P0 |
- HSET-CORE-009
  - old | HSET-CORE-009 | 검증된 영웅 Workspace | 제작 완료 | 기본적으로 모드 내보내기에 전달; 추가 병합/관리 시 모드 생성 경유; 원본 불변 | 미검증 |
  - current | HSET-CORE-009 | 검증 Workspace | 제작 완료 | 기본 모드 내보내기 전달, 추가 통합 시 모드 생성 경유 | P0 |
- SET-02-01
  - old | SET-02-01 | 기본 템플릿(검증된 기본값/구조), 참조 템플릿(기존 영웅 기반), 빈 템플릿(최소 Workspace) |
  - current | SET-02-01 | 기본/참조/빈 템플릿 선택 | 검증된 기본 구조/참조 기반/최소 Workspace |
- SET-02-02
  - old | SET-02-02 | 단계별 제작 마법사: 방식→기본 정보→Workspace→데이터→리소스→추가 콘텐츠→편집→검증 |
  - current | SET-02-02 | 단계별 제작 마법사 | 방식→정보→Workspace→데이터→리소스→추가 콘텐츠→편집→검증 |
- SET-02-03
  - old | SET-02-03 | 신규 Hero ID 입력 및 유효성/중복 검사 |
  - current | SET-02-03 | Hero ID 입력·검사 | 유효 ID 또는 중복/오류 안내 |
- SET-02-04
  - old | SET-02-04 | 템플릿별 검증된 폴더·데이터 자동 생성; 빈 템플릿은 최소 구조 |
  - current | SET-02-04 | 템플릿별 자동 생성 | 검증된 폴더·데이터; 빈 템플릿 최소 구조 |
- SET-02-05
  - old | SET-02-05 | 기존 영웅 데이터·리소스 선택 복사 또는 지원되는 참조 |
  - current | SET-02-05 | 참조 영웅 항목 선택 | 선택 복사 또는 지원되는 참조 |
- SET-02-06
  - old | SET-02-06 | ID 변경 시 소유 데이터와 공용 참조 구분, 내부 참조 검사; 무조건 일괄 치환 금지 |
  - current | SET-02-06 | ID 변경 | 소유 데이터/공용 참조 구분 및 내부 참조 검사; 일괄 치환 금지 |
- SET-02-07
  - old | SET-02-07 | 기존/사용자 리소스 등록·연결, 자동 Spine/스킨/사운드 제작 제외 |
  - current | SET-02-07 | 기존/사용자 리소스 | 등록·연결 |
- SET-02-08
  - old | SET-02-08 | Localization ID 및 초기 언어 구조 생성 |
  - current | SET-02-08 | 언어/문자열 | Localization 초기 구조 |
- SET-02-09
  - old | SET-02-09 | 중간 저장·재개, Created/Editing/Incomplete/Invalid/Ready/Transferred 상태(명칭은 설계용) |
  - current | SET-02-09 | 작업 중 저장·재개 | Created/Editing/Incomplete/Invalid/Ready/Transferred 상태(명칭 설계용) |
- SET-02-10
  - old | SET-02-10 | 필수 파일·ID·참조 검증 및 누락 안내; 미완성 저장 허용, 검증 실패 전달 차단 |
  - current | SET-02-10 | 필수 파일/ID/참조 검증 | 누락 안내, 미완성 저장 허용, 오류 전달 차단 |
- SET-03
  - old | SET-03 | 선택 콘텐츠 | 추가/제거 | 선택 범위만 구성, 의존성 검사, 실제 근거 있는 연결 | 미검증 |
  - current | SET-03 | 선택 콘텐츠 | 추가/제거 | 선택 범위 및 의존성, 근거 있는 관계 |
- SET-04
  - old | SET-04 | 충돌 데이터 | 검사·해결 | 근거/출처/해결 결과 표시, 무단 덮어쓰기 없음 | 미검증 |
  - current | SET-04 | 충돌 데이터 | 검사·해결 | 출처/근거/해결 결과, 무단 덮어쓰기 없음 |
- SET-05
  - old | SET-05 | 참조/복사/외부 리소스 | 등록·검증 | 의존성 및 누락/경로 오류 확인, 원본 불변 | 미검증 |
  - current | SET-05 | 리소스 | 등록·검증 | 의존성/누락/경로 오류, 원본 불변 |
- SET-06
  - old | SET-06 | 편집 필드/누락 항목 | 도움말 호출 | 근거 있는 규격·예시·제작 방법 및 미검증 표시 | 미검증 |
  - current | SET-06 | 필드/누락 | 도움말 | 근거 있는 규격/예시/제작법 및 미검증 표시 |
- SET-07
  - old | SET-07 | 제작 목적/검증 결과 | 전달 | 목적 분류 및 담당 도구로 전달, 직접 패키징 없음 | 미검증 |
  - current | SET-07 | 목적/검증 결과 | 전달 | 담당 도구 전달, 직접 패키징 없음 |
- SET-08
  - old | SET-08 | 영웅 Workspace | 편집·저장·검증·전달 | 중간 복구, 오류 복귀, 변경 시 재검증, 기본 내보내기 경로 | 미검증 |
  - current | SET-08 | Workspace | 편집·저장·검증 | 중간 복구/오류 복귀/재검증/기본 내보내기 경로 |
- SET-09
  - old | SET-09 | UI/이미지 대상 | 공통 엔진 호출 | 지원되는 편집/미리보기 및 Workspace 결과, Atlas 보호 | 미검증 |
  - current | SET-09 | UI/이미지 | 공통 엔진 호출 | 지원 편집/미리보기/Workspace 결과, Atlas 보호 |
- SET-10
  - old | SET-10 | GIF | 미리보기·추출 | 선택/전체 PNG 추출, 원본 불변, 직접 게임 적용 제외 | 미검증 |
  - current | SET-10 | GIF | 미리보기·추출 | 선택/전체 PNG, 원본 불변, 직접 게임 적용 제외 |
## CODEX
Old https://app.notion.com/p/42ac68f5db4c81cc892ad4cc53d222b7
Current https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7
Old rows 7; current 15
### Old-only

### Shared ID source comparison
- HD-002
  - old | HD-002 | 만화·일지·관계 | 등록/조회/관리 범위 확인 | 기존 만화 기능 보존, 근거 있는 관계와 링크 | 미검증 |
  - current | HD-002 | 스토리·일지·배경 자료 | 근거 있는 배경 및 일지 조회 | 관련 콘텐츠 설명 및 링크; 영웅 간 기본 관계 생성 없음 | P0 |
- HD-003
  - old | HD-003 | 파티 정의 | 조회 | 실제 파티 이름 및 구성원 | 미검증 |
  - current | HD-003 | 파티 정의·영웅 ID | 해당 영웅 포함 파티 조회 | 실제 파티 이름 및 구성원, 뷰어 매칭/설정 편집 연동 | P1 |
- HD-006
  - old | HD-006 | 이벤트 없음/탐색 실패 | 상태 판별 | 미존재 영역 숨김, 실패와 구분 | 미검증 |
  - current | HD-006 | 이벤트 탐색 결과 | 존재·미존재·실패 구분 | 미존재 영역 숨김, 탐색 실패 별도 표시; 원본·모드 동일 기준 | P0 |
- HD-U01
  - old | HD-U01 | 사용자 등록 또는 폴더 탐색 후 영웅 선택 | 내부 저장된 해당 영웅의 배경 만화 조회, 불일치·미등록 구분 |
  - current | HD-U01 | 공식 배경 만화 사용자 업로드 또는 지정 폴더 영웅이름.cartoon | 영웅 매칭 후 내부 저장된 자료 조회 | 등록된 해당 영웅 만화만 표시; 미등록/불일치 구분; 외부 경로 참조 제외; 등록·수정·삭제 설정 담당 | P1 |
- HD-U02
  - old | HD-U02 | 관계 미등록 또는 사용자 등록 | 기본 관계 자동 생성 없음, 등록된 관계와 유형·근거 조회 |
  - current | HD-U02 | 사용자가 등록한 영웅 관계 | 공식·데이터·분석·사용자 유형과 근거·설명 연결 | 기본 관계 및 자동 추론 없음; 등록 관계만 표시, 없으면 조회 영역 숨김; 사용자 관계 추가·수정·삭제 지원, 담당 화면은 Plan | P1 |
- HD-U03
  - old | HD-U03 | 전용/관련 콘텐츠 탐색 | 유형·근거·요약·링크 표시, 동일 모드만으로 판정 금지 |
  - current | HD-U03 | 콘텐츠 연결 근거 | 전용/관련 콘텐츠 분류 | 근거·유형·요약·링크 표시, 동일 모드 포함만으로 판정 금지; 영웅 간 관계와 별개 | P2 |
- HD-U04
  - old | HD-U04 | 등록 관계 조회 방식 선택 | 목록 및 관계도에서 동일 관계 데이터 표시 |
  - current | HD-U04 | 등록 관계·조회 방식 | 목록 기본 및 관계도 추가 조회 | 동일 등록 관계 데이터 표시, 자동 생성 없음 | P2 |