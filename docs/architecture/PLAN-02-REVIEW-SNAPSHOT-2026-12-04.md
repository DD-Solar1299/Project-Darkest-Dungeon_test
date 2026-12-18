# PLAN-02 — Architecture review snapshot (2026-12-04)

Notion remains authoritative. Documentation snapshot only; not implementation or closure evidence. PLAN-02 remains open until explicit user instruction. 02-05–08 reviewed but final confirmation deferred; 02-09 partial; 02-10 pending. All seven risks OPEN. No tests run for this documentation change.

## PLAN-02 — 공통 아키텍처 설계 작업 계획

Source: https://app.notion.com/p/42cc68f5db4c81a09e92e89e1ba9928e

상태: 진행 중 / 전체 완료 처리 보류. 사용자 검토 기록 (2026-12-04): 02-05\~09 검토 완료. 02-05\~08 최종 확정 보류, 02-09 잔여 의미 검토 필요, 02-10 최종 검증 대기. 모든 잔여 작업이 끝나더라도 사용자 명시적 완료 지시 전 PLAN-02 종료 금지. 기존 02-01\~04 완료 유지.

## 기준

[PLAN-01 문서 보완 최종 종료 검토본](https://app.notion.com/p/42cc68f5db4c81398c71e1a73bd57bf6) 및 [PLAN-01 — 목표·요구사항 역색인](https://app.notion.com/p/42cc68f5db4c817c93a5d059298e752d). 원본 및 Save 읽기 전용, Workspace Copy만 수정, Custom Mod Export 분리. V1 범위 유지.

## 계층

Presentation → Application → Domain → Infrastructure → Data Sources (논리 분류이며 코드 의존 방향은 04에서 확정).

- Presentation: AppShell, Viewer UI, 공통 컴포넌트, 도구 화면
- Application: Viewer, Mod Manager, Mod Creator, Localization, Search/Navigation/Favorites/Settings
- Domain: Entity, Relation, Game Rules, Validation
- Infrastructure: Scanner/Parser, Repository/Index, Resource/Spine, Workspace/Export, Worker/Logging
- Data Sources: Base Game, Local Mods, Steam Workshop, User Custom Mods

## 작업 목록

| ID | 작업 | 종료 기준 | 상태 |
| --- | --- | --- | --- |
| PLAN-02-01 | 기존 아키텍처 조사 | 원문·코드 경로·재사용 후보와 미확인 사항 기록 | 완료 |
| PLAN-02-02 | 시스템 계층 설계 | 계층 경계 및 구조도 | 완료 |
| PLAN-02-03 | 모듈 책임 정의 | 책임·입출력·소유권 매트릭스 | 완료 |
| PLAN-02-04 | 의존성 설계 | 허용/금지 의존성과 순환 검사 기준 | 완료 |
| PLAN-02-05 | 기존 코드 이관 설계 | 재사용/수정/신규/제외 및 근거 | 사용자 검토 완료 / 최종 확정 보류 |
| PLAN-02-06 | 오류 처리 설계 | 오류 분류·전달·복구 정책 | 사용자 검토 완료 / 최종 확정 보류 |
| PLAN-02-07 | 스레드 및 작업 처리 | UI/worker 경계·취소·동시성 정책 | 사용자 검토 완료 / 최종 확정 보류 |
| PLAN-02-08 | 데이터 보호 설계 | 원본/Save 보호 및 쓰기 경계 | 사용자 검토 완료 / 최종 확정 보류 |
| PLAN-02-09 | 요구사항 연결 | PLAN-01 ID와 모듈 매핑 및 미해결 항목 | 부분 완료 / 사용자 검토 완료 / 의미 검토 필요 |
| PLAN-02-10 | 최종 검증 | 구조·책임·의존성 검토 및 후속 인계 | 대기 |

## 조사 범위

SDD-CORE-001, API-COM-001, DATA-001/002, GitHub main 및 [AGENTS.md](http://AGENTS.md), DDTools/SkinPacker 소스, Hero Viewer 인터페이스 자료, PLAN-01 인벤토리.

## 검증 및 인계

기술 위험 7개는 OPEN 유지. PLAN-03\~05는 의존성에 따라 병행 가능하며 PLAN-06 이후 쓰기 기능은 보호 계약 선행. Notion 설계 원본, GitHub 기술 계약 및 구현 증거. 실제 코드 변경 및 실행 검증은 이 계획 등록에서 수행하지 않음.

[PLAN-02-01 — 기존 아키텍처 조사 보고서 v1.0](https://app.notion.com/p/42cc68f5db4c81539a23ff27600bbb5d)

[PLAN-02-02 — 시스템 계층 설계 v1.0](https://app.notion.com/p/42cc68f5db4c8101865fd736a6b29421)

[PLAN-02-03 — 모듈 책임 정의 v1.0](https://app.notion.com/p/42cc68f5db4c8179ab63ccd03a317b53)

[PLAN-02-04 — 의존성 설계 v1.0](https://app.notion.com/p/42cc68f5db4c81caa96ae875a181ecb7)

[PLAN-02-05 — 기존 코드 이관 설계 v0.1](https://app.notion.com/p/42cc68f5db4c81e4b0dbf664f43abd6c)

[PLAN-02-06 — 오류 처리 설계 v0.1](https://app.notion.com/p/42cc68f5db4c818cb5b9d8f476fc5a58)

[PLAN-02-07 — 스레드 및 작업 처리 v0.1](https://app.notion.com/p/42cc68f5db4c8154acdaf71c45d6770f)

[PLAN-02-08 — 데이터 보호 설계 v0.1](https://app.notion.com/p/42cc68f5db4c8121812ec5cb64545cc1)

[PLAN-02-09 — 요구사항 연결 v0.1](https://app.notion.com/p/42cc68f5db4c81059a22d57933b43752)

---

## PLAN-02-01 — 기존 아키텍처 조사 보고서 v1.0

Source: https://app.notion.com/p/42cc68f5db4c81539a23ff27600bbb5d

상태: 조사 완료 / 구현 검증 미완료. 기술 위험 7개 OPEN.

## 근거

SDD-CORE-001, API-COM-001, DATA-001/002, [ENV-06-LAYOUT.md](http://ENV-06-LAYOUT.md), GitHub main 주요 소스 16개, Hero Viewer 인터페이스 자료, 사용자 제공 Codex 보고서 [ENV-06-DD1-TECHNICAL-VERIFICATION.md](http://ENV-06-DD1-TECHNICAL-VERIFICATION.md) 및 [PLAN-02-01-REFERENCE-SOURCE-AUDIT.md](http://PLAN-02-01-REFERENCE-SOURCE-AUDIT.md). 첨부 원문은 대화 자료이며 이 페이지에 파일 자체를 첨부하지 않음.

## 조사 결과

기존 모델 5개, 경로 등록 및 FileLoader 부분 구현, Darkest/Spine parser·Normalizer·Index·Hero/Workspace 서비스 스텁, Qt bootstrap 환경 확인용. 기존 테스트 5개 모델 및 4개 미구현 확인. 이번 ChatGPT 검토는 정적 검토.<br />Codex: Python 3.14.7 소스 컴파일 43/43, 격리 테스트 93/93 (15+26+52). 목표 Qt/Python 조합, GUI, 실제 게임, 배포 미검증. 게임 설치 트리 18,604개 및 Workshop 26,562개 파일, project.xml 92/93 파싱, modfiles 15,869 일치/61 크기 차이/5 누락. SQLite WAL 격리 프로브 성공, 전체 Workspace 복구 미검증.

## 외부 소스 분류

32개 조사 행: REUSE 0, ADAPT 7 (DD-01/02/12/13/14, SP-01, IO-01), REFERENCE 18, REPLACE 4, HOLD 3. 코드 이관 허가 미확인, 스킨 독립 구현. 기존 ENV-06 구조 유지.

## 발견 사항 및 인계

| ID | 발견 사항 | 후속 |
| --- | --- | --- |
| ARCH-F01 | 기존/신규 구조 병존 | PLAN-02-05 |
| ARCH-F02 | 경로 탐색 중복 | PLAN-02-03/05 |
| ARCH-F03 | HeroData 경계 | PLAN-02-03 |
| ARCH-F04 | 서비스/파서/인덱스 분리 | PLAN-02-04 |
| ARCH-F05 | Runtime 미검증 | PLAN-03/07 |
| ARCH-F06 | 구형 User Custom 쓰기 정책 | PLAN-02-08 |
| ARCH-F07 | RecordID 지속성 | PLAN-03 |
| ARCH-F08 | 오류/스레드 | PLAN-02-06/07 |
| ARCH-F09 | 라이선스 | PLAN-02-05 |
| ARCH-F10 | 환경과 기능 수락 구분 | PLAN-02-10 |
| ARCH-F11 | UUID 재스캔 | PLAN-03 |
| ARCH-F12 | SourceID/Save 구분 | PLAN-03 |
| ARCH-F13 | FileRef 검증 | PLAN-02/03 |
| ARCH-F14 | 빈 Evidence 검증 통과 | PLAN-03 |
| ARCH-F15 | 경로 중복/중첩 | PLAN-03 |
| ARCH-F16 | 인코딩 치환 | PLAN-02/03 |
| ARCH-F17 | 임시 A-D 스킨 선택 | PLAN-03/07 |
| ARCH-F18 | SQLite 스텁 | PLAN-03 |
| ARCH-F19 | DataID 조회 모호성 | PLAN-04 |
| ARCH-F20 | Workspace 보호 미구현 | PLAN-06 |
| ARCH-F21 | 미구현 테스트 | PLAN-02-10 |
| ARCH-F22 | import 경로 병존 | PLAN-02-05 |
| ARCH-F23 | 비숫자 Workshop/중첩 DLC | PLAN-03 |
| ARCH-F24 | 게시 ID/폴더명 불일치 | PLAN-03 |
| ARCH-F25 | manifest 불일치 | PLAN-03/08 |
| ARCH-F26 | 반복 필드/파싱 오류 | PLAN-03 |
| ARCH-F27 | 문자열 참조와 직접 관계 | PLAN-03/04 |
| ARCH-F28 | LOC2 미검증 | PLAN-03/08 |
| ARCH-F29 | 로드 순서 미검증 | PLAN-03/08 |
| ARCH-F30 | E-Z 슬롯 엔진 한도 미검증 | PLAN-07 |
| ARCH-F31 | FX 세트 호환성 | PLAN-07 |
| ARCH-F32 | 설치 경로 쓰기 충돌 | PLAN-02-08/06 |
| ARCH-F33 | 캐시 최신성 | PLAN-03 |
| ARCH-F34 | 코드 이관 허가 | PLAN-02-05 |
| ARCH-F35 | 목표 환경/배포 | PLAN-02-10 |
| ARCH-F36 | 번역 도구 소스 미확보 | PLAN-08 |
| ARCH-F37 | Save 디코딩 | PLAN-03/07 |
| ARCH-F38 | Workspace 복구/동시성 | PLAN-06 |

## 종료 판정

조사 범위 완료. 발견 사항은 중복 가능한 근거이며 독립 위험 수가 아님. RISK-IDENTITY/RUNTIME/LOC2/WRITE/PACKAGE/LOADORDER/SAVE 모두 OPEN. PLAN-02-02 진행 가능. 코드 변경 없음.

---

## PLAN-02-02 — 시스템 계층 설계 v1.0

Source: https://app.notion.com/p/42cc68f5db4c8101865fd736a6b29421

상태: Confirmed / 사용자 승인 (2026-12-04). 구현 검증 미완료. 승인된 5계층 논리 구조를 구체화하며 코드 의존성은 PLAN-02-04에서 확정.

## 계층 경계

| 계층 | 책임 | 금지 |
| --- | --- | --- |
| Presentation | AppShell, Viewer, 도구 화면, Qt 재생 표시, 사용자 입력 | 원본 쓰기, 직접 SQL/파싱, 게임 규칙 추정 |
| Application | Viewer, Mod Management, Mod Creation, Localization, Search, Navigation, Favorite/Pin, Settings, Document Export, 작업 조율 | UI 구현, 직접 파일 쓰기 우회 |
| Domain | Entity, Relation, Game Rules, Validation 정책, ID/출처/revision 의미 | Qt, SQLite, 파일시스템 의존 |
| Infrastructure | Discovery, Scanner, Parser, Normalization 구현, Index, Localization 저장/파싱, Resources, Workspace, Export, Runtime metadata, Worker/Logging, MCP adapter | UI 직접 조작, 검증되지 않은 게임 규칙 확정 |
| Data Sources | Base Game/DLC, Local Mods, Steam Workshop, User Custom Mods, 별도 읽기 전용 Save 참조 | 원본 변경 |

## 논리 구조도

```javascript
Presentation (Qt UI / playback)
           ↕ shared contracts
Application (use cases / common services)
           ↕ domain models / policies
Domain (entities / rules / validation)
           ↕ logical interaction, not imports
Infrastructure (adapters / persistence / workers)
           ↕ read-only access
Data Sources (originals / Save)

Infrastructure Workspace → Validation → Export
              ↓                        ↓
       Workspace Copy            Custom Mod output
```

Shared models/contracts/errors는 계층 간 공통 계약이며 별도 업무 계층이 아니다. bootstrap은 구성 연결점. ENV-06 패키지 구조 유지, 물리적 domain 폴더 신설 여부 미결.

## 데이터 흐름

- 조회: Source 등록 → Scanner → Parser/Localization/Resource → Normalization → Index/Relation → Application → UI. Evidence와 revision 유지, 복수 출처 보존.
- 편집: UI → Application → Workspace Copy → Validation → revision commit → Index refresh. 원본 및 Save 변경 금지.
- 출력: 승인된 Workspace revision → Validation → Export → 분리된 Custom Mod 출력. 설치/활성화 자동화 확정 아님.
- 재생: Resource metadata/파일 참조 → frontend runtime adapter → 화면. 런타임 엔진 미선정.
- MCP: 기본 OFF, 활성 시 공통 서비스 경유, 읽기 범위 제한, 쓰기/Export 별도 승인. UI나 저장소 우회 금지.

## 설계 제안 및 미결

모듈러 단일 데스크톱 앱을 확정, 별도 서버/마이크로서비스 도입하지 않음. 논리 Domain과 물리 backend/shared 배치는 02-03/04에서 결정. Save는 4개 모드 출처 우선순위에 포함하지 않음. 게임 override/로드 순서, LOC2, Spine, Workspace 복구는 검증 전 확정 금지. 7개 위험 OPEN.

## 종료 기준

5계층 책임 및 경계, 읽기/쓰기/출력/재생/MCP 흐름, ENV-06 정합성 검토. 사용자 승인으로 설계 단계 완료. 다음 02-03 책임·입출력·소유권 매트릭스.

---

## PLAN-02-03 — 모듈 책임 정의 v1.0

Source: https://app.notion.com/p/42cc68f5db4c8179ab63ccd03a317b53

상태: Confirmed / 사용자 승인 (2026-12-04). 구현 검증 미완료. 논리 모듈 책임 설계이며 클래스·파일 수 확정 아님.

## 기준

[PLAN-02-02 — 시스템 계층 설계 v1.0](https://app.notion.com/p/42cc68f5db4c8101865fd736a6b29421), [API-COM-001 — 공통 Viewer Service 계약 — v1.0](https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def), [PLAN-02-01 — 기존 아키텍처 조사 보고서 v1.0](https://app.notion.com/p/42cc68f5db4c81539a23ff27600bbb5d). ENV-06 구조 유지. 호출 대상은 논리 협력 대상이며 import 허용표가 아님.

## 책임 매트릭스

| ID | 모듈 | 책임 | 입력 | 출력 | 소유권 | 협력 대상 | 금지 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P01 | AppShell / Components | UI 상태·공통 화면 | 사용자 입력 / DTO | 화면·이벤트 | 일시적 UI 상태 | Application 계약 | SQL·원본 접근 |
| P02 | Viewer / Tool Views | 기능별 화면 | Query·Result | 목록·상세·요청 | 화면 상태 | Viewer/각 Tool 서비스 | 파서·저장 구현 |
| P03 | Runtime Adapter | 재생·해제 | ResourceRef·재생 명령 | 프레임·재생 상태 | 재생 세션 | Resource 계약 | 스킨 규칙·원본 쓰기 |
| A01 | SourceService | 출처 등록·검증 조율 | 경로·유형 | SourceRef·상태 | 등록 정책 | Discovery/Settings | 원본 수정 |
| A02 | ScannerService | 스캔 요청 조율 | SourceRef | 목록·진행·오류 | 작업 요청 | Scanner/Worker | 직접 파싱 |
| A03 | ParserService | 파싱 요청 계약 | FileRef | raw·후보·근거 | 파싱 결과 계약 | Parser | 추측 값 생성 |
| A04 | IndexService | 갱신·정확 조회 | scope·RecordRef | revision·후보 | 조회 계약 | Index/Normalization | 임의 override |
| A05 | SearchService | 범위별 검색 | Query | Page | 검색 정책 | Index/Localization | 별도 원본 스캔 |
| A06 | ViewerService / Hero | 목록·상세 projection 및 영웅 기능 조율 | RecordRef·filter | DTO·지원 상태 | projection | Index/Relation/Resource/Localization | 직접 SQL·쓰기 |
| A07 | LocalizationService | 문자열 해석·번역 작업 조율 | RecordRef·언어 | 값·언어·근거·fallback | fallback 정책 | Localization adapter/Workspace | UI 번역 혼합·원본 쓰기 |
| A08 | RelationService | 직접·역참조 조회 | RecordRef·방향 | RelationRef·Evidence | 조회 계약 | Relation store | 추론을 확정 관계로 저장 |
| A09 | NavigationService | UI route·복귀 결정 | RecordRef·context | route·미지원 사유 | navigation context | Route registry | MCP 화면 이동 |
| A10 | FavoriteService / Pin | 등록·해제·고정 조율 | target·view | 목록·상태 | 즐겨찾기/Pin 정책 | 설정 저장 adapter | 게임 데이터 수정 |
| A11 | SettingsService | 설정 검증·적용 | section·patch | 설정·적용 결과 | 설정 정책 | Settings adapter | 비밀정보 노출 |
| A12 | ResourceService | 리소스 해석 계약 | FileRef·action·skin | 리소스 세트·지원 상태 | 리소스 조회 계약 | Resource resolver | 재생 직접 구현 |
| A13 | WorkspaceService | 복사·편집·저장·복구 조율 | 파일·preview·revision | WorkspaceRef·항목 결과 | 편집 승인 및 revision 계약 | Workspace adapter/Validation | 원본 쓰기 |
| A14 | ValidationService | 검증 실행·보고 | workspace·revision·scope | ValidationReport | 검증 보고 계약 | Domain rules/Index/Workspace | 오류 무시 출력 |
| A15 | ModManagementService | 목록·diff·충돌·내부 순서 계획 | source·filter | 비교·후보·계획 | 관리 계획 | Index/Relation | 게임 적용·자동 병합 확정 |
| A16 | ModCreationService | 구성·병합 계획·승인 staging | inputs·approved plan | composition·WorkspaceRef | 구성/병합 계획 | Workspace/Validation/Relation | 별도 ModBuilderService·직접 쓰기 |
| A17 | ModExportService | 출력 preview·승인 조율 | WorkspaceRef·report·destination | 출력 결과 | 출력 승인 계약 | Validation/Export adapter | 원본 경로 출력 |
| A18 | DocumentExportService | 문서 출력 조율 | dataset·format | PPTX/XLSX/DOCX/TXT | 문서 요청 | Viewer/Document writer | 게임 수정·PDF/MD 범위 확대 |
| A19 | DiagnosticsService | 오류 조회·기록 계약 | event·scope | 진단 결과 | 진단 정책 | Logging | 민감정보 노출 |
| D01 | Entity / Identity | ID·출처·revision 의미 | raw 후보 | 정규 모델 | 모델 불변조건 | 순수 모델 | Qt/SQL/IO |
| D02 | Relation / Evidence | 관계 의미·근거 구분 | 참조 후보 | 관계 모델 | 관계 규칙 | 순수 모델 | 근거 없는 확정 |
| D03 | Game Rules / Validation Policy | 검증된 게임 규칙·검증 판정 | 모델·규칙 | issue·판정 | 규칙 | 순수 모델 | 미검증 규칙 확정 |
| I01 | Discovery | 경로 탐색·정규화 | 설정·Steam 정보 | 후보 경로 | 탐색 결과 | OS/파일시스템 읽기 | 등록 정책 중복 |
| I02 | Scanner | 파일 열거·manifest 비교 | SourceRef | FileRef·오류 | 스캔 snapshot | 파일시스템 읽기 | 원본 수정 |
| I03 | Parser | 형식별 원문 파싱 | FileRef | raw·후보·진단 | 파싱 결과 | FileLoader | 게임 규칙 추정 |
| I04 | Normalization | 후보를 공통 모델로 변환 | 파싱 결과 | DataRecord·Evidence | 변환 결과 | Domain models | 임의 병합 |
| I05 | Index / Relation Store | SQLite 저장·조회·관계 인덱스 | 정규 레코드·관계 | snapshot·조회 결과 | 파생 인덱스 | SQLite | 원본 권위 대체 |
| I06 | Localization Adapter | XML/LOC/LOC2 읽기·지원 상태 | FileRef | 문자열 후보 | 파생 문자열 | Parser/파일 읽기 | fallback 정책 중복 |
| I07 | Resource Resolver / Runtime Metadata | 리소스 세트 탐색·메타데이터 | FileRef·skin | SKEL/Atlas/PNG/FX refs | 리소스 메타데이터 | 파일 읽기 | UI 재생 |
| I08 | Workspace Adapter | 편집 파일·revision 저장·복구 | 승인 변경·expected revision | commit·복구 결과 | Workspace 실제 저장 | 보호 경계/파일·DB | 원본/Save 쓰기 |
| I09 | Mod Export Adapter | 검증된 출력 생성 | 승인 요청·snapshot | 출력 파일·결과 | 출력 디렉터리 | 보호 경계 | 설치 경로 쓰기 |
| I10 | Document Writer | 지원 형식 직렬화 | dataset·format | 문서 파일 | 문서 출력 | 파일 writer | 게임 데이터 변경 |
| I11 | Settings / Favorite Store | 앱 설정·즐겨찾기 저장 | 검증된 상태 | 저장 결과 | 앱 전용 설정 | 앱 데이터 경로 | 게임 경로 쓰기 |
| I12 | Worker / Logging | 작업 실행·취소·진단 저장 | 작업·event | 진행·결과·로그 | 작업 수명/로그 | OS/실행 환경 | UI 직접 변경 |
| I13 | MCP Adapter | 외부 호출 권한·변환 | tool·args·context | 공통 Result | 연결/권한 상태 | Application 계약 | 직접 DB/파일·임의 명령 |
| S01 | Data Sources | 원본 및 Save 참조 | 등록된 경로 | 읽기 데이터 | 외부 원본 | 읽기 전용 | 모든 쓰기 |
| X01 | Shared / Bootstrap | 공통 계약 및 구성 연결 | 설정·구현체 | DTO/Protocol·연결 | 계약/구성 | 조립 시 구현체 | 업무 로직·저장 |

## 책임 충돌 방지

서비스는 유스케이스 및 계약, adapter는 기술 구현. 별도 서비스와 adapter가 반드시 별도 클래스여야 하는 것은 아니다. Relation 규칙/조회/저장, Localization fallback/파싱, Validation 정책/실행, Resource 해석/재생, Workspace 승인/저장을 구분한다. ModBuilder는 ModCreation의 UI 별칭. Hero List/Viewer/Build/Codex/Skin/Settings는 기존 기능 범위를 유지하며 공통 서비스를 재사용한다. 원본은 외부 권위 데이터, Index는 재생성 가능한 파생 데이터, Workspace는 편집 권위 데이터, Export는 결과물. 앱 설정/로그/문서 출력은 게임 편집과 별도 보호 경계.

## 계약 및 검증

RecordRef/SourceRef/FileRef/Query/Result/Page/ChangePreview/NavigationContext/Evidence 공통 사용. 선택 언어→참조 언어→영어→DataID. 누락/오류/미지원 구분, 복수 출처 후보 유지. COM-AC01\~12 유지, 모두 미실행. API-COM-001 20개 서비스 책임 모두 포함(A01\~19 및 I13). 나머지는 논리 지원 모듈. 상세 시그니처 PLAN-04, import 및 순환 PLAN-02-04, 물리 이관 PLAN-02-05, 오류/작업/보호 PLAN-02-06\~08, 요구사항 ID 전수 연결 PLAN-02-09. 기술 위험 7개 OPEN. 신규 패키지나 의존성 확정 없음.

## 종료 기준

모듈 책임·입출력·소유권·협력·금지 정의, 공통 서비스 누락 및 중복 검토, 사용자 승인.

---

## PLAN-02-04 — 의존성 설계 v1.0

Source: https://app.notion.com/p/42cc68f5db4c81caa96ae875a181ecb7

상태: Confirmed / 사용자 승인 (2026-12-04). 02-03 승인 책임 단위 기반. 실제 코드 검사 미실행.

## 근거

[PLAN-02-03 — 모듈 책임 정의 v1.0](https://app.notion.com/p/42cc68f5db4c8179ab63ccd03a317b53), [PLAN-02-02 — 시스템 계층 설계 v1.0](https://app.notion.com/p/42cc68f5db4c8101865fd736a6b29421), [ENV-06](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/main/docs/architecture/ENV-06-LAYOUT.md).

## DEP-01 코드 import 허용표

| 호출자 | 허용 import | 금지 |
| --- | --- | --- |
| frontend | shared.models/contracts/errors, frontend 내부 공개 UI 계약, Qt | backend 전체, bootstrap, SQL/파서/저장 |
| [backend.services](http://backend.services) 및 workspace/validation/export의 응용 조율부 | shared, 순수 domain 정책, 같은 계층 공개 계약 | frontend, 구체 adapter 직접 생성, bootstrap |
| 순수 domain | 순수 shared 모델 및 정책, 표준 라이브러리의 순수 기능 | Qt/SQLite/IO/서비스/adapter |
| backend 기술 adapter | shared, 순수 domain, 승인된 하위 기술 helper | frontend, 응용 구현체, bootstrap |
| backend.mcp | shared 공개 서비스 계약 | frontend, DB/파일 직접 접근, 응용 구현체 import |
| shared | 표준 라이브러리 순수 기능, shared 내부 단방향 | frontend/backend/Qt/SQLite |
| bootstrap | 모든 필요한 구체 구현 및 계약 | 업무 로직, 저장 직접 처리 |
| <b>main</b> | bootstrap 및 실행 진입 | 업무 로직 |
| Shared models → contracts 방향 금지; contracts는 models/errors 사용 가능. errors는 models/contracts 역참조 금지. Domain 물리 배치는 ENV-06 내 순수 모듈로 유지하는 후보이며 02-05에서 경로 확정. 혼합 패키지 내 응용부와 adapter에도 동일 규칙 적용. X01은 shared와 bootstrap을 검사 시 별개 노드로 분리. |  |  |

## DEP-02 논리 호출 허용 목록

아래는 직접 협력 후보 allowlist. 미기재 호출은 기본 금지, 변경은 설계 검토. 공통 DTO/오류 및 주입된 진단/작업 계약 사용은 별도 공통 규칙이며 업무 서비스 역호출 금지. S01은 import 대상이 아닌 읽기 자원. X01은 구성 예외로 별도 검사.

| ID | 직접 협력 대상 |
| --- | --- |
| P01 | A01, A02, A05, A09, A10, A11, A19 |
| P02 | P03, A05, A06, A07, A08, A09, A10, A11, A12, A13, A14, A15, A16, A17, A18 |
| P03 | A12 |
| A01 | I01, A11 |
| A02 | I02, I12 |
| A03 | I03 |
| A04 | A02, A03, I04, I05, I06, I07, I12 |
| A05 | A04, A07 |
| A06 | A04, A08, A12, A07, D03 |
| A07 | I06, A13, I05 |
| A08 | I05, D02 |
| A09 | 없음 / 공통 계약만 |
| A10 | I11 |
| A11 | I11 |
| A12 | I07, D03 |
| A13 | I08, A14, A04 |
| A14 | D03, I05, I08 |
| A15 | A04, A08 |
| A16 | A13, A14, A08 |
| A17 | A14, I08, I09 |
| A18 | A06, I10 |
| A19 | I12 |
| D01 | 없음 / 공통 계약만 |
| D02 | D01 |
| D03 | D01, D02 |
| I01 | S01 |
| I02 | S01 |
| I03 | S01 |
| I04 | D01, D02 |
| I05 | D01, D02 |
| I06 | I03 |
| I07 | S01 |
| I08 | D01 |
| I09 | D01 |
| I10 | 없음 / 공통 계약만 |
| I11 | 없음 / 공통 계약만 |
| I12 | 없음 / 공통 계약만 |
| I13 | A01, A02, A04, A05, A06, A07, A08, A12, A13, A14, A15, A16, A17, A18, A19 |
| S01 | 없음 / 공통 계약만 |
| X01 | 없음 / 공통 계약만 |
| P01/P02의 화면 협력은 frontend 내부 공개 컴포넌트 계약으로만 추가 허용. A09 route registry는 주입된 순수 route metadata; UI 이동은 frontend. A14는 I08 읽기 snapshot 계약만 사용, A13 역호출 금지. A04는 committed snapshot 기반 갱신, A13 역호출 금지. A07 번역 변경은 A13 승인 경유. I13 목록은 최대 후보이며 실제 노출은 승인된 capability만, Save/절대경로/비밀 기본 제외, 쓰기/Export 별도 승인. A01/A02 등 상태 변경도 권한 검사. I08/I09/I10/I11/I12/I05의 쓰기는 각각 허용된 분리 경로만; 공통 경로 보호 정책은 02-08. |  |

## DEP-03 DI 및 실행 흐름

Bootstrap: 설정 로드 → adapter 생성 → 순수 정책/공통 서비스 연결 → 상위 서비스 → UI 및 선택 MCP. 생성자 주입 우선, 전역 singleton/service locator 금지. Protocol/DTO 기반; 구현체 선택은 bootstrap. 동기/비동기 세부는 02-07. 이벤트는 결과 전달만, 역방향 업무 호출 및 숨은 순환 금지.<br />조회 UI→A06→A04/A08/A07/A12→adapter. 스캔 A04→A02/A03→I04→I05; 파싱 오류/출처 보존. 편집 A13→I08 staging→A14(snapshot read)→I08 commit→A04 refresh; 실패 복구는 06/07/08. 출력 A17→A14→I09, 검증 revision 일치 및 승인 필수. MCP→동일 서비스 계약, UI 독립.

## DEP-04 순환 및 검증 기준

설계 allowlist 40개 노드, 97개 명시 간선, DFS 순환 0개(작성 데이터 검사만). 공통 계약/구성/이벤트 및 실제 import 그래프 검증 별도.

| ID | 검사 | 통과 조건 |
| --- | --- | --- |
| DEP-AC01 | AST import 검사(절대/상대/TYPE\_CHECKING 포함) | 금지 import 0 |
| DEP-AC02 | 내부 모듈 그래프 SCC/DFS | 자기 모듈 내부 참조 제외 순환 0 |
| DEP-AC03 | shared/domain 격리 | Qt/SQLite/IO 의존 0, 순수 테스트 가능 |
| DEP-AC04 | bootstrap 조립 | mock adapter 교체 및 UI 없이 서비스 실행 |
| DEP-AC05 | UI/MCP 경계 | 동일 서비스 계약, 직접 저장 접근 0 |
| DEP-AC06 | 쓰기 경계 | 원본/Save 해시 불변, 미승인/오래된 revision 거부 |
| DEP-AC07 | 이벤트/동적 import 검토 | 숨은 역호출 및 우회 0 |
| DEP-AC08 | 패키지 검사 | dd\_viewer 절대 import, legacy 경로/sys.path hack 제거 후 통과 |
| CI 검사 도구는 표준 ast 기반 후보, 외부 의존성 추가 미승인. 실제 검사 모두 NOT\_RUN. 기존 legacy 트리는 이관 전 예외 목록으로 명시하되 신규 코드에 예외 확대 금지. COM-AC01\~12 및 위험 7개 OPEN 유지. |  |  |

## 인계

02-05 물리 경로/이관 매트릭스, 02-06 오류, 02-07 worker/event, 02-08 보호, PLAN-04 세부 Protocol. 신규 패키지·클래스 수·런타임 엔진 미확정.

---

## PLAN-02-05 — 기존 코드 이관 설계 v0.1

Source: https://app.notion.com/p/42cc68f5db4c81e4b0dbf664f43abd6c

기준: [PLAN-02-01 — 기존 아키텍처 조사 보고서 v1.0](https://app.notion.com/p/42cc68f5db4c81539a23ff27600bbb5d), [PLAN-02-03 — 모듈 책임 정의 v1.0](https://app.notion.com/p/42cc68f5db4c8179ab63ccd03a317b53), [PLAN-02-04 — 의존성 설계 v1.0](https://app.notion.com/p/42cc68f5db4c81caa96ae875a181ecb7), [ENV-06](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/main/docs/architecture/ENV-06-LAYOUT.md), [AGENTS.md](http://AGENTS.md). 상태: Draft / 사용자 검토 완료 (2026-12-04) / 최종 확정 보류 / 실행 NOT\_RUN.

## 물리 구조

ENV-06 승인 트리 유지. src/dd\_viewer 기준 shared/models (D01/D02), shared/contracts, shared/[errors.py](http://errors.py); 순수 D03 정책은 backend/validation 내 IO 없는 모듈 후보, D02 관계 규칙은 backend/relations 순수 모듈 후보. shared는 backend 역참조 금지. frontend/app, components, views, runtime; backend/services/common, hero, tools; discovery/parser/normalization/index/localization/relations/resources/workspace/validation/export/runtime/mcp. Worker/Logging 및 settings adapter는 backend 내부 별도 구현 파일 후보, 실제 파일명은 구현 PR에서 확정. A13/14/17 응용 조율과 I08/09 기술 구현은 같은 패키지라도 import 경계 분리. X01 [bootstrap.py](http://bootstrap.py) 및 shared 분리 검사.

## 이관 매트릭스

| 기존 | 대상 (src/dd\_viewer 상대) | 분류 | 조건 |
| --- | --- | --- | --- |
| backend/models/data\_[record.py](http://record.py) | shared/models/ | ADAPT | SourceID/RecordID/revision PLAN03 |
| backend/models/file\_[ref.py](http://ref.py) | shared/models/ | ADAPT | 경로 검증은 adapter |
| backend/models/[relation.py](http://relation.py) | shared/models/ | ADAPT | Evidence/target 불변조건 |
| backend/models/[hero.py](http://hero.py) | shared/models/ | ADAPT | HeroData 계약 검토 |
| backend/models/[spine.py](http://spine.py) | shared/models/ | ADAPT | runtime 미검증 |
| backend/discovery/source\_[discovery.py](http://discovery.py) | backend/discovery/ | ADAPT | 중복/중첩/존재 검사 |
| backend/parser/[loader.py](http://loader.py) | backend/parser/ | ADAPT | 치환 오류 보존 |
| backend/parser/darkest\_[parser.py](http://parser.py) | backend/parser/ | REPLACE | 기존 계약 참고, 신규 구현 |
| backend/parser/spine\_[meta.py](http://meta.py) | backend/parser/ | REPLACE | 독립 구현 |
| backend/processing/[normalizer.py](http://normalizer.py) | backend/normalization/ | ADAPT | 임시 A-D 정책 제거, 검증 선행 |
| backend/index/[store.py](http://store.py) | backend/index/ | REPLACE | SQLite 구현 신규 |
| backend/services/hero\_[service.py](http://service.py) | backend/services/hero/ | ADAPT | 10개 기존 메서드 계약 후보, SourceRef 명확화 |
| backend/services/workspace\_[service.py](http://service.py) | backend/workspace/ | REPLACE | 단일 쓰기 경계 |
| src/dd\_viewer/[bootstrap.py](http://bootstrap.py) | [bootstrap.py](http://bootstrap.py) | ADAPT | 기존 smoke 유지, DI |
| backend/runtime/[README.md](http://README.md) | docs/architecture/ | REFERENCE | 역사 보존 |
| tests/test\_[models.py](http://models.py) | tests/unit/ | ADAPT | 불변조건 테스트 |
| tests/test\_phase1\_not\_[implemented.py](http://implemented.py) | tests/unit/ | REPLACE | 구현 시 동작 테스트로 교체 |
| [STATUS.md](http://STATUS.md), docs/BACKEND\_[PHASE1.md](http://PHASE1.md) | docs/archive/ | REFERENCE | 링크 갱신 |
| feature scaffold | ENV-06 대상 | REUSE 후보 | 레이아웃만, 중복 클래스 금지 |
| 기존 환경/lock/CI | 기존 위치 | REUSE | 버전 변경 금지 |

## 외부 소스

02-01의 32행 분류 유지: REUSE 0, ADAPT 7, REFERENCE 18, REPLACE 4, HOLD 3. ADAPT DD-01/02/12/13/14, SP-01, IO-01은 동작 활용 후보이며 라이선스 확인 전 코드 이관 금지. 스킨은 독립 구현. 외부 저장소 runtime import 금지. 설치 경로 쓰기 제외. 번역 도구/LOC2/Spine/게임 규칙은 검증 보류.

## 순서와 게이트

MIG-01 최신 main/branch/status 및 파일 인벤토리 확인 → MIG-02 shared 계약과 모델 → MIG-03 discovery/parser/normalization/index → MIG-04 서비스 및 bootstrap → MIG-05 UI/도구별 이관 → MIG-06 기존 import 제거 및 archive. 기능 구현은 PLAN03\~09에 배정, 일괄 빈 폴더 생성 금지. 각 PR에서 import와 테스트 동시 갱신, 원본 불변 검사, provenance/라이선스 기록, DEP-AC01\~08 적용. 기존 stub 테스트는 기능 수락 증거 아님. 사용자 승인 전 merge 금지. 실제 파일 이동 없음.

---

## PLAN-02-06 — 오류 처리 설계 v0.1

Source: https://app.notion.com/p/42cc68f5db4c818cb5b9d8f476fc5a58

기준: [PLAN-02-01 — 기존 아키텍처 조사 보고서 v1.0](https://app.notion.com/p/42cc68f5db4c81539a23ff27600bbb5d), [PLAN-02-03 — 모듈 책임 정의 v1.0](https://app.notion.com/p/42cc68f5db4c8179ab63ccd03a317b53), [PLAN-02-04 — 의존성 설계 v1.0](https://app.notion.com/p/42cc68f5db4c81caa96ae875a181ecb7), [ENV-06](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/main/docs/architecture/ENV-06-LAYOUT.md), [AGENTS.md](http://AGENTS.md). 상태: Draft / 사용자 검토 완료 (2026-12-04) / 최종 확정 보류 / 실행 NOT\_RUN.

## 공통 오류 계약 후보

Result는 성공/부분 성공/실패/취소를 구분. ErrorInfo 후보: code, category, severity, message\_key, safe\_context, source\_ref/file\_ref/record\_ref, revision, operation\_id, retryable, cause\_ref. 원문/traceback은 제한된 진단 로그, UI/MCP에는 안전한 메시지. 기존 API-COM Result 계약 우선, 상세 필드 PLAN04.

| 코드 계열 | 상황 | 처리 |
| --- | --- | --- |
| SOURCE | 경로 없음/접근 불가/중첩 | 해당 출처 격리, 정상 출처 유지 |
| IO | 읽기/인코딩/권한/용량 | 원문 및 오류 보존, 일시 오류만 재시도 |
| PARSE | 형식 오류/미지원 토큰 | 파일 단위 격리, 정상 레코드 유지 |
| IDENTITY | 동일 ID/모호한 출처 | 후보 반환, 자동 선택 금지 |
| RELATION | 누락/근거 불충분 | 미확인 관계 표시 |
| LOC | 누락/빈값/hash/토큰 오류 | 원인 구분, fallback 표시 |
| RESOURCE | 누락/미지원 runtime | 재생 제한, 정보 조회 유지 |
| VALIDATION | 필수 오류/미확인 규칙 | 해당 저장/출력 게이트 차단 |
| WORKSPACE | 충돌/저장/복구 실패 | dirty 및 마지막 정상본 유지 |
| EXPORT | 패키지/출력 실패 | 기존 출력 보호, 성공 표시 금지 |
| AUTH | 권한/경로/승인 위반 | 즉시 거부, 자동 재시도 금지 |
| TASK | 취소/오래된 결과/worker 실패 | 결과 폐기 또는 취소, 상태 명시 |
| INTERNAL | 예상 외 예외 | 경계에서 포착, 진단 ID, 영향 범위 격리 |

## 전달 및 복구

Adapter는 기술 예외를 의미 있는 오류로 변환하고 원인 연결 유지. Service는 결과/부분 결과 및 복구 가능 여부 결정. UI는 오류 메시지/상태/재시도 안내, 로그는 A19/I12. 동일 오류 중복 로깅 방지. 빈 검색 결과≠실패, 누락≠0, 미지원≠성공. 재시도는 멱등 읽기 또는 명시 승인된 복구만, 쓰기 자동 재시도 금지. 치명적 오류는 해당 작업 중단, 앱 전체 종료는 안전한 지속 불가 시만. 민감 경로/Save/비밀 로그 노출 제한.

## ERR-AC

01 손상 파일 격리; 02 인코딩 손실 명시; 03 모호 ID 후보; 04 누락/미지원 구분; 05 실패 후 정상본 유지; 06 취소/오래된 결과 구분; 07 UI/MCP 안전 메시지; 08 오류/operation ID 연결. 모두 NOT\_RUN. ARCH-F08/16/26 및 COM-AC 기존 조건 유지.

---

## PLAN-02-07 — 스레드 및 작업 처리 v0.1

Source: https://app.notion.com/p/42cc68f5db4c8154acdaf71c45d6770f

기준: [PLAN-02-01 — 기존 아키텍처 조사 보고서 v1.0](https://app.notion.com/p/42cc68f5db4c81539a23ff27600bbb5d), [PLAN-02-03 — 모듈 책임 정의 v1.0](https://app.notion.com/p/42cc68f5db4c8179ab63ccd03a317b53), [PLAN-02-04 — 의존성 설계 v1.0](https://app.notion.com/p/42cc68f5db4c81caa96ae875a181ecb7), [ENV-06](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/main/docs/architecture/ENV-06-LAYOUT.md), [AGENTS.md](http://AGENTS.md). 상태: Draft / 사용자 검토 완료 (2026-12-04) / 최종 확정 보류 / 실행 NOT\_RUN.

## 실행 경계

Qt GUI 및 화면/재생 객체는 GUI thread 소유. 파일 스캔·파싱·해시·검색 장기 작업·검증·출력은 worker 후보. QThreadPool/QRunnable 또는 전용 QThread는 작업 특성에 따라 선택, Qt queued signal로 결과 전달; backend는 Qt 비종속 작업 계약, frontend bridge에서 연결. CPU 병목은 측정 후 별도 프로세스 검토, 신규 의존성 없음.

| 작업 | 실행 | 동시성 |
| --- | --- | --- |
| UI/재생 | GUI | 선택 변경 시 이전 세션 해제 |
| Scan/Parse | worker | 출처별 제한 병렬, 같은 scope 갱신 조율 |
| Index | worker | 연결 thread별 소유, 단일 writer, snapshot reader |
| Search/Viewer | worker 또는 짧은 GUI 호출 | request generation/revision 확인 |
| Workspace | worker | workspace별 직렬 쓰기, expected revision |
| Export | worker | 고정 snapshot, destination별 배타 실행 |
| MCP | adapter 실행 문맥 | 동일 서비스/작업 큐, UI 직접 조작 금지 |

## 작업 수명

QUEUED → RUNNING → SUCCEEDED/PARTIAL/FAILED/CANCELLED. CANCEL\_REQUESTED는 중간 상태. commit/replace 중에는 안전 지점까지 취소 지연, commit 후 취소를 rollback 성공으로 표시 금지. operation\_id, scope, request\_generation, revision, progress(알 수 없으면 indeterminate), cancellation token, result/error. 화면 닫기/선택 변경은 이전 결과 무효화; 공유 작업은 구독 해제와 작업 취소 구분. 진행률 이벤트는 제한 빈도, 업무 역호출 금지. 큐 상한/worker 수는 성능 측정 후 확정. 종료 시 신규 요청 차단→취소→안전 commit/복구→리소스 해제; 강제 thread terminate 금지.

## TASK-AC

01 UI 응답 유지; 02 오래된 선택 결과 미반영; 03 취소 안전; 04 동시 writer 충돌 거부; 05 SQLite thread 소유; 06 종료/재생 해제; 07 worker 오류 전달; 08 MCP 동일 경계. NOT\_RUN. SQLite WAL 표본은 전체 동시성 검증 아님.

---

## PLAN-02-08 — 데이터 보호 설계 v0.1

Source: https://app.notion.com/p/42cc68f5db4c8121812ec5cb64545cc1

기준: [PLAN-02-01 — 기존 아키텍처 조사 보고서 v1.0](https://app.notion.com/p/42cc68f5db4c81539a23ff27600bbb5d), [PLAN-02-03 — 모듈 책임 정의 v1.0](https://app.notion.com/p/42cc68f5db4c8179ab63ccd03a317b53), [PLAN-02-04 — 의존성 설계 v1.0](https://app.notion.com/p/42cc68f5db4c81caa96ae875a181ecb7), [ENV-06](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/main/docs/architecture/ENV-06-LAYOUT.md), [AGENTS.md](http://AGENTS.md). 상태: Draft / 사용자 검토 완료 (2026-12-04) / 최종 확정 보류 / 실행 NOT\_RUN.

## 보호 영역

| 영역 | 권한 | 소유 |
| --- | --- | --- |
| Base/DLC/Local/Workshop/User Custom/Save | READ ONLY | S01 |
| 앱 설정/로그/cache/index | 제한 쓰기 | I05/I11/I12 |
| Workspace Copy/staging/snapshot/journal | 승인된 편집 | I08 |
| Custom Mod output | 명시 승인 출력 | I09 |
| 문서 출력 | 명시 목적지 출력 | I10 |

원본/Save와 모든 쓰기 영역은 정규화된 실제 경로 기준 분리. Windows 대소문자, junction/reparse point/symlink, traversal, UNC/장치 경로, 하드링크 및 경로 교체 위험 검토. 안전성을 확인할 수 없으면 거부. 등록·preview·실행 직전 재검사, 단순 문자열 prefix 검사 금지. 기존 파일 암묵 덮어쓰기 금지; 기본 Skip+알림, 명시 승인과 대상 지문 일치 필요. 보호 정책 공통 구현 후보는 backend 내부 순수 판정+기술 경로 검사, 02-04 공통 경계 예외로 명시하며 신규 업무 역호출 없음.

## 저장/복구

A13 → I08 staging → A14 snapshot 검증 → expected revision 확인 → journal/commit → A04 index refresh. 파일과 SQLite의 단일 원자성 가정 금지; journal 단계 및 재시작 복구로 정합성 확보, 마지막 정상 revision 보존. 구체 저장 방식 PLAN06. 자동저장 초안과 명시 저장 구분. index 실패는 committed workspace를 숨기거나 원본으로 되돌리지 않고 stale 표시/재구축. 가상 영웅 build는 파일 수정 없음.

## Export

A17 승인 요청은 workspace revision, 검증 결과, 목적지, overwrite 범위에 결합. 변경 시 승인/검증 무효. 필수 미확인 규칙·누락·충돌은 차단. staging 후 검증 및 안전 교체, 실패 시 이전 결과 보호. 게임 설치/활성화 자동화 금지. 파일 생성과 게임 인식 구분.

## MCP

기본 OFF, capability/scope 최소 권한, 읽기 허용 범위 명시, 쓰기/출력 별도 사용자 승인, Save/비밀/절대경로 기본 제외. 직접 저장/임의 명령 금지. 승인 취소/만료/재사용 방지. 상세 계약 PLAN04/09.

## SAFE-AC

01 원본/Save 해시 불변; 02 중첩/링크/traversal 거부; 03 승인 없는 덮어쓰기 거부; 04 stale revision 거부; 05 단계별 실패/강제 종료 복구; 06 용량/권한 오류 정상본 보호; 07 index 실패 복구; 08 export 필수 규칙 차단; 09 MCP 권한 우회 거부; 10 가상 build 불변. 격리 tmp\_path/복사본 사용, 실제 원본에 실패 유발 금지. 모두 NOT\_RUN. RISK-WRITE/PACKAGE OPEN.

---

## PLAN-02-09 — 요구사항 연결 v0.1

Source: https://app.notion.com/p/42cc68f5db4c81059a22d57933b43752

상태: 부분 완료 / 사용자 검토 완료 (2026-12-04) / 개별 요구사항 의미 검토 및 최종 확정 보류.

## 기준

[PLAN-01 — 목표·요구사항 역색인](https://app.notion.com/p/42cc68f5db4c817c93a5d059298e752d), [PLAN-01 — 4대 목표·작업 흐름 추적 계획](https://app.notion.com/p/42cc68f5db4c81c3a0a8e18a5965eea8), [PLAN-02-03 — 모듈 책임 정의 v1.0](https://app.notion.com/p/42cc68f5db4c8179ab63ccd03a317b53), [PLAN-02-04 — 의존성 설계 v1.0](https://app.notion.com/p/42cc68f5db4c81caa96ae875a181ecb7).

## 흐름별 후보 모듈

| 흐름 | 후보 모듈 |
| --- | --- |
| VIEW-01 | A01,A02,A04 |
| VIEW-02 | A05,A06 |
| VIEW-03 | A06,A07,A08,D03 |
| VIEW-04 | A06,A12,P03,I07 |
| VIEW-05 | A09,P02 |
| VIEW-06 | A06,D03 |
| MANAGE-01 | A15,A01,A04 |
| MANAGE-02 | A15,A04 |
| MANAGE-03 | A15,A08 |
| MANAGE-04 | A15 |
| MANAGE-05 | A15,A16 |
| CREATE-01 | A16,A13 |
| CREATE-02 | A16,A13,I08 |
| CREATE-03 | A16,A13,A06,A07,A12 |
| CREATE-04 | A14,D03 |
| CREATE-05 | A13,I08 |
| CREATE-06 | A17,A14,I09 |
| CREATE-07 | A17,A19 |
| LOCALIZE-01 | A07,I06 |
| LOCALIZE-02 | A07,I06,A08 |
| LOCALIZE-03 | A07,A05 |
| LOCALIZE-04 | A07,A13 |
| LOCALIZE-05 | A07,A14,D03 |
| LOCALIZE-06 | A07,A13,A17 |
| LOCALIZE-07 | A07,A06,A17 |
| SUPPORT-UI | P01,P02,A05,A09,A10,A11 |
| SUPPORT-SOURCES | A01,A02,A03,A04,I01,I02,I03,I04,I05,D01,D02 |
| SUPPORT-TRANSLATION | A07,I06 |
| SUPPORT-WRITE | A13,A14,A17,I08,I09 |
| SUPPORT-AUTH | I13 |
| SUPPORT-DIAGNOSTICS | A19,I12 |
| SUPPORT-DOCEXPORT | A18,I10 |
| SUPPORT-RESOURCE | A12,I07,P03 |

## 808개 후보 ID 역연결

역색인의 808개 행을 직접 추출, 동일 흐름 조합별 그룹화. 아래 모듈은 해당 흐름의 후보 합집합이며 개별 ID가 모든 모듈을 호출한다는 뜻이 아니다. 원래 AC/TV/승인/우선순위 유지. 개별 주책임 및 지원 모듈은 원문 의미 확인 후 확정.

| 흐름 조합 | 모듈 후보 | 행 수 | 요구사항 ID |
| --- | --- | --- | --- |
| VIEW-03 | A06, A07, A08, D03 | 27 | HB-001, HB-002, HB-003, HB-004, HB-005, HB-006, HB-007, HB-008, HC-004, HC-005, HD-001, HD-002, HD-003, HD-004, HD-005, HD-006, HD-007, HD-U01, HERO-001, HERO-002, HERO-003, HERO-004, HERO-005, HERO-006, HV-RANGE-001, HV-RANGE-002, HV-RANGE-003 |
| VIEW-06 | A06, D03 | 23 | HB-009, HB-010, HB-U01, HB-U02, HB-U03, HB-U04, HB-U05, HERO-010, HL-007, HV-PARTY-001, HV-RESULT-001, SM-001, SM-002, SM-003, SM-004, SM-005, SM-006, SM-007, SM-008, SM-009, SM-010, SM-011, SM-012 |
| VIEW-02, VIEW-03 | A05, A06, A07, A08, D03 | 11 | HC-001, HC-002, HC-003, HERO-009, HL-001, HL-002, HL-003, HL-004, HL-005, HL-006, HL-008 |
| VIEW-05 | A09, P02 | 5 | HC-006, HD-U02, HD-U03, HD-U04, HV-RESULT-002 |
| CREATE-02 | A13, A16, I08 | 11 | HC-007, HS-17-01, HS-17-02, HS-17-03, HS-17-04, HS-17-05, HS-17-06, HS-17-07, HS-17-08, HS-17-09, MB-04 |
| VIEW-04 | A06, A12, I07, P03 | 2 | HERO-007, HERO-008 |
| VIEW-04, CREATE-03, SUPPORT-RESOURCE | A06, A07, A12, A13, A16, I07, P03 | 76 | HS-01-01, HS-01-02, HS-01-03, HS-01-04, HS-01-05, HS-01-06, HS-01-07, HS-01-08, HS-01-09, HS-01-10, HS-03-01, HS-03-02, HS-03-03, HS-03-04, HS-03-05, HS-03-06, HS-03-07, HS-03-08, HS-03-09, HS-03-10, HS-03-11, HS-03-12, HS-03-13, HS-03-14, HS-03-15, HS-03-16, HS-03-17, HS-03-18, HS-03-19, HS-03-20, HS-03-21, HS-03-22, HS-03-23, HS-03-24, HS-03-25, HS-03-26, HS-03-27, HS-03-28, HS-03-29, HS-03-30, HS-03-31, HS-03-32, HS-03-33, HS-03-34, HS-03-35, HS-03-36, HS-03-37, HS-03-38, HS-03-39, HS-03-40, HS-03-41, HS-03-42, HS-03-43, HS-03-44, HS-03-45, HS-03-46, HS-03-47, HS-03-48, HS-03-49, HS-11-01, HS-11-02, HS-11-03, HS-11-04, HS-11-05, HS-11-06, HS-11-07, HS-11-08, HS-11-09, HS-11-10, HS-11-11, HS-11-12, HS-11-13, HS-11-14, HS-11-15, HS-11-16, HS-11-17 |
| MANAGE-04 | A15 | 3 | ADV-001, MOD-003, MOD-004 |
| MANAGE-02, MANAGE-03 | A04, A08, A15 | 2 | ADV-002, MOD-005 |
| MANAGE-01, MANAGE-02 | A01, A04, A15 | 4 | MOD-001, MOD-002, MODMETA-001, MODMETA-002 |
| CREATE-03, CREATE-06, VIEW-04 | A06, A07, A12, A13, A14, A16, A17, I07, I09, P03 | 1 | ADV-003 |
| CREATE-03, CREATE-04 | A06, A07, A12, A13, A14, A16, D03 | 150 | HS-06-01, HS-06-02, HS-06-03, HS-06-04, HS-06-05, HS-06-06, HS-06-07, HS-06-08, HS-06-09, HS-06-10, HS-07-01, HS-07-02, HS-07-03, HS-07-04, HS-07-05, HS-07-06, HS-07-07, HS-07-08, HS-07-09, HS-07-10, HS-07-11, HS-07-12, HS-08-01, HS-08-02, HS-08-03, HS-08-04, HS-08-05, HS-08-06, HS-08-07, HS-08-08, HS-08-09, HS-08-10, HS-08-11, HS-08-12, HS-09-01, HS-09-02, HS-09-03, HS-09-04, HS-09-05, HS-09-06, HS-09-07, HS-09-08, HS-09-09, HS-09-10, HS-09-11, HS-10-01, HS-10-02, HS-10-03, HS-10-04, HS-10-05, HS-10-06, HS-10-07, HS-10-08, HS-10-09, HS-10-10, HS-10-11, HS-10-12, HS-12-01, HS-12-02, HS-12-03, HS-12-04, HS-12-05, HS-12-06, HS-12-07, HS-12-08, HS-12-09, HS-12-10, HS-12-11, HS-12-12, HS-12-13, HS-12-14, HS-12-15, HS-12-16, HS-12-17, HS-12-18, HS-12-19, HS-12-20, HS-12-21, HS-12-22, HS-12-23, HS-12-24, HS-12-25, HS-12-26, HS-12-27, HS-12-28, HS-12-29, HS-12-30, HS-12-31, HS-12-32, HS-12-33, HS-12-34, HS-12-35, HS-12-36, HS-13-01, HS-13-02, HS-13-03, HS-13-04, HS-13-05, HS-13-06, HS-13-07, HS-13-08, HS-13-09, HS-13-10, HS-13-11, HS-13-12, HS-13-13, HS-13-14, HS-13-15, HS-13-16, HS-13-17, HS-13-18, HS-13-19, HS-13-20, HS-13-21, HS-13-22, HS-13-23, HS-13-24, HS-13-25, HS-14-01, HS-14-02, HS-14-03, HS-14-04, HS-14-05, HS-14-06, HS-14-07, HS-14-08, HS-14-09, HS-15-01, HS-15-02, HS-15-03, HS-15-04, HS-15-05, HS-15-06, HS-15-07, HS-15-08, HS-15-09, HS-15-10, HS-16-01, HS-16-02, HS-16-03, HS-16-04, HS-16-05, HS-16-06, HS-16-07, HS-16-08, HS-16-09, HS-16-10, HS-16-11, HS-16-12, HS-16-13 |
| CREATE-05 | A13, I08 | 16 | HS-18-01, HS-18-02, HS-18-03, HS-18-04, HS-18-05, HS-18-06, HS-18-07, HS-18-08, HS-18-09, HS-18-10, HS-18-11, HS-18-12, HSET-012, MB-13, SET-02-09, SET-08 |
| CREATE-06, CREATE-07 | A14, A17, A19, I09 | 24 | HS-19-01, HS-19-02, HS-19-03, HS-19-04, HS-19-05, HS-19-06, HS-19-07, HS-19-08, HS-19-09, HS-19-10, HS-19-11, HS-20-01, HS-20-02, HS-20-03, HS-20-04, HS-20-05, HS-20-06, HS-20-07, HS-20-08, HS-20-09, HS-20-10, HS-20-11, HS-20-12, MB-16 |
| CREATE-02, CREATE-03 | A06, A07, A12, A13, A16, I08 | 33 | HSET-001, HSET-002, HSET-003, HSET-004, HSET-005, HSET-006, HSET-007, HSET-008, HSET-009, HSET-010, HSET-011, HSET-013, HSET-014, HSET-CORE-001, HSET-CORE-002, HSET-CORE-003, HSET-CORE-004, HSET-CORE-005, HSET-CORE-006, HSET-CORE-007, HSET-CORE-008, SET-02-01, SET-02-02, SET-02-03, SET-02-04, SET-02-05, SET-02-06, SET-02-07, SET-02-08, SET-03, SET-06, SET-09, SET-10 |
| CREATE-06 | A14, A17, I09 | 3 | HSET-CORE-009, MB-12, SET-07 |
| CREATE-01 | A13, A16 | 1 | MB-01 |
| MANAGE-05, CREATE-01 | A13, A15, A16 | 3 | MB-02, MB-17, MB-18 |
| MANAGE-05, CREATE-02 | A13, A15, A16, I08 | 1 | MB-03 |
| CREATE-04 | A14, D03 | 7 | MB-05, MB-07, MB-08, MB-14, SET-02-10, SET-04, SET-05 |
| MANAGE-03, CREATE-04 | A08, A14, A15, D03 | 2 | MB-06, MB-10 |
| CREATE-02, CREATE-04 | A13, A14, A16, D03, I08 | 1 | MB-09 |
| MANAGE-04, CREATE-04 | A14, A15, D03 | 1 | MB-11 |
| CREATE-04, CREATE-07 | A14, A17, A19, D03 | 1 | MB-15 |
| MANAGE-05, CREATE-03 | A06, A07, A12, A13, A15, A16 | 1 | MB-19 |
| CREATE-04, CREATE-05 | A13, A14, D03, I08 | 1 | MB-20 |
| LOCALIZE-01, LOCALIZE-07 | A06, A07, A17, I06 | 1 | LOC-001 |
| LOCALIZE-01 | A07, I06 | 4 | LOC-002, LOC-015, LOC-016, LOC-017 |
| LOCALIZE-02 | A07, A08, I06 | 2 | LOC-003, LOC-024 |
| LOCALIZE-03 | A05, A07 | 4 | LOC-004, LOC-007, LOC-011, LOC-012 |
| LOCALIZE-01, LOCALIZE-06, LOCALIZE-07 | A06, A07, A13, A17, I06 | 1 | LOC-005 |
| LOCALIZE-04 | A07, A13 | 4 | LOC-006, LOC-008, LOC-023, LOC-027 |
| LOCALIZE-02, LOCALIZE-05 | A07, A08, A14, D03, I06 | 3 | LOC-009, LOC-019, LOC-020 |
| LOCALIZE-05 | A07, A14, D03 | 1 | LOC-010 |
| LOCALIZE-06 | A07, A13, A17 | 1 | LOC-013 |
| LOCALIZE-05, LOCALIZE-06 | A07, A13, A14, A17, D03 | 1 | LOC-018 |
| LOCALIZE-02, LOCALIZE-03 | A05, A07, A08, I06 | 2 | LOC-021, LOC-025 |
| LOCALIZE-03, LOCALIZE-05 | A05, A07, A14, D03 | 1 | LOC-022 |
| LOCALIZE-07 | A06, A07, A17 | 1 | LOC-026 |
| SUPPORT-UI | A05, A09, A10, A11, P01, P02 | 224 | B-01, B-02, B-03, B-04, B-05, B-06, B-07, B-08, B-09, CFG-01, CFG-02, CFG-03, CFG-04, CFG-05, CFG-06, CFG-07, CFG-08, CFG-09, CG-R01, CG-R02, CG-R03, CG-R04, CG-R05, CG-R06, COM-X06, COM-X07, COM-X08, EL-01, EL-02, EL-03, EL-04, EL-05, EL-06, EL-07, EL-08, EL-09, EL-10, EL-11, EL-12, EL-13, EL-14, EL-15, FAV-001, FAV-002, FAV-003, FAV-005, G-01, G-02, G-03, G-04, G-05, G-06, G-07, G-08, G-09, G-10, G-11, G-12, G-13, G-14, H-01, H-02, H-03, H-04, H-05, H-06, H-07, H-08, H-09, K-01, K-02, K-03, K-04, K-05, K-06, K-07, K-08, K-09, K-10, K-11, K-12, K-13, K-14, K-15, K-16, K-17, K-18, K-19, K-20, K-21, K-22, K-23, K-24, K-25, K-26, K-27, K-28, K-29, K-30, K-31, K-32, K-33, K-34, K-35, K-36, K-37, NAV-001, NAV-002, NAV-003, NAV-004, NAV-005, NAV-006, Q-01, Q-02, Q-03, Q-04, Q-05, Q-06, Q-07, Q-08, Q-09, Q-10, Q-11, Q-12, Q-13, Q-14, Q-15, Q-16, Q-17, Q-18, Q-19, Q-20, Q-21, Q-22, Q-23, Q-24, Q-25, Q-26, Q-27, Q-28, Q-29, Q-30, Q-31, Q-32, Q-33, Q-34, Q-35, Q-36, Q-37, Q-38, Q-39, Q-40, Q-41, Q-42, Q-43, Q-44, Q-45, Q-46, Q-47, Q-48, Q-49, Q-50, Q-51, Q-52, R-01, R-02, R-03, R-04, R-05, R-06, R-07, R-08, R-09, S-01, S-02, S-03, S-04, S-05, S-06, S-07, S-08, S-09, S-10, S-11, S-12, T-01, T-02, T-03, T-04, T-05, T-06, T-07, T-08, T-09, T-10, T-11, UI-HOME-001, UI-HOME-002, UI-HOME-003, UI-HOME-004, UI-HOME-005, UI-HOME-006, UI-HOME-007, UI-HOME-008, UI-HOME-009, UI-HOME-010, UI-HOME-011, UI-SB-001, UI-SB-002, UI-SB-003, UI-SB-004, UI-SB-005, UI-SB-006, UI-SB-007, UI-SB-008, UI-SB-009, UI-SB-010, UI-SB-011, UI-SB-012, VIEW-COM-001, VIEW-COM-002, VIEW-COM-003, VIEW-COM-004, VIEW-COM-005 |
| VIEW-01, MANAGE-01, LOCALIZE-01, SUPPORT-SOURCES | A01, A02, A03, A04, A07, A15, D01, D02, I01, I02, I03, I04, I05, I06 | 5 | COM-X01, SRC-001, SRC-002, SRC-003, SRC-004 |
| SUPPORT-SOURCES | A01, A02, A03, A04, D01, D02, I01, I02, I03, I04, I05 | 37 | COM-X02, COM-X03, COM-X04, COM-X11, P-01, P-02, P-03, P-04, P-05, P-06, P-07, P-08, P-09, P-10, P-11, P-12, P-13, P-14, P-15, P-16, P-17, P-18, P-19, P-20, P-21, P-22, P-23, P-24, P-25, P-26, P-27, P-28, P-29, P-30, P-31, P-32, READ-001 |
| SUPPORT-TRANSLATION | A07, I06 | 28 | COM-X05, L-01, L-02, L-03, L-04, L-05, L-06, L-07, L-08, L-09, L-10, L-11, L-12, L-13, L-14, L-15, L-16, L-17, L-18, L-19, L-20, L-21, L-22, L-23, L-24, L-25, L-26, L-27 |
| SUPPORT-WRITE | A13, A14, A17, I08, I09 | 35 | COM-X09, IMP-001, IMP-002, IMP-003, IMP-004, IMP-005, IMP-006, IMP-007, W-01, W-02, W-03, W-04, W-05, W-06, W-07, W-08, W-09, W-10, W-11, W-12, W-13, W-14, W-15, W-16, W-17, W-18, W-19, W-20, W-21, W-22, W-23, W-24, W-25, W-26, WRITE-001 |
| SUPPORT-AUTH | I13 | 16 | COM-X10, MCP-001, MCP-002, MCP-003, MCP-004, MCP-005, MCP-006, MCP-007, MCP-008, MCP-009, MCP-010, MCP-011, MCP-012, MCP-013, MCP-014, MCP-015 |
| SUPPORT-DIAGNOSTICS | A19, I12 | 23 | COM-X12, LG-01, LG-02, LG-03, LG-04, LG-05, LG-06, LG-07, LG-08, LG-09, LG-10, LG-11, LG-12, LG-13, LG-14, LG-15, LG-16, LG-17, LG-18, LG-19, LG-20, LG-21, LG-22 |
| CREATE-06, LOCALIZE-06, SUPPORT-DOCEXPORT | A07, A13, A14, A17, A18, I09, I10 | 1 | EXPORT-001 |

## 범위 처분

- ADV-004 / 기능 흐름 귀속 없음 / V1 제외
- FAV-004 / 기능 흐름 귀속 없음 / 번호 공백
- LOC-014 / 기능 흐름 귀속 없음 / V1 제외<br />정적 집계: 808행, 고유 808개, 활성 후보 연결 805개, 범위 처분 3개. 의미 검토 완료 수로 해석 금지.

## 잔여 및 인계

기존 Viewer33조항, 추가 참조55개, 역사503행, 1424개 인덱스는 PLAN01 보존 링크 유지. 이 집합의 개별 모듈 연결과 805개 주책임 의미 검토는 아직 미완료. 원문 AC/TV 및 범위 처분을 재확인하고 Codex가 ID별 primary/support/AC/TV/phase/evidence/status를 작성, 중복/누락/금지 호출을 검사하도록 인계. 02-10에서 미완료를 숨기지 말고 검토. 기술 위험 7개 OPEN, 실행 NOT\_RUN.