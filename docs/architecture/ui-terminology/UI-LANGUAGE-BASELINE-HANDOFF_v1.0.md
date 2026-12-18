# 프로그램 UI 언어 파일 v1.0 기준본 및 프론트엔드 인계

- 상태: CATALOG_V1_BASELINE_FIXED / STATIC_CHECKS_PASSED / RUNTIME_NOT_RUN
- 기준본 고정 커밋: `eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1`
- 작업 브랜치: `docs/ui-terminology-inventory-20261207` / [Draft PR #55](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/pull/55) / main 미병합
- 범위: 프로그램 UI 문자열 카탈로그. 게임 데이터 번역, 신규 요구사항, 프론트엔드 설계 및 구현은 제외.
- 사용자 요청에 따라 현재 1,189개 키 기준의 파일 제작·정적 검증 작업을 종료하고 보존한다. V3 이상 전체 화면 확정·구현 또는 문자열 인벤토리 제공 시 변경분 번역을 재개한다. 이는 SDD 동결, 제품 출시 승인, 전체 V3 문자열 확정이 아니다.

## 1. 기준본 파일 명세 및 무결성

기본 13개(en 포함)와 별도 사용자판 ko2 1개, 총 14개 × 1,189개 = 16,646개 키-값 항목. 각 파일의 `schema_version=1`, `version=1.0.0`. 고정 커밋의 실제 blob과 v1.1 감사 기록의 blob 일치 확인. SHA는 Git blob ID이며 일반 파일 SHA-256 해시가 아니다.

| 언어 ID | 고유명 | 고정 파일 | Git blob ID | 키 수 |
| --- | --- | --- | --- | ---: |
| en | English | [Languages/Default/en.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/Languages/Default/en.json) | `dadb24e483799548d33c026cecc761cdaf86835b` | 1189 |
| ko | 한국어 | [Languages/Default/ko.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/Languages/Default/ko.json) | `cd857c08595972a05fe7d64f5610f3ed1ded158e` | 1189 |
| ja | 日本語 | [Languages/Default/ja.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/Languages/Default/ja.json) | `0e8613cd3a1ed72ad63520aeba8ac5c877f572bb` | 1189 |
| zh-CN | 简体中文 | [Languages/Default/zh-CN.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/Languages/Default/zh-CN.json) | `824a47c3103622989765c1530daf81ff0c7023c6` | 1189 |
| zh-TW | 繁體中文（台灣） | [Languages/Default/zh-TW.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/Languages/Default/zh-TW.json) | `aba596c2b7765f5cada0debe5c022631a49aaece` | 1189 |
| fr | Français | [Languages/Default/fr.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/Languages/Default/fr.json) | `b96539976d0d8cf235c97a7dfa2d81bc23555d3c` | 1189 |
| de | Deutsch | [Languages/Default/de.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/Languages/Default/de.json) | `a4d74c38f2d7ec16b89e82d163514a06f6847615` | 1189 |
| es-ES | Español (España) | [Languages/Default/es-ES.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/Languages/Default/es-ES.json) | `0c3559566743c49ebfc0fb1ecc55f73156a1e39f` | 1189 |
| it | Italiano | [Languages/Default/it.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/Languages/Default/it.json) | `b2cedd913320afbde36d8352c0cb29012fb3a541` | 1189 |
| ru | Русский | [Languages/Default/ru.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/Languages/Default/ru.json) | `539c4727f004b3d287f055db33b34a5f0db724ad` | 1189 |
| pl | Polski | [Languages/Default/pl.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/Languages/Default/pl.json) | `6ed160f60531f6dfacd92eb59f1d9f2cf8e2414d` | 1189 |
| cs | Čeština | [Languages/Default/cs.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/Languages/Default/cs.json) | `90ddcaae8b096420aa848ad402f3c91e401d72ac` | 1189 |
| pt-BR | Português (Brasil) | [Languages/Default/pt-BR.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/Languages/Default/pt-BR.json) | `43d30b8e79ba42865f191e9fdc6355ae6c2b1e80` | 1189 |
| ko-x-project | 한국어 (프로젝트) | [Languages/User/ko2.json](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/Languages/User/ko2.json) | `043a3a020a9b9b5b6341e25d35e27918acd659ff` | 1189 |

- zh-TW는 별도 프로그램 추가 언어이며 DD1 공식 게임 번역 지원을 주장하지 않는다.
- ko2.json은 language_id=ko-x-project인 독립 전체 카탈로그이며 희소 override 파일이라고 간주하지 않는다. 사용자 지정 용어(버프/디버프, 절망 등)를 유지한다. 실제 로더 등록/우선순위는 기존 CFG03 설계 및 별도 프론트엔드 작업에서 확인.
- 모든 언어는 동일한 영어 키 집합을 유지. 새 언어 등록이나 실제 런타임 선택 가능 여부는 미검증.
- 패키지 메타데이터 1.0.0과 통합 감사 문서 v1.1은 다른 버전이다. 이번 기준본 확정은 기존 파일 내용·버전 변경이 아니라 검증된 스냅샷 지정이다.

## 2. 근거 및 현행 검증

| 자료 | 역할 |
| --- | --- |
| [UI-TERMINOLOGY-MASTER v1.0](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/docs/architecture/ui-terminology/UI-TERMINOLOGY-MASTER_v1.0.json) | 영어 기준, 원천/문맥/변수/근거, 이전 메뉴 설계 연결 |
| [UI-CATALOG-CROSS-LOCALE-REVIEW v1.1](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/docs/architecture/ui-terminology/UI-CATALOG-CROSS-LOCALE-REVIEW_v1.1.json) | 현행 14개 저장본의 검증 결과, 정책, 44개 용어 매트릭스 |
| [UI-CATALOG-ALIGNMENT-CHANGES v1.1](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/docs/architecture/ui-terminology/UI-CATALOG-ALIGNMENT-CHANGES_v1.1.json) | 수정 142개 값의 전후 기록 |
| [UI-CATALOG-CROSS-LOCALE-AUDIT v1.0](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/eea95c7dec29a111f1c3da6b5e8e29de9ad33ee1/docs/architecture/ui-terminology/UI-CATALOG-CROSS-LOCALE-AUDIT_v1.0.json) | 과거 발견 사항; 현행 통과 증거로 대체하지 않음 |
| [PLAN-05-08 Settings](https://app.notion.com/42dc68f5db4c81fcb477fa95c7da9738) | 기존 언어 및 설정 설계 후보, 작업 이력 |
| [V3 요구사항 통합 기준선](https://app.notion.com/p/42ec68f5db4c81608d32f62b200981b0) | 향후 변경 대조 기준; 현행 언어 파일의 전체 커버리지 증거 아님 |

통합 감사 결과: 14개 파일 정적 검증 PASS. 키 누락/추가/중복/빈 값/변수/줄바꿈/양끝 공백/지정 보호 토큰/bytes= 및 메타데이터 불일치 0. 이전 135개 토큰 쌍, 3개 공백, 6개 bytes= 차이 해소. 9개 파일 142개 값 변경(진단·형식 132, 공통 용어 10). XP/RO 표시용 약어 예외 13건, 동일 영어 81개 그룹 중 문맥 차이 4개(Export, Empty, Partial, Ready) 유지. 이전 개별 언어 검증 기록은 해당 과거 blob에 대한 역사 증거다. 이번 작업은 저장본 해시 일치, 메타데이터, 키 집합 및 변수 재확인으로 기존 정적 감사 결과를 계승한다. 정적 검사 범위의 통과이며 런타임 검증 아님.

## 3. 언어 파일 이용 및 유지 규칙

- UTF-8 JSON, 최상위 schema_version, language_id, display_name, native_name, version, author, keys. keys는 flat 문자열 키-값 사전.
- en.json을 기준으로 번역. 번역 키, 변수 이름 및 개수, 필요한 줄바꿈·공백, 기술 식별자 보존. 문맥이 다른 같은 영어는 별도 키 유지.
- 실제 route ID, record/data ID, game key, enum 값, ErrorCode, 경로, 원본 값, 실행 구문 변경 금지. 표시용 문자열만 번역.
- 기존 진단 템플릿의 PARTIAL/REGISTERED/UNREGISTERED DRAFT/DIRTY/BLOCKED/TRUNCATED/UNRESOLVED/UNKNOWN/STALE 표식과 RecordRef, bytes=, SHA-256 등 감사 범위 리터럴 유지. 이는 편집 규칙이며 기계 파싱을 가정하지 않는다.
- 일반 상태/권한 표시문구, 능력치 약어는 번역 가능. XP/RO 예외는 감사에 기록된 사용자용 문구에 한정. 사용자판의 고유 용어 유지.
- 기존 Settings 설계 후보의 UI 언어와 게임 데이터 Localization 분리, 유효 사용자 override → 선택 기본 언어 → 기본 영어 → 내부 키 규칙을 참고. ko2와 희소 override의 실제 연동은 별도 작업에서 확인하며 경로/구현을 여기서 확정하지 않는다.

실제 키 예시: `common.save`, `common.cancel`, `menu.hero.viewer`, `stat.accuracy`, `label.skill_recordref_value_value` (변수 `{record_ref_record_id}`, `{value_binding_status}`). 키는 기존 카탈로그 조회용이며 새로운 API/route 계약을 만들지 않는다.

## 4. 프론트엔드 담당에게 전달할 사항 (안내 전용)

| 연계 필요사항 | 인계 기준 | 상태 |
| --- | --- | --- |
| 키 연결 | 확정 UI 문자열 ↔ 기존 카탈로그 키, 새 키·문맥 정보 제공 | 미실시 |
| 언어 로드 및 등록 | 13개 기본 파일, ko2 별도, UTF-8 및 메타데이터 확인; 기존 english/koreana 설정 호환 | 미검증 |
| 언어 변경/폴백 | 기존 PLAN-05-08 CFG03 및 T06~08 설계 참조; 실제 선택/재시작/오류 처리 확인 | 미검증 |
| 사용자 번역 | 기본 제공 파일 보호, 사용자 언어와 override 구분, 사용자 변경 보존 | 미검증 |
| 표시 및 보호 | 글꼴, 한중일/키릴/악센트, 긴 문자열/줄바꿈, 변수 전달, 상태/권한 표시 | 미검증 |
| 게임 데이터 독립성 | UI 언어 변경 시 game localization/원본/ID/route 불변 | 미검증 |
| 전체 문자열 인계 | 확정 화면/컴포넌트별 실제 문자열 목록, 키/영문/문맥/변수/소스 커밋 및 변경 사항 제공 | 대기 |
| UAT | 실제 프로그램 UI에서 언어 선택 및 화면 검수 | 미실시 |

위 표는 연계 체크리스트이며 새로운 요구사항/설계/구현 지시가 아니다. 기존 승인 문서가 우선. 코드 수정, 로더 작성, 메뉴 배치, SDD 변경, 제품 합격 판단은 본 작업에서 하지 않는다.

## 5. 이후 번역 작업 재개 절차

1. V3 이상 프론트엔드 확정·구현 후 실제 노출 문자열 인벤토리를 별도 개발 작업에서 받는다. 기준 커밋/화면/컴포넌트/현재 키/영문/문맥/변수/변경 유형을 함께 받는 것을 권장한다.
2. 고정 en.json 1,189개와 대조해 동일/추가/영문 변경/문맥 변경/미사용으로 분리한다. 메뉴 이동은 동일 의미일 때 기존 키 재사용, 미사용 키는 근거 없이 삭제하지 않는다.
3. 추가·변경된 영어 기준만 검토 후 12개 기본 번역 및 사용자판의 변경분을 작성한다. 동일 키의 기존 값은 보존한다. 실제 게임 용어는 해당 원본이 확인되는 경우 근거와 함께 대조한다.
4. 전체 언어 키/변수/형식/보호 토큰/메타데이터 재검증 및 공통 용어 확인. 변경 기록과 새 기준본 commit/blob 기록. 새 버전 번호는 당시 변경 범위에 따라 결정한다.
5. Notion 및 GitHub에 새 스냅샷과 차이 기록을 저장. 실제 로더/렌더링/UAT 확인은 별도 프론트엔드 작업에서 처리.

## 6. 완료 판단 및 잔여

현재 1,189키 범위의 프로그램 언어 파일 제작·정적 검증·기준본 보존은 완료. 원본 게임 XML/LOC2 동일 빌드 및 문자열 ID 미확보에 따른 공식 용어 직접 대조, Trap Resistance 의미 차이, 폴란드어 Resolve 등 잠정 용어, 원어민 검수는 확인 필요. 과거 메뉴 맵 및 일부 코드 기반 사전이므로 현행 V3 전체 커버리지 또는 최신 main 런타임 동작을 보증하지 않는다. 미확정 기능의 문자열을 임의 제작하지 않는다.

다음 추천 작업: 언어 자료를 보존한 상태로 대기. 실제 V3 이상의 프론트엔드 문자열 목록 제공 시 신규·변경 문자열 번역 재개. 원본 언어 파일 확보 시 공식 용어 직접 검증은 독립적으로 가능. Draft PR #55 유지, main 미병합. SDD, 프로그램 코드, 설계, 게임 원본 변경 없음.
