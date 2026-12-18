# PLAN-06 2차 기술 검증

작성 시각 2026-12-05T13:35:54.269800+09:00. 제품 구현 없이 기존 자료 보정 및 독립 fixture 검증을 수행했다. 같은 작업에서 작성한 진단의 자체 검증이며 별도 독립 검토자의 승인으로 주장하지 않는다.

## 기존 결과 및 신규 집계

| 분모 | PASS | PARTIAL | BLOCKED |
| --- | ---: | ---: | ---: |
| 기존 원본 239 | 14 | 9 | 216 |
| 보정 기존 239 | 12 | 11 | 216 |
| 신규 시도 37 | 34 | 3 | 0 |
| 신규 미시도 차단 8 | 0 | 0 | 8 |

기존 그룹 PARTIAL 12 / BLOCKED 17 유지. 신규 독립 PASS를 기존 BLOCKED나 제품 AC로 대체하지 않았다. combined 집계는 JSON에만 별도 제공하며 AC 통과율로 해석하지 않는다. 제품 AC 및 TV 전부 NOT_RUN, 7개 위험 전부 OPEN, PLAN-06-10 미완료, 기존 쓰기/Export 게이트 유지.

## 원본 및 환경 확인

AGENTS.md, ENV-06/07, Notion PLAN-06/06-02~07/06-09, PLAN-02-08, PLAN-03-10, SDD-WORK/REQ-EDIT/API-COM을 필요한 범위에서 조회했다. 조회 JSON과 텍스트를 references/에 보존했다. 고정 Windows 게시 증거 31/31 Git blob 일치. 원래 통합 bundle 14개 blob 및 SHA256을 생성기 실행 시 재계산했다. 기존 105개 파일 전후 hash 동일=True. Git checkout head `c5086a6ff21a96d7f8d4763c77a6007b1b754643`, status `## chore/sdd-v1-environment...origin/chore/sdd-v1-environment`. 저장소는 읽기 전용으로 사용했으며 commit/push/merge/원격 문서 수정 없음.

Windows 11 / Python 3.14.10 / SQLite 3.50.4 / 기존 PySide6 6.11.3. 설치·외부 코드·권한 변경 없음. fixture의 실제 GetVolumePathNameW/GetVolumeInformationW 결과는 C: NTFS. 올바른 Win32 구조체 sizeof=52, handle volume serial 및 stat inode 교차 검사. OS sandbox 임시 폴더에만 시험 파일을 작성하고 결과를 새 로컬 v2 폴더로 복사했다. 새로 실제 읽은 입력 801개 모두 SHA256 전후 동일. 이는 읽은 부분집합 증거이며 전체 게임/Workshop/Save 무결성 주장이 아니다. 활성 Save는 접근하지 않았다.

## 판정 생성기

고정 PASS/고정 관측 문구를 독립 모듈에서 제거했다. 관측 누락 BLOCKED, 불일치 FAIL. 36개 누락·변조 부정 시험 모두 탐지. snapshot 실제 observed는 old/new와 두 파일 세대값으로 집계. binding_rows 120행/302참조, 후보 261/미발견 41로 집계했다. 미발견 41은 기존 후보 검색 규칙에서 공용 FX를 못 찾은 사례이며 실제 파일 부재나 engine binding 실패를 의미하지 않는다. 정확한 차이는 review-corrections.md와 generator-final-observations.json 참조.

## IDENTITY 및 승인/Validation

V2-ID01~04: 독립 SQLite authority-map miniature에서 출처/문맥별 별도 UUID, revision/FileRef 분리, 재연결·재정렬 후 유지, 명시 이동 유지/복제 분리, 모호 후보 UNKNOWN, tombstone 및 backup/restore, favorite/Workspace 링크 유지, acquisition rollback/retry/중복 operation 거부를 관측했다. 실제 identity_map/cache/registry 서비스 수락이 아니다.

V2-AP01~02: revision/generation/payload/목적/목적지/기존 출력/scope/ruleset/의존성 지문 변경, 만료/동시 요청/토큰 replay/동일 operation 재실행 거부와 완료 receipt 조회를 분리했다. V2-VAL01은 SAVE_BLOCK/EXPORT_BLOCK 및 필수 UNKNOWN/NOT_RUN의 차단, 가상 build 모델의 보호 파일/registry hash 불변을 확인했다. Workspace·직접 Export·Mod Builder·MCP 제품 효과는 V2-B08로 별도 BLOCKED.

V2-VAL02는 scope/mandatory/blocking_policy/verification/severity를 독립 필드로 다루는 16행 축소 행렬을 추가했다. severity가 WARNING이어도 필수 SAVE_BLOCK/EXPORT_BLOCK의 FAIL/UNKNOWN/NOT_RUN은 해당 효과를 차단한다. N/A 근거 누락은 허용하지 않으며 snapshot/index/ruleset/scope/의존성/manifest 지문 변경에 따른 report stale도 검사했다. 구체 제품 rule catalog를 확정하거나 제품 Validation을 대체하지 않는다.

## Windows 경로·저장·복구·잠금

V2-WIN01~05: fixture NTFS/handle/parent identity, 보호 경로 중첩/traversal/UNC/device/예약명/ADS/case/file-folder 충돌을 축소 검사했다. ADS는 fixture만 작성했으며 UNC/device/예약명 실제 시스템 대상은 열지 않았다. 중간 directory를 바꾼 뒤 열린 handle과 새 경로 identity 차이를 관측했다. 이는 모든 경합 interleaving에 대한 안전 증명은 아니다.

Symlink WinError 1314, junction access denied, hardlink WinError 5로 생성 실패. 권한 또는 sandbox 영향 원인 분리는 미확정이며 제한 우회하지 않았다. V2-WIN02는 held 교체 실패/정상본 hash 불변, released 교체 성공의 대조군을 확보했다. 해당 범위에서 share-denial 해석을 뒷받침하지만 기존 U-08을 소급 PASS로 바꾸지 않는다.

V2-TX01은 journal/pointer/manifest 누락·손상·불일치의 RO 및 반복 판정 멱등성을 확인했다. V2-TX02는 ENOSPC/EACCES/백업 실패/응답 유실을 주입했으며 실제 ACL/디스크 고갈이 아니다. V2-TX03은 외부 Popen.kill로 staging child를 종료하고 이전 pointer 불변을 확인했다. 기존 os._exit 6개 checkpoint, 실제 전원 장애와 구분한다. V2-TX04는 writer 소유자 강제 종료 후 byte-range lock 재획득, V2-TX05는 miniature lease 유지 중 GC 보류/해제 후 삭제, V2-TX06은 SQLite refresh rollback→INDEX_PENDING/stale→재연결 재요청을 관측했다.

V2-REC02는 가상 clock의 60초 경계/OFF, frozen/current generation, dirty 유지, newer draft 보존/stale base, retention 5/10/20/OFF와 보호 참조 제외, 복원 시 신규 revision, 삭제 미승인 보존/승인 후 제거를 시험했다. 실제 scheduler·서비스·UI는 NOT_RUN. 전체 immutable snapshot + durable journal + revision pointer 채택은 유지한다. durable flush/전원 장애 및 실제 제품 recovery는 미검증이다.

보완 시험 V2-WR01은 별도 프로세스의 Windows 공유 byte-range reader lease를 유지하는 동안 exclusive GC claim이 실패하고, 해제 후 획득 및 fixture 삭제가 성공하는 것을 관측했다. V2-WR02는 실제 임시 journal/pointer/manifest 파일의 누락·JSON 손상·snapshot hash 불일치·불일치 상태를 읽어 RO로 판정하고 3회 반복 결과 및 이전 정상본 SHA256 불변을 확인했다. 이것도 제품 복구 서비스나 전원 내구성 수락이 아니다.

## LOC2

기존 표본 27개(LOC2 26, LOC 1)와 XML 10개를 재사용해 읽기 전용 분석했다. 언어/출처/확장자는 기록했으며 명시적 format version은 UNKNOWN이다. 27/27은 독립 구조 가설의 header/section/alignment/hash group/value-list/string length 범위 검사에 맞았다. 원문 prefix/raw/flags digest를 기록했다. 관측 gap/tail/alias는 이 표본 가설에서 0이며 지원 의미를 확정하지 않는다.

strict UTF8에 실패한 raw ordinal 62개를 관측했다. binary colour/opaque sequence 등 해석은 UNKNOWN; 대체 문자로 재인코딩하지 않았다. XML 중복 ID/언어별 다중 대사·보호 토큰을 집계했다. 실제 hash→XML ID의 정확한 규칙과 미복원 ID는 UNKNOWN. V2-LOC02~03에서 합성 보호 토큰·충돌 후보·stale 작업/중복 ordinal 거부, 손상 구조 6종·gap/tail/alias/opaque bytes의 편집 차단을 검사했다. 손상 LOC2의 LOC fallback은 시도하지 않고 거부했다. 변경 대상 이외 raw bytes 보존은 합성 ordinal 변경까지만 검증했으며 실제 파일 수정·compiler roundtrip·게임 표시 증거는 없다. no-op byte 복사는 공식 roundtrip으로 계산하지 않는다. 원문 손실 위험으로 실제 편집/생성 차단 유지.

## PACKAGE

sample_project.xml 1개와 Workshop project.xml 4개를 비교했다. Workshop 표본의 PreviewIconFile/PublishedFileId 추가를 관측했으나 게임 필수 필드 규칙으로 승격하지 않았다. manifest 4개를 어휘/실경로/reparse 검사 후 읽었다. 집계 {'MATCH_SIZE': 710, 'SIZE_MISMATCH': 49, 'MISSING': 2}, self-reference 2건. 누락/크기 불일치/self-reference/중복의 개별 필드 분리; 이 표본의 중복·unsafe는 관측되지 않았다. path/size 가설이며 실제 엔진 필터 규칙은 UNKNOWN이다. 실제 표본 내용의 SHA256을 기록하고 동일 크기 합성 변조는 hash로 탐지했다.

게임 XML metadata와 프로그램 내부 SHA256 manifest를 분리했다. V2-PK02 독립 graph에서 누락/순환/외부 참조/미확인 규칙 차단, V2-PK03 신규 directory 게시와 기존 directory의 backup→publish 순차 처리·단계별 오류/복구를 분리했다. Workspace pointer 증거로 Export directory 교체를 대체하지 않았다. 비어 있지 않은 directory의 원자 교체/전원 내구성은 보장하지 않는다. 파일 생성, manager 인식, 활성화, 게임 적용은 별도이며 후 3단계 BLOCKED.

V2-PK04는 별도 synthetic manifest로 duplicate/missing/self-reference/크기 불일치의 분류를 확인하고 실제 임시 파일을 good→evil(동일 4 bytes)로 변경해 크기는 같지만 SHA256이 달라지는 것을 관측했다.

## RUNTIME

기존 header 411개 2.1.27/오류0, PNG 1443 decode 및 atlas 후보 결과를 재집계했다. blood_splatter 38/mark_target 3은 참조 수, filename 리소스 존재 및 실제 binding과 분리했다. atlas 크기 불일치 5개 및 leper hew texture 후보 미발견은 기존 asset 증거에 남아 있다. 최신 binding_rows의 hew 스켈레톤 후보와 atlas texture 후보 미발견은 서로 다른 검색이다. PNG-only 확인은 Spine render가 아니다.

QWebEngineView 정상 GPU 설정에서 import→QApplication→첫 view 생성은 관측했다. local HTML load 단계에서 exit 0x80000003. 다섯 회 반복/종료/WebGL/GPU/host 자원 수치는 미확보다. stdout/stderr/exit/stage 로그를 보존하고 PARTIAL/ENVIRONMENT_LIMIT로 기록했다. GPU나 Chromium sandbox를 끄지 않았다. 정확한 Spine 2.1.25/2.1.27 runtime 권리 확보 전 외부 runtime은 도입하지 않았다.

## SAVE 및 LOADORDER

V2-SV02~03은 SYN0 합성 envelope의 header/offset/count 6개 손상, hash 복수 후보 및 미등록 클래스 UNKNOWN, 보유/사망/해고 roster projection, slot 변경 시 stale snapshot 거부, read error와 empty/filter off 구분을 관측했다. 실제 DSON decoder나 실제 Save가 아니다. 승인된 테스트 Save 복사본 전까지 실제 decode/게임 화면 대조 BLOCKED.

V2-LO01에서 탐색/표시/계획/실제 활성/engine winner를 분리하고 동일 경로/다른 파일 동일 ID/언어별 Localization 후보를 구분했다. game-ab-matrix.json은 240개 계획 행(AB/BA×언어2×format5×DLC3×manifest4)이며 모두 NOT_RUN이다. 실제 winner는 UNKNOWN, 자동 설치/활성화/설정 변경 없음.

## 남은 차단 및 재현

blocker-register.json은 기존 차단과 신규 환경/자료/권리/승인 차단의 원인·재개 조건·기능을 사례별로 기록한다. WORKS01~08은 정확한 개별 정의를 추정하지 않았다. coverage-matrix.md와 traceability.json에 연결과 누락을 분리했다.

실행: 기존 verified venv의 `python -B -X utf8 probes_v2.py`, `supplemental_probe.py`, `webengine_probe.py`, 생성기 관측 재평가, `build_reports.py`. 모든 진단 source는 v2 폴더 안에 있으며 환경 경로는 로컬 전용이다. stdout을 PowerShell UTF8 Set-Content로 저장하고 sandbox temp 출력만 v2로 복사했다. 원본 GitHub/Notion 및 기존 로컬 증거는 변경하지 않았다. `evidence-sha256.txt`는 자기 자신 제외 제출 파일의 SHA256 목록이다.


## 후속 게시 안내

사용자 요청에 따른 비식별 게시 사본이다. 본문의 GitHub/Notion 변경 없음은 기술 검증 당시 상태이며 이번 후속 게시를 포함하지 않는다. 계정·절대 경로 및 Workshop 루트명은 치환했고 원본은 로컬과 기존 고정 commit에 유지했다. 대용량 JSON은 동명 entry JSON의 parts를 순서대로 연결해서 읽는다. 원본 SHA256와 게시본 SHA256는 구분하며 publication-index.json과 게시본 evidence-sha256.txt를 참조한다. references/ Notion 전체 스냅샷 및 binary fixture DB는 로컬에만 보존하며 source-catalog.json의 Notion URL과 독립 스크립트로 확인한다.
