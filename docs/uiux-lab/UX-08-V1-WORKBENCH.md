# UX-08 — 기타 V1 화면 설계 v0.1

2026-12-07 · Draft / 사용자 시각 검토 대기. UI-MASTER-001의 V1 9/51, PLAN05/06/08/09 및 SRC001~004/P01~32, W01~26/IMP001~007, FAV, LOC001~027, MODMETA/MOD/ADV, MB01~20, DOC001~007, MCP 기존 계약과 D08-A/B를 재사용. UX08-01~09는 이번 설계 분류(신규 공식 ID 아님). 데이터 파일6+즐겨찾기1+도구4=11 기존 화면, 공통 설정/작업 상태 별도. V1 영웅6 UX07 재사용. 몬스터/골동품/던전/마을/대분류 도감 전체 전문 화면은 후속, 지원되는 필수 참조만. V2 자원 관리자/Report/공식 모드 매니저/프로필·Save 연동 및 V3 이후 자동 동기화·메뉴 재배치 소급 금지. SDD V1~V3 동결, PLAN01~10 기존 승인, 40/97, 805 연결/69 overlay/7 위험/제품 AC·TV 상태, main 불변.

## UX-08-01 — 기본 게임·로컬 모드·Steam Workshop Mods·사용자 커스텀 모드
| 공통 화면 영역 | 동작 |
| --- | --- |
| 헤더 | 등록 경로/상태/설정 바로가기/재탐색 |
| 목록 | 파일·모드·정확 출처/검색·필터·정렬 |
| 상세 | Source/FileRef/Raw/관련 레코드·지원 이동 |
| 작업 | 선택 관련 파일 복사 preview 및 Workspace 전달 |
SRC001~004 및 C05/C07/C08/C09, CFG02 P01~32. Base 단일, Local/Workshop/Custom 복수 등록. Base 전체 복사 금지, 관련 파일만, 모드는 관련/전체 명시 범위 및 실제 의존성 검증. 원본 모두 RO. 경로 등록/변경/삭제는 설정 담당, 데이터 파일은 등록값 조회·스캔·갱신 및 OS 탐색기 열기. 부분/빈/오류/미확인 분리, 오류 출처만 제한, 경로 소실 시 등록값 유지. Data Sources staged Apply/Cancel, 빈 범위 유효, 조회 범위 변경이 삭제/scan/index 재생성 유발하지 않음. 명시 재탐색은 변경 출처/index revision. Workspace/Save 다섯 번째 원본 출처 아님. 실제 경로·파일·metadata·Steam/GOG 탐색 및 보호 검증은 기존 A1/P01~32. Home 카드의 모드 관리 조건 전달 및 모드 관리 독립 필터 유지.

## UX-08-02 — Workspace Copy
[목록/목적/Source/revision/dirty] [파일·Raw·User Changes/Diff/의존성] [ChangePreview/승인/commit/복구/검증].
W01~26/IMP001~007/READ/WRITE/EXPORT/PLAN06 8영역. Drop 유형/내용 검사→User Custom 원본 보관→Workspace 편집 복사→Index 갱신→지원 Viewer 이동; 실패/Skip/필수 집합 불완전은 후속 성공 처리 금지. 기본 기존 파일 유지/새 파일 Skip+알림, overwrite 별도 승인. 일반 화면 이동 draft 보존, 작업 교체/종료 저장·폐기·취소. 자동저장 recovery ≠ 명시 commit, 기존 정상본 보존, Undo/Redo 100그룹/32MiB 기존 계약, 보존 기간 미정 자동 purge 금지. 안전 미완성 명시 commit도 registry 동일 workspace_id 1건, 실패/auto/recovery/cache/미저장 제외. SAVE_BLOCK과 EXPORT_BLOCK 분리. 실제 A13/I08 직렬화·경로·ACL/reparse·원자적 저장·이력/복구 게이트. W01/CFG02 프로그램 폴더 기본과 사용자 홈 bootstrap 초기값 차이 기존 변경관리 유지. 합성 경로값은 실제 경로 결정 아님.

## UX-08-03 — 데이터 파일 > 모드 내보내기
[committed Workspace 및 revision/명시 이전 저장본] [PackagePlan: 파일·metadata·필수 참조/목적지] [검증/별도 승인/결과·이력]. A17→A14/I08/I09, I09→D01. A16 경유 또는 직접 Export 동일 최종 검증. dirty 저장/취소 또는 명시 이전 저장본, recovery 제외. fingerprint·revision/권리/경로/충돌/교체 확인→격리 staging→검증→안전 게시→receipt. 생성/게임 인식/활성화/실제 적용 4개 독립 상태, 자동 설치/원본 변경 금지. 실제 project.xml/modfiles.txt 필수 규칙 A5 전 단정 금지. 실제 Export 차단.

## UX-08-04 — 즐겨찾기
[전체 | 메뉴·화면 | 개별 데이터] [검색·등록 대상] [지원 route 및 exact ref 이동·해제·미해결 안내]. A10/I11, 재클릭 해제, Pin과 독립, 검색조건 저장 별도, 출처 구분, unavailable 보존/자동 삭제 금지. FAV004 정의 공백 임의 정의 금지. A09 지원 목적지·Back 계약. 실제 앱 영속성 별도.

## UX-08-05 — 번역 도구
[Source/File/Workspace·원문/대상/참조 언어] [독립 검색·EntryRef/ID/Hash/occurrence] [원문/기존/후보·Raw/decoded] [검수/보호 토큰/ChangePreview/저장].
PLAN08-03 LOC001~006/009/013 기반, LOC007/008/010~012/015~027 고급: 공식 참조 RO, 사용자 단어장·어투집·규칙·TM·프롬프트, version/갱신·실패 이전 활성본 보호. 외부 AI JSONL/프롬프트·exact job/ref/fingerprint/자료 version, 사용자 수동 전송/가져오기, 기존 30~50 Entry 배치 제안은 한도 후보. 검수·승인 후보만 Workspace, LOC014 자체 AI API 제외. V1 공식 원작 우선 참조, 기존 승인 번역 보존, The lady=숙녀. 동일 key 복수 occurrence/순서/CDATA/토큰/개행 보존, 미존재/빈/탐색 실패/미복원 분리, 표시 fallback≠번역 승인. ID 임의 생성 금지. XML/LOC/LOC2 변환 및 복원 A4, 신규/변경/동일/삭제/모호 비교, 용어/어투/ID·문맥/근거 및 지원 Viewer 연결. D08-A A11/I11 자료, A07→I06/I05/A13 변경 preview, P02 독립 A11/A13/A14/A17 조율, A07→A11/A14/A17 금지. HSET011 공통 재사용. 샘플 token {name}만, 실제 형식·compiler·권리·보호 토큰 미검증. 정확 대상 파일 포함 Workspace 및 최신 index 필요, 후보 승인/commit 분리.

## UX-08-06 — 모드 관리
[독립 Source/검색/정렬/태그] [모드 목록] [metadata/태그/검사·Diff/내부 활성·순서 계획] [명시 저장/권장 순서·근거].
MODMETA001~002 공동 계약, MOD001~005/ADV 승인 범위(ADV004 V1 제외). project.xml Title 우선/폴더 fallback/손상·부재·빈값 구분, Version/Language/Tags/UpdateDetails. 정확 mod ref와 FileRef 분리. 태그 일괄 추가/삭제/통합 및 before-after, 원본 XML 태그는 A13 Workspace, 앱 태그 별도. 명시 비교 기준/추가·삭제·변경·동일·unknown, ID/경로/내용/필드 충돌 후보, 실제 승자 단정 금지. 내부 순서/활성·미해결 참조·제약/순환/권장 근거, A11/I11 내부 저장과 실제 게임 적용 분리. 공통 Source 변화 없음. A15→A04/A08, 실제 메타 편집 A13. V2 공식 매니저·프로필/Save, V3 자동 동기화 제외.

## UX-08-07 — 모드 생성
[committed registry] [구성: 유형/출처/상태/관계/파일] [병합/분리/패치 계획] [관계/충돌/메타/버전/검증].
MB01~20, PLAN08-06/07. A16 단일 ModCreationService. exact 구성/선택 유지, 파일·레코드 집계 분리, 입력 불변 새 Workspace, 필수 참조·권리·충돌 해결 preview. 단일/복수/조건부/미확인, 같은 ID만으로 확정 충돌 금지. 직접/역참조, 필수·선택·외부·포함/Parent-Child·순환 및 근거, MB14 목록과 동일 근거 graph. MB19 RES02 V1 지원 담당 설정 및 이슈 문맥 유지, 미지원 도감 설정 강제 fallback 금지. 수정 후 영향/상하위/패치 재검증, version restore 새 revision. A16→A13/A14/A08, P02→A09/A17 독립, A13→A16/A17→A13/A16 직접 호출 금지. 전문 스킨·번역 엔진 재사용. 최종 별도 A17. 합성 병합은 파일 참조 구성 계획만(번역/실제 변경값 병합은 미구현, 실제 staging 차단).

## UX-08-08 — 도구 > 내보내기 (문서)
[대상/범위 single/selected/filtered-all/all] [필드·출력 유형/형식] [frozen DocumentDataset/미리보기/권리/누락] [별도 저장].
DOC001~007/EXPORT001 및 PLAN08-08/09. PPTX 카드/페이지 분할, XLSX typed table/수식 실행 차단, DOCX 제목/표/이미지, TXT UTF-8 이미지 제외. PDF/MD/CSV V1 문서 출력 제외. Viewer 직접 출력 유지, A18→A06/I10 공통, 다른 도구의 신뢰 backend projection 전달 방식은 후보. exact ref/Source/index/record/committed revision/언어/근거, raw/해석/검증 계산/unknown 구분, 실제 확률 추정 금지. 부분/실패 coverage 보존, 이전 정상 출력 보호, 목적지·충돌·재검증. 골동품 기존 레이아웃 방향 보존하되 미지원 Viewer 강제 활성화 없음. V2 Report/템플릿 CRUD·Hero3p/Monster2p 자동 소급 없음. 최신 PLAN001 PPT 예시 확보·기존 설계 승인 유지, 실제 renderer/권리 시험 별도. A17 registry 불변.

## UX-08-09 — 공통 설정/검증/작업 상태
CFG01 일반/02 경로/03 언어/04 검색/05 단축키/06 Workspace/07 로그 및 정보/08 외부 링크/09 AI 연동. 설정 draft/검증/Apply·Cancel·복원, UI 언어 즉시 적용 예외 및 게임 언어 독립. P01~32 자동 탐색/복수 설치/수동 등록/단일복수/중첩·중복/권한·reparse/소실값 유지/생성 확인/등록 삭제 실물 유지/Workspace 경로 이동 선택·Export 이전 결과 유지/저장 진행 경로 제한. Q01~52 자동300ms·IME·취소·stale, K 충돌 경고/임의 재지정 금지, LG 민감 경로 가리기 기본·수동 로그 TXT/CSV/JSON(문서 출력과 별개), EL 검증 및 사용자 실행, MCP 기본 OFF/권한별 tool·scope/개별 승인/외부 AI 자체 승인 불가. A11/I11 앱 설정, A09 navigation, A19 작업/진단, A14 독립 검증, UI 직접 parser/DB/FS 금지. loading/empty/partial/error/stale/unsupported, SAVE_BLOCK/EXPORT_BLOCK, 정확 오류 문맥/취소/재시도/이전 정상본/복구. 기존 승인 및 실제 기술 게이트 유지.

## 시각 및 검증
[HTML 통합 랩](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/89ba9d03849f78eb6b6b004b9c258bc16dbea123/docs/uiux-lab/v1-workbench.html). UX04 exact dark/light tokens, 1920/1280/800, sidebar240/56, toolbar48/status32 후보. 11 화면 및 설정을 이동하는 축소 프로토타입, 실제 AppShell 9/51 전체와 UX07 통합 제품 아님. 파일5/모드3/출처4/번역3/초기 저장 Workspace1 합성. Source 범위/스캔 상태·복사·즐겨찾기, Workspace/Import preview·메모리 commit·registry, 번역 후보·token 검수/외부 job/자료 version, 모드 내부 순서·Diff, 파일 구성 병합 계획, Custom Mod 4단계 상태, 문서 frozen dataset 및 경로/MCP 설정. 초기 40/40 순수 상태 모델 및 보완 5/5(모드/파일 identity 분리, 새 순서 모델, 잘못된 번역 Workspace 차단, 재탐색 승인 무효, 실패 출처 제외+coverage) 누적 45건. 최종 JS 구문 PASS. 최종 별도 Localization XML FileRef를 분리하고 12/12 추가 모델 검사(source fixture 4; file fixture 5; localization is exact separate XML FileRef; approved target entry applies to matching XML; same mod without localization target blocked; unreviewed target blocked; same key occurrence separate; failed source preserves coverage; frozen all five refs; manager uses exact mod identity; dirty previous saved package remains original; empty range no index mutation; output still blocked) 통과. 누적 57건이며 초기 검사 전체 최종본 재실행은 아님. 모의 DOM 기본 렌더 12/12(11 메뉴+설정), 설정9/번역6/모드관리3/모드생성4 내부 영역 render 호출 성공. 실제 브라우저 DOM 시험 아님. 첫 작성 JS 구문 실패는 미저장, 재작성 후 PASS. 실제 브라우저 DOM/Notion embed/Qt/DI/AST/FS/LOC2/실제 renderer/AI/권리/영속성/A1~A6/AC/TV/UAT NOT_RUN. 태그·고급 번역·관계 graph·상세 설정은 기능군 명세/자리표시, 행별 전수 역추적 미수행. 실제 write/staging/export 불가. 실제 필터/검색/비동기/scroll/접근성/DPI 검증 별도. 작업 9분류·패널 및 합성 UI는 사용자 검토 후보. UX08 초안 작성, UX09 인터랙션·프로토타입 검증, UX10 사용자 승인 및 개발 인계 별도.

## 근거
- [UI-MASTER-001](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1)
- [PLAN-001](https://app.notion.com/p/42bc68f5db4c812490dfef16ad798921)
- [REQ-COM-001](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee)
- [PLAN-06](https://app.notion.com/p/42dc68f5db4c8130ac1ce37734e80dc6)
- [PLAN-08](https://app.notion.com/p/42ec68f5db4c81f194bbf180bc5ee91f)
- [PLAN-09](https://app.notion.com/p/42ec68f5db4c814f91d7e7786b864249)
- [PLAN-04-07](https://app.notion.com/p/42cc68f5db4c816fa577fb4250f6af23)
- [REQ-EDIT-001](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2)
- [REQ-LOC-001](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8)
- [REQ-MOD-001](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9)
- [SDD-MOD-BUILDER-001](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351)
- [DOC-001](https://app.notion.com/p/41cc68f5db4c8106bb3eef466c99a043)
- [UX-07-07](https://app.notion.com/p/42fc68f5db4c81b68dc4d95b423d0c7d)

## 2026-12-08 — UX-09 검증 보완 (현행 초안)

외부 AI job 고유 식별자와 현재 scope/index/generation/Workspace/revision/자료 version 검증, 범위 변경 검수 무효화 및 정확 XML 대상 확인. 12개 신규 회귀 검사. 기존 57개 검사 기록/HTML 첨부는 역사. [최신 HTML](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/v1-workbench.html) · [UX-09 검수 기록](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/62bb20ae4323c9bfe8be2fe389b913989e166987/docs/uiux-lab/UX-09-PROTOTYPE-VERIFICATION.md). 제품 검증/시각 승인 아님. 기존 본문과 고정 링크는 해당 작성 시점 이력.
