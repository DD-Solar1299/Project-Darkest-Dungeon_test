# DD1 Workshop 262060 실제 모드 정적 분석 v0.1

2026-12-09 KST / STATIC_SAMPLE_REVIEW_COMPLETE_WITH_LIMITATIONS / RUNTIME_NOT_RUN. 사용자 제공 262060.zip 직접 읽기. 02 외부 자료와 03 설치본 자료 검토를 병행하며 이번 입력의 실제 성격은 Workshop 7개 모드(04 단계 보조 선행 분석)로 분류한다. 게임 설치본 전체가 아니며 승인 SDD/REQ/AC/TV/코드/Plan/제품 게이트 불변.

## 1. 출처 및 무결성

262060.zip 351360365 bytes, SHA256 f180c99b6b813e3b3820de17eb435628cacefa58f3d98881bd13cbd1304f02ac. ZIP file members 3134, uncompressed 375154537 bytes. 전부 read 및 CRC 검증, 동일 exact path 중복0, 검사한 경로 traversal 후보0. 파일을 실행하거나 원본 수정하지 않음. Workshop ID 7개. appworkshop manifest, 실제 활성 profile, 실제 설치 빌드 및 시점 미확보. mod별 project.xml PublishedFileId는 7/7 폴더와 일치, preview7/7, TargetBuild 모두0, UploadMode direct_upload, Messiah1.0 및 나머지0.0, skin metadata private 및 나머지 public. 메타데이터는 실제 최신/공개 상태·라이선스·DLC 호환 증거 아님. 제작자 절대 경로 미게시.

| ID | 표본 | 파일 | Effect | Buff | Trinket | Quirk | Hero skill lines |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
|3465178069|Daze Dependency|47|29|14|0|0|0|
|3505113870|The Messiah|211|205|218|11|0|40|
|3570948383|The Soulbinder Class Mod|324|290|245|10|0|123|
|3636094667|Marchioness|234|73|25|9|0|35|
|3669966489|The Fiend Festival|1964|677|494|48|32|0|
|3731728319|DD2 Crusader Skin|98|0|0|0|0|0|
|3746001956|The Milkmaid Reconstructed|256|160|251|14|1|42|
|합계||3134|1434|1247|92|33|240|

113 JSON/95 XML parse, 426 .darkest line scan, 11048 구조 레코드 후보, 26043 선택 필드 발생, rarity 선언48, Fiend Festival monster skill .info 선언571. 모두 발생/선언 수이며 고유 엔진 기능 및 최종 콘텐츠 수 아님. .darkest 줄 단위 lexical scan, art와 info 분리, 전체 문법 및 여러 줄/비표준 구문, 비인용 참조, 순서/중복 우선권/CSV 및 바이너리 의미 검증 미수행. JSON parse의 성공은 의미 유효성 아님.

## 2. GR 생성 규격 보완 후보

- GR06: 92 장신구 중5 price 생략 + shard 존재(messiah_com_trinket, soulbinder_comet_greatsword, Moth_CoM, bottomless_pail, lost_bracelet). 기존 Base490의 공통7 필드는 관측이며 일반 가격과 shard 프로필을 분리할 근거. 나머지6 공통 필드는 모두 존재. 실제 생략 허용·가격 계산·구매 및 DLC 소비 경로 미검증. set_id, visual_rarity, 추가 트리거, transform_on_quest_complete, trigger_limit 등 추가 필드 관측. 기존 T/Q 39개 runtime 시험 유지, 수정 조각 별도 후속 시험 후보. 필수/선택 자동 확정 및 게이트 변경 금지.
- GR07: Milkmaid shared/quirk/milkmaid.quirk_library.json /quirks/0 milkmaid_husk_body: disease true, positive false, random_chance0, slot_size3, activity/camping cure 및 replace false, buff7, incompatible4 Crimson Curse 후보, use_item_dungeon_effects에서 estate/vv_chalice→Milk_Husk_Body_Refuse_Chalice. 실제 부여/획득·치료·슬롯 계산·Effect 동작 미확인. Fiend 32 + Milkmaid1 기벽 선언.
- GR03/04/08: Daze Dependency 29 Effect/14 Buff. effects/daze_framework.effects.darkest L42/L68/L70 daze, L75/76 undaze. speed_rating -999, is_actor_status stunned 반전, remove_on_battle_complete, 저항·확률 조정 및 initiative_change/queue, 자체 tooltip/UI/audio. -4000% 등 음수 chance 보존. 실제 우회 동작 및 구/신 엔진 이력 미확인.
- Soulbinder→Daze Dependency 28개 선별 Effect 참조 후보(정확한 ID 관측). 강제 의존 및 실제 로더 order 미확정. Daze framework와 새 내장 Daze를 동일한 기법으로 간주하지 않음.
- Fiend Festival effects/sinister_circus.effects.darkest L495~497 Kickflip Daze 1/3/5: .daze 1, chance90/110/130%, queue true. L499~501 Kickflip Stun 1/3/5: .requires_status "dazed", 동일 chance 및 stun1. 2026 Feature List의 조건부 Stun 문법과 구조 일치. 실행 순서·반복 적용 결과 미확인. Messiah/ Milkmaid의 fake daze 0% 등 비활성 후보는 실제 동작 증거 아님.
- GR10/11: Fiend Festival carnival.dungeon.json id_index19/released true/requires_quest_to_display false. carnival.props.darkest 및 difficulty1~6 props.darkest 7개. 이는 기존 지역 기본/난이도형 props 관측이며 신규 prefix additive props 증명 아님. town_events embark_party_buff_carnival_buff minimum_week6/base_chance0, embark_party_buff 3개 action. 주6 자동 발생 및 실제 던전 해금 단정 금지.
- GR02/10: Messiah size0/initiative0 monster 및 HP reaction/spawn/loot 선언, class 설명의 파티1 제한과 연결 후보. 기존 일반4-slot/size1~4 보수적 규칙은 특수 몬스터 지원 판정과 별개. 실제 점유 및 승리 조건 미검증.
- Skin: 94 heroes 상대경로를 기존 heroes.zip에 대조, 28 경로 관측(26 동일 SHA/2 상이), 66 미발견. 실제 스켈레톤 호환 및 FX/렌더 미검증. 단순 동일 파일 포함이 새 자산 수/우선권 아님.

## 3. 2026 Feature List 87 연구행 대조

선별 구조/필드 및 줄 레코드에서 10개 연구행 43회: OD-001 daze11, OD-002 undaze2, OD-003 dazed3, OD-016 dotShuffle12, OD-017 cure_burn2, OD-021 requires_status3, OD-026 suppress_bark2, OD-063 hp_dot_burn_decay_percent2, OD-064 ignore_stealth5, OD-065 hp_dot_heal1. 같은 레코드가 여러 행에 대응할 수 있음. 실제 신규 엔진 기능 수 아님. 나머지77은 이번 선별 탐색에서 hit 없음/구조 또는 동작 미집계로 나눠야 하며 미지원 단정 금지. 기존 87행과 출처 연결만, 런타임 NOT_RUN 유지.

## 4. 패키지 및 모드 관리

modfiles.txt 3097 목록 행: 3094 byte size 일치, 3 self-manifest size 불일치(Daze/Soulbinder/Skin), 명시 목록 경로 누락0/중복0, 미등록 파일37(파일 자체·uploader log·스킨 FX 등). self-manifest 크기는 자체 목록 갱신 영향 후보이며 실제 오류 미확인. archive에 있는 파일과 manifest 등록·실제 게임 로드를 분리. 5 steam_workshop_uploader.log는 제작자 업로더 로그이며 game app.log 아님. Soulbinder manifest에 EXE3/shortcut1 등록 확인; 실행·위험성 단정·재배포 없음, 생성 패키지에 임의 포함 금지. 제작 보조 파일과 runtime payload 분리 검토.
선별 3201 관계: own2905, Base 후보214, 타 모드 후보32, 제공 범위 미발견50(Effect32/Quirk10/Buff8). 타 모드32 = Soulbinder Daze28 및 Milkmaid rarity4. Milkmaid의 crimson_court/comet은 다른 모드에서도 발견되며 실제 DLC provider 우선 확인; 타 모드 의존 단정 금지. own/base/other는 검색 후보 우선 분류, 중복/실제 loader winner 아님. 전체 DLC 및 unquoted/비선별 참조 미확보. 신규 dummy 정의·자동수리 금지.

같은 상대경로12군: 동일 bytes4/상이8. 이 중 metadata/log/진단 5군(project.xml, preview_icon.png, modfiles.txt, uploader log, localization/missing_files.txt)은 게임 콘텐츠 경로 충돌과 분리. 콘텐츠 경로7군에서 실제 비교 후보: 3개 모드의 vermintide.rarities.trinkets.json SHA 서로 상이. Soulbinder/Marchioness의 파싱된 rarity5개 ID/값은 동일(universal), Milkmaid는 동일 ID5개 award_category=battle, insert_before=trophy 동일. 파일 byte 차이와 구조 의미 변경을 분리. rarity_comet.png, rarity_crimson_court.png는 각3 모드/2 distinct SHA. com/crimson_court/east_town rarity 파일 및 rarity_sakura.png 동일 bytes 군. 실제 활성 순서·병합·보상 결과 미검증. A05 및 AMM에 후보 증거로 전달.

## 5. 산출물 및 상태

[실제 보존 Library](https://chatgpt.com/library/d/6b1844a7ba9c8191b32b9674c9c60c08) DD1_Workshop_262060_Review_v0.1.zip, 352010 bytes, 15파일(13 CSV+README+summary JSON), CRC 정상, SHA256 183e53d7d01f33097c752761fd58d4eae862c668d0d37926d9de02ede4666510. inventory/metadata/manifest/parse/field/ref/relative_path_overlap/ode_delta/trinket_profile/rarity_comparison/skin_base/directory/mod_summary. 파생 메타데이터만 개인 Library 저장, 원본 336MiB 및 자산/실행파일/원본 로컬 경로 GitHub 미커밋. Notion 직접 ZIP 첨부/Project 소스 자동 추가 아님. GitHub 문서 브랜치 PR54 draft, main 미병합.

02 MR-14 실제 표본7 확보 및 선별 정적 검토 완료, MR-04 공식 manager guide 본문 및 MR-16 Discord 내부 자료 미확보, 02 전체 부분 완료. 03 실제 게임 설치본 DLC/props/scripts/공식 도구/빌드/app.log는 이번 ZIP으로 확보되지 않음. 기존 원본 자료 재사용. 04 실제 표본 선행 분석(부분 완료), 05 생성 규격 보완 후보, 06 T/Q 39개 runtime 미실행. 우선 다음은 03 설치본 자료 및 DLC 정의/실제 파일 목록 확보, 02 공식 가이드 본문 병행; 04 추가 독립 표본은 기존 7개 재사용. GR/BM/A05/MTL/AMM 공통 연구 근거. BM04 보류/BM07 작업 및 기존 게이트 변경 없음. 실제 game/runtime/product/manager execution 0.
