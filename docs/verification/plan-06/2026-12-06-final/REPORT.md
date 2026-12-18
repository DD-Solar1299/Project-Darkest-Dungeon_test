# PLAN-06 A02–A06 최종 기술 검증 — REV-01~05 및 V1 실행 인계
2026-12-06 KST. 사용자 문서 반영 승인. 기존 증거 보존을 위한 비식별 보완 기록. 이전 A3 readiness 인계는 역사로 유지한다.
## 판정
기술 검증 INCOMPLETE. 신규 실제 대상 실행 0건. 최신 Notion PLAN-001 및 PLAN-06 승인 기록은 설계 10/10 COMPLETE/APPROVED(조건부); 과거 Codex REPORT/results의 PLAN-06-10 INCOMPLETE는 당시 기술 인계 상태이며 현행 설계 승인 취소가 아니다. 구현 및 제품 수락과 구분.
| 단계 | 증거/판정 | 차단 및 재개 조건 |
|---|---|---|
| A01 | DEFERRED | 승인된 격리 Windows handle/ACL/reparse/TOCTOU/복구 검증 전 실제 쓰기/Export 안전 게이트 유지 |
| A02 | COMPLETE_WITH_LIMITATIONS; 자원 PARTIAL | 기존 23 lifecycle(3 warmup+20 measured), context 23/23, GL error 0; private memory 중앙값 152244224→154869760 bytes(+2625536), handles 2085→2079; Chrome_InProcGpuThread 84 표본; 종료 후 추적 identity 잔류 없음(v3 50 표본/10.055초, v4 77/10.019초). WinError87 27건/2표본 및 warmup UNKNOWN 유지. 장기 workload/시간/자원 예산/관측 기간 및 승인 필요. 장기 누수/VRAM/미포착 프로세스/제품 수락 미입증 |
| A03 | MATCH_REUSED_PREPARATION; 실제 렌더 NOT_RUN, visual_correctness UNVERIFIED | 기존 R01~05 review 및 output-contract pin 일치, 13개 입력 재준비 불필요. 권리 기록/승인자/대상 버전/실행 범위 미확보. Body/FX/Sapper 및 시각 검증 분리 |
| A04 | BLOCKED_MATCHED_SAMPLE_INTAKE | XML 10+LOC2 4 기존 지문 보고, 실제 파일 미포함. 동일 provider/version/build/pipeline XML 전체와 english/koreana LOC2 제작 대응 근거 및 읽기 승인. Hash53 NOT_RUN, 문자열 대응 UNKNOWN. Compiler는 읽기 상관분석 선행조건 아님; 별도 artifact/권리/CLI/CWD/IO/실행 승인. unknown/raw/alias/gap/tail/color/control 보존 미검증 |
| A05 | PARTIAL_OBSERVED_ONLY | uploader sample project root/12 tags 관측, 4 modfiles 샘플 761행=710 크기 일치+49 크기 불일치+2 누락. 필수/선택 schema·DLC·manifest 오류 처리와 엔진 효과 UNKNOWN. 동일 상대 경로 Crusader .stun resistance 40/41/42% 후보만 재사용; 모든 대조군 및 package 생성/manager 인식/수동 활성/게임 적용 NOT_RUN. 동일 build 지정 복사본, 정상 metadata/manifest 표본, 격리 설치/profile/rollback, 언어/DLC/영웅 통제, 단계별 승인 필요 |
| A06 | BLOCKED_INPUT; 합성 11+4 실행 기록 연결 | 실제 identity 접수/DSON 구조/decode/roster/화면 전부 NOT_RUN. 사용자 지정 테스트 슬롯/출처, 이미 준비된 격리 복사본, 정확 승인 파일명 및 manifest 읽기 승인/시점, 독립 manifest SHA, name/bytes/원본 전후·복사본 SHA, 게임 종료/동기화 완료/동시 쓰기 없음/보호 경로 분리 근거. 구조 검사에 Decoder/화면 요구하지 않음. Decode는 별도 artifact/Java/의존성/권리/IO/승인; roster 문맥 및 동일시점 화면은 후속 |
## REV-01~05
- REV-01/02: 기존 11개 unittest와 별도 T01~04 4개 unittest의 성공 로그를 확보. 동일 helper pin, 기존 11건 로그는 최종 ZIP과 delta ZIP 바이트 동일. 추가 시험은 유효 case variant, casefold 중복, 결과 필드·metadata 순서, 정확 거부 분기. fake Path/BytesIO 접근 관측이며 Windows handle/TOCTOU/원본 보존/실제 Save 증명 아님. 재실행 없음. (2).zip 검증하지 않음.
- REV-03: 원본 ZIP checksum 및 첨부 bytes 검증과 Codex 로컬 관측을 분리. source-preservation/runner_files_match/sample_xml_unchanged는 로컬 보고. 모든 원본/실제 파일을 독립 재확인했다는 의미 아님.
- REV-04: modfiles size mismatch/missing의 엔진 처리 UNKNOWN; SHA256은 검증 도구 증거이며 modfiles 게임 필드 입증 아님. sample_project.xml 및 A/B 원문은 최종 ZIP 미포함.
- REV-05: A03 15/15 및 준비 입력 13개는 로컬 기록. 최종 ZIP의 review 실물 2/2 및 준비 manifest 실물 4/4로 구분. review pin b3b0fa42e5696a7a8f6016f4be2fd4ce2bf11b994e8fab6b516f7acd09da37aa; output contract ff49f47afed2ea5e7ada381e7485173602ef1624c580e223125c50e950834519. 실제 권리/실행 승인 아님.
## V1 TASKS 연결 (신규 요구/AC/TV ID 없음)
T01-01~06 준비 완료 상태 보존. T02-01A 공통 모델 이관 후보 및 기존 T01-06 구현 승인 절차 유지; 기술 미검증을 전체 개발 중단 조건으로 사용하지 않는다.
| 묶음 | 진행 가능한 독립 범위 | 활성화/수락 게이트 |
|---|---|---|
| T01/T02 | 공통 모델/패키지 경계, RO source/parse/index/정확 identity, 지원 XML·텍스트 조회 및 evidence | A1/IDENTITY 실제 안전성과 영속성; A4 LOC2 미확인 값은 UNKNOWN, 임의 문자열/해시 확정 금지 |
| T03 | 승인 UI·상태/오류·서비스 및 합성 fixture | A2 실제 UI 자원/장시간 수락 별도 |
| T04 | Workspace 모델·revision·validation·합성 격리 시험 | A1 이전 실제 쓰기/복구/삭제/Export 효과 차단 |
| T05 | 영웅 정적 조회, 후보·검증 상태, 기존 API/interface 및 합성 fixture | A3 runtime/시각, A4 LOC2, A6 실제 roster, A5 게임 적용, A1 실제 쓰기 관련 효과만 차단 |
| T06 | 지원 번역 조회·모드 메타데이터/충돌 후보 분석·계획·문서 도구 | A4 serializer/compiler, A5 실제 load order/package, A1 쓰기; 충돌 후보≠엔진 승자 |
| T07 | Export/MCP 계약/preview/합성 부정 사례 | A1 및 A4/A5 관련 검증·별도 승인, 미검증 도구 효과 미노출 |
| T08 | 원시 증거 기반 실제 기능별 수락 및 위험 처분 | A1~A6 실제 기능별 선행조건 및 승인, 805 활성 AC/TV NOT_RUN 유지 |
검증 기준: 기존 TEST-001/PLAN-06-09/PLAN-10/위험 원 등록부 및 TASKS-001의 기존 식별자, 40/97, 69 overlay 유지. 새 ID/모듈/간선/분모 생성 없음. 기존 P04-I02~08 OPEN, WORKS 역사 UNKNOWN. A1 DEFERRED, IDENTITY/WRITE/RUNTIME/SAVE/LOC2/LOADORDER/PACKAGE 모두 OPEN. 실제 제품 AC/TV NOT_RUN, visual_correctness UNVERIFIED. 원본 게임·모드·Save RO, Workspace Copy, 별도 Export 승인, 권리 및 안전 게이트 유지. 실제 신규 실행/구현/PR/main merge/배포 없음. 본 문서와 동반 JSON/log excerpt는 원본 ZIP을 대체하지 않으며 로컬 경로/장치/외부 원본 소스 포함 ZIP은 게시하지 않는다.
## 원본 증거
- plan-06-final-20261206-evidence.zip SHA256 5453d68038c32597f8d2fef014dff0e8dd48fbbf1a63d795e0a4ad1792e6464f; 55 entries, CRC 정상, 54/54 sums, 46/46 source manifest bytes/SHA, 독립 REPORT.md 일치.
- PLAN06-A02-A06-remaining-20261206.zip SHA256 444304fe7337059bd00fb28eadc380a1f5c94d4d6275c07490dfb1a974f9f149; 5 entries, CRC 정상, 4/4 sums, 3/3 manifest.
- PLAN06-A06-R01-R04-delta-results-20261206.zip SHA256 c9f0da3dbdc035ddc832ac0f2ef43d43e4ca85e5f4a3b417a80d6cf91888c262. helper SHA256 5987fbee82d6200fcc0c6fdbfa21e37696e1e3e7a15f2411687c0df72214cef9.
- 고정 선행 증거 d8f7a1019fc83390f4d29c9e7489b197df55690e, 이전 readiness 9a0501c8140bc782a28ec429c75973c1bd0c6466. Notion PLAN-06-09 https://app.notion.com/p/42dc68f5db4c81e4b008f6ab8e5740d7, TASKS-001 https://app.notion.com/p/42ec68f5db4c81b39cffe0071550cd8b.
