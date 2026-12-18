# PLAN-01-05 — Tools traceability (Draft)

Source snapshots for traceability, not replacement specs. Latest decisions prevail; historical proposals retained. All implementation tests unexecuted. PLAN-08 design; PLAN-01-08 individual AC mapping.

## translation
Source: https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8


## 2026-12-03 — 현행 AI 연동 기준

LOC-014 내부 AI API는 과거 P3 제안이며 SDD v1 제외. LOC-008 외부 AI 프롬프트 및 결과 가져오기 유지. MCP는 전역 SDD-MCP-001 권한 및 승인 정책 재사용. 번역 후보는 사용자 검수 후 Workspace 반영. 기존 LOC ID 및 우선순위 보존.

## 2026-12-03 — CL-A 권장 처리 및 현행 기준

권장 처리 승인: LOC-005/006/009/013 중 CSET/HSET에 필요한 최소 조회·생성·수정·보호 토큰 검증·Workspace 저장 P0 선행. 전체 파일 변환 및 고급 작업은 기존 우선순위 유지. 단어장/어투집/외부 AI P1, 버전 비교/번역 메모리 P2. LOC-015\~027 기존 사용자 요구 유지. 실제 형식/Hash 복원 미검증.

사용자 권장 처리 위임에 따른 기능 기준. 기존 ID/버전 및 다른 미확정 항목 유지. 구현 테스트 미실행.

## 목적 및 상태

도구(Tools) → 번역(Localization). AI 없이 독립 편집기로 사용하고 필요 시 외부 AI 번역을 활용한다. 사용자 확인 범위는 파일 생성, 사용자 단어장·어투집 등록, AI 프롬프트 기반 번역이다. 상세 구현은 Draft이며 검증 전이다.

## 기존 기준 유지

<mention url="https://app.notion.com/p/418c68f5db4c814c8d44ef3dd9312fad">REQ-LOC-001 — Localization 기능 요구사항 — v1.0</mention>의 LOC-001\~004 및 2026-11-26 UI 언어·영웅 이름 표시 기준을 유지한다. 프로그램 UI 언어와 게임 번역 파일은 분리한다. 표시값 누락 시 선택 언어 → 참조 언어 → 영어 → data\_id (CFG-03), Source/파일 표시, ID 보존, 사용자 검토 후 저장. 원본 읽기 전용, Workspace Copy 편집, Custom Mod Export. 기존 ID와 충돌하지 않도록 신규 기능은 LOC-005부터 부여한다(초안).

## 기능 요구사항

| ID | 기능 | 입력 | 처리 | 출력 | 우선순위(제안) |
| --- | --- | --- | --- | --- | --- |
| LOC-005 | 파일 읽기·생성 | LOC/LOC2/string\_table.xml | 파싱, 편집, 재생성 | 게임 번역 파일 | P1 |
| LOC-006 | 번역 편집 | 원문·기존 번역 | 비교·직접 수정 | Workspace 변경 | P1 |
| LOC-007 | 사용자 번역 자료 | 단어장·어투집·규칙 | 등록·수정·작업별 선택 | 참조 자료 | P1 |
| LOC-008 | 외부 AI 번역 | 문자열·참조 자료 | JSONL 및 프롬프트 생성, 결과 가져오기 | 번역 후보 | P1 |
| LOC-009 | 검증 | 원문·번역 후보 | ID·Hash·태그·변수·누락·중복 검사 | 오류 목록·검수 결과 | P1 |
| LOC-010 | 파일 변환 | XML/LOC2 | 키·Hash 매핑 검증 및 변환 | 대상 형식 | P2 |
| LOC-011 | 버전 비교·동기화 | 기존/최신 번역 | 신규·변경·동일 분류, 기존 번역 유지 | 최신 번역 후보 | P2 |
| LOC-012 | 번역 메모리 | 승인된 번역 | 검색·재사용 | 참조 후보 | P2 |
| LOC-013 | 작업 관리·Export | Workspace | 저장·이력·승인·출력 | LOC/LOC2/XML/Custom Mod | P1 |
| LOC-014 | 내부 AI API | 모델·키·프롬프트 | 자동 요청·응답 | 번역 후보 | P3, 제안 |

## 번역 알고리즘 초안

입력 → Parser/Normalizer → 기존 번역 및 공식 번역 검색 → 관련 단어장·어투집·문맥 선별 → 30\~50 Entry 분할(토큰량에 따라 조정 제안) → Prompt Builder → 직접/외부 AI 번역(내부 API는 제안) → 결과 검증 → 사용자 검수 → Workspace → Export.<br />공식 원작 번역 우선 참조, 기존 승인 번역 보존, The lady = 숙녀. 단어장은 품사·의미·용법, 어투집은 영웅·붕괴·기상·나레이션·시스템·골동품별 분류. 자연스러운 문장 검수. 충돌 시 우선순위 및 재사용 조건은 미확정.

## 프롬프트

기본 역할·원문 언어 판별·대상 언어·DD 문체·캐릭터 성격/호칭·UI/스킬 설명 가독성·데이터 보호·출력 스키마를 기본으로 한다. 관련 공식 번역, 사용자 단어장, 어투집, 번역 메모리, 캐릭터 설정, 게임 데이터, 사용자 추가 지시를 선택적으로 조합한다. 색상 토큰, %d, %+d, %s, %%, 줄바꿈 보존. 외부 AI에는 필요한 자료만 전달한다.

## 소스 분석 및 재사용

출처: 사용자 제공 loc2\_translator\_wizard.html (정적 분석, 2026-11-27). 기존 6단계: 파일 입력 → AI용 JSONL 생성 → 프롬프트 복사/외부 AI → 결과 가져오기 → 미리보기/수정 → 파일 생성.

- parseLocalizedFile, parseLoc, parseLoc2: 바이너리 판별·파싱.
- decodeLocalizedText, encodeLocalizedText: 색상 코드 및 UTF-8 처리.
- buildAiSourceText, buildAiPrompt, parseAiTranslationText: AI 입력·프롬프트·응답 처리.
- buildLoc, buildLoc2: 해시·플래그·오프셋 보존 및 재생성.
- baseOutputName: 언어별 파일명.<br />기존 입력 JSONL: stringIndex, hashes, sourceText, targetText. 출력: stringIndex, targetText. 내부 데이터 확장 제안: record\_id, localization\_id(확인 가능한 경우), source\_file, source\_language, target\_language, category, context, protected\_tokens, translation\_status, source\_checksum, job\_id, flags. AI 전달 데이터와 내부 데이터를 분리한다.

## 검증 및 수용 기준

- 원본 변경 없이 Workspace에서 편집 및 Export.
- 실제 LOC/LOC2 샘플 파싱·재생성·재파싱, 게임 호환성 확인.
- 잘못된 파일/작업의 번역 결과, 중복 index, 범위 오류, 보호 토큰 변경을 탐지하고 사용자에게 표시.
- stringIndex는 파일 내부 위치이므로 버전 간 식별자로 단독 사용하지 않는다.
- 미번역 원문 유지 여부 표시 및 사용자 검토. 기존 소스는 빈 번역을 원문으로 유지한다.
- XML 키·Hash 매핑 및 신규 ID 생성은 별도 검증. 기존 HTML에는 XML 변환, API, 영구 Workspace, 버전 동기화, 자동 토큰 검증이 없다.

## 번역 참조 자료 독립 관리 및 출시 후 갱신 (2026-11-27)

사용자 확정: 번역 참조 자료는 프로젝트 설계 자료 및 프로그램 코드와 분리하고, 출시 이후에도 게임 업데이트에 맞춰 프로그램 재설치 없이 갱신할 수 있어야 한다.

| ID | 기능 | 입력 | 처리 | 출력 | 우선순위(제안) |
| --- | --- | --- | --- | --- | --- |
| LOC-015 | 외부 참조 자료 관리 | 공식 XML 및 사용자 자료 | 독립 경로 등록, 버전별 보관, 활성 버전 선택 | 참조 데이터 | P1 |
| LOC-016 | 공식 자료 갱신 | 신규 게임 번역 파일 | 가져오기, 검증, 신규·변경·삭제 비교, 인덱스 재생성 | 최신 참조 버전 | P1 |
| LOC-017 | 백업 및 복구 | 기존 참조 버전 | 이전 버전 보존 및 복원, 실패 시 기존 활성 버전 유지 | 복구된 참조 데이터 | P1 |

### 폴더 구조 제안

```txt
Translation_Resources/
  01_Official_Translation/
    2026-11-25/
      Original/
      Index/
  02_User_Glossary/
  03_Style_Guide/
  04_Translation_Memory/
  05_AI_Prompts/
```

공식 원본은 읽기 전용이며 새 버전으로 교체하거나 사용자 수정본을 별도 관리한다. 사용자 단어장·어투집·번역 메모리·프롬프트 및 진행 중 Workspace는 공식 자료 갱신으로 덮어쓰지 않는다. 인덱스는 원본에서 재생성 가능해야 한다. 프로그램 설치 경로와 분리된 사용자 데이터 경로를 사용하도록 설계한다(세부 경로 미확정).

### XML 처리 기준

2026-11-25 사용자 제공 공식 번역 XML 일부에서 english/koreana, entry id, CDATA, 동일 ID 복수 대사, 영웅+상황 ID, 색상 토큰, %s/%d/%% 및 여러 줄 문자열 확인. 동일 ID 복수 대사는 정상 그룹일 수 있으므로 일괄 중복 오류 처리 또는 덮어쓰기 금지. 언어별 대사 대응 및 버전 간 매칭 방식은 별도 검증한다.

### 수용 기준

- 프로그램 재설치 없이 새 참조 자료를 가져와 활성화할 수 있다.
- 갱신 전후 차이를 확인하고 실패 시 기존 자료를 유지한다.
- 이전 버전 복원 및 검색 인덱스 재생성이 가능하다.
- 사용자 자료와 Workspace가 유지되고 공식 원본은 변경되지 않는다.

미확정: 실제 저장 경로, 자동 감지 여부, 배포 방식, 버전 매니페스트 및 인덱스 스키마. 폴더명과 신규 ID·우선순위는 설계 제안. 실제 XML 파일 이동 및 전체 검증은 미수행.

## XML 자동 생성·번역 일관성·문맥 분석 (2026-11-28)

사용자 확정 요구: XML 부재 시 LOC2 기반 XML 생성 및 원문/번역 연동, 파일 경계를 넘는 동일 용어 번역 일관성, ID별 사용 상황 설명. 아래 기능 ID와 우선순위는 설계 제안이며 기존 LOC-005/009/010/011을 구체화한다.

| ID | 기능 | 입력 | 처리 | 출력 | 우선순위(제안) |
| --- | --- | --- | --- | --- | --- |
| LOC-018 | XML 자동 생성 | LOC2·언어 정보 | XML 헤더, 언어 블록, Entry 및 CDATA 생성 | Workspace XML | P1 |
| LOC-019 | XML·LOC2 양방향 매핑 | XML·LOC2 | ID/Hash/문자열 그룹 매핑, 불일치 비교 | 연동 데이터 | P1 |
| LOC-020 | ID·Hash 복원 | Hash·게임 데이터·참조 XML | 후보 ID 검색 및 검증 | 확인된 ID·미복원 목록 | P1 |
| LOC-021 | 통합 번역 검색 | 작업 범위 전체 파일 | ID·원문·부분 용어·유사 문자열 검색 | 파일별 검색 결과 | P1 |
| LOC-022 | 일관성 검사 | 단어장·번역·어투집 | 파일 간 용어 및 문체 충돌 탐지 | 검토 목록 | P1 |
| LOC-023 | 동일 용어 그룹·일괄 수정 | 검색 결과·승인 번역 | 변경 미리보기·선택 적용·예외 관리 | Workspace 변경 | P1 |
| LOC-024 | ID 구조 분석 | Localization ID | 명명 규칙 및 대상 분류 | ID 구성 설명 | P1 |
| LOC-025 | 게임 데이터 문맥 분석 | ID·관련 데이터 | 참조 관계 및 사용 조건 분석 | 상황 설명·근거·신뢰도 | P1 |
| LOC-026 | 관련 Viewer 연결 | 관련 데이터 ID | 공통 인덱스로 탐색 | Viewer 상세 연결 | P2 |
| LOC-027 | AI 문맥 자동 전달 | 문맥·용어 그룹·참조 자료 | 관련 정보만 프롬프트에 포함 | AI 번역 입력 | P2 |

### XML 생성 및 연동 기준

XML만 존재하면 XML 기반 편집 및 LOC2 생성, LOC2만 존재하면 XML 복원 시도, 둘 다 존재하면 매핑 및 불일치 검사. 영어만 존재하면 대상 언어 번역 영역 생성, 기존 한국어가 있으면 유지. LOC2의 Hash에서 원래 ID를 항상 복원할 수 있는 것은 아니므로 게임 데이터·다른 XML·공식 참조 자료를 활용한다. 미복원 및 충돌 후보는 별도 표시하고 임의 ID를 게임용 ID로 취급하지 않는다. 미복원 항목도 내부 작업 데이터에 보존한다. 동일 ID의 복수 대사 및 순서, 색상 토큰, 변수, 줄바꿈을 보존한다. 원본은 읽기 전용이며 생성·수정은 Workspace에서만 수행한다.

### 통합 번역 일관성

파일별 독립 번역이 아니라 선택한 모드/Workspace의 전체 XML·LOC2를 통합 인덱싱한다. 동일 ID, 동일 원문, 문장 내 용어, 유사 문자열, 단어장 불일치, 동일 캐릭터 어투를 검사한다. 번역 전 관련 승인 번역 및 단어장 후보를 표시하고 AI 배치 간에도 동일 기준을 전달한다. 번역 후 재검사한다. 동일 원문이라도 문맥에 따라 번역이 다를 수 있고 동일 ID 복수 대사는 정상일 수 있으므로 무조건 덮어쓰지 않는다. 사용자 승인, 예외 지정, 변경 미리보기, 선택 적용을 지원한다.

UI 제안: 원문·번역문·파일명·ID·불일치 상태·권장 번역을 함께 표시하고, 체크박스로 수정 범위를 선택한다. 예: Bleed가 출혈/유혈로 분산된 경우 관련 문장 전체를 보여주고 승인된 용어로 선택 수정한다.

### 문맥 분석 및 Viewer 연동

Hero, Skill, Effect, Buff, Quirk, Curio, Monster, Town Event, Trinket 등 공통 데이터 및 참조 관계 인덱스를 재사용한다. 번역 편집기에서 ID 구성, 대상, 문자열 유형, 사용 상황, 발동 조건(확인 가능한 경우), 관련 대사, 공식 번역, 어투 및 출처를 표시한다. 관련 Viewer로 이동하고 AI Prompt Builder에도 필요한 문맥을 전달한다.

신뢰도 구분: 실제 데이터 참조 확인 / ID 패턴 분석 / AI 추론 / 알 수 없음. 실제 참조가 확인되더라도 정확한 출력 조건이 확인되지 않으면 별도로 미검증 표시한다. 예: crusader+str\_afflicted\_fearful은 성전사 공포 붕괴 관련 대사로 추정되며 정확한 출력 시점은 검증 필요.

### 수용 기준

- XML 없는 LOC2 작업에서 복원 가능한 ID 및 원문/번역을 XML로 생성하고 미복원 항목을 누락 없이 표시한다.
- XML·LOC2 매핑과 재생성 결과를 검증하며 원본을 변경하지 않는다.
- 서로 다른 파일 및 문장 내부에 존재하는 동일 용어의 번역 충돌을 검색하고 선택 수정할 수 있다.
- 문맥상 예외 및 정상 복수 대사를 보존한다.
- ID별 상황 설명과 근거·신뢰도를 확인하고 관련 Viewer 및 AI 프롬프트에서 재사용할 수 있다.

미확정: Hash 알고리즘 및 복원율, XML/LOC2 컴파일 호환성, 언어별 복수 대사 매칭, 용어 검색 및 충돌 우선순위, 실제 게임 이벤트 호출 관계, UI 상세 및 서비스 계약. 실제 구현·게임 테스트 미수행.

변경 기록: 2026-11-28 — LOC-018\~027 추가, 기존 v1.1 Draft 유지.

## 미확정 사항

Python 이식, API 제공자·키 관리, 다중 파일, 다국어 세부 지원, 단어장/어투집 파일 스키마, 버전 매칭 및 충돌 우선순위, XML 변환 방식, UI 및 서비스 계약. 구현 순서 제안: 파서 검증 → 편집/Workspace/JSONL → 프롬프트/자료 → 비교/동기화/TM → API 자동화.

## 변경 이력

- v1.1: 사용자 확인 기능 범위 및 HTML 소스 분석 추가. v1.0 원본 보존. 기존 LOC-001\~004 유지. 실제 구현 및 게임 테스트 미수행.


## translation legacy
Source: https://app.notion.com/p/418c68f5db4c814c8d44ef3dd9312fad


## 2026-12-03 — Plan 진입 전 공통 정합화 (INT-06)

CFG-03 L-01\~27 우선. UI 언어와 게임 언어 독립. UI 누락 영어→내부 키; 게임 누락 선택 언어→참조 언어→영어→data\_id, 중복 단계 생략. 기존 단일 ID fallback은 최종 단계로 해석. UI 파일 최신 수정 시각 우선/중복 차단/검증 후 전환, 게임 번역 충돌에는 적용 금지. 게임 번역 편집은 Workspace만; User Custom 보관본 직접 편집 금지. 번역 도구 독립 검색, 공통 LocalizationService 재사용 방향. 영웅 기본 이름 표시 번역과 원문 분리 유지.

근거: <mention url="https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1">UI-MASTER-001 — 프로그램 전체 UI 프레임 — v1.1</mention> 및 <mention url="https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79">COMMON-HERO-001 — 영웅 공통 데이터·서비스 설계 — v2.0</mention>. 기존 ID·버전·승인·검증 상태 유지. 최신 사용자 확정 사항만 우선 적용하며 서비스 명칭/구현 방식은 설계 후보. 기존 이력은 보존한다.

<b>문서 ID:</b> REQ-LOC-001<br /><b>버전:</b> v1.0<br /><b>상태:</b> Draft (기존 자료를 재분류한 검토용 초안)

## 이 문서의 목적

다국어 텍스트 탐색·비교, 누락 ID 탐지, 번역 후보 및 검토 후 출력 요구를 정의한다.

## 이 문서에 담을 내용

LOC-001\~004, 한국어/영어/기타 언어, 다른 Source·loc2·게임 설정 기반 참조.

## 현재 확보된 기준

자동 생성 후보는 사용자 검토를 거쳐 저장한다.

## 작성·검토 항목

- 요구사항과 실제 구현 여부를 구분한다.
- 원본 자료 근거와 관련 문서 ID를 명시한다.
- 입력, 처리, 출력, 제약·우선순위 및 수용 기준을 문서 종류에 맞게 구체화한다.
- 변경 시 문서 버전과 변경 이유를 기록한다.

## 출처

<mention url="https://app.notion.com/p/40fc68f5db4c80ebbb61d1d4658bde93">📁 Darkest Dungeon Mod Tool</mention> 및 제공된 프로젝트 Markdown 자료. 특정 승인 상태는 원본 최신 공식 문서 대조 후 확정.

## 변경 이력

- v1.0: 기존 자료에서 주제·문서 역할을 분리한 최초 이관 초안.

## 통합 상세 요구사항 — Localization

| 기존 ID | 입력 | 처리 / 요구 기능 | 출력 |
| --- | --- | --- | --- |
| LOC-001 | 게임·모드 Localization | 한국어/영어 및 확장 언어 문자열 표시 | 현지화 이름·문장 |
| LOC-002 | 프로그램 UI 언어 파일 | UI 자체의 다국어 선택, 별도 번역 파일 확장 | UI 텍스트 |
| LOC-003 | 실제 Data ID | Localization 키/값 누락 탐지 | Missing 목록 |
| LOC-004 | 게임 설정·기존/타 언어 loc2·다른 Source | Localization 생성 후보 및 사용자 검토 | 사용자 변경/Export |

### 세부 정책

- UI 기본 언어에 해당하는 표시 문자열이 없으면 해당 <code>data_id</code>를 fallback으로 표시한다.
- 데이터 ID와 Localization ID가 중복 또는 충돌할 경우 Source와 원본 파일을 표시하며 ID를 무단으로 바꾸지 않는다.
- 번역 후보를 자동 생성하더라도 사용자 검토 후 저장 및 Export한다.
- Base Game·Steam·Local은 읽기 전용, Workspace 또는 User Custom 복사본에서만 편집.
- 프로그램 자체의 .txt 언어 파일 등록 요구(REQ-GLOBAL-001)와 DD1의 .loc2 Localization 관리는 분리한다. .txt의 실제 문법은 미확정.

### 후속 검증

- 실제 loc2 키-문자열 매핑, 한국어 버전 차이와 기존 문자열 보존, 여러 Source 동일 ID 처리의 확정 규칙.
- 데이터 ID의 현지화 값이 아예 없을 때 Source·다른 언어·게임 데이터에서 후보를 만드는 우선순위.

출처: 원본 LOC-001\~004, 통합 요구사항 v1.0 §8, 개발 계획 B-07.

## 2026-11-26 확정 보강 — UI 언어와 영웅 이름 표시

- 프로그램 UI 언어 파일과 DD1 게임 .loc2는 분리 유지.
- 언어 선택 Dropdown에 UI 언어 파일 드롭 → 검증·등록 성공 시 해당 언어로 자동 전환.
- 언어 설정에서 영웅 기본 이름의 언어별 표시 번역(예: Reynauld → 레이널드)을 수정 가능. 원문 기본 이름은 보존.
- 상태바 사용자 표시 문구는 선택한 프로그램 UI 언어에 맞춰 갱신.
- 언어 파일 .txt 문법, 누락 번역 fallback, 중복 언어 코드 처리 방식은 미확정.

영웅 이름 데이터: <mention url="https://app.notion.com/p/424c68f5db4c8146a765c7e18efce99e">DATA-HERO-NAME-001 — 영웅 기본 이름·표시 번역 기준 — v1.0</mention>. 확정 기록: <mention url="https://app.notion.com/p/424c68f5db4c816d9a5ae61032342277">DEC-UI-002 — UI·검색·즐겨찾기 확정 결정 — v1.0</mention>.


## translation SDD
Source: https://app.notion.com/p/41cc68f5db4c811fbf9fcc4665c6b09d


## 2026-12-03 — FIN 승인 정리

사용자 FIN 권장 처리 위임: 조회 및 최소 편집 P0 확정; 고급 LOC 기존 우선순위, loc2/fallback 상세 검증. 아래 Draft/승인 대기 문구는 과거 이력. Confirmed는 기능 요구사항에 한정하며 보류 설계 및 실제 검증을 승인하지 않는다.

## 2026-12-03 — CL-A 권장 처리 및 현행 기준

직전 Clarify 보완 추천 채택. 최소 공통 편집 P0, 고급 기능 REQ-LOC-001 v1.1 참조. 후보/승인 구분, 보호 토큰 보존, 동일 ID 복수 정상 대사 보존.

사용자 권장 처리 위임에 따른 기능 기준. 기존 ID/버전 및 다른 미확정 항목 유지. 구현 테스트 미실행.

## Clarify 보완 추천 — 번역 공통 기능

CSET-011/HSET-011 연동 최소 생성·수정·조회·ID/태그/변수 검증·Workspace 저장은 P0 의존 기능으로 제안. REQ-LOC-001 v1.1 LOC-005\~014 기존 우선순위는 승인 전 유지. 단어장/어투집/외부 AI 프롬프트/검수는 번역 도구 담당, 각 설정은 동일 기능 참조. 원문/번역 후보/승인 번역 구분; 누락 언어 및 형식 미지원 표시; 원본 불변. 수락 기준 후보: 키/변수 보존, 미승인 후보 자동 적용 금지. 추천 승인 대기.

## 2026-12-03 — SDD v1 문서 정합성 검사

현행 확정 CSET-011은 Localization 생성·수정 연동 P0. 조회 중심 SDD의 후속 범위 문구를 전체 프로젝트 제외로 해석하지 않는다. <mention url="https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8">REQ-LOC-001 — Localization 기능 요구사항 — v1.1</mention> 번역 상세 초안과 대조하여 공통 생성/편집 최소 기능 및 단계 배정을 Clarify에서 보완할 것을 권장한다. 상세 승인 및 기술 검증 상태 유지.

## 목적

Localization 조회 및 다국어 처리에 대한 SDD Specify 기준을 정리한다.

## 요구사항

- 게임 Localization 선택 언어에 맞는 이름을 표시한다. 프로그램 UI 언어와 게임 데이터 언어는 별도 관리한다.
- 게임 문자열은 선택 언어 → 참조 언어 → 영어 → Data ID 순으로 표시하며 누락을 표시한다.
- 최소 조회·생성·수정·보호 토큰 검증·Workspace 저장은 P0; 고급 기능은 REQ-LOC-001 v1.1의 기존 우선순위를 따른다.

## 수락 기준 (초안)

- [ ] Hero의 Localization 누락 시 ID가 표시된다.

- <b>XML 조회 입력.</b> <code>root/language[@id]/entry[@id]</code>에서 <code>koreana</code>의 <code>combat_skill_name_vestal_divine_grace</code>는 신성한 은총이다. Workshop <code>3833652964</code>에서 <code>schinese</code>의 <code>combat_skill_name_nebula_miller_nebula_miller_JN1</code> 및 영어·중국어 <code>.loc2</code> 존재를 확인했다. LOC2 해시·fallback·승계는 별도 검증 항목이다. <mention url="https://app.notion.com/p/418c68f5db4c813d9fb7ddcec37d12e0">DATA-002 — 게임 파일 구조 및 Parser 입력 — v1.0</mention>

## 미확정 / 차기 버전 검토

- loc2 파싱·문자열 병합·언어 fallback 전체 정책은 미확정

## 승인 및 검증 구분

- 원본 근거의 승인 상태: 검토 필요
- 이 SDD 전환 문서 자체는 Draft v1.0이며 별도 사용자 승인 전까지 Confirmed로 변경하지 않는다.
- 구현 완료와 테스트 통과 여부는 GitHub와 검증 기록을 통해 별도 확인한다.

## 원본 근거

<mention url="https://app.notion.com/p/40fc68f5db4c81b682c8f0b55012fd0d">02.01 — Hero Viewer 요구사항 정의서</mention>

## 변경 이력

- v1.0 (2026-11-18): 기존 프로젝트 요구사항을 SDD 형식으로 최초 이관. 미확정 사항은 보류.


## manager
Source: https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9


## 2026-12-03 — CL-A 권장 처리 및 현행 기준

직전 보완 추천 채택. 모드 관리 실제 적용과 내부 계획 구분, 적용 전 영향 확인, 실패 상태 명시, 충돌 후보 근거. MB-01\~20 유지.

사용자 권장 처리 위임에 따른 기능 기준. 기존 ID/버전 및 다른 미확정 항목 유지. 구현 테스트 미실행.

## Clarify 보완 추천 — 도구

MOD-001\~005/ADV 기존 유지. 설치 모드 목록·태그·활성화·순서·Diff·충돌 후보와 제작 Workspace 통합(MB-01\~20) 분리. 활성화/순서 내부 계획과 실제 게임 적용 구분, 적용 전 영향 확인, 실패 시 상태 명시, 동일 ID만으로 충돌 확정 금지. 문서 출력은 PPTX/XLSX/DOCX/TXT, Custom Mod 별도. 수락 기준 후보: 설치 모드 원본 불변, 충돌 후보 근거 표시, 순서 변경 결과와 실제 적용 여부 구분. 신규 추천 승인 대기.

## 2026-12-03 — 상세 요구사항 승인 및 연동 정합화

MB-01\~20 확정. 모드 관리 MOD-001\~005는 설치 모드 관리, 모드 생성은 제작 Workspace 구성·통합 담당. ADV-004는 CSET-013으로 연결.

기준: <mention url="https://app.notion.com/p/42bc68f5db4c8186a208da78ac6c7d1d">SDD-CODEX-SETTING-001 — 도감 설정 요구사항 — v1.0</mention>, <mention url="https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351">SDD-MOD-BUILDER-001 — 모드 생성 요구사항 — v1.0</mention>. 기술 검증 미완료. 기존 문서의 다른 승인 상태 및 버전 유지.

## 2026-12-03 — 도감 설정·모드 생성 정합화

모드 생성 상세 요구사항은 <mention url="https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351">SDD-MOD-BUILDER-001 — 모드 생성 요구사항 — v1.0</mention> 참조. ADV-004 게임 규칙 편집 및 미지원 데이터 보완은 <mention url="https://app.notion.com/p/42bc68f5db4c8186a208da78ac6c7d1d">SDD-CODEX-SETTING-001 — 도감 설정 요구사항 — v1.0</mention>에서 담당하며 실제 Override 가능성 검증 유지. MOD-001\~005 기존 모드 관리 책임 유지.

## 2026-12-03 — Plan 진입 전 공통 정합화 (INT-10/11)

현행 도구 메뉴는 번역 도구/모드 관리/모드 생성/내보내기. 모드 관리: 목록·태그 일괄 관리·모드 검사/Mod Diff·순서·충돌 후보, 독립 출처 필터. 모드 생성: 복수 모드 통합·의존성·충돌·최종 메타데이터. 영웅 스킨 병합은 영웅 스킨 담당, 모드 관리는 결과 참조; 독립 효과 검색기 제거, Effect/Buff 조회 및 공통 검색/파서로 통합. 원본 태그 변경 금지, Workspace 편집. 실제 게임 적용 및 Override 검증 보류.

근거: <mention url="https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1">UI-MASTER-001 — 프로그램 전체 UI 프레임 — v1.1</mention> 및 <mention url="https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79">COMMON-HERO-001 — 영웅 공통 데이터·서비스 설계 — v2.0</mention>. 기존 ID·버전·승인·검증 상태 유지. 최신 사용자 확정 사항만 우선 적용하며 서비스 명칭/구현 방식은 설계 후보. 기존 이력은 보존한다.

<b>문서 ID:</b> REQ-MOD-001<br /><b>버전:</b> v1.0<br /><b>상태:</b> Draft (기존 자료를 재분류한 검토용 초안)

## 이 문서의 목적

모드 목록·메타데이터·충돌 후보·순서·게임 설정 모드 목표를 정의한다.

## 이 문서에 담을 내용

MODMETA-001\~002, MOD-001\~005, ADV-001\~004.

## 현재 확보된 기준

같은 Data ID가 항상 충돌은 아니며 실제 게임 적용 규칙은 검증 필요.

## 작성·검토 항목

- 요구사항과 실제 구현 여부를 구분한다.
- 원본 자료 근거와 관련 문서 ID를 명시한다.
- 입력, 처리, 출력, 제약·우선순위 및 수용 기준을 문서 종류에 맞게 구체화한다.
- 변경 시 문서 버전과 변경 이유를 기록한다.

## 출처

<mention url="https://app.notion.com/p/40fc68f5db4c80ebbb61d1d4658bde93">📁 Darkest Dungeon Mod Tool</mention> 및 제공된 프로젝트 Markdown 자료. 특정 승인 상태는 원본 최신 공식 문서 대조 후 확정.

## 변경 이력

- v1.0: 기존 자료에서 주제·문서 역할을 분리한 최초 이관 초안.

## 통합 상세 요구사항 — Mod Manager / Game Settings

### Mod Metadata

- <code>project.xml</code> 존재 시 Mod 제목을 폴더명만으로 판단하지 않고 Title을 우선한다.
- 대상 요소: Tags, UpdateDetails, Language, Title, VersionMajor.
- 메타 수정은 원본 Mod 대신 Workspace/Export 경로에서 수행한다.

### Mod 관리

| 기존 ID | 요구 기능 | 검증 / 제한 |
| --- | --- | --- |
| MOD-001 | 이름/Title/Version/Language/Tags/Source 목록 | 원본 메타 존재 여부 확인 |
| MOD-002 | Local/Steam 등 Source 구분 | Source Manager 연동 |
| MOD-003 | Mod 활성화 관리 | 프로그램 내부 상태와 실제 게임 적용 분리 |
| MOD-004 | Mod 적용 순서 관리 | 게임의 실제 Load/Override 규칙 조사 필요 |
| MOD-005 | 동일 Data ID/Resource 변경으로 충돌 후보 탐지 | 동일 ID ≠ 실제 충돌, 유형별 분석 규칙 필요 |

### 고급 목표

- ADV-001: Mod Load Order.
- ADV-002: Conflict Analyzer(동일 ID·동일 파일·동일 리소스·Override 가능성).
- ADV-003: Skin / Palette 선택·병합·Export(파일 복사·파일명 충돌 규칙 필요).
- ADV-004: Game Settings Mod Generator: Animation Speed, Game Speed, Inventory/Bag, Quirk 확률 등 실제 Mod Override 가능 항목만 지원.

### 미확정 / 검증

- Mod 순서가 실제 게임에 영향을 주는 규칙과 적용 범위, 활성화 연동 여부.
- 동일 ID가 안전한 중복인지 오류인지 판단하는 데이터 유형별 기준.
- 게임 설정이 Mod Override 가능한지 각 설정의 실제 파일과 로딩 규칙 확인.

출처: 최종 요구사항 §11\~15, AI 개발 계획 B-17/B-18.


## builder
Source: https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351


## 2026-12-03 — Clarify: MB-01\~20 개별 수락 기준 전수 매핑

기존 요구사항과 API-COM-001의 MB-AC01\~10을 근거로 사용자 관찰 가능한 기준을 구체화. 신규 기능/구현 방식 확정 아님. 각 AC-MB는 해당 MB의 정상 및 실패/예외 기준. 모두 미실행. 공통 AC-G01/03/05/09/11/14/15 중 해당 조건 추가 적용.

| 요구사항 | 개별 AC | 조건 | 정상 기대 결과 | 실패/예외 기대 결과 | 기존 MB-AC 참조 |
| --- | --- | --- | --- | --- | --- |
| MB-01 | AC-MB-01 | 명시 저장된 작업 자동 등록 | 저장 후 목록에 한 건 표시; 재저장/재시작 중복 없음 | 자동저장·저장 실패는 신규 등록하지 않음 | 01 |
| MB-02 | AC-MB-02 | 구성 포함/제외 | 선택 변경 및 출처가 구성 명세에 반영 | 필수 참조 제외 시 영향 표시, 원본 불변 | 02,05 |
| MB-03 | AC-MB-03 | 복수 모드 병합 | 비교 및 승인 후 새 Workspace 생성 | 취소/실패 시 입력과 정상본 불변; 스킨 전문 기능 재사용 | 03,06 |
| MB-04 | AC-MB-04 | 구성 분리 | 선택 항목으로 새 Workspace 생성 | 필수 참조 누락 표시; 실패 시 입력 불변 | 03,05 |
| MB-05 | AC-MB-05 | 누락 확인 | 누락 항목과 근거 및 담당 설정 표시 | 탐색 실패와 실제 누락 구분 | 04 |
| MB-06 | AC-MB-06 | 관계 조회 | 직접/역참조와 근거 표시 | 미확인 관계를 확정하지 않음 | 02,04 |
| MB-07 | AC-MB-07 | 의존성 | 필수/선택/외부 및 버전 조건 표시 | 필수 누락·순환 후보 표시, 필수 오류 출력 차단 | 05 |
| MB-08 | AC-MB-08 | 상하위 관계 | 부모/자식 관계 별도 기록 | 상하위 관계만으로 필수 의존성 단정 금지 | 05,07 |
| MB-09 | AC-MB-09 | 호환 패치 | 대상 버전과 변경 근거 비교 후 새 패치 Workspace | 대상 변경 시 재검증; 미확인 호환성 표시 | 03,07 |
| MB-10 | AC-MB-10 | 충돌 | ID/경로/언어 키 비교 및 사용자 해결 이력 | 동일 ID만으로 확정 금지; 승인 없는 덮어쓰기 금지 | 02,03 |
| MB-11 | AC-MB-11 | 권장 순서 | 근거와 제약을 포함한 권장 순서 표시 | 순환/미확인 규칙 표시; 실제 적용 금지 | 05,09 |
| MB-12 | AC-MB-12 | 메타데이터 | 편집된 최종 정보가 출력 대상에 반영 | 내부 메타와 게임 메타 구분; 필수 누락 표시 | 08 |
| MB-13 | AC-MB-13 | 버전 | 저장 이력 조회 및 승인 복원 | 복원 실패 시 정상본 보존; 복원 후 재검증 | 03,07 |
| MB-14 | AC-MB-14 | 관계 시각화 | 관계 목록과 일치하는 그래프 표시 | 근거와 추정 구분; 미확인 관계 표시 | 04,05 |
| MB-15 | AC-MB-15 | 완성도 검증 | 오류/경고/미확인 및 근거 표시 | 필수 오류 및 미확인 필수 규칙 출력 차단 | 05 |
| MB-16 | AC-MB-16 | Export 전달 | 선택 저장본과 검증 결과를 모드 내보내기로 전달 | 직접/통합 경로 동일 최종 검증; 실패 기존 결과 보호 | 08,09 |
| MB-17 | AC-MB-17 | 유형별 구성 | 유형별 개수·ID·출처·포함 상태 표시 | 미분류 항목 Custom/Unknown 표시; 중복 집계 금지 | 02 |
| MB-18 | AC-MB-18 | 다중 조회 | 출처/상태/관계/파일 전환 시 동일 구성 및 선택 유지 | 전환으로 구성 변경·중복 집계 금지 | 02 |
| MB-19 | AC-MB-19 | 설정 연동 | 전문 설정 우선, 없으면 도감 설정으로 이슈 문맥 전달 | 미지원 편집을 성공으로 표시하지 않음 | 04 |
| MB-20 | AC-MB-20 | 재검증 | 수정 후 영향 참조·상하위·패치 상태 갱신 | 이전 검증 무효화; 최신 검증 전 출력 차단 | 07,08 |

매핑 20/20. 실제 DD1 규칙·파일 형식·로드 순서·호환성은 Verify 대상. UI 및 서비스 구현 Plan. 모드 생성 Clarify 종료 권장; 프로젝트 전체 전수 매핑과 별개.

## 2026-12-03 — 모드 생성 요구사항 기준선 및 후속 순서

MB-01\~20 Confirmed 유지. Specify/Clarify 기준선 확정, 개별 AC 전수 대조는 Plan 인계. 후속 권장 순서: 1 화면 구조 및 기능 배치, 2 구성 및 세부 데이터 유형, 3 병합/분리, 4 관계/의존성, 5 충돌/호환 패치, 6 누락 보완/완성도/재검증, 7 메타/버전, 8 모드 내보내기 연동, 9 MB-01\~20 정합성 및 AC 전수 대조. 공통 엔진 상세는 별도 대화; 기존 API-COM-001 참조. 화면 및 구현 방식은 아직 확정하지 않음.

## 2026-12-03 — 후속 작업 범위

사용자 결정: 이 대화의 후속 작업은 도구 > 모드 생성에 집중. 공통 서비스 상세 설계는 별도 대화에서 관리하며 기존 API-COM-001 논리 계약을 참조한다. MB-01\~20 유지. 다음 설계는 모드 생성 화면, 구성 명세, 병합/분리/관계/충돌/검증/버전 사용자 흐름 및 개별 AC 추적. 공통 엔진 구현 및 다른 대분류 상세 설계는 범위 밖.

## 2026-12-03 — 모드 생성 연동 Plan

MB-01\~20과 HSET/CSET/W/LOC 대조: 명시 저장 등록, 전문 편집 라우팅, 구성 유형별 조회, 병합/분리 새 Workspace, 검증 revision 및 직접 Export 공통 계약 <mention url="https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def">API-COM-001 — 공통 Viewer Service 계약 — v1.0</mention>에 상세화. 후속 몬스터/골동품/던전/마을은 capability 확장만 설계. 요구사항 승인 유지.

## 목적 및 승인 범위

도구 → 모드 생성: 개별 설정 결과 통합·병합·분리·의존성·상하위·호환·충돌 관리. MB-01\~16 방향 채택, 세부 유형별 구성 승인. MB-01\~20 상세 요구사항 및 우선순위 사용자 승인(2026-12-03). 기술 검증 별도. 도감 → 설정으로 미지원 데이터 보완.

## 상세 요구사항

| ID | 기능 | 입력 | 처리 | 출력·수용 기준 | 우선순위 |
| --- | --- | --- | --- | --- | --- |
| MB-01 | 목록 | Workspace 목록 | 자동 등록·상태 조회 | 중복 없는 목록 | P0 |
| MB-02 | 구성 | 선택 레코드 | 포함/제외·출처 추적 | 구성 명세 | P0 |
| MB-03 | 병합 | 복수 Workspace/모드 | 비교·선택 후 새 Workspace | 입력 불변 | P0 |
| MB-04 | 분리 | 선택 구성 | 필수 참조 검사 | 새 Workspace | P1 |
| MB-05 | 누락 | 구성/참조 | 누락과 탐색 실패 구분 | 담당 설정 연결 | P0 |
| MB-06 | 관계 | 데이터 ID | 근거 있는 관계 조회 | 관계 목록 | P0 |
| MB-07 | 의존성 | 모드/버전 | 필수·선택·외부 구분 | 누락/순환 후보 | P0 |
| MB-08 | 상하위 | 모드 관계 | 부모/자식과 필수 의존성 분리 | 관계 명세 | P1 |
| MB-09 | 호환 패치 | 대상 모드 | 버전·충돌 비교 | 패치 Workspace | P1 |
| MB-10 | 충돌 | ID/경로/언어 키 | 공통 Diff·사용자 선택 | 근거/해결 이력 | P0 |
| MB-11 | 권장 순서 | 의존성 | 제약 및 순환 검사 | 권장 순서; 실제 적용 별도 | P1 |
| MB-12 | 메타 | 구성/기본 메타 | 최종 정보 편집 | 패키지 메타 | P0 |
| MB-13 | 버전 | 변경본 | 공통 이력·복원 | 버전 기록 | P1 |
| MB-14 | 시각화 | 관계 명세 | 근거/추정 구분 | 관계 그래프 | P1 |
| MB-15 | 완성도 | 구성/검증 | 필수 오류·미확인 검사 | 검증 결과 | P0 |
| MB-16 | Export | 검증 Workspace | 데이터 파일 > 모드 내보내기 전달 | 최종 검증 요청 | P0 |
| MB-17 | 유형별 구성 | 레코드/리소스 | 메뉴와 독립된 유형 분류 | 유형별 개수·ID·출처·포함 상태 | P0 |
| MB-18 | 다중 조회 | 동일 구성 명세 | 출처/상태/관계/파일 기준 전환 | 선택 유지; 집계 중복 방지 | P0 |
| MB-19 | 도감 설정 연동 | 누락/미지원 이슈 | 담당 설정 없으면 도감 설정 이동 | Workspace/이슈 문맥 유지 | P0 |
| MB-20 | 재검증 | 수정 결과 | 영향 참조 및 상하위/패치 재검증 | 이전 검증 무효화·상태 갱신 | P0 |

## 구성 및 화면

개요/구성/병합/관계/충돌/검증/버전. 구성은 메뉴 대분류가 아닌 Hero, Combat Skill, Camping Skill, Effect, Buff, Monster, Trinket, Quirk, Disease, Affliction/Virtue, Curio, Item, Region, Encounter/Mash, Quest, Town Event, Building/District, Estate, Loot, Localization, Skin/Palette, Animation, FX, Audio, UI, Game Rules, Metadata, Custom/Unknown 등 확장형 유형 후보. 출처/변경 상태/관계/파일별 동일 구성 조회. 유형별 분류 및 집계는 검증 필요.

## 병합 및 관계 정책

새 Workspace 생성, 입력 불변, 무단 덮어쓰기 금지. 동일 ID는 충돌 후보이지 확정 충돌 아님. 파일 경로·언어별 키·참조·리소스 비교. 스킨 병합은 전문 스킨 기능 재사용. Parent/Child, Requires/Optional, Extends, Overrides, Compatibility, Conflicts, Includes, Load Order 관계 후보; 게임 엔진 강제 규칙으로 간주하지 않음. 외부 의존성과 포함 복사 구분, 권리 확인. 실제 로드 순서·Override·패치 호환성 검증 필요.

## 수용 기준

각 행 입력/처리/출력 기준으로 검증. 저장된 개별 작업 자동 등록, 병합 입력 불변, 누락 이슈에서 담당 설정 이동 및 수정 후 재검증, 필수 오류 출력 차단. 직접 Export 경로 유지. 모드 관리의 실제 활성화·순서와 분리. 모두 미검증.

## 공통 기준

<mention url="https://app.notion.com/p/42bc68f5db4c81369be2ca4c5a344f54">00. 공통 설계 Master 및 작업 가이드</mention>, <mention url="https://app.notion.com/p/42bc68f5db4c8158ae79f95e10bb220a">12. Workspace 및 공통 편집</mention>, <mention url="https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2">REQ-EDIT-001 — Workspace·Import·Export 요구사항 — v1.0</mention>, <mention url="https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9">REQ-MOD-001 — Mod Manager 및 설정 모드 요구사항 — v1.0</mention>. 원본 불변, 공통 서비스 재사용, 필수 오류/미확인 필수 규칙 Export 차단. 승인과 기술 검증 분리.


## document
Source: https://app.notion.com/p/41cc68f5db4c8106bb3eef466c99a043


## 2026-12-03 — FIN 승인 정리

사용자 FIN 권장 처리 위임: 기능 방향 확정. PPTX/XLSX/DOCX/TXT만 현행 범위. PDF/MD 제외. 템플릿·이미지·확률 상세 Plan/Verify 보류. 아래 Draft 문구는 과거 이력. 구현 미검증.

## 2026-12-03 — CL-A 권장 처리 및 현행 기준

출력 범위·형식·템플릿 선택, 누락 정보 및 실패 표시 보완. PPTX/XLSX/DOCX/TXT 유지. 출력 실패 기존 정상 결과 보호. 사용자 예시 및 세부 템플릿은 미확정 유지.

사용자 권장 처리 위임에 따른 기능 기준. 기존 ID/버전 및 다른 미확정 항목 유지. 구현 테스트 미실행.

## 2026-12-03 — Plan 진입 전 공통 정합화 (INT-12)

2026-11-28 사용자 확정 REQ-EDIT-001에 따라 현행 문서 출력 형식은 PPTX/XLSX/DOCX/TXT. 기존 PPTX/MD/TXT/PDF 문구는 과거 초안이며 현행 지원 목록이 아니다. PDF는 제외, MD는 현행 확정 목록에 없음. 도구 > 내보내기와 데이터 파일 > 모드 내보내기 분리. 기존 수락 기준 유지, 실제 출력 테스트 미실행.

근거: <mention url="https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1">UI-MASTER-001 — 프로그램 전체 UI 프레임 — v1.1</mention> 및 <mention url="https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79">COMMON-HERO-001 — 영웅 공통 데이터·서비스 설계 — v2.0</mention>. 기존 ID·버전·승인·검증 상태 유지. 최신 사용자 확정 사항만 우선 적용하며 서비스 명칭/구현 방식은 설계 후보. 기존 이력은 보존한다.

## 목적

데이터 기반 설명집 Export 기능 중 다중 형식 Export의 요구사항을 정의한다.

## 요구사항

- 동일한 문서 데이터 모델에서 PPTX·XLSX·DOCX·TXT로 출력한다. PDF 제외, MD는 현행 확정 범위 아님.

## 입력

- Source별 정규화된 게임 데이터 및 Viewer 선택 항목
- 필요 시 이미지·Localization·관계·원본 필드

## 처리

- Parser / Data Index의 결과만 읽기 전용으로 사용
- 공통 Document Data Model로 정리 후 Template Renderer에 전달

## 출력

- PPTX / XLSX / DOCX / TXT (현행 확정 출력 형식)

## 수락 기준 초안

- [ ] 형식별 내용 일관성, UTF-8 한글, 누락 필드 처리 검증.
- [ ] 원본 게임·모드 파일을 수정하지 않는다.

## 예시 및 미확정

- 예: 골동품 '가주의 상자'의 탐색·보상·이벤트 관련 값 및 상호작용 결과 설명. 현재 예시는 레이아웃 용도이며 실제 확률을 뜻하지 않는다.
- 사용자 PPT 예시 수령 후 필드·레이아웃·페이지 구성·이미지 정책을 재정의한다.
- 원본값과 실제 발생 확률의 차이, 조건부 결과 및 계산 방식은 실제 데이터 검증 후 확정한다.
- 이 문서는 Draft이며 승인 전 기존 확정 요구사항을 변경하지 않는다.

## 변경 이력

- v1.0 (2026-11-18): 신규 설명집 Export 요구사항 초안 등록.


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


## Current trace decisions and open gates (review candidates)
- LOC-001~004 legacy retained; LOC-005~027 current, LOC-014 excluded v1. Minimum shared read/create/edit/token validation/save P0 per latest CL-A, full conversion and advanced priorities unchanged. External AI candidates only, user review; no internal API. Duplicate dialogue IDs may be legitimate. Hash recovery unknown stays unknown.
- MODMETA-001~002, MOD-001~005, ADV-001~004 retained; ADV-003 owned by Hero Skin, ADV-004 standalone Codex settings v2, not a v1 implementation dependency. Mod Diff and bulk tags retained; original mods unchanged. Actual activation/load order not inferred from internal planning.
- MB-01~20 and AC-MB-01~20 existing mapping 20/20. MB-19 fallback to standalone Codex settings conflicts with v1 scope: preserve source, propose unavailable destination notice and issue context, no mandatory v2 dependency; user review required. Explicit save only auto registration. Merge/split new Workspace; no original edits.
- SDD-DOC-004: PPTX/XLSX/DOCX/TXT only; PDF/MD excluded. Document export distinct from Custom Mod export. Templates/images/probabilities pending; no fabricated values.
- Candidate AC (not approved): LOC-009 reject changed protected tokens/wrong job, preserve legitimate duplicate dialogue; LOC-016/017 failed update retains active version and user materials; MOD-004 order preview does not apply game changes; MOD-005 same ID with distinct sources is candidate only; MODMETA title from project.xml, edits Workspace only; MB-19 unsupported destination shows reason and preserves issue context; DOC-004 four formats preserve same selected content, Korean text, missing markers and existing good output on failure.
- Technical gates: LOC/LOC2/XML roundtrip and hash/key mapping, duplicate dialogue matching, actual mod metadata/override/load order/activation, dependency and patch validity, workspace revision/rollback, game recognition, four output formats and image/license/template fidelity. No actual game or output tests performed.
- Historical full semantic comparison and per-ID AC completion remain PLAN-01-08/09. No new confirmed omissions claimed.
