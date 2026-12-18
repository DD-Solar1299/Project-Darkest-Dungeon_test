# PLAN-06 3차 검증 — 비식별 재검토 자료

**7개 위험 OPEN / 제품 AC·TV NOT_RUN / PLAN-06-10 미완료 / 쓰기·Export 게이트 유지.**

사용자가 승인한 후속 문서 게시. 신규 문서 브랜치 docs/plan-06-verification-v3-20261205의 docs/verification/plan-06/windows-v3-2026-12-05/에만 추가한다. main·기존 검증 브랜치·제품 코드·설계는 변경하지 않는다.

읽기 순서: [인계](REVIEW-FOR-CHATGPT.md) → [변경분](verification-delta-v3.md) → [변경2개](changed-cases-v3.json) / [신규11개](new-cases-v3.json) → [생성기57개](generator-negative-tests-v3.json) / [추가 입력5개](validation-v3.json) → [차단69개](blocker-register-v3.json) / [추적성](coverage-matrix-v3.md) → [사용자 작업](user-action-required.md).

- 신규11개 PASS6/PARTIAL5, 정상 대조군12/12, 변조57/57 + provenance·형식 거부5/5. 자료/API/문법 연결22/22.
- U-13.01 과거 PASS→BLOCKED(파일별 결과 누락), U-21.04 BLOCKED→PARTIAL(27개 byte-copy만). Qt import 과거 PASS는 원본 실행 근거를 연결해 유지.
- native/합성 진단의 PASS는 제품 AC 수락이 아니며 준비 완료를 PASS로 계산하지 않는다. 전체284개를 재실행하지 않았다.
- [환경](environment-readiness.md), [Runtime/권리](runtime-license-research.md), [Save 복사 안내](save-copy-guide.md), [Compiler](localization-compiler-plan.md), [게임/패키지](game-package-test-plan.md).

## 비식별·무결성

계정·설치·fixture 절대 경로, sandbox GUID, native file ID, 로컬 session 식별자를 일관 치환했다. 기술 파일 상대 경로/버전/해시/오류 코드/판정 및 미확인 상태는 유지했다. 실제 게임·Save·Runtime 소스·DB·exe·이미지·LOC bytes 및 Notion 전체 본문/개인 계층은 포함하지 않는다. 합성 text/XML fixture만 포함한다.

로컬 v3 원본53개는 생성 전후 SHA256 불변. [publication-index.json](publication-index.json)에서 로컬 원본→게시 entry와 게시 파일 SHA256을 구분한다. [publication-validation.json](publication-validation.json)은 비식별 검토, [evidence-sha256.txt](evidence-sha256.txt)는 게시본 자체 지문이다. LOCAL-ORIGINAL-EVIDENCE-SHA256.txt와 JSON 안의 기존 입력/원본 SHA는 로컬 원본 기준이며 치환된 게시본과 같다고 주장하지 않는다.

큰 JSON 배열은 원래 필드 위치의 ordered_array_parts 객체에 row_count와 parts를 둔다. parts의 배열을 순서대로 연결하면 전체 행을 복원할 수 있다. source 파일은 비식별 보관 사본이므로 같은 상태로 실행 성공했다고 주장하지 않는다. 스크립트 재실행에는 검토된 로컬 경로·원본 schema 입력/별도 inventory가 필요하다.

## 고정된 이전 근거

[2차 자료 f2f2d0b](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/tree/f2f2d0ba885b6c447ea6c5b2007bb0ab9b3bde6b/docs/verification/plan-06/windows-v2-2026-12-05), [1차 자료 e18157c](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/tree/e18157ca3f2365dd6162ed5819c212c211bb05c5/docs/verification/plan-06/windows-2026-12-05). 과거 원본239개 PASS12/PARTIAL11/BLOCKED216 및2차 신규45개 PASS34/PARTIAL3/BLOCKED8은 역사적 결과로 보존한다.

같은 작성자의 진단 및 비식별 점검이며 별도 독립 검토자의 승인이나 위험 해제가 아니다.
