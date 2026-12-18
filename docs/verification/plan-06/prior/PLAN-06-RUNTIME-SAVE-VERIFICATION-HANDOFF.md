# PLAN-06 기술 위험 검증 인계 — RUNTIME / SAVE

2026-12-05 KST. 후속 담당 PLAN07. 제품 구현 요청이 아닌 격리 기술 검증 요청. 기존 REQ-HERO-VIEWER-001 / COMMON-HERO-001 / SDD-HERO-LIST-001 / REQ-HERO-SKIN-001 유지. 원본 게임·모드·Save 읽기 전용, 실제 게임 설치 경로와 활성 프로필을 변경하지 않는다. 외부 프로그램 코드 복제/이관/배포 금지, 적법하게 사용 가능한 독립 구현 또는 승인된 실행 환경만 검증. 코드 변경이나 제품 AC 완료 처리는 별도 승인.

## RISK-RUNTIME
- 입력: 2.1.25 및 2.1.27 각각 출처와 상대 경로가 보존된 `.skel`, `.atlas`, 대응 PNG 및 관련 `.art.darkest`, FX/공용 FX. 커스텀 Spine, PNG-only skin, 복수 atlas page가 있다면 별도 표본. 각 입력 SHA256 기록.
- RT-01: 버전별 실제 skeleton 구조 및 animation 목록/길이, bone/slot/IK/mesh/attachment 파싱. 지원 외 버전과 절단 파일 거부. 헤더 확인만으로 파싱/재생 성공 금지.
- RT-02: 15개 클래스 표본의 Action→실제 Animation→선택 skin의 body resource binding. 이름만으로 action=animation 가정 금지. 120개 art motion token과 97개 performer FX token 로컬 쌍은 기존 정적 관측. targchestfx 41건(blood_splatter/mark_target) 공용 리소스 근거 확인, 누락과 미확인 구분.
- RT-03: bounty_hunter attack_axe A/B/C 771×536 선언 vs 785×536 PNG, grave_robber attack_fade C / attack_throw C 593×480 vs 593×479. 회전 보정된 region 사각형은 현재 검사에서 실제 PNG 범위 내. 실제 UV/메시/이미지 오프셋/재생 비교, 임의 수정 금지. leper body hew PNG 후보 누락을 fx 동명 파일로 대체 금지. `新建文件夹`의 별도 arbalest walk 세트는 등록/출처 확인 없이 자동 연결 금지.
- RT-04: 실제 렌더링 증거(시간별 스크린샷 및 관측), play/pause/stop/reset/loop/speed/seek/step, skin switch, bone overlay, FX timing/placement/sync, flip/pan/zoom. 정상/누락/잘못된 texture/버전/다중 page. 시간 기반 step; Vector Phase 1 제외. 실제 재생과 병합 가능 여부 독립 기록.
- RT-05: Windows 목표 Python/PySide6/QWebEngineView 후보, GPU/WebGL 및 software fallback 실제 환경 기록. 반복 load/release, view switch/종료, GPU/CPU/memory/handle 수, 성능 기준 미확정이면 관측만 기록. 외부 코드/Spine Runtime 권리 및 정확한 버전 라이선스 별도 확인. 기존 TV-D08/RES-AC08, HS-TV-10/12~20, REQ-HERO-050~052/060~061 연결. Runtime 제품 PASS 금지 unless 실제 실행·증거·사용자 승인 충족.

## RISK-SAVE
- 입력: 사용자가 명시 선택한 테스트용 프로필의 별도 복사본. 게임이 쓰는 동안 복사하지 말고 소스 일관성 및 복사 전후 해시 확인. `persist.roster.json`, 관련 game/town/raid 등은 실제 필요 확인 후 최소 수집. 계정 경로·프로필 이름·캐릭터명 등 식별값 로그/공유에서 제거. 활성 세이브 직접 수정/업로드/게임 적용 금지.
- SV-01: 실제 파일 signature/format 구분 (확장자만으로 JSON 판단 금지). 공개 역공학 문서는 DSON 64-byte header, Meta1/Meta2/data, little-endian, 이름 해시, context-dependent types를 설명. 손상 offset/count/문자열, 중복 필드, 미지원 타입/버전, 자원 제한을 확인. 실제 DSON decode를 합성 envelope 검사로 대체 금지. decoder/외부 코드 권리 확인.
- SV-02: 실제 roster 객체 경로, character identity와 class hash 해석을 원시 파일 및 게임 화면과 대조. 문자열 해시 단독으로 source winner 선택 금지. 같은 class hash의 복수 출처/해시 충돌/미등록 mod class는 후보 또는 UNKNOWN. 스캔 데이터 revision과 Save snapshot 식별 분리.
- SV-03: 현재 보유, 동일 클래스 복수, 사망·해고·과거, 미확인 상태를 실제 시험 프로필과 대조. D-04/HL-007 현재 보유 클래스만 중복 제거해 표시, 출처 불명 및 파싱 실패를 안내하고 필터 해제 선택. 미확인 상태를 보유/미보유로 추정 금지. 저장값과 가상 HeroBuild 값 분리.
- SV-04: profile slot 전환, stale snapshot, 부분 파일/게임 실행 중 갱신 불일치, 읽기 실패, 잘못된 경로. 원본 SHA256 불변 확인. Save 쓰기 API 없음, MCP 기본 제외. TV-D09/TV-H07/HV-TECH-008 및 HL-007 연결.

## 결과 제출
각 항목 ID, 환경(버전/OS/GPU/파일시스템), 입력 SHA256 및 상대경로, 명령, 기대/관측, 증거 파일, PASS/FAIL/PARTIAL/NOT_RUN/BLOCKED, 잔여 제한을 작성. 실제 플레이·재생·디코딩 여부 명시. 개인 식별값 및 원본 파일 내용은 공유하지 않는다. 테스트 결과는 제품 수락/사용자 위험 해제 승인과 구분. PLAN-06-10 보류.

공개 참고: https://en.esotericsoftware.com/spine-atlas-format ; https://github.com/robojumper/DarkestDungeonSaveEditor/blob/master/docs/dson.md ; https://en.esotericsoftware.com/spine-runtimes-license (정확한 적용 버전의 계약은 별도 확인).
