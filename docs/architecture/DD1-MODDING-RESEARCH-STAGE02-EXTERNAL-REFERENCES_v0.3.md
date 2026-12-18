# 02단계 — 공식 매니저 및 외부 기술 자료 상세 분석 v0.3

2026-12-09 KST / PUBLIC_EVIDENCE_REVIEWED_WITH_GAPS / STAGE02_PARTIAL / RUNTIME_NOT_RUN. 기존 [LIB-DD1-OFFICIAL-001](https://app.notion.com/p/430c68f5db4c81c39322ea88209e460a) v0.2, [모드 생성 규격](https://app.notion.com/p/430c68f5db4c814daceec23df4348b12) v0.3, [PLAN-06-09](https://app.notion.com/p/42dc68f5db4c81e4b008f6ab8e5740d7), [V2 상세 Plan](https://app.notion.com/p/42fc68f5db4c814aa60ad247386e85f1), [Master Plan](https://app.notion.com/p/42ec68f5db4c81539054f0075a3a7709), [BM Master](https://app.notion.com/p/42ec68f5db4c818a8a6fc1bd58ad316c) 직접 재열람. 승인 REQ/AC/TV, 제품 코드, 기준선, 실행 게이트 변경 없음. 이번 회차 웹 문헌 검토만, EXE/Save/게임/제품 실행0. 원문 다운로드 또는 전수 원문 확보로 표현하지 않는다.

## 1. 공식 매니저와 버전 이력 (MR-04/11/12)

| 사건 날짜(출처 표기) | 근거 | 확인 |
| --- | --- | --- |
| 2026-09-15 | [공식 Steam 과거 공지](https://store.steampowered.com/oldnews/?appgroupname=Darkest+Dungeon&appids=262060&enddate=1793516400&feed=steam_community_announcements&headlines=0&l=koreana), [SteamDB 25332381](https://steamdb.info/patchnotes/25332381/) | coming_in_hot 공개 시험, Steam 버전 공식 지원, 기존 게임 내 메뉴 유지, 자체 백업 언급 및 사용자 Save 백업 권고 |
| 2026-10-19 | [공식 공지 색인](https://steamcommunity.com/app/262060/allnews/?l=english) 검색 본문 | 베타 신규 게임 생성, 충돌 검출 화면 개선, 기타 수정. 해당 Build ID 미확인 |
| 2026-11-04 | [Ode to Mods 공식](https://www.darkestdungeon.com/news/darkest-dungeon-ode-to-mods-update/), [SteamDB 26437048](https://steamdb.info/patchnotes/26437048/) | 게임 빌드28385, 모딩 기능 업데이트. 매니저 이튿날 출시 계획은 실제 출시 아님 |
| 2026-11-23 | [공식 공지 색인](https://steamcommunity.com/app/262060/allnews/?l=english) 검색 본문 | 당시 베타 및 정식 출시 예정 안내 |
| 2026-12-01 | [공식 공지 색인](https://steamcommunity.com/app/262060/allnews/?l=english) 검색 본문, [SteamDB 27064903](https://steamdb.info/patchnotes/27064903/) | Steam PC 정식 출시, Steam 실행 옵션, Mac/Linux 지원 미제공(출시 공지 기준) |

SteamDB 색인 직접 열람 결과 8월 스냅샷이 반환됐으며 3개 개별 이력 본문 재접근 실패. 최신 개별 검색 결과를 활용한 제한된 이력이며 변경 파일 전수, 최신 설치판 동일성, 시간대 변환은 미검증. AppID/게임 build/Steam Build ID/Workshop manifest/도구 버전은 독립 식별자. MR-04 [공식 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=3823164126) 재접근 실패. 배포 공지에서 링크 확인, 기능 공지와 사용자 가이드 본문 구분.

P05의 기존 첨부 EXE 정적 관측(0.9.22.0, PE32+ x64, SHA256 bbf2963a5b9ef1458e4c9dba5d7e3da1d4a743decbc2d0188c0e4d55276e1c69)은 역사 기록이며 이번 독립 재해시/실행 안 함. 공식 매니저 출시판 일치/인증 미입증. 충돌 표시 기능은 실제 winner 또는 자동 해결 인증 아님. 신규 게임 생성/자체 백업 언급은 Save 쓰기 가능성에 대한 검증 후보, 실제 파일 변경 위치·백업 완전성 미확인. P05/B04의 외부 설정 스키마·API·읽기/쓰기 권한 unbound 및 A05 PARTIAL_OBSERVED_ONLY 유지. 기존 게임/모드/Save 읽기 전용, 설정 변경은 기존 별도 승인·백업·재확인·복구 조건 유지. Discovery/Configured/Game/Effective 분리. 기존 37개 합성 검사 및 5대조군/4단계 시험의 실측 상태 자동 승격 없음.

MR-04 실제 필요 입력: 가이드 본문(인쇄 PDF 또는 텍스트), 매니저 버전/Help 화면, 테스트용 프로필 기능 존재 여부, 설치본 상대 파일 목록 및 개인정보 제거한 설정 샘플/변경 전후 비교. 실제 Save나 개인 경로를 요청하지 않음. 가이드가 있어도 스키마/실효 순서 확인 별도.

## 2. DSON 외부 기술 자료 (MR-15)

[공개 저장소](https://github.com/robojumper/DarkestDungeonSaveEditor), [DSON 형식 문서](https://github.com/robojumper/DarkestDungeonSaveEditor/blob/master/docs/dson.md), [릴리스](https://github.com/robojumper/DarkestDungeonSaveEditor/releases) 직접 열람. 저장소 README상 MIT, Java 8+ 편집기 및 실험 Rust 구현. 열람된 릴리스 페이지의 Latest 표시는 v0.0.70 / short commit 13fa97a, 캐시 4개월 전이므로 현재 절대 최신/2026 빌드 호환 보장 아님. 릴리스에서 valid_additional_mash_entry_indexes, 이전 dead_hero_entries 및 raid_finish_quirk_monster_class_ids 등 필드별 수정 이력 확인. 타입 규칙의 버전 의존성 근거.

| 기술 요소 | 검증에 사용할 근거/한계 |
| --- | --- |
| 구조 | 64B header, little-endian, Meta1 object/Meta2 field, offset/length/count 및 계층 |
| 버전 | header revision은 svn_revision build의 하위 2바이트 설명; 전체 빌드 ID 유일성 보장 아님 |
| 타입 | 필드명별 특례 및 크기 휴리스틱 필요, 일반적인 타입 자동 추론 불가 |
| 중복 | 동일 객체의 중복 필드를 무시하는 구현으로 재인코딩 크기가 달라질 수 있음 |
| 중첩 | DSON embedded file 및 alignment 등 별도 해석 필요 |
| 시험 | 기존 저장소 round-trip 시험 설명은 해당 구현 자체의 주장, 현재 프로그램의 실측 결과 아님 |

GR의 실제 10개 구조 검사(맵9/Backer1)와 A06 합성 envelope/읽기 보호 기록을 참고. 실제 roster/status/Save identity/현재 빌드 typed decode/완전한 round-trip 미입증. 참조 코드를 복사하거나 의존성 추가하지 않음. unknown·중복·원문 위치 보존, 실제 Save 읽기 승인과 데이터 최소화 필요. A06의 기존 기술 게이트 및 P04 책임 불변. 라이선스 표시 확인은 모든 포함 리소스 권리/재배포 허가가 아님. 추가 코드/실행 검증이 필요할 때 해당 tag/commit·라이선스·fixture를 고정.

## 3. 공식 정책 및 Showcase (MR-10/13/14)

[On Mod Creation](https://www.darkestdungeon.com/contact/) 본문 재확인. 비공식 모드 및 책임/저작권·상표 고지, 공식 제품 오인 금지, 상업적 모드 수익화 금지 및 콘텐츠 접근 제한 없는 후원 허용. 모드 생성/배포 가이드의 근거로 재사용, 개별 모더 자원 권리와 별개. 사용자 프로그램 자체의 상업 정책까지 이 문구로 확대 단정하지 않음.

공식 DD1 Steam 공지 한국어 페이지의 직접 열린 과거 Showcase 본문에서 다음 자료 발굴. Week18/19 최신 본문은 색인·검색 결과만 확인. 아래 후보는 2026 신규 기능 사용이 검증된 모드가 아니며 설치/다운로드/실제 원본 확인 없음.

| 표본 | Workshop ID | 활용 후보 |
| --- | --- | --- |
| The Fiend Festival | [3669966489](https://steamcommunity.com/sharedfiles/filedetails/?id=3669966489) | 신규 던전·함정·골동품·보상 및 희귀도/화폐 연계 연구 |
| The Soulbinder | [3570948383](https://steamcommunity.com/sharedfiles/filedetails/?id=3570948383) | 영웅 및 Daze 의존성 설명, 과거 모더 구현과 새 내장 Daze 비교 후보 |
| Marchioness | [3636094667](https://steamcommunity.com/sharedfiles/filedetails/?id=3636094667) | 이동·위치 연계 스킬 |
| The Milkmaid Reconstructed | [3746001956](https://steamcommunity.com/sharedfiles/filedetails/?id=3746001956) | 기존 영웅 전면 재설계·별도 모드, 원작 동시 사용 금지/Save 호환은 제작자 설명으로 보존 |
| DD2 Crusader Skin | [3731728319](https://steamcommunity.com/sharedfiles/filedetails/?id=3731728319) | 기존 스켈레톤 유지 스킨 변형 |
| The Messiah | [3505113870](https://steamcommunity.com/sharedfiles/filedetails/?id=3505113870) | 신규 영웅 및 테마 제작 후보 |

[공식 Steam 공지](https://steamcommunity.com/app/262060/announcements/?l=koreana) 열린 본문은 8월 이전 캐시; [공식 뉴스](https://www.darkestdungeon.com/) 및 [Week19](https://www.darkestdungeon.com/news/week-19-mod-showcase/)는 최근 색인 확인. 최신 Showcase 전체 목록 확보 아님.

## 4. 신규 기술 근거 발굴 (MR-17 후보)

[Black Reliquary 제작팀 Captain's Log: The Fire's Edge DLC and its Consequences](https://store.steampowered.com/news/app/2119270/view/711166768421273712?l=italian) 검색 본문 확보(직접 페이지 접근 실패). 제작팀의 새 도구 지원 주장, 신규 Daze 활용 및 Daze 2회→Stun 구현 계획, 유료 DLC 콘텐츠 자체 미포함/기능 활용 구분 확인. BR 자체 UI tray 확장은 BR 범위. 공식 Feature List의 기본 Daze 자동 Stun 승격 없음과 모순이 아님: 모더가 별도 구현한다는 사례 후보. BM04 독립 배포/입력 보류 유지, DD1 엔진 기능으로 자동 승격 금지. 일반 DD1 모드의 최신 Daze 후보 [The Vintage Special (2.1) 3831671437](https://steamcommunity.com/workshop/filedetails/?id=3831671437) 설명에 Daze 및 반복 적용 Stun 기재; 원본/날짜/빌드/권리/실제 효과 확인 전 확정 금지. 기존 Soulbinder 의존성 구현 비교 및 최신 후보를 04단계에 넘긴다. BM 전수 분석 중복 착수 없음.

## 5. Discord (MR-16)

[공식 사이트 Contact](https://www.darkestdungeon.com/contact/)의 Discord 안내 및 9월15일 공식 매니저 공지의 전용 논의 채널 개설 설명 확인. [공식 Discord 초대](https://discord.gg/darkestdungeon) 이전 등록 링크 유지. 내부 게시글/채널명/메시지 ID 직접 미확보. 기술 답변을 수집할 경우 메시지 링크, 작성일, 역할(개발자/테스터/모더), 관련 빌드·전후 문맥·답변 내용만 선별. 참여/전송/대화 수집 자동화 없음. 미확인 기능을 커뮤니티 의견으로 인증하지 않는다.

## 6. 02단계 처분 및 다음

| 항목 | 상태 |
| --- | --- |
| MR-04 공식 가이드 | BLOCKED_DOCUMENT_BODY |
| MR-10 정책 | DOCUMENTARY_COMPLETE |
| MR-11 SteamDB | PARTIAL_KEY_BUILD_HISTORY |
| MR-12 Steam 공지 | DOCUMENTARY_CORE_EVENTS_REVIEWED, 전수 미검토 |
| MR-13/14 공식 뉴스 및 Showcase | PARTIAL, 후보6/추가2, 실제 모드 분석0 |
| MR-15 DSON | DOCUMENTARY_REVIEW_COMPLETE, 구현/실측 OPEN |
| MR-16 Discord | ACCESS_GAP |
| MR-17 BR 및 Daze 후보 | DOCUMENTARY_CANDIDATE, 04단계 인계 |

02단계 공개 자료 검토는 정리 완료, 단계 전체는 부분 완료. MR-04 본문 및 실제 설치 자료가 가장 중요한 잔여. 독립적으로 가능한 03단계 설치본 자료 확인과 병행 가능: dlc/ 설정, props/, scripts/, _windows/_windowsnosteam 파일목록, svn_revision.txt, sample_project.xml/현지화 배치/개발 VBS, uploader 도움말, 비식별 app.log. 기존 보유 자료와 비교하여 실제 미확보 항목만 요청. 기존 A02~06 자동화 변경/중복 생성 없음. 새 정적 또는 실제 엔진 시험 없음. 87행 Ode delta 및 TQ 39개 NOT_RUN 유지. 문서와 출처 링크 저장, 웹 원문·외부 소스·실행 파일 미복제. PR #54 초안 유지/main 미병합.
