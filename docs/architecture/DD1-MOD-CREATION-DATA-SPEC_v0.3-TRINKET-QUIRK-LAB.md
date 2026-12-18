# DD1 모드 생성 규격 v0.3 — 신규 장신구·기벽 최소 구성 시험

2026-12-09 KST / Draft / CONTROL_FIXTURES_STATIC_PASS_RUNTIME_PENDING

## 목적·범위

사용자 요청에 따라 BM 오버홀 연구 자료를 검토하고 기존 GR-06/07 생성 시험 R06/07 및 GR-04 Buff R03/04로 복귀한다. v0.1 25개 연구 기준/73개 정적 예제와 v0.2 XG-01~14 보완 연구는 유지. 이번에는 실제 신규 생성 후보 2개 및 공통 필드 생략 시험 자료를 제작했다. 기존 요구사항·코드·V1 우선순위·제품 검증/Export 게이트 불변.

## 1. 오버홀 근거 대조 및 처분

[BM Master](https://app.notion.com/p/42ec68f5db4c818a8a6fc1bd58ad316c) 현행 BM07 인계 Rev.2, GR archive 검수 및 Base hash 대조 775 일치/2 상이(Codex 분석표 및 당시 검수 기록) 확인. BM07 실제 결과 미수령, BM04 보류, BM05/06 DRIFT 이력 유지. BM01/03/05/06 고정 분석 보고서 직접 재열람. 원본 모드 전체를 이번에 재파싱하지 않았다.

| 표본 | 근거 | 적용 |
| --- | --- | --- |
| [BM01 LLE](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/4da365b3bbe2cae078845015ab92668e201136c3/docs/architecture/BM01-LLE-20261207-Evidence_Integration.json) | CASE-11~13, evolution_duration_min/max, evolution_class_id, tags, quirk_tag_evolution_duration, has_quirk, 반전 조건 | 특수 진화/조건부 Buff 별도 프로필 후보 |
| [BM03 KCC](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/bd152c208fb8b96d43c6abd53b6d7d1a9a8cbc96/docs/architecture/BM03-KCC-20261209-Evidence_Integration.md) | fishman_disease→fishman_quirk, use_item_changes, slot_size=0, watched 순환, quirk_act_outs 클래스별 분기 | 기본 기벽과 질병/상태 전환·특수 소비자 분리. 시간 단위·완치·실효 동작 미확인 |
| [BM05 PBD](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/068ae7af4cd03f615175ff180710f15bcb1264e4/docs/architecture/BM05-Pitch-Black-Dungeon-20261209-Evidence_Integration.md) | 기벽·질병191개 관측, 조건부/inverted Buff | 170개 Base와 숫자만 비교해 추가21개 단정 금지. owner/ID/variant별 비교 필요 |
| [BM06 Nightmare](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/faa71033c2bfdb648feac62d716bfbe80d5b86ea/docs/architecture/BM06-The-Nightmare-GRLAB-20261209-Evidence_Integration.md) | 122 장신구 정의, mythical rarity /rarities/4, nested loot, PBD 동일 ID 변경79/동일 구조1/미발견42 | 신규 희귀도·획득·보상 및 모드 간 중복 후보 별도 시험. 공개 설명128과 실제 관측122 구분 |

결론: 기본 생성 먼저 진행하는 것이 타당. 기존 Base의 7/15/8 공통 필드를 보존하되 엔진의 유일한 스키마나 필수 필드라고 확정하지 않는다. 확장 필드 삭제/자동 정규화 금지. BM 비교 표본은 활성 provider나 복제 허가가 아니다.

## 2. 실제 원본 재확인

trinkets.zip base.entries.trinkets.json 490개 공통7, base.rarities.trinkets.json 14종; shared.zip quirk/quirk_library.json 170개 공통15 및 buffs/base.buffs.json 2020개 공통8. 기존 2022 집계는 non_exported2 포함이며 이번 기본 Buff 확인 범위는 base2020. SPD2 유일, combat_stat_add/speed_rating amount2/always, rule_data float0/string 빈 값. 신규 4개 ID는 제공 원본의 장신구/기벽/기본 Buff/희귀도 집합에 없음. 전체 DLC·활성 모드 충돌 여부 미확인. 원시 파일 해시 source_manifest.csv에 기록.

공식 역사 가이드 https://steamcommunity.com/sharedfiles/filedetails/?id=819597757 는 장신구 7개 필드 설명, quirk random_chance 상대 가중치, quirk buff 참조 및 icon 경로를 설명하지만 최신 엔진에서 생략 시 동작을 보장하지 않는다. 커뮤니티 시험 문헌 https://steamcommunity.com/sharedfiles/filedetails/?id=2921804648 및 https://steamcommunity.com/sharedfiles/filedetails/?id=3009076232 에서 starttrinket/startquirk/addtrinkets 후보 확인. 실행 문맥/지원 빌드와 격리 환경 확인 전 기존 게임 실행 옵션에 적용 금지.

## 3. 독립 Control 후보 2개

| 항목 | T 신규 장신구 | Q 신규 긍정 기벽 |
| --- | --- | --- |
| ID | dd1_tqlab_20261209_trinket | dd1_tqlab_20261209_quirk |
| 신규 Buff | dd1_tqlab_20261209_trinket_spd | dd1_tqlab_20261209_quirk_spd |
| 효과 설정 | always speed_rating +3 | always speed_rating +4 |
| 파일 | trinkets/tqlab.entries.trinkets.json | shared/quirk/tqlab.quirk_library.json |
| 값 | common, price5000, limit1, class[], origin 빈 값 | positive true, disease false, classification physical, random_chance0(직접 부여 시험 의도), incompatible[], curio 빈 값/0, keep_loot false, 치료/교체 true |

양쪽 shared/buffs/tqlab.buffs.json, localization/tqlab.string_table.xml(EN/KO 신규 명칭), project.xml/private/dont_submit/ModDataPath placeholder, modfiles.txt. T에 직접 생성한 64x64 RGBA 단순 아이콘 panels/icons_equip/trinket/inv_trinket+dd1_tqlab_20261209_trinket.png 추가. 기존 게임/오버홀 이미지·원본 데이터 전체 복제 없음. 64x64 렌더·경로와 신규 prefix 인식은 후보. LOC2 미컴파일; 설치본의 신뢰 가능한 공식 도구로 격리된 사본에서 컴파일하고 실제 payload manifest 갱신해야 함. 현재 패키지는 완제품/게임 실행 검증된 모드가 아니라 연구용 fixture. 실제 획득용 별도 Loot 변경은 의도적으로 제외하고 통제된 부여/기존 rarity 후보를 시험.

기존 SPD2 재사용 프로필은 Buff 참조를 SPD2로 바꾸고 신규 Buff 파일을 제외하는 별도 dependency 시험. 2개 변경의 묶음이며 단일 필드 생략 시험과 구분. 같은 Control을 동시에 활성화하지 않음.

## 4. 필드 생략·검사

T 공통7(id,buffs,hero_class_requirements,rarity,price,limit,origin_dungeon), Q 공통15(id,show_explicit_buff_description,show_flavor_description,show_explicit_curio_tag_description,random_chance,is_positive,is_disease,classification,incompatible_quirks,curio_tag,curio_tag_chance,keep_loot,buffs,can_modify_in_activity,can_be_replaced_by_new_quirk), B 공통8(id,stat_type,stat_sub_type,amount,remove_if_not_active,rule_type,is_false_rule,rule_data). 각각 한 필드만 생략한 30 JSON 후보를 생성하고 원본 후보와 나머지 필드 일치 확인. 설치용 폴더가 아닌 Omission_Records에 별도 저장. 엔진 필수 여부 UNKNOWN, 보수적 생성 검사 BLOCK_MISSING_OBSERVED_COMMON. ID 생략은 격리 진단만, 정상 콘텐츠 생성으로 취급 금지.

43/43 정적 확인: 30 생략 기록/보수적 검사, 8 control manifest/metadata/XML/Buff 참조 확인, 5 원본 개수/공통 키/신규 ID/희귀도/PNG 구조. 이는 엔진 동작·최소 구성·허용 범위 43개 통과가 아님. 실제 시험계획39: control2, 기존 Buff 재사용2, 파일 생략5(LOC2 2/Buff2/icon1), 필드 생략30. 전부 NOT_RUN, 실제 결과 빈 값. 기준 Control이 성공해야 생략 결과 해석 가능. 동일 빌드·DLC·프로필·새 시험 Save·전후 로그와 부여/장착/제거·실제 SPD 값 관측. 기존 Save 수정 금지; 격리 불가능하면 BLOCKED_RUNTIME_ISOLATION. 테스트 실행을 반드시 요구하지 않음.

## 5. 이후 범위

첫 실제 시험은 T 및 Q Control 각각의 등록/표시/부여 및 SPD 차이 확인(기대 +3/+4는 설정 기반 후보). 성공 후 기존 SPD2 재사용, 이미지/현지화/외부 Buff 파일 생략 및 한 필드 생략 시험. 특수 기벽 진화/순환/아이템 전환/act-out, 신규 rarity/세트/loot 및 클래스 제약은 그 뒤에 BM의 별도 구조를 근거로 시험. 실제 최소 구성 또는 기본값은 한 환경에서 통과한 시험 범위만 확정. 범용 엔진 동작 추정 및 신규 Export 게이트 승인 없음.

## 6. 저장

DD1_TQ_Creation_Lab_v0.1.zip, 48파일/20031 bytes, SHA256 1328d06e78f45dc8d4d6741a51b7851c8db30a8a277c3d97782e1a189ef010cf, CRC 정상. Fixtures 11파일, Omission_Records30, source_manifest/fixture_manifest/omission_matrix/static_checks/runtime_cases CSV5, summary.json, README.md. 실제 ZIP [개인 Library DD1 Mod Tool Research](https://chatgpt.com/library/d/6b1844a7ba9c8191b32b9674c9c60c08) 저장 성공. Project 소스 자동 첨부/Notion 직접 ZIP 첨부 아님. GitHub는 기술 문서 및 해시 색인만, PR #54 draft/main 미병합. [모드 생성 규격 Master](https://app.notion.com/p/430c68f5db4c814daceec23df4348b12)와 BM Master 연결 유지. 신규 실제 게임 실행0.