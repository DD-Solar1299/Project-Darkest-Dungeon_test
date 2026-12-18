# 오버홀 분석 가이드 타당성 검토 — 2026-12-09
판정: VALID_WITH_REVISION_RECOMMENDED. BM08 착수 전 공통 프로파일 보완 권장. 검토 기록이며 승인된 가이드/SDD 변경이 아님.
## 검토 근거
- BM07 Rev.4 https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/f5e590e94fc71e63e7316b9bf7ce92c888e4eb00/docs/architecture/BM07-Vermintide-Analysis-Handoff.md
- BM07 통합 결과 https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/9c729dfaea84e0fe38b5eeb79d6b536d99798e88/docs/architecture/BM07-Vermintide-20261209-Evidence_Integration.md
- Notion BM master https://app.notion.com/p/42ec68f5db4c818a8a6fc1bd58ad316c
직접 재열람한 고정 가이드/검수 보고서 기반 감사. ZIP·파서·게임 자체 재검증은 이번 범위가 아님.
## 유지할 항목
원본 읽기 전용, 입력 해시와 버전/출처 경계, 전수 파일 인벤토리, 파싱/미지원/실패/제외 명시, owner/variant/namespace/자료형/실제 값, 선언과 실행 구분, source freeze scope, 권리·개인정보, 분리된 Review/Full ZIP 무결성, 원문과 승인 기준선 불변, 미확보 표본 독립. 실제 런타임은 별도 시험.
## 발견 사항
1. Rev.4 계약인데 실제 BM07 제출은 Rev.3. 30–33 누락 후 부분 보완 599 기술 증거/795 관계. 시작 시 단일 guide commit, parser version/config hash, input identities를 run manifest에 고정하고 결과에 동일 값 검증.
2. BM07 14 사례×5 comparator=70행 중 59 근거 부족(84.3%), 6 ID/path 변형, 5 구조 후보. 단순 전수 짝비교를 금지하는 대신 기존 색인에서 관련 기능·필드·관계 유형의 후보를 찾고 선택/제외 이유 기록. 신규/변형 후보는 관찰된 선언 기준, 엔진 신규 기능으로 승격 금지.
3. GR 8919 잠정 행 중 7649 scope only,1270 선택표 내 동일 ID 없음. exact ID는 비교 가능한 namespace/owner/variant에만 사용; 비교 대상이 다른 mod 전용 ID라면 schema/field/relationship comparison. 필드 타입·단위·문맥 비교 후 값 비교; row/link provenance와 match disposition 구분.
4. Ode87 중73 기존 검색 연결/14 추가 검토. TQ30 정확 생략 case linkage이나 39 runtime NOT_RUN. 공통 reference archive를 사전 확인하고 해시+scope+parser/config+reference version 단위로 공통 검색/스키마 매핑 재사용. 입력 없으면 별도 BLOCKED, 본편 진행.
5. 사전 선정 기법 사례만으로 탐색 누락 위험. 전수 인벤토리/지원 파싱 결과에서 신규 필드·값 유형·enum 후보·미등록 DSL 구문·관계 유형·순환/비대칭·owner scope·resource mismatch를 추출. 관찰과 미지원 파싱/오탐을 구분. Base/GR에 없음이 엔진 지원/부재를 증명하지 않음. 특화 모드 프로파일 별도.
6. 00–33 deliverable 누적 부담 및 중복 데이터. 논리 산출물 유지, 물리 파일 통합/분할 허용은 후속 승인 사항. 공통 core, 모드 특화, 참조 보완, 검증/저장 트랙 분리. 동일 hash+parser/schema/config version 캐시, 불변 Base/DLC snapshot ID, 비교 시 실제 snapshot 차이 기록. Full에는 현재 mod delta/index 및 공통 artifact hash 참조를 우선, 의존 실물 접근 불가 시 제한 명시. Review 공통 payload 동일 계약 유지.
7. 기술 근거/관계 행 수만으로 완전성 판단 불가. 선택된 주요 사례 전부에 source hash/path/record ID/owner/variant/field/value/type/pointer/condition/action/target/lifetime/order/관련 edge 또는 명시 N/A/unknown/redacted+reason. 전체 선언과 주요 사례 추적 분모를 별도, 미지원 영역 표기. 참조 해결 상태: literal candidate, namespace-qualified static resolved, multiple, unresolved, external/unscanned, explicit empty, parser unsupported; effective provider/runtime separate. 양방향은 두 원문 방향 확인. 배열 순서 != 실행 순서.
8. 20 충돌 후보는 실제 충돌 아님. 동일 경로·ID·필드·자원/namespace 중첩, 합치기/덮어쓰기 가능성, 실제 load winner 미확인 분리. 필요한 경우 정확한 양측 값과 근거; 실제 로더 확인만으로 승자 확정.
9. 원격 프로젝트 수정 금지와 Rev.4 연구 repo 업로드 허용 범위 명확화: 개발 repo/main/SDD/코드 수정 금지, 권리 검토된 연구 산출물은 별도 private repo에만 승인된 작업으로 등록. 실제 업로드/재다운로드/ChatGPT readback 분리. 권리 미확인 파일 제외, 저장 차단은 분석 차단 아님.
10. Notion master 과거 미확보 표와 최신 진행 기록 혼재. 현재 상태를 단일 현행 표로 표시하고 과거 이력 유지, 중복 관리 최소화.
## 제안: 공통 분석 프로파일 (승인 전)
A 필수 본편: preflight/manifest → inventory 및 파싱 → Base와 유형/owner별 diff → typed relation → 신규/변형 후보 추출 및 주요 사례 원문값/관계 → 특화 영역 → limitations/품질 검수 → 재사용 색인/ZIP.
B 참조: GR/ODE/TQ/이전 BM 관련 후보만; 공통 결과 재사용, 미확보/미적용/모호/미검증 이유. 별도 완료 상태.
C 저장: 권리/PII 검토→로컬 보존→GitHub 업로드→readback/해시; 저장 불가면 pending.
D 실행: 필요 시 검증된 격리, 실제 관측만 기록. 기본 NOT_RUN.
본편 종료 게이트: 모든 대상 파일 disposition, 파싱 커버리지 및 중요 미지원 영역 영향, 실제 적용 guide/parser/config, 주요 선택 사례의 충분한 근거/누락 이유, 관계 해결/미해결 분리, source freeze 상태, Review/Full manifest integrity. 핵심 영역 누락이면 PARTIAL/BLOCKED; 보조 참조 및 runtime/archive 대기만으로 본편 종료를 막지 않음. 단순 0 실패/CRC PASS는 의미 정확성 보장 아님. 파서별 대표 fixture 및 샘플 수기 대조, 진단과 실패 보존.
## 다음 BM08
Notion 지정 T02/T04/T05/T07/T08 및 The Mountain 상태/치료 연계 집중; 실제 입력 확인 전 구체 구현 단정 금지. 상태 획득→효과→기벽/질병→태그·상호배제·진화→치료/아이템→제거/재적용, 던전·조우·퀘스트·보상과 관련 리소스 연결. KCC/BM07/BM01 접근 가능한 근거 우선, 관련 시 다른 BM. 공통 탐색 유지. BM07 전체 재분석 불필요. BM04 본편, BM01 추가 FX, BM07 상세 GR/ODE/reuse 보완 별도. BM08~11 및 BM12 disposition 이후 통합 기법 연구.
