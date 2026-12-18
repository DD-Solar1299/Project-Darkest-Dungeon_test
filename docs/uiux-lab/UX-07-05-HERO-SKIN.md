# UX-07-05 — 영웅 스킨 Hero Skin v0.1

2026-12-07 · Draft. REQ-HERO-SKIN-001 최신 SPEC-06-01~10 / CL01~07 / RES-05 및 FE/API-HERO-SKIN-001·PLAN-07-07/09. 기존 270 상세 요구사항, AC77, TV61 및 P2 후속 4개 유지. 기능군 연결이며 270행 전수 역추적·제품 시험 아님. 독립 구현; 기존 SkinPacker/DDTools 분석 참고만, 직접 코드 복사 금지. UX-04 토큰, UX-05 V1 간략 AppShell, UX-06 CS/CK/CD/CU, UX-07-02 v0.2 정보·시각화 공통 Preview 책임 재사용. 전투 확장/범위/계산 UI 없음. V1/V2 동결 및 V3+ CR C05/NM-009 유지.

## 화면 배치
```text
[영웅/Source/검색/필터/재탐색] [Import preview]
┌─ 후보 목록 ─────────┬─ Candidate/Planned ─────────┬─ Palette | FX ─────┐
│ 선택 checkbox       │ Portrait/Standing/Texture  │ 영웅별 슬롯표       │
│ Portrait/name/ID    │ Atlas/Action/Animation/FX   │ 원본/배정/잠금      │
│ Source/mod/slot     │ 공통 Runtime/재생/표시       │ 자동/수동/교환/Reset│
│ Classification      │ 구조/참조/검증/근거         │ FX 제공자/우선순위  │
│ 전체 결과 선택      │ override/related FileRef    │ 승자/충돌/세트      │
└─────────────────────┴─────────────────────────────┴────────────────────┘
[Pack Name / 영웅별 예정 파일 / 의존성 / Validation]
[계획 저장·복원] [검증된 Workspace staging] [별도 Export/backup/recovery]
[선택수 / revision / dirty / 오류 / EXPORT_BLOCK]
```
시각 후보: 1920/1280/800 논리 폭, 축소 sidebar 56, 48/32 toolbar/status 후보, 3열(1:1:1.15), 1000 미만 단일열, gap12, preview 최소180. 가용폭·DPI·배율·목록 가상화·접근성·공통 전체 AppShell 실제 연동 미검증.

## 10개 승인 기능군 연결
| SPEC | 기존 HS | UI/계약 |
| --- | --- | --- |
| 06-01 탐색 | HS01/11/17 | 네 원본 출처/정확 hero/source/candidate, 동일 원본 슬롯 별도; 상세 조회≠포함, 검색·정렬·필터 유지, 현재 전체 결과 일괄 선택, 파일/폴더/Drop 대상 영웅 확인·A13 Import preview/Skip |
| 06-02 미리보기 | HS03 | Candidate vs Planned, 실제 이미지/Texture/Atlas·Action/Skill/Animation/FX/Bone 및 공통 시간 기반 재생·pan/zoom/fit/flip/background/reset; 2.1.25/27 목표, 가짜 Bone/FX 금지 |
| 06-03 팔레트 | HS06/08/09/10 | 정책/보호·점유·잠금·배정/임시, 자동/수동/교환·초기화, 부족·중복·무효 잠금 원값 보존 |
| 06-04 Spine | HS12/13 | 실제 effective files/modfiles.txt·기준 출처·해시·구조/참조 검사, CUSTOM_SPINE>WARNING>SAFE_CUSTOM_FX>SAFE + UNKNOWN, Runtime/Merge/Verification/Visual 독립 |
| 06-05 FX | HS14/15 | 스킨 선택과 독립 provider/활성/priority, 낮은 숫자 우선·동일 내용 중복·동순위 다른 내용 사용자 해결·필수 세트 일관성 |
| 06-06 병합 | HS07 | 영웅별 frozen plan·선택 슬롯·예정 파일/폴더/참조/의존성, 검증된 A16→A13 staging |
| 06-07 무결성 | HS16 | 경로/링크/동일 경로/대소문자·참조/필수 집합/최신 revision 및 검증, 강제 포함 안전 우회 금지 |
| 06-08 저장·복원 | HS18 | Workspace별 versioned plan, 선택·잠금·배정·FX·지문·dirty, 복원 후 재검증, 실패 이전 정상본 |
| 06-09 팩 제작 | HS19 | 이름·출력 예정 목록·변경/검증 결과, 실제 산출물과 계획 분리 |
| 06-10 Export | HS20 | 사용자 지정 경로/명시 승인, 교체 확인, 검증 백업/임시 출력/검증/반영/실패 복구, 복구 실패 백업 보존 및 위치 안내, 생성/게임 인식/활성화/적용 별도 |

## 결정적 슬롯 / FX / 호환성
영웅별 검증 SlotPolicy 주입, A~D/E~Z 전역 상수 금지. 보호/점유 제외→선택 잠금 확보(무효/중복 원값 보존+오류)→유효 이전 배정 유지→선택 빈 슬롯→미선택 임시(출력 제외), 수동 변경/교환/잠금 포함 초기화 확인. 명시 자동 배정은 사용자 작업; 정렬/조회가 배정을 바꾸지 않음.
FX provider 독립 선택, 같은 상대 경로+내용 동일 중복, 낮은 숫자 우선. 같은 최우선 숫자에 다른 내용은 차단; 서로 다른 제공자의 필수 Skeleton/Atlas/Texture/다중 page/region 의존 세트 파괴 차단. 실제 게임 로드 순서 아님. 해시 차이만으로 구조 비호환 단정 금지. SAFE/재생 가능 ≠ Merge Allowed. FORCE_INCLUDE 슬롯 파일만 확인, 필수 검증 우회 금지. P2 HS13-C01~04 구조 비교 뷰어/공용 제공자 직접 선택/커스텀 Spine 팩/비교 보고서 후속. 미승인 HS03-C01~03 제외.

## 계획 / 저장 / 출력 경계
P02→A06/A12 metadata, P02→P03→A12 공통 Runtime, P02→A13 Import/저장·복원, P02→A16 계획/staging, P02→A14 검증, P02→A17 별도 Export. A16→A13/A14/A08만, A16 직접 A06/A12/A04/D03 또는 FS 금지. A14 독립 검증(자기 선언 PASS 금지). 입력 Source/index/workspace/plan revision 및 fingerprint 변경 시 stale, 실제 stop/release·늦은 응답 차단. 안전 보존 가능한 미완성 계획의 성공한 명시 Workspace commit은 동일 workspace_id로 registry 등록/갱신(PLAN07-09/MB01), materialized pack/Ready/Export와 별개. 자동저장/recovery/실패/캐시 제외. 검증된 계획만 staging, 필수 원자 집합/실패 격리/이전 정상본, 별도 A17 Export 승인 및 백업 검증. 직접 게임 설치 경로 수정 금지. 실제 게임 메타데이터 생성 규칙·serializer·경로/권리·Windows 복구 기술 게이트 유지.

## 구현한 디자인 랩의 범위와 제한
- [HTML 미리보기](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/07b2623c33fac8385993d6c28fe9eb7f775e9d9b/docs/uiux-lab/hero-skin.html) : 합성 영웅 2개(동일 ID 다른 출처), 후보 8개, 슬롯 정책 2종, FX provider 4개. 검색/출처/분류·선택 필터, 상세 선택 독립, 현재 결과 선택/해제, 자동/수동 슬롯/잠금/교환/초기화, 제외/강제 포함 모의, FX 순위/동순위/부분 세트 및 hash 동일, Candidate/Planned 상태, plan 메모리 저장·복원, 검증 차단. 합성 슬롯 정책과 비교 해시는 실제 규칙 아님. 전체/부분/빈/오류 스캔 시나리오. 원본 이미지/Spine/실제 FileRef/재생·FX·Bone 미연동으로 제어 비활성, Import preview/Drop 개수만. 실제 슬롯 prefix·구조 참조·대소문자 충돌·스캔/권리·파일 안전·지원 경로·A14 독립 검증 없음. 실제 staging/Export/backup/recovery 항상 차단. 메모리 저장은 페이지 새로고침 시 삭제, registry 및 실제 commit 없음.
- 순수 모델 28/28 통과: same slot separate candidate; detail independent selection; filtered selection preserves hidden; per hero independent policy; return preserves plan; protected and occupied excluded; valid existing slots preserved; invalid lock preserved; locked edit needs confirmation; locked reset needs confirmation; confirmed reset clears lock; duplicate locked values retained; capacity shortage; temporary assignment excluded output; explicit slot swap; force confirmation; force cannot bypass; lower FX number wins; different tie blocked; same hash duplicate not conflict; split FX set blocked; FX independent skin selection; unverified blocks stage/export; mutation invalidates validation; source invalidates validation; save snapshot immutable; restore plan, revalidation required; classification runtime not merge proof. JS 구문 통과. 실제 브라우저/DOM/Notion embed/Qt/DPI/게임/Spine/FS/복구/영속성/권리/UAT 및 AC01~77/TV01~61 NOT_RUN. 270행 전수 추적 미수행. 제품/SDD/PLAN/main 변경 없음.
- 다음 UX-07-06 영웅 설정. 현재 설계 시각 후보 사용자 검토 필요.

## 근거
- [REQ-HERO-SKIN-001](https://app.notion.com/p/42ac68f5db4c816b8767deef19534586)
- [FE-HERO-SKIN-001](https://app.notion.com/p/42ac68f5db4c81248a5ed04dd7e87e4c)
- [API-HERO-SKIN-001](https://app.notion.com/p/42ac68f5db4c8167b6efc6d9dffa2be3)
- [PLAN-HERO-SKIN-001](https://app.notion.com/p/42ac68f5db4c8108b5e4d7f6963d03bf)
- [PLAN-07](https://app.notion.com/p/42ec68f5db4c8182b30bc3cbf1b9e25d)
- [UX-07-02 v0.2](https://app.notion.com/p/42fc68f5db4c8173be05e7d2d313acec)
- SkinPacker_분석_다른AI용.md(기능 참고, 최신 승인 우선)
