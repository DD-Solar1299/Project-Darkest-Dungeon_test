# CR-V2-ERR-001 R001

Notion: https://app.notion.com/p/42ec68f5db4c810191e2e6e29434aa86

## 사용자 승인 — 2026-12-07 KST

V1\~V3 동결 원문 및 기존 ID/우선순위 유지. V2부터 Home 오류 통합 표시 도입. 기존 LG-01\~22 및 Validation 재사용; 별도 오류 저장소 중복 생성 금지.

## 버전별 승인 범위

- V1: 오류 검출·기록, 미해결 집계, 중복 방지, 상세 및 이동 유지.
- V2: Home 오류 현황, 유형별 집계, 미해결 목록, 관련 Viewer/설정 이동, 발생·해결 자동 갱신, 상태바·로그 연동. 경로/데이터/모드/모드 관리/스킨/번역/Workspace/Export. 경고는 기존 오류 집계와 분리.
- V3: 모드 충돌, 누락 의존성·참조, 로드 순서 원인 분석, 해결 추천, 선택/일괄 재검사, 수정 전후 검증 비교, 사용자 승인 기반 일괄 수정.
- V4: AI 생성 데이터 유효성, 기존 데이터와 충돌, AI 해결 추천, 생성·수정 결과 검증.
- V5\~6: 신규 기능 오류 통합 원칙만 기록; 세부 범위는 기존 기준선 확인 후 확정.

## 보호 및 후속 작업

원본 읽기 전용, 수정은 Workspace, 명시 Export. 로그 삭제는 오류 해결이 아님. 기존 필수 검증 게이트 유지. UI-MASTER-001, REQ-COM-002, V2 COM, V3 분석/일괄 처리, V4 AI 계약, PLAN-05-05 및 Roadmap과 대조하여 중복 제거 및 개별 REQ/AC/TV 매핑. 상세 UI, 우선순위, 정식 개별 ID 및 구현은 미확정; 제품 NOT\_RUN.

## 근거

<mention url="https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1">UI-MASTER-001 — 프로그램 전체 UI 프레임 — v1.1</mention> · <mention url="https://app.notion.com/p/42dc68f5db4c81b7b706c6093105d2db">SDD-V2-BASELINE-001 — V2 요구사항 통합 기준선 — v1.5</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c81608d32f62b200981b0">SDD-V3-BASELINE-001 — V3 요구사항 통합 기준선 — v1.0</mention> · <mention url="https://app.notion.com/p/42bc68f5db4c81fa949fc2e8a96e7897">SDD-ROADMAP — V1~V6 통합 로드맵 및 모딩 연구 — 초안</mention>.
