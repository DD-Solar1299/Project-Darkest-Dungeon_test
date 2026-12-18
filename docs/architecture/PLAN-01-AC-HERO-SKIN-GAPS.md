# Skin gap closure — Draft
Source: https://app.notion.com/p/42ac68f5db4c816b8767deef19534586 ; prior individual table @fc3bc12303d834acbcda6648869b06ecfb2ad027. All 114 gap IDs checked against prior reverse index and current source. Existing AC links are proposed semantic links; N means new candidate. Each row is a supplemental test candidate even when linked to an existing AC, not a claim that the existing AC alone covers every assertion. All unexecuted.

| Requirement | Source wording | Existing AC or new candidate | Given/When | Normal | Failure | Exception | Technical gate |
|---|---|---|---|---|---|---|---|
| HS-01-05 | 리소스 식별 / 스킨 관련 이미지·Spine·FX 파일 연결 | NEW HS-AC-CAND-001 | 이미지·Spine·FX 세트 탐색 | 각 파일 참조 연결 | Texture 삭제→누락 표시 | 같은 이름 다른 출처 분리 | HS-TV-10, HS-TV-15 |
| HS-01-07 | 목록 갱신 / 재탐색을 통한 변경사항 반영 | NEW HS-AC-CAND-002 | 후보 추가 후 재탐색 | 새 후보 반영 | 삭제 후보를 정상으로 유지 금지 | 기존 선택 재검증 | HS-TV-56 |
| HS-01-08 | 기본 스킨 / 영웅 뷰어와 동일한 기본 스킨 규칙 적용 | NEW HS-AC-CAND-003 | 동일 영웅 두 화면 조회 | 동일 기본 스킨 | 기준 없음→미확인 | 모드 영웅 별도 | HS-TV-23, HS-TV-24 |
| HS-11-08 | 조건 초기화 / 검색·필터 초기화 | NEW HS-AC-CAND-004 | 검색과 필터 적용 후 초기화 | 조건 초기화 | 선택까지 삭제 금지 | 빈 결과에서도 초기화 | — |
| HS-11-09 | 결과 수 / 전체·검색 결과·선택 수 표시 | NEW HS-AC-CAND-005 | 전체 5, 결과 2, 선택 3 | 각 수 구분 | 숨은 선택 누락 금지 | 0건 표시 | — |
| HS-11-10 | 개별 선택 / 스킨 병합 대상 포함·제외 | NEW HS-AC-CAND-006 | 후보 포함 후 제외 | 선택 상태 반영 | 없는 후보 선택 금지 | 동일 팔레트 별도 | — |
| HS-11-11 | 다중 선택 / 복수 스킨 선택 | NEW HS-AC-CAND-007 | 두 후보 선택 | 두 선택 유지 | 한 후보로 덮어쓰기 금지 | 복수 출처 | — |
| HS-11-12 | 일괄 선택 / 현재 검색·필터 결과 전체 선택 | NEW HS-AC-CAND-008 | 필터 결과 2개 일괄 선택 | 두 결과 포함 | 숨은 미선택 후보 추가 금지 | 기존 숨은 선택 유지 | — |
| HS-11-13 | 선택 해제 / 개별·일괄 선택 해제 | NEW HS-AC-CAND-009 | 개별 및 일괄 해제 | 대상 선택 해제 | 다른 범위 임의 해제 금지 | 일괄 범위 정책 확인 | — |
| HS-11-16 | 경로 열기 / 원본 스킨 폴더 위치 확인 | NEW HS-AC-CAND-010 | 존재하는 원본 폴더 열기 | 정확 경로 표시 | 삭제 경로 오류 | 쓰기 작업 없음 | HS-TV-53 |
| HS-11-17 | 미리보기 연동 / 선택한 스킨을 공통 Runtime에 전달 | HS-AC-22 | 선택 후보 Runtime 전달 | 정확 리소스 재생 | 다른 후보 전달 금지 | 미지원 표시 | HS-TV-12 |
| HS-17-01 | 파일 가져오기 / 외부 스킨 관련 파일 선택 | HS-AC-07, HS-AC-08 | 유효 외부 파일 선택 | 검증 후 복사 | 잘못된 파일 중단 | 취소 무변경 | HS-TV-52 |
| HS-17-02 | 폴더 가져오기 / 외부 스킨 폴더 선택 | HS-AC-07, HS-AC-08 | 유효 외부 폴더 선택 | 검증 후 복사 | 필수 누락 중단 | 중첩 경로 검사 | HS-TV-52, HS-TV-53 |
| HS-17-03 | Drag & Drop / 파일·폴더 드래그 앤 드롭 | NEW HS-AC-CAND-014 | 파일·폴더 Drop | 공통 Import 호출 | 잘못된 Drop 거부 | 복수 입력 정책 보류 | HS-TV-52 |
| HS-03-03 | 이미지 선택 / 스킨에 존재하는 이미지 목록 및 개별 조회 | NEW HS-AC-CAND-015 | 이미지 두 개 선택 전환 | 선택 이미지 표시 | 삭제 이미지 오류 | 동명 출처 분리 | — |
| HS-03-04 | 원본 Texture / 원본 PNG 및 Atlas 이미지 확인 | NEW HS-AC-CAND-016 | PNG 및 Atlas 조회 | 원본 이미지 표시 | 손상 PNG 오류 | 읽기 전용 | HS-TV-10 |
| HS-03-06 | 리소스 정보 / 이미지 출처, 파일명, 경로 확인 | NEW HS-AC-CAND-017 | 동명 이미지 두 출처 | 파일명·경로·출처 표시 | 잘못된 출처 금지 | 누락 경로 표시 | — |
| HS-03-16 | Action 선택 / 실제 존재하는 Action 목록 표시 | NEW HS-AC-CAND-018 | 실제 Action 목록 조회 | 실제 항목만 표시 | 미정의 Action 생성 금지 | 빈 목록 | HS-TV-15 |
| HS-03-20 | FX 개별 조회 / 실제 FX 애니메이션 선택 및 재생 | NEW HS-AC-CAND-019 | FX Animation 직접 선택 | 선택 FX 재생 | 없는 FX 재생 금지 | 지원 불가 표시 | HS-TV-16 |
| HS-03-21 | FX 표시 전환 / FX 표시·숨김 | NEW HS-AC-CAND-020 | FX 표시 끄고 켜기 | 표시 상태 반영 | 숨김 중 FX 표시 금지 | 기본 모션 유지 | HS-TV-16 |
| HS-03-22 | 커스텀 FX / 스킨 모드가 제공하는 FX 미리보기 | NEW HS-AC-CAND-021 | 모드 제공 FX 선택 | 해당 FX 미리보기 | 참조 누락 오류 | 기본 FX와 구분 | HS-TV-16, HS-TV-48 |
| HS-03-24 | 자세 전환 / 실제 데이터에 정의된 자세 및 변신 동작 반영 | NEW HS-AC-CAND-022 | 정의된 변신 Action 선택 | 정의된 자세 반영 | 미정의 자세 추측 금지 | 변신 없는 영웅 | HS-TV-15 |
| HS-03-25 | 지속 FX / 실제 리소스에 존재하는 지속형 FX 표시 | NEW HS-AC-CAND-023 | 지속 FX 정의 재생 | 지속 효과 표시 | 타이밍 미확인 정상 금지 | 지속 FX 없음 | HS-TV-16 |
| HS-03-37 | Focus / Fit / 영웅 중심으로 화면 맞춤 | NEW HS-AC-CAND-024 | 화면 밖 영웅 Fit | 영웅 중심 맞춤 | 빈 리소스 오류 방지 | 극단 크기 | HS-TV-20 |
| HS-03-40 | Background / 미리보기 배경 변경 | NEW HS-AC-CAND-025 | 배경 변경 | 배경만 변경 | 리소스 재배정 금지 | 기본 배경 복귀 | — |
| HS-03-41 | View Reset / 확대·이동 등 화면 상태 초기화 | NEW HS-AC-CAND-026 | Zoom/Pan 후 Reset | 화면 상태 초기화 | 스킨 선택 변경 금지 | 재생 상태 정책 보류 | — |
| HS-03-42 | Mouse Control / 마우스를 통한 화면 조작 | HS-AC-17 | 마우스로 확대·이동 | 화면 조작 반영 | 리소스 없는 상태 안전 | 경계 입력 | — |
| HS-03-43 | Keyboard Control / 키보드 조작 및 Focus 이동 | NEW HS-AC-CAND-028 | 키보드 조작 및 Focus 이동 | 지정 동작 수행 | 입력 필드에서 오작동 금지 | 단축키 미확정 | — |
| HS-03-44 | Candidate Preview / 원본 스킨 후보의 리소스 미리보기 | HS-AC-11, HS-AC-12 | 원본 후보 미리보기 | 후보 리소스 표시 | 예정 구성으로 오인 금지 | 원본 불변 | HS-TV-19 |
| HS-03-48 | Selection Link / 스킨 탐색 및 선택 기능과 연동 | HS-AC-19 | 탐색 목록 후보 전환 | 미리보기 갱신 | 이전 후보 표시 금지 | 선택과 병합 포함 구분 | HS-TV-12 |
| HS-06-02 | 원본 슬롯 / 스킨의 실제 원본 팔레트 표시 | NEW HS-AC-CAND-031 | 원본 A 배정 C | 원본 A 표시 | 배정 C로 원본 덮어쓰기 금지 | 정책 미확인 표시 | HS-TV-26 |
| HS-06-03 | 배정 슬롯 / 작업 구성에서 사용할 팔레트 표시 | HS-AC-30 | 슬롯 C 지정 | 작업 배정 C 표시 | 원본 슬롯 변경 금지 | 미배정 표시 | HS-TV-22 |
| HS-06-04 | 팔레트 이미지 / 슬롯별 스킨 Portrait 표시 | NEW HS-AC-CAND-033 | 두 슬롯 Portrait 조회 | 각 후보 이미지 표시 | 누락 이미지 오인 금지 | 빈 슬롯 | — |
| HS-06-05 | 배열 변경 / 스킨의 배정 슬롯 및 순서 변경 | HS-AC-30, HS-AC-31 | 배정 변경·교환 | 새 배열 반영 | 보호 슬롯 충돌 표시 | 잠금 확인 | HS-TV-27 |
| HS-06-07 | 기본 팔레트 / 실제 영웅의 기본 팔레트 식별 | NEW HS-AC-CAND-035 | 기본 영웅 팔레트 조회 | 근거 있는 기본값 | 추측 금지 | 모드 기준 별도 | HS-TV-23, HS-TV-24 |
| HS-06-09 | 배열 미리보기 / 변경 예정 팔레트 구성 확인 | HS-AC-21 | 배정 변경 후 예정 미리보기 | 새 배열 표시 | 옛 배열 표시 금지 | 미검증 표시 | HS-TV-19 |
| HS-06-10 | 변경 정보 / 원본 슬롯과 배정 슬롯의 변경 내역 표시 | NEW HS-AC-CAND-037 | A에서 C로 배정 | A→C 변경 표시 | 원본 정보 유실 금지 | 변경 없음 | HS-TV-26 |
| HS-08-07 | 일관된 배정 / 동일 입력과 정책에서 동일한 결과 제공 | NEW HS-AC-CAND-038 | 동일 입력 두 번 배정 | 동일 결과 | 비결정적 결과 실패 | 입력 순서 정책 확인 | HS-TV-29 |
| HS-08-09 | 배정 갱신 / 선택·해제 및 슬롯 변경 시 배정 상태 갱신 | NEW HS-AC-CAND-039 | 선택 해제 후 재배정 | 상태 갱신 | 옛 충돌 상태 잔존 금지 | 잠금 유지 | HS-TV-30 |
| HS-08-12 | 자동 배정 결과 / 배정·유지·변경·미배정 결과 표시 | NEW HS-AC-CAND-040 | 유지·변경·미배정 혼합 | 각 상태 표시 | 미배정 성공 표시 금지 | 0건 | — |
| HS-09-03 | 슬롯 잠금 / 지정된 배정값 고정 | HS-AC-27 | 슬롯 지정 후 잠금 및 재배정 | 잠금 유지 | 자동 해제 금지 | 잘못된 잠금 오류 | HS-TV-30 |
| HS-09-04 | 잠금 해제 / 자동 배정 가능한 상태로 변경 | NEW HS-AC-CAND-042 | 잠금 해제 후 자동 배정 | 재배정 가능 | 다른 잠금 해제 금지 | 이미 해제 상태 | HS-TV-30 |
| HS-09-06 | 개별 초기화 / 특정 스킨의 배정 및 잠금 초기화 | NEW HS-AC-CAND-043 | 한 후보 초기화 | 해당 배정·잠금 초기화 | 다른 후보 변경 금지 | 잠금 확인 | HS-TV-30 |
| HS-09-07 | 일괄 초기화 / 현재 영웅의 배정 구성 초기화 | NEW HS-AC-CAND-044 | 영웅 A 일괄 초기화 | A 구성 초기화 | B 변경 금지 | 잠금 확인 | HS-TV-30 |
| HS-09-08 | 초기화 확인 / 잠금 포함 초기화 전 사용자 확인 | NEW HS-AC-CAND-045 | 잠금 포함 초기화 거절 | 변경 없음 | 확인 없는 초기화 금지 | 승인 시 대상만 | HS-TV-30 |
| HS-09-09 | 수동 변경 확인 / 기존 잠금 슬롯 변경 시 사용자 확인 | NEW HS-AC-CAND-046 | 잠긴 슬롯 수동 변경 거절 | 기존값 유지 | 확인 우회 금지 | 승인 후 재검사 | HS-TV-30 |
| HS-09-10 | 변경 취소 / 적용 전 수동 배정 변경 취소 | NEW HS-AC-CAND-047 | 수동 배정 편집 취소 | 적용 전 값 유지 | 부분 적용 금지 | 다른 변경 유지 | — |
| HS-10-03 | 범위 검사 / 허용되지 않은 슬롯 배정 검사 | NEW HS-AC-CAND-048 | 허용 범위 밖 슬롯 입력 | 범위 오류 | 정상 판정 금지 | 정책 미확인 | HS-TV-22 |
| HS-10-05 | 사용량 표시 / 사용 가능·사용 중·잔여 슬롯 수 | NEW HS-AC-CAND-049 | 가용 4 사용 2 | 잔여 2 표시 | 보호 슬롯 가용 포함 금지 | 중복 사용량 정책 확인 | HS-TV-22 |
| HS-10-06 | 잠금 현황 / 잠긴 슬롯 수 및 대상 표시 | NEW HS-AC-CAND-050 | 잠금 두 개 조회 | 수와 대상 표시 | 중복 잠금 숨김 금지 | 오류 잠금 포함 | HS-TV-30 |
| HS-10-09 | 재검사 / 배정 변경 후 충돌 상태 갱신 | NEW HS-AC-CAND-051 | 충돌 슬롯 재배정 | 충돌 상태 갱신 | 옛 오류 잔존 금지 | 다른 오류 유지 | — |
| HS-10-11 | 검사 범위 / 선택 스킨과 실제 적용 예정 구성 검사 | NEW HS-AC-CAND-052 | 선택 후보와 예정 FX 검사 | 실제 적용 구성 검사 | 필수 의존 누락 금지 | 미선택 후보 별도 | HS-TV-43 |
| HS-12-04 | 공용 anim 식별 | NEW HS-AC-CAND-053 | 공용 anim 파일 탐색 | 공용 참조 식별 | 슬롯 파일로 오인 금지 | 모드 기준 | HS-TV-35 |
| HS-12-05 | 슬롯 내부 리소스 식별 | NEW HS-AC-CAND-054 | 슬롯 내부 파일 탐색 | 슬롯 소속 표시 | 공용 파일 혼입 금지 | 중첩 경로 | HS-TV-26 |
| HS-12-06 | 커스텀 Skeleton 식별 | HS-AC-44 | 커스텀 Skeleton 비교 | 변경 Skeleton 식별 | 동일 해시 변경 판정 금지 | 슬롯 독립 여부 검증 | HS-TV-37, HS-TV-41 |
| HS-12-07 | PNG 전용 스킨 식별 | HS-AC-13 | PNG 전용 후보 검사 | PNG 전용 식별 | Skeleton 존재 시 오분류 금지 | 공용 연결 미확인 | HS-TV-40 |
| HS-12-08 | 버전 및 파서 지원 확인 | HS-AC-53 | 미지원 버전 입력 | 지원 여부 표시 | 정상 판정 금지 | 버전 불명 | HS-TV-10 |
| HS-12-09 | Bone·IK·Slot 검사 | NEW HS-AC-CAND-058 | Bone·IK·Slot 참조 검사 | 유효 참조 식별 | 없는 Bone 참조 오류 | 미지원 구조 미확인 | HS-TV-37, HS-TV-39 |
| HS-12-11 | Mesh·Weighted Mesh 검사 | NEW HS-AC-CAND-059 | Mesh·Weighted Mesh 검사 | 구조 및 참조 확인 | 손상 참조 오류 | 미지원 미확인 | HS-TV-39 |
| HS-12-12 | Animation·Timeline·Event 검사 | NEW HS-AC-CAND-060 | Animation·Timeline·Event 검사 | 실제 정의 확인 | 잘못된 참조 오류 | 빈 Event 허용 여부 검증 | HS-TV-37 |
| HS-12-13 | Atlas Page·Region 검사 | NEW HS-AC-CAND-061 | Atlas Page·Region 검사 | 실제 항목 식별 | 없는 Page 오류 | 복수 Page | HS-TV-38 |
| HS-12-14 | 리소스 참조 연결 검사 | HS-AC-48 | Attachment 참조 검사 | Region 연결 확인 | 없는 Region 오류 | 기타 참조는 추가 시험 | HS-TV-38 |
| HS-12-19 | modfiles.txt 적용 파일 확인 | NEW HS-AC-CAND-063 | modfiles.txt 포함·제외 파일 | 적용 파일 구분 | 목록 밖 파일 적용 추정 금지 | manifest 누락 미확인 | HS-TV-44 |
| HS-12-23 | 신규 파일 식별 | NEW HS-AC-CAND-064 | 기준에 없는 새 파일 | 신규 표시 | 변경 파일로 오인 금지 | 기준 미확인 | HS-TV-36 |
| HS-12-27 | 기존 4개 분류 활용 | NEW HS-AC-CAND-065 | 기존 분류 표본 비교 | 원문 분류 체계 유지 | UNKNOWN 누락 금지 | 4개 분류와 UNKNOWN 관계 확인 | HS-TV-46 |
| HS-12-28 | SAFE 공용 변경 없음 | NEW HS-AC-CAND-066 | 공용 변경 없는 후보 | SAFE 후보 | 필수 오류 있으면 병합 허용 금지 | 분류와 병합 독립 | HS-TV-36 |
| HS-12-30 | WARNING 추가 검사 필요 | NEW HS-AC-CAND-067 | 추가 검사 필요 후보 | WARNING 표시 | SAFE 승격 금지 | 정보 부족 UNKNOWN 구분 | HS-TV-46 |
| HS-12-34 | 분류 사유 및 파일 표시 | HS-AC-43 | 변경 파일 분류 | 근거 파일 표시 | 사유 없는 판정 금지 | 복수 사유 | HS-TV-36 |
| HS-13-02 | 공용 Atlas 충돌 | NEW HS-AC-CAND-069 | 공용 Atlas 두 내용 | 충돌 표시 | 자동 덮어쓰기 금지 | 동일 해시 별도 | HS-TV-35 |
| HS-13-03 | 공용 Texture 충돌 | NEW HS-AC-CAND-070 | 공용 Texture 두 내용 | 충돌 표시 | 자동 덮어쓰기 금지 | 동일 해시 별도 | HS-TV-35 |
| HS-13-04 | 동일 경로·내용 식별 | HS-AC-42 | 동일 경로 동일 해시 | 동일 파일 식별 | 다른 해시 동일 처리 금지 | 출처 유지 | HS-TV-36 |
| HS-13-07 | Region 이미지 범위 | NEW HS-AC-CAND-072 | Region이 이미지 경계 초과 | 범위 오류 | 정상 판정 금지 | 회전 Region 검증 | HS-TV-38 |
| HS-13-08 | Animation 의존성 | NEW HS-AC-CAND-073 | Animation 의존 파일 삭제 | 의존성 오류 | 가짜 재생 금지 | 미지원 구조 | HS-TV-37 |
| HS-13-09 | 공용 리소스 의존성 | NEW HS-AC-CAND-074 | 공용 리소스 누락 | 의존성 표시 | 다른 출처 임의 연결 금지 | 기준 모호 | HS-TV-35 |
| HS-13-13 | 전체 예정 구성 검사 | NEW HS-AC-CAND-075 | 전체 예정 구성 검사 | 모든 적용 파일 검사 | 개별 정상만으로 전체 정상 금지 | FX 포함 | HS-TV-49 |
| HS-13-16 | 자동 병합 후보 식별 | NEW HS-AC-CAND-076 | 검증된 호환 후보 | 자동 병합 후보 식별 | 미확인 자동 포함 금지 | 재생과 독립 | HS-TV-47 |
| HS-13-17 | 미확인·충돌 자동 제외 | NEW HS-AC-CAND-077 | 충돌·미확인 후보 | 자동 제외 | 조용한 포함 금지 | 수동 검토 별도 | HS-TV-45 |
| HS-13-23 | 허용·경고·차단·미확인 표시 | NEW HS-AC-CAND-078 | 허용·경고·차단·미확인 표본 | 상태 구분 | 미확인 정상 금지 | 복수 상태 | HS-TV-46 |
| HS-13-25 | 검사 및 선택 기록 | NEW HS-AC-CAND-079 | 검사 후 수동 제외 | 검사·선택 기록 | 기록 유실 금지 | 재검사 revision 구분 | HS-TV-58 |
| HS-14-03 | 기본·커스텀 FX 구분 | NEW HS-AC-CAND-080 | 기본·모드 FX 조회 | 유형 구분 | 출처 혼동 금지 | 기준 불명 | HS-TV-48 |
| HS-14-04 | Skill·Action 연결 근거 표시 | NEW HS-AC-CAND-081 | Skill/Action FX 참조 조회 | 실제 연결 근거 | 이름 추측 금지 | 복수 FX | HS-TV-15 |
| HS-14-07 | 선택 스킨과 FX 선택 독립 관리 | NEW HS-AC-CAND-082 | 스킨 선택 변경 | 독립 FX 선택 유지 | 자동 FX 변경 금지 | 필수 의존 재검사 | HS-TV-48 |
| HS-14-08 | 필수 FX 의존성 표시 | NEW HS-AC-CAND-083 | 필수 FX 의존 조회 | 필수 대상 표시 | 누락 숨김 금지 | 외부 모드 | HS-TV-49 |
| HS-14-09 | 누락·미지원 상태 표시 | NEW HS-AC-CAND-084 | FX 누락·미지원 표본 | 두 상태 구분 | 정상 재생 표시 금지 | 기본 모션 가능 | HS-TV-16 |
| HS-15-01 | 동일 출력 상대경로 충돌 탐지 | HS-AC-61 | 동일 경로 동순위 다른 내용 | 충돌 검출 | 임의 승자 금지 | 다른 우선순위 별도 | HS-TV-50 |
| HS-15-02 | 동일 내용 중복 식별 | NEW HS-AC-CAND-086 | 동일 경로 동일 내용 | 중복 식별 | 다른 내용 제거 금지 | 출처 유지 | HS-TV-50 |
| HS-15-08 | Planned Preview 연동 | HS-AC-21 | FX 승자 변경 후 미리보기 | 예정 승자 반영 | 옛 FX 표시 금지 | 미지원 표시 | HS-TV-19, HS-TV-49 |
| HS-15-09 | 우선순위 저장·복원 | HS-AC-68 | 우선순위 저장 후 복원 | 저장값 복원 | 기본값으로 덮어쓰기 금지 | 누락 제공자 재검사 | HS-TV-55 |
| HS-07-02 | 복수 영웅은 독립 계획으로 구성 | NEW HS-AC-CAND-089 | 두 영웅 병합 계획 | 독립 계획 생성 | 경로 혼합 금지 | 같은 슬롯 허용 | HS-TV-51 |
| HS-07-03 | 배정 슬롯 기준 목적 경로 표시 | NEW HS-AC-CAND-090 | 슬롯 변경 계획 | 목적 경로 표시 | 원본 경로 쓰기 금지 | 경로 규칙 미확인 | HS-TV-51 |
| HS-07-04 | 공용 리소스 및 FX 적용 계획 표시 | NEW HS-AC-CAND-091 | 공용 리소스와 FX 선택 | 적용 계획 표시 | 승자 누락 금지 | 충돌 표시 | HS-TV-51 |
| HS-07-05 | 동일 파일 중복 제거 후보 식별 | NEW HS-AC-CAND-092 | 동일 파일 두 후보 | 중복 제거 후보 | 다른 내용 제거 금지 | 출처 보존 | HS-TV-51 |
| HS-07-07 | 참조 변경 필요 파일 표시 | NEW HS-AC-CAND-093 | 옛 슬롯 참조 포함 | 변경 필요 파일 표시 | 자동 변환 성공 추정 금지 | 미지원 참조 | HS-TV-42, HS-TV-51 |
| HS-07-08 | 자동 Skeleton 변환 제외 | NEW HS-AC-CAND-094 | Skeleton 변환 필요 계획 | 자동 변환 제외 | 바이너리 임의 수정 금지 | 수동 검토 | HS-TV-51 |
| HS-07-12 | 계획과 실제 결과 차이 표시 | NEW HS-AC-CAND-095 | 계획과 실제 파일 목록 비교 | 차이 표시 | 불일치 성공 처리 금지 | 부분 실패 격리 | HS-TV-52 |
| HS-16-02 | 파일 읽기 가능 여부 | NEW HS-AC-CAND-096 | 읽기 권한 없는 파일 | 읽기 오류 표시 | 빈 파일로 처리 금지 | 다른 정상 파일 유지 | HS-TV-53 |
| HS-16-04 | Skeleton·Atlas·Texture 참조 검사 공유 | NEW HS-AC-CAND-097 | 동일 세트 두 검사 경로 | 공통 참조 검사 결과 | 서로 다른 판정 금지 | 미지원 동일 표시 | HS-TV-12 |
| HS-16-08 | Windows 대소문자 및 예약명 충돌 검사 | NEW HS-AC-CAND-098 | A.png/a.png 및 CON 파일명 | Windows 충돌 검출 | 덮어쓰기 금지 | 실제 OS 검증 | HS-TV-54 |
| HS-16-12 | 오류·경고·미확인 근거 표시 | NEW HS-AC-CAND-099 | 오류·경고·미확인 표본 | 근거와 상태 표시 | 미확인 정상 금지 | 복수 원인 | — |
| HS-18-01 | Workspace별 구성 저장 | NEW HS-AC-CAND-100 | Workspace A/B 구성 저장 | 각각 독립 복원 | 다른 구성 덮어쓰기 금지 | 동일 이름 | HS-TV-55 |
| HS-18-02 | 팩 이름 및 구성 식별자 저장 | NEW HS-AC-CAND-101 | 팩 이름 및 구성 ID 저장 | 두 값 복원 | 이름만으로 식별 금지 | 중복 이름 | HS-TV-55 |
| HS-18-03 | 영웅·후보·출처 식별 정보 저장 | NEW HS-AC-CAND-102 | 동일 후보명 복수 출처 저장 | 정확 식별 정보 복원 | 잘못된 출처 선택 금지 | 누락 원본 | HS-TV-55 |
| HS-18-06 | 구성 형식 버전 기록 | NEW HS-AC-CAND-103 | 구성 저장 후 읽기 | 형식 버전 기록 | 버전 누락 정상 처리 금지 | 구형 버전 | HS-TV-55 |
| HS-18-07 | 저장되지 않은 변경 표시 | NEW HS-AC-CAND-104 | 저장 후 선택 변경 | dirty 표시 | 자동 저장으로 임의 해제 금지 | 저장 실패 유지 | HS-TV-55 |
| HS-18-08 | 불러오기 전 변경 확인 | NEW HS-AC-CAND-105 | dirty 상태 불러오기 취소 | 현재 구성 유지 | 무확인 덮어쓰기 금지 | 저장 실패 시 중단 | HS-TV-55 |
| HS-18-11 | 이전 형식 호환 여부 표시 | NEW HS-AC-CAND-106 | 구형·미지원 형식 읽기 | 호환 여부 표시 | 무손실 변환 추정 금지 | 원본 구성 보존 | HS-TV-55 |
| HS-19-05 | 파일 작업 계획 확인 | NEW HS-AC-CAND-107 | 제작 전 파일 계획 조회 | 작업 목록 확인 | 미확인 계획 실행 금지 | 빈 계획 | HS-TV-51 |
| HS-19-06 | 검증 결과 표시 | NEW HS-AC-CAND-108 | 검증 오류 포함 계획 | 검증 결과 표시 | 오류 숨김 금지 | 경고 별도 | HS-TV-52 |
| HS-19-07 | Custom Mod 메타데이터 생성 요구 | NEW HS-AC-CAND-109 | 검증된 팩 메타데이터 생성 | 필수 메타데이터 생성 | 필수 필드 미확인 출력 금지 | 실제 게임 규칙 검증 | HS-TV-57 |
| HS-19-11 | 기존 팩과 변경 내역 표시 | NEW HS-AC-CAND-110 | 기존 팩과 새 계획 비교 | 추가·변경·삭제 차이 표시 | 기존 팩 변경 금지 | 기존 팩 없음 | HS-TV-59 |
| HS-20-01 | 공통 Export 호출 | NEW HS-AC-CAND-111 | 검증된 구성 Export 요청 | 공통 Export 호출 | 직접 쓰기 우회 금지 | 승인 없으면 차단 | HS-TV-59 |
| HS-20-02 | 출력 경로 사용자 확인 | NEW HS-AC-CAND-112 | 출력 경로 확인 취소 | 출력 없음 | 미확인 경로 쓰기 금지 | 원본 겹침 차단 | HS-TV-53 |
| HS-20-11 | 백업 복구 요청 시 대상 및 덮어쓰기 확인 | NEW HS-AC-CAND-113 | 백업 복구 덮어쓰기 거절 | 현재 출력 유지 | 무확인 복구 금지 | 백업 검증 실패 | HS-TV-59 |
| HS-20-12 | 동시 출력 충돌 방지 | NEW HS-AC-CAND-114 | 같은 대상 동시 출력 | 충돌 차단 | 두 작업 동시 덮어쓰기 금지 | 다른 대상 정책 보류 | HS-TV-59 |

## Counts
Prior 156/270; additional existing AC link candidates 19; new AC candidates 95; existing AC reference coverage 175/270; candidate-inclusive 270/270. No approval or execution implied. Original 156 requirements have shared AC negative fixtures, not necessarily independent per-requirement tests.

## Shared responsibility / duplicate review
- HS-11-17 / HS-03-48 / HS-03-14: selection-to-runtime integration; distinct input and output assertions, shared fixture.
- HS-12-14 / HS-13-05 / HS-16-04: shared reference validator; individual discovery, integrity, reuse assertions retained.
- HS-13-04 / HS-15-02 / HS-07-05: shared path/hash comparison; distinct compatibility, FX and merge projections.
- HS-15-09 / HS-18-05: same persisted FX priority; one roundtrip fixture, separate caller assertions.
- HS-07-03 / HS-16-05 / HS-20-02: planned path, collision check and approval are distinct.
- HS-20-01/02/11/12 reuse Workspace/Export contracts, no second writer.
No approved IDs deleted or merged. Technical gates referenced separately: HS-TV-10, HS-TV-15, HS-TV-56, HS-TV-23, HS-TV-24, HS-TV-53, HS-TV-12, HS-TV-52, HS-TV-16, HS-TV-48, HS-TV-20, HS-TV-19, HS-TV-26, HS-TV-22, HS-TV-27, HS-TV-29, HS-TV-30, HS-TV-43, HS-TV-35, HS-TV-37, HS-TV-41, HS-TV-40, HS-TV-39, HS-TV-38, HS-TV-44, HS-TV-36, HS-TV-46, HS-TV-49, HS-TV-47, HS-TV-45, HS-TV-58, HS-TV-50, HS-TV-55, HS-TV-51, HS-TV-42, HS-TV-54, HS-TV-57, HS-TV-59. Source classification wording HS-12-27 vs UNKNOWN requires clarification. All game rules and technical tests pending. Other hero submenus and original 156 independent fixtures remain pending.
