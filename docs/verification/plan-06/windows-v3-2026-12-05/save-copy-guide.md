# TV3-04 테스트 Save 복사본 준비 안내

현재 지정·승인된 실제 Save 복사본이 없으므로 실제 DSON 읽기는 NOT_RUN이다. 활성 Save 위치를 자동 탐색하거나 파일을 읽지 않았다. SYN0 모델 결과는 DSON decode 성공으로 사용하지 않는다.

1. 사용자가 게임 안에서 테스트 전용 슬롯을 선택한다. 실제 진행 슬롯 대신 버려도 되는 슬롯을 사용하고, 슬롯 이름/번호·게임 build·DLC·언어·시험할 상태만 기록한다. 새 슬롯 생성이나 게임 실행은 사용자가 별도로 승인한 범위에서 직접 수행한다.
2. 보유 영웅/클래스와 사망·해고 상태를 화면에서 확인하고 필요한 부분만 캡처한다. 계정명·가문명·개인 메모 등은 캡처에서 제외한다. 화면 캡처와 파일 해시는 같은 시점에 대응해야 한다.
3. 정상 저장을 마친 후 게임을 완전히 종료하고 관련 게임 프로세스가 종료됐는지 확인한다. Steam Cloud 동기화가 진행 중이면 완료를 기다린다. Cloud 설정은 바꾸지 않는다. 게임 또는 동기화가 파일을 쓰는 동안 복사하지 않는다.
4. 사용자가 알고 있는 해당 테스트 슬롯 디렉터리를 직접 지정한다. 에이전트는 자동 탐색하지 않는다. 별도의 새 시험 폴더를 선택한다. 게임·Steam userdata·Workshop·기존 모드·활성 Save 밖이어야 하며 junction/symlink/reparse 없는 일반 폴더를 사용한다. 원본 폴더 이동/이름 변경/권한 변경은 하지 않는다.
5. 처음에는 파일명/크기 목록만 확인한다. DSON 후보는 persist.roster.json, persist.estate.json, persist.game.json 등 persist.*.json일 수 있으나 확장자만으로 JSON/DSON이라고 확정하지 않는다. 실제 존재하는 이름과 header로 확인한다. roster와 슬롯/클래스 문맥에 필요한 파일만 우선 선정한다. 전체 Steam userdata, 계정 설정, 로그·스크린샷·다른 슬롯은 제외한다. 파일 내부 필드를 임의 삭제해 DSON 구조를 훼손하지 않는다. 민감한 경우 실제 슬롯 대신 새 테스트 슬롯을 사용한다.
6. 아래 스크립트에 원본 테스트 슬롯, 새 목적지, 사용자가 선정한 파일명 배열을 명시한다. 스크립트는 자동 탐색하지 않으며 reparse·하위 경로·덮어쓰기를 거부하고 복사 전/후 원본 및 복사본 SHA256/크기를 대조한다. 원본 파일은 수정하지 않는다.

```powershell
$sourceSlot = '사용자가 지정한 테스트 슬롯 절대 경로'
$copyRoot = '게임과 독립된 새 시험 폴더 절대 경로'
$selectedNames = @('persist.roster.json') # 실제 존재하는 필요한 파일만 사용자 선택
$protectedRoots = @('게임 루트 절대 경로','모드 루트 절대 경로','Workshop 루트 절대 경로','Save 루트 절대 경로') # 실제 모든 보호 루트를 지정
& '.\copy_test_save.ps1' -SourceSlot $sourceSlot -Destination $copyRoot -Names $selectedNames -ProtectedRoots $protectedRoots
```

원본과 복사본 hash가 같고 원본의 복사 전/후 hash가 같아야 한다. 실패하면 검증을 중지하고 원본을 그대로 둔다. 생성된 copy-manifest.json은 로컬 보관하고 외부 게시 전 절대 경로를 제거한다. 필요한 추가 파일은 실제 구조를 본 후 별도 선정한다.

7. 사용자에게 필요한 입력은 시험 복사본 경로, 읽기 전용 분석 허용 파일 목록, manifest, 슬롯/build/DLC/언어 및 위 화면 대응 자료다. 복사본 읽기를 명시 승인한 뒤에만 분석한다. 복사본 수정·활성 Save 덮어쓰기·Cloud 설정 변경은 승인 범위에 포함되지 않는다.

후속 읽기 전용 시험: 실제 signature/64B header 가설, Meta1·Meta2·Data 경계/타입/문맥, 중복/손상/미지원 형식 거부, roster identity/class hash 후보·충돌 UNKNOWN, 보유/사망/해고 구분, 슬롯 변경 시 stale snapshot 거부, 읽기 실패와 빈 roster/필터 해제 구분. 실제 화면 대조는 별도 게임 실행 승인 후 수행한다. 외부 decoder 사용 시 권리 확인이 먼저다. TV-D09/TV-H07/HL-007 및 U-17~20의 제품 AC는 계속 NOT_RUN이다.


## 후속 게시 안내

사용자가 승인한 후속 비식별 증거 게시 사본. 원문의 게시/commit/Notion 변경 없음 또는 미승인 표시는 기술 검증 종료 당시 상태이며 이번 후속 게시를 포함하지 않는다. 원본 및 local_source_sha256은 로컬 원본 기준, 게시본 SHA256은 evidence-sha256.txt 기준이다. 비식별 source는 보관용이며 이 형태로 재실행하지 않았다. 위험7개 OPEN, 제품 AC/TV NOT_RUN, PLAN-06-10 미완료 및 쓰기/Export 게이트 유지. 큰 배열이 ordered_array_parts 객체이면 parts를 순서대로 연결한다. Notion 전체 스냅샷은 source-catalog.json의 원문 URL로 확인한다.
