# PLAN-06 2차 검증 — ChatGPT 재검토 자료

**7개 위험 OPEN / 제품 AC·TV NOT_RUN / PLAN-06-10 미완료 / 쓰기·Export 게이트 유지.**

사용자가 승인한 후속 증거 게시다. 기존 1차 자료와 로컬 2차 원본은 보존한다. 제품 구현·main 변경·merge 없음.

읽기 순서: [재검토 인계](REVIEW-FOR-CHATGPT.md) → [보정 내역](review-corrections.md) → [2차 보고서](verification-report-v2.md) → [결과 entry JSON](verification-results-v2.json) → [추적성](coverage-matrix.md) → [차단 register](blocker-register.json).

- 기존 239 보정: PASS12 / PARTIAL11 / BLOCKED216. 그룹 PARTIAL12 / BLOCKED17.
- 신규45: PASS34 / PARTIAL3 / BLOCKED8. 시도37, 미시도 차단8. 합계284는 AC 수락 분모가 아니다.
- 생성기 변조/누락36/36 탐지. 로컬 package 계약23/23 점검, 원본106개 파일 hash 점검. 게시본은 별도 SHA256 목록을 사용한다.
- 부분 결과: symlink/junction/hardlink 생성 제한, LOC2 opaque 의미 미확정, QWebEngine view 생성 후 0x80000003 종료.

## 증거와 스크립트

[실측 결과](independent-results.json), [추가 실측](supplemental-results.json), [생성기 및 부정시험](generator-final-observations.json), [실행 로그](execution.log), webengine-attempt*.log/json, scripts/의 독립 source, [LOC2 분석](loc2-analysis.json), [metadata/manifest 분석](package-analysis.json), [읽은 입력 지문](read-input-integrity.json), [게임 A/B 계획240행](game-ab-matrix.json).

대용량 JSON의 entry 파일은 parts 배열을 제공한다. 해당 배열 파일을 순서대로 연결하면 원래 array가 된다. LOC2 raw ordinal digest는 sample별 parts에 있다. 실제 게임 bytes/Save/DB/exe/이미지는 게시하지 않았다. fixture DB는 scripts/에서 재생성할 수 있고 원본은 로컬에 유지했다.

scripts/는 실행 source의 비식별 보관 사본이다. 절대 경로/Workshop 폴더명만 치환했으며 해당 사본을 그대로 재실행했다고 주장하지 않는다. 원본 환경/파일을 로컬에서 설정하고 별도 신규 결과 폴더로 실행해야 한다. 최초 실행 전체를 반복하거나 제품 판정을 승격하지 않는다.

각 case의 evidence_refs.sha256은 LOCAL_ORIGINAL hash다. publication-index.json에서 로컬 파일→게시 entry/parts, local_source_sha256, 게시본 sha256를 구분한다. 로컬 hash와 비식별 사본 hash가 다른 것은 의도된 변환이다. [게시본 SHA256](evidence-sha256.txt) 및 [게시 사전점검](publication-validation.json)을 사용한다.

Notion 설계 원문은 [출처 목록](source-catalog.json)의 URL로 확인한다. 대화/Notion 전체 스냅샷과 전체 설치 목록은 게시하지 않았다. 기존 원본은 commit e18157ca3f2365dd6162ed5819c212c211bb05c5의 windows-2026-12-05/ 및 요청서 commit409907c871ab31c83f9f4fb6dc8794089aef8bf4에 유지된다.

이 게시본은 같은 작업 작성자의 기술 진단이며 별도 독립 리뷰 완료가 아니다.
