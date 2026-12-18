# DP2-07~08 — 자원/모드 도구 및 Report·문서 출력 상세 검토 v0.1
2026-12-07 KST | DESIGN_DRAFT_COMPLETE_IN_REVIEW_SCOPE / USER_REVIEW / TECHNICAL_VERIFY_OPEN
[상세 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/d57aa45d453629dcaf34ce76ba8cd513ab76f863/docs/architecture/DP2-07-08-TOOLS-REPORT-DETAIL-REVIEW_v0.1.json) — source pin 5, original Notion pages and full 112 cells, existing RPT/EXP 40 rows, MB/AC20 pairs, MINT11 and LOC source rows. Exact references preserved, no new formal IDs. 
## DP2-07 — 자원 및 모드 제작
| 화면 | 내부 컴포넌트 후보 | 입출력 논리 모델 | 책임/게이트 | 실패 검수 후보 |
| --- | --- | --- | --- | --- |
| Workspace Copy | Workspace 목록/정상본·복구 초안/차이/이력/검증 | WorkspaceRef/revision, committed registry, draft, ValidationReport | A13/A14; 실제 쓰기 A01 | 저장 실패 이전 정상본; 복구 초안 등록 금지, stale 검증 |
| 모드 내보내기 | 선택 저장본/메타/패키지 구성/최종 검사/승인/결과/가이드 | ExportRequest, report/fingerprint, destination, ApprovalRef | A17; A05 패키지/A01 안전 쓰기/RIGHTS | 직접/통합 동일 검사; 미확인 필수 오류 차단, 출력 실패 기존 결과 보호 |
| 모드 관리 | 목록/비교/충돌/변경점/수동 순서/프로필/공식 연동/백업 이력 | 정확 SourceRef/ModRef/snapshot, diff, order/profile, external target fingerprint | A15; A05 검증 전 외부 적용 금지 | 동일 ID 다른 출처 독립, 미탐색≠삭제, 계획≠실제 로드, 명시 승인·backup·readback |
| 모드 생성 | committed 작업/구성·병합·분리·수동 패치/관계/검증/Scene Composer/제작자 가이드 | ModComposition, CompositionItem, MergePlan, ValidationReport, WorkspaceRef | A16→A13 registry; A13 write, A14 validation | 복수 병합 새 Workspace; dirty 제외, 실패 원본·정상본 유지, exact revision, 미확인 scene output 차단 |
| 자원 관리자 | 탐색/이미지·스킨/애니메이션·FX/미디어/번역·폰트/UI 구성 | FileRef/RecordRef/resource evidence, supported operation/preview, LOC scope | A12/A07/A13/A14/P03; A03/A04/A05/rights | 지원된 단순 편집만, 전문 원화/Bank/폰트/영상 제작 외부 가이드, 권리 불명 차단 |
| 자원 범위 | 기존 승인 범위 | 권장 지원 후보 | 외부 제작 가이드 |
| --- | --- | --- | --- |
| 자원 탐색 및 관리 | 탐색/추가/교체/참조/비교/중복 검사 | 수동 일괄 처리 및 검증된 단순 변환/최적화 | 고급 자동 변환, 미확인 등록 |
| 이미지 및 스킨 | 기존 스킨 승인 전체 유지; 조회/교체/크기/자르기 | 색상/투명도/간단한 합성/팔레트 조정 | 전문 일러스트 및 스킨 원화 제작 |
| 애니메이션 및 FX | 기존 재생/연결/교체/호환 검사; Runtime 권리·2.1.x 호환 게이트 | 배속/프레임 미리보기 및 지원 위치/크기/타이밍/기존 FX 조합 | 신규 skeleton/mesh/animation/particle 제작, 미지원 binary 수정 |
| 미디어 | 완성 파일/Bank 가져오기·미리 듣기/보기·교체·연결 | 지원 메타/참조 및 검증된 게임 설정값 조정 | 음원 파일 자르기/믹싱/인코딩, 영상 편집, Bank 제작 |
| 번역 및 폰트 | 기존 LOC 승인 전체 및 완성 폰트 가져오기/교체/글리프 검사 | 폰트·번역 통합 미리보기, 지원 텍스트 스타일 | 폰트/글리프 제작, 기존 LOC 보류 유지 |
| 게임 UI 구성 | 조회/교체/미리보기 | 지원 위치/크기/색상/정렬 설정 | 새 UI 시스템, 런타임 확장 V5 연구 |
| Scene Composer | 모드 생성 내부 종합 미리보기 | 검증된 기존 구성 및 지원 속성 조정 | 게임 엔진 재현, 새로운 장면 엔진, V4/V5 기존 경계 유지 |
6개 자원 내부 그룹과 Scene Composer(모드 생성 내부) 구분. 제작자 가이드 9 분류, R005 G01~04 조건 원문 보존. 모드 관리 수동 순서/프로필 및 공식 매니저 MINT001~011; 자동 최적화/동기화 V3. 네 가지 순서/결과를 혼동하지 않는다. 정확 대상·scope·revision·승인, 외부 설정 보호 경로 금지. 원본 4종 및 Save RO. 공용 정의 도감 설정, 전문 정의/참조 전문 설정, 자원 준비 A12, 문자열 A07. CSET012 R002/MEDIA/RES 권리 정책. DDTools/SkinPacker 직접 복사 금지; 권리/호환 확인 후 공개 소스 사용 가능. 모드 생성은 A16→A13 committed registry, 독립 저장소 금지. 
| 계약 | 처리 후보 | 검수 제한 |
| --- | --- | --- |
| 공식 연동 | 현재 읽기→내부 비교→identity/version/scope 검증→백업→승인→지원 인터페이스 적용→재읽기→복구 | 변경된 fingerprint/권리 불명/보호 경로/미지원/backup 실패 차단 |
| Scene Composer | 기존 선택 자원/장면 projection과 supported transform; 전문 설정/공용 자원 handoff | 미리보기≠게임 동작; 임의 skeleton/mesh/새 엔진 제작 금지 |
| 제작자 가이드 | 모드 생성 내부 대표 진입, 9 분류, 자원/모드 Export 문맥 링크 | G01~04 원문 보존, V2 독립, MTL은 V3 참조만, rights/정확 version/미확인 표기 |
| 저장 및 출력 | 명시 저장→committed registry→구성→최신 검증→별도 Export 승인 | SAVE_BLOCK/EXPORT_BLOCK 독립, A13 단일 쓰기; 가이드·검증/이동 자동 저장 아님 |
| Localization 기존 범위 | 기능 | 설계 후보 |
| --- | --- | --- |
| LOC-001~004 | 게임 다국어 / UI 언어 독립 / 누락 / 생성 후보 | 언어 및 출처 선택, 실제 값과 fallback 분리; 후보는 저장 아님 |
| LOC-005~006 | 파일 읽기/생성·직접 편집 | 지원 필드만; XML/LOC2 검증 전 출력 제한 |
| LOC-007~009 | 자료/외부 AI/검증 | 자료 version 선택, 최소 허용 prompt/JSONL, job/ID/Hash/token 검증, 검수 |
| LOC-010~013 | 변환/버전 비교/TM/저장 | 동일 원문/문맥/출처 승인 보존, 미복원 ID·Hash 보존, 명시 승인/저장/Export |
| LOC-014 | 내부 AI API | P3 제안 보류, 실행 계약 미승인 |
| LOC-015~017 | 참조 자료/갱신/복구 | 독립 활성 version·비교 및 실패 이전 정상본 유지 |
| LOC-018~020 | XML 생성/양방향 매핑/복원 | A04 실제 동일 build 대응 검증, 미복원 상태 표시, 임의 Hash 금지 |
| LOC-021~023 | 검색/일관성/일괄 수정 | 정확 scope·선택·예외·미리보기·토큰·승인; 고급 자동화 V3 |
| LOC-024~027 | ID/문맥/Viewer/AI 전달 | 실제 근거/패턴/추론/Unknown, 정확 NAV, 권리·승인 범위 내 최소 정보 |
LOC-001~027 전체 기능 보존, LOC014 P3 제안 보류. 직접 SDD 개별 표에서 23개 행을 보존, 001~004 그룹 원문 범위는 V2 LOC 현행 정의 확인, 개별 행/형식 검증 미확인 분리. CL06-03 보호→명시 승인 예외→고정 용어→정확 승인 번역→선택 단어장→공식 자료→유사 TM→신규 검수; 어투집 병행, fallback 별도. AI 후보≠승인, MCP OFF, 자체 API 보류. 
```text
[모드 생성 / Workspace revision]
[구성 | 변경점 | 병합·분리 | 관계 | 검증 | Scene Composer | 제작자 가이드]
[포함 항목·출처] [선택 상세 및 전문 설정] [영향·오류·검증 상태]
[명시 저장된 작업] [재검사] [모드 내보내기 전달]

[자원 관리자]
[탐색 | 이미지·스킨 | 애니메이션·FX | 미디어 | 번역·폰트 | 게임 UI]
[원본/출처 목록] [지원 미리보기/편집] [근거·권리·오류·가이드]
```
## DP2-08 — Report와 문서 출력
| 화면 | 내부 구성 | 입출력 모델 | 책임 | 실패 검수 |
| --- | --- | --- | --- | --- |
| 리포트 | 8가지 용도 / 범위·필터 / 데이터·검증·관계 / 캠페인·챌린지 / 출력 전달 | ReportDataset snapshot, metrics/denominator/unit/evidence, Save comparison basis | 기존 Viewer/Relation/Validation 결과, A18 출력 연결; Save A06 | 미기록≠0; 실제/가상 구분; 비교 불가 차이 금지; 수동 Save만 |
| 내보내기 | 선택 데이터/용도·템플릿/필드·언어·레이아웃/미리보기/파일 형식/경로·검증/출력 | Document Data Model / TemplateRef / OutputOptions / OutputResult | A18 단일 문서 출력 책임; 형식·권리·안전성 검증 | Report 강제 경유 없음, 게임 EXPORT_BLOCK 독립, PPTX/XLSX/DOCX/TXT만 |
8 용도: 공략·상세·비교·검증·현황·관계·플레이 분석·챌린지. 4 콘텐츠 프리셋 공략/상세/비교/검증과 분리. RPT01~26(25 그룹+1 개별 조건) 및 EXP-CUR01~14(개별 조건 설계 후보) 전수 원문/입력·기대·기존 AC/TV 추적 JSON. 실제 실행0. DP2-02 후보를 정식 AC로 승격하지 않음.
| 전용 템플릿 | 페이지형 기본 | 구성 | 필수 근거 |
| --- | --- | --- | --- |
| 영웅 | 3 | 기본정보·능력치/저항; 전투/야영 스킬; 장비/장신구/구성/특수 | 레벨·Build·스킨·Source/Revision; 원본/가상/Save 분리 |
| 몬스터 | 2 | 기본정보·능력치/저항/스킬; AI/출현/특수/보상 | 난이도 그룹/점유·실제 AI·보상 근거, 보스 자동 확장 |
| 골동품 | 2카드/페이지 | 기존 EXP-CUR-001~014; 지역 제목/번호·상호작용·결과·언어/상태 | 긴 카드 자동 분할, 기존 PPTX 예시 근거; 다른 영역 강제 금지 |
| 던전 | 3 | 구조/해금; 출현/Encounter; 퀘스트/보스/보상 | 고정 구조/생성 규칙 분리, 미검증 확률 표시 |
| 마을 | 3 | 배치; 강화/비용; District/Estate/Event/보상 | 개별 건물/시설, Save 현재와 기본 정의 분리 |
| 도감 | 가변 | 19 기능의 유형별 카드·표·본문·관계·배치 | 공용 정의/지원 상태/원본 경로, 인벤토리/공용 이미지 변경 이력 |
PPTX·DOCX 페이지형에 기본 페이지, XLSX/TXT에 물리 페이지 강제 금지. 공통 모델에서 표/차트/범위/배치·이미지/관계 렌더, 검증 가능한 표현만; 누락 표시/대체/한글, 실제 renderer 미검증. DOC006 현행 PPT 예시 제공 기록은 재요청하지 않음; 실물 renderer 검증 별도. 
| 계약 | 처리 | 제약 |
| --- | --- | --- |
| Save 수동 읽기 | 파일/경로/fingerprint/시점·캠페인 identity 및 coverage; 일관된 읽기, 변경 시 중단/재시도 | 자동 스냅샷·감시·상주·Save 수정 금지, A06 실제 decoder 미검증 |
| 복수 Save 비교 | 사용자 보유 2개 이상, 기준 선택, 조건·분모·범위·시점·난이도·모드·캠페인 구분 | 비교 불가 차이 미생성, 동일 이름으로 개체 병합 금지, 과거 이력 추정 금지 |
| 챌린지 | 출처/변형/버전 검증된 다크런·하이랜더 및 사용자 규칙 프리셋, 네 판정 상태와 목표 별도 | 현재 상태로 전 기간 준수 단정 금지, 규칙/로그 근거 부족 검증 불가; conditional V2 |
| 문서 출력 | Viewer/Report 동일 snapshot → template/fields/locale → preview → 안전 파일 write→재열기·검증 | 한글/누락/취소/실패/기존 파일 보호; PDF/CSV/MD 제외, 게임 출력과 독립 |
```text
[리포트] [용도/범위/출처/기준 revision] [수동 Save 불러오기(지원시)]
[요약/표/그래프] [선택 항목과 근거·분모·기록 범위] [문서 출력 전달]
[내보내기] [선택 snapshot] [형식/템플릿/필드/언어] [미리보기] [안전 출력]
```
## 검수 및 인계
DP2-07 5 화면×16=80(기존 Workspace 및 모드 내보내기 포함), DP2-08 2 화면×16=32, 기존 분류 유지. 기존 MB20/AC20·MINT11·LOC 원문 표 23·RPT26/EXP14 및 RES R003~005. 화면 및 기능 상세 설계 후보, 실제 지원/권리/형식/물리 API 및 정식 전체 trace OPEN. V1 동결/기존 구현 별도, 신규 ID/코드/main/실제 제품 시험0. 다음 DP2-09/10 서비스·기술 게이트, 통합 종료 검수 및 Tasks 인계.
