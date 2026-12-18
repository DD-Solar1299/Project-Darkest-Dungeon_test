# PLAN-01-06 — Workspace / Import / Export (Draft)

Source snapshots and trace candidates; no implementation or tests. Latest decisions prevail. PLAN-06/09 design; PLAN-01-08/09 full AC and historical reconciliation.

## workspace
Source: https://app.notion.com/p/41cc68f5db4c815dad90f2931cf3eb83


## 2026-12-03 — FIN 승인 정리

사용자 FIN 권장 처리 위임: W/MB/CSET 및 CL-A 기능 확정; 트랜잭션/복구 구현 Plan. 아래 Draft/승인 대기 문구는 과거 이력. Confirmed는 기능 요구사항에 한정하며 보류 설계 및 실제 검증을 승인하지 않는다.

## 2026-12-03 — CL-A 권장 처리 및 현행 기준

직전 Clarify 보완 추천 채택. 저장 실패 정상본 보호, 명시 저장 자동 등록, 병합 새 Workspace, 직접 Export 유지, 출력 대상/파일/검증 확인.

사용자 권장 처리 위임에 따른 기능 기준. 기존 ID/버전 및 다른 미확정 항목 유지. 구현 테스트 미실행.

## Clarify 보완 추천 — Workspace/모드 내보내기

기존 W-01\~26 및 MB/CSET 유지. Workspace 저장/복구/변경 비교/등록 상태 표시; 가상 영웅 구성과 실제 편집 분리. 출력 전 대상·포함 파일·필수 검증 결과 확인. 출력 실패 시 이전 정상 결과 보호, 성공/실패 구분. 수락 기준 후보: 저장 실패 시 정상본 유지, 명시 저장 후 중복 없는 등록, 필수 오류 출력 차단, 직접 Export 유지. 추천 승인 대기; 기술 검증 별도.

## 2026-12-03 — 상세 요구사항 승인 및 연동 정합화

저장 Workspace 자동 등록은 MB-01/CSET-020 참조. 자동 저장 복구 초안과 명시 저장 구분. 병합은 새 Workspace; 직접 Export 유지. 실제 트랜잭션/패키징은 기술 검증 대상.

기준: <mention url="https://app.notion.com/p/42bc68f5db4c8186a208da78ac6c7d1d">SDD-CODEX-SETTING-001 — 도감 설정 요구사항 — v1.0</mention>, <mention url="https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351">SDD-MOD-BUILDER-001 — 모드 생성 요구사항 — v1.0</mention>. 기술 검증 미완료. 기존 문서의 다른 승인 상태 및 버전 유지.

## 2026-12-03 — Plan 진입 전 공통 정합화 (INT-09/12)

REQ-EDIT-001 최신 Import 및 Export 구분, CFG Workspace/경로 정책 참조. User Custom 보관 복사 후 Workspace 편집 복사. 자동 저장은 복구용 초안이며 완료/Export와 다름. 원본 네 출처 불변. 저장 실패 시 정상본 보호. Custom Mod는 데이터 파일 > 모드 내보내기; 도구 > 내보내기는 문서 출력. 모드 생성은 필요 시 통합·검증 경유. 실제 패키징/복구 검증 미실행.

근거: <mention url="https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1">UI-MASTER-001 — 프로그램 전체 UI 프레임 — v1.1</mention> 및 <mention url="https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79">COMMON-HERO-001 — 영웅 공통 데이터·서비스 설계 — v2.0</mention>. 기존 ID·버전·승인·검증 상태 유지. 최신 사용자 확정 사항만 우선 적용하며 서비스 명칭/구현 방식은 설계 후보. 기존 이력은 보존한다.

## 목적

Workspace Copy 및 Export에 대한 SDD Specify 기준을 정리한다.

## 요구사항

- 원본 파일은 읽기 전용으로 조회한다.
- 파일 편집·추가는 Workspace Copy에서만 처리한다.
- Export로 Custom Mod를 생성한다.
- Hero Import 시 기본 충돌 정책은 기존 파일 유지·새 파일 Skip·결과 통지다.

## 수락 기준 (초안)

- [ ] 원본 파일이 변경되지 않는다.
- [ ] 명시적 승인 없는 덮어쓰기를 하지 않는다.

## 미확정 / 차기 버전 검토

- Export 패키징·파일 충돌·의존성 규칙은 상세 검토 필요

## 승인 및 검증 구분

- 원본 근거의 승인 상태: 검토 필요
- 이 SDD 전환 문서 자체는 Draft v1.0이며 별도 사용자 승인 전까지 Confirmed로 변경하지 않는다.
- 구현 완료와 테스트 통과 여부는 GitHub와 검증 기록을 통해 별도 확인한다.

## 원본 근거

<mention url="https://app.notion.com/p/419c68f5db4c811c8e72da2d4eec454d">프로젝트 가이드 — 문서·개발·AI 협업</mention>

## 변경 이력

- v1.0 (2026-11-18): 기존 프로젝트 요구사항을 SDD 형식으로 최초 이관. 미확정 사항은 보류.


## edit
Source: https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2


## 2026-12-03 — 상세 요구사항 승인 및 연동 정합화

CSET-016\~022 및 MB-01/03/15\~20 연동 확정. 명시 저장 작업 자동 등록, 병합은 새 Workspace, 변경 후 검증 무효화 및 재검증. 직접 Export 유지.

기준: <mention url="https://app.notion.com/p/42bc68f5db4c8186a208da78ac6c7d1d">SDD-CODEX-SETTING-001 — 도감 설정 요구사항 — v1.0</mention>, <mention url="https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351">SDD-MOD-BUILDER-001 — 모드 생성 요구사항 — v1.0</mention>. 기술 검증 미완료. 기존 문서의 다른 승인 상태 및 버전 유지.

## 2026-12-03 — 도감 설정·모드 생성 정합화

도감 설정 및 전문 설정은 공통 Workspace/Import/Export 정책 재사용. 모드 생성은 구성 및 검증 전달 담당. <mention url="https://app.notion.com/p/42bc68f5db4c8186a208da78ac6c7d1d">SDD-CODEX-SETTING-001 — 도감 설정 요구사항 — v1.0</mention>, <mention url="https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351">SDD-MOD-BUILDER-001 — 모드 생성 요구사항 — v1.0</mention> 참조. 기존 Export 구분 및 직접 전달 경로 유지.

## 2026-12-03 — Plan 진입 전 공통 정합화 (INT-09/12)

CFG Workspace W-01\~26 및 CFG-02 경로 정책 참조. 자동 저장은 복구용 초안, 명시 저장/완료/Export 구분. 저장 실패 시 dirty 및 마지막 정상본 보호. Main Content Import는 User Custom 보관→Workspace 편집→Index 갱신→이동, 기본 Skip+알림. 영웅 설정/스킨은 검증 Workspace 전달; 모드 생성은 복수 모드 통합·의존성·충돌·메타데이터, 데이터 파일 > 모드 내보내기는 Custom Mod 출력. 도구 > 내보내기는 PPTX/XLSX/DOCX/TXT 문서·데이터 출력(PDF 제외). 필수 오류/미확인 필수 규칙 출력 차단은 공통 설계 방향. 부분 실패 및 트랜잭션은 Plan.

근거: <mention url="https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1">UI-MASTER-001 — 프로그램 전체 UI 프레임 — v1.1</mention> 및 <mention url="https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79">COMMON-HERO-001 — 영웅 공통 데이터·서비스 설계 — v2.0</mention>. 기존 ID·버전·승인·검증 상태 유지. 최신 사용자 확정 사항만 우선 적용하며 서비스 명칭/구현 방식은 설계 후보. 기존 이력은 보존한다.

<b>문서 ID:</b> REQ-EDIT-001<br /><b>버전:</b> v1.0<br /><b>상태:</b> Draft (기존 자료를 재분류한 검토용 초안)

## 이 문서의 목적

원본 보호, 사용자 변경 기록, 파일 Drop/Import, 파일 및 Mod Export를 정의한다.

## 이 문서에 담을 내용

READ-001, WRITE-001, EXPORT-001, Import 충돌 상태, Excel/PowerPoint.

## 현재 확보된 기준

충돌 기본 정책 skip + 사용자 알림, overwrite 별도 확인.

## 작성·검토 항목

- 요구사항과 실제 구현 여부를 구분한다.
- 원본 자료 근거와 관련 문서 ID를 명시한다.
- 입력, 처리, 출력, 제약·우선순위 및 수용 기준을 문서 종류에 맞게 구체화한다.
- 변경 시 문서 버전과 변경 이유를 기록한다.

## 출처

<mention url="https://app.notion.com/p/40fc68f5db4c80ebbb61d1d4658bde93">📁 Darkest Dungeon Mod Tool</mention> 및 제공된 프로젝트 Markdown 자료. 특정 승인 상태는 원본 최신 공식 문서 대조 후 확정.

## 변경 이력

- v1.0: 기존 자료에서 주제·문서 역할을 분리한 최초 이관 초안.

## 통합 상세 요구사항 — Workspace / Import / Export

| 기존 ID | 입력 | 처리 | 출력 |
| --- | --- | --- | --- |
| READ-001 | Base/Local/Steam/User Custom 파일 | 읽기 전용 조회 | 원본 Record |
| WRITE-001 | 편집 대상 | 원본 복사 → Workspace 변경값 별도 저장 | User Changes |
| EXPORT-001 | Workspace 변경 데이터 | 개별 데이터, Localization, 사용자 모드, Excel, PowerPoint Export | 별도 결과 파일 |

### Workspace File Import

- Viewer에서 File Drop → <code>WorkspaceService.import_files(paths, target="workspace"|"user_custom")</code>.
- 충돌 시 Phase 1 기본 동작: 기존 파일 유지, 새 파일 Skip, 사용자 알림.
- ImportResult: source\_path, dest\_path, status(copied/skipped/conflict/error), message, record\_id(선택).
- Index Refresh 이후 파일 Viewer와 관련 패널 갱신.
- HeroService는 Import/Write를 직접 수행하지 않는다.

### 사용자 복사 옵션

- Hero 전체 Mod 복사.
- 해당 Hero 관련 파일만 선택 복사.

### Export 목표

- <code>.darkest</code> 등 선택 데이터, Localization, Custom Mod 구조, 골동품/관계 데이터 Excel·PPT.
- 파일 확장자별 저장/검증·충돌·내보내기 형식은 실제 구현 전에 상세 정책 정의 필요.
- Raw Original을 보존하고 사용자 수정 데이터만 별도 관리한다.

출처: 최종 요구사항 READ/WRITE/EXPORT, 통합 요구사항 §4/§8, Hero Backend 회신 §7.

## 2026-11-26 확정 보강 — Main Content Drop Import

- IMP-001\~005: 파일/폴더를 Main Content에 Drop하면 유형/내용 검사 → User Custom으로 원본 보관 복사 → Workspace Copy로 편집 복사 → 해당 편집 Viewer로 자동 이동.
- 사용자에게 User Custom/Workspace 중 하나를 선택하도록 요구하지 않음. 둘 다 순서대로 생성.
- IMP-006: Import 후 검색 Index 및 Viewer 갱신.
- IMP-007: 동일 경로/파일 충돌 시 기존 파일 유지·새 파일 Skip·사용자 알림(기존 기본 정책 유지).
- Drop된 외부 원본과 보관용 User Custom은 직접 수정하지 않고 편집은 Workspace Copy에서만 수행.
- 기존 import\_files(target=...) 계약은 내부 호출 단위로 활용 가능하지만 UI 워크플로는 두 대상 모두 처리하도록 보완 필요.
- 다중 파일/폴더 시 이동 대상, 부분 실패 및 롤백 처리 규칙은 검토 필요.

관련 결정: <mention url="https://app.notion.com/p/424c68f5db4c816d9a5ae61032342277">DEC-UI-002 — UI·검색·즐겨찾기 확정 결정 — v1.0</mention>.

## 2026-11-28 — 도구(Export) 범위 변경 결정

### 확정사항

- 도구 > 내보내기(Export)는 골동품 전용이 아닌 프로그램 전체 대분류·소분류의 문서 및 데이터 출력 기능으로 확장한다.
- 지원 형식: PowerPoint(.pptx), Excel(.xlsx), Word(.docx), Text(.txt). PDF는 제외하고 Word로 대체한다.
- 기존 EXPORT-001의 Custom Mod 생성은 데이터 파일 > 모드 내보내기(Mod Export)로 구분하며 원본 보호 및 Workspace Copy 원칙을 유지한다.
- 골동품 공략(1).pptx 및 골동품 공략.pdf는 출력 레이아웃 참고 자료로 유지한다. PDF 참고 자료 보존은 PDF 출력 지원을 의미하지 않는다.

### 검토용 설계안 (미확정)

- 대상: 데이터 파일, 영웅, 몬스터, 골동품, 던전, 마을, 기벽, 장신구, 시스템 데이터, 도구 분석·검사 결과. 실제 분류명은 최종 사이드바 기준.
- 범위: 전체, 소분류, 개별 선택, 필터 결과, 복합 대분류, 관계 데이터 포함.
- 공통 ExportDataset → Export Service → 형식별 출력기 구조. 데이터·이미지·Localization·관계 정보를 전달한다.
- 처리 흐름: 대상/범위 선택 → 항목 선택 → 형식 선택 → 템플릿/레이아웃 설정 → 미리보기/검증 → 저장.
- 템플릿 후보: 영웅 공략집(이미지·능력치·스킬·장비), 몬스터 도감(저항력·출현·스킬), 골동품 공략집(기본 조사·아이템 조합·확률·결과), 공통 비교표(목록·분석·검사).
- 후속 설계: UI 컴포넌트, 템플릿 시스템, 형식별 옵션, 페이지 분할, 서비스 계약, SDD 수용 기준. 구현 및 검증은 아직 수행하지 않음.

변경 이력: v1.0 기존 이관 초안에 사용자 확정 범위 변경 및 검토안을 추가 기록. 별도 버전 승격은 후속 문서 정리 시 수행.


## core
Source: https://app.notion.com/p/41cc68f5db4c811dbe02f4052abffb36


## 2026-12-03 — FIN 승인 정리

사용자 FIN 권장 처리 위임: 원본 보호·출처 구분 확정; 실제 Override 보류. 아래 Draft/승인 대기 문구는 과거 이력. Confirmed는 기능 요구사항에 한정하며 보류 설계 및 실제 검증을 승인하지 않는다.

## 2026-12-03 — CL-A 권장 처리 및 현행 기준

공통 원칙 유지. 탐색 순서 Base/Local/Workshop/Custom은 실제 게임 로드 순서와 별개. 동일 ID 출처 구분, 원본·Save 불변, Workspace만 편집, 필수 오류 및 미확인 필수 규칙 출력 차단. 승인과 검증 분리.

사용자 권장 처리 위임에 따른 기능 기준. 기존 ID/버전 및 다른 미확정 항목 유지. 구현 테스트 미실행.

## 목적

프로젝트 공통 원칙에 대한 SDD Specify 기준을 정리한다.

## 요구사항

- 원본 Base Game / Local Mod / Steam Workshop / User Custom 파일 및 별도 Save 영역은 읽기 전용이다.
- 수정은 Workspace Copy에서만 수행하고 결과는 Export를 통해 Custom Mod로 생성한다.
- 출처 구분: Base Game, Local Mods, Steam Workshop Mods, User Custom Mods.
- 확정된 요구사항은 Notion에서 관리하며 AI 제안은 승인 전 Draft다.

## 수락 기준 (초안)

- [ ] 원본 파일 변경 여부를 검사할 수 있다.
- [ ] 원본과 사용자 변경값을 구분한다.

## 미확정 / 차기 버전 검토

- 출처 순서와 충돌 시 적용 우선순위는 별도 정책 검토

## 승인 및 검증 구분

- 원본 근거의 승인 상태: 기존 확정
- 이 SDD 전환 문서 자체는 Draft v1.0이며 별도 사용자 승인 전까지 Confirmed로 변경하지 않는다.
- 구현 완료와 테스트 통과 여부는 GitHub와 검증 기록을 통해 별도 확인한다.

## 원본 근거

<mention url="https://app.notion.com/p/419c68f5db4c811c8e72da2d4eec454d">프로젝트 가이드 — 문서·개발·AI 협업</mention>

## 변경 이력

- v1.0 (2026-11-18): 기존 프로젝트 요구사항을 SDD 형식으로 최초 이관. 미확정 사항은 보류.


## api
Source: https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def

사용자 최종 승인 요청에 따라 공통 서비스의 책임, 논리적 입출력, 출처·근거·revision, 권한, 오류 구분 및 COM-AC01\~12를 요구사항 기준으로 채택한다. 구체 타입/메서드명, 저장/전송/직렬화는 Plan 후보 유지. 즐겨찾기 재클릭 해제 및 동기화 확정. 게임 문자열 fallback은 선택 언어 → 참조 언어 → 영어 → Data ID. 대분류 도감 제외: 공용 Effect/Buff 등 편집은 v1 지원 범위만 허용하고 미지원은 사유 표시, 도감 설정으로 강제 이동하지 않는다. 영웅 설정/스킨/번역의 기존 지원 범위 유지. 과거 도감 라우팅은 후속 버전 후보. 기술 검증 및 AC 실행 미완료.
| WorkspaceRef | workspace\_id, revision; 저장된 불변 revision 참조 |
| ModComposition | composition\_id, workspace\_ref, items\[\], metadata, revision; 메뉴와 독립된 유형 |
| MergePlan | plan\_id, inputs\[WorkspaceRef 또는 SourceRef+snapshot\], decisions\[\], conflicts\[\], target, revision; 승인 전 변경 없음 |
| ValidationReport | report\_id, workspace\_ref, scope, ruleset\_revision, input\_fingerprint, issues\[\], status; 변경 시 stale |
| ExportRequest | workspace\_ref, report\_id, destination, metadata, approval\_ref; 최종 검증 별도 |
| [WorkspaceService.save](http://WorkspaceService.save)(workspace\_id, expected\_revision) | 저장된 WorkspaceRef; 성공 후 등록 이벤트, 복구 자동저장은 제외 | MB-01/CSET-016/020 |
| ModCreationService.stage(approved\_plan) | 새 WorkspaceRef; 입력 불변, 실패 시 미완성 staging 비공개 | MB-03/04/09 |
| WorkspaceService.list\_revisions(ref), preview\_restore(ref,revision) | 이력 및 복원 후보; 복원은 새 revision | MB-13 |
| ValidationService.validate(workspace\_id,revision,scope) | ValidationReport; domain/integration/final 범위 | MB-15/20 |
| WorkspaceService.apply(preview,revision) | 변경 결과; 관련 검증 무효화 | MB-20 |
| ModExportService.preview(ref,revision,destination), export(approved\_preview) | 최종 검증 및 Custom Mod; 별도 승인 | MB-16 |
공통 편집기 호출: domain editor는 대상 RecordRef, WorkspaceRef, 변경안과 지원 규격을 전달하고 WorkspaceService만 쓰기 수행. 도감 설정은 범용 편집, 영웅 설정은 영웅 소유 정의/연결, 스킨은 전문 병합. 공용 Effect/Buff 수정은 도감 설정으로 라우팅. 번역 도구의 게임 데이터 변경은 명시 저장 시 동일 등록 경로 사용; 단어장/어투집 자체는 모드 구성에 포함하지 않음.
dirty/recovery\_draft는 마지막 명시 저장본과 분리. saved → validating → ready 또는 blocked; 변경 시 stale. Export 성공은 별도 결과 이력이며 이후 수정 가능. 저장 실패 이전 revision 유지. 검증은 해당 revision 및 의존성 fingerprint에 결합. 병합/분리/패치 staging 완료 후 저장·등록. 승인 토큰은 대상/변경/입력 revision에 한정, 재사용 및 stale 거부. 필수 오류/미확인 필수 규칙 차단. 경고 확인과 오류 해결 구분.
MB-AC01 명시 저장만 등록, 재시도 중복 없음. MB-AC02 동일 ID 다른 출처 보존 및 충돌 후보 표시. MB-AC03 병합/분리 실패 입력 및 마지막 정상본 불변. MB-AC04 누락 이슈 담당 설정 이동 후 수정·재검증. MB-AC05 필수 의존성 누락/순환 및 미확인 필수 규칙 출력 차단. MB-AC06 스킨 전문 검증 재사용. MB-AC07 수정 후 부모/자식/패치 영향 검증 stale. MB-AC08 직접 Export와 통합 Export 동일 최종 검증. MB-AC09 모드 관리 실제 적용 및 문서 출력 분리. MB-AC10 UI/MCP 권한·revision 동일 적용, 미구현 도구 미노출.
| RecordRef | entity\_type, record\_id, data\_id, source, source\_mod\_id?, revision?; DATA-001 data\_type은 동일 의미의 기존 필드로 매핑, 두 값 불일치 금지 |
| Result | status, data?, evidence\[\], warnings\[\], errors\[\], verification, revision?; status는 ok/partial/error 후보, 검증 상태는 별도 |
| Page | items\[\], total?, next\_cursor?, index\_revision; 안정 정렬과 페이지 중복 방지, 변경 시 재조회 |
| ChangePreview | preview\_id, workspace\_id, base\_revision, changes, conflicts, validation, approval\_scope; 승인 전 저장 금지 |
| IndexService | refresh(scope), get(record\_id), resolve(type,data\_id,source?) | revision/정확 레코드 또는 후보 목록; 임의 Override 금지 |
| WorkspaceService | create/copy, import\_files(paths), preview(changes), apply(preview,revision), save/recover | workspace/ref/revision, 파일별 copied/skipped/conflict/error; Main Content Drop은 보관→편집 복사, 원본 불변 |
| ValidationService | validate(workspace\_id,revision,scope) | 오류/경고/미검증/근거; 필수 오류 또는 미확인 필수 규칙 출력 차단 |
| ModCreationService | preview\_merge(inputs), stage(approved\_plan) | 통합 Workspace 및 의존성/충돌; 최종 출력은 ModExport |
| ModExportService | preview(workspace,revision,destination), export(approved\_preview) | Custom Mod 출력/검증/실패/복구 결과; 별도 승인, 원본 경로 금지 |
| DocumentExportService | preview(dataset,format), export(request) | PPTX/XLSX/DOCX/TXT; 데이터 읽기 전용, PDF/MD 현행 범위 제외 |
| MCP Adapter | list\_tools(), invoke(tool,args,context) | 동일 Backend 결과; 기본 OFF, 권한 범위, 승인/revision 확인, 미구현 미노출 |
오류명 후보: NOT\_FOUND(정확 레코드 없음), AMBIGUOUS(복수 후보), INVALID\_INPUT, INVALID\_PATH, ACCESS\_DENIED, UNSUPPORTED, PARSE\_ERROR, RESOURCE\_MISSING, STALE\_REVISION, CONFLICT, APPROVAL\_REQUIRED, VALIDATION\_FAILED, IO\_ERROR, CANCELLED. 빈 정상 목록은 ok+\[\]; 부분 성공은 partial 및 항목별 상태. 미검증 값은 verification으로 표시하며 정상 수치로 추정하지 않는다. 오류는 code/message\_key/context/retryable 후보로 전달하고 UI가 번역한다. MCP는 절대 경로·세이브·비밀정보 기본 제외. 원본 수정/삭제 및 임의 명령은 모든 호출자에게 금지. UI/MCP 동시 변경은 revision 검사, 동일 승인 요청 중복 적용 방지. 실제 원자성/롤백/저장 방식은 Plan에서 결정.
| COM-AC05 | 원본 쓰기/경로 이탈 요청 | 거부 및 원본 해시 불변 |
| COM-AC06 | Drop 충돌/부분 실패 | 기존 파일 보존, 항목별 결과, 정상본 보호 |
| COM-AC07 | 오래된 revision/중복 승인 | 충돌 거부, 중복 적용 없음 |
| COM-AC08 | 필수 검증 실패/미승인 Export | 출력 차단 |
<mention url="https://app.notion.com/p/418c68f5db4c8120805ec33a3a862dad">DATA-001 — 공통 데이터 모델 — v1.0</mention> / <mention url="https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a">SDD-VIEW-001 — 공통 Viewer 검색·목록·상세 — v1.0</mention> / <mention url="https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79">COMMON-HERO-001 — 영웅 공통 데이터·서비스 설계 — v2.0</mention> / <mention url="https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d">SDD-MCP-001 — 외부 AI 연동 요구사항 — v1.0</mention> / <mention url="https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2">REQ-EDIT-001 — Workspace·Import·Export 요구사항 — v1.0</mention> / <mention url="https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8">REQ-COM-002 — 화면 공통 상태·검색·즐겨찾기 — v1.0</mention>.
미확정: UUID 영속화, cursor 구현, transport/인증, 비동기/캐시/성능, 실제 DD1 Override/loc2/Spine/계산/패키징, Import 부분 실패 롤백, 즐겨찾기 해제 UX. 기존 MCP Plan gate 유지. 신규 논리 계약은 Review 제안이며 사용자 승인 및 기술 검증과 구분.
- Source 변경/Import/Export는 조회 API와 분리한다.
HeroService의 확정안은 API-HERO-001, WorkspaceService의 Import 계약은 FLOW-WORK-001에 둔다. Monster/Curio/Quirk는 공통 데이터 API를 우선 재사용하고 별도 고유 응답 구조가 확인되면 분리한다.

## test
Source: https://app.notion.com/p/41cc68f5db4c81b09533fb6dc500f47c


## 2026-12-03 — 모드 생성 개별 AC 매핑 종료

<mention url="https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351">SDD-MOD-BUILDER-001 — 모드 생성 요구사항 — v1.0</mention> MB-01\~20 → AC-MB-01\~20 전수 매핑 완료(20/20). 정상/실패/예외 기준 및 기존 MB-AC 참조 기록. 모드 생성 Clarify 종료 권장, Plan 착수 가능. 모든 테스트 미실행. 프로젝트 전체의 나머지 Confirmed 24개 SDD 문서 및 참조 원문의 개별 ID 전수 매핑은 이번 모드 생성 범위에서 수행하지 않았으므로 전체 Clarify 종료 판정은 기존 조건부 유지.

## 2026-12-03 — SDD v1 요구사항 단계 종료 판정 (조건부)

FIN-01\~07 처리 결과 DB 28건: Confirmed 25, 후속 범위 Draft 2, 이전 버전 Deprecated 1. 현행 기능 요구사항 기준선 확정 및 Specify/Clarify 조건부 종료 권장, Plan 진입 가능. 개별 ID별 수락 기준 전수 매핑은 미완료로 Plan 진입 시 우선 확인하며 누락 발견 시 해당 요구사항만 재개한다. 실제 기술 검증·구현·테스트는 미완료. 이전 종료 보류 기록은 당시 이력. 사용자 최종 종료 승인 여부는 별도이며 이번 기록은 판정 및 인계 기준이다.

## 2026-12-03 — FIN-03/07 종료 및 인계

사용자 FIN 권장 처리 위임. AC-G01\~15 및 기존 개별 AC를 요구사항 수락 기준으로 채택. MB-01\~20은 API-COM-001의 MB-AC01\~10과 각 행 출력 기준을 함께 적용. 전체 개별 ID별 전수 매핑은 미완료이며 Plan의 추적성 작업으로 인계; 테스트 미실행.

Plan/Verify 인계: 저장/복구/트랜잭션, Parser 형식 및 Override/로드 순서, 실제 게임 규칙 및 의존성, loc2, Spine/FX, 전투 계산, 패키징, UI 반응형/키보드, 문서 템플릿/이미지/확률, MCP 권한/전송, 성능 및 자동화 테스트. 후속 대분류 상세 제외. 이번 대화의 이후 작업은 모드 생성만; 공통 상세 설계는 별도 대화. 요구사항 기준 승인과 전수 추적/구현 검증 완료는 별개.

## 2026-12-03 — SDD v1 공통 수락 기준 및 종료 검사

사용자 권장 처리 위임. 아래 AC-G는 공통 수락 기준 그룹이며 원문 개별 AC를 대체하지 않는다. 전부 미실행. 정상/실패/예외를 포함하고 테스트 상세 케이스는 Plan/Verify에서 작성한다.

| ID | 원문 추적 | 조건 | 기대 결과 |
| --- | --- | --- | --- |
| AC-G01 | CORE/COM-X09 | 원본 조회·편집·출력 | 원본 및 Save 불변, Workspace만 변경 |
| AC-G02 | DS/COM-X01/11 | 복수 출처 및 삭제·실패 | 정상 출처 유지, 오래된 결과·오류 구분 |
| AC-G03 | DATA/COM-X02/03 | 동일 ID·미지원 필드 | 출처별 후보 유지, 원문 보존 |
| AC-G04 | VIEW-COM/COM-X06 | 검색·정렬·Pin | 선택 출처 유지 및 재조회 |
| AC-G05 | NAV/COM-X04/07 | 관계 이동·복귀 | 근거 있는 대상만 이동, 미구현 안내, 이전 상태 복원 |
| AC-G06 | UI | 로딩·빈 결과·오류·종료 | 상태 구분, 미저장 확인, 저장 실패 종료 보류 |
| AC-G07 | HL/HV/HB/HD/HS/HSET | 영웅 6개 소분류 | 원문 AC 적용, 스킬 범위·가상 변경·전용 편집 분리 |
| AC-G08 | CV-01\~15 | 도감 조회 | 실제 필드·출처·관계, 누락/실패 구분 |
| AC-G09 | CSET-001\~024 | 범용 편집 | 전문 설정 중복 없음, 미확인 필수 규칙 출력 차단 |
| AC-G10 | LOC/COM-X05 | 번역 생성·수정 | 보호 토큰·정상 복수 대사 보존, 후보 자동 적용 금지 |
| AC-G11 | WORK/MB-01\~20 | 저장·병합·재검증 | 입력 불변, 정상본 보호, 중복 등록 방지, 변경 후 재검증 |
| AC-G12 | MOD | 설치 모드 관리 | 내부 계획과 실제 적용 구분, 충돌 근거 |
| AC-G13 | DOC-001\~007 | 문서 출력 | PPTX/XLSX/DOCX/TXT, 내용 일관성·한글·누락 표시·실패 보호 |
| AC-G14 | MCP/COM-X10 | 외부 AI | 기본 OFF, 권한 없는 변경 거부, 승인 및 revision 충돌 처리 |
| AC-G15 | COM-X12/TEST | 검증 기록 | ID·입력·기대·실제·증거·결과 기록, 미실행 통과 금지 |

## 종료 판정

범위: 메인 프레임, 데이터 파일 6, 영웅 6, 도감 12, 도구 4, 공통/MCP. 후속 대분류 제외. CL-A01\~07 보완 반영, CL-A08 문서 재검사 대상. 기존 Draft 문서의 전체 승인 및 모든 원문 ID별 AC 전수 매핑은 별도 확인 필요. Plan 준비 가능하나 Specify/Clarify 전체 종료 확정은 보류. 기술 검증/실제 게임/Windows/정량 성능/템플릿 미확정 유지.

## 목적

수락 기준 및 변경 검증에 대한 SDD Specify 기준을 정리한다.

## 요구사항

- 각 기능은 요구사항 ID, 입력, 처리, 출력, 제약, 수락 기준을 갖는다.
- Notion의 Confirmed와 GitHub의 구현·테스트 완료 상태를 구분한다.
- 미확정 사항은 확정된 규칙과 분리하고 차기 버전에서 승인한다.

## 수락 기준 (초안)

- [ ] 구현 결과와 요구사항의 일치 여부를 추적한다.
- [ ] 테스트 근거 없는 구현 완료 판정을 하지 않는다.

## 미확정 / 차기 버전 검토

- 자동화 테스트 범위 및 버전별 승인 절차는 후속 결정

## 승인 및 검증 구분

- 원본 근거의 승인 상태: 검토 필요
- 이 SDD 전환 문서 자체는 Draft v1.0이며 별도 사용자 승인 전까지 Confirmed로 변경하지 않는다.
- 구현 완료와 테스트 통과 여부는 GitHub와 검증 기록을 통해 별도 확인한다.

## 원본 근거

<mention url="https://app.notion.com/p/419c68f5db4c811c8e72da2d4eec454d">프로젝트 가이드 — 문서·개발·AI 협업</mention>

## 변경 이력

- v1.0 (2026-11-18): 기존 프로젝트 요구사항을 SDD 형식으로 최초 이관. 미확정 사항은 보류.


## ui
Source: https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1

| P-01 | 최초 실행 시 자동 탐색 |
| P-02 | Steam/GOG/수동 설치 지원 방향 |
| P-03 | 레지스트리, Steam 라이브러리, 기본 설치 경로 중심 탐색 |
| P-04 | 복수 게임 설치 후보 발견 시 사용자 선택 |
| P-05 | 탐색 실패 시 수동 등록 안내 |
| P-06 | 직접 입력, 폴더 선택, Drag & Drop |
| P-07 | Base Game/Workspace/Export 각 단일, Local Mods/Workshop/User Custom Mods 복수 등록 |
| P-08 | 사용자 요청 시 자동 탐색 재실행 |
| P-09 | 검증 후 적용 버튼으로 저장 |
| P-10 | 필수 폴더 및 실행 파일 기반 설치 검증 |
| P-11 | 모드 파일 및 디렉터리 구조 검증 |
| P-12 | 동일 실제 경로 중복 등록 차단 |
| P-13 | 상하위 중첩 충돌 검사 및 중복 탐색 방지 |
| P-14 | 경로별 필요 읽기/쓰기 권한 검사 |
| P-15 | 폴더 소실 시 등록값 유지 및 오류 표시 |
| P-16 | 재검사 성공 시 정상 상태 복원 |
| P-17 | 빈 모드 폴더 등록 허용, 0개 표시 |
| P-18 | 미존재 Workspace/Export 폴더는 사용자 확인 후 생성 |
| P-19 | Symlink/Junction 실제 경로 검증 및 허용 범위 탈출 차단 |
| P-20 | 변경 출처만 재탐색 및 인덱스 갱신 |
| P-21 | 경로 삭제는 등록 정보만 제거 |
| P-22 | 게임 경로 변경 시 기존 Workspace 유지 |
| P-23 | Workspace 변경 시 기존 파일 유지/이동/취소 선택 |
| P-24 | Export 변경 시 기존 결과물 유지, 이후 새 경로 사용 |
| P-25 | 저장/Export 진행 중 관련 경로 변경 제한 |
| P-26 | 확인 후 기본 경로 복원, 실제 파일 유지 |
| P-27 | OS 파일 탐색기로 경로 열기 |
| P-28 | DDTools 및 SkinPacker 실제 소스의 경로 탐색 알고리즘 분석 후 재사용 |
| P-29 | 게임/모드 경로 미등록·오류에도 프로그램 실행 및 접근 보장 |
| P-30 | 오류 경로에 의존하는 기능만 제한, 정상 출처 및 독립 기능 유지 |
| P-31 | 사용 중 자동 재탐색 및 수동 등록으로 복구 가능 |
| P-32 | 공통 경로 탐색 서비스로 통합, Viewer별 중복 탐색 금지 |
| W-01 | Workspace 경로는 CFG-02 단일 설정 참조, 기본 프로그램 폴더 Workspace/. 이 화면에서 경로 확인 및 경로 설정 이동 |
| W-02 | 원본은 읽기 전용. 모든 편집은 작업 복사본 또는 Workspace 신규 데이터에서만 |
| W-03 | 프로젝트별 독립 작업 디렉터리 및 고유 ID, 원본 출처/ID/파일 상대경로 연결 보존 |
| W-04 | 기존 복사본 발견 시 기존 열기/별도 작업 복사본 생성/취소. 묵시적 덮어쓰기 금지 |
| W-05 | 자동 저장 활성 기본. 기본 주기 5분, 선택 1/3/5/10/15분 및 비활성 |
| W-06 | 자동 저장 대상은 변경된 작업 데이터의 별도 복구 초안. 명시적 저장본 및 Export 결과에 덮어쓰지 않음 |
| W-07 | 자동 저장과 수동 저장 구분 표시. 복구 초안 존재만으로 저장 필요 상태 해제 금지 |
| W-08 | 수동 저장은 검증 후 작업본에 반영, 성공한 경우에만 해당 변경의 dirty 상태 해제 |
| W-09 | 저장 실패 시 미저장 변경 유지, 재시도/경로 확인 안내, 마지막 정상 저장본 보호 |
| W-10 | 작업 파일 저장 전 임시 파일/검증/안전 교체. 여러 파일 작업 중 실패 시 복구 가능한 상태 보존 |
| W-11 | 저장 중 동시 쓰기 충돌 차단, 프로젝트 단위 작업 잠금. 다른 프로젝트 읽기 및 독립 작업 허용 |
| W-12 | 비정상 종료 후 복구 초안 감지, 복구/기존 저장본 열기/나중에 선택. 묵시적 덮어쓰기 금지 |
| W-13 | 복구 초안 삭제는 명시적 확인. 정상 저장 성공 시 해당 변경을 포함하는 오래된 초안만 안전 정리 |
| W-14 | 자동 백업 기본 활성, 성공적인 명시 저장 전 이전 정상본 보존 |
| W-15 | 자동 백업 프로젝트별 최근 10개 기본, 5/10/20 선택. 정상 저장본 및 사용자가 별도 보관한 백업 제외 |
| W-16 | 백업 복원 전 현재 작업본 보호, 미저장 변경 확인. 복원 결과를 새 작업 상태로 표시 |
| W-17 | 원본 변경 감지 시 알림 및 비교 제공, 작업본 자동 덮어쓰기/자동 재병합 금지 |
| W-18 | 원본 사라져도 작업본 유지. 원본 연결 누락 표시, 가능한 편집/저장 유지 |
| W-19 | 프로젝트 변경·닫기 시 미저장 변경 저장/폐기/취소, 일반 Viewer 이동은 미저장 상태 보존 |
| W-20 | 프로그램 종료는 T-11 준수. 저장/Export 실패 시 종료 중단, 안전한 취소만 허용 |
| W-21 | Workspace 삭제는 프로젝트 이름/대상/영향 확인 후 해당 작업 데이터만 처리. 원본 및 Export 결과는 삭제하지 않음 |
| W-22 | Workspace 경로 변경 시 P-23 유지/이동/취소. 이동은 대상 권한·용량·충돌 검증 및 복사 검증 후 전환, 실패 시 기존 경로 유지 |
| W-23 | Workspace 저장 및 모드 Export는 독립. 최초 성공 Export만 완료 집계, 후속 수정/실패/결과 삭제에도 완료 상태 유지 |
| W-24 | Export 대상은 명시적으로 저장 및 검증된 작업 상태. 미저장 변경이 있으면 저장 후 진행/취소 선택 |
| W-25 | Workspace 오류는 해당 작업만 제한, 홈/설정/다른 정상 데이터 조회 유지 |
| W-26 | 설정 적용/초기화는 사용자 작업본·백업·Export 결과 삭제를 유발하지 않음. 경로 기본값 변경은 P-23/26 준수 |

## Trace candidates (not new approved AC)
| Source IDs | Existing AC | Candidate case |
|---|---|---|
| READ-001 | AC-G01 / COM-AC05 | Four original sources and Save unchanged before/after edits; reject path escape |
| WRITE-001 / W-01~26 | AC-G11 / COM-AC05/07 | Explicit save creates revision; failure preserves last good and dirty changes; recovery draft not registered |
| IMP-001~005 | COM-AC06 | Drop file/folder; archive copy then edit copy; original unchanged; navigate only to supported editor |
| IMP-006 | COM-AC06 | Index and Viewer refresh after import; index failure visible, recovery policy pending |
| IMP-007 | COM-AC06 | Existing file retained, incoming skipped, per-item notice |
| MB-01/03/13/20 | MB-AC01/03/07 | Explicit save registration idempotent, merge new workspace, restore new revision, validation stale after change |
| EXPORT-001 / MB-15/16 | COM-AC08 / MB-AC05/08 | Preview destination/files/validation, reject stale or unapproved export, preserve previous good output |
| EXPORT-001 document branch | COM-AC11 | PPTX/XLSX/DOCX/TXT separate from Custom Mod |
## Open issues
- W-01 default program-folder Workspace vs ENV-06 user-data/external path proposal: unresolved; no original overlap.
- Legacy import target selector superseded for Main Content Drop by archive then workspace; internal call may remain. Multiple-file navigation, partial failure, rollback and archive collisions need design.
- Save is read-only; User Custom archive creation is controlled copy, not permission to edit existing originals.
- Recovery draft vs explicit save vs completed/exported state distinct. Storage engine, atomic commit, crash recovery, retention, concurrency, index refresh failure and approval token persistence pending.
- CSET references retained as historical/shared contract, standalone Codex v2 must not be mandatory. Unsupported editor routing needs approval.
- Actual DD1 metadata, project.xml/modfiles.txt, file registration, dependency/load order, package recognition unverified. Mandatory unknown rules block export.
- No new confirmed omission; full historical comparison pending. No actual file operations or tests performed.
