# MP-CR-03 — 신규 NAV·EXT·ERR 요구사항 및 통합 Plan 보완 v0.1
2026-12-07 KST | SCOPED_LOGICAL_PLAN_INTEGRATION_COMPLETE / DETAIL_TRACE_VERIFY_OPEN

## 1. 권위와 운영
[PLAN-HANDOFF-001](https://app.notion.com/p/42fc68f5db4c812b92e8fad04db876ad), [Master Plan](https://app.notion.com/p/42ec68f5db4c81539054f0075a3a7709), [통합 추적 맵](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/082888c650f9a20ae1a937e4bfd51a60e53176bb/docs/architecture/MP-CR-03-NAV-EXT-ERR-INTEGRATION_v0.1.json) — blob 4c0859d0900acfc76c0792b145c754347f20e3fe. 제공된 Inventory와 현재 docs/plan-01-traceability Inventory blob 일치(fcdac4a687e54575e61f156cea21ea052da9957d). 이미 승인 등록된 NAV/EXT/ERR 요구사항을 중복 생성하지 않고 기존 MP01~06에 논리 보완하고 MP07~12에 인계한다. 원문 복구 작업 없음.
현행 MASTER-PLAN의 2026-12-07 사용자 승인 운영 원칙 적용: V1~V3 일괄 동결은 미착수 버전에 대해 철회, V1 및 실제 구현 착수 범위의 기준선/Plan/Tasks 동결 유지. 미착수 V2~6 승인 요구사항 직접 개정 가능, 기존 ID 우선, 변경 이력 및 GitHub 동기화, 구현 착수 시 동결. 사용자 이전 표현과 구분하여 인계 문서의 V1 보호를 적용한다. 신규 물리 계약·모듈·권한·후속 버전 선구현 승인 아님.

| 고정 입력 | commit | blob |
| --- | --- | --- |
| handoff | [ba1016ac](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/ba1016ac8a9855f2fabd95acd33e02fb0b86709b/docs/architecture/PLAN-HANDOFF-001_NAV_EXT_ERR_v1.0.md) | 22bfa8247e75af4b0396e91c8711e88d576a3f4f |
| inventory | [cd474778](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/cd474778e489532269534b3162a1b1824654de5e/docs/architecture/PLAN-01-INTEGRATED-REQUIREMENT-INVENTORY.md) | fcdac4a687e54575e61f156cea21ea052da9957d |
| nav | [7636e6f1](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7636e6f17b83a75ea671eaf2348e8ab83b08eb45/docs/architecture/NAV-MATRIX-001_NM-A06_R002_NM-A07_R001.json) | 96e19af7471733e84f19bd2c03f20b810d85dce7 |
| sync | [9ca7b1d3](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/9ca7b1d309e7df96d160dfd4be9454448585f475/docs/architecture/NAV-MATRIX-001_NM-A07_R002_Sync_Check.json) | 0f34849196fd3738afde1b3a7f06ec565f8567ec |
| ext | [aa476468](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/aa47646840a7a76cf5aca6cbe1a9c87bbec1339b/docs/architecture/INV-V3-CR-EXT-001_R002_Formal_Baseline_Delta.json) | e3a6a0f9db8ec70f51db1e735fc2c09aecae9c6b |
| err | [80cc6282](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/80cc6282d2f513a2fa0e8e2db226565bd4ce0509/docs/architecture/CR-V2-ERR-001_R001_Change_Set.md) | 6a297845e63e585d9adb89509752551a9be1a13a |
| base | [878498e6](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/878498e61c8598ddeaf5533e02a68b434d3272f9/docs/architecture/INV-FIX-30_V3_Final_Requirements_Baseline_v1.0.json) | 535fcba5b3465257e40e6d1f83ebd8531e075d26 |
| v4 | [e30d3aa3](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/e30d3aa3274569713a2521044056cb7f5d86404f/docs/architecture/INV-V4-FINAL_Requirements_Baseline_v1.0.json) | d17c0ff665539015ca71050b4f289cb85ea30928 |
| baa | [1f0268e4](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/1f0268e46d361a8769b55b2e5389c4f92f132d78/docs/architecture/INV-FIX-06-12_V3_BAA_Review_Revision.json) | 18c61b08b11e925624ea98a08b5eb91aaa7c6f45 |
| prior | [becf7822](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/becf7822ff4b21fea6bd1272b528967d5f60cb7f/docs/architecture/MP-CR-02-V3-AC-TV-IMPACT-MAP_v0.1.json) | 91d068dce48dc91148890bb4187dcb95d863083b |
| arch | [6b0c228c](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/6b0c228cbe9bb8a9173f66dcd294f20974d39e93/docs/architecture/MP-02-ARCHITECTURE-RESPONSIBILITY-MAP_v0.1.json) | f00f113db3bedf0dfd752c028c677d8bce698ec0 |
| bm | [4da365b3](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/4da365b3bbe2cae078845015ab92668e201136c3/docs/architecture/BM01-LLE-20261207-Evidence_Integration.json) | 97952b03cd2269c5136810218fc3e8a83837face |
| bm2 | [b0f96f31](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/b0f96f31fa0544d54aa55354641266dc0048b439/docs/architecture/BM02-Sunward-Isles-Analysis-Handoff.md) | ddf5984b29c10d4e74fa7ce6b06b3be558fdb282 |

## 2. 현행 요구사항 / 추적
V3 FIX30+EXT R002 = 265 REQ/365 AC/141 TV(140 활성/1 보류), NAV22/32/15, P0 121/P1 135/P2 9. 17 정식 신규 ID는 이미 승인·등록된 EXT R002, 이번 작업의 신규 ID 발급0. 기존 259/359/136 역사. V1 9/51, V2 9/49, V3 10/55(155 menu occurrences), V4~6 실제 수 미확정. V4 96/96/40, V5 35/35/17, V6 24/24/14 유지.
| REQ | AC | TV | 정의 |
| --- | --- | --- | --- |
| V3-NAV-017 | V3-NAV-AC27 | V3-NAV-TV11, V3-NAV-TV14 | 설정 내부에서 외부 링크·외부 애드온·내부 애드온·사용자 가이드 관리 |
| V3-NAV-018 | V3-NAV-AC28 | V3-NAV-TV11, V3-NAV-TV15 | 외부 링크 기본 ON, 나머지 세 종류 각각 기본 OFF |
| V3-NAV-019 | V3-NAV-AC29 | V3-NAV-TV12 | 외부 애드온은 별도 실행 도구 등록 |
| V3-NAV-020 | V3-NAV-AC30 | V3-NAV-TV13 | 내부 애드온은 프로그램 확장 모듈 등록 |
| V3-NAV-021 | V3-NAV-AC31 | V3-NAV-TV11, V3-NAV-TV15 | 사용자 가이드는 웹/로컬 문서 등록 및 조회 |
| V3-NAV-022 | V3-NAV-AC32 | V3-NAV-TV14 | 비활성화 시 데이터 유지 |
기존 ID 충돌0, REQ↔AC6/AC↔TV9 양방향 불일치0. 기존 TV 역할 미추정. 6개 모두 P1; 제품 NOT_RUN. A11 설정 후보: 등록 유형/ID/순서/개별 표시/활성화/유효성/설정 revision, 외부 링크 ON, 외부/내부 애드온/사용자 가이드 각각 OFF. 유효+활성 Home 노출, 숨김 공간 미점유, 데이터 보존. 기존 EL-01~15/CG-R01/02/제작자 가이드 유지. 내부 route vs HTTP/HTTPS 명시 클릭 vs 외부 executable 명시 실행 분리, 내부 addon 호환/권한 검증 실패 차단, 실제 loader/manifest/package/isolation/rights 미확정.

## 3. NAV — 승인된 방향 및 문맥
| 관리 ID | 출발 | 목적지 | 버전 |
| --- | --- | --- | --- |
| NM-036 | 몬스터 목록 | 몬스터 뷰어 | V2+ |
| NM-085 | 몬스터 목록 | 몬스터 구성 | V2+ |
| NM-086 | 몬스터 목록 | 몬스터 도감 | V2+ |
| NM-087 | 몬스터 목록 | 몬스터 스킨 | V2+ |
| NM-088 | 몬스터 목록 | 몬스터 설정 | V2+ |
| NM-042 | 골동품 목록 | 골동품 뷰어 | V2+ |
| NM-089 | 골동품 목록 | 골동품 도감 | V2+ |
| NM-090 | 골동품 목록 | 골동품 스킨 | V2+ |
| NM-091 | 골동품 목록 | 골동품 설정 | V2+ |
| NM-047 | 던전 목록 | 던전 뷰어 | V2+ |
| NM-092 | 던전 목록 | 던전 구성 | V2+ |
| NM-093 | 던전 목록 | 던전 도감 | V2+ |
| NM-094 | 던전 목록 | 던전 스킨 | V2+ |
| NM-095 | 던전 목록 | 던전 설정 | V2+ |
| NM-053 | 마을 모습 | 마을 뷰어 | V2+ |
| NM-096 | 마을 모습 | 마을 구성 | V2+ |
| NM-097 | 마을 모습 | 마을 도감 | V2+ |
| NM-098 | 마을 모습 | 마을 스킨 | V2+ |
| NM-099 | 마을 모습 | 마을 설정 | V2+ |
| NM-009 | 영웅 뷰어 | 전투 시뮬레이션 | V3+ |
기존 영웅5 (NM-001, NM-081, NM-082, NM-083, NM-084) 유지. 정확 Source/RecordRef/revision 및 관련 Workspace, 지원/해당 여부 확인, 선택 카드/패널에서 제공; 전체 목록 반복 버튼 금지. 마을 시설/전체 문맥 분리. Back 시 query/filter/sort/view/scroll/selection 복원, 미지원/삭제/stale/다른 출처/dirty 보호. NM-009는 CS 선택 영웅 진입만, C06 영웅/몬스터 구성 입력 별도; 실행/저장 자동화·역전파 금지, V1/V2 불변. C 인라인 참조/담당 편집·오류/연관 작업, 16개 반복 버튼 억제 후보는 대체 경로 검증 전 기능 제거 금지. D 도감9 및 원본 조회11 내부 유지. 109 관리 ID/130 방향/6 alias는 승인 원문 및 sync 기록 수, 전체 130행 재감사 아님. 8개 보류 및 동적 목적지 유지, 실제 route IDs 미확정. V2 개별 REQ/AC/TV 전수 매핑 OPEN.

## 4. ERR — 기존 권위 재사용
V1 LG-01~22/ERR-AC01~08 기존 유지, V2 Home 경로/데이터/모드/모드 관리/스킨/번역/Workspace/Export 유형별 미해결 수·목록·관련 이동·자동 갱신 및 상태바/로그 연계. 동일 미해결 원인·대상 1건, Warning 분리, 로그 삭제≠해결, 기존 상태 저장소 재사용. 비활성 확장/미등록/취소/빈 결과/미지원 자체를 무조건 오류로 분류하지 않음. 오류 identity/scope/occurrences/evidence/state/recheck 및 실제 저장·동기화 권위는 세부 Plan 후보; 오류 상태와 로그/Task/Result/검증 결과 독립. V3 AMM 원인/해결 후보 및 BAA 선택·일괄 재검사·전후 비교·승인 기반 수정. V4 AIC 생성/수정 유효성·충돌·추천·검증. V5/6 통합 원칙만, 상세 보류.
| 기존 REQ | 기존 AC | 직접/활성 TV | 조건부 TV |
| --- | --- | --- | --- |
| V3-AMM-003 | V3-AMM-AC03, V3-AMM-AC26 | V3-AMM-TV03, V3-AMM-TV09 | — |
| V3-AMM-004 | V3-AMM-AC04, V3-AMM-AC27 | V3-AMM-TV04, V3-AMM-TV05, V3-AMM-TV06, V3-AMM-TV07 | — |
| V3-AMM-007 | V3-AMM-AC07, V3-AMM-AC28 | V3-AMM-TV08, V3-AMM-TV09 | — |
| V3-AMM-008 | V3-AMM-AC08, V3-AMM-AC26 | V3-AMM-TV03, V3-AMM-TV08, V3-AMM-TV09 | V3-AMM-TV08 |
| V3-AMM-011 | V3-AMM-AC11, V3-AMM-AC29 | V3-AMM-TV10, V3-AMM-TV16 | V3-AMM-TV10 |
| V3-AMM-021 | V3-AMM-AC21 | V3-AMM-TV03, V3-AMM-TV07 | — |
| V3-AMM-022 | V3-AMM-AC22, V3-AMM-AC33 | V3-AMM-TV15 | — |
| V3-AMM-024 | V3-AMM-AC24, V3-AMM-AC34 | V3-AMM-TV15, V3-AMM-TV16 | V3-AMM-TV16 |
| V3-BAA-001 | V3-BAA-AC01, V3-BAA-AC27 | V3-BAA-TV01 | — |
| V3-BAA-002 | V3-BAA-AC02, V3-BAA-AC27 | V3-BAA-TV01 | — |
| V3-BAA-013 | V3-BAA-AC13, V3-BAA-AC33 | V3-BAA-TV11, V3-BAA-TV13 | — |
| V3-BAA-018 | V3-BAA-AC18, V3-BAA-AC33, V3-BAA-AC36 | V3-BAA-TV13, V3-BAA-TV11 | — |
| V3-BAA-019 | V3-BAA-AC19, V3-BAA-AC36 | V3-BAA-TV07, V3-BAA-TV13 | — |
| V3-BAA-020 | V3-BAA-AC20, V3-BAA-AC37 | V3-BAA-TV14, V3-BAA-TV18 | V3-BAA-TV18 |
| V3-BAA-022 | V3-BAA-AC22, V3-BAA-AC38 | V3-BAA-TV16, V3-BAA-TV15 | V3-BAA-TV15 |
| V3-BAA-023 | V3-BAA-AC23, V3-BAA-AC39 | V3-BAA-TV17 | — |
| V4-AIC-007 | V4-AIC-AC07 | V4-AIC-TV02 | — |
| V4-AIC-009 | V4-AIC-AC09 | V4-AIC-TV03 | V4-AIC-TV05 |
| V4-AIC-012 | V4-AIC-AC12 | V4-AIC-TV02, V4-AIC-TV04 | — |
인계 표 V3 16/V4 3 기존 REQ의 AC 및 직접/활성/조건부 TV 집합 대조 불일치0. JSON에 원래 조건 및 context/deferred도 보존. 기존 V3 AMM 8은 MP-CR-02 범위와 중복, BAA 8은 추가 추적 범위(기존 AC14/TV9, 기존 공식 ID). 이전 MP-CR-02 167/245/104에 EXT 및 ERR V3 참조 합집합 181/265/118. 이는 연결 ID 범위 확대이며 전체 265/365/141 전수 의미 검토가 아니다. V4 AIC 3은 별도. V2 COM-V2-19 임시 그룹, LG/ERR/COM 개별 정식 대응 미해결. 추천→미리보기→검증→사용자 승인→Workspace 변경→재검사, 오류 원인 해소 확인만 해결. AI 응답/승인/로그 삭제/취소를 해결 또는 PASS로 처리 금지.

## 5. 통합 Plan 변경
| 단계 | 논리 보완 및 후속 인계 |
| --- | --- |
| MP-01 | Use current version-specific governance; EXT formal delta + NAV/ERR approved group overlay; original snapshots historical; source IDs unchanged; record BM evidence separately; no historical recovery. |
| MP-02 | No new modules/services/edges: internal route A09 pure, settings A11/I11, diagnostic projection A19/I12, repair A13/A14 and analysis A15; internal addon loader/isolated boundary unresolved, no authority escalation. |
| MP-03 | Logical candidates: NavigationContext exact reference + origin context; extension settings entry/type/enable/visibility/validity and separate order revision; error identity cause+target/scope with evidence, occurrences and unresolved status separate from log events; no new database, physical identity/storage/retention open. |
| MP-04 | Navigation edge distinct from content relation and invocation; 19+1 approved directional routes with held/dynamic targets unresolved. Error-to-record/file/evidence and analysis recommendation links are distinct from resolution and dependency. Addon declaration/reference not execution authorization. |
| MP-05 | Pure RouteResolution; internal route vs browser vs external process intent distinct; A11 persistence, A19 diagnostic projection, A14 validation; P01→A19 and P02 independent approved calls only. Error recheck/repair candidate, no direct A14→A19 or implicit callbacks; extension permission/compatibility/rights checks fail closed; physical launcher/loader/API open. |
| MP-06 | Selected card/panel 19 directions + existing hero 5, conditional NM-009; inline reference/related action reuse. Home error list/count and existing status/log shared projection. Settings four extension kinds, optional valid+enabled sections, hidden no layout space. 10/55 unchanged; 16 suppression candidates only after equivalent access confirmed; actual Figma/route open. |
| MP-07 | Error analysis/recommendation→preview→validation→explicit user approval→A13 commit→recheck; preserve source/Save, dirty, failed/partial/recovery, revision, exact targets; no addon direct writes; no automatic resolution from logging or approval. |
| MP-08 | Legacy route/Favorite/Pin/selected context, extension order/hidden/enabled/data and error history/unresolved state migration candidate; actual schema/IDs, user confirmation/backup/copy/validate/rollback; no V1 retroactive changes. |
| MP-09 | Existing NAV01–06, HC-006/D-11 V09, EXT TV11–15, LG/ERR/COM and AMM/BAA/AIC existing roles; X01–10 fixtures, independent rights/technical gates; BM01 static evidence only, issue #47 separate; BM02 BLOCKED_INPUT. |
| MP-10 | V1 implemented range frozen and existing Tasks continue; V2+ approved current revision may change until implementation starts; schedule NAV/ERR V2, EXT/CS/error repair V3, AIC V4; no speculative estimates or premature implementation. |
| MP-11 | Internal addon compatibility/versioning/manifest/permissions/isolation/rights and external executable intent details open; preserve public service contracts and reuse; no plugin framework/package/provider approved. |
| MP-12 | Verify version scope, actual links, error-state consistency, extension and permission/rights regression, source protection, formal trace and open gates; retain distribution policy and actual test evidence separate. |
| 호출 후보 | 기존 허용표 쌍 | 보호 |
| --- | --- | --- |
| INTERNAL_ROUTE | P02→A09 | A09 pure metadata; P02 navigates; exact reference support before action |
| EXT_SETTINGS | P01→A11, P02→A11, A11→I11 | settings storage candidate under approved ownership; addon dispatch not approved |
| ERROR_PROJECTION | P01→A19, A19→I12 | P02 consumes public frontend projection; no P02→A19 or duplicate error DB; authority/lifecycle physical open |
| ERROR_RECHECK | P02→A14, A14→I05, A14→I08 | validation on exact snapshot; error-state projection reconciliation candidate, not A14→A19 |
| ERROR_REPAIR | P02→A15, P02→A13, A13→A14, A13→I08, A13→A04 | analysis and approval/commit separated; BAA physical owner open; no new dispatch |
| AI_CANDIDATE | P02→A14, P02→A13 | existing validation and approved workspace only; V4 AIC physical service open |
기존 40 모듈/97 간선/20 서비스 유지. 6개 후보 흐름 membership 검사 미등록0; 실제 DI/dispatch/import 검증 아님. P01→A19, A19→I12, P02는 frontend 공개 projection 사용; P02→A19/A01, A14→A19 직접 호출 금지. A09 순수 metadata, A11/I11 설정, A13만 Workspace 변경, A14 필수 검증. 외부 실행 및 내부 addon 물리 책임/권한/격리, 오류 단일 권위 및 수명 주기/중복키 결정은 상세 Plan. 추천은 변경 권한 아님. 기존 MP-CR-01/02, Resource/Scene/Guide/MTL/CS/배포 보호 계약 유지.

## 6. MP09 검증 인계
| 관리 키 | 사용자 흐름 | 기대 결과 |
| --- | --- | --- |
| X01 V2 | Home 오류 행→정확 담당 Viewer/설정→복귀 | 동일 Source/RecordRef, 검색/선택/스크롤, 미지원 안내, 같은 오류 상태/집계 |
| X02 V2 | 오류 원인 재검사 성공/실패, 로그 삭제, Warning 발생 | 해결은 원인 해소 확인만; 로그 삭제로 상태 변화 없음, 경고 분리, Home/상태바 일치 |
| X03 V2+ | 선택 객체 카드→지원 소분류→Back | 19개 방향(해당 시), 영웅 기존 5 회귀, 동일 객체/출처/dirty 보호, 반복 버튼 노출 최소화 |
| X04 V3 | 영웅 뷰어→CS→복귀 | 선택 영웅 참조 유지, C06 구성 가져오기 분리, 가상 실행 자동화/역전파 금지 |
| X05 V3 | 확장 설정 OFF/ON, 유효·빈·무효 등록, 재시작 | 기본값, 개별 숨김, 공간 미점유, 등록값 복원, 기존 링크/도움말/제작자 가이드 유지 |
| X06 V3 | 외부 애드온 유효/무효 경로 및 실행 실패 | 명시 실행만, 실패 안내; 오류 분류/집계는 계약 확인 후 결정; 다른 작업 지속 |
| X07 V3 | 내부 애드온 호환성·권한 실패 | 실행 차단, 원본/Save 불변, 미검증과 실행 성공 구분 |
| X08 V3 | Home 오류→AMM 분석→BAA 미리보기/승인/검증→재검사 | 충돌/누락/로드 순서 근거, 수정 전후 비교, Workspace만 적용, 실패 복구 및 같은 오류 상태 갱신 |
| X09 V4 | AI 후보 생성→형식/참조/충돌 검증→해결 추천→사용자 검수 | 추천≠검증≠해결, 필수 게이트 우회 금지, 실제 성공/부분 실패/미검증 분리 |
| X10 V3+ | 기존 메뉴/저장 참조/확장 설정 호환 | 10/55 회귀, 저장 참조 미확인 시 자동 변환 금지, 기본 가이드/링크 보존 |
10개 인계 후보는 신규 정식 AC/TV 아님. 실제 시험 전 PASS 금지. 기존 NAV01~06, HC-006/D-11 V09, EXT TV11~15, LG/ERR/COM/AMM/BAA/AIC 수락/검증 범위 유지. BM01 정적 근거17 영역/21 연구 사례, DSL 경계 후보 issue #47(884건/177파일은 보고 근거, 실행 문법 확정 아님), BM02 비교 표본 입력 미제공 BLOCKED_INPUT. 신규 정식 기능/검증 ID 아님; A03~05 정적 근거만, 실제 게임/제품 시험 및 권리 상태 승격 금지. BM01 원본 ZIP 재분석 없음.

## 7. 종료 조건
이번 작업의 범위: 승인된 NAV·EXT·ERR 상위 설계 반영 및 기존 추적 증분. Master 6/12, Review 유지, MP07 다음. 실제 Route/dynamic/held8, V2 개별 매핑, V1/V2 전수 의미 감사 및 기존 G13~15/BL-R04·05/IA-15, addon API/권한/격리, 오류 identity/lifecycle/재검사/저장 및 UI/Figma/DI, V5/6 오류 상세, PH-TV15/G14/D06/D18/P04-I02~08/7 위험/RIGHTS OPEN. 과거 문서 복구 제외. 새 요구사항 ID 발급0, 물리 승인 모듈/간선0, 제품 시험0. 기존 inventory 이미 반영되어 재작성하지 않음. 설계 브랜치만 기록, main/제품 코드/Tasks/Figma/LICENSE 변경 없음.
