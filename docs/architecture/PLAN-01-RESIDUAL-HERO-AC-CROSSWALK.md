# REM-03 remaining hero acceptance source crosswalk
2026-12-04. Candidate acceptance refinements; NOT_RUN. Existing group AC retained. Each source row preserved verbatim in substance; fixture column is proposed. HSET/SET use Workspace only, failure preserves original and prior valid revision. No new game rules.
| ID | Source | Expected source behavior | Negative/exception fixture candidate |
|---|---|---|---|
| HSET-CORE-001 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 기존 영웅 / 수정 / Workspace 변경 데이터 / P0 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| HSET-CORE-002 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 신규 정보 / 생성 / 검증된 기본 구조·데이터·가이드 (SET-02) / P0 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| HSET-CORE-003 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 문자열·리소스 / 번역·등록 / Localization 및 참조 구성 / P0/P1 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| HSET-CORE-004 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 전용 콘텐츠 / 생성·수정 / 마을/특수 이벤트 구분, 근거 있는 조건·결과·관계 / P1 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| HSET-CORE-005 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 파티 이름·구성원 / 생성·수정 / 원본 ID/조합/배치/Localization 규칙 준용 / P1 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| HSET-CORE-006 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 영웅 Workspace / 충돌 검사 / 영웅 단위 데이터·참조 충돌 결과 및 해결 / P0 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| HSET-CORE-007 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | UI 대상 / 공통 편집기 호출 / 지원 속성 편집 및 미리보기 / P1 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| HSET-CORE-008 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 이미지 대상 / 공통 편집기 호출 / 규격에 맞는 Workspace 결과, Atlas 보호 / P1 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| HSET-CORE-009 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 검증 Workspace / 제작 완료 / 기본 모드 내보내기 전달, 추가 통합 시 모드 생성 경유 / P0 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| SET-02-01 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 기본/참조/빈 템플릿 선택 / 검증된 기본 구조/참조 기반/최소 Workspace | 단계별 잘못된 입력/누락/취소 검사; 미완성 저장과 검증 완료 구분, 원본 불변 |
| SET-02-02 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 단계별 제작 마법사 / 방식→정보→Workspace→데이터→리소스→추가 콘텐츠→편집→검증 | 단계별 잘못된 입력/누락/취소 검사; 미완성 저장과 검증 완료 구분, 원본 불변 |
| SET-02-03 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | Hero ID 입력·검사 / 유효 ID 또는 중복/오류 안내 | 단계별 잘못된 입력/누락/취소 검사; 미완성 저장과 검증 완료 구분, 원본 불변 |
| SET-02-04 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 템플릿별 자동 생성 / 검증된 폴더·데이터; 빈 템플릿 최소 구조 | 단계별 잘못된 입력/누락/취소 검사; 미완성 저장과 검증 완료 구분, 원본 불변 |
| SET-02-05 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 참조 영웅 항목 선택 / 선택 복사 또는 지원되는 참조 | 단계별 잘못된 입력/누락/취소 검사; 미완성 저장과 검증 완료 구분, 원본 불변 |
| SET-02-06 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | ID 변경 / 소유 데이터/공용 참조 구분 및 내부 참조 검사; 일괄 치환 금지 | 단계별 잘못된 입력/누락/취소 검사; 미완성 저장과 검증 완료 구분, 원본 불변 |
| SET-02-07 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 기존/사용자 리소스 / 등록·연결 | 단계별 잘못된 입력/누락/취소 검사; 미완성 저장과 검증 완료 구분, 원본 불변 |
| SET-02-08 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 언어/문자열 / Localization 초기 구조 | 단계별 잘못된 입력/누락/취소 검사; 미완성 저장과 검증 완료 구분, 원본 불변 |
| SET-02-09 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 작업 중 저장·재개 / Created/Editing/Incomplete/Invalid/Ready/Transferred 상태(명칭 설계용) | 단계별 잘못된 입력/누락/취소 검사; 미완성 저장과 검증 완료 구분, 원본 불변 |
| SET-02-10 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 필수 파일/ID/참조 검증 / 누락 안내, 미완성 저장 허용, 오류 전달 차단 | 단계별 잘못된 입력/누락/취소 검사; 미완성 저장과 검증 완료 구분, 원본 불변 |
| SET-03 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 선택 콘텐츠 / 추가/제거 / 선택 범위 및 의존성, 근거 있는 관계 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| SET-04 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 충돌 데이터 / 검사·해결 / 출처/근거/해결 결과, 무단 덮어쓰기 없음 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| SET-05 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 리소스 / 등록·검증 / 의존성/누락/경로 오류, 원본 불변 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| SET-06 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 필드/누락 / 도움말 / 근거 있는 규격/예시/제작법 및 미검증 표시 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| SET-07 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | 목적/검증 결과 / 전달 / 담당 도구 전달, 직접 패키징 없음 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| SET-08 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | Workspace / 편집·저장·검증 / 중간 복구/오류 복귀/재검증/기본 내보내기 경로 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| SET-09 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | UI/이미지 / 공통 엔진 호출 / 지원 편집/미리보기/Workspace 결과, Atlas 보호 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| SET-10 | [원문](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc) | GIF / 미리보기·추출 / 선택/전체 PNG, 원본 불변, 직접 게임 적용 제외 | 지원 대상 정상 처리와 누락/잘못된 참조/미지원 입력 검사; 원본 불변, 실패 시 성공 표시 금지 |
| D-01 | [원문](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1) | HL-006 / 장신구는 확인된 관련 레코드 수, 버프·디버프는 전투 스킬 전체에서 참조하는 고유 효과/버프 레코드를 유형별 집계, 대사는 고유 대사 항목 수, 스킨은 확인된 팔레트/스킨 수. 중복 참조 제외. 능력치는 기본 1레벨 기준, DMG는 최소·최대 평균으로 정렬. 불완전 집계는 미확인 표시. | 중복 참조와 불완전 집계 fixture; 실제 0과 미확인 분리 |
| D-02 | [원문](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1) | HL-006 / 기본 이름 오름차순, 정순/역순 지원. 동률은 이름→ID→출처→레코드 식별자 순으로 고정. 누락값은 양방향 모두 마지막, 실제 0과 구분. | 동률 및 누락값 양방향 정렬 fixture |
| D-03 | [원문](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1) | HL-003\~007 / 동일 ID라도 출처 및 모드별 별도 항목 유지. 중복 시 출처·모드명 표시. 자동 병합 및 임의 Override 금지. | 동일 ID 두 출처 보존; 자동 병합 금지 |
| D-04 | [원문](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1) | HL-007 / 사용자가 Save 슬롯을 선택하면 해당 슬롯의 현재 보유 영웅 클래스만 필터링. 사망·해고·과거 기록 제외. 동일 클래스 복수 보유는 목록 중복 생성하지 않음. 출처 불명은 미확인으로 표시하고 임의 연결 금지. 파싱 실패 시 오류 및 필터 해제 선택 제공. Save는 읽기 전용. | 사망/해고/복수 클래스/파싱 실패 fixture; Save hash 불변 |
| D-05 | [원문](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1) | HL-008 / Pin은 목록 상단 고정, 고정 그룹 내부도 현재 정렬 적용. 검색·필터 적용 대상이며 재실행 후 유지. 해제 시 일반 정렬 복귀. | 재실행/필터/해제 후 정렬 확인 |
| D-06 | [원문](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1) | HL-008 / 개별 영웅 항목과 카드에서 즐겨찾기 등록·해제, 상태 동기화. 기존 공통 즐겨찾기 개별 데이터 탭에서 조회. Pin과 독립, 출처별 관리. | 카드와 목록 토글 동기화; Pin 독립 |
| D-07 | [원문](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1) | HL-003, HL-005 / 표시 이름은 현재 언어 Localization 우선, 누락 시 ID. 검색은 현재 언어·영어·ID·등록된 기본 이름 및 별칭·사용자 편집 표기 포함, 대소문자 무시 및 부분 일치. 임의 별칭 생성 금지. | 언어 누락/별칭/부분 일치 fixture |
| D-08 | [원문](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1) | HL-002, HC-002 / 서 있는 이미지→Hero Viewer 렌더→공통 대체 이미지 순. 실패 안내 및 다른 데이터 조회 유지. 카드 배경은 guild header→기본 배경. | 이미지 및 렌더 실패 순차 대체 |
| D-09 | [원문](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1) | HL-001 / 충분한 화면 폭에서 기본 6열, 좁은 화면은 카드 가독성을 유지하도록 열 수 축소. 횡스크롤 모드는 사용자 선택 유지. | 넓은/좁은 화면 및 모드 유지 |
| D-10 | [원문](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1) | HC-001\~003 / 이름 체크 시 현재 카드 이름 강조 및 배경 표시 활성화. 이후 배경 토글로 독립 숨김 가능. 이름 해제 시 강조 제거, 다른 카드에 전파 금지. 이름·이미지·경로 표시 독립 유지. | 두 카드 독립 토글 확인 |
| D-11 | [원문](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1) | HC-006 / 기존 Custom 바로가기를 영웅 설정으로 연결. 영웅 뷰어·구성·도감·스킨·설정 모두 선택 레코드 및 출처 유지. 미구현 목적지는 비활성화하고 안내. 복귀 시 검색·필터·정렬·보기 모드·스크롤·선택 상태 복원. | 출처 유지 및 복귀 상태 비교; 미구현 비활성 |
| D-12 | [원문](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1) | HC-007 / 전체 모드 또는 해당 영웅 관련 파일 및 확인된 필수 의존 파일 복사 선택. 복사 전 목록·출처·대상·누락 의존성 표시. Base Game 전체 복사는 제공하지 않고 관련 파일 복사만 허용. 추측 의존성 복사 금지. 성공 시 Workspace 영웅 설정으로 연결, 미구현 시 복사 결과 표시. | Base 전체 복사 차단; 누락 의존성 안내 |
| D-13 | [원문](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1) | HC-007 / 기본 기존 파일 유지·신규 충돌 파일 Skip·결과 통지. 명시 승인 없는 덮어쓰기 금지. 성공·Skip·실패 구분 및 실패 파일 재시도 제공. 원본 불변, Export 별도 실행. | 충돌 Skip/실패 재시도/승인 없는 overwrite 차단 |
| HB-U01 | [원문](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c) | 초기 추천표·원본 정보·분석·사용자 선택 / 딜러/탱커(보호)/힐러/스트레스 힐러/서포터(기절·표식·도트) 복수 분류 / 주력·보조·추천 배치 표시, 화면 하단 사용자 역할군 해시태그 지정·저장·재조회; 추천과 공식 원본 구분 / P1 | 추천과 공식 구분; 사용자 태그 재조회 |
| HB-U02 | [원문](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c) | 원본·분석·사용자 태그 / 출처별 분류 및 사용자 태그 관리 / 원본 불변, 사용자 태그 추가·수정·삭제·저장, 분석 태그 구분 / P1 | 태그 CRUD 후 원본 불변 |
| HB-U03 | [원문](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c) | 기본 또는 세이브 복사 구성 / 기벽·질병·장신구·장비·스킬·효과·특수 상태 등 가상 구성 저장/불러오기/복사/삭제/공유 / 복수 독립 구성 관리; 공유 Import/Export 및 누락 의존성 표시; Custom Mod와 구분 / P1 | 독립 구성 저장/공유; 누락 의존성 안내 |
| HB-U04 | [원문](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c) | 동일 영웅의 두 구성 / 기본↔사용자 및 사용자↔사용자 구성 비교 / 능력치·저항력·장비·스킬·장신구·기벽·질병·효과 및 차이 표시 / P1 | 두 구성 차이 및 동일값 비교 |
| HB-U05 | [원문](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c) | 가상 구성 및 직접 수치 입력 / 일반 계산 모드와 별도 직접 변경 모드 / 정상 계산값과 직접 변경값 구분, 직접 변경값 초기화 및 정상 계산 모드 복귀 가능, 원본·실제 모드 불변 / P1 | 직접 변경 초기화 및 계산 복귀; 실제 모드 불변 |
| HD-U01 | [원문](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7) | 공식 배경 만화 사용자 업로드 또는 지정 폴더 영웅이름.cartoon / 영웅 매칭 후 내부 저장된 자료 조회 / 등록된 해당 영웅 만화만 표시; 미등록/불일치 구분; 외부 경로 참조 제외; 등록·수정·삭제 설정 담당 / P1 | 미등록/불일치/외부 경로 제외 |
| HD-U02 | [원문](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7) | 사용자가 등록한 영웅 관계 / 공식·데이터·분석·사용자 유형과 근거·설명 연결 / 기본 관계 및 자동 추론 없음; 등록 관계만 표시, 없으면 조회 영역 숨김; 사용자 관계 추가·수정·삭제 지원, 담당 화면은 Plan / P1 | 관계 없음 숨김; 자동 추론 금지 |
| HD-U03 | [원문](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7) | 콘텐츠 연결 근거 / 전용/관련 콘텐츠 분류 / 근거·유형·요약·링크 표시, 동일 모드 포함만으로 판정 금지; 영웅 간 관계와 별개 / P2 | 동일 모드만 포함한 fixture는 전용 판정 금지 |
| HD-U04 | [원문](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7) | 등록 관계·조회 방식 / 목록 기본 및 관계도 추가 조회 / 동일 등록 관계 데이터 표시, 자동 생성 없음 / P2 | 목록/관계도 동일 데이터; 자동 생성 금지 |
Remaining: common HERO/HDATA, viewer NFR/US, exact AC/TV links. SET/HSET generic fixtures need further individual refinement. No tests.