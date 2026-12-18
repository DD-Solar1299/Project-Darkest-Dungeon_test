# GR source intake
## 2026-12-09 — 추가 원본 확보 및 GR-06/07/12 선행 검사

사용자 제공 15개 압축 파일의 파일 목록을 직접 열어 확인. 14 ZIP 및 shaders.7z(53개 파일 목록 확인). 전체 파서/게임 런타임 검증은 아직 아님. 원본 및 사용자 모드 파일 GitHub 미커밋, SDD/Plan/Tasks/제품 코드/필수 게이트 변경 없음.

| 파일 | 내부 파일 수 | 범위 |
| --- | ---: | --- |
| trinkets.zip | 3 | 장신구 entries/rarities/starting |
| upgrades.zip | 23 | 강화 JSON |
| campaign.zip | 445 | 원정·마을·성장 및 이미지 |
| raid.zip | 82 | AI 및 야영 JSON, 이미지 |
| shared.zip | 273 | 기벽/질병·Buff·rules·공통 설정 |
| modes.zip | 58 | base/radiant/new_game_plus |
| inventory.zip | 8 | .darkest |
| loot.zip | 4 | 전리품 JSON |
| curios.zip | 2 | CSV |
| dungeons.zip | 331 | 던전 설정 및 자원 |
| monsters.zip | 3198 | 몬스터 설정 및 자원 |
| maps.zip | 7 | .dm |
| localization.zip | 40 | LOC2/XML 등 |
| shaders.7z | 53 | GLSL 및 컴파일 셰이더 |
| mods.zip | 1 | preview_icon.png만 존재 |

선행 검사: trinkets entries 490개/고유 ID 490, 희귀도 14종 모두 연결, 직업 제한 79개, Buff 참조 1964건(유일 1932, 동일 내용 중복 정의 후보 32: TB_DMG_B_2_L/H 각16, 미발견0). E1 base.entries.trinkets.json 해시 일치. starting 배열 빈 값. 세트/DLC/획득·장착 실제 규칙은 추가 분석 필요. shared.zip의 기벽 원본 SHA256 1057eb8e3f3961d65fe1e1e6396b7a5a0fb608247765258d210d360205141240로 E1 일치, E9 9월 자료와 별개. 170개/170 고유, 긍정68/부정79/질병23, Buff 참조195(유일193, 상이한 중복 후보2, 미발견0), 상호배제130(미발견0). E9 기록은 역사 자료로 유지. 기존 Buff와 rules 해시 일치. modes의 radiant/new_game_plus 각각 folder_override=true, base=false. 난이도별 mode.effects.darkest 각각 26개 ID 모두 base와 일치, 기존 effects.zip의 mode 파일과 두 파일 모두 SHA 불일치; 출처 미확정 파일로 보존. radiant rules의 밝은 횃불 회피 보정 4→7.5, NG+ 도주 스트레스 20→25, 주차 한도91→86, 사망한도13→12 등 정적 변경 확인. excessCritMult vs exessCritMult 철자 차이 보존, 실제 동작 미확정.

mods.zip은 모드 분석 자료 아님. Steam Workshop 실제 파일 steamapps/workshop/content/262060/<Workshop ID>/, 로컬 모드, 활성 프로필/순서, DLC 별도 확보. 사용자 제시 DarkestDungeon/_windows/win64/app.log는 아직 미제공. 로그의 실제 기록 유형/로드 범위/오류/경고를 확보 후 검증; 로그 단독으로 모든 충돌·적용 우선권·밸런스 변경을 확정하지 않음. 개인 경로/식별자 마스킹, 원본/Save RO 유지. 추가 필요 scripts, dlc, 실제 모드 샘플 및 app.log; UI/기술 파일은 필요 시 별도. 다음: GR-06 전수 정의 감사 및 GR-07 스냅샷 갱신, GR-12 난이도별 비교, GR-05 등 순차 분석. 본 선행 검사는 완료 판정이 아님.
