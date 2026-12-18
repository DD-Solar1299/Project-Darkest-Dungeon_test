# REM-04 Tools individual acceptance review
2026-12-04. All candidate refinements NOT_RUN; existing approved requirements and priorities unchanged. References are candidate crosslinks unless existing AC-MB. No new implementation.
## LOC
Sources: https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8 and https://app.notion.com/p/418c68f5db4c814c8d44ef3dd9312fad
| ID | Scope | Normal | Failure/exception | Gate candidate |
|---|---|---|---|---|
| LOC-001 | 게임 언어 표시 | 선택→참조→영어→ID 순으로 표시, 출처 유지 | 누락 단계 건너뜀; 동일 ID 출처 혼합 금지 | COM-AC03 |
| LOC-002 | UI 언어 | JSON UTF-8 등록/선택 및 UI 갱신 | 잘못된 JSON 전환 차단; 게임 언어와 독립 | COM-AC03 |
| LOC-003 | 누락 탐지 | 키/값 누락 목록 표시 | 파싱 실패와 실제 누락 분리 | COM-AC12 |
| LOC-004 | 생성 후보 | 다른 언어/출처/게임 설정 근거 표시 후 검수 저장 | 근거 없는 ID 확정 금지; 취소 시 변경 없음 | COM-AC03/07 |
| LOC-005 | 읽기·생성 | LOC/LOC2/XML 파싱→재생성→재파싱 비교 | 손상/미지원 형식 안내; 원본 불변 | TV-P05 |
| LOC-006 | 편집 | 원문 비교 후 Workspace 수정 | 저장 실패 정상본 보호; 원문 불변 | COM-AC05/07 |
| LOC-007 | 번역 자료 | 단어장·어투집·규칙 등록/수정/작업 선택 | 잘못된 자료 안내; 미선택 자료 미사용 | 후보 |
| LOC-008 | 외부 AI | JSONL/프롬프트 생성 및 결과 후보 가져오기 | 잘못된 job/index/범위 탐지; 검수 전 미반영 | TV-P05 |
| LOC-009 | 검증 | ID/Hash/태그/변수/누락/중복 검사 | 보호 토큰 변경 탐지; 정상 복수 대사 보존 | TV-P05 |
| LOC-010 | 변환 | 검증된 XML/LOC2 매핑으로 변환 | 미복원/충돌 표시; 임의 ID 금지 | TV-P05 |
| LOC-011 | 동기화 | 신규/변경/동일 분류 및 기존 번역 유지 | 버전 간 index 단독 매칭 금지; 불명확 매칭 검수 | TV-P05 |
| LOC-012 | 번역 메모리 | 승인 번역 검색 및 참조 후보 | 미승인 자동 확정 금지; 문맥 예외 유지 | 후보 |
| LOC-013 | 저장·출력 | 이력/승인 후 지원 형식 및 Custom Mod 전달 | 검증 실패 출력 차단; 원본 및 정상본 보호 | COM-AC07/08 |
| LOC-015 | 참조 자료 | 독립 경로·버전 보관·활성 선택 | 잘못된 자료 활성화 금지; 사용자 자료 보존 | 후보 |
| LOC-016 | 갱신 | 신규/변경/삭제 비교 및 인덱스 재생성 | 실패 시 기존 활성 버전 유지; 재설치 불필요 | 후보 |
| LOC-017 | 복구 | 이전 버전 복원 및 인덱스 재생성 | 실패 시 기존 활성 유지; Workspace 불변 | TV-P13 후보 |
| LOC-018 | XML 생성 | LOC2 기반 헤더/언어/Entry/CDATA 생성 | 미복원 항목 보존; 기존 한국어 유지 | TV-P05 |
| LOC-019 | 양방향 매핑 | ID/Hash/문자열 그룹 불일치 표시 | 복수 대사 순서 보존; 불명확 대응 미확정 | TV-P05 |
| LOC-020 | ID 복원 | 게임 데이터/참조 XML 후보 검증 | 미복원·충돌 목록; 임의 게임 ID 금지 | TV-P05 |
| LOC-021 | 통합 검색 | 작업 전체 파일 ID/원문/용어/유사 문자열 결과 | 파일 출처 유지; 검색 실패와 결과 없음 분리 | 후보 |
| LOC-022 | 일관성 | 파일 간 용어·문체 충돌 목록 | 문맥 차이 정상 예외; 자동 덮어쓰기 금지 | 후보 |
| LOC-023 | 일괄 수정 | 미리보기·선택 적용·예외 지정 | 취소/미선택 불변; 정상 복수 대사 유지 | COM-AC07 |
| LOC-024 | ID 분석 | 명명 규칙 및 대상 구성 설명 | 알 수 없는 패턴 추정 표시 | 후보 |
| LOC-025 | 문맥 | 참조/사용 조건 및 근거·신뢰도 표시 | ID 패턴/AI 추론/실제 참조 구분; 출력 시점 미검증 표시 | 후보 |
| LOC-026 | Viewer 연결 | 공통 인덱스로 관련 상세 이동 | v2 미지원 안내; 출처 유지 | COM-AC04 |
| LOC-027 | AI 문맥 | 관련 문맥·용어·자료만 프롬프트 포함 | 무관 자료 제외; 추론을 공식 근거로 표시 금지 | 후보 |
LOC-014 excluded v1; minimum LOC005/006/009/013 P0, full advanced priorities unchanged. All original sources RO. Protected tokens include colors, %d, %+d, %s, %%, line breaks. The lady = 숙녀. No internal AI API.
## MOD/MODMETA/ADV
Source: https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9
| ID | Scope | Normal | Failure/exception |
|---|---|---|---|
| MOD-001 | 목록 | Title/Version/Language/Tags/Source 표시 | 메타 누락 명시; 폴더명만으로 Title 단정 금지 |
| MOD-002 | 출처 | Local/Steam 등 독립 필터 | 동일 ID/이름 출처 병합 금지 |
| MOD-003 | 활성화 | 내부 상태와 실제 적용 구분, 적용 전 영향 표시 | 실패 명시; 미검증 실제 적용 성공 금지 |
| MOD-004 | 순서 | 내부 순서 및 영향 확인 | 실제 Load/Override 미검증 표시; 내부 계획 자동 적용 금지 |
| MOD-005 | 충돌 | ID/파일/리소스 Diff 근거 표시 | 동일 ID만으로 충돌 확정 금지 |
| MODMETA-001~002 | 메타 그룹 | project.xml Title 우선, Tags/UpdateDetails/Language/Title/VersionMajor 조회 및 Workspace 편집 | 누락/손상 안내; 원본 불변; 개별 ID 배정 미확정 |
| ADV-001 | 순서 | MOD-004/MB-11 재사용 | 실제 적용 검증 별도 |
| ADV-002 | 충돌 | MOD-005/MB-10 재사용 | Override 추정 확정 금지 |
| ADV-003 | 스킨 | Hero Skin 전문 기능 재사용 | 독립 병합 엔진 금지 |
| ADV-004 | 게임 설정 | v2 이력 보존 | v1 구현 의존성 제외 |
Bulk tags and Mod Diff retained; batch preview/selection and source provenance candidate fixture. MODMETA individual source mapping unresolved; do not invent.
## MB existing AC reuse
Source: https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351
| ID | AC | Scope | Normal | Failure/exception | Source group |
|---|---|---|---|---|---|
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
| MB-19 | AC-MB-19 | 설정 연동 | 지원 담당 설정으로 Workspace/이슈 문맥 전달 | 미지원 시 사유 및 문맥 유지, v2 도감 설정 강제 이동 금지 | 04 |
| MB-20 | AC-MB-20 | 재검증 | 수정 후 영향 참조·상하위·패치 상태 갱신 | 이전 검증 무효화; 최신 검증 전 출력 차단 | 07,08 |
MB-19 uses latest RES-02, historical source retained. All 20 existing AC reused; no new duplicate IDs.
## SDD-DOC-004
Source: https://app.notion.com/p/41cc68f5db4c8106bb3eef466c99a043
Candidate checks (not new requirement IDs): selected scope/format/template reflected; same common data model in PPTX/XLSX/DOCX/TXT; Korean roundtrip; missing fields explicit; failure protects previous output; source hashes unchanged; PDF/MD excluded; no fabricated probabilities; separate Custom Mod export. COM-AC11 / TV-P15 candidates. Template/image/probability details pending. No file-generation tests.
## Remaining
Exact MODMETA individual source mapping, exact TV links, real LOC2/hash/load-order/activation/game compatibility, document template/image details and output tests. All NOT_RUN.