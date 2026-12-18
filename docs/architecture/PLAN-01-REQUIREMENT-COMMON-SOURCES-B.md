## Source 42bc68f5db4c81aa9b51ec8a7ef88dc9

## 목적 및 적용 범위

NAV-001\~006. 실제 근거와 사용자/AI 제안 분리. RecordRef/RouteRegistry/NavigationContext 후보. 미구현 안내 및 복귀 상태 복원.

## 기준 문서

<mention url="https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a">SDD-VIEW-001 — 공통 Viewer 검색·목록·상세 — v1.0</mention> / <mention url="https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79">COMMON-HERO-001 — 영웅 공통 데이터·서비스 설계 — v2.0</mention>

## 관리 상태

목차 및 참조 가이드 v1.0. 원문 승인 상태 유지. 신규 상세 계약 및 기술 검증은 미완료. 기존 문서를 복제하거나 대체하지 않는다.

## Source 42bc68f5db4c812e87b6f346bcf54b53

## 목적 및 적용 범위

공통 Resource/RuntimeAdapter 재사용 후보. Spine 2.1.25/27, Atlas/FX, 시간 기반 재생, 자원 해제. 영웅 팔레트/스킨 병합 규칙은 영웅 고유. 다른 대분류 호환 미검증.

## 기준 문서

<mention url="https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79">COMMON-HERO-001 — 영웅 공통 데이터·서비스 설계 — v2.0</mention>

## 관리 상태

목차 및 참조 가이드 v1.0. 원문 승인 상태 유지. 신규 상세 계약 및 기술 검증은 미완료. 기존 문서를 복제하거나 대체하지 않는다.

## Source 42bc68f5db4c8158ae79f95e10bb220a

## 목적 및 적용 범위

CFG-06 W-01\~26. 원본 불변, 복사/편집/저장/복구/Import, 기본 Skip+알림, 승인 없는 overwrite 금지. Undo/Redo는 지원 편집기 범위 검토.

## 기준 문서

<mention url="https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1">UI-MASTER-001 — 프로그램 전체 UI 프레임 — v1.1</mention> / <mention url="https://app.notion.com/p/41cc68f5db4c815dad90f2931cf3eb83">SDD-WORK-001 — Workspace Copy 및 Export — v1.0</mention> / <mention url="https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2">REQ-EDIT-001 — Workspace·Import·Export 요구사항 — v1.0</mention>

## 관리 상태

목차 및 참조 가이드 v1.0. 원문 승인 상태 유지. 신규 상세 계약 및 기술 검증은 미완료. 기존 문서를 복제하거나 대체하지 않는다.

## Source 42bc68f5db4c819fb693d002b7fe37e8

## 2026-12-03 — 모드 생성 연동 Plan

ModCreationService 단일 구현, Workspace/Relation/Validation/Navigation/Export 재사용. 상세 계약 <mention url="https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def">API-COM-001 — 공통 Viewer Service 계약 — v1.0</mention>. 도감 설정·영웅 설정·스킨·번역 연동, 후속 대분류 확장. Plan 초안.

## 2026-12-03 — 상세 요구사항 승인 및 연동 정합화

CSET-001\~024 및 MB-01\~20 사용자 승인. 자동 등록과 직접 Export는 병행하며 모드 생성 경유를 강제하지 않는다. 공통 충돌·관계·검증 기능 재사용.

기준: <mention url="https://app.notion.com/p/42bc68f5db4c8186a208da78ac6c7d1d">SDD-CODEX-SETTING-001 — 도감 설정 요구사항 — v1.0</mention>, <mention url="https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351">SDD-MOD-BUILDER-001 — 모드 생성 요구사항 — v1.0</mention>. 기술 검증 미완료. 기존 문서의 다른 승인 상태 및 버전 유지.

## 2026-12-03 — 도감 설정·모드 생성 정합화

사용자 확정: 도감 설정 및 각 전용 설정 결과는 Workspace를 통해 모드 생성에서 통합 관리. 구성은 메뉴 대분류 아닌 세부 데이터 유형. 병합·관계·의존성·호환성 관리, 누락은 담당 설정으로 연결. 상세 기준 <mention url="https://app.notion.com/p/42bc68f5db4c8186a208da78ac6c7d1d">SDD-CODEX-SETTING-001 — 도감 설정 요구사항 — v1.0</mention>, <mention url="https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351">SDD-MOD-BUILDER-001 — 모드 생성 요구사항 — v1.0</mention>. 기존 직접 Mod Export 유지.

## 목적 및 적용 범위

모드 관리/생성/Custom Mod 출력/문서 출력 책임 분리. 문서 PPTX/XLSX/DOCX/TXT. 원본 불변 및 검증 후 출력.

## 기준 문서

<mention url="https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2">REQ-EDIT-001 — Workspace·Import·Export 요구사항 — v1.0</mention> / <mention url="https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9">REQ-MOD-001 — Mod Manager 및 설정 모드 요구사항 — v1.0</mention> / <mention url="https://app.notion.com/p/41cc68f5db4c8106bb3eef466c99a043">SDD-DOC-004 — 다중 형식 Export — v1.0</mention>

## 관리 상태

목차 및 참조 가이드 v1.0. 원문 승인 상태 유지. 신규 상세 계약 및 기술 검증은 미완료. 기존 문서를 복제하거나 대체하지 않는다.

## Source 42bc68f5db4c81bd9161ddea6652e306

## 목적 및 적용 범위

CFG-01\~08 기존 승인 유지, CFG-09 AI 연동 추가. 설정 정책은 UI Master 단일 기준. 도메인 설정은 해당 대분류 책임.

## 기준 문서

<mention url="https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1">UI-MASTER-001 — 프로그램 전체 UI 프레임 — v1.1</mention> / <mention url="https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d">SDD-MCP-001 — 외부 AI 연동 요구사항 — v1.0</mention>

## 관리 상태

목차 및 참조 가이드 v1.0. 원문 승인 상태 유지. 신규 상세 계약 및 기술 검증은 미완료. 기존 문서를 복제하거나 대체하지 않는다.

## Source 42bc68f5db4c813a9685dcbac1afa83c

## 목적 및 적용 범위

프로그램 전역 공통 기능. SDD-MCP-001 Confirmed 방향 유지. 기본 OFF, 조회 기본 허용, 변경/삭제/덮어쓰기/Export 명시 승인, UI와 동일 Backend, 최소 권한·revision·로그·원본 보호. 자체 채팅 제외. 실제 연결 및 Plan 진입 조건 미충족.

## 기준 문서

<mention url="https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d">SDD-MCP-001 — 외부 AI 연동 요구사항 — v1.0</mention>

## 관리 상태

목차 및 참조 가이드 v1.0. 원문 승인 상태 유지. 신규 상세 계약 및 기술 검증은 미완료. 기존 문서를 복제하거나 대체하지 않는다.

## Source 42bc68f5db4c81f99a2cd3b53ac418d9

## 2026-12-03 — 모드 생성 연동 Plan

Mod Builder 상세 논리 계약은 <mention url="https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def">API-COM-001 — 공통 Viewer Service 계약 — v1.0</mention>에 추가. 기존 공통 타입 재사용, 별도 ModBuilderService 구현 금지. Plan 초안.

## 목적 및 적용 범위

공통 서비스 후보 Source/Scanner/Parser/Index/Search/Localization/Relation/Navigation/Resource/Workspace/Validation/Export. UI/MCP 동일 서비스. 도메인 서비스만 확장. 시그니처 미확정.

## 기준 문서

<mention url="https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def">API-COM-001 — 공통 Viewer Service 계약 — v1.0</mention> / <mention url="https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79">COMMON-HERO-001 — 영웅 공통 데이터·서비스 설계 — v2.0</mention> / <mention url="https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d">SDD-MCP-001 — 외부 AI 연동 요구사항 — v1.0</mention>

## 관리 상태

목차 및 참조 가이드 v1.0. 원문 승인 상태 유지. 신규 상세 계약 및 기술 검증은 미완료. 기존 문서를 복제하거나 대체하지 않는다.

## Source 42bc68f5db4c8191ad71e38f28f02ff6

## 목적 및 적용 범위

CFG-07 LG-01\~22 및 StatusBar. 없음/오류/미지원/미검증/충돌 구분. 민감정보 로그 제외. 상태 코드/표시 문구 분리.

## 기준 문서

<mention url="https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1">UI-MASTER-001 — 프로그램 전체 UI 프레임 — v1.1</mention> / <mention url="https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d">SDD-MCP-001 — 외부 AI 연동 요구사항 — v1.0</mention>

## 관리 상태

목차 및 참조 가이드 v1.0. 원문 승인 상태 유지. 신규 상세 계약 및 기술 검증은 미완료. 기존 문서를 복제하거나 대체하지 않는다.

## Source 42bc68f5db4c81a9afbdcc5f0a0f3d68

## 목적 및 적용 범위

요구사항 승인과 실제 검증 분리. 원본 해시, 동일 ID 출처, 파싱, UI/MCP 일치, 저장/복구, 관계 이동 등 적용 범위별 Given/When/Then. 미실행은 미검증.

## 기준 문서

<mention url="https://app.notion.com/p/41cc68f5db4c81b09533fb6dc500f47c">SDD-TEST-001 — 수락 기준 및 변경 검증 — v1.0</mention> / <mention url="https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d">SDD-MCP-001 — 외부 AI 연동 요구사항 — v1.0</mention>

## 관리 상태

목차 및 참조 가이드 v1.0. 원문 승인 상태 유지. 신규 상세 계약 및 기술 검증은 미완료. 기존 문서를 복제하거나 대체하지 않는다.

## Source 42bc68f5db4c81d3bceaff30067f55b6

## 2026-12-03 — 최종 범위 및 공통 적용 기준

SDD v1은 공통 기반·메인 프레임·데이터 파일·검색·즐겨찾기·설정·MCP·영웅 6개·도구 4개. 대분류 도감 제외, 영웅 도감 유지. 기존 AUD-D01\~16 책임 구분 채택, 범용 도감 설정은 후속 후보이며 미지원 편집은 안내. AC-G01\~15 및 COM-AC01\~12 적용 가능한 범위 유지. 개별 ID/AC 전수 대조 및 실제 구현 검증은 Plan/Tasks의 필수 추적 작업으로 이관하며 완료로 표시하지 않는다.

## 2026-12-03 — 모드 생성 연동 Plan

모드 생성 설정 대조: 영웅 HSET/HS, 도감 CSET, 번역 LOC, 데이터 파일 W/Export, 메인 설정 CFG 및 모드 관리 분리. 몬스터/골동품/던전/마을 상세 미확정, capability 확장만. <mention url="https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def">API-COM-001 — 공통 Viewer Service 계약 — v1.0</mention> 참조.

## 2026-12-03 — CL-A 권장 처리 결과

메인 프레임/데이터 파일/영웅/도감/도구의 보완 기준 채택. CV-01\~15 및 영웅 스킨 원문 참조 SDD 등록. HD-U02 편집 영웅 설정 담당. COM-X01\~12 적용, 공통 AC-G01\~15는 SDD-TEST-001 참조. 후속 대분류 제외. 기술 검증 및 원문별 AC 전수 매핑 미완료.

## SDD v1 기능 책임 검사 AUD-D01\~16

D01 목록/카드 공통, D02 검색 공통(번역 검색 UI 별도), D03 리소스 공통+영웅 스킨, D04 전문/범용 설정 구분, D05 구성 계산/뷰어 결과, D06 출현 참조만, D07 기벽/골동품 관계 참조, D08/09 후속 버전, D10 충돌 공통, D11 스킨 병합 전문 기능, D12 번역 공통, D13 Workspace 공통, D14 문서 출력 공통, D15 MCP 권한 있는 기존 기능 호출, D16 검증 범위별 재사용. 기존 결정 유지, 중복 구현 검증 아님.<br />영웅 6개: 목록 HL/HC, 뷰어 HV-RANGE-001\~003, 구성 HB-002/006, 도감 HD, 스킨 REQ-HERO-SKIN-001, 설정 HSET 참조. 스킬 범위 최신 문서 존재. 영웅 구성 가상 변경과 실제 설정 편집 분리. 신규 추천: 사용자 등록 관계 편집 담당 화면 Clarify, 공통/전용 Effect 편집 경계 명시, 영웅 스킨 SDD 참조 등록. 기술 검증 및 승인 상태 유지.<br />메인 프레임/데이터 파일/도감/도구 보완 추천은 각 SDD-UI/DS/WORK/LOC 및 REQ-DATA/MOD 문서에 기록. 승인 전 추천으로 관리.

## 2026-12-03 — SDD v1 문서 정합성 검사

현행 SDD v1 적용 현황: 메인 프레임/데이터 파일/영웅/도감/도구. 영웅 요구사항 반영, 도감 설정(CSET) 및 모드 생성(MB) 공통 Workspace·관계·검증·Export 연동 확정. 도감 개별 Viewer 및 도구 나머지, 메인 프레임/데이터 파일 상세 적용 매핑은 후속 Clarify 검사. 몬스터·골동품·던전·마을 상세 적용은 후속 버전, 필수 참조만 현재 범위. MCP 전역 정책 유지. 모두 구현 검증 별도.

## 목적 및 적용 범위

영웅: 요구사항 반영(구현 미검증). 다른 대분류: 미검토, 적용 여부를 개별 Specify에서 결정. 공통 경로/검색/언어/관계/이동/즐겨찾기/Workspace/리소스/Export/MCP 각각 적용·선택·해당 없음·미검토 기록. MCP는 전역 기능이며 도구 공개는 구현·권한 확인 후.

## 기준 문서

<mention url="https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a">SDD-VIEW-001 — 공통 Viewer 검색·목록·상세 — v1.0</mention> / <mention url="https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79">COMMON-HERO-001 — 영웅 공통 데이터·서비스 설계 — v2.0</mention> / <mention url="https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d">SDD-MCP-001 — 외부 AI 연동 요구사항 — v1.0</mention>

## 관리 상태

목차 및 참조 가이드 v1.0. 원문 승인 상태 유지. 신규 상세 계약 및 기술 검증은 미완료. 기존 문서를 복제하거나 대체하지 않는다.
