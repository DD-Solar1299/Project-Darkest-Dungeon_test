# DP2-08 — 리포트·문서 출력·Save 조회 상세 설계 v0.1
2026-12-08 KST | DOMAIN_DESIGN_DRAFT_COMPLETE / USER_REVIEW / TECHNICAL_VERIFY_OPEN

## 1. 기준
[상세 계약 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/ce98fcfe805c3ca7f408e05fa3788db6ecae62fe/docs/architecture/DP2-08-REPORT-DOCUMENT-SAVE-CONTRACT_v0.1.json). [Report 공통](https://app.notion.com/p/42dc68f5db4c81f3860cf3be4f00084f) · [캠페인/챌린지 원문](https://app.notion.com/p/42bc68f5db4c81dd873aeaa0eb25cdfe) · [CL-04](https://app.notion.com/p/42dc68f5db4c81b08c24f4052520975b) · [DOC006](https://app.notion.com/p/41cc68f5db4c81cc9414c3c67cb63b7c). DP2-02~07 인계 및 전용 템플릿 원문 대조. 2개 기존 화면 ×16 공통 기능=32(M9/O19/N4), 변경0. RPT 26행(25개 그룹 조건+RPT17 별도), EXP-CUR14행, DOC7 문서 참조=47개 중복 없는 참조. DOC 문서 참조를 개별 정식 leaf로 승격하지 않음. 68 설계 시나리오 항목(중복 가능), 제품 NOT_RUN. 기존 우선순위/ID/AC/TV 후보 유지. DP2-02의 93개 분모 불변. V1/main/제품 코드 불변, V2 9/49. 실제 서비스/Route/스키마/renderer 확정 아님.

## 2. 리포트 — 분석 전담
| 용도 프리셋 | 표현 |
|---|---|
| 공략 | 검증된 전략/설명 및 콘텐츠 요약 |
| 상세 | 원본/참조·조건·수치·상태 상세 |
| 비교 | 동일 지표·범위/기준/조건·차이 |
| 검증 | 오류/경고/미확인·근거·담당 |
| 현황 | 선택 범위/시점/집계·분모 |
| 관계 | 실제 정/역참조 및 흐름 |
| 플레이 분석 | Save 검증 후 캠페인/원정·개체 집계 |
| 챌린지 | 조건부 규칙 평가 및 목표 진행 |

```text
[리포트 — READ ONLY] [분석 유형] [범위·Source·revision] [필터]
┌─────────────────────┬────────────────────────────┐
│ 콘텐츠 / 도구 분석   │ 지표 / 비교표 / 차트         │
│ Save / 프로필 비교   │ 단위·분모·기간·기록 범위      │
│ 챌린지              │ 미확인 / 오류 / 근거         │
├─────────────────────┴────────────────────────────┤
│ 관련 Viewer / 담당 도구 이동 | 문서 내보내기         │
└──────────────────────────────────────────────────┘
```
8개는 용도 프리셋이지 독립 사이드바 메뉴 아님. ReportDataset은 논리 projection: report type/scope/filter/sort/selected exact refs; SourceRef/RecordRef/FileRef/Evidence; input revision/fingerprint/analyzed_at; raw/derived/value kind/unit/denominator/ruleset/coverage; definition vs hypothetical Build vs Workspace draft/committed vs observed Save; validation/support/unknown state; localization language/fallback/actual approved value; template version/export scope. 기존 계산/Index/Relation/Diff/Validation/Localization 결과 재사용. 원본, 가상, Workspace, 실제 Save 구분. 0/미기록/누락/미확인/미지원/오류/해당 없음 구분. 미검증 원본 가중치를 확률로 계산 금지. 시각화 KPI/표/차트/관계/흐름/타임라인/이미지 비교/스킬 범위/배치, 확인된 데이터만. 화면/문서 동일 지표. 별도 권위 DB/파서/렌더러 없음.
| 연계 | 데이터 |
|---|---|
| 모드 관리 | list/Diff/conflict/dependency/snapshot/planned vs actual verified |
| 모드 생성 | composition/dependency/patch/committed revision/validation/Manifest |
| 번역 | progress/coverage/missing/inconsistency/history/validation; approved vs present |
| 자원 | resource metadata/compare/missing/support/rights |

## 3. Save 캠페인 및 챌린지
RPT-01~18 실제 Save 읽기 검증 후 지원; RPT-19~26 규칙·데이터 검증 조건부 V2. 이전 A06 합성 시험은 부분 증거, 인용된 기록의 실제 identity/decode/roster/UI NOT_RUN. 이번 신규 기술 시험 없음. TV-D09/TV-H07/RISK-SAVE 해제 아님.
| 기존 ID/우선 | 조회/집계 후보 | 계산 또는 평가 기준 | 제한 |
|---|---|---|---|
| RPT-01 P0 | Save 선택·수동 갱신 — 프로필/캠페인/파일 출처·fingerprint/읽기 시점 | 일관된 격리 읽기; 파일 전후 해시/변경 중/권한·손상·미지원 구분 | 자동 수집 없음; 안전한 읽기 불가 시 분석 안 함 |
| RPT-02 P0 | 종합 현황 — 주차·난이도·현재 인원·원정·사망 | 현재 roster와 보존 기록 집계 분리; 기록 범위 명시 | 전체 이력 부재는 0 아님 |
| RPT-03 P0 | 건물 강화 — 건물/강화별 완료 단계·적용 가능 총 단계 | 완료 단계/확인된 적용 가능 단계 ×100; 분모 확정·양수일 때 | 단계·잠금·미지원 별도; 모드 추가 적용 범위 미확인 금지 |
| RPT-04 P0 | 구역 건물 — 건설/미건설/잠금·적용 가능 수 | 건설 수/확인된 적용 가능 건물 수 ×100 | 해금과 건설 구분; 분모 미확인 미표시 |
| RPT-05 P0 | 영웅 현황 — 캠페인 ID+GUID, class ID, 레벨/생존/현재 보유 | 검증된 개체 identity별 집계; 클래스와 개체 구분 | 동명 병합 금지; GUID 누락/충돌/재시작 검증 불가 |
| RPT-06 P0 | 영웅 출전 — 원정 종료 기록 ID·참여 GUID/직업 | 검증된 원정 ID+참여 단위 중복 제거; 횟수, 분모/범위 명시한 비율 | 출전 슬롯과 원정 수 혼용 금지; 미기록 분리 |
| RPT-07 P0 | 영웅 업그레이드 — 개체별 무기/방어구/전투·야영 스킬 단계·해금 | 실제 단계와 적용 가능한 전체 단계 확인; 대표 요약의 집계 규칙 표시 | 가상 Build·기본 정의·실제 Save 별도 |
| RPT-08 P1 | 영웅 상태 — 현재 기벽/질병/스트레스·관련 ID | 정확한 Source/ID 연결 및 실제 값 | 현재 상태를 전체 이력으로 해석 금지 |
| RPT-09 P0 | 원정 기록 — 검증된 이벤트 ID, 주차·결과·참여자 | 성공/실패/포기/미확인 별도; 중복 제거 근거 표시 | 미기록 원정 추정 금지 |
| RPT-10 P1 | 파티 분석 — 원정별 참여 GUID/클래스·배치(확인 값) | 동반 출전/조합 수, 분모·순위 동률 표시 후보 | 순서/배치 미확인 시 조합만; 최적 파티 단정 금지 |
| RPT-11 P0 | 던전 진행도 — 지역/목표/보스/퀘스트 해금·완료 | 완료 목표/확인된 적용 가능 목표 ×100; 조건 명시 | 단일 전체 퍼센트는 공식 목표 및 분모 확인 전 금지 |
| RPT-12 P0 | 회차 진행도 — 프로필/주차/보존 이벤트·목표 | 확인 사건 순서 및 기록 범위 타임라인 | 빈 주차의 사건 추정 금지 |
| RPT-13 P0 | 사망자 — 사망/해고/기타 이탈·GUID·직업·원인/주차 | 사망 확인 기록만 집계; 사망률 분모 확인 시 | 해고와 사망 분리; 원인·시점 미기록 표시 |
| RPT-14 P1 | 경제 — 현재 자원 종류·수량/단위 | 확인된 보유량, 실제 0 구분 | 누적 수익/지출 미기록 추정 금지 |
| RPT-15 P1 | 장신구 — 보유·장착 ID/수량·관련 출처 | 소유/장착 별도 상태, 중복 집계 방지 | 미해결 ID 보존; 전체 수집률 분모 확인 필요 |
| RPT-16 P1 | 모드 — Save 모드 참조/기록 순서 vs 현재 설치 | 확인된 참조·버전·순서·누락 | 현재 설치를 과거 Save 적용으로 단정 금지 |
| RPT-17 P2 | 프로필 비교 — 사용자 보유 Save >=2; 기준 1개/대상 N-1 | 지표별 캠페인/난이도/모드/주차/단위/분모/기록범위/규칙 comparability; 동일 지표만 차이 | 다른 조건은 표시; 비교 불가이면 차이 없음(미산출), 자동 스냅샷 금지 |
| RPT-18 P1 | 내보내기 — 선택 ReportDataset/revision/template | A18 공통 projection/renderer, 동일 집계 | 파일 안전성/민감값 제외; 게임 Export와 별도 |
| RPT-19 P1 | 챌린지 프리셋 — 버전·출처·규칙·평가 범위 | 선택·복사·수정 및 버전 보존 | 공식 규칙 단정 금지, 검증된 조건만 평가 |
| RPT-20 P1 | 다크런 — 선택 변형 규칙/횃불 등 실제 데이터 | rule scope 및 evidence별 평가 | 현재 상태만으로 전체 기간 준수 판정 금지 |
| RPT-21 P1 | 하이랜더 — 선택 변형·class ID/GUID/고용/출전 등 확인된 조건 | 조건별 판정, roster와 이력 분리 | 커뮤니티 변형 미확인 시 검증 불가 |
| RPT-22 P2 | 사용자 정의 챌린지 — 조합된 규칙/목표/타입/범위 | 검증된 규칙 표현만, 상충 조건/지원 상태 표시 | 임의 코드/매크로/게임 변경 금지 |
| RPT-23 P1 | 규칙 검증 — rule version, evidence, scope | 충족/위반/검증 불가/해당 없음; 현재/전체 기간 별도 | 증거 부족으로 PASS 금지 |
| RPT-24 P1 | 목표 진행도 — 목표 정의/현재 근거/분모 | 진행 중/달성/검증 불가; 진행율은 검증된 분모만 | 목표 달성과 규칙 준수 독립 |
| RPT-25 P2 | 챌린지 내보내기 — 프리셋/규칙 결과·증거·기간 | A18 보고서와 동일 집계·미확인 | 문서 생성이 챌린지 성공 증거 아님 |
| RPT-26 P2 | 프리셋 Import/Export — 버전 있는 규칙 데이터 파일 | 스키마/버전/규칙 표현·참조 검사; 원본 유지 | 실행 코드 금지, 잘못된 입력 거부; 문서/Custom Mod와 별도 |
사용자 선택 기존 Save 또는 제공 격리 복사본만 읽기. 일관된 파일 세트·읽기 전후 identity/hash 확인, 경합/손상/권한/미지원이면 정상 분석 중단. 자동 스냅샷·지속 수집·실시간 감시·상주 서비스 제외. 프로필/캠페인+GUID, class 별도. 이벤트 중복 제거 검증된 식별자만. 원본 변경 금지.
```text
[Save 선택 / 수동 갱신] [분석 시점 / 기록 범위 / Source]
[현황] [영웅] [원정·파티] [던전·마을] [자원·장신구] [모드]
[비교] 기준 Save A → B / C ...  | 지표별 비교 가능 여부
[챌린지] 규칙 버전·출처·변형·범위 → 현재 / 전체 기간 → 증거
```
비교는 이미 보유한 2개 이상, 하나 기준 선택. 지표별 정의/단위/분모/기록범위/조건 검증 후 차이 계산; 비교 불가이면 차이 미산출. 난이도·모드·캠페인 차이 별도 표시. 챌린지 규칙 버전/출처/범위/변형, 충족·위반·검증 불가·해당 없음; 목표 진행과 준수 분리. 다크런/하이랜더 커뮤니티 변형 확인 전 규칙 단정 금지. 프리셋 공유 파일 RPT26 문서 출력과 별개, 임의 실행 코드 금지.

## 4. 문서 내보내기 — 제작 전담
```text
[출력 범위] 단일/복수/필터/전체/분석 선택
[형식] PPTX/XLSX/DOCX/TXT   [템플릿/버전/용도]
┌────────────────────┬─────────────────────────────┐
│ 언어/필드/정렬·그룹 │ 문서/시트/텍스트 미리보기       │
│ 레이아웃·프리셋     │ 분할/누락/폰트/이미지/근거 확인 │
└────────────────────┴─────────────────────────────┘
[출력명/경로] [검증] [명시 출력] [결과·오류]
```
Viewer 직접/Report/도구 결과 → 공통 출력 projection → A18 DocumentExportService preview/export → 형식별 renderer. Report 강제 경유 금지. 실제 원본 및 Save RO. A17 게임 모드 Export와 독립, 게임 필수 오류가 있어도 안전한 검증 보고서 허용. 필수 근거/분모/미확인 은폐 금지. 안전 경로 및 덮어쓰기 명시 확인, staging/재열기 검증/정상 결과 보호는 구현 후보. 민감 경로·Save 식별값 최소화. PDF/CSV/MD 미채택, HTML/JSON 후속 검토.
| 형식 | 표현 |
|---|---|
| PPTX | 카드·이미지·범위·차트/관계·페이지/연속 카드; 페이지 번호 |
| XLSX | 목록/속성/비교/지표/근거 시트; 숫자·텍스트 타입 보존; 수식 삽입 안전; 물리 페이지 강제 없음 |
| DOCX | 설명·목차·표·이미지·관계/페이지 분할, 한글 |
| TXT | UTF-8, 제목·구분선·텍스트, 이미지/차트/범위/관계의 텍스트 대체; 물리 페이지 없음 |

## 5. 6대 콘텐츠 전용 템플릿
공략형/상세형/비교형/검증형 4개 프리셋. 기본/사용자 등록·복사·버전·미리보기, 기본 원본 보호. 기본 페이지는 페이지형 문서, XLSX/TXT 물리 페이지 강제 없음. 다음 표는 승인 원문 행을 유지한 설계 근거이며 실제 디자인 파일이 아님.
### EXP-HERO-001 — [원문](https://app.notion.com/p/42dc68f5db4c81b3a187ce361faff101)
공략형 기본 3페이지 및 자동 확장. PPTX logical pages; DOCX page-layout candidate; XLSX/TXT semantic sections

- /  기본 페이지  /  내용  /
- /  1  /  선택 영웅 이미지·기본 정보·역할군·추천 배치·능력치·저항력  /
- /  2  /  전투 스킬·야영 스킬·레벨별 수치·사용 및 대상 범위  /
- /  3  /  무기·방어구·전용 장신구·세트·추천 구성·특수 메커니즘  /
- /  추가  /  파티 조합·전용 이벤트·관련 콘텐츠, 긴 데이터 자동 확장  /
- /  분류  /  표시 항목  /
- /  기본 정보  /  이름·ID·Source·모드·DLC·기본 이름  /
- /  능력치  /  Max HP, DMG, Protection, DODGE, SPD, ACC, CRIT, Virtue Chance; 레벨·무기·방어구 단계별, 기본/최종값 구분  /
- /  저항력  /  Stun, Debuff, Move, Blight, Disease, Bleed, Deathblow, Trap; 4×2 표현 재사용  /
- /  전투 스킬  /  아이콘·이름·설명·레벨별 수치·사용 1\~4열·대상 범위·효과·조건·단일/다중/자신/아군/적군/무작위  /
- /  야영 스킬  /  소모량·사용 조건·대상·효과  /
- /  장비  /  무기·방어구·강화 비용·해금/건물 조건  /
- /  장신구  /  전용·공용·세트·장착 조건·효과  /
- /  영웅 구성  /  기본·사용자 가상·Save 기반 구성, 적용/부여 가능 효과 및 기벽·질병·장신구·스킬·장비  /
- /  역할군  /  주력·보조 역할·추천 배치·사용자 태그, 공식/추천/사용자 구분  /
- /  특수 메커니즘  /  형태·태세·자원·단계·발동 조건·제한·상태 변화  /
- /  파티  /  등록된 파티 이름·구성원, 검증된 매칭  /
- /  관련 콘텐츠  /  전용/관련 몬스터·골동품·건물·퀘스트·이벤트·효과 등 근거 있는 링크  /
- /  배경  /  스토리·일지·등록된 배경 만화  /
- /  대사  /  전투·야영·상태·마을·이벤트 등 상황별 문자열  /
- /  리소스  /  선택 스킨·팔레트·애니메이션·FX, 실제 이미지  /
- /  원본 데이터  /  ID·파일 경로·Source·변경 이력·검증 상태  /

### EXP-MON-001 — [원문](https://app.notion.com/p/42dc68f5db4c816d8605e7e77286899e)
공략형 기본 2페이지 및 자동 확장. PPTX logical pages; DOCX page-layout candidate; XLSX/TXT semantic sections

- /  기본 페이지  /  내용  /
- /  1  /  선택 몬스터 이미지·종족·난이도·크기·능력치·저항력·스킬  /
- /  2  /  AI 행동·출현 조건·특수 메커니즘·보상  /
- /  추가  /  보스 단계·소환·변신·관련 몬스터·복합 행동, 긴 데이터 자동 확장  /
- /  분류  /  표시 항목  /
- /  기본 정보  /  이름·ID·종족·난이도·Source·크기/점유·DLC  /
- /  능력치  /  HP·PROT·DODGE·SPD 및 실제 정의된 수치  /
- /  저항력  /  원본에서 확인된 유형 및 값  /
- /  스킬  /  이름·아이콘·수치·효과·사용 위치·대상 위치/유형·조건  /
- /  AI  /  행동 선택 조건·우선순위·가중치·발동 흐름  /
- /  특수 메커니즘  /  소환·변신·부활·사망·강제 행동 등 확인된 규칙  /
- /  보스  /  단계별 변화·발동 조건·스킬 변화  /
- /  출현  /  Dungeon/Region/Encounter·출현 조건  /
- /  몬스터 구성  /  함께 등장하는 몬스터·배치·점유·참조  /
- /  보상  /  Loot Table·드롭 조건·수량·원본 가중치 및 검증된 확률  /
- /  관련 콘텐츠  /  영웅·기벽·질병·장신구·아이템·효과 등 근거 있는 참조  /
- /  리소스  /  선택 이미지/스킨·애니메이션·FX  /
- /  대사  /  실제 참조된 상황별 문자열  /
- /  원본 데이터  /  파일 경로·ID·Source·변경 이력·검증 상태  /

### EXP-CUR-001~014 — [원문](https://app.notion.com/p/418c68f5db4c81bfbdc3d9ca36b50a1c)
regional heading and regional page numbers, two cards/page default, odd one remaining, long cards split continuation; not fixed count; preserve user example, no exact geometry assumed

- /  EXP-CUR-001  /  지역별 출력  /  상단에 공용 골동품, 폐허 골동품 등 지역 제목 및 지역별 페이지 번호 표시. 카드 내 지역 중복 표기 제외  /
- /  EXP-CUR-002  /  출처 및 상태  /  원본, 로컬 모드, 스팀 모드, 커스텀 모드, 편집 결과, 최종 적용 데이터 표시. 출처와 편집/적용 상태는 내부적으로 분리. 모드명, DLC 구분 지원  /
- /  EXP-CUR-003  /  Data Status 통합  /  Override, Modified, Added, Conflict, Load Priority를 한 컴포넌트에서 확인. 정상 덮어쓰기와 충돌 구분  /
- /  EXP-CUR-004  /  Localization & Dialogue 통합  /  번역 ID, 현재/원본 이름, 번역 상태, 기본 조사 및 아이템 상호작용 대사를 함께 확인  /
- /  EXP-CUR-005  /  기본 언어  /  프로그램 설정 언어로 출력  /
- /  EXP-CUR-006  /  언어 대체  /  해당 번역 파일이 없으면 영어 출력  /
- /  EXP-CUR-007  /  출력물 구분  /  공략형, 상세형, 비교형, 검증형 선택  /
- /  EXP-CUR-008  /  기본 템플릿  /  기존 골동품 공략.pptx를 공략형 기본 템플릿으로 지정  /
- /  EXP-CUR-009  /  자동 페이지 분할  /  기본 2개 카드 배치, 홀수 종료 및 긴 골동품의 연속 분할 지원  /
- /  EXP-CUR-010  /  표시 항목 선택  /  이미지, ID, 유형, 출처, DLC, 통합 상태, 통합 번역/대사, 조사/아이템 결과, 관련 기벽, 상세 효과, 누락/참조 오류, 경로, 버전, 출력일 선택  /
- - EXP-CUR-011: 번역 파일이 있어도 개별 문자열 누락 시 영어 대체.
- - EXP-CUR-012: 영어도 없으면 Localization ID 출력.
- - EXP-CUR-013: 프로그램 언어와 별도 출력 언어 지정.
- - EXP-CUR-014: 출력 유형별 기본 표시 항목 프리셋.

### EXP-DUN-001 — [원문](https://app.notion.com/p/42dc68f5db4c81a394f8f7ebbfcf9fde)
공략형 기본 3페이지 및 자동 확장. PPTX logical pages; DOCX page-layout candidate; XLSX/TXT semantic sections

- /  페이지  /  기본 구성  /
- /  1  /  던전 이미지·기본 정보·해금 조건·지역 및 방·복도 구조  /
- /  2  /  출현 몬스터·골동품·Encounter·Mash·Battle 구성  /
- /  3  /  퀘스트·보스·목표·특수 조건·보상  /
- /  추가  /  복합 던전·보스 단계·상세 출현 규칙  /
- /  분류  /  표시 항목  /
- /  기본 정보  /  이름·ID·출처·난이도·지역  /
- /  던전 구조  /  방·복도·Interior·고정 구조  /
- /  몬스터  /  종족·크기·출현 조건·배치  /
- /  골동품  /  출현 조건·상호작용 참조  /
- /  Encounter  /  전투 구성·슬롯·가중치·조건  /
- /  Mash/Battle  /  출현 조합·참조·전투 구성  /
- /  퀘스트  /  Quest Window·목표·조건·해금  /
- /  보스  /  출현 조건·관련 퀘스트·특수 행동  /
- /  보상  /  완료 보상·Encounter 고유 보상·Loot  /
- /  리소스  /  배경·이미지·FX·환경 데이터  /
- /  Localization  /  이름·설명·관련 문자열  /
- /  원본 데이터  /  실제 파일·참조 관계·검증 상태  /

### EXP-HAM-001 — [원문](https://app.notion.com/p/42dc68f5db4c81afb6e6f5174b56d2bf)
공략형 기본 3페이지 및 자동 확장. PPTX logical pages; DOCX page-layout candidate; XLSX/TXT semantic sections

- /  페이지  /  기본 구성  /
- /  1  /  마을 전체 모습·건물 배치·시설 종류·기능  /
- /  2  /  건물별 강화 단계·비용·해금 조건·효과  /
- /  3  /  District·Estate·Town Event·특수 조건·보상  /
- /  추가  /  개별 건물 상세 및 복합 이벤트  /
- /  분류  /  표시 항목  /
- /  마을  /  배경·구성·건물 목록  /
- /  건물  /  이미지·기능·위치·크기  /
- /  시설  /  이용 조건·대상·효과  /
- /  강화  /  단계·자원 비용·선행 조건  /
- /  District  /  건설 조건·비용·적용 효과  /
- /  Estate  /  확인된 영지 관련 데이터  /
- /  Town Event  /  발동 조건·대상·효과·보상  /
- /  대사  /  일반·대기·기벽·시설·이벤트 대사  /
- /  관련 콘텐츠  /  영웅·기벽·질병·아이템·효과  /
- /  리소스  /  배경·시설·이미지·애니메이션·FX  /
- /  원본 데이터  /  출처·ID·실제 파일·검증 상태  /

### EXP-CDX-001 — [원문](https://app.notion.com/p/42dc68f5db4c81a0a97dca474ddbdab3)
PPTX logical pages; DOCX page-layout candidate; XLSX/TXT semantic sections

- /  상세 기능형 7개  /  기본 표시 항목  /
- /  기벽 / 질병  /  효과·획득·제거·치료·상호배제·강제 상호작용  /
- /  버프 / 디버프  /  대상·Stat·수치·발동 조건·중첩·지속·제거  /
- /  장신구  /  이미지·수치·전용 영웅·세트·장착 조건·획득  /
- /  아이템 / 자원  /  이미지·가격·스택·사용 조건·획득·효과  /
- /  효과 / 효과검색기  /  발동 조건·대상·수치·결과·역참조  /
- /  영웅의 기상 / 절망  /  발동 조건·특수 행동·효과·대사·종료  /
- /  일지  /  이미지·본문·순서·시리즈·관련 콘텐츠  /
- /  원본 데이터 조회 11개  /  기본 표시 항목  /
- /  미분류 데이터  /  파일·유형·원본 내용·지원 수준  /
- /  능력치  /  Stat ID·수치·관련 효과  /
- /  스킬  /  아이콘·레벨·사용 및 대상 범위·조건  /
- /  상태  /  발동·유지·종료·효과  /
- /  보상 테이블  /  아이템·수량·가중치·조건·역참조  /
- /  대사  /  발화 주체·상황·문자열·조건  /
- /  나레이션  /  문자열·발동 상황·음성 참조  /
- /  사운드  /  파일 정보·ID·참조·지원 상태  /
- /  영상  /  파일 정보·ID·관련 콘텐츠  /
- /  시각효과  /  FX·애니메이션·리소스·발동 참조  /
- /  게임규칙  /  원본 규칙·적용 범위·관련 데이터  /
- /  데이터 형태  /  기본 배치  /
- /  기벽·질병·장신구·아이템  /  짧은 콘텐츠 2카드/페이지  /
- /  스킬·버프·효과·상태  /  상세 카드 또는 표  /
- /  일지·대사·나레이션  /  본문 및 문자열 목록  /
- /  능력치·보상·게임규칙  /  데이터 테이블  /
- /  사운드·영상·FX  /  리소스 목록·확인 이미지·참조 정보  /
- /  인벤토리  /  배치 이미지·슬롯·속성표  /
- /  복잡한 관계  /  개별 페이지·관계 구조도  /

골동품 PPT 예제 제공 완료(기존 DOC006 2026-12-06 기록); 실제 PPT 개체 치수·폰트·렌더링은 이번 미검사. PDF는 참고 자료만. EXP-CUR005/006/011~013 기본 프로그램 언어/개별 누락 영어/영어도 없으면 LOC ID/별도 출력 언어. 지역 제목·지역 페이지 번호, 카드 내 지역 중복 제외. Data Status와 Localization & Dialogue 통합, 출처와 변경/적용 상태 내부 분리. 조사 결과 선택/효과 적용/Loot 내부 추첨 단계별 근거와 확률 검증. 도감은 19개 기능 유형별 가변; 사운드/영상/FX는 메타·이미지·참조 기본, 내장 재생 자동 승인 아님.
| 문서 참조 | 재사용 계약 | 시험 후보 |
|---|---|---|
| DOC-001 | 선택 데이터 설명집 — Viewer/Index 선택 → 공통 Document Data Model; 단일/선택/전체; RO | 선택 3개 중 2개만 출력 |
| DOC-002 | 데이터 추출 — 실제 파서·Index ID/LOC/Source/image/interaction/result/condition/probability; 미확인 값·근거 | 누락 속성·이미지 원본 근거 유지 |
| DOC-003 | 해석 및 설명 — 원본/해석/계산 분리; 조건부 확률 및 추정 금지 | 가중치만 존재하는 값 확률 미표시 |
| DOC-004 | 다중 형식 — PPTX/XLSX/DOCX/TXT 동일 내용; 한글/누락/원본 불변 | 동일 dataset 4형식 의미 일치 |
| DOC-005 | 범위 선택 — 단일/복수/필터/전체, 출력 목록 일치·분할 | 필터·선택·전체 개수 일치 |
| DOC-006 | 템플릿 — 사용자 제공 PPT 예시 확보 기록 유지, 실제 파일 정밀 레이아웃/renderer 미검증 | 긴 카드/홀수/한글 실제 템플릿 재열기 |
| DOC-007 | 근거 및 오류 — Source/FileRef/ID/근거/누락/충돌·오류, 임의 수치 금지 | 게임 EXPORT_BLOCK인 오류도 안전 문서 출력 |

## 6. 검수 및 인계
- 1. Viewer direct vs Report route → same dataset/revision/selection/calculations; A18 common preview/export, no forced Report (NOT_RUN)
- 2. scope changes after preview → stale preview invalid, regenerate approval (NOT_RUN)
- 3. zero vs missing/not recorded/not applicable/error → distinct states, no fabricated numeric values (NOT_RUN)
- 4. unknown weight/probability → raw weight, verified probability separate (NOT_RUN)
- 5. mandatory evidence unselected → critical scope/unit/denominator/evidence/unknown retained; no silent hiding (NOT_RUN)
- 6. document export with game EXPORT_BLOCK → safe error report allowed, no A17 bypass (NOT_RUN)
- 7. missing image/rights → placeholder and status, no unlicensed asset inclusion (NOT_RUN)
- 8. Korean long text/complex table → no clipped text or lost row; continuation labels (NOT_RUN)
- 9. curio 3 short cards and long card → region grouping, two cards default, odd end, long split; no duplication (NOT_RUN)
- 10. hero 3/monster 2/dungeon 3/hamlet 3 guide → base page sections then expand; separate selected facility (NOT_RUN)
- 11. codex 19 functions → appropriate card/table/body/graph/layout and media metadata; no forced all 2-card (NOT_RUN)
- 12. XLSX/TXT → semantic sections instead of physical pages, typed values and text fallback (NOT_RUN)
- 13. template copy/version/invalid registration → default protected, prior active preserved, no arbitrary macros/external link execution (NOT_RUN)
- 14. large output/cancel/partial error → staged output, explicit outcome and prior normal file protection (NOT_RUN)
- 15. file overwrite/path collision → explicit approval, source/Save protected paths rejected (NOT_RUN)
- 16. 4 format re-open → content/revision/selection/units/locale consistent, actual format renderer separate verification (NOT_RUN)
- 17. private Save/path → minimize identifiers/paths, local consent; no external AI default (NOT_RUN)
- 18. translation progress → denominator/approved vs present/fallback/missing distinct (NOT_RUN)
- 19. tool results → same Diff/Validation/LOC results, no duplicate calculation (NOT_RUN)
- 20. RPT-17 3 saves → one baseline, each metric compare eligibility; no arithmetic if incomparable (NOT_RUN)
- 21. RPT-19~26 insufficient history → current vs entire scope, unknown not pass, goal status independent (NOT_RUN)
68 항목=RPT26+EXP-CUR14+DOC7+공통21, 중복 가능. 기존 DP2-02 수락/TV 후보 재사용; 정식 신규 ID0. DP2-09: 물리 DTO/서비스, DSON 안전 읽기 및 실제 식별/로그/분모, 챌린지 근거, PPTX/XLSX/DOCX/TXT renderer/재열기/한글/이미지/권리·Windows 안전 출력. DP2-10: 정식 추적·최종 사용자 검토. RISK 7+RIGHTS OPEN (조회한 기준), 실제 테스트0. DP2-09 독립 착수 가능.
