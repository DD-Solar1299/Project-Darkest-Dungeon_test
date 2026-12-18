# PLAN-06 — RISK-PACKAGE 검증 인계서

2026-12-05 / 독립 기술 검증 후속 요청 / 제품 구현 및 PLAN-06-10 보류

## 기준 및 보호 조건

- PLAN-06-09, PLAN-03-10, PLAN-02-08 D06/D07, SDD-WORK-001, REQ-EDIT-001, SDD-MOD-BUILDER-001 (MB-02/05/07/10/12/15/16/20), REQ-HERO-SKIN-001 (HS-TV-43/44/57/60), SAFE-AC01~08. 기존 7 위험 OPEN, RISK-WRITE 게이트 유지.
- 원본 게임/모드/Save/Workshop 읽기 전용. 실험용 복사본·격리된 테스트 설치/프로필·사용자 승인된 분리 목적지에 한해서만 시험한다. 실제 원본 또는 사용자 저장 데이터를 변경하지 않는다. Steam 업로드 및 자동 설치/활성화 금지. 타 도구 코드 복사 및 재배포 금지.
- 기존 전체 snapshot+journal+pointer Workspace 계약은 유지한다. Export 기존 디렉터리 교체 방식은 별도 실증 필요. 동일 볼륨이라고 폴더 전체 교체가 원자적이라고 가정하지 않는다.

## 현행 증거 및 한계

Linux 6.18.64, Python 3.13.5에서 독립 진단 14/14 PASS. 첨부 heroes.zip 2,510 entries, project.xml/modfiles.txt/manifest.json 없음. 성전사 info/art/idle skel/atlas/A-slot PNG 5개 242,316 bytes를 일시 복사해 SHA-256/상대 경로 재검사했다. 입력 ZIP 전후 SHA-256 f5f72f731335f196379a46f964a7f453741e7f8d4225e666a9905f9971f0bdf8. 실제 게임용 모드는 생성하지 않았다. manifest path+size는 합성 in-memory 형식, XML은 probe_metadata라는 합성 스키마, 내부 JSON inventory는 진단 자료다. 실제 필드 및 manifest 노출 규칙은 미검증. 실제 record 단위 패키징/게임 인식/Windows ACL/ENOSPC/권한 승인 서비스/강제 종료 복구는 NOT_RUN. 이전 정상본 보호 시험은 오류 주입 및 순차 rename 복원 사례에 한정.

실행: `python plan06_package_probe.py --heroes-zip <read-only heroes.zip> > plan06_package_results.json` (Python 및 defusedxml 필요, temp fixture만 작성).

## 실제 후속 시험

| 기존 추적 ID | 시험과 통과 조건 |
|---|---|
| P1-TV-PACKAGE / MB-12 / HS-TV-57 | 실제 대상 게임/공식 매니저 build 기록. 공식 uploader의 sample_project.xml 및 최소 정상 로컬 모드, Workshop 모드에서 실제 root/필수 필드/인코딩/값 형식 비교. 비공식 manifest나 앱 내부 JSON과 게임 메타데이터 분리. 누락/손상/중복 제목/식별자 및 새 팩 vs 업데이트 조건을 실험. 기존 Workshop ID의 재사용·발급·업로드는 시험에서 제외. |
| HS-TV-44 / MB-02/10 | 실제 modfiles.txt 표본의 path/size/메타데이터 포함·제외·self reference·누락/추가/중복/대소문자·공백·한글·동일 크기 변조를 분리하여 관측. 모드 노출 여부 및 파일 인식은 실제 엔진 결과로 기록. 앱 자체 SHA-256 검증과 엔진 manifest 정책을 분리. |
| MB-02/05/07 / HS-TV-43 | 완전한 영웅/스킨/효과/번역 등 최소 패키지별 필요한 파일과 레코드 단위 경계를 증명. Base 제공/외부 의존/내부 포함/선택 의존을 분리. 필수 참조 누락/불명/충돌/버전 불일치, DLC 비활성, 누락된 FX/texture, 순환 후보 시험. 자동 의존 복사나 우선권 결정 금지. |
| MB-15/16/20 / SAFE-AC03/04/08 | 직접 Export 및 Mod Builder 전달이 동일 최종 Validation/권한 검증을 거치는지 확인. revision/파일 hash/검증 규칙/의존/목적지/기존 출력 변경 후 stale 승인 거부, 승인 scope·만료·재사용 차단. 필수 FAIL/UNKNOWN 차단. 실제 통합 테스트 전 PASS 금지. |
| SAFE-AC01/02/05/06 / HS-20 | 별도 NTFS 목적지. 중첩 보호 루트/UNC/device/예약명/case collision/파일-폴더 충돌/ADS/경로 교체/링크 및 Windows handle identity/lock 검사. 실제 제품 안전 게이트 전 쓰기 금지. 권한·디스크·백업 오류 및 staged copy/publish 전후 강제 프로세스 종료, 중단 후 복구/멱등, 이전 정상 출력 hash 불변. 강제 종료와 실제 전원 장애를 구분. 위험한 시스템 디스크 고갈 또는 실전원 차단 금지. |
| HS-TV-60 / P1-TV-PACKAGE / MB-16 | 사용자가 통제하는 격리 테스트 설치에서 정상·불완전 패키지를 비교. 파일 생성 성공 / 공식 매니저 목록 인식 / 사용자 수동 활성화 / 게임 내 적용의 네 단계별 evidence 기록. 게임을 실행하지 않았으면 후자 NOT_RUN. 실제 게임 인식 전 게임 호환 성공 표시 금지. |

## 반환 형식

시험 ID, 환경/게임 및 매니저 버전, 입력 fixture hash, 명령/재현 절차, 예상, 관측, 판정(PASS/FAIL/PARTIAL/NOT_RUN/BLOCKED), 기존 정상본·원본 hash, 증거 경로 및 차단 기능. 권한·디스크·장애 시험은 실측과 모의를 구분. 위험 해제는 제품 AC/TV 결과 및 사용자 승인 이후. 최종 검수 및 제품 구현은 이번 작업에 포함되지 않는다.

## 외부 근거

- Red Hook 공식 모딩 가이드: https://steamcommunity.com/sharedfiles/filedetails/?id=819597757 — 상대 경로 유지, 기존 uploader sample_project.xml 및 업로드 ID 관련 설명. 구형 가이드로 최신 매니저 필수 필드 증명 아님.
- 2026-09-15 공식 매니저 베타 공지 검색 결과: https://store.steampowered.com/oldnews/?appgroupname=Darkest+Dungeon&appids=262060&feed=steam_community_announcements — project.xml/필수 값 부재 시 매니저 인식 실패 가능. 실제 필수 값 목록 미확인. 공지 원문 해당 항목 접근 제한.
- 2026-12-01 출시 공지: https://steamcommunity.com/app/262060/announcements/?l=koreana — 정식 출시. 최신 quick-start 본문 접근 실패: https://steamcommunity.com/sharedfiles/filedetails/?id=3823164126.
