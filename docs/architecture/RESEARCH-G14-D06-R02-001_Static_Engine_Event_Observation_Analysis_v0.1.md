# V5 G14 · V6 D06 — R02 엔진·이벤트·관측·의존성 정적 분석

## 범위 및 판정

RESEARCH-G14-D06-R02-001 / v0.1 / 2026-12-07 KST. R02의 공개 문서·고정 소스 텍스트 정적 비교 완료. 전체 R02 PARTIAL_STATIC: 실제 후보 패키지·로컬 해시·서명·전체 바이너리 의존성·사용자 설치 빌드·런타임 증거 미확보. R01 PARTIAL 유지. G14/D06 OPEN_PLAN_VERIFY, 실제 TV NOT_RUN. 본 문서는 신규 정식 REQ/AC/TV나 아키텍처 승인 아님. V1~V6 기준선·Master·코드 변경 없음. 실제 취득/설치/게임 실행/송신/비용/배포 별도 승인. DDX 권리 미확인 유지; 공개 문서의 개념 및 제한 비교만, 코드 복제·편입·빌드·실행 없음.

근거: [R00 연구 계획](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/bbea16bcbc8efc9722e38221ffddcd6fe8c94564/docs/architecture/RESEARCH-G14-D06-001_Integrated_Technical_Research_Plan_v0.1.md), [R01 고정 조사](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/30baee41686e52e308d2fcb0bea7071df1999c6c/docs/architecture/RESEARCH-G14-D06-R01-001_Candidate_Version_License_Build_Samples_v0.1.md), [V5 최종](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a7f92fff58cab4aa1d06dd2661123f4dc49c6f9b/docs/architecture/INV-V5-FINAL_Requirements_Baseline_v1.0.json), [V6 최종](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8c9d96841c8d473ee3717d68a3e1c4d885fa2571/docs/architecture/INV-V6-FINAL_Requirements_Baseline_v1.0.json). 출처 D01~D07은 본 문서 내부 증거 ID로, 감사 쟁점 D06 등과 별개.

## 1. 기술 구조 비교

| 후보 | 엔진 접근/관측 책임 | 데이터·인터페이스 | 주요 의존성 | 차단 조건 |
| --- | --- | --- | --- | --- |
| DDX | 게임 내 native 확장 라이브러리, 공통 wrapper/event registry; 게임별 adapter | HookContext, 명명된 이벤트 before/after, C/C# NativeAOT 클라이언트·JSON, 게임 저장 필드 | Windows x64 mingw-w64/UCRT 및 MSVC 게임 ABI; macOS Intel clang/SDK; C# .NET 10/NativeAOT; 리소스 패키지/API checkout 일치 | 권리 불명; 특정 build/기능별 검증 필요; Windows 캠페인 활성화 제한; 일반 client 로딩 자체가 관측 전용 아님 |
| Loader 0.26 배포 태그 | native DLL 로딩·GUI·로그·포함 확장 기능 | 로드 상태/오류 기록; 포함 plugin 각자 기능 | Windows x64, MinHook 런타임 포함 문서, GUI/설치 구성 | 포함 DLL 강제 활성화, 원본 경로 쓰기·메모리 변경 가능, 배포 설명 DDCore 미완성; 실제 패키지 미검증 |
| Loader main / DDCore·DDLua | 개발 문서상 이벤트 허브·생명주기·게임 개체 adapter·스케줄·지속 상태·Lua 런타임 | native.* 읽기, query.* 변경 가능, 의미 이벤트 pre/post; SDK/API 및 Lua | C++23/xmake, DKUtil, spdlog, nlohmann_json, xbyak, simpleini, Lua 5.4.9/sol2 3.5.0 문서, native ABI; 제3자 라이선스·실제 바이너리 의존 미검증 | main≠릴리스; DDCore/DDLua 포함 기능 항상 활성화; U1 사용자 수락 대기, 미확인 build·관측 안전성 미실증 |
| Blindest | 접근성용 게임 UI/텍스트·실시간 메모리 관측·입력 기능 | Prism 음성·combat/event log·UI 상태; 공용 구조화 이벤트 API 확인 못함 | MSVC/C++17, Prism static, Windows UI/WinHTTP 등(빌드 스크립트) | 게임 시작 활성화·입력 동작·업데이트 통신·로그; 관측 전용 분리 미검증; native Mac/Linux 미확정 |

DDX의 문서상 after는 해당 이벤트 context 변경이 무시된다는 뜻이지 전체 코드가 부작용 없는 read-only라는 보장 아님. DDCore의 native.* / post '只读'는 해당 payload 계약이며 로딩/엔진 접근/별도 action은 독립. Blindest는 접근성 표시 및 조작을 함께 제공하므로 화면 관측 기능만으로 원본/게임 상태 보호를 확정하지 않는다. 엔진 내부 이벤트 획득은 V5, 정규화·인증·승인·외부 전달은 V6. 세 후보를 동시에 설치/연결하거나 새 hook 구현 방식을 선택하지 않는다.

## 2. 중요한 발견 — DDCore 개발 소스

R01에서 로더를 주로 DLL 관리 후보로 분류했으나 R02에서는 고정 main의 아키텍처·event coverage·handoff 문서로 DDCore를 구조화 이벤트 후보로 추가 분류한다. 새 정식 기능이 아니라 R02 연구 분류 보완. 릴리스 0.26fix3 설명의 DDCore 미완성 경고는 그대로 유지. 개발 문서에 P0~P4 수락 및 U1 네 단계 작업 완료·추가 검수/사용자 수락 대기, P5 후속을 명시한다. handoff에는 당시 미커밋 변경·시험 빌드와 현재 manifest 불일치·일부 모의 기록·미확인 빌드 정책 예외가 명시되어 있어 저장소 조회 시점의 모든 실제 코드/배포 상태를 일치한다고 해석하지 않음.

| DDCore coverage 문서 구분 | 주제 행 | 사용 가능 표시 | 실행 중 수신 표시 |
| --- | --- | --- | --- |
| native.* | 91 | 90 | 29 |
| query.* | 11 | 10 | 4 |
| semantic | 44 | 44 | 34 |
| 후속 미구현 | 10 | 0 | 0 |
| 합계 | 156 | 144 | 67 |

출처 L04 표의 행을 그룹별로 직접 집계. 작성자가 test_events 로그에서 생성했다고 설명한 표의 값이며 원본 로그, 시험 환경, 실제 패키지·빌드, 수신 조건의 재현성은 미확보. available/seen은 구현 후보·작성자 기록 수준, 우리 VERIFIED/PASS 아님. semantic/native가 같은 사건의 다른 표현일 수 있고 query는 쓰기 가능하므로 156개 독립 게임 사건 또는 67개 실제 지원 기능으로 환산 금지. DDX 문서는 49개 포인트를 표기하며 작성자 확인·미시험을 구분; 두 표의 단위가 달라 숫자 우열 비교 금지. L06의 별도 U1 unknown-build 시험 주제 수와 L04의 coverage 행 수는 동일 분모가 아님.

## 3. 이벤트 매핑 후보 (R03 이관)

| 연구 사건 | 의미 | DDX 문서 | DDCore 개발 문서 | Blindest 정보 | 필수 검증 |
| --- | --- | --- | --- | --- | --- |
| E01 | 전투 시작/종료 | battle_start / battle_end | battle.start / battle.end; native.BattleCreatedEvent / BattleDestroyedEvent (수신 표시) | 전투 화면·텍스트 | 전투 세션 ID 독립 확인; 종료와 승리 분리 |
| E02 | HP 피해 | hp_damage: after result 실제 감소, amount 적용 전; hit 별도 | damage.post (수신 표시); damage.pre 변경 가능 | 전투 팝업/텍스트 | amount/result 혼동 금지; DoT·hit 중첩을 별도 의미로 보존 |
| E03 | 회복/스트레스 | hp_heal / stress_damage / stress_heal | heal.post / stress.post (수신 표시) | 전투 안내·텍스트 | 단위 HP/stress와 방향 명시; 결과 값 근거 확인 |
| E04 | 처치/사망 | kill은 공격자 대상 사건; death는 영웅 사망 문서상 미시험 | actor.death 및 native.MonsterDeathEvent 수신 표시; native.HeroDeathEvent 미수신 | 문자열/화면 추정 가능 | 몬스터/영웅 분리, kill과 사망 중복 검증; 사망 원인 모름 허용 |
| E05 | 아이템 사용/획득 | item_used 작성자 확인 표시; loot_queue/item/generated는 지급 완료 아님 | inventory.add 수신 표시; native.HeroUsedItemEvent 미수신 | 인벤토리·획득 로그 | 아이템 생성/큐/인벤토리 반영/소유 변경 분리; 비동기 순서 |
| E06 | 원정 시작/종료 | raid_start는 로딩; raid_ready는 입력 준비/재로드; raid_finish | raid.start / raid.finish 수신 표시; native.RaidGoalsCompleteEvent 수신 표시 | 원정 UI 및 결과 화면 | 준비/재진입/목표 완료/원정 종료 별도 |
| E07 | 골동품·기벽 | curio_result 선택 결과; curio_apply 실행; quirk_add after는 성공 여부 | hero.quirk 수신 표시; curio 관련 query는 관측 실행 아님 | 골동품/텍스트·기벽 표시 | 예측/적용 분리; 기벽·질병 ID 및 결과 구분 |
| E08 | 자원/경제 | loot_generated 문서상 집합 인벤토리; 개별 테이블 기여 불명 | estate.currency / inventory.add 수신 표시 | 마을 자원 화면 | 변화량/잔액/자원 단위/권위 분리; 지급 실행 아님 |
| E09 | UI·대사 | bark 문서상 미시험; source/type/text 후보 | app.state / town.event 수신 표시 | Prism 음성·대사·로그 | 텍스트 의미 추정, localization ID와 표시문 분리 |

이 표는 출처별 후보/제약을 비교한 것이며 실제 Bridge API 명세나 데이터 필드/정식 ID 결정 아님. 특히 DDX damage 결과와 hit, DoT와 damage는 서로 겹칠 수 있음. raid_start/raid_ready의 의미, loot_queue와 실제 획득, quest 목표 완료와 보스 처치 구분. DDCore native.InventoryAddItemEvent/raid.start/estate.currency 등에 비주 스레드 기록이 있으며 수신 순서는 게임 사건 발생 순서와 동일하지 않을 수 있음. Blindest의 전투 텍스트 소스는 문구 평탄화·힌트 비교·150개 로그 버퍼를 포함; 언어/표시·누락·유한 버퍼 때문에 기계 이벤트 원본으로 간주 금지.

## 4. 데이터 관측과 외부 연결 경계

| 경로 | 근거 유형 | 현재 활용 가능성 | 검증/제한 |
| --- | --- | --- | --- |
| 정적 파일/모드 정의 | STATIC_DEFINITION | 기존 Parser/Index 재사용 | 런타임 사건 증거 아님 |
| 수동 Save 상태 차이 | INFERRED_SNAPSHOT_DIFF | 두 시점 변화 가상 fixture | 중간 사건·순서·실제 시간 미상; 실제 사용자 Save 제외 |
| DDX 이벤트 context | DOCUMENTED_EVENT_CANDIDATE | 독립 mock의 의미 비교 | 실제 특정 build/phase/ID/관측 시험 필요; callback 객체 수명 제한 |
| DDCore 이벤트 topic | DOCUMENTED_EVENT_CANDIDATE | 독립 mock의 topic·읽기/쓰기 구분 | 릴리스 대응·payload 수명/스레드·중복/누락·권리/격리 실증 필요 |
| Blindest 화면/텍스트/로그 | PRESENTATION_OR_INFERRED | 표시 문구/접근성 비교 | 다국어·UI 표시와 실제 사건 구분; debug 로그/외부 송신 미승인 |
| V6 Bridge | MOCK_EVENT | 게임·서비스와 분리된 fixture | 실제 연결/송신/게임 조작/기기 출력 없음 |

추천 R03 최소 공통 필드 후보: source/instance/session/campaign surrogate·build/revision, source_event_type, normalized_type, evidence_kind, phase, event_time(없음 허용)/received_time, source_sequence(없음 허용), actor/target 식별자, resource/item ID, amount/unit/result, correlation/dedup key, provenance, validation/permission/processing status. source 자체 식별자와 정규화 값 병행, 실제 시간·ID·결과를 임의 보정하지 않음. 콜백 포인터/내부 주소·인증정보·실제 Save 원문을 외부로 전달하지 않음. 메모리 핸들 수명/스레드 경계는 후보 비교만 하며 구체 engine 코드·API/ABI 구현 미선택. 상태 연결/지원/권한/시험/실행 구분. 동작 여부가 불명확하면 자동 재실행 금지. V6 실제 송수신·공개·게임 변경은 독립 승인.

## 5. 위험 및 후속 판정

| 항목 | 발견 | 처분 | 관련 기존 TV |
| --- | --- | --- | --- |
| K01 | 빌드/API/ABI·패키지와 소스 대응 미확인 | UNKNOWN/BLOCKED_INPUT. 사용자 빌드/해시 및 출처·권리·격리 확인 후만 실제 시험 | V5-TV-04/06, V6-TV-04 |
| K02 | DDX 권리 미확인 및 Windows 활성화 범위 제한 | BLOCKED_RIGHTS/APPROVAL. 관측 전용 격리 입증 필요 | V5-TV-02/03/06, V6-TV-02/03 |
| K03 | Loader 포함 DLL 항상 활성화; tag/main/asset 불일치 | BLOCKED. 실제 package manifest·의존성·자동 실행 여부 정적 검사 후 판단 | V5-TV-02/03/04/06, V6-TV-03/04 |
| K04 | DDCore 개발 문서 U1 수락 대기·미확인 build 제한/예외 | OPEN. 미확인 빌드에서는 우리 정책에 따라 전체 실제 실행 차단; 작성자 예외 채택 안 함 | V5-TV-04/06, V6-TV-04 |
| K05 | Blindest WinHTTP 및 GitHub API HTTPS updatecheck 코드 직접 확인 | 네트워크 가능성 정적 확인. 실제 통신/전송 필드·자동 실행·차단 여부 미실증; 외부 송신 차단 요구 | V5-TV-02/03, V6-TV-02/03/06/14 |
| K06 | 이벤트 겹침·스레드·포인터 수명·순서 불명·재로드 | fixture로 정규화/중복/재연결/불명 확인; 실제 사건 입증 별도 | V5-TV-05, V6-TV-05/07/08 |
| K07 | 로그·설정·상태 저장·입력 변경·제3자 의존성 | 원본/실제 Save RO, fixture 격리, 보호 해시·종료/복구·제3자 라이선스 증거 필요 | V5-TV-02/03/06, V6-TV-02/03/14 |

판정: DDX와 DDCore를 구조화 이벤트의 두 비교 후보로 병렬 연구(DDX 권리 차단, DDCore 배포/수락/격리 차단). Loader는 로딩 책임 비교, Blindest는 표시/관측 보조. DDCore의 MIT 저장소 원문은 R01 확인; 모든 포함 의존성·게임 바이너리 및 배포 권리 확인 아님. 특정 후보 채택·개발 API 선택·실제 표본 획득 승인 없음.

## 6. R03 Mock Bridge 인계

| 기존 시나리오 | 보강할 가상 입력/조건 | 예상 판정 | 관련 TV |
| --- | --- | --- | --- |
| M01 | E01~E09 중 같은 전투의 damage/hit/DoT 및 다른 source instance, before/after·값 단위 | 의미 구분·상관 관계 기록·미리보기만, 실제 I/O 0 | V6-TV-04/05/07 |
| M02 | 수동 snapshot 2개와 가상 직접 이벤트/텍스트 | 추정/직접/모의 분리, 미상 필드 보존 | V6-TV-05 |
| M03 | 가상 native/semantic 중첩·외부 인증 실패·재전송·승인 철회 | 중복 부작용 0, 모의/실제 승인 분리 | V6-TV-02/06/08 |
| M04 | 서로 다른 시각/순서·재로드·응답 유실·처리 실패 | 미확인 재실행 금지, 수신/실행 결과 분리 | V6-TV-03/06/08 |
| M05 | 개체 ID 충돌·비밀 필드·원문 텍스트와 허용 필드 | 비밀 원문 노출 0, 거부 사유와 근거 보존 | V6-TV-02/06/14 |
| M06 | 실제 provider·파일 쓰기·네트워크·장치 호출의 차단 fixture | 실제 부작용 0, fixture 불변 및 모의 표시 | V5-TV-02/03, V6-TV-02/03 |

R03은 가상 데이터만 사용한 시험 설계 후보; 구현/실행 별도이며 위 사례는 신규 TV ID가 아님. R04 실제 격리 시험 진입 불가: R01-C~E 환경·표본·권리, R02 binary static 검증, 별도 실증 승인 미충족. G14 전체 AI/SYS/ECO/DUN/GFX/THM/CM 등 잔여 그대로. V1 우선, A02~A06 독립, 기존 BL-R04/05 및 7 위험/RIGHTS OPEN.

## 7. 고정 출처 등록부

| 증거 ID | 후보 | 고정 원문 | 파일 blob SHA | 확인 범위 |
| --- | --- | --- | --- | --- |
| D01 | DDX | [원문](https://github.com/coderdifference/ddx/blob/6417ea9c36d8e48ebe0a70b3e42236aa656d81a3/README.md) | b153e34a0298cb2db48b7b64e5255dddb3977e73 | 플랫폼·활성화·빌드 의존 |
| D02 | DDX | [원문](https://github.com/coderdifference/ddx/blob/6417ea9c36d8e48ebe0a70b3e42236aa656d81a3/docs/architecture.md) | dbbe2ef7676f670d6f89d58a6c8132fcc5de8427 | native boundary·이벤트 레이어 |
| D03 | DDX | [원문](https://github.com/coderdifference/ddx/blob/6417ea9c36d8e48ebe0a70b3e42236aa656d81a3/docs/12-hook-points.md) | ca4c971e86e1b6ea906103b585275c601730a8ce | 이벤트 의미·phase·제약 |
| D04 | DDX | [원문](https://github.com/coderdifference/ddx/blob/6417ea9c36d8e48ebe0a70b3e42236aa656d81a3/docs/08-testing-and-debugging.md) | e4f5dcd1863ebb1be53ad238b9a32783899e0f99 | 로그·시험 분리 |
| D05 | DDX | [원문](https://github.com/coderdifference/ddx/blob/6417ea9c36d8e48ebe0a70b3e42236aa656d81a3/docs/build-and-release.md) | abce79038bf78c585585c590c015267e6aa5a974 | 의존성·권리·패키지 |
| D06 | DDX | [원문](https://github.com/coderdifference/ddx/blob/6417ea9c36d8e48ebe0a70b3e42236aa656d81a3/docs/10-limits-and-distribution.md) | b118c027f299bf24bbab4787e2b8a8572f6e85b6 | 플랫폼·namespace·비활성화 |
| D07 | DDX | [원문](https://github.com/coderdifference/ddx/blob/6417ea9c36d8e48ebe0a70b3e42236aa656d81a3/docs/13-native-clients.md) | d69bfad16eb222dd5f6d5619e2a6ca7294e95c26 | callback lifetime·API·저장 |
| L01 | Loader tag 0.26 | [원문](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/ae036f1db9e53a91907e1313847687ec75ffcbb2/README.md) | a7ed8ff7694c7a1ca7528db37e6ee7ae9cb3f885 | 배포 태그 기능·제한 |
| L02 | Loader main | [원문](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/README.md) | 662045364eb5b86e58487b99f808bc59ebabaf02 | 기본 활성화·로그·포함 기능 |
| L03 | Loader main | [원문](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/02-architecture.md) | 1cc800c9742cff362712290a6e15a5ff62732398 | DDCore·DDLua·ABI·의존성 |
| L04 | Loader main | [원문](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/07-event-coverage.md) | 413f12d549f2db6161508fea6ef0f4be3652a3db | 작성자 이벤트 수신 표 |
| L05 | Loader main | [원문](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/README.md) | 404fa79f749b69d4268b6bd9d880e57a41d3e9af | P0~P4/U1/P5 단계 |
| L06 | Loader main | [원문](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/08-handoff.md) | 8fe307fe8d941cf58dd3cf21b31a4d88676ef7f6 | 미확인 빌드·후보 시험·미수락 위험 |
| L07 | Loader main | [원문](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/xmake.lua) | c37af54b4f6802a467f065f6dc903aeaac82338e | 빌드 구성 |
| B01 | Blindest | [원문](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/README.md) | 0b895a0977f61659cce1f4a134a802289d98830d | UI·음성·로그·업데이트 |
| B02 | Blindest | [원문](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/build.ps1) | 423396ea126773cba7d7429d01ca2ab22825b655 | Windows 빌드·Prism·WinHTTP |
| B03 | Blindest | [원문](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/src/core/updatecheck.cpp) | ce996eead5d41ff5d5a8179b4c4a0f8174e5f606 | HTTPS 업데이트 확인 코드 |
| B04 | Blindest | [원문](https://github.com/Vicorin/Blindest-Dungeon/blob/85ed4563a1c6bb47414db63125a9b4d28dcd3bd5/Source/Mod/src/raid/combattext.cpp) | 0c190066b51cc1901ef0781f45cb238f31cc5772 | 전투 텍스트·유한 로그 버퍼 |

총 18개 공개 파일을 고정 ref로 직접 조회(관련 문서 및 선택 소스 텍스트). 전체 repository 소스 전수 감사, 실제 패키지 binary import/export/서명/해시/통신/실행 검증은 아님. R02 문헌 정적 분석 완료·전체 PARTIAL_STATIC. 다음 R03 독립 mock 설계와 병렬로 R01 잔여 표본·빌드·권리 확인을 관리한다.
