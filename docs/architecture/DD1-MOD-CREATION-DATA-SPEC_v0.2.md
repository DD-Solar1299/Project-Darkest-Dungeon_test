# DD1 모드 생성 규격 v0.2 — GR/BM 공통 연구 근거 및 산출물 관리

2026-12-09 KST / Draft / CROSS_DOMAIN_STATIC_EVIDENCE_LINKED

## 1. 목적 및 기준

사용자 요청에 따라 GR-01~12 원본 규칙 사전과 SDD V4-2 오버홀·테마 모드 분석의 근거를 상호 연결한다. 모드 생성, 모딩 기법, 모드 분석, 모드 관리 및 밸런스 분석에서 같은 증거를 재사용한다. 기존 LIB-DD1-MOD-SPEC-001 v0.1의 관측 필드1911, 레시피23, 프로필14, 검사 기준25, 정적 예제73/73은 변경하지 않는다. 본 회차는 문서 대조/근거 연결 및 산출물 보존이며 신규 엔진 시험·신규 정적 predicate 실행은 0건. 실제 최소 구성·허용범위·실효 로드·권리는 기존 미검증 상태 유지. 신규 SDD/REQ/AC/TV·제품 코드·개발 순서·필수 Export 게이트 변경 없음.

공통 Master:
- [GR 사전 v1.0](https://app.notion.com/p/42fc68f5db4c81ec9a5fc73288685fb1)
- [모드 생성 규격 LIB-DD1-MOD-SPEC-001](https://app.notion.com/p/430c68f5db4c814daceec23df4348b12)
- [기존 v0.1 고정 문서](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/83293b204d788d33f1004460c39b2f757d119bf1/docs/architecture/DD1-MOD-CREATION-DATA-SPEC_v0.1.md)
- [BM-V4-THM-001 오버홀 비교 Master](https://app.notion.com/p/42ec68f5db4c818a8a6fc1bd58ad316c)
- [CR-V4-THM-001 R002](https://app.notion.com/p/42ec68f5db4c819c86cdd03a9328f04c) 및 [V4 THM](https://app.notion.com/p/42ec68f5db4c814e879ecf762cb9de48)

## 2. 오버홀 표본별 고정 근거

이번 회차 Notion 및 아래 GitHub 고정 분석 문서 5개를 직접 재열람했다. 원본 모드 파일/이전 Review·Full ZIP은 이번 회차 재파싱·재해시하지 않았다. 고정 문서의 Codex 보고와 당시 GPT의 독립 ZIP 검수 범위를 구분한다. Base 설치 트리는 순정 인증되지 않았으며 GR 제공 원본과 같은 빌드·스냅샷이라고 가정하지 않는다.

| 표본 | 본편 파일/구조 레코드 | 검증 상태 및 출처 |
| --- | --- | --- |
| BM01 LLE | 5964/96499 | 정적 통합 종료, 21 기법 사례. [고정 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/4da365b3bbe2cae078845015ab92668e201136c3/docs/architecture/BM01-LLE-20261207-Evidence_Integration.json) |
| BM02 Sunward Isles | 1165/5720 | 본편 정적 통합, 비교18 사례. [고정 보고서](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/46506375a92904027b106e5b0545861fd64b50e3/docs/architecture/BM02-Sunward-Isles-20261208-Evidence_Integration.md) |
| BM03 KCC | 975/14253 | 본편 정적 통합, 연구20·비교40행. [고정 보고서](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/bd152c208fb8b96d43c6abd53b6d7d1a9a8cbc96/docs/architecture/BM03-KCC-20261209-Evidence_Integration.md) |
| BM04 Black Reliquary | 미확보 | DEFERRED_INPUT, 독립 AppID 2119270, 일반 DD1 모드 provider 아님 |
| BM05 PBD | 5701/160632 | 본편 정적 통합, 연구20·비교60행, DRIFT_DETECTED. [고정 보고서](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/068ae7af4cd03f615175ff180710f15bcb1264e4/docs/architecture/BM05-Pitch-Black-Dungeon-20261209-Evidence_Integration.md) |
| BM06 Nightmare | 612/10223 | 본편 정적 통합, 연구12·비교48행, DRIFT_DETECTED. [고정 보고서](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/faa71033c2bfdb648feac62d716bfbe80d5b86ea/docs/architecture/BM06-The-Nightmare-GRLAB-20261209-Evidence_Integration.md) |
| BM07 Vermintide | 미확보 | HANDOFF_PREPARED / INPUT_NOT_YET_VERIFIED; [인계서](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/7e078b87feb4ab52a1bdc3f0927005024afdb6b3/docs/architecture/BM07-Vermintide-Analysis-Handoff.md) |

구조 레코드 수는 고유 콘텐츠/엔진 기능 수가 아니다. 신규 엔진 기법 확정0. BM04/07 및 별도 패치는 완료 처리하지 않는다. BM05/06 소스 변동 이력 및 전체 검사 실패 상태를 보존. GR-LAB 로컬 5개 모드는 Base/BM 본편에서 제외한다.

## 3. 생성 규격 보완 연구표

아래 XG 식별자는 자료 색인용이며 정식 요구사항/테스트 ID가 아니다. 선언이 확인된 구조를 근거로 입력 보존 및 검증 후보를 추가한다. 기존 25 정적 검증 기준은 별도 유지하고 이번 후보는 아직 시험하지 않았다.

| 연구 ID | 실제 모드 근거 및 위치 | GR·보완 내용 | 실제 확인 필요 |
| --- | --- | --- | --- |
| XG-01 | BM01 CASE-01/02; BM02 비교1/2; BM03 사례11/12. 지속 스트레스·상태 전달/방향 전환 | GR-03/04/08: dotStress, duration, queue, steal_buff_stat_type, swap_source_and_target 등 순서·단위·대상 보존 | 발동/저항/제거/중첩·사망 |
| XG-02 | BM01 CASE-03/04/08; BM02 비교3/4; BM03 사례5~8; BM05 사례6~8; BM06 사례7 | GR-02/03/08/10: capture, release, mode, class switch, death_class, summon+cleanup 구분, HP·Buff·쿨다운 재설정 옵션 | 포획 복귀·실제 상태 전이·호출 순서 |
| XG-03 | BM01 CASE-05/06/09/10; BM02 비교6~8; BM03 사례9/10; BM05 사례9/12; BM06 사례8 | GR-03/04: 반격 부여/제거, combat_end·quest_end 및 duration 공존 | 수명·반격·정리·중첩 |
| XG-04 | BM01 CASE-11~13; BM03 shared/quirk/koalapack.quirk_library.json /quirks/0, /quirks/11 및 koalapack.quirk_act_outs.json | GR-04/07/08/09: evolution_duration_min/max, evolution_class_id, use_item_changes, act-out class branches, slot_size=0, 순환·반전 조건. KCC fishman_disease→fishman_quirk, watched↔watched_evolved는 선언된 전이 | 시간 단위, 치료/교체/저장, 클래스별 분기 및 미정의 클래스 fallback; 아이템 전이를 제거/완치로 단정 금지 |
| XG-05 | BM02 비교9~12/18, ship/ship_wave·주6 최소 도입·plot 선행; BM01 CASE-14 | GR-09/10/11: 지역 등록, 이벤트→퀘스트→선행→일반 생성→지역별 출현, map/resource 참조 | 실제 도입, unlock 및 퀘스트 발생, 등록 UI/맵 |
| XG-06 | BM02 비교13~16: port/ryokan/shrine/koban | GR-05/09/11: 구역 건물·화폐·강화·가격·보급 연계, 새로운 currency 소비자 확인 | 획득·소모·표시·비용·건물 효과 |
| XG-07 | BM03 60 mash파일/4197 선언; BM06 weald.conditional.7.mash.darkest lines1~4 | GR-08/10: 지역/난이도/조건/순서·중복 개체, local chance/weight·limit/ambush와 spawn→Effect→Buff 분리 | 최종 Encounter 선택·가중치 조합·소환 |
| XG-08 | BM05 crusader armour0 HP33→26, weapon0 6–12→7–14, gold1750→2500, torch buy75→125, cutoffAlwaysHit .95→.90 | GR-01/05/08/09/11: owner/등급/단위 일치 비교. 필드 변경 전후와 실제 최종 성능 분리. 선언 수치 변경은 계산 후보만 | 실효 로드 및 피해·명중·경제의 인과 |
| XG-09 | BM05 corpse_A: initiative0, alive_round_limit3, ferment/fumigate, brain corpse | GR-02/08/10: 시체 marker·사망 변환·추가 행동 구분; 0 기본 턴이 행동 불가를 의미하지 않음 | 실제 행동 경로와 수명·부활 |
| XG-10 | BM06 campaign/quest/quest.generation.json /generation/difficulty/generated_resolve_level_difficulties/3, restriction/difficulty/resolve_level_threshold_table, 난이도7 Mash | GR-05/08/10/12: 신규 난이도·입장·생성·보상/UI·LOC/Save 연결 후보; hero max level과 분리 | V4-DUN-008 R002 연구만. 실제 등록/Save 재진입 및 엔진 지원 확인 전 적용/Export 미승인 |
| XG-11 | BM06 trinkets/hell.rarities.trinkets.json /rarities/4 mythical, loot/hell_overrides.loot.json, potions.effects.darkest | GR-03/04/06/09: rarity→loot→reward, 소모품 복합 Effect, 신규 레코드의 실제 소비자 및 획득 경로 | 드랍·장착·사용·효과·보상 |
| XG-12 | BM01/02/03/05/06 Spine·GUID·FMOD·LOC2/내레이션 사례, BM06 audio/hell.campaign.guid_overrides.json | GR-02/10/12 보조: resource type/path/hash/version/참조/공용 슬롯과 권리. 바이너리 미지원은 구조 조회만 | 렌더·오디오 재생·컴파일·fallback·경쟁 슬롯 실효 |
| XG-13 | BM01 884 구문 경계 이상, BM02 XML2 실패/DM5 미지원, BM05 owner-local skill82/encounter47/resource1 typed gap, BM06 5 비어있지 않은 gap+1 명시 빈값 | 전체 GR: 구문·빈값·누락·반복·오류·지원 범위 보존. prefix별 추가/대체·owner 및 variant 참조, 미해결과 문자열 후보 분리 | parser/등록/로드; dummy 정의 또는 자동 수리 금지 |
| XG-14 | BM05/06 Base DRIFT 및 GRLAB D/E HP101/102 후보 | GR-12: snapshot·비교용 provider·프로필·검증 증거 분리 | D 단독/E 단독/D→E/E→D; 설정 순서와 실효값 확인 |

공통필드/구조 유사성은 같은 게임 동작이나 새로운 엔진 기능을 뜻하지 않는다. 공통 선언이 확인된 경우에도 필수/선택·최대/최소·기본값·실제 효과는 이전 증거 범위 또는 새 시험으로만 확정. 연구 표본의 허용값을 전체 엔진 상한으로 강제하지 않는다.

## 4. 공통 증거 소비 및 기존 계약 연결

아래는 현행 문서에서 직접 확인한 기존 계약의 자료 참조 후보이며 승인 REQ/AC/TV 관계 변경이 아니다.

| 활용 위치 | 기존 계약 | 자료 활용 |
| --- | --- | --- |
| V2 모드 생성/제작자 가이드 | [SDD-V2-MC-001](https://app.notion.com/p/42dc68f5db4c81c18e6cd91993b40f3e), MB-02/05/06/07/10/15/16/19/20, CREATE-01~07, R005 | 필드·파일·참조·최소 구성·권리·검증/Export 자료; 전문 편집 책임 및 외부 제작 가이드 경계 유지 |
| V3 모드 분석 | [MA](https://app.notion.com/p/42ec68f5db4c813a917dea035fba49a6) MA-002/003/005/008/009/010/013 | Source/Revision/RecordRef 비교, 미인식·추정 실행·충돌 후보 |
| V3 모딩 기법 도감 | [MTL](https://app.notion.com/p/42ec68f5db4c8157b851f650f28d3dea) MTL-003/004/007/008/009/010/016 | 기법/조건/참조/증거, 재사용·검증·권리 제한, 비교·제작 연계 |
| V3 고급 모드 관리 | [AMM](https://app.notion.com/p/42ec68f5db4c81c0b68ffb20c80eee5e) AMM-003/004/007/008/011/012/014/016/023 | 필수·선택·외부·미확인 의존, 경로/ID/리소스/규칙 겹침, 호환 패치, 업데이트 stale, 분석 이력 |
| V3 밸런스 분석 | BA-003~015/021/022 기존 GR v1.0 연계 | 수치·조건·제한·직접/간접 영향, 모드별 비교 근거 |
| V4 테마 제작 | THM-003/004/008/009/011 R002 | 6대분류/9유형은 서로 다른 축; 테마 의도 vs MA 관측, 리소스/권리/프로필, 대상 분모 및 독립 검수 상태 |
| V4 던전/난이도 | DUN-008 R002 | 신규 단계 기획/지원 분류만, 실제 엔진 지원·등록·Export 미승인 |

모드 관리에는 네 종류를 독립 기록: Discovery Order, Configured Order, Game Order, Effective Result. 동일 경로/ID는 충돌 후보이며 실제 winner 아님. 실제 로드 확인 전 겹침·미발견을 필수 충돌/필수 패치로 승격 금지. 프로필 및 source version/hash/권리 상태·지원 여부가 바뀌면 관련 증거만 stale 처리. BM 본편·애드온·독립 배포·시험 모드·비교 전용 자료를 혼합하지 않는다.

공동 연구 기록의 최소 정보: 출처/스냅샷/원문 상대경로/ID/owner/variant/line 또는 JSON Pointer/해시, 비교 기준과 원시값·단위, 필드·참조·조건, 증거 유형(OBSERVED/DOCUMENTED/USER_REPORTED/TOOL_CONSERVATIVE/UNKNOWN), 확인된 직접 영향과 간접 후보, 실제 검증 환경·결과·권리 및 재사용 제한. 독립 실제 시험 없는 PASS 금지. 이 기록 형태는 문서 관리 기준이며 신규 DB/API 구현 설계 아님.

## 5. 공동 시험 및 잔여 과제

기존 R01~14와 A03~06/BM 시험을 중복 실행하지 않고 공통 증거를 참조한다. 추가 시험 후보: 신규 기벽 진화/아이템 전이/act-out 분기(기존 R07), 포획/변신/반격/종료 정리(R02~04/08), 지역 이벤트·plot·난이도·출현·보상(R09~11), 신규 rarity·장신구 획득/장착 및 소모품(R06/09), GUID/LOC2/리소스 경쟁(R12~13), DSON/Backer(R14), 로드 교차 순서(R12). 모두 추가 실행 NOT_RUN. 승인된 기존 위험 및 권리 OPEN, 필수 게이트 유지. BM06 보고서의 GRLAB 16개 actual_result=null은 그 분석 세션의 실행 미관측이다. 별도 본 대화에서 사용자 보고한 v0.1 스모크5/단일 HP+10% 100→110은 역사 USER_REPORTED 그대로 유지; 파일·빌드·프로필 일치 미검증으로 BM06의 16개 시험에 자동 PASS 전이 금지. v0.2 해금 실측도 미실행.

GR 참조 예외162/Prop22 등은 BM의 이름만으로 해소하지 않는다. 현재 제공 원본/DLC 및 실제 활성 모드 정의·타입·소유 범위 확인 필요. BM 표본을 Base provider로 끌어다 누락 자동 복구 금지. app.log 및 실제 활성 프로필, DLC·props·scripts, 도구 및 리소스 확보 필요. BM07 및 후속 자료는 동일 색인에 해당 표본 고정 문서와 개별 근거/상태 추가. 다른 대화에서 이 문서를 열고 최신 Master 재확인 후 이어갈 것. 자동 동기화/자동 후속 분석이 설정된 것은 아님.

## 6. 실제 산출물 보존 및 등록

이전 Notion/GitHub에는 분석 보고서가 저장됐으나 상세 ZIP/CSV는 실제 첨부되지 않았다. 이번 회차 현재 로컬 11 ZIP, 3 CSV, 1 MD를 검증; 11 ZIP CRC 정상. 5 핵심 파일을 실제 바이트 그대로 새 보존 ZIP으로 묶음(7개 이전 GR ZIP+3 CSV는 통합 v1.0 내부 evidence에 포함). 실제 연구 자료는 사용자 개인 파일 라이브러리에 저장 성공. 게임 원본 아카이브, Save, EXE 등 미포함. 파생 데이터/시험 모드는 권리 확인 전 재배포하지 않음. Notion 파일 업로드 요청 URL 생성 성공 후 네트워크 DNS 실패로 바이트 첨부 실패; Notion에는 Library 링크/해시/문서 색인을 등록한다. GitHub AGENTS.md의 원본·게임 자산·Save·Export·생성 바이너리 커밋 금지와 기존 파생 데이터 미커밋 정책을 유지. GitHub에는 문서와 색인만 기록, PR #54 docs 브랜치 초안 유지, main 병합 없음. Library 저장은 Project 소스 자동 첨부가 아니다.

**실제 보존 위치:** [ChatGPT Library / DD1 Mod Tool Research](https://chatgpt.com/library/d/6b1844a7ba9c8191b32b9674c9c60c08). 파일 DD1_GR_Mod_Research_Archive_20261209.zip, 1658253 bytes, SHA256 a27141bc81fe5e4666ef40292b3035848056adae0cf22d3f31ae18c0ab170ad6, CRC 정상. 내부 MANIFEST.json 및 README 포함.

| 파일 | Bytes | SHA256 |
| --- | ---: | --- |
| GR-01_12_Dictionary_v1.0.zip |1213046|19c15b0d9aee6a33edc4ab4efc5ccce1183fdcec2d9a42f339617b15e7ebfad8|
| DD1_Game_Rules_Dictionary_v1.0.md |16009|c614abf740ba8f3ed10ddee09696ca464e39b452782b347e844200ee60ba87e4|
| DD1_Mod_Creation_Spec_v0.1.zip |402091|b55b18277dac5a8d2e49877f53baddf7dcd03a23da1f8cc60432af58a67d0a8c|
| DD1_GR_Test_Lab_v0.1.zip |28471|18637ebebe6b705ea7f1d18a82534f20fce7fd491694e04ff3ceddef9568d034|
| DD1_GR_Test_Lab_v0.2.zip |29912|68125ac5b45f229fd5b6f1155423fb7dba7b2a25d561631bd4e94cabedc84f52|

향후 작업 종료 시 실제 파일 생성/검증 → 허용된 위치에 실제 저장 → Notion Master/관련 문서 링크 및 GitHub 문서 고정 commit → 저장 위치·해시·검증 상태 인계. 저장 실패는 미저장으로 명시. 개인 Library 접근 또는 프로젝트 첨부는 각각 별도 상태로 관리. 승인된 코드·요구사항·게이트를 문서 연결 때문에 변경하지 않는다.