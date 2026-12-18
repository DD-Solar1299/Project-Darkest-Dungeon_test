# PLAN-06 Windows 검증 — ChatGPT 재검토 패키지

2026-12-05 KST. **7 risks OPEN / 제품 AC·TV NOT_RUN / PLAN-06-10 보류.** 이 게시물은 증거와 재검토 요청이며 설계 승인·위험 해제·실제 제품 구현이 아니다.

먼저 [재검토 요청](REVIEW-FOR-CHATGPT.md), [보고서](verification-report.md), [전체 판정 JSON](verification-results.json)을 읽는다. JSON은 group의 기존 TV/AC/요구사항·기대값과 case의 독립 관측을 연결하고, 반복 문장은 text_dictionary로 정규화했다.

- 관측: [Windows/환경](observations.json), [리소스/manifest](asset-observations.json), [성능](performance-observations.json), [exe 파일 버전](executable-versions.json)
- 증거: input-fingerprints/ 분할 지문, [비식별 실행 로그](execution-log.md), scripts/ 독립 검증 스크립트
- 무결성: [SHA256 목록](evidence-sha256.txt), [비식별 검증](publication-validation.json)

게시본 hash는 게시본 자체를 대상으로 한다. 로컬 원본과 비식별 사본은 bytes/hash가 다르며 이를 같은 파일이라고 주장하지 않는다. 입력 지문은 실제 읽은 파일에 한정하며 파일 내용/Save/계정·절대 경로·Workshop 개인 폴더명은 포함하지 않는다. 기존 원문 인계서와 정적/합성 과거 증거는 상위 prior/ 및 pinned commit 409907c871ab31c83f9f4fb6dc8794089aef8bf4에 있다.
