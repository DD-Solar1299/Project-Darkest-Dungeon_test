# REM-05 Workspace / Import / Validation / Mod Export / MCP acceptance review
2026-12-04. Candidate fixtures, NOT_RUN. Existing requirements and approved AC preserved. No implementation.
## Workspace W-01~26
Source https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1
| ID | Source requirement | Candidate fixture / expected result | Candidate gate |
|---|---|---|---|
| W-01 | Workspace 경로는 CFG-02 단일 설정 참조, 기본 프로그램 폴더 Workspace/. 이 화면에서 경로 확인 및 경로 설정 이동  CFG02와 동일 경로 표시; 경로 접근 실패 안내 | COM-AC02 |
| W-02 | 원본은 읽기 전용. 모든 편집은 작업 복사본 또는 Workspace 신규 데이터에서만  네 출처 쓰기 거부 및 해시 동일 | COM-AC05 |
| W-03 | 프로젝트별 독립 작업 디렉터리 및 고유 ID, 원본 출처/ID/파일 상대경로 연결 보존  두 프로젝트 동일 Data ID 독립; 출처 연결 유지 | COM-AC01 |
| W-04 | 기존 복사본 발견 시 기존 열기/별도 작업 복사본 생성/취소. 묵시적 덮어쓰기 금지  기존 열기/별도 생성/취소 각각 검증; 무단 교체 없음 | COM-AC06 |
| W-05 | 자동 저장 활성 기본. 기본 주기 5분, 선택 1/3/5/10/15분 및 비활성  기본 5분 및 1/3/5/10/15분/OFF 각각 타이머 검사 | TV-P13 |
| W-06 | 자동 저장 대상은 변경된 작업 데이터의 별도 복구 초안. 명시적 저장본 및 Export 결과에 덮어쓰지 않음  자동저장 후 명시 저장본·Export 해시 동일 | TV-P13 |
| W-07 | 자동 저장과 수동 저장 구분 표시. 복구 초안 존재만으로 저장 필요 상태 해제 금지  자동저장 성공 후 dirty 유지 및 상태 구분 | TV-P13 |
| W-08 | 수동 저장은 검증 후 작업본에 반영, 성공한 경우에만 해당 변경의 dirty 상태 해제  검증 성공 저장 후 해당 변경만 dirty 해제 | COM-AC07 |
| W-09 | 저장 실패 시 미저장 변경 유지, 재시도/경로 확인 안내, 마지막 정상 저장본 보호  권한/용량 오류 주입 후 dirty 및 정상본 유지 | TV-P12/13 |
| W-10 | 작업 파일 저장 전 임시 파일/검증/안전 교체. 여러 파일 작업 중 실패 시 복구 가능한 상태 보존  임시 파일 검증 실패/다중 파일 중단 후 복구 가능; 원자성 방식 미확정 | TV-P12/13 |
| W-11 | 저장 중 동시 쓰기 충돌 차단, 프로젝트 단위 작업 잠금. 다른 프로젝트 읽기 및 독립 작업 허용  동일 프로젝트 동시 쓰기 거부; 다른 프로젝트 작업 허용 | COM-AC07 |
| W-12 | 비정상 종료 후 복구 초안 감지, 복구/기존 저장본 열기/나중에 선택. 묵시적 덮어쓰기 금지  강제 종료 후 초안 감지 및 세 선택; 정상본 불변 | TV-P13 |
| W-13 | 복구 초안 삭제는 명시적 확인. 정상 저장 성공 시 해당 변경을 포함하는 오래된 초안만 안전 정리  삭제 취소 유지; 저장 성공 후 해당 오래된 초안만 정리 | TV-P13 |
| W-14 | 자동 백업 기본 활성, 성공적인 명시 저장 전 이전 정상본 보존  명시 저장 직전 정상본 백업; 실패 시 보호 | TV-P13 |
| W-15 | 자동 백업 프로젝트별 최근 10개 기본, 5/10/20 선택. 정상 저장본 및 사용자가 별도 보관한 백업 제외  5/10/20 보존 개수 및 사용자 백업 제외 | TV-P13 |
| W-16 | 백업 복원 전 현재 작업본 보호, 미저장 변경 확인. 복원 결과를 새 작업 상태로 표시  미저장 확인·현재본 보호 후 복원; 실패 시 정상본 유지 | TV-P13 |
| W-17 | 원본 변경 감지 시 알림 및 비교 제공, 작업본 자동 덮어쓰기/자동 재병합 금지  원본 외부 변경 감지 및 비교; 자동 재병합 없음 | COM-AC07 |
| W-18 | 원본 사라져도 작업본 유지. 원본 연결 누락 표시, 가능한 편집/저장 유지  원본 삭제 후 작업 유지 및 누락 표시 | COM-AC12 |
| W-19 | 프로젝트 변경·닫기 시 미저장 변경 저장/폐기/취소, 일반 Viewer 이동은 미저장 상태 보존  프로젝트 변경/닫기 세 선택; Viewer 이동 dirty 유지 | TV-P13 |
| W-20 | 프로그램 종료는 T-11 준수. 저장/Export 실패 시 종료 중단, 안전한 취소만 허용  T11 종료 흐름; 저장/출력 실패 종료 중단 | TV-P13 |
| W-21 | Workspace 삭제는 프로젝트 이름/대상/영향 확인 후 해당 작업 데이터만 처리. 원본 및 Export 결과는 삭제하지 않음  삭제 대상 확인 및 취소; 원본/Export 불변 | COM-AC05 |
| W-22 | Workspace 경로 변경 시 P-23 유지/이동/취소. 이동은 대상 권한·용량·충돌 검증 및 복사 검증 후 전환, 실패 시 기존 경로 유지  P23 유지/이동/취소; 권한/용량/충돌/복사 실패 기존 경로 유지 | TV-P12 |
| W-23 | Workspace 저장 및 모드 Export는 독립. 최초 성공 Export만 완료 집계, 후속 수정/실패/결과 삭제에도 완료 상태 유지  첫 성공 Export만 완료 집계; 후속 실패/삭제 상태 유지 | COM-AC08 |
| W-24 | Export 대상은 명시적으로 저장 및 검증된 작업 상태. 미저장 변경이 있으면 저장 후 진행/취소 선택  미저장 시 저장/취소; 검증 실패 및 오래된 revision 출력 차단 | COM-AC08 |
| W-25 | Workspace 오류는 해당 작업만 제한, 홈/설정/다른 정상 데이터 조회 유지  한 작업 오류 시 다른 조회/홈/설정 유지 | COM-AC02 |
| W-26 | 설정 적용/초기화는 사용자 작업본·백업·Export 결과 삭제를 유발하지 않음. 경로 기본값 변경은 P-23/26 준수  초기화 전후 작업/백업/출력 해시 동일; P23/26 준수 | COM-AC05 |
## Import and Export
Sources https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2 and https://app.notion.com/p/41cc68f5db4c815dad90f2931cf3eb83
| ID | Normal | Failure/exception | Candidate gate |
|---|---|---|---|
| READ-001 | 네 출처 조회 | 원본 해시 동일; 쓰기 거부 | COM-AC05 |
| WRITE-001 | Workspace 변경값 별도 저장 | 원본 및 정상본 보호 | COM-AC05/07 |
| IMP-001~005 | Main Content Drop 유형 검사→User Custom 보관→Workspace 편집→Viewer 이동 | 잘못된 유형/복사 실패 표시; 원본 불변; 개별 ID 대응 미확정 | COM-AC06 |
| IMP-006 | Index/Viewer 갱신 | 실패/부분 성공 구분; 미완료 결과 성공 표시 금지 | COM-AC06 |
| IMP-007 | 동일 경로 기존 유지/새 파일 Skip/알림 | 덮어쓰기 별도 승인; 취소 불변 | COM-AC06 |
| EXPORT-001 | 선택 저장본 검증 후 Custom Mod 별도 출력 | 미승인/필수 오류/미확인 필수 규칙 차단; 정상 출력 보호 | COM-AC08 |
| SDD-WORK-001 | 직접 및 통합 Export 동일 검증; 포함 파일/대상 확인 | 실패 시 기존 정상본 보호; 패키징 상세 미확정 | COM-AC08 |
Validation: COM-AC08/MB-15/20 reused; compare current saved revision, validation scope and approval; changed revision invalidates old validation. Warning vs mandatory error vs unverified mandatory rule separate. Exact ruleset/fingerprint implementation pending. Direct and integrated Export share gate. Document export COM-AC11 separate. Partial Import rollback/navigation policy not decided; report per-item results and protect good copies. Full mod vs hero-only copy retained; Base full mod excluded per hero list decision.
## MCP 15 requirements
Source https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d
| ID | Input | Processing | Existing acceptance | Priority | Candidate negative fixture | Existing test candidate |
|---|---|---|---|---|---|---|
| MCP-001 | 설정 ON/OFF | 외부 연결 허용 상태 관리, 기본 OFF | 비활성 상태 호출 거부, 일반 UI 유지 | P0  OFF 호출 거부/UI 정상 | MCP-T03/MCP-T08 |
| MCP-002 | 외부 클라이언트 연결 | MCP 초기화·기능 협상·연결 확인 | 연결 상태, 실패 사유, 재연결 가능 | P1  협상 실패 사유 및 재연결 | MCP-T01/MCP-T08 |
| MCP-003 | 도구 목록 요청 | 구현 및 권한 확인된 서비스만 등록 | 도구 이름·설명·입력 규격, 미구현 도구 미노출 | P1  미구현/권한 없는 도구 미노출 | MCP-T01/MCP-T03 |
| MCP-004 | 검색어·필터·Source | 기존 Search/Data Index 조회 | 페이지 단위 결과, record\_id·data\_id·Source 보존 | P1  동일 ID 복수 출처·페이지 경계 | MCP-T02/MCP-T10 |
| MCP-005 | record\_id·언어 | 기존 Viewer/Localization 서비스 호출 | 정규화 값·원본 근거·누락 상태, ID fallback 유지 | P1  누락 fallback 및 근거 | MCP-T02/MCP-T09 |
| MCP-006 | record\_id·관계 범위 | 기존 Relation Index 정방향/역방향 조회 | 근거 있는 연결, 추론은 별도 제안으로만 표시 | P1  추론과 실제 참조 분리 | MCP-T02/MCP-T09 |
| MCP-007 | 분석 대상·비교 기준 | 검증된 스탯·스킬·효과·전투/던전 데이터 제공 | 외부 AI 분석에 필요한 수치·조건·출처·미지원 상태 | P1  미검증 수치 확정 금지 | MCP-T09 |
| MCP-008 | Workspace 대상·변경 요청 | 기존 편집 서비스로 변경안 미리보기 | 변경 전후·영향 범위·충돌·검증 결과; 아직 저장 안 함 | P1  승인 전 파일 해시 동일 | MCP-T05 |
| MCP-009 | 승인된 변경안·revision | 승인과 현재 상태 재확인 후 Workspace에만 적용 | 성공/Skip/실패 구분, 변경 이력, 원본 불변 | P0  범위 밖/오래된 승인/중복 거부 | MCP-T04/MCP-T05/MCP-T06 |
| MCP-010 | Workspace·검증 요청 | 기존 Validation 서비스 호출 | 오류·경고·미검증 구분, 오류 시 Export 차단 | P1  오류·경고·미검증 분리 | MCP-T07 |
| MCP-011 | 검증된 Workspace·출력 요청 | 별도 승인 후 기존 Custom Mod Export | 출력 경로·결과·실패 원인; 원본 덮어쓰기 금지 | P1  변경 승인만으로 Export 금지; 기존 결과 보호 | MCP-T07 |
| MCP-012 | 접근 정책·도구 호출 | 최소 권한·등록 경로·대상 검사 | 범위 밖/원본 쓰기/임의 명령 거부 | P0  경로 이탈/셸/원본 쓰기 거부 | MCP-T03/MCP-T04 |
| MCP-013 | 요청 및 결과 | 작업 이력·오류 기록, 민감정보 제외 | 시각·도구·대상·승인·결과 추적 | P0  로그 비밀정보 제외 | MCP-T10 |
| MCP-014 | 실패·중단·동시 변경 | 중복 적용 방지, 저장 충돌 검출, 기존 저장본 보호 | 안전 실패 및 재시도 가능, 부분 성공 명시 | P0  중단/동시 변경/재시도 중복 방지 | MCP-T06/MCP-T08 |
| MCP-015 | 지원 기능 요청 | 기존 모드/스킨/번역/설명집 서비스 재사용 | 기존 기능의 범위 내 결과; 미구현은 미지원 | P2  미지원 반환; v2 기능 강제 노출 금지 | MCP-T01/MCP-T09 |
MCP-C01~12 preserved: external AI only, stdio candidate not final, default OFF/read-only, scope and separate approval, no arbitrary command, no original/Save writes, evidence vs inference, no arbitrary override, revision, no unattended scheduling, sensitive paths excluded, implemented capabilities only. MCP-D01~12 are duplicate review records, not features. COM-AC09/10 shared; MCP-T01~10 NOT_RUN. Transport/auth/approval serialization/performance thresholds pending. Historical repository 404 refers to old repository, not proof of current access failure. No SDK or server execution here.
## Remaining
IMP001~005 individual original mapping, exact TV links, transaction/recovery/partial failure policy, actual packaging and game recognition, MCP client compatibility and security tests. No code/main/Figma changes.