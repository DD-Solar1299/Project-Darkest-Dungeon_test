# TV3-05 Localization 및 Compiler

실측 파일·지문·PE 직접 의존성·batch 본문은 static-local-analysis-v3.json에 있다. 설치 트리에서 독립 localization.exe는 발견하지 못했다. localization.bat14개는 오래된 상대 경로의 compiler를 참조한다. uploader는 존재하지만 파일명만으로 현재 컴파일 경로/입출력 계약을 확정하지 않는다. 도구 실행·설치 없음.

공식 가이드는 uploader 경유 컴파일과 batch 경유 legacy .loc 생성, dont_submit 경로를 설명한다. 해당 legacy 동작을 현재 LOC2 손실 없는 왕복이나 네트워크 비접속 보장으로 일반화하지 않는다. 가이드의 게임 폴더 직접 복사 절차는 이번 원본 RO 계약에 맞지 않으므로 실행하지 않는다. [공식 모딩 가이드의 Strings and Localization](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757).

## 실행 전 확보할 계약

정확한 공식 compiler 파일/버전/출처/지문, 직접·동적 의존성, 작업 디렉터리, 입력 탐색 범위, 출력/덮어쓰기 위치, Steam 접근·uploader 부수효과·자식 프로세스를 확인해야 한다. 현재 batch는 START를 사용하므로 부모 종료를 완료로 간주할 수 없다. 실제 도구는 복사본/새 출력만 쓰도록 보장 가능한 승인된 격리 환경에서만 실행한다. 게임/모드 원본을 CWD 또는 출력으로 지정하지 않는다. 누락 파일을 자동 다운로드하지 않는다.

실행 승인은 user-action-required.md A4에 통합했다. 이 승인은 게임 표시 승인과 별개다. input/output/cache/home/temp가 보호 원본과 겹치지 않는지 검토하고, 기존 정상본 지문을 기록한 뒤 새 비어 있는 출력에서 실행한다. 출력 경로를 확정할 수 없으면 실행하지 않는다. 실행 로그·환경·명령·자식 종료·출력 inventory·입력 전후 SHA256을 수집한다.

## 분리된 시험과 이번 결과

| 단계 | 이번 상태 | 근거/다음 조건 |
| --- | --- | --- |
| 무변경 byte-copy | 실제 실행 완료, 27/27 byte/hash 동등 | V3-L01; compiler 실행이나 format 의미를 증명하지 않음 |
| no-op compiler | NOT_RUN | compiler/출력 계약·실행 승인 필요 |
| 사용자 선택 수정 roundtrip | NOT_RUN | Hash/ID/flags/group/control 및 unknown 보존을 먼저 확정 |
| 실제 게임 표시 | NOT_RUN | 승인된 격리 프로필/게임 실행과 화면 비교 필요 |

기존 LOC/LOC227개, XML10개, row29,284개, UTF8 strict 실패62개는 재사용하고 해당 파일 지문을 다시 확인했다. 실패62개는 실제 바이트의 offset/length/flags/SHA256·비ASCII/제어바이트 분포를 새로 기록했다. 손상으로 자동 분류하지 않는다. 현재 XML의 고유 ID9,274개와 binary hash 후보에 FNV1a/DJB2/SDBM을 적용한 단순 상관 시험은 각각 일치0개였다. case/접두어/다른 hash 알고리즘의 가능성은 열려 있으며 선택한3종만 배제하는 제한된 근거다. 실제 Hash/ID 매핑은 UNKNOWN이다.

flags0/256과 group index/range는 기존 구조 가설이며 binary colour/control 의미를 확정하지 못했다. raw/alias/gap/tail은 원본 bytes를 보존하고 의미 미확인 영역 수정은 차단한다. 무변경 복사의 동등성은 선택 편집 시 비선택 원문이 보존된다는 증거가 아니다. 지원 format을 명시적으로 선택하고 잘못된 LOC2를 LOC로 재해석하는 fallback을 금지한 V2-LOC03 증거를 재사용한다. 미지원/미복원/미확인 의미의 게임용 LOC2 생성·수정 차단 유지. TV-D06/LDB-AC01~08 제품 NOT_RUN, RISK-LOC2 OPEN.


## 후속 게시 안내

사용자가 승인한 후속 비식별 증거 게시 사본. 원문의 게시/commit/Notion 변경 없음 또는 미승인 표시는 기술 검증 종료 당시 상태이며 이번 후속 게시를 포함하지 않는다. 원본 및 local_source_sha256은 로컬 원본 기준, 게시본 SHA256은 evidence-sha256.txt 기준이다. 비식별 source는 보관용이며 이 형태로 재실행하지 않았다. 위험7개 OPEN, 제품 AC/TV NOT_RUN, PLAN-06-10 미완료 및 쓰기/Export 게이트 유지. 큰 배열이 ordered_array_parts 객체이면 parts를 순서대로 연결한다. Notion 전체 스냅샷은 source-catalog.json의 원문 URL로 확인한다.
