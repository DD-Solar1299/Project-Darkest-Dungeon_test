# GR-01~12 통합 게임 규칙 및 데이터 사전 — v1.0

2026-12-09 KST / Draft / STATIC_REFERENCE_BASELINE_WITH_EXCEPTIONS. 제공 자료의 통합 기준판. 기존 v0.1~0.11은 역사 기록으로 보존한다. 실제 설치 전체·DLC·활성 모드·엔진 검증 완료를 의미하지 않음. SDD/Plan/Tasks/REQ/AC/TV/제품 코드/필수 계산·Export 게이트 불변.

## 1. 재검수 결과

| 검수 | 결과 |
| --- | --- |
| 통합 체크 | 22/22 PASS |
| 기존 분석 ZIP CRC 및 로컬 사본 비교 | 7/7 PASS |
| 분석표에 등록된 원본 경로/멤버 해시·기록 크기 | 777/777 일치 |
| 고유 바이트 해시 | 623 |
| 동일 바이트 그룹 | 86 |
| 이전 CSV 증거 색인 | 117개, 69,274행(역사/중복 투영/검사 행 포함, 고유 게임 데이터 합계 아님) |
| 이번 신규 게임 실행 | 0 |

## 2. 중복·스냅샷 정리

- 영웅→Effect 915회: v0.5/v0.10의 경로·줄·필드·대상 ID 다중집합 완전 일치. 한 집합 취급. 영웅→Buff225회는 별개.
- 장신구 희귀도 참조58회: v0.9/v0.11 경로·Pointer·ID 일치. 중복 합산 금지.
- Base rules.json 단독/shared.zip 동일 바이트. v0.6/v0.10/v0.11 Base147키 모두 원본 일치; Radiant·NG+ 각147키는 별도. Buff 두 파일 standalone/shared 동일 바이트.
- 기벽은 신규 제공 shared.zip의 170개 고유 정의 기준. 역사 파일175레코드/171ID(동일166, 변경/복수4, 역사에만1) 보존; 실제 삭제/복구로 단정하지 않는다.
- Effect: Base1189, Radiant26, NG+26 각각 별도 variant. 구 effects.zip mode26은 역사 스냅샷으로 유지. 실제 로드된 정의 개수로 합산 금지.
- 몬스터 v0.10/v0.11 269개 ID 집합 일치, 영웅15개 집합 일치.
- 캠페인: v0.9 4311행, v0.11 4914행, 공통 Pointer3986, v0.9에만325(모두 빈 배열/객체), v0.11에만928. 합집합5239개를 실제 원본 JSON과 자료형까지 재대조, 불일치0. campaign_values_unified.csv에 빈 구조 복원. 이는 게임 원본 수정이 아니라 분석표 통합.

## 3. GR 현행 데이터 기준

| GR | 기준 관측 | 우선 근거 | 잔여 |
| --- | --- | --- | --- |
| 01 능력치 | 영웅15/990 관측값 | GR-01 v0.2 | 중첩·상한·반올림 |
| 02 스킬 위치 | 전투1128/이동·반격19 | v0.10 | 구문 예외1, 실제 대상·이동 |
| 03 Effect | Base1189, 난이도별26씩 | v0.5/0.9/0.10 | 미발견108회, 반복 duration |
| 04 Buff | 2022 정의/2019 ID | v0.5/0.9 | 중복3ID, 미발견 Buff1회 |
| 05 성장·강화 | 155트리/744단계/1138 선행조건 | v0.9 | 실제 할인·해금 |
| 06 장착 | 장신구490/영웅 스킬525/야영64 | v0.8/0.9/0.10 | DLC·세트·장착/획득 |
| 07 기벽·질병 | 170/195 Buff 참조/130 상호배제 | v0.9 | 상이한 중복 Buff 참조2회 |
| 08 전투·AI | Brain165/설정950/Base rules147 | v0.6/0.10 | Brain12회, 교차/미할당6회, 엔진 공식 |
| 09 골동품·아이템 | Curio60/결과140/도구46/Loot61/inventory52 | v0.11 | 실제 추첨·소모·문맥 선택 |
| 10 몬스터·던전 | 269/Encounter1418/plot quest34 | v0.10/0.11 | 미발견 참조 및 .dm 내부 |
| 11 마을·경제 | 33JSON/건물11/이벤트50/행동96 | v0.11 및 통합5239항목 | 실제 비용·이벤트·치료 |
| 12 로더·모드 | 58파일/JSON 차이293 | v0.9/0.10 | DLC·Workshop·실제 로드·Save |

GR-01~11 제공 범위 정적 분석, GR-12 부분 완료. 모든 영역의 실제 규칙 검증은 별도. 상세 키/필드/원본 위치/분석표는 통합 패키지 domain_index.csv 및 MASTER.md에 정리.

## 4. 식별 및 해석 기준

원본 archive/member/SHA256/줄 또는 JSON Pointer/variant를 보존. 영웅 class+rank+field, 스킬 actor+skill ID+level(존재 시), Effect variant+name+line, Buff snapshot+ID+Pointer, 강화 tree ID+requirement code, 아이템 type+ID, Loot ID+difficulty+dungeon, Encounter dungeon+pool+source line, 이벤트 ID+action Pointer. 원시 필드의 대소문자·빈 값·누락·순서·반복은 보존. source alias는 동일 바이트이지 동일 런타임 ID 입증이 아님.

기준 규칙: Resolve XP 0/2/8/14/24/36/48; 일반 영웅14개 선택 최대4/괴인7 및 mode; 긍정/부정/질병 최대5/5/3, 잠금3/3; initiative_base8, crit value1.5, cutoffAlwaysHit .95, retreat .70/재시도 .05/스트레스20. 금화 stack1750, 가방16, 식량12, 횃불8. 장비1종 강화 Base11500/Radiant8750/NG+14750. 위 값은 제공 설정; 실제 합산·발동·상한·확률·할인·로드 순서가 검증되었다는 의미가 아니다.

## 5. 예외 등록

- Buff: QUIRK_in_camp_HPRECOVERY_D -.1/-.2, 신규 stomach_cramp·bulimic 참조2회. TB_DMG_B_2_H/L 동일 내용 중복 각각2정의, 장신구 참조 총32회. StealthedCrit→stealthed_crit_chance_buff 미발견1회.
- Effect108회(46 이름)와 Brain12회(7ID) 미발견; Brain 스킬 교차 개체 후보3/미할당3; 총사 야영 참조7회.
- v0.11 미발견34회: Encounter carrion_eater_large_A 8, 몬스터 Loot18, quest curio8. 별도 Prop 자료 필요22. 문맥 복수 후보96, 태그 관계21, 퀘스트 선택자2, J zero-weight 미발견2, 문맥별 mash1은 일반 미발견과 분리.
- 구문/구조: ancestor_heart_D kill_pill target 붙은 필드, Wicked Surge duration3/2, duplicate comment, excessCritMult/exessCritMult 철자, ships_figurehead 빈 가중치, BLUEPRINT 합0. 난이도 Base 대응 불가10, 구조 미파싱1; .dm 7개 내부 미파싱.
- reference_exceptions.csv 366행, structural_exceptions.csv 49행은 역사·중복·정상 문맥 후보 포함한 증거 색인으로 오류 합계가 아니다. 9월 기벽 예외는 신규 스냅샷에서 일부 미관측이며 실제 게임에서 해결됐다고 단정하지 않는다.

## 6. 실제 엔진 검증

v0.2 runtime_cases.csv 48행: 사용자 보고 v0.1 부분 스모크5, 사용자 보고 단일 HP+10% 시험1(100→110), 잔여37 보류, v0.2 해금 시험5 미실행. 게임 빌드/DLC/반복 횟수/스크린샷은 미제공. v0.6 시험계획41행은 별도 역사이며 합산하지 않음. 실제 계산·조합·AI·로드 검증으로 확대하지 않는다.

## 7. 모드·밸런스 분석 근거

UX-REFERENCE-001 v0.4 및 기존 V3 MA-002/003, BA-003~015/021/022, CS-005~016/021의 연구 근거 연결 유지. 스킬→Effect→Buff, 장신구/기벽→Buff, 기벽→골동품 태그, Encounter→몬스터→Brain→스킬, 골동품/몬스터→Loot, 퀘스트→이벤트→Buff, 건물→강화/화폐 등 24개 관계를 relationship_guide.csv에 정리. 원본과 비교 대상의 variant/조건/출처를 유지하고 직접 변화와 간접 영향 후보를 구분. 종합 난이도 점수/승률/인과를 임의 확정하지 않는다. 신규 기능/REQ 승인 아님.

## 8. 산출물 및 보완 범위

로컬 GR-01_12_Dictionary_v1.0.zip, 25파일, CRC 정상, SHA256 19c15b0d9aee6a33edc4ab4efc5ccce1183fdcec2d9a42f339617b15e7ebfad8. MASTER.md, domain_index, evidence_index, source_manifest, source_aliases, relation_index, relationship_guide, reference_exceptions, structural_exceptions, campaign_values_unified, runtime_register, cross_checks, summary.json 및 이전 분석 자료 사본. 원본 게임 파일 및 실행 파일 자체는 복제하지 않았고 전체 CSV는 GitHub 미커밋. 

추가 DLC/세트, scripts/starting_save, Workshop/실제 모드 및 활성 순서, app.log, 별도 Prop 정의, 현지화, .dm 내부 해석 및 엔진 검증은 보류. 설치 빌드/순정 여부 미확정. A05 및 기존 검증 게이트 유지. v1.0 문서 통합 완료; 실제 제품 및 게임 엔진 검증 승인 아님.

Notion Master: https://app.notion.com/p/42fc68f5db4c81ec9a5fc73288685fb1
