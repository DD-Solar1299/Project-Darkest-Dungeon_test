# PLAN-06 재검토 인계

기존 239 보정: PASS 12 / PARTIAL 11 / BLOCKED 216. 그룹 PARTIAL 12 / BLOCKED 17. 신규 결과 {'PASS': 34, 'PARTIAL': 3, 'BLOCKED': 8}. 제품 AC/TV NOT_RUN, 7 OPEN, PLAN-06-10 미완료. 위험 해제 및 제품 구현 없음.

| 위험 | 변경 증거 | 남은 검토 질문 |
| --- | --- | --- |
| IDENTITY | V2-ID01~04 SQLite 출처/문맥/이동·복제/tombstone/backup/link/operation miniature | 실제 identity_map/registry 서비스 전 무엇을 추가 실증해야 하는가? |
| WRITE | held/released 대조군, corrected handle ABI 검증, 외부 kill/owner lock 회수, journal 부정시험, 오류 주입, index stale, autosave model | sandbox temp의 성공을 제품 쓰기 게이트로 승격하지 않는 경계가 충분한가? 실제 flush/ACL/ENOSPC/power-loss와 제품 boundary 시험 필요 |
| RUNTIME | 411 header 재집계, 공용 FX 38/3, atlas 예외와 leper 후보 분리, QWebEngine view 생성 후 0x80000003 | Qt 페이지 load 장애의 환경 진단과 라이선스 확보 전 허용 범위는? render/자원 측정 미완료 |
| SAVE | SYN0 손상6종/roster·slot·stale·오류·filter 분리 | 승인 Save 복사본이 있어야 실제 DSON/화면 비교 가능 |
| LOC2 | 27 구조가설 일치, strict UTF8 실패 ordinal 62, XML10, 손상/alias/gap/tail 부정시험 | binary colour 등 opaque 의미와 정확한 hash 복원 전 편집 차단 유지가 적절한가? 공식 compiler roundtrip 필요 |
| LOADORDER | 후보 범위 분리 및 240행 계획 | 별도 승인된 profile로 어떤 대표 subset부터 엔진 A/B를 실행할 것인가? |
| PACKAGE | XML5/manifest4 안전 검사, SHA256, 신규 게시/기존 순차 복구 독립 증거 | 실제 엔진 manifest 규칙/metadata 필수값/manager 인식은 여전히 UNKNOWN |

생성기 누락·변조 36/36 탐지. 원본 게시 31/31 blob 일치 및 기존 파일 105개 hash 불변. evidence-sha256.txt, original-preservation-check.json 참조.

자체 진단 수정: run01 Win32 구조체 ABI 잘못된 자료는 사용 제외, run02 sizeof52/volume/stat 교차 검사로 대체했다. 같은 작성자의 검증이며 별도 독립 리뷰 완료가 아니다. 실제 제품 acceptance와 독립 PASS를 혼합하지 않는다.

필수 읽기: review-corrections.md → verification-report-v2.md → verification-results-v2.json → coverage-matrix.md → blocker-register.json. 원본 텍스트·관측은 originals/ 및 기존 폴더에 유지했다. 로컬 경로/게임·모드 파일명 포함 자료이므로 이번 요청 범위대로 외부 게시하지 않았다.


## 후속 게시 안내

사용자 요청에 따른 비식별 게시 사본이다. 본문의 GitHub/Notion 변경 없음은 기술 검증 당시 상태이며 이번 후속 게시를 포함하지 않는다. 계정·절대 경로 및 Workshop 루트명은 치환했고 원본은 로컬과 기존 고정 commit에 유지했다. 대용량 JSON은 동명 entry JSON의 parts를 순서대로 연결해서 읽는다. 원본 SHA256와 게시본 SHA256는 구분하며 publication-index.json과 게시본 evidence-sha256.txt를 참조한다. references/ Notion 전체 스냅샷 및 binary fixture DB는 로컬에만 보존하며 source-catalog.json의 Notion URL과 독립 스크립트로 확인한다.
