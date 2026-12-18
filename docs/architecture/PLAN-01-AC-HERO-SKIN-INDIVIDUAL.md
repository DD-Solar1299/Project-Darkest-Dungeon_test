# PLAN-01-08-C — Skin individual AC review (Draft)

Source: https://app.notion.com/p/42ac68f5db4c816b8767deef19534586 . Existing AC original text retained; links and negative fixtures are review candidates, not approved new requirements. All tests unexecuted. Prior range mapping superseded for these 77 ACs by explicit links below. Each failure fixture is a proposed test input; normal expected result is source AC. No game rule inferred.

| AC | Original Given/When/Then | Related requirement IDs (candidate) | Negative fixture | Expected failure behavior |
|---|---|---|---|---|
| HS-AC-01 | 등록된 데이터 소스 / 스킨 탐색 / 실제 스킨 및 출처 표시 | HS-01-02, HS-01-03, HS-01-06 | 등록 경로 하나 삭제 | 해당 출처 오류, 정상 출처 유지 |
| HS-AC-02 | 모드 영웅 / 영웅 선택 / 해당 영웅 스킨 조회 | HS-01-01, HS-01-04 | 다른 클래스의 스킨 섞기 | 선택 영웅 외 후보 제외 |
| HS-AC-03 | 동일 팔레트 복수 모드 / 탐색 / 개별 후보 유지 | HS-01-10 | 같은 팔레트 다른 모드 두 개 | 두 후보와 출처 유지, 덮어쓰기 금지 |
| HS-AC-04 | 스킨 목록 / 검색·필터 / 조건에 맞는 결과 표시 | HS-11-01, HS-11-03, HS-11-04, HS-11-05, HS-11-06, HS-11-07 | 일치하지 않는 검색어 | 빈 결과, 선택 원본 유지 |
| HS-AC-05 | 선택된 스킨 / 정렬·필터 변경 / 병합 선택 상태 유지 | HS-11-02, HS-11-14 | 선택 후보를 필터로 숨김 | 숨겨져도 선택 유지 |
| HS-AC-06 | 스킨 목록 / 상세 정보 조회 / 병합 선택 상태 불변 | HS-11-15 | 미선택 후보 상세 열기 | 병합 선택 불변 |
| HS-AC-07 | 유효한 외부 스킨 / 가져오기 / Workspace 복사 및 목록 반영 | HS-17-06, HS-17-07, HS-17-08 | 복사 도중 IO 실패 | 불완전 후보 미등록 |
| HS-AC-08 | 잘못된 외부 스킨 / 가져오기 / 오류 표시 및 작업 중단 | HS-17-04, HS-17-05, HS-17-06, HS-17-09 | 필수 파일 누락 | 원인 표시, 복사 중단 |
| HS-AC-09 | 일부 경로 오류 / 탐색 / 정상 출처의 결과 유지 | HS-01-09, HS-01-02 | 한 출처 접근 거부 | 다른 출처 결과 유지 |
| HS-AC-10 | 원본 스킨 파일 / 모든 작업 수행 / 원본 파일 변경 없음 | HS-07-11, HS-20-03, HS-03-49 | 전체 작업 전후 원본 해시 비교 | 해시 변경 시 실패 |
| HS-AC-11 | 실제 스킨 / 선택 / 해당 Portrait 및 이미지 표시 | HS-03-01, HS-03-02 | Portrait 누락 | 다른 후보 이미지로 오인 표시 금지 |
| HS-AC-12 | 정상 Spine 리소스 / 재생 / 올바른 스킨 애니메이션 표시 | HS-03-07, HS-03-08, HS-03-10 | 지원하지 않는 Skeleton 버전 | 재생 제한 및 버전 표시 |
| HS-AC-13 | PNG 전용 스킨 / 미리보기 / 연결 가능한 공용 Spine 사용 | HS-03-09, HS-03-11 | 공용 Atlas와 PNG 불일치 | 잘못된 공용 연결 금지 |
| HS-AC-14 | 실제 Animation 목록 / 선택 / 해당 Animation 재생 | HS-03-12, HS-03-13 | 존재하지 않는 Animation 선택 | 재생 거부, 실제 목록 유지 |
| HS-AC-15 | Skill·FX 연결 데이터 / 스킬 선택 / 연결된 모션 및 FX 재생 | HS-03-17, HS-03-18, HS-03-19 | FX 연결 누락 | 임의 FX 연결 금지, 가능한 기본 재생 유지 |
| HS-AC-16 | 재생 중인 Animation / 재생 제어 / 선택한 재생 제어 정상 반영 | HS-03-26, HS-03-27, HS-03-28, HS-03-29, HS-03-30, HS-03-31, HS-03-32, HS-03-33, HS-03-34 | 길이 밖 Seek 또는 로드 전 제어 | 유효 범위 밖 재생 금지 |
| HS-AC-17 | 미리보기 화면 / 확대·이동·반전 / 화면 조작 정상 반영 | HS-03-35, HS-03-36, HS-03-38 | 리소스 없는 상태에서 조작 | 오류로 앱 종료 금지 |
| HS-AC-18 | 실제 Bone 정보 / Bone 활성화 / 실제 Bone 구조 표시 | HS-03-39 | Bone 파싱 불가 | 가짜 Bone 표시 금지 |
| HS-AC-19 | 스킨 후보 / 다른 스킨 선택 / 해당 리소스로 갱신 | HS-03-05, HS-03-14 | 전환 중 새 리소스 로드 실패 | 이전 리소스를 새 스킨으로 표시 금지 |
| HS-AC-20 | 리소스 누락 / 재생 요청 / 오류 표시 및 잘못된 연결 방지 | HS-03-08, HS-03-15, HS-03-23 | Atlas 또는 Texture 삭제 | 누락 표시, 잘못된 연결 금지 |
| HS-AC-21 | 작업 구성 / 미리보기 / 구성에 맞는 리소스 및 출처 표시 | HS-03-45, HS-03-46, HS-03-47 | 계획 변경 후 이전 Preview 요청 | 이전 결과를 현재 계획으로 표시 금지 |
| HS-AC-22 | 영웅 뷰어 및 영웅 스킨 / 동일 리소스 재생 / 공통 Runtime 사용 | HS-03-07, HS-14-05 | 동일 파일을 두 화면에서 로드 | 별도 호환 규칙으로 상충 판정 금지 |
| HS-AC-23 | 원본 파일 / 모든 미리보기 작업 / 원본 변경 없음 | HS-03-49 | 미리보기 전후 파일 해시 비교 | 원본 변경 시 실패 |
| HS-AC-24 | 복수 영웅 / 자동 배정 / 영웅별 독립 배정 | HS-06-01, HS-08-10 | 두 영웅 같은 슬롯 사용 | 상호 충돌로 판정 금지 |
| HS-AC-25 | 선택 스킨 / 자동 배정 / 사용 가능한 빈 슬롯 배정 | HS-08-02, HS-08-06 | 빈 슬롯 없음 | 미배정 표시 |
| HS-AC-26 | 보호 슬롯 / 자동 배정 / 보호 슬롯 제외 | HS-06-08, HS-10-02 | 보호 슬롯만 남음 | 자동 배정 제외 |
| HS-AC-27 | 잠긴 스킨 / 재배정 / 잠금값 유지 | HS-08-04, HS-09-05 | 잠금값이 중복 또는 범위 밖 | 잠금 유지, 오류 표시 |
| HS-AC-28 | 유효한 이전 배정 / 재배정 / 기존 배정 우선 유지 | HS-08-05 | 이전 배정이 현재 정책 위반 | 유효한 이전값만 우선 유지 |
| HS-AC-29 | 선택·미선택 스킨 / 자동 배정 / 선택 스킨 우선 배정 | HS-08-03, HS-08-08 | 선택/미선택 후보 경쟁 | 선택 후보 우선 |
| HS-AC-30 | 사용 가능한 슬롯 / 수동 배정 / 지정 슬롯 반영 | HS-09-01, HS-09-02 | 보호 또는 범위 밖 슬롯 지정 | 유효 배정으로 승인 금지 |
| HS-AC-31 | 두 배정 스킨 / 슬롯 교환 / 두 배정값 교환 | HS-06-06, HS-10-08 | 교환 대상 잠금 | 확인 없이 잠금 변경 금지 |
| HS-AC-32 | 중복 배정 / 충돌 검사 / 충돌 대상 및 슬롯 표시 | HS-10-01, HS-10-04 | 동일 영웅 동일 슬롯 두 개 | 두 후보 및 슬롯 표시 |
| HS-AC-33 | 중복 잠금 / 자동 배정 / 잠금 유지 및 충돌 표시 | HS-08-04, HS-09-05, HS-10-01 | 두 잠금이 같은 슬롯 | 잠금 자동 해제 금지 |
| HS-AC-34 | 슬롯 부족 / 자동 배정 / 미배정 스킨 및 부족 수 표시 | HS-08-11, HS-10-07 | 선택 수가 가용 슬롯 초과 | 부족 수 및 미배정 표시 |
| HS-AC-35 | 미해결 충돌 / Export 요청 / 출력 차단 | HS-10-10, HS-13-24 | 미해결 슬롯 충돌로 Export | 출력 차단 |
| HS-AC-36 | 기존 배정 구성 / 저장·복원 / 배정 및 잠금 상태 복원 | HS-09-11, HS-18-04 | 저장 후 잠금/배정 변경 뒤 복원 | 저장된 값 복원 및 재검사 |
| HS-AC-37 | 정책 미확인 영웅 / 배정 검증 / 검증 필요 상태 표시 | HS-08-01, HS-10-12 | 영웅 슬롯 정책 없음 | 정상 판정 금지 |
| HS-AC-38 | 원본 스킨 파일 / 모든 배정 작업 / 원본 변경 없음 | HS-07-11 | 배정 전후 원본 해시 비교 | 변경 시 실패 |
| HS-AC-39 | 정상 Spine에서 세 리소스 식별 | HS-12-01, HS-12-02, HS-12-03 | 세 리소스 중 하나 누락 | 완전한 세트로 판정 금지 |
| HS-AC-40 | 기본 영웅 기준 출처 표시 | HS-12-16, HS-12-18 | 기본/DLC 기준 모호 | 근거 없는 기준 선택 금지 |
| HS-AC-41 | 모드 영웅 기준 또는 미확인 표시 | HS-12-17, HS-12-18 | 모드 영웅 기준 미발견 | 미확인 표시 |
| HS-AC-42 | 동일 해시 동일 판정 | HS-12-20, HS-12-21 | 동일 상대경로 다른 해시 | 동일 판정 금지 |
| HS-AC-43 | 변경 파일 경로·근거 표시 | HS-12-22, HS-12-26 | 변경 파일 존재 | 경로·출처·해시 누락 시 실패 |
| HS-AC-44 | 공용 Skeleton 변경 CUSTOM\_SPINE | HS-12-31 | 공용 Skeleton 변경 | SAFE 판정 금지 |
| HS-AC-45 | FX만 변경 SAFE\_CUSTOM\_FX | HS-12-29 | FX 외 공용 Skeleton도 변경 | FX 전용 분류로 축소 금지 |
| HS-AC-46 | 복수 조건 분류 우선순위 | HS-12-33 | 복수 분류 조건 동시 성립 | 원문 우선순위 적용, 미검증이면 보류 |
| HS-AC-47 | Texture 누락 출력 차단 | HS-12-24, HS-16-01, HS-13-06 | 필수 Texture 삭제 | 출력 차단 |
| HS-AC-48 | Region 누락 Attachment 오류 | HS-12-10, HS-13-05 | Attachment가 없는 Region 참조 | 참조 오류 표시 |
| HS-AC-49 | 재생 가능·병합 차단 독립 표시 | HS-12-36 | 재생 성공, 병합 필수 충돌 | 병합 허용으로 승격 금지 |
| HS-AC-50 | 공용 Skeleton 충돌 제공자 표시 | HS-13-01, HS-13-14 | 두 제공자 공용 Skeleton 불일치 | 제공자와 충돌 경로 표시 |
| HS-AC-51 | 슬롯 변경 참조 검사 | HS-13-11, HS-13-12 | 재배정 후 옛 슬롯 참조 잔존 | 참조 오류 검출 |
| HS-AC-52 | 외부 의존 리소스 표시 | HS-13-10 | 필요 외부 모드 미등록 | 의존성 누락 표시 |
| HS-AC-53 | 검사 불가 정상 판정 금지 | HS-12-15, HS-12-25, HS-12-32 | 파서 미지원 | UNKNOWN 또는 미확인, 정상 금지 |
| HS-AC-54 | 수동 제외 반영 | HS-13-18 | 후보 수동 제외 | 예정 구성에서 제외 |
| HS-AC-55 | 강제 포함 경고 및 슬롯 제한 | HS-13-19, HS-13-20, HS-13-21 | 공용 Spine 강제 포함 요청 | 슬롯 파일 제한 및 경고, 공용 덮어쓰기 금지 |
| HS-AC-56 | 필수 오류 강제 포함 우회 금지 | HS-13-22, HS-16-13 | 필수 참조 오류 강제 포함 | 우회 금지 |
| HS-AC-57 | 원본 변경 후 재검사 | HS-12-35, HS-13-15 | 검사 뒤 원본 변경 | 재검사 전 이전 판정 무효 |
| HS-AC-58 | 원본 불변 | HS-07-11, HS-03-49 | 호환 검사 전후 원본 해시 비교 | 변경 시 실패 |
| HS-AC-59 | FX 제공자 선택 시 출처 표시 | HS-14-01, HS-14-02, HS-14-06 | 제공자 비활성화 | 비활성 파일을 승자로 표시 금지 |
| HS-AC-60 | 우선순위 변경 시 승자 갱신 | HS-15-03, HS-15-04, HS-15-07 | 우선순위 역전 | 승자 및 제외 파일 갱신 |
| HS-AC-61 | 동순위 충돌 해결 전 차단 | HS-15-05, HS-15-10 | 동순위 다른 내용 | 해결 전 출력 차단 |
| HS-AC-62 | FX 세트 참조 불일치 차단 | HS-15-06 | Skeleton/Atlas/Texture 세트 불일치 | 출력 차단 |
| HS-AC-63 | 검증된 선택 구성만 병합 | HS-07-09, HS-07-01 | 검증되지 않은 계획 병합 요청 | Workspace 병합 차단 |
| HS-AC-64 | 다른 내용 동일 경로 차단 | HS-07-06, HS-16-05 | 같은 목적 경로 다른 내용 | 충돌 차단 |
| HS-AC-65 | 병합 실패 시 부분 결과 격리 | HS-07-10 | 복사 중 IO 실패 | 부분 결과 폐기 또는 격리 |
| HS-AC-66 | 경로 탈출 및 링크 우회 차단 | HS-16-06, HS-16-07, HS-16-09 | ../ 또는 junction 경계 탈출 | 쓰기 차단 |
| HS-AC-67 | 원본 변경 시 검사 무효화 | HS-16-03, HS-16-10 | 검증 후 파일 변경 | 검증 무효 |
| HS-AC-68 | 구성 저장·복원 시 선택·잠금·FX 유지 | HS-18-04, HS-18-05 | 선택·잠금·FX 변경 뒤 복원 | 저장된 구성 복원 |
| HS-AC-69 | 누락 원본 복원 시 경고 및 재검사 | HS-18-09, HS-18-10 | 저장 구성의 원본 삭제 | 경고 및 재검사 |
| HS-AC-70 | 저장 실패 이전 구성 보존 | HS-18-12 | 구성 저장 중 IO 실패 | 이전 정상 구성 보존 |
| HS-AC-71 | 팩 이름·목록·의존성 확인 | HS-19-01, HS-19-02, HS-19-03, HS-19-04 | 빈 팩 이름 또는 의존성 누락 | 검증 오류 및 누락 표시 |
| HS-AC-72 | 검증 실패 staging 차단 | HS-19-09, HS-19-10 | 필수 검증 오류 | staging 제작 차단 |
| HS-AC-73 | 출력 직전 재검사 | HS-16-11, HS-20-06 | 출력 직전 원본 변경 | 재검사 및 이전 승인 무효 |
| HS-AC-74 | 기존 팩 교체 전 백업 | HS-20-04, HS-20-05 | 백업 실패 또는 교체 거절 | 기존 팩 교체 금지 |
| HS-AC-75 | 출력 실패 이전 정상 출력 복구 | HS-20-06, HS-20-07 | 임시 출력 반영 실패 | 이전 정상 출력 복원 |
| HS-AC-76 | 복구 실패 백업 보존 및 오류 표시 | HS-20-08 | 복구 자체 IO 실패 | 백업 보존 및 경로 표시 |
| HS-AC-77 | 성공 출력 로그 및 실제 게임 검증 별도 표시 | HS-20-09, HS-20-10, HS-19-08 | 출력 성공, 게임 미실행 | 로그 기록, 게임 인식 미검증 유지 |

## Reverse index — all individual requirement rows
| Requirement | Original | Existing AC links (candidate) |
|---|---|---|
| HS-01-01 | 영웅 선택 / 기본·모드 영웅 선택 | HS-AC-02 |
| HS-01-02 | 전체 탐색 / 등록된 데이터 소스에서 스킨 탐색 | HS-AC-01, HS-AC-09 |
| HS-01-03 | 개별 탐색 / 특정 데이터 소스 또는 모드 탐색 | HS-AC-01 |
| HS-01-04 | 스킨 식별 / 영웅 ID, 스킨 폴더, 원본 팔레트 식별 | HS-AC-02 |
| HS-01-05 | 리소스 식별 / 스킨 관련 이미지·Spine·FX 파일 연결 | GAP — individual link/AC review required |
| HS-01-06 | 출처 식별 / 원본 모드 및 파일 경로 확인 | HS-AC-01 |
| HS-01-07 | 목록 갱신 / 재탐색을 통한 변경사항 반영 | GAP — individual link/AC review required |
| HS-01-08 | 기본 스킨 / 영웅 뷰어와 동일한 기본 스킨 규칙 적용 | GAP — individual link/AC review required |
| HS-01-09 | 탐색 상태 / 진행 상태, 발견 수, 오류 표시 | HS-AC-09 |
| HS-01-10 | 중복 후보 / 동일 팔레트라도 출처별 개별 후보 유지 | HS-AC-03 |
| HS-11-01 | 검색 / 영웅명, 영웅 ID, 스킨명, 모드명, Workshop ID, 폴더명 | HS-AC-04 |
| HS-11-02 | 정렬 / 이름, 영웅, 출처, 원본 슬롯, 호환성 | HS-AC-05 |
| HS-11-03 | 영웅 필터 / 전체·특정 영웅 | HS-AC-04 |
| HS-11-04 | 출처 필터 / 데이터 소스 및 모드 | HS-AC-04 |
| HS-11-05 | 호환성 필터 / 호환성 분류별 조회 | HS-AC-04 |
| HS-11-06 | 선택 필터 / 전체·선택·미선택 | HS-AC-04 |
| HS-11-07 | 오류 필터 / 정상·경고·오류·미확인 | HS-AC-04 |
| HS-11-08 | 조건 초기화 / 검색·필터 초기화 | GAP — individual link/AC review required |
| HS-11-09 | 결과 수 / 전체·검색 결과·선택 수 표시 | GAP — individual link/AC review required |
| HS-11-10 | 개별 선택 / 스킨 병합 대상 포함·제외 | GAP — individual link/AC review required |
| HS-11-11 | 다중 선택 / 복수 스킨 선택 | GAP — individual link/AC review required |
| HS-11-12 | 일괄 선택 / 현재 검색·필터 결과 전체 선택 | GAP — individual link/AC review required |
| HS-11-13 | 선택 해제 / 개별·일괄 선택 해제 | GAP — individual link/AC review required |
| HS-11-14 | 선택 유지 / 검색·필터·정렬 변경 시 선택 상태 유지 | HS-AC-05 |
| HS-11-15 | 상세 정보 / 선택한 스킨의 정보 및 리소스 확인 | HS-AC-06 |
| HS-11-16 | 경로 열기 / 원본 스킨 폴더 위치 확인 | GAP — individual link/AC review required |
| HS-11-17 | 미리보기 연동 / 선택한 스킨을 공통 Runtime에 전달 | GAP — individual link/AC review required |
| HS-17-01 | 파일 가져오기 / 외부 스킨 관련 파일 선택 | GAP — individual link/AC review required |
| HS-17-02 | 폴더 가져오기 / 외부 스킨 폴더 선택 | GAP — individual link/AC review required |
| HS-17-03 | Drag & Drop / 파일·폴더 드래그 앤 드롭 | GAP — individual link/AC review required |
| HS-17-04 | 대상 영웅 식별 / 스킨의 대상 영웅 확인 | HS-AC-08 |
| HS-17-05 | 수동 지정 / 자동 식별 실패 시 대상 영웅 지정 | HS-AC-08 |
| HS-17-06 | 유효성 검사 / 파일 구조 및 필수 리소스 검사 | HS-AC-07, HS-AC-08 |
| HS-17-07 | Workspace 복사 / 검증된 외부 리소스 복사 | HS-AC-07 |
| HS-17-08 | 목록 반영 / 가져온 스킨을 후보 목록에 추가 | HS-AC-07 |
| HS-17-09 | 실패 처리 / 오류 원인 표시 및 불완전한 가져오기 방지 | HS-AC-08 |
| HS-03-01 | Portrait / 선택한 스킨의 실제 초상화 표시 | HS-AC-11 |
| HS-03-02 | 기본 이미지 / 실제 스킨의 기본 이미지 표시 | HS-AC-11 |
| HS-03-03 | 이미지 선택 / 스킨에 존재하는 이미지 목록 및 개별 조회 | GAP — individual link/AC review required |
| HS-03-04 | 원본 Texture / 원본 PNG 및 Atlas 이미지 확인 | GAP — individual link/AC review required |
| HS-03-05 | 스킨 변경 / 선택한 스킨에 맞춰 이미지 갱신 | HS-AC-19 |
| HS-03-06 | 리소스 정보 / 이미지 출처, 파일명, 경로 확인 | GAP — individual link/AC review required |
| HS-03-07 | Spine 로드 / Spine 2.1.25 / 2.1.27 지원 목표 | HS-AC-12, HS-AC-22 |
| HS-03-08 | 리소스 연결 / Skeleton·Atlas·Texture 연결 | HS-AC-12, HS-AC-20 |
| HS-03-09 | 공용 리소스 / Shared Animation과 스킨별 Texture 연결 | HS-AC-13 |
| HS-03-10 | 커스텀 Spine / 스킨이 제공하는 별도 Spine 리소스 조회 및 재생 | HS-AC-12 |
| HS-03-11 | PNG 전용 스킨 / 연결 가능한 공용 Spine을 사용하여 재생 | HS-AC-13 |
| HS-03-12 | Animation 목록 / 실제 리소스에 존재하는 애니메이션 표시 | HS-AC-14 |
| HS-03-13 | Animation 선택 / 선택한 애니메이션 재생 | HS-AC-14 |
| HS-03-14 | 스킨 전환 / 변경된 스킨 리소스로 재생 화면 갱신 | HS-AC-19 |
| HS-03-15 | 버전 확인 / Spine 버전 및 지원 여부 표시 | HS-AC-20 |
| HS-03-16 | Action 선택 / 실제 존재하는 Action 목록 표시 | GAP — individual link/AC review required |
| HS-03-17 | Skill 선택 / 영웅의 실제 스킬 목록 표시 | HS-AC-15 |
| HS-03-18 | 스킬 모션 / 선택한 스킬에 연결된 애니메이션 재생 | HS-AC-15 |
| HS-03-19 | FX 재생 / 스킬에 연결된 FX 재생 | HS-AC-15 |
| HS-03-20 | FX 개별 조회 / 실제 FX 애니메이션 선택 및 재생 | GAP — individual link/AC review required |
| HS-03-21 | FX 표시 전환 / FX 표시·숨김 | GAP — individual link/AC review required |
| HS-03-22 | 커스텀 FX / 스킨 모드가 제공하는 FX 미리보기 | GAP — individual link/AC review required |
| HS-03-23 | FX 연결 정보 / FX 출처, 연결 대상, 누락 정보 표시 | HS-AC-20 |
| HS-03-24 | 자세 전환 / 실제 데이터에 정의된 자세 및 변신 동작 반영 | GAP — individual link/AC review required |
| HS-03-25 | 지속 FX / 실제 리소스에 존재하는 지속형 FX 표시 | GAP — individual link/AC review required |
| HS-03-26 | Play / 애니메이션 재생 | HS-AC-16 |
| HS-03-27 | Pause / 현재 위치에서 일시 정지 | HS-AC-16 |
| HS-03-28 | Stop / 재생 정지 및 시작 위치 복귀 | HS-AC-16 |
| HS-03-29 | Reset / 재생 상태 초기화 | HS-AC-16 |
| HS-03-30 | Loop / 반복 재생 설정 | HS-AC-16 |
| HS-03-31 | Speed / 재생 속도 조절 | HS-AC-16 |
| HS-03-32 | Seek / 타임라인을 통한 재생 위치 이동 | HS-AC-16 |
| HS-03-33 | Step / 이전·다음 시간 단위 이동 | HS-AC-16 |
| HS-03-34 | Time / 현재 재생 시간 및 전체 길이 표시 | HS-AC-16 |
| HS-03-35 | Zoom / 확대·축소 | HS-AC-17 |
| HS-03-36 | Pan / 미리보기 화면 이동 | HS-AC-17 |
| HS-03-37 | Focus / Fit / 영웅 중심으로 화면 맞춤 | GAP — individual link/AC review required |
| HS-03-38 | Flip / 좌우 반전 | HS-AC-17 |
| HS-03-39 | Bone / 실제 Runtime Bone 표시·숨김 | HS-AC-18 |
| HS-03-40 | Background / 미리보기 배경 변경 | GAP — individual link/AC review required |
| HS-03-41 | View Reset / 확대·이동 등 화면 상태 초기화 | GAP — individual link/AC review required |
| HS-03-42 | Mouse Control / 마우스를 통한 화면 조작 | GAP — individual link/AC review required |
| HS-03-43 | Keyboard Control / 키보드 조작 및 Focus 이동 | GAP — individual link/AC review required |
| HS-03-44 | Candidate Preview / 원본 스킨 후보의 리소스 미리보기 | GAP — individual link/AC review required |
| HS-03-45 | Planned Preview / 팔레트·FX 구성에 따라 결정된 예정 리소스 미리보기 | HS-AC-21 |
| HS-03-46 | Preview Source / 현재 재생 중인 리소스 출처 표시 | HS-AC-21 |
| HS-03-47 | Preview State / 원본·작업 구성 미리보기 구분 | HS-AC-21 |
| HS-03-48 | Selection Link / 스킨 탐색 및 선택 기능과 연동 | GAP — individual link/AC review required |
| HS-03-49 | Read Only / 미리보기 과정에서 원본 수정 금지 | HS-AC-10, HS-AC-23, HS-AC-58 |
| HS-06-01 | 영웅별 배열 / 영웅별 독립적인 팔레트 구성 관리 | HS-AC-24 |
| HS-06-02 | 원본 슬롯 / 스킨의 실제 원본 팔레트 표시 | GAP — individual link/AC review required |
| HS-06-03 | 배정 슬롯 / 작업 구성에서 사용할 팔레트 표시 | GAP — individual link/AC review required |
| HS-06-04 | 팔레트 이미지 / 슬롯별 스킨 Portrait 표시 | GAP — individual link/AC review required |
| HS-06-05 | 배열 변경 / 스킨의 배정 슬롯 및 순서 변경 | GAP — individual link/AC review required |
| HS-06-06 | 슬롯 교환 / 두 스킨의 배정 슬롯 교환 | HS-AC-31 |
| HS-06-07 | 기본 팔레트 / 실제 영웅의 기본 팔레트 식별 | GAP — individual link/AC review required |
| HS-06-08 | 보호 슬롯 / 기본 및 보호 대상 팔레트 구분 | HS-AC-26 |
| HS-06-09 | 배열 미리보기 / 변경 예정 팔레트 구성 확인 | GAP — individual link/AC review required |
| HS-06-10 | 변경 정보 / 원본 슬롯과 배정 슬롯의 변경 내역 표시 | GAP — individual link/AC review required |
| HS-08-01 | 슬롯 정책 / 영웅별 사용 가능 슬롯 정책 적용 | HS-AC-37 |
| HS-08-02 | 자동 배정 / 선택된 스킨을 빈 슬롯에 자동 배정 | HS-AC-25 |
| HS-08-03 | 선택 우선 / 선택된 스킨에 슬롯 우선 배정 | HS-AC-29 |
| HS-08-04 | 잠금 우선 / 잠긴 슬롯을 먼저 확보 | HS-AC-27, HS-AC-33 |
| HS-08-05 | 기존 배정 유지 / 유효한 이전 배정값 우선 유지 | HS-AC-28 |
| HS-08-06 | 빈 슬롯 탐색 / 사용 가능한 슬롯 식별 | HS-AC-25 |
| HS-08-07 | 일관된 배정 / 동일 입력과 정책에서 동일한 결과 제공 | GAP — individual link/AC review required |
| HS-08-08 | 미선택 스킨 / 잔여 슬롯에 임시 배정 표시 | HS-AC-29 |
| HS-08-09 | 배정 갱신 / 선택·해제 및 슬롯 변경 시 배정 상태 갱신 | GAP — individual link/AC review required |
| HS-08-10 | 영웅별 독립 배정 / 다른 영웅의 슬롯 사용량과 분리 | HS-AC-24 |
| HS-08-11 | 슬롯 부족 / 배정 불가능한 스킨 및 부족 수 표시 | HS-AC-34 |
| HS-08-12 | 자동 배정 결과 / 배정·유지·변경·미배정 결과 표시 | GAP — individual link/AC review required |
| HS-09-01 | 수동 배정 / 사용자가 특정 슬롯 직접 지정 | HS-AC-30 |
| HS-09-02 | 슬롯 선택 목록 / 사용 가능·사용 중·보호 슬롯 구분 | HS-AC-30 |
| HS-09-03 | 슬롯 잠금 / 지정된 배정값 고정 | GAP — individual link/AC review required |
| HS-09-04 | 잠금 해제 / 자동 배정 가능한 상태로 변경 | GAP — individual link/AC review required |
| HS-09-05 | 자동 배정 보호 / 자동 배정 시 잠긴 값 유지 | HS-AC-27, HS-AC-33 |
| HS-09-06 | 개별 초기화 / 특정 스킨의 배정 및 잠금 초기화 | GAP — individual link/AC review required |
| HS-09-07 | 일괄 초기화 / 현재 영웅의 배정 구성 초기화 | GAP — individual link/AC review required |
| HS-09-08 | 초기화 확인 / 잠금 포함 초기화 전 사용자 확인 | GAP — individual link/AC review required |
| HS-09-09 | 수동 변경 확인 / 기존 잠금 슬롯 변경 시 사용자 확인 | GAP — individual link/AC review required |
| HS-09-10 | 변경 취소 / 적용 전 수동 배정 변경 취소 | GAP — individual link/AC review required |
| HS-09-11 | 배정 상태 보존 / Workspace 저장·복원 기능 연동 | HS-AC-36 |
| HS-10-01 | 중복 검사 / 동일 영웅의 배정 슬롯 중복 검사 | HS-AC-32, HS-AC-33 |
| HS-10-02 | 보호 슬롯 검사 / 보호 슬롯과의 충돌 검사 | HS-AC-26 |
| HS-10-03 | 범위 검사 / 허용되지 않은 슬롯 배정 검사 | GAP — individual link/AC review required |
| HS-10-04 | 충돌 대상 / 충돌 스킨, 출처 및 슬롯 표시 | HS-AC-32 |
| HS-10-05 | 사용량 표시 / 사용 가능·사용 중·잔여 슬롯 수 | GAP — individual link/AC review required |
| HS-10-06 | 잠금 현황 / 잠긴 슬롯 수 및 대상 표시 | GAP — individual link/AC review required |
| HS-10-07 | 미배정 현황 / 선택됐지만 배정되지 않은 스킨 표시 | HS-AC-34 |
| HS-10-08 | 충돌 해결 / 수동 재배정·교환·선택 해제 지원 | HS-AC-31 |
| HS-10-09 | 재검사 / 배정 변경 후 충돌 상태 갱신 | GAP — individual link/AC review required |
| HS-10-10 | 출력 차단 / 미해결 충돌 및 미배정 상태에서 Export 차단 | HS-AC-35 |
| HS-10-11 | 검사 범위 / 선택 스킨과 실제 적용 예정 구성 검사 | GAP — individual link/AC review required |
| HS-10-12 | 정책 미확인 / 슬롯 정책 검증 불가 시 정상 판정 금지 | HS-AC-37 |
| HS-12-01 | Skeleton 식별 | HS-AC-39 |
| HS-12-02 | Atlas 식별 | HS-AC-39 |
| HS-12-03 | Texture 식별 | HS-AC-39 |
| HS-12-04 | 공용 anim 식별 | GAP — individual link/AC review required |
| HS-12-05 | 슬롯 내부 리소스 식별 | GAP — individual link/AC review required |
| HS-12-06 | 커스텀 Skeleton 식별 | GAP — individual link/AC review required |
| HS-12-07 | PNG 전용 스킨 식별 | GAP — individual link/AC review required |
| HS-12-08 | 버전 및 파서 지원 확인 | GAP — individual link/AC review required |
| HS-12-09 | Bone·IK·Slot 검사 | GAP — individual link/AC review required |
| HS-12-10 | Attachment 검사 | HS-AC-48 |
| HS-12-11 | Mesh·Weighted Mesh 검사 | GAP — individual link/AC review required |
| HS-12-12 | Animation·Timeline·Event 검사 | GAP — individual link/AC review required |
| HS-12-13 | Atlas Page·Region 검사 | GAP — individual link/AC review required |
| HS-12-14 | 리소스 참조 연결 검사 | GAP — individual link/AC review required |
| HS-12-15 | 파싱 상태 구분 | HS-AC-53 |
| HS-12-16 | Base Game·DLC 기준 식별 | HS-AC-40 |
| HS-12-17 | 모드 영웅 기준 모드 식별 | HS-AC-41 |
| HS-12-18 | 기준 출처 표시 | HS-AC-40, HS-AC-41 |
| HS-12-19 | modfiles.txt 적용 파일 확인 | GAP — individual link/AC review required |
| HS-12-20 | 동일 상대경로 SHA256 비교 | HS-AC-42 |
| HS-12-21 | 동일 파일 식별 | HS-AC-42 |
| HS-12-22 | 변경 파일 식별 | HS-AC-43 |
| HS-12-23 | 신규 파일 식별 | GAP — individual link/AC review required |
| HS-12-24 | 필수 누락 파일 식별 | HS-AC-47 |
| HS-12-25 | 비교 불가 표시 | HS-AC-53 |
| HS-12-26 | 경로·출처·해시·결과 표시 | HS-AC-43 |
| HS-12-27 | 기존 4개 분류 활용 | GAP — individual link/AC review required |
| HS-12-28 | SAFE 공용 변경 없음 | GAP — individual link/AC review required |
| HS-12-29 | SAFE\_CUSTOM\_FX 공용 FX 변경 | HS-AC-45 |
| HS-12-30 | WARNING 추가 검사 필요 | GAP — individual link/AC review required |
| HS-12-31 | CUSTOM\_SPINE 공용 Skeleton 변경 | HS-AC-44 |
| HS-12-32 | UNKNOWN 정보 부족 | HS-AC-53 |
| HS-12-33 | 분류 우선순위 적용 | HS-AC-46 |
| HS-12-34 | 분류 사유 및 파일 표시 | GAP — individual link/AC review required |
| HS-12-35 | 원본 변경 시 재분류 | HS-AC-57 |
| HS-12-36 | 분류·재생·병합 독립 판정 | HS-AC-49 |
| HS-13-01 | 공용 Skeleton 충돌 | HS-AC-50 |
| HS-13-02 | 공용 Atlas 충돌 | GAP — individual link/AC review required |
| HS-13-03 | 공용 Texture 충돌 | GAP — individual link/AC review required |
| HS-13-04 | 동일 경로·내용 식별 | GAP — individual link/AC review required |
| HS-13-05 | Attachment-Region 연결 | HS-AC-48 |
| HS-13-06 | Page-Texture 연결 | HS-AC-47 |
| HS-13-07 | Region 이미지 범위 | GAP — individual link/AC review required |
| HS-13-08 | Animation 의존성 | GAP — individual link/AC review required |
| HS-13-09 | 공용 리소스 의존성 | GAP — individual link/AC review required |
| HS-13-10 | 외부 모드 의존성 | HS-AC-52 |
| HS-13-11 | 원본 슬롯명 참조 | HS-AC-51 |
| HS-13-12 | 재배정 경로 참조 | HS-AC-51 |
| HS-13-13 | 전체 예정 구성 검사 | GAP — individual link/AC review required |
| HS-13-14 | 충돌 경로·출처·근거 | HS-AC-50 |
| HS-13-15 | 변경 시 재검사 | HS-AC-57 |
| HS-13-16 | 자동 병합 후보 식별 | GAP — individual link/AC review required |
| HS-13-17 | 미확인·충돌 자동 제외 | GAP — individual link/AC review required |
| HS-13-18 | 수동 제외 | HS-AC-54 |
| HS-13-19 | 슬롯 파일 강제 포함 요청 | HS-AC-55 |
| HS-13-20 | 공용 Spine 덮어쓰기 금지 | HS-AC-55 |
| HS-13-21 | 위험 확인 | HS-AC-55 |
| HS-13-22 | 필수 참조·경로 오류 우회 금지 | HS-AC-56 |
| HS-13-23 | 허용·경고·차단·미확인 표시 | GAP — individual link/AC review required |
| HS-13-24 | 미해결 필수 오류 Export 차단 | HS-AC-35 |
| HS-13-25 | 검사 및 선택 기록 | GAP — individual link/AC review required |
| HS-14-01 | 영웅별 FX 제공자 탐색 | HS-AC-59 |
| HS-14-02 | 실제 적용 파일 및 출처 표시 | HS-AC-59 |
| HS-14-03 | 기본·커스텀 FX 구분 | GAP — individual link/AC review required |
| HS-14-04 | Skill·Action 연결 근거 표시 | GAP — individual link/AC review required |
| HS-14-05 | 공용 Runtime 미리보기 | HS-AC-22 |
| HS-14-06 | 제공자 활성화·비활성화 | HS-AC-59 |
| HS-14-07 | 선택 스킨과 FX 선택 독립 관리 | GAP — individual link/AC review required |
| HS-14-08 | 필수 FX 의존성 표시 | GAP — individual link/AC review required |
| HS-14-09 | 누락·미지원 상태 표시 | GAP — individual link/AC review required |
| HS-15-01 | 동일 출력 상대경로 충돌 탐지 | GAP — individual link/AC review required |
| HS-15-02 | 동일 내용 중복 식별 | GAP — individual link/AC review required |
| HS-15-03 | 제공자 우선순위 수동 변경 | HS-AC-60 |
| HS-15-04 | 최종 승자 및 제외 파일 표시 | HS-AC-60 |
| HS-15-05 | 동순위 충돌 해결 요청 | HS-AC-61 |
| HS-15-06 | Skeleton·Atlas·Texture 세트 참조 일관성 검사 | HS-AC-62 |
| HS-15-07 | 선택 변경 시 재계산 | HS-AC-60 |
| HS-15-08 | Planned Preview 연동 | GAP — individual link/AC review required |
| HS-15-09 | 우선순위 저장·복원 | GAP — individual link/AC review required |
| HS-15-10 | 미해결 필수 충돌 출력 차단 | HS-AC-61 |
| HS-07-01 | 동일 영웅 선택 스킨 병합 계획 생성 | HS-AC-63 |
| HS-07-02 | 복수 영웅은 독립 계획으로 구성 | GAP — individual link/AC review required |
| HS-07-03 | 배정 슬롯 기준 목적 경로 표시 | GAP — individual link/AC review required |
| HS-07-04 | 공용 리소스 및 FX 적용 계획 표시 | GAP — individual link/AC review required |
| HS-07-05 | 동일 파일 중복 제거 후보 식별 | GAP — individual link/AC review required |
| HS-07-06 | 다른 내용 동일 경로 충돌 차단 | HS-AC-64 |
| HS-07-07 | 참조 변경 필요 파일 표시 | GAP — individual link/AC review required |
| HS-07-08 | 자동 Skeleton 변환 제외 | GAP — individual link/AC review required |
| HS-07-09 | 검증된 계획만 Workspace에 복사 | HS-AC-63 |
| HS-07-10 | 실패 시 부분 결과 폐기 또는 격리 | HS-AC-65 |
| HS-07-11 | 원본 불변 | HS-AC-10, HS-AC-38, HS-AC-58 |
| HS-07-12 | 계획과 실제 결과 차이 표시 | GAP — individual link/AC review required |
| HS-16-01 | 필수 파일 존재 검사 | HS-AC-47 |
| HS-16-02 | 파일 읽기 가능 여부 | GAP — individual link/AC review required |
| HS-16-03 | SHA256 변경 검사 | HS-AC-67 |
| HS-16-04 | Skeleton·Atlas·Texture 참조 검사 공유 | GAP — individual link/AC review required |
| HS-16-05 | 목적 경로 충돌 검사 | HS-AC-64 |
| HS-16-06 | 절대 경로 및 경로 탈출 차단 | HS-AC-66 |
| HS-16-07 | symlink·junction 등 우회 경로 차단 | HS-AC-66 |
| HS-16-08 | Windows 대소문자 및 예약명 충돌 검사 | GAP — individual link/AC review required |
| HS-16-09 | 허용 Workspace 경계 확인 | HS-AC-66 |
| HS-16-10 | 원본 변경 시 검증 무효화 | HS-AC-67 |
| HS-16-11 | 출력 직전 재검사 | HS-AC-73 |
| HS-16-12 | 오류·경고·미확인 근거 표시 | GAP — individual link/AC review required |
| HS-16-13 | 강제 포함으로 안전 검사 우회 금지 | HS-AC-56 |
| HS-18-01 | Workspace별 구성 저장 | GAP — individual link/AC review required |
| HS-18-02 | 팩 이름 및 구성 식별자 저장 | GAP — individual link/AC review required |
| HS-18-03 | 영웅·후보·출처 식별 정보 저장 | GAP — individual link/AC review required |
| HS-18-04 | 선택·배정·잠금·수동 제외 저장 | HS-AC-36, HS-AC-68 |
| HS-18-05 | FX 제공자 및 우선순위 저장 | HS-AC-68 |
| HS-18-06 | 구성 형식 버전 기록 | GAP — individual link/AC review required |
| HS-18-07 | 저장되지 않은 변경 표시 | GAP — individual link/AC review required |
| HS-18-08 | 불러오기 전 변경 확인 | GAP — individual link/AC review required |
| HS-18-09 | 누락·변경된 원본 표시 | HS-AC-69 |
| HS-18-10 | 복원 후 재검사 | HS-AC-69 |
| HS-18-11 | 이전 형식 호환 여부 표시 | GAP — individual link/AC review required |
| HS-18-12 | 저장 실패 시 이전 정상 구성 보호 | HS-AC-70 |
| HS-19-01 | 팩 이름 입력 및 검증 | HS-AC-71 |
| HS-19-02 | 영웅별 포함 스킨 요약 | HS-AC-71 |
| HS-19-03 | 최종 팔레트·FX·공용 리소스 목록 | HS-AC-71 |
| HS-19-04 | 필요 모드 의존성 표시 | HS-AC-71 |
| HS-19-05 | 파일 작업 계획 확인 | GAP — individual link/AC review required |
| HS-19-06 | 검증 결과 표시 | GAP — individual link/AC review required |
| HS-19-07 | Custom Mod 메타데이터 생성 요구 | GAP — individual link/AC review required |
| HS-19-08 | manifest 및 작업 로그 생성 | HS-AC-77 |
| HS-19-09 | Workspace staging 생성 | HS-AC-72 |
| HS-19-10 | 미해결 오류 시 제작 차단 | HS-AC-72 |
| HS-19-11 | 기존 팩과 변경 내역 표시 | GAP — individual link/AC review required |
| HS-20-01 | 공통 Export 호출 | GAP — individual link/AC review required |
| HS-20-02 | 출력 경로 사용자 확인 | GAP — individual link/AC review required |
| HS-20-03 | 원본 및 기존 모드 직접 수정 금지 | HS-AC-10 |
| HS-20-04 | 기존 생성 팩 교체 전 확인 | HS-AC-74 |
| HS-20-05 | 교체 전 백업 생성 및 검증 | HS-AC-74 |
| HS-20-06 | 임시 출력 검증 후 반영 | HS-AC-73, HS-AC-75 |
| HS-20-07 | 실패 시 이전 정상 출력 복원 | HS-AC-75 |
| HS-20-08 | 복구 실패 시 백업 보존 및 경로 표시 | HS-AC-76 |
| HS-20-09 | 출력 결과·파일 수·오류 로그 표시 | HS-AC-77 |
| HS-20-10 | 실제 게임 인식 검증 상태 별도 기록 | HS-AC-77 |
| HS-20-11 | 백업 복구 요청 시 대상 및 덮어쓰기 확인 | GAP — individual link/AC review required |
| HS-20-12 | 동시 출력 충돌 방지 | GAP — individual link/AC review required |

## Counts and limitations
77 AC rows; 270 unique detailed requirement IDs; 156 linked IDs; 114 not explicitly linked. Invalid linked IDs: none. Reverse gaps are not proof of absent AC: semantic review required. No independent failure fixture yet for every unlinked requirement. Other hero submenus and prose remain pending. Source approval and implementation evidence unchanged.
