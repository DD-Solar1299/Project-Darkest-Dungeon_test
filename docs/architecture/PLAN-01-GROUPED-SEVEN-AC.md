# PLAN-01 7개 그룹 원문 및 수락 기준 보완

2026-12-04. COM2/EDIT/MOD 원문을 직접 재조회했다. 7개 번호는 모두 그룹으로만 정의돼 있다. 아래 새 추적 AC는 조건을 보존하며 역사 번호별 의미를 재구성하지 않는다. 기술 검증은 실행 전 게이트다.

| 역사 참조 | 원문 범위 | 새 추적 AC | 정상 조건 | 실패·예외 | 기술 검증 및 차단 |
|---|---|---|---|---|---|
| FAV-002, FAV-003 (FAV-001~003 전체) | COM2 즐겨찾기 절 | AC-GROUP-FAV-REG | 메뉴·화면 및 개별 데이터 각각 등록 후 사이드바에서 전용 화면 열기; 전체/메뉴·화면/데이터 탭에서 동일 등록 상태 확인 | 재클릭 해제 후 모든 위치 동기화; 대상 삭제·출처 해제 시 임의 다른 출처로 이동 금지; 빈 결과 구분 | UI 상태/식별자 영속화·복원 검사. 게임 규칙 게이트는 해당 없음. 전용 화면과 실제 데이터 조회 구현 수락은 NOT_RUN |
| IMP-002~005 (IMP-001~005 전체) | EDIT Drop→검사→보관 복사→Workspace→이동 | AC-GROUP-IMP-FLOW | 파일과 폴더 각각 허용 유형 검사 후 User Custom 보관 복사, Workspace 편집 복사, 해당 지원 Viewer 이동 순서 확인 | 미지원·읽기 오류·보관 복사 실패·Workspace 실패 단계마다 원본 불변 및 실패 단계 보고; 완료 전 성공 이동 금지; 충돌 기본 Skip+알림 | 파일 잠금/권한/용량 부족/경로 탈출을 격리 Workspace에서 검사. User Custom 보관은 Import에만 생성하며 편집은 Workspace 전용. 출력/저장 엔진 장애 검증 전 해당 기능 수락 보류 |
| MODMETA-002 (MODMETA-001~002 전체) | MOD Mod Metadata 절 | AC-GROUP-MOD-META | project.xml Title 우선, Tags/UpdateDetails/Language/Title/VersionMajor 표시·편집 및 Workspace 결과 확인 | project.xml 부재는 폴더명 fallback과 미확보 상태 구분; 잘못된 XML 파싱 오류; 빈 필드와 미지원 필드 보존; 원본 메타 불변 | XML 인코딩·필드 형식·게임 필수 메타 실제 호환성 게이트. 검증된 형식만 Export 가능 |

## 조항별 보존 및 중복

- FAV-001~003은 등록 대상과 전용 화면이라는 묶음 원문을 공동 참조한다. FAV-004는 승인된 번호 공백이며 FAV-005의 탭 조건을 유지한다.
- IMP-001~005는 하나의 단계 흐름을 공동 참조한다. 개별 숫자를 각 단계에 임의 배정하지 않는다. IMP-006의 인덱스 갱신과 IMP-007의 Skip 규칙은 독립 AC로 유지한다.
- MODMETA-001~002는 같은 메타 계약을 공동 참조한다. MOD-001의 목록 조회와 MB-12의 최종 메타 출력은 각 화면·흐름 조건을 유지하며 공통 XML 처리만 재사용한다.
- 이 처분은 그룹 출처와 공동 AC의 추적성 보완이다. 개별 번호 의미 복구 증거가 새로 발견되면 변경 기록과 함께 연결한다.

## 근거

- [COM2](https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8)
- [EDIT](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2)
- [MOD](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9)
