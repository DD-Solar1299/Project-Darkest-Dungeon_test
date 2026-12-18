# PLAN-06 기존 결과 보정

기준 Windows commit `e18157ca3f2365dd6162ed5819c212c211bb05c5`, 요청서 commit `409907c871ab31c83f9f4fb6dc8794089aef8bf4`.
게시 폴더 31/31 파일이 고정 Git blob과 일치한다(`references/pinned-local-comparison.json`). 로컬 기존 원본 105개 파일은 전후 SHA256 동일. `originals/`는 별도 복사본이다. 최초 239개 원본을 덮어쓰지 않았다.

## 판정 보정

| 분모 | 기존 | 보정 |
| --- | --- | --- |
| 사례 239 | PASS 14 / PARTIAL 9 / BLOCKED 216 | PASS 12 / PARTIAL 11 / BLOCKED 216 |
| 그룹 29 | PARTIAL 12 / BLOCKED 17 | 유지 |
| 제품 AC / TV | NOT_RUN | 유지 |

U-08.01~02는 PASS → PARTIAL. 기존 CreateFileW handle 유지 중 os.replace WinError 5 및 이전 정상본 SHA256 불변은 관측됐다. share-denial과 sandbox/권한 영향은 기존 증거만으로 분리할 수 없다. 신규 V2-WIN02의 보유/해제 대조군은 별도 증거이며 과거 판정을 소급 승격하지 않는다.

U-23.01~04, U-26.01~06, U-29.01~04 risk_ids를 순서 유지 중복 제거했다. 전체 보정 diff는 JSON의 corrections 배열에 있다. 다른 사례 status는 관측 재평가가 불일치하지 않는 한 유지했다.

## 생성기 보완

기존 finalize.py는 `originals/finalize.py`로 보존. `finalize_v2.py`는 독립 진단용 평가 모듈이며 기존 제품 코드가 아니다.
U-01.02는 실행 시 14개 Git blob/SHA256을 실제 재계산한다. U-07.01~06은 observed pointer와 두 파일 값·종료 코드·정상본 hash를 읽는다. U-09.01 경쟁/해제 결과, U-13.01 실제 version/error 집계, U-14.01 실제 binding_rows 후보/미발견 집계, U-16.01 실제 import 결과, U-28.01 실제 교체 실패/오류/정상본 hash 비교를 사용한다.

관측 누락은 BLOCKED/EVIDENCE_INSUFFICIENT, 관측 불일치는 FAIL. 합성 부정 시험 36개 중 36개를 탐지했다. `generator-final-observations.json`에 변조별 결과가 있다. 이 PASS는 관측 일관성 검사이며 U-28의 기존 부분 판정이나 제품 AC를 승격하지 않는다.

## v2 자체 진단 정정

run01에서 ctypes BY_HANDLE_FILE_INFORMATION의 FILETIME을 uint64로 표현해 ABI 정렬이 잘못된 것을 발견했다. run01 결과는 `runs/run01/`에 보존하며 handle identity 증거로 사용하지 않는다. FILETIME DWORD 두 개로 수정한 뒤 sizeof=52, volume serial 일치, stat inode 일치를 검사한 run02만 최종 결과에 사용했다. 이는 별도 독립 검토자의 검수가 아니라 같은 작업 내 진단 수정이다.

COM-AC12의 정확한 정의는 누락/파싱 실패/미지원의 별도 상태이다. 승인 replay는 COM-AC07에 연결하며 JSON 최종 mapping에서 수정했다.


## 후속 게시 안내

사용자 요청에 따른 비식별 게시 사본이다. 본문의 GitHub/Notion 변경 없음은 기술 검증 당시 상태이며 이번 후속 게시를 포함하지 않는다. 계정·절대 경로 및 Workshop 루트명은 치환했고 원본은 로컬과 기존 고정 commit에 유지했다. 대용량 JSON은 동명 entry JSON의 parts를 순서대로 연결해서 읽는다. 원본 SHA256와 게시본 SHA256는 구분하며 publication-index.json과 게시본 evidence-sha256.txt를 참조한다. references/ Notion 전체 스냅샷 및 binary fixture DB는 로컬에만 보존하며 source-catalog.json의 Notion URL과 독립 스크립트로 확인한다.
