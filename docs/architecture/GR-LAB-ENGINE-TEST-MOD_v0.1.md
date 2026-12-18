# GR-LAB — DD1 게임 규칙 검증 전용 테스트 모드 v0.1

2026-12-07 KST / 연구용 / GENERATED_STATIC_VALIDATED_RUNTIME_PENDING. 기존 GR v0.6의 INT-06~12 실게임 검증 준비 산출물. 기존 SDD, REQ, AC, TV, 제품 코드, 계산 및 A14 Export 게이트 변경 없음. 엔진 실행 0건. 테스트 모드 자체는 승인된 제품 Export 기능과 무관한 로컬 실험 후보이며 사용자의 설치/실제 세이브를 변경하지 않았다.

## 설계 결정 및 출처

신규 클래스 대신 기존 crusader ID/장비/스킬 ID 재사용. 신규 클래스 등록, id_index, Spine, LOC2, 등장조건 등 비계산 요소의 검증을 분리하기 위해 선택. 각 실험 모드 폴더에서만 동일 상대경로의 영웅 info 정의를 대체하며 원본은 읽기 전용. 스킬의 기존 이름/설명/아트와 변경된 기능은 불일치할 수 있으므로 ID 대응표 및 스모크 필요. 사용자 제공 heroes.zip의 crusader.info.darkest SHA256 6a0be6287e6933c94686846c5058f6f82b961e435cf474ca9d5b252e2ea00010, buffs.zip 및 effects.zip의 실제 스키마·ID, rules.json v0.6 근거. [공식 모딩 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757)의 상대경로/로드 순서, [커뮤니티 모딩 절차](https://steamcommunity.com/sharedfiles/filedetails/?id=2918752848)의 dont_submit 로컬 매니페스트 방식 참조. 현행 빌드에서 확인 전 문헌 설명을 엔진 검증으로 승격하지 않는다.

## 제공 패키지

DD1_GR_Test_Lab_v0.1.zip, SHA256 18637ebebe6b705ea7f1d18a82534f20fce7fd491694e04ff3ceddef9568d034, 26파일, CRC 검사 통과. 로컬 제공 산출물로 실제 원본/파생 영웅 파일/ZIP은 GitHub 미커밋. Python 3.10+ 표준 라이브러리 build_lab.py(사용자 소유 원본으로 재생성, 신규 staging 폴더만 쓰기/덮어쓰기 거부) 및 validate_lab.py, README_ko.md, runtime_cases.csv, static_validation.csv. 자동 설치·업로드·세이브 수정 없음. project.xml의 ModDataPath는 사용자가 실제 모드 폴더 경로로 지정, UploadMode=dont_submit / Visibility=private. modfiles.txt는 상대경로 및 바이트 수 후보로 제공하고 공식 설치본 도구에서 재생성 및 로더 스모크 필요. 

| 프로필 | 설정 | 실험 |
| --- | --- | --- |
| A HP_Stack | HP100, DMG10–10, SPD5 | INT-06 +10%, +15%, -20%, 같은 ID 반복 |
| B Condition_Trigger | HP100, DMG1–1, SPD5 | INT-07/08 횃불·위치 조건 및 반전, hit/miss 4조합, chance 0/100 |
| C Duration_Rounding | HP33, 무기0=6–6/1=12–12, SPD5 | INT-09/10 +10% HP, +15% 피해, Buff duration2, 치명타·기절·Wicked Surge |
| Base 관찰 | 변경 없는 괴인/유물수집상 | INT-11 변신·가드·죽음의 문턱 및 회복 |
| D Load_Order_101 | HP101, DMG10–10, SPD5 | INT-12 동일 영웅 상대경로 우선순위 |
| E Load_Order_102 | HP102, DMG10–10, SPD5 | INT-12 D/E 순서 반전 비교 |

A/B/C의 7스킬×5등급, D/E 원래 스킬 유지. 모든 프로필 기본 방어구 DODGE/PROT/SPD 0, 무기 ACC MOD/CRIT 0, 8저항 원문 유지. 생성 기벽 수 0 설정은 스크립트 시작 영웅의 고정 기벽 제거를 보장하지 않는다. 신규 ID 접두사 dd1_grlab_. A~C는 동시에 활성화하지 않음. D/E만 로드 실험에 동시 활성화.

## 실험 대응

A: bulwark_of_faith +10% HP, battle_heal(자신 선택) +15%, inspiring_cry(자신 선택) -20%; 두 회복 스킬은 1 HP 회복도 포함하므로 현재 HP가 아니라 최대 HP 측정. 모든 시험 Buff Effect duration=8 설정. 100→+10/+15 후보 125 vs 126.5, +10/-20 90 vs 88, 같은 +10 반복 120 vs 121 vs 갱신 110. 동시 활성 확인 필요.

B: bulwark_of_faith SPD +2 lightabove 50 / +5 lightbelow 50; battle_heal SPD +3 in_rank0 / +7 반전. smite T/F +1, zealous_accusation T/T +2, stunning_blow F/T +3, holy_lance F/F +4 (hit/miss, duration2). inspiring_cry chance0% +2 및 100% +5. 공격 ACC55%, 실제 hit/miss 관찰. 정확한 횃불 경계 확보 실패 시 보류.

C: bulwark_of_faith HP33×1.1=36.3 후보; battle_heal 피해 양 끝 ×1.15, 무기0/1 후보 6.9/13.8. inspiring_cry SPD+4 Buff duration2, Effect duration 생략. smite 스킬 crit 100% 설정 및 원래 crit→on_crit_prot; 실제 치명 발생 시만 관측. stunning_blow Stun1; holy_lance 아군 대상 기존 Wicked Surge(duration 3/2) 호출은 별도 스모크 후 관측. 아트/대상 불일치로 실패 시 사례 보류.

D/E: 원래 스킬을 유지하고 생성된 두 영웅 파일의 차이가 HP101/102뿐임을 정적 검사. 각 단독 로드 후 D 위/E 아래, E 위/D 아래 실제 HP 캡처. 동일 파일 우선순위 시험이지 mode.effects.darkest 난이도/Effect 우선권 시험 아님.

## 검증 및 제한

| 검사 | 결과 |
| --- | --- |
| 5개 모드 × 9개 정적 검사 (ID·스킬·HP·참조·반복필드·XML·후보 매니페스트·재현성) | 45/45 PASS_STATIC |
| D/E 단일 변수, 영웅 원본 해시 불변, 생성 덮어쓰기 거부 | 3/3 PASS_STATIC |
| 총 정적 검사 | 48/48 PASS_STATIC |
| 신규 정의 | Buff 17, Effect 14, 제공 원본 ID와 중복 0 |
| 영웅 스킬 레코드 | 175, 참조 ID 제공 범위 일치 |
| 실제 런타임 사례 | 42개 NOT_RUN (v0.6 후보30 + 스모크5 + 추가7) |
| 공식 업로더/로더·UI/애니메이션·실제 게임 실행 | NOT_RUN |

42개 시험은 초기 계획이며 일부는 추가 variant/fixture 필요(HP33 +10/-20, 정확한 횃불 경계, Egg Heal Hero 난이도 등). queue 조합, 몬스터/Encounter 통제기, 자동 로그 수집, 실제 DLC/Workshop 모드 로드 및 포괄적인 상한 검증 미포함. 게임 실측이 없는 INT-06~12를 PASS_RUNTIME으로 변경하지 않는다. INT-05 예외5건 유지.

## 다음 사용자 실행 및 인계

원본/세이브 백업, 새 테스트 캠페인, 다른 모드 비활성화, build/DLC/난이도/모드 목록 기록. A만 신규 mods 하위 폴더로 복사하고 절대 경로 및 dont_submit 확인 후 공식 도구로 로컬 매니페스트 준비. SMOKE-A의 HP100 및 스킬 작동 확인 후 06-H1/06-H2/06-H4, 이후 C 10-H1 우선. runtime_cases.csv에 실제값, 반복 수, 증거 및 판정 기입. 설치/스모크 실패 시 다른 시험 중단하고 로그/스크린샷 공유. 기존 세이브에서 사용 금지; 실험 종료 시 테스트 캠페인 해제 및 해당 모드 폴더만 제거. 제품 최종 계산·Export 승인/PR 병합과 분리.
