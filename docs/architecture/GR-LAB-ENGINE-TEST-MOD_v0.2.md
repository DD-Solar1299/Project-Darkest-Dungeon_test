# GR-LAB v0.2 — 사용자 실측 반영 및 스킬 해금 편의 수정

2026-12-09 KST. v0.1의 사용자 실측을 추가 기록하고 v0.2 시험 모드 5개 생성. 기존 GR v0.6 규칙 문서 및 과거 실측 기록은 보존. 제품 코드/SDD/REQ/AC/TV/필수 계산·Export 게이트 변경 없음.

## 사용자 실측 (v0.1)
- 사용자 직접 옛길 실험: A~E 5개 모드의 최대 HP·무기 피해량이 각 설정과 일치했다고 보고. 개별 수치 캡처, 빌드, 반복 횟수는 미제공. 로컬 인식/기본 능력치 부분 스모크 USER_REPORTED_PARTIAL_PASS_V01 5건. 전체 스킬/애니메이션/전투 스모크와 D/E 동시 로드 우선권은 미검증.
- A 신앙의 방패 HP +10% 단일 적용: 예상값과 일치(기본 100→110에 해당). USER_REPORTED_PASS_V01 1건. 복수 Buff 합산/반올림/중첩 공식은 입증하지 않음.
- project.xml ModDataPath 변경 없이 로컬 정상 작동, 다른 모드도 경로 불일치 상태 정상이라는 사용자 보고. 로컬 실행 지침의 경로 수정 및 매니페스트 재생성은 필수가 아니라 필요 시 선택. 공식 업로더 동작은 미검증.
- 사용자 요청: 테스트 환경 부족, 전투 반복 및 미해금 스킬로 시험 부담. 추가 INT 실측은 DEFERRED_NOT_VERIFIED로 보류하고 다른 작업 진행 가능. 운영상 모드 기본 정상으로 관리하되 검증하지 않은 공식까지 PASS_RUNTIME으로 기록하지 않음.

## v0.2 수정
- A~E crusader.info.darkest의 generation.number_of_random_combat_skills 4→7, skill_selection.number_of_selected_combat_skills_max 4→7. 모든 7개 전투 스킬의 초기 해금/선택을 목표. 야영 스킬, 장비·스킬 강화 등급 및 INT 실험 수치 변경 없음.
- v0.1 A~C 복수 generation_guaranteed 플래그를 제거하고 smite 등급 0 한 개만 유지. [공식 모딩 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757)의 단일 보장 스킬 설명 및 [커뮤니티 테스트 방법](https://steamcommunity.com/sharedfiles/filedetails/?id=2921804648)의 생성/선택 수 7 사례 참고. 실제 v0.2 엔진 인식/해금은 미확인.
- 기존 옛길 시작 레이널드의 스킬은 초기 세이브에서 고정될 수 있음([Old Road wiki](https://darkestdungeon.wiki.gg/wiki/Old_road)). 신규 모집 성전사에서 우선 확인. 옛길 즉시 해금까지 필요한 경우 사용자 소유 scripts/starting_save/persist.roster.json 및 persist.upgrades.json의 원문 확인 후 별도 테스트용 오버레이 검토. 실제 세이브 및 원본 수정 금지. 별도 연습 전투/Encounter 제어기는 이번 범위 제외.
- 생성기/검사기/매니페스트/README/실측 CSV 개정. 정적 검사 63/63 PASS_STATIC(이전 48 + 각 모드 생성 수/선택 수/단일 보장 플래그 15). 신규 정의 Buff 17, Effect 14, 175 스킬 레코드. D/E 간 HP 외 차이 없음. 원본 변경 없음.
- DD1_GR_Test_Lab_v0.2.zip, 26파일, CRC 정상, SHA256 68125ac5b45f229fd5b6f1155423fb7dba7b2a25d561631bd4e94cabedc84f52. runtime_cases.csv 48행: 사용자 보고 부분 스모크 5, 사용자 보고 단일 HP 시험 1, 기존 미실측 37 보류, v0.2 해금 시험 5 NOT_RUN_V02. 실제 제품 및 게임 원본/파생 모드 ZIP은 GitHub 미커밋.
- v0.2는 격리 테스트 캠페인 전용. v0.1과 동시 설치/활성화 금지; 기존 실험 모드 백업 후 새 사본으로 교체, 일반 캠페인에서 활성화 금지. INT-05 예외 5건 및 필수 계산 규칙 게이트 유지. 사용자 실측은 증거 수준을 구분하고 해당 범위만 반영. Codex 사용은 필수 아님.
