# GR-04·GR-03 — 정의 원본 확보 감사 및 참조 재검증 v0.4

2026-12-07 KST / Draft / PARTIAL_STATIC_AUDIT; INT-05 BLOCKED_INPUT. GR-01/03/04 런타임 NOT_RUN. 기존 제품 코드·SDD·REQ/AC/TV 및 A14 차단 변경 없음.

## 1. 실제 확보 및 범위

- E7/E8: heroes.zip 2,510 항목, 15개 info.darkest. ZIP 전체 항목명 조사에서 *.buffs.json, *.effects.darkest, rules.json, quirk_library.json, *.entries.trinkets.json 없음.
- E9: Library에서 2026-09-04 등록된 quirk_library.json v1 원본 바이트 확보(121855 bytes), SHA256 3de89f4b8d3d6095e4e6643cf3ec99ffde57a3af0f9b89fdd7f4ebe6eaa67933. JSON 전체 파싱 성공. E1의 12-05 quirk_library.json SHA256 1057eb8e3f3961d65fe1e1e6396b7a5a0fb608247765258d210d360205141240과 다름. 별개 스냅샷이며 같은 설치·로드 문맥으로 간주하지 않는다. 순정 여부, 빌드, DLC 및 활성 모드 미확정.
- E1: [기존 12-05 보존 실파일 근거](https://app.notion.com/p/42dc68f5db4c81519d73ff710fac274e) 재열람. base.buffs.json L5–17/20–30/2500–2510/2513–2515 및 base.effects.darkest L13/16/19/29/260–264만 관측. 원본 정의 파일 전체는 여전히 없음. Library 제목 검색에서 별도 Buff/Effect/rules 원본 미발견. DD_FolderTree.txt는 폴더 구조만 나타냄.
- E10: GR-03_04_reference_audit_v0.4.csv, SHA256 6aca9bf3359a649b3855655d77bd160cf80789d0bcbc713806ec4dd5bc5f40aa, 1473 관계 행(1338 Buff/Effect + 135 기벽 상호배제). 출처·상대경로·SHA·레코드 위치/JSON Pointer·참조 순번·대상 상태 기록. 로컬 산출물, 원본/CSV GitHub 미커밋.

## 2. Buff/Effect 참조 재검증

기존 CSV 1140건을 ZIP 원본 15개에서 SHA256/줄 번호/해당 필드 안의 원시 토큰으로 대조: 불일치 0. 이 검사는 기존 추출 행의 유효성 확인이며 새 필드 전수 발견 또는 런타임 시험은 아님.
E9 quirks 배열 전체의 buffs 198개 발생(고유 Buff 183). 일반 기벽 152레코드, 질병 23레코드(질병 Buff 발생 42). E8 Buff 15 고유 ID와 E9 Buff 183개 ID의 교집합 없음.

| 출처 | Effect 발생 | Buff 발생 | 합계 |
| --- | ---: | ---: | ---: |
| 영웅 | 915 | 225 | 1140 |
| 기벽·질병 | 0 | 198 | 198 |
| 합계 | 915 | 423 | 1338 |
| 고유 ID | 594 | 198 | 792 |
| 보존 표본 ID 일치 | 20 | 1 | 21 |
| 정의 미확보 | 895 | 422 | 1317 |

20개 영웅 Effect는 E1의 Unholy Killer 1~5 이름 일치. E9 tough (/quirks/5/buffs/0) → MAXHP10은 E1 L2500–2510 이름 일치, 서로 다른 스냅샷이므로 유효 로드 대상 확정 아님. bad_humours (/quirks/73) → MAXHP-20 정의 미확보. 1317건은 TARGET_NOT_AVAILABLE_IN_SAMPLE이고 게임에 존재하지 않는다는 판정 아님. 전체 정의의 중복/로드 적용/미사용/역참조 수는 산정 불가.

## 3. 기벽·질병 파일 전체 내부 참조 검증 (GR-07 연계 참고)

175 레코드, 고유 ID 171. 4개 중복 ID 모두 두 레코드로, 서로 다른 내용을 포함. JSON Pointer는 0 기반.

| 중복 ID | 배열 위치 | 차이 |
| --- | --- | --- |
| fast_healer | 0, 140 | incompatible_quirks: slow_healer / stomach_cramp |
| quick_reflexes | 2, 9 | buffs: QUIRK_SPD_B1 / SPD2; incompatible_quirks: off_reflexes / slow_reflexes |
| gambler | 3, 121 | incompatible_quirks 및 설명 표시 필드 상이 |
| god_fearing | 4, 124 | incompatible_quirks 및 설명 표시 필드 상이 |

incompatible_quirks 135개 관계: 파일 내부 유일 대상 119, 다중 후보 15, 파일 내부 대상 없음 1(quick_reflexes /quirks/2 → off_reflexes). 고유 대상 ID 98. 다른 소스에서 제공할 수 있어 실제 게임 오류로 단정하지 않음. 레코드 출처/배열 인덱스를 포함하여 중복 보존; 임의 first/last-wins 금지. 이 파일이 수정된 데이터일 가능성은 있으나 순정 여부 단정하지 않음. GR-07 정식 승인 및 규칙 변경 아님.

## 4. 검증 상태

| 시험 | 결과 |
| --- | --- |
| AUD-01 기존 영웅 참조 SHA/줄/토큰 1140행 재검증 | PASS_STATIC_RECHECK |
| AUD-02 E9 quirks JSON 및 198개 Buff 참조 추출 | PASS_STATIC_EXTRACTION |
| AUD-03 기벽 내부 ID·상호배제 관계 135건 검사 | PASS_AUDIT_EXECUTION / 4 중복 ID, 15 모호 참조, 1 표본 내 미발견 |
| INT-05 정의 전수 연결 | BLOCKED_INPUT; 총 1338 발생 중 21 보존 이름 일치, 1317 대상 정의 미확보 |
| INT-06~12 실제 엔진·소스 충돌 실험 | NOT_RUN |

AUD-03은 감사 작업 실행 성공이지 데이터 오류 없음 판정이 아니다. 현행 제품 계산·Export 차단 유지. 실제 실행한 게임 테스트 0건.

## 5. 다음 입력 요청 (우선순위)

P0: 사용자 실제 설치의 shared/buffs/ 전체 JSON, effects/ 전체 .darkest, shared/rules.json. P1: trinkets/ 정의, shared/quirk/ 전체(현재 설치 버전), campaign/progression/ 설정, DLC의 대응 파일. 필요 시 활성 Local/Workshop 모드의 대응 파일은 소스별 별도 압축. 파일 상대경로 유지, 이미지·오디오·실행파일·세이브 제외. 빌드 및 활성 DLC/모드 정보 기록. 원본 게임 수정 금지. 외부 미확인 게임 복제 파일을 사용자 설치 원본으로 대체하지 않음.

정의 확보 후 stat_type/sub_type/rule_type/amount 단위·필드별 값 분포, 모든 Effect 이름/필드/직접 행동/참조, 중복과 대소문자·소스별 후보, 역참조 및 미해결 분류를 재실행하고 INT-05를 갱신. 엔진 계산 INT-06~12는 이후 격리 환경에서 별도로 진행. 본 감사는 v0.3을 보완하며 기존 문서의 당시 관측 수치는 역사 기록으로 유지한다.
