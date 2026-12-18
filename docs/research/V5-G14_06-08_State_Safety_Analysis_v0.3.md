# V5 G14-06 and G14-08 — State Persistence and Static Safety Analysis v0.3

Notion research authority: https://app.notion.com/p/42ec68f5db4c81cf9021f3b407ac131d

## G14-06·08 — 상태 지속성 및 정적 안전성·권리·호환성 심화 v0.3 (2026-12-07 KST)

ACTIVE\_STATIC\_RESEARCH / G14 OPEN\_PLAN\_VERIFY. 사용자 승인 범위는 공개 소스·문서의 정적 분석 및 Notion/GitHub 반영. 실행/빌드/설치/패치/메모리 조작/Save 쓰기/외부 I/O/배포/비용 승인 없음. 공개 DLL Mod Loader 고정 commit b0e186403feb958312b5ba68ea70385a7afb4e3b 재조회. <mention url="https://app.notion.com/p/42ec68f5db4c8117ba43d0ce55ea985f">SDD-V5-SYS-001 — 신규 게임 시스템 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c818c83e6ef20a859470a">SDD-V5-ENG-001 — DLL·엔진 확장 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c81bbaa7fc6d1236a740d">SDD-V5-COM-001 — 공통 보호 및 실행 승인 계약 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c815e9a88e98964e15773">SDD-V5-CLARIFY-001 — 사용자 결정안 및 추천 — v1.0</mention> 대조. V1\~V6 기준선, 기존 관계 및 ID 불변. 아래 R/G/T 접미번호는 연구 추적 번호로 기존 요구사항/위험/TV 신설 아님. G14-06/08 정적 심화 범위 완료, 전체 STATIC\_PARTIAL. 실제 TV 17/17 NOT\_RUN, G14 및 7 위험/RIGHTS OPEN. 소스 정적 사실과 제작자 주장, 우리 프로젝트 보완 제안 분리.

### 추가 증거 등록 E20\~31

| 증거 ID | 고정 소스 | 정적 확인 및 제한 |
| --- | --- | --- |
| G14-E20 | [core/src/game/actors.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/game/actors.cpp) · [lua/src/actor.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/lua/src/actor.cpp) · [docs/adr/0024-actor-handles-are-values.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0024-actor-handles-are-values.md) | DDActorRef 값 기반 6필드/재해석 및 Lua 약한 참조 intern 구조. 원시 메모리 주소를 장기 ID로 보관하지 않음. 실제 사용자 빌드 식별 미검증. |
| G14-E21 | [core/src/game/phase\_tracker.h](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/game/phase_tracker.h) | 캠페인/탐험/전투 순번, fallback load/unload-after-destroy 및 샘플링 사각지대 문서화. 주기 관측의 완전성 미보장. |
| G14-E22 | [core/src/persist/store.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/persist/store.cpp) · [core/src/persist/store.h](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/persist/store.h) · [docs/adr/0031-persist-sidecar-content-hash.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0031-persist-sidecar-content-hash.md) | 헤더·payload hash/size, Matches/Decide current/prev 선택, roster/raid 대조. 복원 원자성 및 계정/버전 의미 일치 한계. |
| G14-E23 | [core/src/persist/persist.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/persist/persist.cpp) | Evaluate/VerifyRaid/PrepareWrite/ReportFlush, 저장 관측·계정 경로·archive·실패/대기. 미확인 일관성에서 쓰기 허용 분기 직접 확인. |
| G14-E24 | [lua/src/session.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/lua/src/session.cpp) · [lua/src/store.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/lua/src/store.cpp) · [lua/src/state\_json.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/lua/src/state_json.cpp) | [dd.store](http://dd.store) payload, 크기/깊이/직렬화 제한, raid pending 및 이미 전달된 상태 회수 불가; 게임/Sidecar 공동 트랜잭션 없음. |
| G14-E25 | [lua/src/sandbox.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/lua/src/sandbox.cpp) · [docs/adr/0013-single-vm-per-mod-env.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0013-single-vm-per-mod-env.md) · [docs/adr/0014-sandbox-no-raw-memory.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0014-sandbox-no-raw-memory.md) | 공용 VM과 Mod별 환경, 제한 표준 라이브러리, text load/require, 소유자·rule 제한. native와 CombatBinding·dd.fs 쓰기는 별개 권한. |
| G14-E26 | [lua/src/modfs.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/lua/src/modfs.cpp) · [docs/adr/0032-fs-write-data-dir.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0032-fs-write-data-dir.md) | 경로 정규화/최종 경로 containment, 데이터 디렉터리 및 quota·임시 파일 교체 코드. 실제 경쟁/외부 변경·권리·디스크 장애 미검증. |
| G14-E27 | [lua/src/vm.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/lua/src/vm.cpp) · [lua/src/config.h](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/lua/src/config.h) · [docs/adr/0020-lua-budget-best-effort.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0020-lua-budget-best-effort.md) | Lua 메모리/시간 예산과 제한, GC credit 및 예산 예외. 작성자도 best-effort 안정성 대책이며 보안 경계 아님을 명시. |
| G14-E28 | [common/dll\_config.h](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/common/dll_config.h) · [core/src/plugin/discovery.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/plugin/discovery.cpp) · [docs/02-architecture.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/02-architecture.md) | 일반 DLL 미등록/disabled 거부와 강제 DD Mod Lib 우회·동명 제외, extra\_mods 경로. 기본 OFF 정책 불일치. |
| G14-E29 | [core/src/game/layout\_check.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/core/src/game/layout_check.cpp) · [docs/adr/0035-update-pipeline.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0035-update-pipeline.md) · [docs/adr/0036-runtime-layout-check.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0036-runtime-layout-check.md) | 빌드별 구조 근거·그룹 게이트·known/unknown/candidate 분리. unknown에서 확인 불가 읽기 일부 허용, candidate의 위험한 write 가능성. 제작자 실험 수치는 직접 검증 아님. |
| G14-E30 | [xmake/native.lua](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/xmake/native.lua) · [xmake/lua.lua](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/xmake/lua.lua) · [LICENSE](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/LICENSE) · [docs/adr/0018-no-version-compat-until-p7.md](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/adr/0018-no-version-compat-until-p7.md) | MIT 본문 및 빌드 종속 선언/외부 DKUtil 경로/패치 Lua/after\_build 배치. 실제 전이 의존 버전·라이선스·바이너리/공식 권한 미확보. P7 이전 호환 미보장. |
| G14-E31 | [tests/unit/test\_main.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/tests/unit/test_main.cpp) · [tests/unit/lua\_tests.cpp](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/tests/unit/lua_tests.cpp) | TestDeps/TestTagPersist/TestCandidate, TestSandbox/TestBudget/TestMemoryLimit/TestActorHandles 등 시험 소스와 fake 사례 존재. 빌드/실행 및 결과 로그 재현 없음. TV PASS 아님. |

고정 소스는 근거 링크만 저장. 위 증거 그룹은 이전 E01\~19의 일부 파일 재조회/확장 포함; 31개 기록이 서로 다른 31개 저장소/실행 시험을 의미하지 않음. 12개 추가 증거 그룹의 직접 확인 범위 외 전체 코드/공급망 보안 감사 아님.

### G14-06 — 개체/상태 수명주기

| 항목 | 제작자 소스 관찰 | V5 계약 비교 및 연구 후보 |
| --- | --- | --- |
| 정의/개체 | DDActorRef kind/id/campaign\_serial/raid\_serial/battle\_serial/roster. 영웅은 명부에서, 몬스터는 현재 전투 표에서 재해석. 몬스터 GUID 재사용, 전투 순번으로 구분. | 기존 RecordRef/Source(정의)와 Runtime ActorRef(개체)를 구분. 이름/클래스/포인터 단독 식별 금지. 동일 GUID의 다른 전투는 다른 대상. |
| 수명주기 | 영웅은 캠페인+명부 범위, raid/battle 필드 0; 사망 후 명부에 남으면 유효, 해고 후 해석 실패. 몬스터는 raid/battle 순번 대조. Lua ID는 6필드 동등성 및 intern. | 사망≠삭제≠해제. 식별자 재해석·범위 무효화·관측 실패 시 UNKNOWN. 해고/새 캠페인/전투 전환 재사용을 검증. |
| 관측 한계 | phase\_tracker.h: 샘플 사이 전투 파괴/생성 및 GUID 수치 조건으로 새 전투 감지 누락 가능; fallback 로드, 파괴 뒤 unload 발견 등의 경계 존재. | 식별 epoch 자체는 완전한 영속 ID가 아님. 관측 누락/순번 불일치면 해당 개체 상태 사용 중단, 실제 새 사건 근거 확보. |
| 상태 분리 | dd.state 세션/Mod 메모리 상태, [dd.store](http://dd.store)는 별도 persistence, dd.fs data는 Mod별 저장 파일(캠페인 공통). 개발 세션은 [dd.store](http://dd.store) 메모리만. | 정의/런타임/영속 StateRef 후보를 분리. 실제 저장은 새 캠페인·계정·Source/revision/소유 범위 및 데이터 migration 결정 후만. GFX 도구 프리셋과 게임 상태 분리. |
| 도메인 연결 | Actor/이벤트/sidecar 코드 존재가 관계·질병·변신·경제·던전/난이도의 실제 동작 보장은 아님. | SYS-001/002/003/004, TV-09/10; ECO 거래·DUN 진행·AI 문맥·GFX 식별은 기존 조건 참조. V6 D06/D18도 조건부 증거만. |

### Sidecar 저장·복원 경로

Sidecar는 기본 게임 Save와 별도인 확장 상태 파일이라는 뜻. E22\~24의 소스/ADR을 기준으로 논리 흐름만 정리하며 실제 위치/저장 형식은 우리 프로젝트에서 미채택. 제작자는 게임 저장 경로를 관측하여 payload를 제공받고 DDModLoader의 별도 save 계층에 계정/프로필/플러그인/key 단위로 저장한다. 계정 식별을 얻지 못하면 local로 대체하는 경로 존재. header version/account 기록, roster와 해당 시 raid의 내용 hash+size 및 payload hash 검증. FNV-1a64는 일관성 비교용 비암호학적 해시; 제품 무결성/권리 증거 SHA-256 및 인증/권한과 혼동 금지. Save 자체를 직접 쓰지 않는 별도 파일 설계라는 설명은 해당 loader 전체가 게임 메모리/원본을 변경하지 않는다는 보장이 아님.

| 단계 | 소스 동작 | 주의/우리 요구사항 |
| --- | --- | --- |
| 1 관측 | 게임 정상 저장/읽기 사건 관측, 다음 프레임에서 snapshot. persist는 상시 관측 hook 예외 존재. | 논리 읽기와 실제 프로세스 변경을 분리 승인; 정상 게임 Save vs 도구 쓰기 독립. |
| 2 식별 및 직렬화 | owner/key·profile/device·account/version, roster/raid 해시·크기, payload. [dd.store](http://dd.store)와 scripted buff 상태 별도 직렬화/크기·깊이 제한. | 계정/캠페인·Source/revision의 의미 일치 및 schema 호환을 명시; 계정 정보/실제 Save 원문 외부 공유 금지. |
| 3 파일 기록 | snapshot 뒤 background queue, 연속 쓰기 병합, temp+flush+교체, 이전 .prev 보관; ReplaceFileW 실패 시 두 번 rename fallback. | 게임 Save와 별도 파일 사이 공동 트랜잭션 없음. fallback 중간 장애 시 current가 없고 prev만 남을 수 있음. 각 단계 별도 증거, 복구 성공 추정 금지. |
| 4 로드 판정 | Decide에서 roster 관측 불가→unavailable; 파일 없음→empty; current 일치→loaded; prev 일치→prev; 양쪽 불일치→mismatch. 새 캠페인 조건은 불일치 판정 후 empty/archive. | current/prev는 실제 저장 일치만으로 선택; 최신 파일이라는 이유로 선택 금지. 새 캠페인 휴리스틱 및 동일 hash 다른 진행의 의미 검증 필요. |
| 5 raid 재확인 | 로드 중 raidPending; 2차 검증 일치 후 몬스터 상태 복원. 불일치면 pending 몬스터 상태 폐기·해당 key 쓰기 차단. | 이미 main.lua에 전달된 [dd.store](http://dd.store)는 회수 불가(ADR 및 session.cpp 명시). 검증 완료 전 실제 게임 상태 변경/보상/외부 전달 금지 후보. |
| 6 오류 보존 | mismatch/oldcampaign 원래 두 세대 archive, 보관 제한 2; 실패 시 key 쓰기 차단. flush 대기 3초/종료 10초, 미완료·포기 파일 별도 로그. | archive 보존 자체 복구 보장 아님. 복구 전후/정상 재실행 확인, 복구 실패 추가 적용 금지. 보존 기한/정리 정책 미채택. |

### 상태 지속성 정적 차이 6개 (S06-R01\~06)

| 연구 ID | 근거 | 관찰/잠재 위험 | 권고 보완 (미채택 설계) |
| --- | --- | --- | --- |
| S06-R01 | E20/21 | 런타임 serial과 전투 샘플 사각지대. 재시작 후 안정 식별 불명. | 지속 ID와 런타임 핸들 분리, 관측 누락/무효 상태 차단. 영웅/몬스터/명부/캠페인 독립. |
| S06-R02 | E22/23 | Matches는 plugin/key/device, roster hash+size, town/raid 및 가능 시 raid를 검사. 확인한 Matches/Observed 호출 경로에서 header account/version 직접 일치 검사를 확인 못함. account 경로 분리 및 version 기록과 의미 검증은 다름; local fallback 존재. | 계정/캠페인 식별·schema/revision 의미 검증·migration·권한 확인. 불일치/불명 재사용 금지. 파일명이 일치한다고 통과시키지 않음. |
| S06-R03 | E22/24 | raid 후속 불일치 시 이미 전달된 [dd.store](http://dd.store) 회수 불가. 다음 쓰기와 pending 몬스터 복원은 막지만 이미 사용된 상태의 효과는 보장 못함. | 검증 완료 전 상태는 격리/미확인, 읽기 결과도 권위 있는 진행·거래·AI/외부 문맥으로 승격 금지. 확정 후 소비. |
| S06-R04 | E23 | PrepareWrite에서 ctx.usable=false이면 true 반환: 일관성 판단 불가(예: roster 읽기 미관측) 때 쓰기 허용. 이것만으로 다른 모든 쓰기 조건 통과를 단정하지 않음. | 미확인 일관성/저장 세대에는 복구·갱신·추가 적용을 fail-closed. 새 저장 허용도 명시 조건/승인과 별도 분리. |
| S06-R05 | E22/23 | roster 및 필요 시 raid 해시 중심; 다른 정상 저장 파일(estate/town 등)의 변경만으로는 동일성 구분 여부 불명. 게임 Save+Sidecar 공동 원자성 없음; 파일 교체 fallback 중간 실패. | 정상 저장 전체 관련 범위 및 causal generation 정의, stale/중복/부분 쓰기·두 세대 손상·재로드 복구를 검증. ECO-003 거래 원자성을 Sidecar로 추정 금지. |
| S06-R06 | E22/24 | 새 캠페인 초기 roster 비교는 휴리스틱; ADR은 다른 미완료 전투와 대체 명부 상태/태그 미보존 명시. 상태 직렬화 한계/크기 초과 시 이전 세대 남음. | 지원 상태/소멸 범위·새 캠페인·동일 슬롯 재사용·복구 시 누락을 명시. 복구 여부/세대 정확히 표시; 자동 이전 상태 적용 금지. |

위는 확인한 소스의 범위·정책 차이/검증 공백이지 CVE나 재현된 결함으로 확정한 것은 아님. 이전 G14 문서의 '불일치 시 데이터 제공 안 함'은 초기 판정에만 한정한다. S06-R03/04는 후속 판정·쓰기 조건의 예외를 추가 명시.

### G14-08 — Lua 샌드박스 및 권한 분석

| 보호 항목 | 소스의 기본값/제한 | 검토 결과 |
| --- | --- | --- |
| 실행 환경 | 한 캠페인 VM, Mod별 \_ENV. base/coroutine/table/string/math/utf8 및 제한 os/debug, load text only, 자체 require. 직접 io/FFI/native module 비노출 의도. | 동일 프로세스·VM에서 환경 분리이며 OS 프로세스 격리와 다름. SDK CombatBinding/actor buff 기능·dd.fs를 통한 쓰기 별도 존재. |
| 파일 | [dd.fs.read/exists/list와](http://dd.fs.read/exists/list%EC%99%80) write/remove, 기본 읽기 Mod 디렉터리, 쓰기 Mod별 data. 경로 정규화/최종 경로 검사, 깊이·quota, temp+flush+교체. | 사용자 승인 WorkspaceService 단일 변경 계약과 자동 쓰기 충돌 가능. 경로 경쟁·외부 변경·심볼릭 링크·오류·권리 실제 시험 전 안전 단정 금지. |
| 자원 | config.h 기본값: VM 전체 128MB; 콜백 50ms/로드 500ms, scheduler frame 20ms; 실패 3회, per-Mod 항목 각 1000; data 16MB/256항목, store 256KB(최대 1024KB). | 제작자 기본값이며 우리 프로그램 정책으로 채택 안 함. GC/동기 I/O/native 호출·한 프레임 전체 이벤트에는 엄격 시간 상한 보장 없음. |
| 소유권 | owner/token 기반 구독·등록 해제 및 rule callback 제한, lifecycle unload; dev reload 및 글로벌 dev 경로 후보 존재. | A0\~A5 및 런타임/실행·쓰기·전송·비용/배포 승인과 별개. 소유자·권한 상속·종료/실패·재로드 후 잔류 확인. |
| 기본 활성화 | 일반 DLL cfg 미등록/false 거부. 강제 DD Mod Lib 및 Core/Lua 예외, 동일 이름 제외, extra\_mods 후보. Save 활성 스크립트 연동. | 모든 코드 기본 OFF가 아님. DLL 메타데이터/ABI 체크는 권리·보안 신뢰·사용자 실행 승인 증명이 아님. 불명 강제 구성은 실행 승인 전 차단. |

E25\~28 근거. ADR0020의 제작자 표현에 따르면 budget은 best-effort 안정성 제어이지 의도적인 장시간 작업을 항상 중단하는 보안 경계가 아니다. ADR0014의 안전 의도와 실제 게임 쓰기/데이터 파일 기능은 별개 층. 실행 코드를 그대로 가져오거나 Lua 플러그인 SDK를 정식 채택하지 않음.

### 호환성·권리·공급망 — S08-R01\~08

| 연구 ID | 근거 | 현재 판정 | 검증/보완 조건 |
| --- | --- | --- | --- |
| S08-R01 | E28 | 강제 로드 및 동명 선택 예외. 일반 OFF 설정만으로 전체 실행 차단 미보장. | 실행할 모든 구성/실제 경로·hash·버전·권리/승인 확인; 미승인/숨은 구성 차단, 자동 로드 없음. |
| S08-R02 | E25/26/27 | 공용 프로세스 VM/쓰기 API/파일 quota/시간 예산은 보안 격리 증명 아님. | 읽기 capability와 변경/취소/파일/네트워크/개발 기능 독립, sandbox 탈출·외부 쓰기·리소스 고갈 격리 시험 별도. |
| S08-R03 | E29 | ADR0036: hook·vtable 변경·게임 함수 호출은 write 분류, 관측 이벤트도 내부 수단에 따라 write. 확인 불가 read 일부 경고 후 허용. | 우리 연구 허용은 정적 읽기만; 실제 관측 설치도 별도 실행/메모리 변경 권한 필요. unknown은 근거 부족 기능 실행/권위 데이터 사용 차단 후보. |
| S08-R04 | E29 | layout 명세·증거·그룹 gate 존재. 불성립 그룹 전체 의존 기능 중단, core 필수 실패 전체 정지. 후보 모드는 known처럼 허용하여 잘못된 layout 쓰기 위험을 제작자가 명시. | 사용자 실제 build SHA-256/Source/revision 및 대상 조합 확인, 미확인 후보/실험 우회 사용 금지. 정적 고유 일치≠기능 의미 검증. |
| S08-R05 | E30 | ABI 1.0과 P7 전 호환 미보장, 종속 라이브러리 실제 버전 고정 여부/컴파일 조합 불명. | SDK와 loader/core/Lua/게임 버전 별도, DLL import·정적 포함·컴파일 옵션·해시·변경 시 stale. 릴리스 확인 없이 안정 ABI 보장 금지. |
| S08-R06 | E30 | MIT 본문, xmake의 nlohmann\_json/spdlog/xbyak/simpleini·외부 DKUtil, 패치 Lua 5.4.9·빌드 후 배치 선언. MinHook은 앞선 배포 근거. 완전 SBOM/라이선스 미확보. | 전이 종속성/별도 LICENSE·재배포 의무, 원본 게임/자산/역공학·플랫폼 조건 및 허용 경로 확인; 권리 검토 전 제품 통합/배포 금지. |
| S08-R07 | E23/28/29 | 활성화 구성 및 상시 persistence hook, 실패 시 종료/정리·원래 상태 복구까지 정적 확인 불가. | 정상 기준→격리 대상/권한→비활성화·원복→정상 재실행 또는 안전 중단, 원본/실제 Save hash 전후 비교. 복구 실패 추가 적용 금지. |
| S08-R08 | E31 | 단위 시험/가짜 game 서비스/fault injection 코드 확인. 실행 로그·환경·실제 결과 미확보. | 시험 소스=TEST\_DESIGNED 근거, 실제 PASS 아님. 독립 기준 사건·빌드/DLC/모드/두 로드 순서·실제 결과 검증; 모든 제품 TV NOT\_RUN. |

ADR0036의 U1 FE 제작자 기록: 알려진 Steam 빌드 self-check의 50개 그룹 성립 보고, 같은 알려진 실행파일에 unknown 테스트 설정을 사용한 모의에서 150 topic 중 146 unavailable/4 available 및 10 capability 중단 보고. 이는 실제 새 exe 시험이 아니며 E13의 예전 coverage 156행과 분모·단계가 다르다. 150/156 비교로 기능 감소/증가 단정 금지. 후보 버전의 실제 새 exe 검증은 해당 제작자 문서에서 미확보로 명시. 알려진 빌드도 모드가 코드 근거를 변경하면 검증 결과 달라질 수 있음. 우리 G14 실제 빌드/호환성 시험 NOT\_RUN.

### 실행 전 검증 게이트 제안 (G14-G01\~07)

| 게이트 | 필수 확인 | 관련 V5 TV | 현재 상태 |
| --- | --- | --- | --- |
| G14-G01 | 권리·출처·패키지/종속성 provenance, 정확한 모드 원본과 라이선스 | 02/04 | BLOCKED\_INPUT / RIGHTS OPEN |
| G14-G02 | 게임 실제 build·architecture·platform/DLC/모드·로드 순서 및 전체 구성 hash, ABI/지원 경로 | 04/06 | BLOCKED\_INPUT |
| G14-G03 | 권한·전체 활성화 구성 검토, 읽기/쓰기/후킹·전송/실행 독립 승인 | 02/03/04 | NOT\_APPROVED |
| G14-G04 | 격리 시험본·시험 Save/복구 계획 및 보호 대상 전후 비교 기준 | 02/03 | NOT\_APPROVED / NOT\_RUN |
| G14-G05 | 개체 식별·관측·저장 수명주기, pending/unavailable 및 세대 차단 계약 검토 | 05/09/10 | STATIC\_PARTIAL |
| G14-G06 | 실패·비활성화/정상 재실행·호환성, 실제 복구/원본 불변 증거 | 03/06/10/16 | NOT\_RUN |
| G14-G07 | 별도 사용자 승인 후 각 실제 시험의 범위/환경 확인. 배포·외부 전송/비용 별도 | 02/04/06 | NOT\_APPROVED |

현재 게이트는 전부 충족되지 않음. 문서/정적 비교 계속 가능, 실제 게임 및 확장 실행 불가. 기존 V5/V6 승인·검증 ID/관계 수정 없음.

### 후속 검증 케이스 초안 (G14-T01\~12, 실행하지 않음)

| 케이스 | 대상 | 예상 수락 조건 (우리 프로젝트 후보) | TV 참조 |
| --- | --- | --- | --- |
| G14-T01 | 동일 GUID 다른 전투/동일 이름 다른 영웅/사망·해고 | 올바른 대상만 확인, 이전 핸들 무효 및 불명 차단 | 09 |
| G14-T02 | 캠페인 전환/재시작/탐험 변경/관측 누락 | 런타임과 영속 식별 분리, fallback/누락 시 상태 승격 없음 | 05/09/10 |
| G14-T03 | current/prev 일치 및 없는 파일/손상 | 근거 있는 세대만 선택, empty/mismatch/unavailable 별도 | 10 |
| G14-T04 | 계정/동일 슬롯 새 캠페인·schema/revision 및 다른 저장 파일 변경 | 혼입/구버전 자동 적용 금지, 필요 시 별도 migration 승인 | 10 |
| G14-T05 | raid 재확인 지연/불일치, 관측 불가 | 미확인 상태 소비·재기록·중복 지급 차단 | 09/10/12 |
| G14-T06 | temp/flush/rename/queue/종료 장애 및 두 세대 손상 | 기존 유효본 보호 또는 안전 중단, 실제 결과/복구 불가 보고 | 03/10 |
| G14-T07 | 미승인 일반/강제/추가 경로·동명 DLL | 대상 전체 독립 승인 확인, 미승인 실제 실행 없음 | 02/03/04 |
| G14-T08 | Lua 파일/게임 변경·owner/권한 및 재진입 | 권한 밖 변경/접근·전송 차단, 원본 불변 | 02/03 |
| G14-T09 | 메모리/시간·quota·동시 작업·종료 실패 | 실제 자원 제한 및 안전 중단, 누락/회귀 기록 | 03/06 |
| G14-T10 | 미확인 build/ABI/종속/필수 레이아웃·모드 충돌 | 미승인 접근 차단, 조합별 UNKNOWN/BLOCKED/FAIL 구분 | 04/06 |
| G14-T11 | 권리/배포/종속 버전 변경 및 증거 stale | 권리·hash/버전/범위 일치 확인, 이전 PASS 승계 금지 | 02/04/06 |
| G14-T12 | 정상 기준 대비 비활성화·복구·재실행 | 원본 및 실제 사용자 Save 변경 없음, 정상 재실행 또는 안전 중단의 증거 | 03/06/16 |

12개 연구 케이스는 기존 TV의 구체 검증 후보로만 등록(정규 TV/AC 관계 증감 0), 모두 NOT\_RUN. 기술 PASS·지원·위험 종료·실제 실행 승인 아님.

### 현행 작업 상태 및 인계

| 작업 | 현행 상태 | 남은 조건 |
| --- | --- | --- |
| G14-01 | STATIC\_PARTIAL | 정확한 DLL/BM01\~12 및 공식 최신 명세·사용자 build 미확보 |
| G14-02 | STATIC\_PARTIAL | 실제 ABI·라이브러리·권리·구성 검증 |
| G14-03 | STATIC\_PARTIAL | 최신 공식 파일 기반 기능 범위 비교 |
| G14-04 | STATIC\_PARTIAL | 실제 사건·원본 로그 및 승인된 환경 |
| G14-05 | BLOCKED\_INPUT | 정확한 확대 DLL 자료 |
| G14-06 | STATIC\_PARTIAL — 심화 1차 완료 | 식별/sidecar 실제 재현·승인 저장 방식/실증, S06-R01\~06 |
| G14-07 | PLANNED | V6 Bridge/EVT 및 권한·데이터 경계 정적 비교 |
| G14-08 | STATIC\_PARTIAL — 심화 1차 완료 | 7 게이트/권리/격리 및 실제 시험 미충족, S08-R01\~08 |
| G14-09 | PLANNED | 17 TV 및 외부 R002 증거 통합, CR 여부 검토 |

누적 E01\~31, 이번 12개 증거, 상태 차이 6개 및 안전성/권리 차이 8개, 7 게이트/12 시험 후보. G14-01\~04 상태 유지. 다음 G14-07 V6 Bridge/외부 I/O 정적 연구, G14-09 통합 정적 검수. G14-05 자료 미확보로 계속 차단. 실제 실행·빌드·설치·배포는 미승인. 실제 사용자 Save/원본 4종 READ ONLY, WorkspaceService/명시 Export, A0\~A5 독립·MCP OFF·A16→A13 registry·SAVE\_BLOCK/EXPORT\_BLOCK·소유/Loot 제한 유지. 7 위험 및 RIGHTS OPEN, 역사 BL-R04/05와 82/16 보존. V1\~V6 기준선/제품 코드 변경 없음.
