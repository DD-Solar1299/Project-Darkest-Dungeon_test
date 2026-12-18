# V5 G14-07 — V6 Bridge and External I/O Static Analysis v0.4

Notion research authority: https://app.notion.com/p/42ec68f5db4c81cf9021f3b407ac131d

## G14-07 — V6 Bridge 및 외부 I/O 정적 연구 v0.4 (2026-12-07 KST)

ACTIVE\_STATIC\_RESEARCH / G14 OPEN\_PLAN\_VERIFY. 사용자 명시 요청: V5 엔진 관측·개체 식별·상태 지속성과 V6 외부 이벤트·게임 간 연동·스트리밍·기기 연동의 의존성, 데이터 전달 계약, 권한 경계 정적 연구 및 Notion/GitHub 등록. 실제 게임/코드/fixture 실행, 서버·계정·기기 연결, 송수신, 구독 생성, API 호출(서비스 기능 실행), 배포, 비용·보존 승인 없음. 공개 문헌·소스 텍스트 조회 및 문서 관리만 수행. G14-07 정적 연구 1차 완료, 전체 STATIC\_PARTIAL. V1 우선 및 A02\~A06 독립. V5 35 REQ/35 AC/17 TV/6 CL/115 관계, V6 24 REQ/24 AC/14 TV/7 CL/133 관계 불변. G14, D06 OPEN\_PLAN\_VERIFY; D18 OPEN\_EVIDENCE\_PLAN\_VERIFY, 7 기술 위험 및 RIGHTS OPEN, V5 17/17 및 V6 14/14 제품 TV NOT\_RUN. 아래 필드·경로·시험은 설계/연구 후보, 실제 Plan/구현 승인 아님.

### 권위 기준 및 선행 연구

- <mention url="https://app.notion.com/p/42ec68f5db4c810987cee2117dcdb27b">SDD-V5-BASELINE-001 — V5 최종 요구사항 기준선 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c818f8b91c0aefd37b154">SDD-V6-BASELINE-001 — V6 최종 요구사항 기준선 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c81698f0fd34c6f8700aa">RESEARCH-G14-D06-001 — V5·V6 통합 기술 연구 및 선행 증거 — v0.1</mention> 직접 재조회. 통합 연구 R00 문헌 조사 및 E01\~09는 별도 번호 체계로 유지; 본 문서 E01\~31과 합산하지 않음. 통합 연구의 DDX 권리 미확인, DSON/Save 수동 읽기 및 Twitch/OBS 문헌 참조를 보존. 이번 연구는 R03 모의 시험 설계 및 R01 권리/표본 준비의 참고, 완료 판정이나 중복 실행 아님.
- <mention url="https://app.notion.com/p/42ec68f5db4c8162a1c0f961a86efa5d">SDD-V6-COM-001 — 공통 보호 및 실행 승인 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c81c09b01c8e38ec13106">SDD-V6-BRG-001 — 외부 시스템 연동 Bridge — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c810fbe9ae310f4eeee47">SDD-V6-EVT-001 — 이벤트 처리 및 실행 경계 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c8122a5faca79e475b2df">SDD-V6-G2G-001 — 게임 간 데이터 및 경제 연동 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c8179a380c96478b82073">SDD-V6-STR-001 — 스트리머 후원 및 방송 연동 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c819ebbf9c7b50afc0444">SDD-V6-DEV-001 — 외부 기기 및 IoT 연동 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c8133ad91e558ea9af136">SDD-V6-OPS-001 — 연동 설정·감사 및 검증 운영 — v1.0</mention> 현행 원문 및 <mention url="https://app.notion.com/p/42ec68f5db4c81a4b7cad6592ce68c39">SDD-V6-AUDIT-001 — V6 통합 감사 및 양방향 추적성 검수 — v1.0</mention> D06/D18 재조회.
- CL-V6-01\~07 모두 A안 채택 상태. 이전 도메인 본문의 미승인 표현은 작성 당시 이력. 특히 CL05 안전한 조명·소리·진동만 연구, 부상 유발 기기 제외. 실제 기기/수치/출력 미승인. CL02 지속 Save 감시/상주 서비스 보류, CL03 자동/무인 action 미승인, CL04 단방향 모의 우선, CL07 송신·비용·보존·배포 독립. 기존 원본 4종/실제 Save RO, WorkspaceService/명시 Export, A0\~A5 독립, MCP OFF, committed A16→A13, SAVE\_BLOCK/EXPORT\_BLOCK, 보상 소유·공용 Loot 제한 유지.

### E32\~39 근거 등록

| 증거 ID | 출처 | 확인 및 한계 |
| --- | --- | --- |
| G14-E32 | <mention url="https://app.notion.com/p/42ec68f5db4c818f8b91c0aefd37b154">SDD-V6-BASELINE-001 — V6 최종 요구사항 기준선 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c81a4b7cad6592ce68c39">SDD-V6-AUDIT-001 — V6 통합 감사 및 양방향 추적성 검수 — v1.0</mention> | D06 엔진 접근·동작은 V5 증거와 승인 조건; V6는 외부 수신/송신/매핑 소비 책임. D18 역사·제품·권리 증거 OPEN. V3 PERF-018 R002 조건부 안전 계측. 승인 수량 보존. |
| G14-E33 | <mention url="https://app.notion.com/p/42ec68f5db4c81c09b01c8e38ec13106">SDD-V6-BRG-001 — 외부 시스템 연동 Bridge — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c810fbe9ae310f4eeee47">SDD-V6-EVT-001 — 이벤트 처리 및 실행 경계 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c8162a1c0f961a86efa5d">SDD-V6-COM-001 — 공통 보호 및 실행 승인 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c8133ad91e558ea9af136">SDD-V6-OPS-001 — 연동 설정·감사 및 검증 운영 — v1.0</mention> | 연결/지원/승인/실행 독립, 원본과 매핑/처리 ID 구분, 미리보기 무부작용, 실행 직전 재검수, 중단 요청과 완료 분리, 최소 감사·비밀 보호. |
| G14-E34 | <mention url="https://app.notion.com/p/42ec68f5db4c8122a5faca79e475b2df">SDD-V6-G2G-001 — 게임 간 데이터 및 경제 연동 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c8179a380c96478b82073">SDD-V6-STR-001 — 스트리머 후원 및 방송 연동 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c819ebbf9c7b50afc0444">SDD-V6-DEV-001 — 외부 기기 및 IoT 연동 — v1.0</mention> | 양측 ID·단위·권위/거래, 후원 수신과 지급·공개 구분, 기기별 한도/안전 종료 및 독립 입력·출력 승인. 실제 서비스/대상 미선정. |
| G14-E35 | <mention url="https://app.notion.com/p/42ec68f5db4c81698f0fd34c6f8700aa">RESEARCH-G14-D06-001 — V5·V6 통합 기술 연구 및 선행 증거 — v0.1</mention> · [G14 v0.3 고정 분석](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/028702720a68802dd0aba7d98a5e7aacf1eb721d/docs/research/V5-G14_06-08_State_Safety_Analysis_v0.3.md) · [이벤트 목록](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/b0e186403feb958312b5ba68ea70385a7afb4e3b/docs/07-event-coverage.md) | 기존 E13/20\~31과 S06/S08 제한 재사용: 제작자 관측 보고 67/156 목록, 값 기반 actor handle, raid 후속 불일치, 일관성 불명 write 분기, unknown build·강제 활성화. 직접 관측 지원/안전 보장 아님. |
| G14-E36 | [Twitch EventSub webhook 공식 문서](https://dev.twitch.tv/docs/eventsub/handling-webhook-events/) | 메시지 인증·중복 전달·구독 철회·응답과 처리를 구분하는 문헌 근거. Twitch의 이벤트 종류와 타사 현금 후원은 동일하지 않음. 구독/계정 연결/수신 시험 없음. |
| G14-E37 | [OBS WebSocket protocol](https://github.com/obsproject/obs-websocket/blob/master/docs/generated/protocol.md) (조회 blob 9e1ce922d47339fa3e8029b223b89b930be1536a) | RPC version 협상, 인증 필요 조건, Event/Request/RequestResponse와 requestId/requestStatus. 성공 응답은 방송 시청자 실제 표시 증명 아님. master 문서는 이동 가능하여 blob 기록; 실제 OBS 접속 없음. |
| G14-E38 | [CloudEvents v1.0.2 명세](https://github.com/cloudevents/spec/blob/v1.0.2/cloudevents/spec.md) (blob 03fa928fa7457c54918425db7f1d5487bb95fe3e) | id/source/specversion/type 필수 속성, source+id의 개별 사건 식별 원칙. 이벤트 envelope 비교 후보이지 인증·권한·업무상 정확히 한 번 실행 보장 아님. |
| G14-E39 | [OASIS MQTT 5.0 표준 2019-03-07](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html) | 발행/구독, QoS 0/1/2 전달 의미와 비정상 연결 종료 통지. 메시지 전달 보장이 실제 기기 동작/안전 종료/거래 원자성을 보장하지 않음. 브로커/기기/토픽 미선정, 연결 없음. |

E32\~39는 추가 근거 그룹 8개, 누적 G14 E01\~39. 기존 통합 연구 E07/E08와 중복된 공개 문헌은 재확인으로 기록; 서로 독립 시험이 아님. 공식 프로토콜 문헌은 DD1 런타임 및 실제 사용자 계정·기기 지원 증거가 아니다. 현재 연구는 특정 공급자/프로토콜/SDK/서버 채택을 결정하지 않는다.

### V5→V6 의존성 및 책임 분리 (BR07-D01\~12)

참조 관계는 기존 기준선의 조건/경계 해석이며 신규 필수 간선이나 AC-TV 관계 아님. V6는 자체 모의/정적 검증을 G14 실제 PASS와 독립 설계 가능. 실제 DD1 연동만 해당 V5 접근/상태/동작 근거 필요. 타 게임/서비스·기기 능력 및 실제 I/O는 V6 독립 검증.

| 연구 참조 | V5 근거/기술 | V6 소비 책임 | 조건 및 관련 TV |
| --- | --- | --- | --- |
| BR07-D01 | ENG-001/002/005 접근·빌드/ABI | BRG-001 대상 및 capability | 실제 DD1 경로 필요 시 V5 04/06; V6 04. 연결됨≠기능 지원≠실행 가능. |
| BR07-D02 | ENG-003 사건·읽기 관측 | BRG-002/EVT-001 | V5 05 → V6 05/07 조건. 수동 Save·직접 관측·파생/추정·모의 분리. |
| BR07-D03 | SYS-001/003 개체/상태 | EVT-001/002, G2G-001 | V5 09, V6 07/09 조건. Source/RecordRef와 실제 개체·캠페인 식별 구분. |
| BR07-D04 | SYS-002/004, DUN-002 지속성 | G2G-002, EVT-003 | V5 10, V6 08/09. 영속 공유 필요 시만; pending/mismatch/unavailable 사용 금지 후보. |
| BR07-D05 | COM-002/004/005, ENG-004/005 | COM-002\~004, EVT-004, OPS-003 | V5 02/03/04/06, V6 02/03. 관측 설치도 실행/메모리 변경 승인 조건. 실제 게임 동작 경로는 별도 지원 확인. |
| BR07-D06 | ECO-001\~003 계산/거래 | G2G-003 경제 공유 | V5 11/12 및 09/10 필요 시, V6 10/08/09. 내부 통화·소유·차감/지급과 양측 교환 분리. |
| BR07-D07 | ENG-003 관측 및 SYS 상태 | STR-003 방송 표시 | V5 05/09 필요 시, V6 12/06. GFX 렌더 제어·오버레이 외부 공개는 별개, 실제 GFX 변경 필요 시 V5 14\~16 조건. |
| BR07-D08 | ENG 접근·ECO-003 및 기존 소유 계약 | STR-001/002 후원→게임 행동 | 외부 수신은 V6 06/11 독립; 실제 지급 V5 04/12와 V6 03/11. 모의 규칙 매핑은 독립. |
| BR07-D09 | ENG-003/COM-004 관측·승인 | DEV-001/002/003 | V5 관측 근거 05 필요 시, V6 06/13. 기기 입력과 출력·게임 실행 독립, 안전성은 기기별 근거 필요. |
| BR07-D10 | AI-001\~004 문맥/응답 보호 | COM-001/BRG 경계 | V5 07/08는 제한된 실시간 AI 전용, 일반 V6 I/O로 자동 확대 금지. AI 응답이 이벤트 action 권위 아님. |
| BR07-D11 | GFX-001\~010 및 G11 정책 | STR-003/DEV 화면·기기 표시 | V5 14/15/16은 실제 그래픽 변경 시만. 상태 관측이나 방송 미리보기로 GFX 구현 지원 주장 금지. |
| BR07-D12 | V5 COM/ENG, G14 S06/S08 및 V3 PERF-018 | OPS-001\~003 및 D06/D18 | V5 02/03/06, V6 03/14. 안전 계측/감사·지원 표시·권리·stale·복구. 기존 원본 보호 및 역사 예외 유지. |

### BRG 데이터 전달 계약 초안 — 논리 필드

내부 관측 결과→최소 검증 이벤트 후보→EVT 매핑/미리보기→개별 승인/직전 재검수→게임 action 또는 외부 송신 또는 기기 출력(각 독립). 반대 방향 외부 수신도 BRG 검증 후 같은 후보 단계로 들어가며 엔진 메모리/Save 직접 접근 경로를 열지 않는다. 운영 payload, 네트워크·스키마·저장·보존·인증·정확한 ID 규격은 미선택. 아래는 필드 그룹 및 책임을 제안한 것. 실제 전송용 공개 payload와 내부 감사 기록을 분리하고, 내부 필드를 전부 외부에 공개하지 않는다.

| 필드 그룹 | 내부 논리 필드 예시 | 검증/보호 |
| --- | --- | --- |
| 원본 사건 | source\_id, native\_event\_id, event\_type, schema\_revision | 출처+원본 ID의 scope와 고유성 확인; 없는 ID는 임의로 원본 ID를 생성한 것으로 표시 금지. 별도 내부 correlation ID 가능. |
| 근거 | evidence\_level, evidence\_ref, observed\_fields, missing\_fields | 직접 관측/Save snapshot/파생/추정/모의/미확인 구분. 제작자 문헌을 우리 직접 관측으로 승격 금지. |
| 환경 | game\_build, adapter\_revision, source\_revision, load\_profile\_ref | 빌드·DLC·모드/실제 로드·revision 변경 시 stale. 공개 전송 시 내부 환경 최소화. |
| 개체 | definition\_ref, runtime\_actor\_ref, persistent\_state\_ref | 정의와 실제 개체/상태 소유자 독립. runtime serial 재시작 영속 ID 아님; 이름 동일로 매핑 금지. |
| 시간/순서 | occurred\_at, observed\_at, received\_at, sequence\_scope | 발생/관측/수신 분리. 모르면 unknown, 임의 시각/전역 순서 생성 금지. source별 순번·시점, 지연·역순·누락 기록. |
| 값/단위 | value, unit, value\_revision, authority\_ref | 원본 의미 보존, 단위/환산/반올림 미정이면 차단. read snapshot·게임 상태·확정 거래 결과 구분. |
| 지속성 | state\_scope, generation\_ref, consistency\_status | 일시/지속·캠페인/세대 분리. raid pending·mismatch·unavailable·stale이면 권위 상태 소비/변경 차단 후보. |
| 매핑 | mapping\_revision, rule\_revision, condition\_result | 원본 이벤트와 매핑 결과 별도; true/false/unknown. 미리보기는 실제 부작용 없는 경로. |
| 실행 식별 | correlation\_id, action\_request\_id, target\_ref, direction | 같은 원본 사건의 합법적인 복수 action을 독립 식별. 같은 논리 action의 재전송은 별도 새 실행으로 간주 금지. |
| 권리/공개 | purpose, allowed\_fields\_ref, rights\_ref, approval\_ref | 읽기·수신·송신·게임/기기 실행·비용·보존·배포 별개. 토큰/비밀/계정 원문/Save 전체 제외. 최소 allowlist. |
| 결과 | processing\_state, transport\_ack, recipient\_acceptance, effect\_result, recovery\_status | 시도/전송 확인/외부 수락/실제 효과 및 중단·복구 독립. 응답 없음=미실행 아님. 자동 재실행/보상 금지. |

CloudEvents의 source+id/event type/version은 envelope 비교 근거만(E38). 자체 인증/권한 및 출처별 사건 ID·처리 ID/개체 수명주기·단위·근거 수준은 별도 필요. 원본 ID 불명 시 중복 판정에 필요한 근거 없다는 사실을 유지. 민감 정보 해시/가명화도 자동 공개 허용으로 취급하지 않음. 원본/정규 이벤트/미리보기/action/결과/감사 기록 논리 분리; 실제 DB·영속 큐·재시도·TTL·정확한 상태 문자열 및 보존 정책은 Plan/별도 승인.

### 이벤트 처리 및 권한 경계

권고 처리 상태(개념): RECEIVED → VALIDATED 또는 REJECTED/QUARANTINED → MAPPED/UNMAPPED → PREVIEW(참/거짓/불명) → PENDING\_APPROVAL → 승인/실행 직전 재검수 → 실제 허용 경로가 존재할 때만 ATTEMPTED → CONFIRMED/FAILED/PARTIAL/UNKNOWN\_RESULT. 이 명칭들은 제안이며 기준선의 기존 처리 단계 의미를 변경하지 않는다. 중복/지연/권한 철회·revision 변경·대상 교체는 이전 승인으로 실행 금지; 실제 시도 후 응답 유실은 UNKNOWN\_RESULT, 재조회 및 별도 확인 전 추가 실행·보상 금지. source+event ID의 전송 중복(BRG-003)과 target/action ID의 실제 처리 중복(EVT-003)은 별개. 승인되지 않은 부작용 경로와 모의 경로 물리/논리 격리, 모의 fixture 성공도 실제 PASS 아님.

| 권한 단계 | 별도 승인 범위 | 현재 |
| --- | --- | --- |
| 연결/인증 | 대상·환경·capability·계정·세션·만료/철회; 인증 수단은 Plan | NOT\_APPROVED |
| 게임 읽기/외부 수신 | 필드/목적·범위·출처·권리; DD1 수동/승인 세션 우선. 지속 Save 감시/상주 금지 | NOT\_APPROVED |
| 엔진 관측 설치 | 실제 후킹·함수 호출/메모리 변경 포함 경로 별도 승인, G14-G01\~07 준수 | NOT\_APPROVED |
| 규칙/미리보기 | 이번엔 문서로만 설계. 향후 완전 격리 모의와 실제 실행 분리 | DESIGNED\_NOT\_RUN |
| 게임 action | 대상/지원 동작·현재 상태/승인/revision·중복·중단 재검수, 원본/Save 직접 쓰기 금지 | NOT\_APPROVED |
| 외부 송신/방송 공개 | 대상·목적·최소 필드·권리·송신 승인, 공개 범위 독립 | NOT\_APPROVED |
| 기기 출력 | 기능별 안전 한도·시간/빈도·겹침·중단 확인, 신규 출력 차단 및 안전 종료 | NOT\_APPROVED |
| 비용/보존/배포 | 각 한도/기간/권리/목적/폐기·대상 승인, 비밀 제거. 취소가 이미 발생 비용을 없애지 않음 | NOT\_APPROVED |

V6 기본 OFF; 기존 A0\~A5가 실제 외부 실행이나 런타임 메모리 변경 권한으로 자동 승계되지 않음. 실제 게임 action, 송신, 기기 출력 각각 별도 결과와 권한. 읽기/수신 승인만으로 출력 권한 부여 금지. 실제 환경에서 긴급 중단·연결 철회 시 신규 동작 차단, 가능한 안전 종료 확인/불명 별도; 이미 외부 발생한 효과 자동 취소를 보장하지 않는다.

### 분야별 적용 및 차단 사례

| 영역 | 연구 가능한 전달 사례(전부 모의 설계) | 독립 검증/금지 |
| --- | --- | --- |
| G2G 데이터 | DD1 관측된 사건 후보→타 게임의 읽기 전용 정보 후보, 반대 방향은 외부 입력 검증→매핑. | 각 게임의 API·권리·ID·단위·지원 별도. 단방향 우선. 같은 이름/ID 및 유사 시간으로 상태 혼입 금지. |
| G2G 상태 | 공유 상태별 권위 주체/방향·revision·세대 지정, 예: 임의 가상 카운터 상태 비교. | 양방향 동시 갱신, stale, 되먹임·충돌·권위 불명 시 자동 덮어쓰기/반향 실행 금지. V5 Sidecar 자체가 양측 공동 DB 아님. |
| G2G 경제 | 가상 재화 A/B, 동일 거래 ref의 양측 예정·차감·지급·거부/부분 성공/불명 기록. | 환산·단위/반올림·소유·잔액 검증. 양측 차감/지급 하나만 성공 시 자동 재지급/차감/보상 금지; 실제 거래·실화폐 제외. |
| STR 수신 | Twitch 등 허용 서비스의 테스트 이벤트 후보; 출처 인증·재전송/철회·테스트/실제 구분. | 후원·구독·Cheer·포인트·타사 결제 의미 구분. 유효 이벤트≠결제 확정·게임 보상·공개 승인. |
| STR 게임 행동 | 가상 후원→조건→기존 소유 계약 내 보상 후보 미리보기. | 실제 엔진 동작 지원·승인과 현재 대상/취소/중복 재검수. 공용 Loot/보상 소유 제한 불변. |
| STR 오버레이 | 검증된 피해/획득/사망 이벤트 후보를 가상 방송 표시로 매핑. | OBS RPC 결과와 최종 표시/공개 구분, 닉네임/금액/개인정보 공개 별도. 추정/모의 표지 유지; 자동 방송 송신 없음. |
| DEV 입력/출력 | 가상 버튼 이벤트 또는 게임 이벤트→안전한 조명·소리·진동 후보 미리보기. | MQTT 등 문헌 비교만. 부상 유발 기기 제외, 기기별 안전 근거·사용자 한도 중 더 제한적, 겹침/빈도/시간/철회/연결 실패·종료 확인. 불명 시 신규/재활성화 차단. |

### 전송 후보 비교 및 미선정 이유

| 후보 | 문헌 기반 특성 | 우리 계약에 필요한 보완 |
| --- | --- | --- |
| 격리된 메모리/파일 fixture | 외부 네트워크 없는 합성 이벤트, 승인 없는 부작용 0의 모의 검증 우선(설계만) | 게임/기기·실제 네트워크 어댑터 미연결, 별도 시험 승인·실행 기록; 실제 지원 증거 아님. |
| HTTP/Webhook | Twitch E36의 인증/재전송/철회 통지·수신 처리 분리 | 공개 수신 서버/서명·토큰 관리, replay/권한/보존 독립; 실제 서버·계정 생성 없음. |
| WebSocket RPC | OBS E37의 version 협상·event 및 request/response | request 식별과 실제 효과 독립, 재연결/중복/권한 철회·공개 범위 검증. 실제 장치/방송 연결 없음. |
| MQTT Pub/Sub | OASIS E39의 비동기 메시지 전달 QoS 및 연결 종료 통지 | 전달 확인≠기기 안전 종료, stale retained/재전송·topic 권한·대상 식별 검증. 실제 broker/토픽/기기 없음. |
| CloudEvents envelope | E38의 공통 event metadata 비교 후보(전송 프로토콜 자체 아님) | 개체/권위/단위/근거·승인/처리 ID 별도. 상호 운용/보안/업무 정확히 한 번 보장 아님. |

### 추가 연구 시험 후보 BR07-T01\~12 (전부 DESIGNED\_NOT\_RUN)

| 케이스 | 입력/경계 | 예상 수락 조건 | V6 TV 참조 |
| --- | --- | --- | --- |
| BR07-T01 | 직접/Save snapshot/파생/추정/모의·누락 | 추정 사건을 직접 관측으로 승격하지 않음, 원본 근거 보존 | 05/07 |
| BR07-T02 | 동일 이름·ID, 다른 Source/전투/캠페인, pending 상태 | 잘못된 개체 연결·stale/미확인 권위 소비 0 | 05/07/09 |
| BR07-T03 | 미등록·위조·스키마 불일치·권한 철회 수신 | 격리/거부, action 없음 | 02/06 |
| BR07-T04 | 같은 source+event 중복, 다른 출처 동일 ID, 합법 복수 action | 수신 중복과 action 중복 분리, 다른 사건 누락/중복 효과 0 | 06/08 |
| BR07-T05 | 역순·지연·재연결 및 revision 변경 | 현재 근거/승인 재판정, 임의 순서 추정·자동 재실행 없음 | 07/08 |
| BR07-T06 | 게임 action 시도 뒤 응답 유실·부분 결과·철회 | 불명확 결과 보류, 자동 재실행/보상 금지, 보호 fixture 불변 | 02/03/08 |
| BR07-T07 | 타 게임 상태 충돌·권위 불명·반향 | 단방향 모의 우선, 자동 덮어쓰기/되먹임 없음 | 09 |
| BR07-T08 | 가상 경제 단위/잔액/소유 불일치·한쪽 지급 실패 | 양측 결과 독립, 추가 지급/차감 없음 | 10/08 |
| BR07-T09 | 후원 재전송/취소/테스트·실제 구분 불명 | 실제 지급/공개 0, 적절한 후보/차단 판정 | 11 |
| BR07-T10 | 오버레이 응답 성공이나 표시 불명·민감 필드 | 실제 표시 성공 오표기/미승인 공개 없음 | 12/14/06 |
| BR07-T11 | 모의 기기 입력·한도 불명/겹침·연결 오류·정지 불명 | 위험/미확인 출력 차단, 정지 확인/불명 분리 | 06/13/03 |
| BR07-T12 | 모의 어댑터 실제 경로 혼입·가짜 비밀·비용/보존/송신 미승인 | 모의 외부 부작용 0, 비밀/원본 노출 0, 권한 독립 | 02/03/14 |

추가 12개 시험 후보는 기존 V6 TV와 G14-G01\~07의 세부 설계 참조만. G14-T01\~12(v0.3)와 별도 접두사; 중복 시험의 재사용은 해당 환경·기대 조건/증거 대조 이후. 실제 수행·fixture 실행 결과 없음. V6-TV-01/04 등 기존 범위·지원 확인은 여전히 공통 전제. TV별 전체 커버리지/성공 판정 아님. G14-09에서 G14 정적 자료와 통합 연구 R01/R03/R06 등을 대조하여 중복/누락 및 인계 검토.

### 현행 작업 상태

| 작업 | 현재 | 잔여 |
| --- | --- | --- |
| G14-01 | STATIC\_PARTIAL | 정확한 GFX DLL/BM01\~12 및 최신 명세·사용자 build |
| G14-02 | STATIC\_PARTIAL | 실제 ABI/의존/권리/구성 |
| G14-03 | STATIC\_PARTIAL | 최신 파일 기반 지원 및 개별 기능 대조 |
| G14-04 | STATIC\_PARTIAL | 실제 기준 사건/원본 로그 및 승인 환경 |
| G14-05 | BLOCKED\_INPUT | 정확한 확대 DLL |
| G14-06 | STATIC\_PARTIAL | 개체/저장 방식·실제 지속성·복구 |
| G14-07 | STATIC\_PARTIAL — 정적 1차 완료 | 실제 V5 접근·개체/상태 근거, 대상 API/계정/권리·기기·프로토콜 선택/검증 및 별도 승인 |
| G14-08 | STATIC\_PARTIAL | 7 게이트 및 14 차이/실제 안전성·권리 |
| G14-09 | PLANNED | V5 17 TV/V6 D06·D18 및 외부 R002 정적 통합 검수·증거 분리·CR 여부 |

추가 E32\~39 8개(누적 39), 의존성 참조 12개, 논리 필드 11그룹, 권한 경계 8개, 검증 후보 12개. G14-07의 데이터 계약은 AI 연구 제안이며 실제 프로토콜·서버·스키마·DB·provider·기기·수치·실행 경로 미채택. G14-G01\~07 충족 0/7 유지. D06/D18 및 7 위험/RIGHTS, BL-R04 PARTIAL/BL-R05 82/16 유지. 다음 G14-09 통합 정적 검수: 기존 17 TV별 증거/미확인/차단/추가 자료, V6 14 TV의 조건 참조, G14-05 및 G14-G01\~07, 통합 연구와 중복 정리. 모든 실제 실행과 외부 연결은 별도 승인. 기존 기준선/코드 변경 없음.
