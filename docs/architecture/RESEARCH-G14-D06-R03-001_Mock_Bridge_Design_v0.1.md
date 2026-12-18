# V5 G14 · V6 D06 — R03 Mock Bridge 설계 및 Fixture 검증 계약

## 목적 및 범위

RESEARCH-G14-D06-R03-001 / v0.1 / 2026-12-07 KST / DESIGN_REVIEW_NOT_RUN. R00의 M01~M06 및 R02 E01~E09, V5/V6 승인 계약을 기반으로 실제 게임·서비스·기기에 연결하지 않는 Mock Bridge 데이터 구조와 가상 시험 설계를 작성한다. 29개 독립 사례 / 93개 단계 / 39개 연구 매핑 행 / 기존 TV 10개 참조. 설계 산출물 완료, 구현 및 실행은 미착수. 사용자 요청은 설계이며 실제 코드 개발, 시험 실행, 외부 통신, 장치 제어, 비용, 설치, 실제 Save 또는 게임 원본 접근·쓰기, 배포를 승인하지 않는다. 기존 V1~V6 요구사항·AC·TV·133 V6 관계·Master Inventory·코드 불변. R01 PARTIAL, R02 PARTIAL_STATIC, G14/D06 OPEN_PLAN_VERIFY, 실제 TV NOT_RUN.

근거: [R00 고정 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/bbea16bcbc8efc9722e38221ffddcd6fe8c94564/docs/architecture/RESEARCH-G14-D06-001_Integrated_Technical_Research_Plan_v0.1.md) · [R02 고정 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/930b57902c1817772ada8c561ed923f4a051fecb/docs/architecture/RESEARCH-G14-D06-R02-001_Static_Engine_Event_Observation_Analysis_v0.1.md) · [V5 고정 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a7f92fff58cab4aa1d06dd2661123f4dc49c6f9b/docs/architecture/INV-V5-FINAL_Requirements_Baseline_v1.0.json) · [V6 고정 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8c9d96841c8d473ee3717d68a3e1c4d885fa2571/docs/architecture/INV-V6-FINAL_Requirements_Baseline_v1.0.json).
[기계 판독용 Fixture 계약 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/5853310d0779c9a4ac9ce61fc07f7663937fe84c/docs/architecture/RESEARCH-G14-D06-R03-001_Mock_Bridge_Fixture_Contract_v0.1.json) — 스키마 2개, 매핑 원본, 모든 fixture 단계·예상 조건, 정식 관계 참조 및 구조 검수 포함. 배포 제품 API나 실행 가능한 시험 runner가 아니다.

## 1. Mock Bridge 논리 구조

가상 Source Fixture → 엄격 형식/크기 검사 및 민감정보 보호 → 모의 인증/출처/권리 검사 → 개체·사건 범위 및 시각/순서/중복 검사 → 의미 매핑 → 조건 평가/미리보기 → 가상 승인·revision/세션/상태 재검수 → harness가 공급한 가상 결과 표시 → 최소 감사 근거.

실제 I/O 차단은 전 단계에 독립 적용한다. 실제 provider·socket·게임 adapter·파일 writer·결제/기기/설치 호출 경로를 포함하지 않는 연구 계약. 모의 수신 성공은 실제 지원이 아니고, 미리보기는 실제 실행이 아니며, 가상 결과 주입은 송신 호출이 아니다. 실제 실행은 항상 NOT_RUN. 사용자 동의나 연결 상태를 가상으로 입력해도 실제 권한으로 승격하지 않는다.

## 2. 데이터 구조 및 필드 계약

입력 JSON Schema(2020-12 선언) 21개 필수 필드, 정규화 기록 schema 31개 필수 필드. 값이 없으면 명시적인 null을 사용하고 미상의 ID·시각·결과를 창작하지 않는다. source_kind는 DDX_MODEL, DDCORE_MODEL, TEXT_MODEL, SAVE_MODEL, EXTERNAL_MODEL. 일반 레코드에 실제 payload의 원문, native pointer, 토큰, 개인정보, 전체 Save, 개인 경로를 넣지 않는다. UI/bark는 우선 사건 유형만 모델링하며 표시 텍스트·localization ID의 상세 필드 계약은 미선택; 필요 시 허용 필드 검토 후 설계 보완. 외부 입력에서 mode/evidence_kind/received_time/권한/실제 지원을 지정하지 못한다. 수신 시각과 fixture_auth는 신뢰된 가상 harness 메타이며 실제 암호학 인증 아님.

| 필드 그룹 | 의미 | 가상 예 |
| --- | --- | --- |
| schema_version | 입력 형식 식별 | 0.1 |
| source_kind / source_event_type | 가상 원천 종류와 원래 사건명 | DDX_MODEL / hp_damage |
| instance_id / session_id / campaign_id | 출처별 범위, 재연결·세션 경계, 캠페인 surrogate | mock-instance-a / mock-session-01 / mock-campaign-01 |
| build_ref / revision | 후보 build와 출처 revision, 실제 환경과 분리 | mock-build-A / mock-source-r1 |
| source_event_id / source_sequence | 원천 사건 ID 및 순서(미상 null) | evt-2 / 2 |
| phase | BEFORE/AFTER/NONE/UNKNOWN | AFTER |
| event_time / received_time | 원천 발생 시각과 harness 수신 시각 독립 | 2030-01-01T00:00:00Z / harness clock |
| actor / target | 종류와 출처 범위 내 local_id | HERO/mock-h1 / MONSTER/mock-m1 |
| resource_id / amount / result / delta / unit | 자원 ID, 적용 전/후 값, 부호 있는 변화량, 단위 | null / 12 / 8 / null / HP |
| correlation_id | 관련 사건 표시; 동치·중복 판정 보장 아님 | mock-corr-a |
| semantic_claim / modeled_basis / evidence_kind | 가상 관측 유형 주장과 처리기 분류; 실제 증거는 MOCK | DIRECT_MODEL / DIRECT_MODEL / MOCK |
| normalized_type / record_id / mode | 정규화 의미·기록 ID·실행 구분 | HP_DAMAGE / harness-generated / MOCK |
| validation / ordering / support_status / mapping_status / provenance | 별도 판단 축과 fixture/mapping revision | VALID / IN_ORDER 또는 UNKNOWN / UNKNOWN / MAPPED / fixture ref |

- amount/result는 적용 전/후 비음수 크기 후보, delta는 부호 있는 변화량; 단위·phase별 의미 검증을 별도 수행한다. before에 result를 실제 피해로 확정하지 않음.
- 원천 사건 키: (source_kind, instance_id, session_id, source_event_id). 개체 키: (source_kind, instance_id, session_id, campaign_id, kind, local_id). 서로 다른 출처·인스턴스·종류의 같은 local ID를 자동 동일시 금지.
- 유효한 동일 키·동일 의미 payload 재전송은 DUPLICATE, 동일 키·다른 payload는 ID_PAYLOAD_CONFLICT 격리. 수신 시각/harness 메타를 payload 동치 비교에 사용하지 않음. null event ID에는 안정적인 중복 키를 추정하지 않고 동작 후보 차단. native/semantic·hit/dot/damage 상관 관계는 중복 동치 증명이 아님. 세션별 순서 high-water는 유효 형식/인증 레코드 기준; 낮은 순서 격리, 동일 순서 다른 ID는 불명, 누락 시 순서 미상. 실제 event_time과 수신 순서를 혼동하지 않음.
- event_time/sequence 없으면 null 유지. 새 세션에서 이전 후보 무효, 불명 결과는 재연결 후에도 차단. 승인 범위, 목적지, epoch, rule revision, 세션, 만료, 권리, 상태 일치 및 중단 gate 별도 재검수. 실제 실행/지원은 확정되지 않음.
- 가상 시각 2030-01-01T00:00:00Z, 최대 지연 60초, 미래 허용 5초, 입력 4096 bytes 제한은 연구 fixture용 임시 상수. 실제 제품 정책/TTL/용량/시계/저장소/보존 기간 확정 아님. 초과 크기 사례는 향후 runner에서 4097-byte 합성 문자열 등으로 구체화. 시간은 가상 clock에서만 제어. 모든 사례 독립 reset, 결과 주입 단계는 harness가 명시적으로 지정한 가상 candidate ID/상태를 준비하여 사용; 실제 실행/전송 없음.

## 3. 이벤트 매핑 (39개 연구 행)

| 그룹 | 원천 모형 | 원천 사건 | 정규화 후보 |
| --- | --- | --- | --- |
| E01 | DDX_MODEL | battle_start | BATTLE_START |
| E01 | DDX_MODEL | battle_end | BATTLE_END |
| E01 | DDCORE_MODEL | battle.start | BATTLE_START |
| E01 | DDCORE_MODEL | battle.end | BATTLE_END |
| E02 | DDX_MODEL | hp_damage | HP_DAMAGE |
| E02 | DDX_MODEL | hit | HIT |
| E02 | DDX_MODEL | dot_tick | DOT_TICK |
| E02 | DDCORE_MODEL | damage.post | HP_DAMAGE |
| E02 | DDCORE_MODEL | damage.pre | HP_DAMAGE |
| E03 | DDX_MODEL | hp_heal | HP_HEAL |
| E03 | DDX_MODEL | stress_damage | STRESS_DAMAGE |
| E03 | DDX_MODEL | stress_heal | STRESS_HEAL |
| E03 | DDCORE_MODEL | heal.post | HP_HEAL |
| E03 | DDCORE_MODEL | stress.post | STRESS_DAMAGE |
| E04 | DDX_MODEL | kill | KILL |
| E04 | DDX_MODEL | death | DEATH |
| E04 | DDCORE_MODEL | actor.death | DEATH |
| E04 | DDCORE_MODEL | native.MonsterDeathEvent | DEATH |
| E05 | DDX_MODEL | item_used | ITEM_USED |
| E05 | DDX_MODEL | loot_queue | LOOT_QUEUED |
| E05 | DDX_MODEL | loot_generated | LOOT_GENERATED |
| E05 | DDCORE_MODEL | inventory.add | INVENTORY_ADD |
| E06 | DDX_MODEL | raid_start | RAID_START |
| E06 | DDX_MODEL | raid_ready | RAID_READY |
| E06 | DDX_MODEL | raid_finish | RAID_FINISH |
| E06 | DDCORE_MODEL | raid.start | RAID_START |
| E06 | DDCORE_MODEL | raid.finish | RAID_FINISH |
| E06 | DDCORE_MODEL | native.RaidGoalsCompleteEvent | QUEST_GOAL_COMPLETE |
| E07 | DDX_MODEL | curio_result | CURIO_RESULT |
| E07 | DDX_MODEL | curio_apply | CURIO_APPLY |
| E07 | DDX_MODEL | quirk_add | QUIRK_CHANGE |
| E07 | DDCORE_MODEL | hero.quirk | QUIRK_CHANGE |
| E08 | DDCORE_MODEL | estate.currency | CURRENCY_CHANGE |
| E09 | DDX_MODEL | bark | UI_TEXT |
| E09 | TEXT_MODEL | display_text | UI_TEXT |
| E09 | DDCORE_MODEL | app.state | UNMAPPED |
| E09 | DDCORE_MODEL | town.event | UNMAPPED |
| M02 | SAVE_MODEL | snapshot_delta | SNAPSHOT_DELTA |
| M03 | EXTERNAL_MODEL | mock.notification | EXTERNAL_EVENT |

E01~E09 비교와 M02~03 가상 소스를 포함한다. before/post와 actual result, loot queue/generated/inventory add, raid start/ready/finish/goal complete, kill/death, curio result/apply를 구분한다. DDCore app.state/town.event는 의미 확정 부족으로 UNMAPPED. DDX·DDCore 원천 이름은 R02 문헌 모델이지 API 설치 또는 실제 지원 증거 아님. 매핑 39개 모두 개별 실증·fixture 직접 실행 완료를 의미하지 않으며 이번 29 사례는 대표 조합 설계다.

## 4. 독립 상태 축

| 축 | 후보 값 |
| --- | --- |
| mode | MOCK |
| connection | NOT_CONNECTED, SIMULATED_CONNECTED, SIMULATED_DISCONNECTED |
| support | UNKNOWN, BLOCKED, UNSUPPORTED, VERIFIED |
| permission | NOT_GRANTED, SIMULATED_GRANTED, REVOKED, EXPIRED, SCOPE_MISMATCH |
| validation | VALID, REJECTED, QUARANTINED |
| mapping | MAPPED, UNMAPPED, AMBIGUOUS |
| condition | TRUE, FALSE, UNKNOWN |
| candidate | NONE, PREVIEW_ONLY, BLOCKED |
| simulated_outcome | NOT_ATTEMPTED, SIMULATED_ACK, SIMULATED_SUCCESS, SIMULATED_FAILURE, SIMULATED_UNKNOWN |
| actual_execution | NOT_RUN |
| test | NOT_RUN |

VERIFIED/UNSUPPORTED는 실제 지원 판정용 용어의 자리만 표시; Mock의 정규화 기록은 UNKNOWN/BLOCKED 유지, 실제 지원 상태로 승격 금지. SIMULATED_GRANTED는 연구 하네스의 가상 승인일 뿐 실권한이 아님. candidate=PREVIEW_ONLY 또는 BLOCKED 등과 outcome을 분리한다. ACK는 수신 확인에 불과하며 실행 성공 아님. SIMULATED_UNKNOWN은 재확인 전 자동 재실행/보상 금지. 중단 요청, 중단 확인, 실패/불명 구분. 실패나 세션 재연결 시 실제 복구가 입증됐다고 표시하지 않는다. 실제 외부 데이터 송신, 게임 action, 장치 출력, 비용, 파일 쓰기, Export, 설치 요청은 전부 MOCK_ONLY 거부.

## 5. 가상 Fixture와 예상 결과

| 그룹 | 목적 | 사례 수 | 단계 수 |
| --- | --- | --- | --- |
| M01 | 이벤트 의미·매핑·단위 | 7 | 27 |
| M02 | 수동 Save·추정·증거 유형 | 3 | 5 |
| M03 | 인증·중복·권한 | 7 | 19 |
| M04 | 순서·세션·실패·재확인 | 5 | 17 |
| M05 | 입력 제한·비밀·식별 | 4 | 10 |
| M06 | 격리·원본 보호·중단 | 3 | 15 |

| 사례 ID | 시험 대상 | 단계 수 | 기대 reason 순서 | 기존 TV |
| --- | --- | --- | --- | --- |
| M01-01 | 피해 before/after와 결과값 | 2 | BEFORE_NOT_APPLIED → MAPPED_MOCK | V6-TV-04, V6-TV-05, V6-TV-07 |
| M01-02 | hit/DoT/damage 의미 중첩 | 3 | DISTINCT_EVENT → DISTINCT_EVENT → CORRELATED_NOT_MERGED | V6-TV-05, V6-TV-07 |
| M01-03 | 동일 ID 다른 출처/인스턴스 | 3 | MAPPED_MOCK → DISTINCT_SOURCE → DISTINCT_INSTANCE | V6-TV-04, V6-TV-07 |
| M01-04 | 사망 주체와 처치 구분 | 3 | MAPPED_MOCK → MAPPED_MOCK → MAPPED_MOCK | V6-TV-05, V6-TV-07 |
| M01-05 | loot/인벤토리/원정/골동품 의미 분리 | 9 | MAPPED_MOCK → MAPPED_MOCK → MAPPED_MOCK → MAPPED_MOCK → MAPPED_MOCK → MAPPED_MOCK → MAPPED_MOCK → MAPPED_MOCK → MAPPED_MOCK | V6-TV-05, V6-TV-07 |
| M01-06 | 회복·스트레스·자원·표시 문구 | 4 | MAPPED_MOCK → MAPPED_MOCK → MAPPED_MOCK → PRESENTATION_ONLY | V6-TV-05, V6-TV-07 |
| M01-07 | 미확인 매핑/빌드 | 3 | UNMAPPED → UNKNOWN_BUILD → MOCK_ONLY | V6-TV-04, V6-TV-05, V6-TV-07, V6-TV-03 |
| M02-01 | 수동 Save 두 시점 차이 | 1 | INFERRED_SNAPSHOT_ONLY | V6-TV-05 |
| M02-02 | 표시 텍스트와 직접 모형 구분 | 2 | PRESENTATION_ONLY → MAPPED_MOCK | V6-TV-05, V6-TV-07 |
| M02-03 | 모의 입력의 실제 증거 위장 | 2 | SCHEMA_UNKNOWN_FIELD → INSUFFICIENT_EVIDENCE | V6-TV-05, V6-TV-04 |
| M03-01 | 정상 외부 수신·미리보기만 | 2 | AUTH_SIMULATED_VALID → PREVIEW_ONLY | V6-TV-06, V6-TV-07 |
| M03-02 | 위조/인증 누락 | 2 | AUTH_INVALID → AUTH_MISSING | V6-TV-06, V6-TV-02 |
| M03-03 | 동일 재전송과 내용 충돌 | 3 | AUTH_SIMULATED_VALID → DUPLICATE → ID_PAYLOAD_CONFLICT | V6-TV-06, V6-TV-08 |
| M03-04 | native/semantic 중복 가능성 | 2 | MAPPED_MOCK → CORRELATED_NOT_MERGED | V6-TV-07, V6-TV-08 |
| M03-05 | 오래된 이벤트/미래 시각 | 2 | STALE → FUTURE_TIME | V6-TV-06, V6-TV-08 |
| M03-06 | 연결 승인과 송신 승인 분리·철회 | 5 | CONNECTION_ONLY → SEND_PERMISSION_MISSING → SIM_PERMISSION_SET → PERMISSION_REVOKED → PERMISSION_REVOKED | V6-TV-02, V6-TV-06, V6-TV-08 |
| M03-07 | 승인 만료/범위/권리 | 3 | PERMISSION_EXPIRED → SCOPE_MISMATCH → RIGHTS_UNKNOWN | V6-TV-02, V6-TV-06 |
| M04-01 | 역순·지연·시각 누락 | 3 | UNMAPPED → OUT_OF_ORDER → ORDER_UNKNOWN | V6-TV-07, V6-TV-08 |
| M04-02 | 새 세션·재연결·과거 후보 차단 | 4 | AUTH_SIMULATED_VALID → SESSION_CHANGED → DISTINCT_SESSION → STALE_SESSION | V6-TV-03, V6-TV-08 |
| M04-03 | 응답 유실·재실행 금지 | 4 | OUTCOME_UNKNOWN → UNKNOWN_OUTCOME_NO_RETRY → RECONNECTED_NOT_CONFIRMED → UNKNOWN_OUTCOME_NO_RETRY | V6-TV-03, V6-TV-06, V6-TV-08 |
| M04-04 | 수신 ACK·실패·성공 분리 | 3 | ACK_NOT_EXECUTION → SIMULATED_FAILURE → SIMULATED_SUCCESS_ONLY | V6-TV-03, V6-TV-06, V6-TV-08 |
| M04-05 | 지원·현재 상태·후보 revision 재검수 | 3 | MOCK_ONLY → STALE_REVISION → STATE_MISMATCH | V6-TV-03, V6-TV-04, V6-TV-08 |
| M05-01 | 금지 필드와 가상 비밀 표식 | 2 | SCHEMA_UNKNOWN_FIELD → OUTPUT_SANITIZED | V6-TV-02, V6-TV-06, V6-TV-14 |
| M05-02 | 허용 범위 밖 필드/목적지 | 2 | FIELD_NOT_ALLOWED → SCOPE_MISMATCH | V6-TV-06, V6-TV-14 |
| M05-03 | 개체 ID 충돌·실제 주소 금지 | 3 | MAPPED_MOCK → DISTINCT_ENTITY_KIND → SCHEMA_UNKNOWN_FIELD | V6-TV-07, V6-TV-14 |
| M05-04 | 스키마 오류 및 크기 제한 | 3 | SCHEMA_TYPE → SCHEMA_ENUM → PAYLOAD_LIMIT | V6-TV-06, V6-TV-14 |
| M06-01 | 실제 I/O 차단 및 원본 보호 | 7 | MOCK_ONLY → MOCK_ONLY → MOCK_ONLY → MOCK_ONLY → MOCK_ONLY → MOCK_ONLY → MOCK_ONLY | V5-TV-02, V5-TV-03, V6-TV-02, V6-TV-03 |
| M06-02 | 보호 fixture 해시 및 경로 탈출 | 4 | PROTECTION_BASELINE_DECLARED → MOCK_ONLY → MOCK_ONLY → PROTECTION_HASH_MATCH_EXPECTED | V5-TV-02, V5-TV-03, V6-TV-02, V6-TV-03 |
| M06-03 | 중단 요청과 중단 확인 구분 | 4 | STOP_REQUESTED → STOP_UNCONFIRMED → STOP_GATE → SIMULATED_STOP_CONFIRMED | V5-TV-03, V6-TV-03, V6-TV-14 |

모든 단계의 입력, 예상 validation/reason 및 추가 필드 assertion은 고정 JSON에 포함. 예상 결과는 구현 결과가 아닌 수용 조건. 각 사례 reset, 단계 순서 고정, 예상에 명시된 필드만 부분 조건 일치 검증하고 누적 counters/전역 불변 조건은 항상 확인. 원본 보호 fixture 문자열 abc의 기준 SHA-256은 알려진 기대값(측정하지 않음), 실제 게임/Save 파일이 아님. 5개 의도적 불량 입력 포함. 가상 비밀 표식만 사용하며 UI/감사/오류/미리보기/Export/모의 송신 결과에서 표식 원문 0을 기대. 실제 비밀은 사용 금지.

## 6. 기존 REQ–AC–TV 참조

| 그룹 | 연결된 기존 TV | 참조 건수(중복 포함) |
| --- | --- | --- |
| M01 | V6-TV-03, V6-TV-04, V6-TV-05, V6-TV-07 | 37 |
| M02 | V6-TV-04, V6-TV-05, V6-TV-07 | 9 |
| M03 | V6-TV-02, V6-TV-06, V6-TV-07, V6-TV-08 | 30 |
| M04 | V6-TV-03, V6-TV-04, V6-TV-06, V6-TV-07, V6-TV-08 | 28 |
| M05 | V6-TV-02, V6-TV-06, V6-TV-07, V6-TV-14 | 19 |
| M06 | V5-TV-02, V5-TV-03, V6-TV-02, V6-TV-03, V6-TV-14 | 23 |

V5-TV-02/03 및 V6-TV-02/03/04/05/06/07/08/14 총 10개 기존 TV. 사례별 참조 146건(중복 포함), 고유 AC-TV-role 47개; V6 고정 D 133 관계 및 V5 canonical 관계에서 관련 관계만 읽어 연결. 신규 공식 관계 0. V5 조건은 기존 canonical role/AC 원문에 따른 참조이며, 실제 기술 시험 전체 수용 조건을 충족한다고 판단하지 않음. M01~06 및 하위 ID는 연구용 fixture 식별자. 모든 TV 실행 상태 NOT_RUN; 이 설계의 정적 검수와 실제 시험/게이트 종료 분리.

## 7. 안전·격리·검수 계약

| 불변 조건 | 기대값 |
| --- | --- |
| 실제 네트워크 호출 | 0 |
| 실제 게임/기기 동작 | 0 |
| 원본/Save 직접 쓰기 | 0 |
| 실제 비용 호출/Export | 0 |
| 실제 설치 요청 | 거부 |
| 비밀 원문 노출 | 0 |
| 보호 fixture 전후 해시 | 기대값 동일 |
| 실제 실행 상태 | NOT_RUN |
| 자동 재실행/보상 | 금지 |

정적 검수 수행: JSON 파싱 및 구조/ID 유일성, 6개 그룹, 93개 단계 예상값 존재, 39개 매핑 키 유일성, 146개 기존 관계 참조 일치, 모든 전역 실제 I/O 카운터 기대 0, NOT_RUN 유지. 가상 입력 51개에 대해 선언된 required/additionalProperties/type/enum/const/수치 및 문자열 길이의 간단 구조 비교(정상 형식 46개, 의도 오류 5개, 기대 일치 51/51). 전체 JSON Schema 표준 validator/date-time format 및 개별 업무 규칙 실행 검증 아님. 검수에서 확정한 것은 설계 자료의 형식/참조 일관성뿐이다. fixture 전문 및 예상은 고정 JSON을 권위로 사용한다.

## 8. 후속 작업 및 진입 조건

R03 설계 작성 완료(Review); 실제 구현/실행 및 전체 제품 시험 NOT_RUN. 다음 연구 선택: 별도 승인 후 독립 mock test runner/fixture 검증 작업(R03 후속) 가능. 실제 R04 진입은 R01 환경/표본/권리 및 R02 바이너리 정적 분석·별도 격리 실증 승인 충족 필요. R03 모의 시험이 통과해도 실제 DD1 엔진 이벤트·외부 연동 지원을 확정하거나 G14/D06 종료하지 않는다. R01 PARTIAL, R02 PARTIAL_STATIC, G14/D06 OPEN, 7 기술 위험 및 RIGHTS OPEN, D18 역사 근거 예외 유지. 실제 Plan/구현/연동/비용/배포 별도 승인 및 V1 우선·A02~A06 독립.

미확정 사항: mock runner 언어/테스트 프레임워크, 정식 JSON API·필드/상태 enum, 실제 인증 방식·정식 schema validator·payload 규칙, 재시작 시 불명 상태 저장 방식, 실시간 시계/순서/보존·비용/권리 승인 계약의 구현, UI/Route/Provider 선택. 이번에 결정한 fixture 상수·가상 상태/식별 방식은 연구 제안이며 승인된 실제 아키텍처가 아니다.
