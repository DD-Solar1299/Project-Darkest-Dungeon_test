# REM-03 individual acceptance supplement
2026-12-04. Sources: https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926 ; https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc . Existing IDs preserved; candidate AC, not executed. All HSET edits only Workspace, original unchanged. Existing group AC retained; these rows refine rather than replace.
| Source ID | Scope | Normal | Failure | Exception | Gate/reference candidate |
|---|---|---|---|---|---|
| HV-RANGE-001 | 선택 스킬 사용 가능 아군 1~4열 | 원본 위치와 표시 일치 | 파싱 오류 표시 | 미확인 위치 추정 금지 | HV-TECH-002 |
| HV-RANGE-002 | 대상 위치 및 단일/복수/자신/아군/적군/무작위 | 원본 대상 유형과 위치 표시 | 잘못된 참조 오류 | 무작위 대상 확정 표시 금지 | HV-TECH-002 |
| HV-RANGE-003 | 현재 배치 유효 대상 | 배치 변경 시 사용 가능 여부 갱신 | 유효 대상 없음 표시 | 미검증 점유 규칙 계산 보류 | HV-TECH-002/007/009 |
| HV-RESULT-001 | 최종 능력치/스킬/방어력/HP 피해 및 잔여 HP | 검증된 입력과 계산 결과 표시 | 필수 입력 누락 시 계산 차단 | 미검증 공식 결과 확정 금지 | HV-TECH-004/006 |
| HV-RESULT-002 | Skill/Effect/Monster 이동 및 애니메이션 유지 | 지원 화면 이동 및 기존 재생 기능 유지 | 참조 누락 안내 | v2 미지원 화면 강제 이동 금지 | HV-TECH-003/010/011 |
| HSET-001 | 기본 정보 | 게임 태그와 프로그램 분류 분리 | ID/필드 오류 | 원본 불변 | COM-AC05/07/08/12 (후보) |
| HSET-002 | 능력치·저항·성장 | 지원 원본 필드 편집, 계산값 구분 | 잘못된 수치 표시 | 미지원 특수 능력치 추정 금지 | COM-AC05/07/08/12 (후보) |
| HSET-003 | 전투 스킬 | 위치/대상/수치/조건/효과/강화/리소스 편집 | 잘못된 참조 오류 | 미지원 메커니즘 안내 | COM-AC05/07/08/12 (후보) |
| HSET-004 | 야영 스킬 | 시간/대상/회복/효과/조건/제한/대사 편집 | 잘못된 비용/참조 오류 | 미지원 규칙 안내 | COM-AC05/07/08/12 (후보) |
| HSET-005 | 효과 | ID/조건/대상/확률/지속/중첩 및 연결 편집 | 참조 오류 | 공통 편집기 재사용, v2 강제 이동 금지 | COM-AC05/07/08/12 (후보) |
| HSET-006 | 장비 | 무기/방어구 및 강화/비용/리소스 편집 | 누락 리소스 안내 | 미지원 조건 안내 | COM-AC05/07/08/12 (후보) |
| HSET-007 | 전용 콘텐츠 | 지원 전용 콘텐츠 구성·연결 | 참조 누락 | v2 상세 편집 강제 금지 | COM-AC05/07/08/12 (후보) |
| HSET-008 | 마을 건물 | 영웅별 제한/비용/회복/효과/대사 | 잘못된 연결 | 공용 건물과 분리 | COM-AC05/07/08/12 (후보) |
| HSET-009 | 대사·스토리 | 대사/만화 순서/일지/파티/번역 편집 | 누락 참조 | 공식 원본 불변 | COM-AC05/07/08/12 (후보) |
| HSET-010 | 리소스 | 지원 리소스 등록·연결 | 누락/경로 오류 | 미지원 형식 안내 | COM-AC05/07/08/12 (후보) |
| HSET-011 | Localization | 언어별 편집/누락 생성/참조/검색/중복/비교 | 잘못된 키/형식 오류 | 지원 형식만 출력 | COM-AC05/07/08/12 (후보) |
| HSET-012 | 변경 관리 | Raw/User Changes 비교·이력·Undo/Redo/Reset/검증 | 실패 시 정상본 유지 | 지원 편집기 범위 | COM-AC05/07/08/12 (후보) |
| HSET-013 | 파일 관리 | 선택/전체 복사 및 Workspace 파일 변경 | 경로/의존성/충돌 오류 | 원본 쓰기 차단 | COM-AC05/07/08/12 (후보) |
| HSET-014 | 스킨 연동 | 공통 등록/팔레트/병합/기본값/호환/미리보기 | 호환 오류 안내 | 독립 병합 엔진 금지 | COM-AC05/07/08/12 (후보) |
HV-RESULT003–011 remain recommendation group, 012–013 later; no arbitrary individual mapping. Remaining HSET-CORE/SET, common HDATA/HERO, viewer NFR/US, D01–13, HB-U/HD-U and exact links pending. All NOT_RUN. No game rule invented.