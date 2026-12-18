# DD1 추가 자료 확보 순서 및 Ode to Mods 상세 대조 v0.2

2026-12-09 KST / DOCUMENTARY_DELTA_COMPLETE / ACQUISITION_OPEN / RUNTIME_NOT_RUN. 사용자 지시에 따른 연구 자료 정리. GR 원본 기준판 v1.0, 생성 규격 v0.3, BM 분석의 기존 검증 상태 및 SDD/Plan/Tasks/REQ/AC/TV/코드/Export 게이트 불변. 개발·설계 착수 아님.

## 1. 추가 자료 확보 등록부

| ID | 자료 | 우선순위 | 이번 확인 상태 | 활용 및 제한 |
| --- | --- | --- | --- | --- |
| MR-03 | [2026 Feature List](https://docs.google.com/document/d/1zkAFFAiRS-q11wW06DiSHo5QSGyzACnXgr8CAxW1dfY/edit?tab=t.x0y9ern28ubv) | P0 | 사용자 제공 DOCX 전체 텍스트 재검토, 원본 Library 보존 | 신규 문헌 근거, 최소 지원 버전 및 실제 엔진 확인 별도 |
| MR-04 | [공식 Mod Manager Guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3823164126) | P0 | 공식 공지 링크 확인, 본문 접근 실패 | 사용자 제공 PDF/텍스트 필요; 설정/프로필/등록/충돌/로드, 실제 적용은 별도 |
| MR-10 | [Red Hook On Mod Creation](https://www.darkestdungeon.com/contact/) | P0 | 본문 확인 | 배포 시 비공식 및 권리·책임 고지, 공식 제품 오인 금지, 모드 상업 수익화 금지, paywall 없는 후원 허용. 개별 제3자 자원 이용 허가 아님 |
| MR-11 | [SteamDB DD1 Patchnotes](https://steamdb.info/app/262060/patchnotes/) | P0 | 색인과 개별 검색 결과 확인; 개별 본문 접근 실패 | 2026-11-04 게임 빌드28385, Steam Build ID26437048 ([이력](https://steamdb.info/patchnotes/26437048/)); 2026-12-01 공식 매니저 출시 Steam Build ID27064903 ([이력](https://steamdb.info/patchnotes/27064903/)). SteamDB 제3자 이력, 앱262060/게임 빌드/Steam Build ID/Workshop manifest/도구 버전 구분. 전체 변경 파일 재검수 필요 |
| MR-12 | [공식 Steam 공지](https://steamcommunity.com/app/262060/announcements/) | P0 | 공지 색인 및 신규 매니저 출시 내용 검색 결과 확인 | 최신 기능/핫픽스/공식 가이드 연결, 전체 과거 공지의 상세 본문은 아직 미검토 |
| MR-13 | [DD1 공식 뉴스](https://www.darkestdungeon.com/darkest-dungeon/news/) | P1 | 링크 등록 | 개발자 발표 원문 확인, 이전 MR-02와 중복 집계 금지 |
| MR-14 | [공식 Mod Showcase](https://www.darkestdungeon.com/news/week-19-mod-showcase/) 및 [Workshop](https://steamcommunity.com/app/262060/workshop/) | P1 | Week18 2026-11-02/Week19 2026-11-17 색인 확인; Week19 상세 본문 접근 실패 | 신규 기능의 집중 모드 후보 선정. 공식 소개는 구현/호환/권리 인증 아님 |
| MR-15 | [DarkestDungeonSaveEditor](https://github.com/robojumper/DarkestDungeonSaveEditor), [DSON 문서](https://github.com/robojumper/DarkestDungeonSaveEditor/blob/master/docs/dson.md) | P0 | DSON 문서 본문 확인 | 64바이트 header, little-endian, UTF8 field hash, Meta1 16B/Meta2 12B, object hierarchy, primitive typing heuristic. 중복 필드 무시로 재인코딩 크기가 달라질 수 있다고 명시. 기존 DSON 10파일 구조검사와 A06 근거 보완. source/license/버전 고정, round-trip 및 실제 Save 쓰기 안전성 미검증. 코드 복사·실제 Save 변경 없음 |
| MR-16 | [공식 Discord](https://discord.gg/darkestdungeon), [공식 서버 소개](https://discord.com/game/darkest-dungeon-376180518749995028) | P1 | 공식 Red Hook 채널 링크 및 서버 소개 확인. 내부 대화 미확보 | 개발자·테스터 답변 및 미문서화 예외. 사용자 접근 가능한 특정 게시글 링크/날짜/작성자 역할/문맥/빌드만 확보; 전체 대화 수집 불필요. 공식 서버 내 일반 의견을 개발자 확정 근거로 간주하지 않음 |

## 2. 1단계 Feature List 상세 대조

DOCX SHA256 10983ce7a4a518ad2c2132244e80f7e7922455794d345966d6fb08a31ef30a3f. 223문단 재열람. 기존 v0.1 observed_field_catalog 1911행과 GR-03/04 effect_fields의 base.effects.darkest 10733개 필드 발생, shared.zip base Buff2020/quirk170, trinkets.zip490을 비교. 원시 관측 범위의 차이일 뿐 설치본 전체 기능/빌드 지원 여부가 아님. 87개 연구 행: Effect 관련30(필드18/KeyStatus1/대상10/표시1), Buff36(트리거25/force_negative1/stat_type 및 변경10), 던전·마을7, 영웅/야영6, 장신구5, 기벽3. 총74개는 지정 관측 범위에서 카운트(73개 0, ignore_stealth Buff stat_type 1회), 13개는 구조/동작 등 숫자 비교 미수행. 관측 횟수는 레코드 계열마다 필드/값 발생 단위가 다르며 합산하지 않는다. 새 기능 87개를 의미하지 않는다. 모든 행 DOCUMENTED_2026, runtime NOT_RUN. 필수·기본값·상한 미확인 유지. GR별 연결은 연구 범위이며 신규 승인 REQ 아님.

핵심 검증 후보: Daze turn start/기절 상호작용, target 10종(인접·장신구), Effect chance/저항·상태·BSRC 및 표시, Buff trigger25종(반격/턴 순서 포함) 및 stat_type 신규7종, 트리거4종과 기존 Buff Source 강제 제거, quirk evolution_duration_type combat_end/quest_end, 스킬 장착 한도/가시성 및 upgrade 관계, 야영 Effect, additive Prop, 지역 BGM, NG+ HP 보정 제외, 특정 클래스 모집 및 event_cost. 과거 관측 미발견을 엔진 미지원으로 확정하지 않고 대상 빌드에 따라 검증 필요로 처리한다. 지원이 확인되지 않은 필수 출력 게이트는 유지.

실제 파일 DD1_Ode_to_Mods_Delta_v0.1.csv (87행, 17791 bytes, SHA256 a8a9cebd8dc49b47d2c35cdd0275f4ea47cab5fb6811fd35c4f6f67c069da2b7), 문단 위치 및 의미/검증 후보/관측 횟수. [개인 Library](https://chatgpt.com/library/d/6b1844a7ba9c8191b32b9674c9c60c08) 저장 완료. CSV는 공개 저장소에 원문 데이터로 커밋하지 않고 링크·해시·요약 보존. 이미지 4개 별도 해석 미수행. 신규 실제 게임 시험0. 기존 TQ 39개 NOT_RUN 유지.

## 3. 보완 작업 순서와 종료 기준

| 단계 | 범위 | 상태 | 완료 기준/입력 |
| --- | --- | --- | --- |
| 01 | 2026 Feature List 상세 대조 | 문헌 분석 완료 | 87행 delta 및 GR 연결, 기존 관측과 새 문헌 분리 |
| 02 | 공식 매니저 및 외부 자료 검토 | 진행 | MR-04 본문, MR-10~16 확보/적용 범위. SteamDB/Steam 공지 우선, DSON은 A06에서 기존 자료 재사용. Showcase/Discord는 개별 근거 후보로 병행 |
| 03 | DLC/props/scripts/개발·현지화 도구 | 자료 필요 | dlc/ 설정, scripts/ 초기화·starting_roster, props/, _windows/_windowsnosteam 파일 목록 및 존재 시 Darkest_create_monster.vbs, sample_project.xml, uploader 도움말 및 localization 배치, app.log 민감 경로 제거, svn_revision.txt; colours/ panels/ tools/ audio 설정 fx/ 후순위. 실행파일·개인 Save 불필요 |
| 04 | 최신 기능 사용 소규모 모드 조사 | 대기 | Daze, Buff/Trinket 트리거, 진화, skill limit, additive props, 모집 이벤트, 지역 BGM. 모드 ID/버전/실제 파일/참조 및 권리, BM 중복 분석 방지. 실제 지원/실행과 선언 구분 |
| 05 | GR·모드 생성 규격 갱신 | 부분 완료 | 위 신규 문헌·확보 자료·예외의 source/variant/build별 근거, 필요한 검증 후보 정리. v1.0 GR 역사 보존, 기본 Control 유지 |
| 06 | T/Q 생성 검증 재개 | 대기 | 격리 환경, LOC2 컴파일/manifest 갱신, 기준 등록·부여/속도 확인 후 생략 시험. 사용자 또는 승인된 로컬 Codex 실측만 |

외부 자료 확인 및 구조 관측은 병행 가능, 전부 확보될 때까지 독립 정적 연구를 막지 않는다. 미확보·권리·실측·빌드 문제는 별도 보류로 기록. 전체 Discord 수집/모드 대량 다운로드/실제 개인 Save 접근/무단 설치 및 배포 없음. 원본 및 기존 Master 보호. 새로운 요건/개발/설계 변경 없이 모드 생성·모딩 도감·고급 모드 관리·BM에서 공유.
