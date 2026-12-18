# REM-03 common hero / data / NFR / scenario crosswalk
Sources: https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049 ; https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79 ; https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926
HERO rows retain source mappings; HDATA grouped source expanded in listed order as candidate only (individual original mapping not independently verified). NFR and US source ordered lists expanded; fixtures proposed, no new approval. No new tests.
| ID | Scope | Mapping / candidate check | Status |
|---|---|---|---|
| HERO-001 | 기본정보 | 뷰어 REQ-HERO-020, 구성 HB-001, 카드 HC-004\~005 | 대응 |
| HERO-002 | Skill | 구성 HB-002, 뷰어 REQ-HERO-040\~043/HV-RANGE-001\~003 | 대응 |
| HERO-003 | 전용 장신구 | 구성 HB-003 | 대응 |
| HERO-004 | 세트 | 구성 HB-004 | 대응 |
| HERO-005 | 이벤트 | 도감 HD-004\~005, 설정 HSET-CORE-004 | 대응 |
| HERO-006 | 대사 | 도감 HD-001, 설정 HSET-009 후보 | 대응 |
| HERO-007 | Skin | 스킨 HS-01, 뷰어 REQ-HERO-030\~033 | 대응 |
| HERO-008 | Skin 적용 | 스킨 HS-06\~07/20, 뷰어 REQ-HERO-031/050 | 대응 |
| HERO-009 | 전용 몬스터 | 도감 HD-007 | 대응 |
| HERO-010 | 역할군 메타 | 구성 HB-011 후보, 설정 HSET-001 후보 | 담당 미확정 |
| HDATA-001 | 파일 구조 | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 부분 근거 (공통 문서 기록), 실제 시험 미실행 |
| HDATA-002 | ID/이름 | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 부분 근거 (공통 문서 기록), 실제 시험 미실행 |
| HDATA-003 | 스탯/성장/저항 | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 부분 근거 (공통 문서 기록), 실제 시험 미실행 |
| HDATA-004 | 전투 스킬 launch/target | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 부분 근거 (공통 문서 기록), 실제 시험 미실행 |
| HDATA-005 | 야영 스킬 | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 미검증 |
| HDATA-006 | 효과/버프 | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 부분 근거 (공통 문서 기록), 실제 시험 미실행 |
| HDATA-007 | 장비 강화 | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 부분 근거 (공통 문서 기록), 실제 시험 미실행 |
| HDATA-008 | 전용 장신구/세트 | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 미검증 |
| HDATA-009 | 특수 메커니즘 | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 미검증 |
| HDATA-010 | 이미지/아이콘 | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 부분 근거 (공통 문서 기록), 실제 시험 미실행 |
| HDATA-011 | Spine/FX | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 부분 근거 (공통 문서 기록), 실제 시험 미실행 |
| HDATA-012 | 팔레트/슬롯 | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 미검증 |
| HDATA-013 | Localization/대사/일지 | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 부분 근거 (공통 문서 기록), 실제 시험 미실행 |
| HDATA-014 | 파티 | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 미검증 |
| HDATA-015 | 전용 이벤트/건물/퀘스트 | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 미검증 |
| HDATA-016 | Base/DLC/Mod 차이 | 원문 표본과 정규화 값/참조 비교; 누락·미지원·오류 분리 | 부분 근거 (공통 문서 기록), 실제 시험 미실행 |
| HV-NFR-001 | 원본 읽기 전용 | 원본 전후 해시 동일 | NOT_RUN |
| HV-NFR-002 | 실제 데이터·검증 규칙 | 근거 없는 값 표시 금지 | NOT_RUN |
| HV-NFR-003 | Frontend 직접 파싱 금지 | Frontend import/호출 경계 검사 | NOT_RUN |
| HV-NFR-004 | Spine 2.1.25/2.1.27 및 기존 WebGL 우선 | 두 버전 실제 리소스 및 미지원 오류 | NOT_RUN |
| HV-NFR-005 | 공통 컴포넌트 재사용 | 중복 컴포넌트 책임 검사 | NOT_RUN |
| HV-NFR-006 | 언어 연동 | 언어 전환 및 누락 fallback | NOT_RUN |
| HV-NFR-007 | 출처·ID 추적 | 동일 ID 복수 출처 추적 | NOT_RUN |
| HV-NFR-008 | 필요한 데이터만 로드 | 미선택 리소스 로드 여부 계측 | NOT_RUN |
| HV-NFR-009 | 오류 격리 | 한 레코드 오류 시 다른 조회 유지 | NOT_RUN |
| HV-NFR-010 | 종료 시 리소스 해제 | 종료 후 runtime 자원 해제 계측 | NOT_RUN |
| HV-NFR-011 | 마우스·키보드 지원 | 입력 방식별 동작 및 충돌 | NOT_RUN |
| HV-NFR-012 | 공통 설명/링크 일관성 | 공통 링크/설명 동일 결과 | NOT_RUN |
| HV-NFR-013 | 신규 모드 데이터 대응 | 신규 모드 및 미지원 필드 구분 | NOT_RUN |
| HV-NFR-014 | 유효 선택 유지 | 전환 후 유효 선택 유지 | NOT_RUN |
| HV-NFR-015 | 계산 입력·결과 근거 확인 | 입력/공식 근거 누락 시 계산 보류 | NOT_RUN |
| HV-US-001 | 영웅 검색/선택 | 검색 일치 및 없는 결과 | NOT_RUN |
| HV-US-002 | 스킨 조회 | 선택 스킨 및 누락 리소스 | NOT_RUN |
| HV-US-003 | 스킬 모션 | 실제 skill-action 매핑 및 누락 | NOT_RUN |
| HV-US-004 | Bone/재생 | 재생/정지 및 미지원 bone | NOT_RUN |
| HV-US-005 | 스킬 범위 | launch/target 원문 대조 | NOT_RUN |
| HV-US-006 | 관련 파일 | 존재/누락 파일 구분 | NOT_RUN |
| HV-US-007 | Workspace 복사 | 복사 충돌 Skip 및 원본 불변 | NOT_RUN |
| HV-US-008 | 확장 진입 | 확장 전환 및 상태 유지 | NOT_RUN |
| HV-US-009 | 구성 성능 | 구성 값과 근거 표시 | NOT_RUN |
| HV-US-010 | 파티 구성 | 유효/불완전 파티 | NOT_RUN |
| HV-US-011 | 몬스터 시험 | 유효/미확인 몬스터 배치 | NOT_RUN |
| HV-US-012 | 사용 가능 판별 | 사용 가능/불가/미검증 구분 | NOT_RUN |
| HV-US-013 | 예상/실행 결과 | 예상/실행 결과 분리 | NOT_RUN |
| HV-US-014 | 실제 보유 영웅 참조 | Save 읽기 전용 및 파싱 오류 | NOT_RUN |
| HV-US-015 | 효과 설명/링크 | 효과 근거 및 미지원 링크 안내 | NOT_RUN |
HERO-010: prior approved Build user role/tag and Settings actual mod metadata separation; exact fields pending. HERO-VIS individual originals missing. HDATA exact individual fixture and TV links pending. NFR quantitative thresholds pending. US is scenario, not extra feature. No main/code/Figma changes.