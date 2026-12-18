# DP2-06 — 도감·전문/공용 편집 상세 설계 v0.1
2026-12-07 KST | DOMAIN_DESIGN_DRAFT_COMPLETE / USER_REVIEW / TECHNICAL_VERIFY_OPEN

## 1. 범위 및 기준
[상세 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/6c5fba73e12fc042ab6240689c3bf0fee75ff7fa/docs/architecture/DP2-06-CODEX-EDITOR-FUNCTION-TRACE_v0.1.json). [CDX 공통](https://app.notion.com/p/42dc68f5db4c816686a6d4af60d0d778), [조회](https://app.notion.com/p/42dc68f5db4c814ab865c9cddf93abd5), [설정](https://app.notion.com/p/42dc68f5db4c815ab0c4dceb1da01f85), [CV 직접 원문](https://app.notion.com/p/42bc68f5db4c81da9a85c1df8353d8f1), [CSET 직접 원문](https://app.notion.com/p/42bc68f5db4c8186a208da78ac6c7d1d), [CL02](https://app.notion.com/p/42dc68f5db4c8100b0dbd22691ae831b), [CL03](https://app.notion.com/p/42dc68f5db4c81bd9f25e6f1c7541c00), [MEDIA R002](https://app.notion.com/p/42ec68f5db4c818d8b89e2869f5a64ff), [RES R003~005](https://app.notion.com/p/42ec68f5db4c81fd8f4ad90fe4165673), DP2-02/03/05 pinned in JSON.
9 메뉴/19 기능=7 상세+11 원본+1 설정. 9×16=144 공통 적용(M96/O41/E7/N0), 분류 변경0. CV 11 개별+4 공통, CSET24, QUIRK6 =45 기존 ID 원문/화면·동작 연결. CV-12~15 공통 원문 추가 상세화, 기존 DP2-02 93개 분모 변경 아님. 41개 기존 개별 행+4 공통 조건, 새로운 정식 번호/AC/TV 발급0. 72개 설계 시나리오 항목(중복 범위 있음, 독립 테스트 수 아님), 제품 실행0. CV-12~14 P0/기타 P1, CSET-008/012/013/018 P1 및 나머지 P0 유지. CSET-012 R002·P1; CV-11 R001/M01 그룹 보완 유지. 실제 스키마/지원/로드/권리/쓰기 검증 미수행, V1/main 불변.

## 2. 기능 및 화면 배치
| 메뉴 | 내부 기능 | 표시·조작 | 제한 |
|---|---|---|---|
| 기벽 / 질병 | 기벽 / 질병 | 기벽/질병 내부 전환, 이름·유형·조건·획득/제거·상호배제·치료/전환·효과/대사, 시설/골동품 강제·특별 상호작용·몬스터·Stat Modifier·Item/Provision 역참조 | 실제 참조, 상호배제·치료 근거 없는 조합 금지; 부호/이름으로 분류 단정 금지 |
| 버프 / 디버프 | 버프 / 디버프 | Stat, 원본 수치·단위·조건·중첩·지속·제거·대상, 역참조; 확인된 원본 유형 구분 | 원본 부호만으로 Buff/Debuff 판정하지 않음; 적용 계산 미검증 표시 |
| 장신구 | 장신구 | 공용/전용·세트·장착 제한·희귀도(확인 값)·조건부 효과·획득·소지/착용 관계 | 동일 모드 존재로 세트/전용 판정 금지; 실제 Save 소지 별도 |
| 아이템 / 자원 | 아이템 / 자원 | Item/Provision/Supply·자원 구분, 용도·사용 조건·획득 경로·발동 결과·관련 콘텐츠; Loot 전체 조회 링크 | Loot Table 전체는 원본 데이터 조회; 실제 보유량 Save 별도 |
| 효과 / 효과검색기 | 효과 / 효과검색기 | Effect ID/이름/Stat/조건/대상/행동/결과 검색, 수치·원본 가중치/검증 확률, 연결 Buff/Debuff 및 사용 콘텐츠 역검색·발동 흐름 | 검색 엔진·RelationService 공유; 임의 효과 해석·확률 환산·시뮬레이션 금지 |
| 영웅의 기상 / 절망 | 영웅의 기상 / 절망 | 발동 조건·효과·특수 행동·대사·결과·종료, 관련 참조 | 실제 게임 발동 결과 예측 금지, 미확인 유형 분리 |
| 일지 | 일지 | 본문·순서·시리즈·관련 콘텐츠·언어/미디어 비교 | 확인되지 않은 순서/시리즈 추정 금지 |
| 원본 데이터 조회 | 미분류 데이터 | 파일/레코드·형식/미분류 이유·원문·경로·실제 근거·사용자 내부 분류 표시 | 분류하지 못한 데이터 보존; 사용자 분류는 게임 타입/소유권 증거 아님; 조회 전용 |
| 원본 데이터 조회 | 능력치 | 확인된 Stat 정의·단위·수치·Modifier/Effect/Buff 역참조, 원본/출처 | 독립 원본 유형 미확인 시 그렇게 표시; 능력치 계산 추정 금지 |
| 원본 데이터 조회 | 스킬 | 영웅/몬스터/공용, 전투/야영, 레벨별 비교, 사용/대상 위치·유형·범위·조건·효과·특수 관계 | 정확 소유자 설정 handoff; 실제 범위 미검증 시 Raw |
| 원본 데이터 조회 | 상태 | 확인된 상태 정의/토큰·조건·연결 효과·참조·경로 | 독립 원본 타입이라고 단정하지 않음 |
| 원본 데이터 조회 | 보상 테이블(Loot Table) | 전체 Loot ID·파일/경로·아이템·수량·조건·원본 가중치·검증 확률·정/역참조·공유 영향 | 공용 전용 편집/신규 공용 테이블 상세 보류; 해당 보상 대분류로 정확 이동 |
| 원본 데이터 조회 | 대사 | 확인된 상황/조건·문자열/Localization occurrence·영웅/마을/기벽/시설/이벤트 관계 | 번역 편집은 동일 LocalizationService, 음성 재생과 텍스트 분리 |
| 원본 데이터 조회 | 나레이션 | 상황·조건·문자열·실제 음성 참조·관련 콘텐츠·Source | 텍스트와 음성 별도, 미확인 trigger 추정 금지 |
| 원본 데이터 조회 | 사운드 | 게임 사운드·영웅/몬스터 음성·나레이션·BGM·효과음/UI 음원, 파일/내부 ID·Event/Bank 확인 참조, 지원 미리 듣기/비교, 관련 콘텐츠 | M01 그룹; 앱 효과음과 게임 사운드 분리; 재생 성공≠게임 인식 |
| 원본 데이터 조회 | 영상 | 파일 정보·형식·길이(확인 값)·연결 대상·지원 재생/비교 | 영상 제작/합성/인코딩 아님, 시네마틱 V4 |
| 원본 데이터 조회 | 시각효과 | FX 리소스/토큰·참조·발동 조건·경로, 지원 미리보기 | 독립 타입 및 runtime 미검증, 실제 발동과 재생 분리 |
| 원본 데이터 조회 | 게임규칙 | 확인된 규칙/설정값·실제 파일/출처·지원 상태·참조 | 조회 전용, 검증된 기존 Override만 담당 설정; 신규 시스템 V4/엔진 V5 |
| 설정 | 설정 | 공용 정의 통합 편집, Form/Table/Reference/지원 Raw, 생성/복사/템플릿/Import·수동 Batch·인벤토리·공용 이미지·음원/폰트 정의·검증/저장/인계 | 원본 RO; 공용 Loot 예외; 전문 정의/참조 담당 이동; A13 single write/A14/A16/A17 |
실제 원본 FileRef 확인 경로만 표시, 상대 경로 및 로컬 UI 절대 경로/복사/폴더 열기 후보. MCP 기존 경로 공개 제한. 11 내부 영역은 RO; 폰트는 공용 리소스 상세/설정 내부, 독립 20번째 기능 아님. Estate 마을, Encounter 던전, Provision 아이템. Loot 전체 조회 및 역참조만, 담당 대분류 편집.

### 조회 와이어프레임
```text
[도감 > 효과 / 효과검색기 — READ ONLY]
[검색 ID·이름·Stat] [Source] [조건] [대상]
┌─────────────────────┬────────────────────────────────┐
│ Effect 목록          │ 상세: 원본 값/단위·조건·대상     │
│ 정확 RecordRef       │ 연결 Buff/Debuff, Stat           │
│ Source/LOC 상태      │ 실제 근거 및 지원 상태          │
├─────────────────────┴────────────────────────────────┤
│ 정/역참조 | 발동 흐름 | Raw | LOC | Source | 문서 출력   │
│ [담당 설정 이동] (지원·owner·Workspace 확인)            │
└──────────────────────────────────────────────────────┘
[원본 데이터 조회] 11 영역 선택 → 파일/레코드 목록 → Raw/경로/참조
```
Effect 검색과 관련 데이터는 기존 Search/RelationService 재사용. 조건/가중치와 실제 확률 분리, 미확인 관계 생성 금지. 공통 CV-12~15:
- CV-12 P0: 목록·검색·정렬·Pin·Raw·Localization·Related는 VIEW-COM/NAV 재사용. 동일 ID 출처 구분, 미확인 관계 자동 연결 금지.
- CV-13 P0: 조회는 읽기 전용, 편집은 담당 설정으로 이동.
- CV-14 P0: 필수 참조는 후속 대분류라도 조회 가능 범위 표시, 미구현 목적지 안내.
- CV-15 P1: 미디어 지원 형식만 재생, 실패 시 파일 정보와 이유 표시.

## 3. 도감 설정 공통 편집기
```text
[Workspace / revision / Source / READ ONLY 또는 EDITABLE]
┌──────────────┬────────────────────────┬─────────────────┐
│ 유형 탐색     │ Form | Table | Ref | Raw │ 변경 비교·근거   │
│ 공용 정의     │ 지원되는 필드만 편집     │ 영향 범위/참조    │
│ 인벤토리      │ 신규/복사/템플릿/Import  │ Validation       │
│ 공용 이미지   │ 수동 Batch / Resource   │ 지원/권리/오류    │
│ 음원·폰트     │                         │                  │
└──────────────┴────────────────────────┴─────────────────┘
[복구 초안] [명시 저장] [검증] [모드 생성 조회] [Export 전달]
```
내부 탭 후보이며 사이드바 증설 아님. 기존 CSET 24개 상세 컴포넌트 및 시험:
| ID/우선 | 컴포넌트 후보 | 시험 입력 → 기대 |
|---|---|---|
| CSET-001 P0 | TypeNavigator | unknown type and user category → unclassified original retained; no invented schema |
| CSET-002 P0 | CreateWizard | new type/ID, supported and unverified registration → registered only verified candidate; unresolved safe draft |
| CSET-003 P0 | CopyWizard | copy exact source/selection → original hash unchanged; new ref collision check |
| CSET-004 P0 | TemplatePicker | four template types, missing required field → no guessed defaults; version/dependencies visible |
| CSET-005 P0 | Form/TableEditor | numeric field unsupported or range invalid → validate known type/unit/range, reject unsupported |
| CSET-006 P0 | RawEditor | raw text unknown token/comment → preserve unknown and untouched spans; roundtrip pending |
| CSET-007 P0 | ImportDialog | Import collision and unreadable file → Skip+notice, explicit choice; original normal snapshot protected |
| CSET-008 P1 | UserCategoryEditor | user classification changed → only app metadata; game type/owner unchanged |
| CSET-009 P0 | IdentityCheck | same DataID different sources and new ID duplicate → candidate list, no arbitrary merge |
| CSET-010 P0 | ReferencePicker | reference missing/ambiguous/cross-mod → exact refs/evidence, unresolved preserved |
| CSET-011 P0 | LocalizationHandoff | LOC protected token and missing language → shared LOC contract, no duplicate store |
| CSET-012 P1 | ResourceLinkPanel | resource path/reference/copy and R002 sound/font → base path/missing checks plus M02/03 overlay; rights/format/game support separately |
| CSET-013 P1 | VerifiedRuleEditor | verified existing override vs unknown rule → unknown safe draft only; actual load not assumed |
| CSET-014 P0 | MissingReferenceResolver | fix missing required ref → new plan/owner and revalidate, no automatic fabrication |
| CSET-015 P0 | ChangeDiff | diff original/changed/source → add/delete/modify and missing distinction |
| CSET-016 P0 | WorkspaceSaveRecovery | save failure/interruption/recovery → last committed revision unchanged; recovery draft not registered |
| CSET-017 P0 | ValidationPanel | syntax/required/ref issue → error/warning/unknown, revision-bound validation |
| CSET-018 P1 | ContextHelp | help for unsupported field → real evidence/limitations, no invented defaults |
| CSET-019 P0 | WorkspaceMetadataForm | workspace meta changed → draft metadata, no committed registration by itself |
| CSET-020 P0 | CommittedRegistryProjection | save success/retry/reopen → committed registry upsert once, only explicit save |
| CSET-021 P0 | IssueNavigation | issue navigation with dirty/stale → context preserved, fix then revalidate |
| CSET-022 P0 | ExportHandoff | direct export with required error/stale → handoff A17 final validation; blocked until verified/approved |
| CSET-023 P0 | SupportStatusGuard | unsupported text vs binary → safe text draft if safe, binary arbitrary edit prohibited |
| CSET-024 P0 | OwnerRouteResolver | shared vs specialized owner ambiguous → owner resolver, no duplicate editing engine |
단일 A13 변경, A14 검증, A16 committed registry 조회, A17 명시 최종 출력, A18 문서 별도. 복구 초안은 자동 등록 금지. 실제 atomic/journal/Windows 안전 저장은 DP2-09.

## 4. 소유권과 공용 정의 분기
| 대상 | 책임 |
|---|---|
| 공용 정의 | 도감 설정 |
| 전문 소유 정의/전문 참조 | 해당 전문 설정 |
| 보상 테이블 | 발생 대분류; 도감 Loot RO, 공용 전용/신규 공용 생성 상세 보류 |
| 번역 문자열 | 자원 관리자 > 번역 및 폰트, 동일 LocalizationService |
| 공용 이미지/사운드/폰트 정의 | 도감 설정; Resource Manager preparation; 전문 참조 전문 설정 |
| 인벤토리 | 도감 설정, Save 소지 변경 금지 |
| 소유권 불명 | 조회/기획만, 미분류 원본 데이터 조회 |
| Workspace write/validation/compose/export | A13/A14/A16/A17, A18 document separate |
CL-02 actual definition/FileRef/Source/Relation/지원으로 owner 확정, 단일 사용자/같은 모드/사용자 분류로 소유 단정 금지. 공유 Effect A를 Hero A/B/Monster C가 참조한다고 가정한 설명용 예시:
- 전체 적용 의도: 도감 설정에서 검증된 동일 ID 변경본, 참조 영향 미리보기. 실제 로드 적용은 별도 확인.
- 선택 A만: 도감 설정에서 지원 등록 규칙으로 신규 ID 복사 후 전문 설정에서 A 참조만 변경. 원래 Effect와 B/C 보존. 하나의 승인 계획, stale/부분 실패 정상 완료 금지.
- 기존 정의 연결: 전문 설정에서 정확 참조 선택, 타입/출처/의존성 검증.
동일 Workspace/선택/Source/revision/dirty 보존, Back 재조회 및 영향 재검증. 자동 저장/폐기 금지.
지원: 완전/부분/미지원 텍스트/미지원 바이너리. 부분은 알려진 필드만, 미인식 값 보존. 안전 텍스트 초안은 가능하나 필수 규칙 미확인 출력 차단, 미지원 바이너리 임의 편집 금지. SAVE_BLOCK/EXPORT_BLOCK 분리.

## 5. 수동 Batch 및 생성
| 연산 후보 | 제약 |
|---|---|
| Set | typed supported value |
| Add/Subtract | numeric compatible units |
| Multiply/Divide | numeric; zero divisor reject |
| Percentage | explicit basis, units and rounding verified |
| Replace | literal/verified string with LOC-023 protected tokens |
| Reference Replace | exact target type/owner and dependency checks |
| List Add/Remove | supported list element identity/cardinality |
| Reset | explicit baseline revision |
```text
대상·필드 선택 → 연산·값/기준 선택 → 행별 변경 미리보기
→ 타입·단위·범위·토큰·참조·영향 검증 → 사용자 명시 승인
→ expected revision 재검사 → A13 적용·명시 저장 → 검증 및 결과
```
오류 자동 생략 금지, 명시 제외 후 미리보기/재승인. 승인 이후 stale이면 거부. 전체 승인 계획의 부분 실패를 정상 성공으로 표시하지 않음. 실제 타입/범위/반올림·원자성 미검증. 자동 밸런스·고급 규칙 V3. 신규/복사/템플릿/Import (Skip+알림), 기본/기존 콘텐츠/사용자/복합 콘텐츠 4종 제작 템플릿, 문서 템플릿과 별도. 검증된 기존 게임 형식만, 신규 공용 Loot 생성 상세 보류.

## 6. 인벤토리 및 공용 이미지
| 영역 | 지원 목표 |
|---|---|
| 보급품 창 | 판매 목록·배치·가격·구매 제한 |
| 던전 가방 | 슬롯 개수·위치·크기 |
| 장신구 보관함 | 슬롯·배치·표시 |
| 자원 보관함 | 자원 종류·표시 위치 |
| 아이템 스택 | 최대 중첩·수량 제한 |
| 아이템 속성/UI 리소스 | 수치·효과·사용 조건·배경·슬롯·아이콘 |
DP2-05 공통 시각 배치 컴포넌트 재사용. 화면 좌표/크기/간격/표시 순서와 논리 슬롯 수/구매 제한/스택 별도 검증. view transform 게임 데이터 변경 금지. Drag&Drop/초기화는 상세 제안, Save 소지 수정 제외. 공용 이미지 조회·비교·교체/지원 편집, 실제 형식/크기/참조·권리 확인. 전문 스킨·ResourceService 재사용.

## 7. CSET-012 R002·미디어
기존 R001 파일/경로 참조/복사 및 누락 검사 보존. M02 완성 호환 음원/Bank/폰트 가져오기·참조/복사/교체/신규 후보, 검증된 등록만, 권리/형식/경로/ID/이벤트/전역 영향/패키지 검사. M03 폰트 조회/미리보기/기존 교체 및 검증된 설정값, 한국어 글리프·fallback·UI 영향. 일반 모드로 로드 미확인 전역 폰트는 지원 불명/Export 제한, 원본 직접 교체 금지. M01 CV-11 그룹 사운드/나레이션/게임 음성/BGM/UI 음원 조회, 프로그램 음원 분리. 현재 CV-11 원문 확인, 과거 동등성 미확인, R001 유지.
완성된 외부 FMOD 산출물 활용 우선. 내부 Bank 빌드/인코더/음원 믹싱·녹음·합성/폰트·글리프 제작/영상 편집 제외. 도구 미리보기 성공과 게임 인식 별도. M04/05 V3/V4 재사용, 시네마틱 V4/내장 음원만. 자원 관리자 준비 및 번역/폰트 UI와 도감 공용 정의 편집·전문 참조 연결 단일 계약, 중복 엔진 금지.
| 시험 후보 | 기대 |
|---|---|
| valid/corrupt/missing/incompatible/unknown media | distinct metadata/preview/game support status |
| reference/copy/replace/new candidate and path escape | classify operation, reject unsafe path and unverified registration |
| Korean glyph/fallback/UI impact | show coverage and rights, no invented config field |
| global font not loadable by normal mod | unknown/limited and export block; no original overwrite |
| game sound vs app UI effect | separate ownership/context |
| shared Bank/Event or font change | show affected refs and required package |
| preview success but game acceptance unknown | not game-ready |
| V3 analysis/V4 cinematic request | existing reuse only, no new editor; cinematic embedded sound only |

## 8. 인계와 남은 검증
DP2-07 자원 관리자·모드 관리/생성·번역·폰트·제작 가이드; DP2-08 EXP-CDX-001 19 유형별 가변 카드/표/본문/관계도/배치 이미지 및 설정 변경/검증 내역, 공략/상세/비교/검증형, PPTX/XLSX/DOCX/TXT, 직접 A18, 음원/영상 내장 재생 승인 아님; DP2-09 parser/identity, Bank/폰트/FX/인벤토리 실제 형식, 안전 쓰기, load/package/rights.
DP2-02 정식 AC/TV 전수/역사 예외 OPEN. 기존 39 CV/CSET +6 QUIRK 연결은 실제 제품 PASS 아님. DP2-03~06 사용자 검토 및 기술 검증 OPEN, 위험7/RIGHTS OPEN. DP2-07 독립 착수 가능.
