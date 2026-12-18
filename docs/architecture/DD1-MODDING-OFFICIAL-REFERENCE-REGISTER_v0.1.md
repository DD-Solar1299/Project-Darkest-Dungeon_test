# DD1 모딩 공식·개발자·커뮤니티 참고자료 등록부 v0.1

2026-12-09 KST / Draft / DOCUMENTARY_EVIDENCE_ONLY. 모드 생성 규격 v0.3, GR-01~12, BM, MTL, AMM 및 제작자 가이드의 공동 연구 근거. 실제 게임·도구 실행 0건. 기존 필수 검증 게이트/SDD/코드 불변.

## 자료 등록

| ID | 출처 | 본문 확인 및 적용 |
| --- | --- | --- |
| MR-01 | [Red Hook 공식 모딩 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757) | 본문 확인. 2016~2017 역사적 문헌. 상대경로, DLC, 패키지, 현지화, Buff/Effect, 영웅, AI, 기벽, 장신구, 퀘스트 등. 현재 모든 엔진 기능을 망라하지 않음. |
| MR-02 | [Red Hook — Ode to Mods Update](https://www.darkestdungeon.com/news/darkest-dungeon-ode-to-mods-update/) | 본문 확인. 2026-11-04 신규 모딩 기능 개선 및 모더 협력 발표. |
| MR-03 | [개발 참여 모더의 변경사항 문서](https://docs.google.com/document/d/1zkAFFAiRS-q11wW06DiSHo5QSGyzACnXgr8CAxW1dfY/edit) | MR-02 공식 링크 확인. 본문/텍스트 export 접근 실패. 세부 필드 판정 보류. 사용자 제공 PDF/텍스트 확보 시 검토. |
| MR-04 | [공식 Mod Manager Guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3823164126) | [공식 출시 공지](https://steamcommunity.com/app/262060/announcements/)로 2026-12-01 Steam PC 출시 및 링크 확인. 가이드 본문 접근 실패. API/저장 형식/실효 로드 추정 금지. |
| MR-05 | [Sherin — How to test your mod](https://steamcommunity.com/sharedfiles/filedetails/?id=2921804648) | 본문 확인, 2025-10-23 업데이트. 별도 게임 사본, 개발용 VBS, 시작 파티/첫 전투 및 시험 매개변수. 기존 Save 덮어쓰기 주의. |
| MR-06 | [Sherin — Launch/Start Parameters](https://steamcommunity.com/sharedfiles/filedetails/?id=3009076232) | 본문 확인, 2024-09-11 업데이트. 시작/디버그 옵션; 저자도 일부 미검증 명시. MR-05와 동일 저자, 독립 시험 증거 아님. |
| MR-07 | [Sherin — Modding Notes](https://steamcommunity.com/sharedfiles/filedetails/?id=2918752848) | 본문 확인. prefix 라이브러리 확장, 로컬 모드 구성 및 제작 참고. |
| MR-08 | [Modding Tutorials](https://steamcommunity.com/sharedfiles/filedetails/?id=2179254299) | MaesterSilvio 튜토리얼 색인 확인. 개별 영상 미검토. |
| MR-09 | [Modder Tools Wiki](https://darkestdungeon.wiki.gg/wiki/Modder_tools) | 자료 색인 확인. 커뮤니티 위키이며 개발자 원문 대체 아님. |

## 생성 규격 보완 — 문헌 근거

MR-01의 Trinkets 절: 7개 필드 의미를 설명하며 limit=0은 소유 수 제한 없음으로 기술한다. 신규 희귀도에 colours.darkest 색상 정의를 추가하고 아이콘은 panels/icons_equip/trinket에 둔다. 37.5% 판매가 설명은 역사 문헌; 현재 판매 보정과 별도. Quirks 절의 random_chance는 상대 가중치, curio_tag/curio_tag_chance는 강제 상호작용 연계. 15개 전체 필드 필수성은 입증되지 않음. Effects 절은 effect: 표지 필요, queue 선택 사항, Buff 포함 Effect에 duration 미지정 시 Buff 라이브러리 기간 우선 또는 3라운드 기본값을 설명. 이를 DOCUMENTED_HISTORICAL로 기록하고 현재 엔진에서 재검증. 속도 Buff combat_stat_add/speed_rating의 의미를 문헌 보강. 기존 최소 구성/생략 판정 UNKNOWN 유지.

MR-01의 패키지/현지화: 상대경로 유지, sample_project.xml은 역사적 uploader 도움말 실행 시 생성, dont_submit으로 현지화 컴파일 가능하다는 설명. 2026 설치 도구의 실제 지원 인수·LOC2 결과·쓰기 범위 미확인. 업로드하지 않고 격리 복사본에서 검증. 과거 모드 우선순위는 목록 상단 우선/하단 먼저 적용, DLC는 Base 이후 모드 이전이라는 문헌 근거. 실제 최신 매니저의 유형별 병합·4종 순서 및 실효 결과는 A05 미검증. 과거 신규 지역 제한 설명은 BM 신규 지역 선언 및 2026 개정과 대조해야 하며 현재 지원 여부 단정 금지.

## TQ 시험 적용

MR-05/06 문헌상 -starttrinket ID는 1열 영웅 장신구 부여, -startquirk ID는 모든 영웅에게 기벽 부여, -addtrinkets IDs는 시작 시 보관함 추가. -firstroombattle, -starteffects, -autolevelupheroes, -startplotquest, -stressed 등은 후속 연구 후보. 커뮤니티 매개변수 지원 및 실제 효과 미검증. MR-05는 _windowsnosteam/Darkest_create_monster.vbs 및 scripts/starting_roster.darkest 설명. VBS는 HKCU 레지스트리 기록을 포함하며 사본만 만들어도 Save/환경 격리 보장되지 않음. 외부 다운로드 스크립트 실행 금지, 직접 명령 인수·원문 확인 및 별도 테스트 Save/프로필 검증 우선.

현재 제공 DD_FolderTree.txt는 디렉터리 목록만 확인(루트 scripts, _windows); 개발 VBS/실행 파일/starting_roster의 실제 존재·내용은 확인 불가. DD1_TQ_Creation_Lab_v0.1.zip 실제 재열람/CRC 정상, T/Q control과 XML 현지화 및 생략 기록 확인. 기존 TQ 39개 런타임 사례 NOT_RUN 유지. T ID dd1_tqlab_20261209_trinket, Q ID dd1_tqlab_20261209_quirk. 각각 독립 실행, 기준 SPD와 +3/+4 후보 확인. 먼저 제공 도구/버전/인수/격리와 LOC2 생성 및 manifest 재검사, 등록/직접 부여/장착·제거/로그·전후 수치 검증. 직접 부여는 자연 획득·loot/치료 시험 대체 아님. 필드 생략은 control 성공 후 한 번에 하나씩.

## 우선 확보 요청

MR-03 본문, MR-04 본문, 현재 설치본의 _windows 또는 _windowsnosteam 파일 목록, sample_project.xml, steam_workshop_upload 도움말 텍스트, localization 배치 파일, 존재한다면 개발 VBS 및 scripts/starting_roster.darkest, 실제 app.log(민감 경로 제거). EXE 재전송/외부 스크립트 실행 요구 없음. 원본/기존 Save RO, 실효 적용/권리/필수 검증 미확인. 기존 v0.3과 BM 공통 참조 유지. 자료 원문 재배포 없이 링크/요약만 저장.