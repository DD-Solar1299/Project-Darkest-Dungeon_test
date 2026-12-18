# PLAN-01-CODEX-AUDIT-HANDOFF v1.0
작성: 2026-12-04 | 상태: 전달 대기 / 미실행
대상: PLAN-01-09-03, 09-04 및 관련 로컬 기술 검증 증거 수집.
사용자 요청에 따라 현재 실행을 건너뛰고 요청서만 보존한다. 완료 처리하지 않는다.

## 입력 및 기준
- Notion 승인 기준선: https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68
- PLAN-001: https://app.notion.com/p/42bc68f5db4c812490dfef16ad798921
- 저장소 DD-Solar1299/Project-Darkest-Dungeon_Viewer, 기준 브랜치 docs/plan-01-traceability, 감사 기준 commit da8261e4770907dd65065552fcddf65ed41e781f.
- docs/architecture/PLAN-01-AUDIT-CHECKLIST.md, PLAN-01-USER-APPROVAL.md, PLAN-01-AC-INVENTORY.md 및 관련 AC 문서 전체.
- 사용자 제공 로컬 자료(실제 위치는 실행 시 확인): DD_FolderTree.txt, heroes.zip, DarkestDungeon.7z.001~007, DDTools_Source_0.2.0.zip, SkinPacker-main.zip, 3841358557.zip, DDTools_분석_다른AI용.md, SkinPacker_분석_다른AI용.md, Hero_Viewer_Service_Interface_Draft.md, Hero_Viewer_Backend_Confirmation_Response.md. 실행 파일은 실행하지 말고 필요시 별도 승인 요청.
- Notion 접근 불가 시 승인 원문과 이전 버전의 내보낸 사본을 사용자에게 요청하고 해당 항목 BLOCKED 표시. 코드만으로 요구사항 원문을 복원했다고 주장하지 않는다.

## 작업 명세
| ID | 작업 | 종료 증거 |
|---|---|---|
| H01 | 입력 파일/문서 목록, 버전, commit, SHA-256, 접근 여부 기록 | 입력 manifest 및 누락 목록 |
| H02 | 이전/최신 요구사항 ID 및 산문 전수 비교 | 유지/변경/이관/의도적 제외/누락/미확인 분류와 양쪽 원문 위치 |
| H03 | HERO-VIS-001~005, FAV-004, HERO-010, HV/REQ-HERO/HERO-NAME/HDATA/HERO-LINK 원문 추적 | 원문 인용 위치 및 담당 후보; 근거 없으면 미확인 |
| H04 | 영웅 목록 D-01~13, 구성 HB-U, 도감 HD-U, 설정 HSET/SET, 도구 및 Workspace/MCP AC 대조 | 기존 AC/신규 후보/미연결 및 역추적 |
| H05 | 최신 기준선과 과거 도감 라우팅, MB-19, Effect/Buff, User Custom 권한, CFG-02/W-01, 언어 fallback 비교 | 충돌/해결 근거/사용자 결정 필요 구분 |
| H06 | 게임/모드/참고 소스 정적 조사: 경로, ID, 스킬 launch/target, Localization, Spine/Atlas/FX, Save 구조 | 실제 파일 경로/라인/키/재현 명령; 실행 시험과 구분 |
| H07 | TV-P01~18 및 기존 HS-TV/HV-TECH/MCP-T 연결 | 검증 가능 범위, 실행 결과, 미실행 사유 |
| H08 | 중복/누락/고유 ID 집계 및 결과 문서 작성 | 분모 정의, 역추적, 재현 로그, 잔여 작업 |

## 실행 제한
원본 네 출처 및 Save 읽기 전용. 압축 해제/시험은 별도 임시 Workspace에서만 수행. 원본 해시 전후 비교. main 병합, 승인 문서 수정, 게임 설치 경로 쓰기, 임의 Override, 기존 참고 코드 복제 금지. v1 대분류 도감 제외/영웅 도감 포함. 기존 승인 정책 유지. 실제 실행 환경이나 구현이 없으면 NOT_RUN/BLOCKED; 정적 증거는 STATIC_ONLY. PASS는 실제 명시 조건을 충족한 시험에만 사용. 승인되지 않은 해결안은 후보로 기록.

## 반환 산출물
docs/architecture/PLAN-01-CODEX-AUDIT-RESULT.md (필수)
표: 결과 ID | 원 요구사항 ID | 이전 문서/버전/위치 | 최신 문서/버전/위치 | 코드/게임 증거 | 분류 | AC/TV | 상태 | 해결 후보 | 잔여 작업.
별도 섹션: 입력 manifest, 실행 환경 및 명령, 정상/실패/예외 결과, 고유 ID 분모와 중복/누락 집계, 원본 해시, 접근 불가 목록, 사용자 결정 요청.
필요시 부속 TSV/JSON 및 로그를 같은 작업 브랜치에 보관하고 commit SHA를 반환. 민감 경로/Save 개인정보는 마스킹.
ChatGPT가 반환 문서를 재검토하고 Notion 및 추적표에 반영하기 전에는 PLAN-01-09-03/04를 종료하지 않는다.
