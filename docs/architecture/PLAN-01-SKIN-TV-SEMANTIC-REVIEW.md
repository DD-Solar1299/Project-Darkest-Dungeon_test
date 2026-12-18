# PLAN-01 스킨 270개 TV 의미 적용 검토

2026-12-04. 270개 원문 조건·AC의 의미와 HS-TV-10~61 정의를 대조해 직접 적용 게이트를 좁혔다. 이전 절 단위 참조는 이력으로 유지한다. 아래 직접 링크도 실제 기술 실증 완료를 뜻하지 않는다. 모든 실행 NOT_RUN. TV01~09는 개별 원문 정의가 없어 순번 배정을 하지 않는다.

직접 게임/구조 게이트가 없는 UI 행은 기존 파싱·분류 결과를 입력 fixture로 받아 화면·선택·오류 상태를 수락 검사한다. 정적 이미지에는 PNG 존재/디코딩/출처 바인딩 실패를 별도 확인하며 Spine·IK 게이트를 일괄 적용하지 않는다.

| 요구사항 | 원문 의미 | 직접 TV | 적용 이유 및 수락 연결 |
|---|---|---|---|
| HS-01-01 | 영웅 선택 / 기본·모드 영웅 선택 | HS-TV-29, HS-TV-56 | 데이터 소스 간 영웅 식별 및 배정 순서; 원본 변경 탐지 및 복원; HS-AC-02 |
| HS-01-02 | 전체 탐색 / 등록된 데이터 소스에서 스킨 탐색 | HS-TV-29, HS-TV-56 | 데이터 소스 간 영웅 식별 및 배정 순서; 원본 변경 탐지 및 복원; HS-AC-01, HS-AC-09 |
| HS-01-03 | 개별 탐색 / 특정 데이터 소스 또는 모드 탐색 | HS-TV-29, HS-TV-56 | 데이터 소스 간 영웅 식별 및 배정 순서; 원본 변경 탐지 및 복원; HS-AC-01 |
| HS-01-04 | 스킨 식별 / 영웅 ID, 스킨 폴더, 원본 팔레트 식별 | HS-TV-29, HS-TV-56 | 데이터 소스 간 영웅 식별 및 배정 순서; 원본 변경 탐지 및 복원; HS-AC-02 |
| HS-01-06 | 출처 식별 / 원본 모드 및 파일 경로 확인 | HS-TV-29, HS-TV-56 | 데이터 소스 간 영웅 식별 및 배정 순서; 원본 변경 탐지 및 복원; HS-AC-01 |
| HS-01-09 | 탐색 상태 / 진행 상태, 발견 수, 오류 표시 | HS-TV-29, HS-TV-56 | 데이터 소스 간 영웅 식별 및 배정 순서; 원본 변경 탐지 및 복원; HS-AC-09 |
| HS-01-10 | 중복 후보 / 동일 팔레트라도 출처별 개별 후보 유지 | HS-TV-29, HS-TV-56 | 데이터 소스 간 영웅 식별 및 배정 순서; 원본 변경 탐지 및 복원; HS-AC-03 |
| HS-11-01 | 검색 / 영웅명, 영웅 ID, 스킨명, 모드명, Workshop ID, 폴더명 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-04 |
| HS-11-02 | 정렬 / 이름, 영웅, 출처, 원본 슬롯, 호환성 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-05 |
| HS-11-03 | 영웅 필터 / 전체·특정 영웅 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-04 |
| HS-11-04 | 출처 필터 / 데이터 소스 및 모드 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-04 |
| HS-11-05 | 호환성 필터 / 호환성 분류별 조회 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-04 |
| HS-11-06 | 선택 필터 / 전체·선택·미선택 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-04 |
| HS-11-07 | 오류 필터 / 정상·경고·오류·미확인 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-04 |
| HS-11-14 | 선택 유지 / 검색·필터·정렬 변경 시 선택 상태 유지 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-05 |
| HS-11-15 | 상세 정보 / 선택한 스킨의 정보 및 리소스 확인 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-06 |
| HS-17-04 | 대상 영웅 식별 / 스킨의 대상 영웅 확인 | HS-TV-29 | 데이터 소스 간 영웅 식별 및 배정 순서; HS-AC-08 |
| HS-17-05 | 수동 지정 / 자동 식별 실패 시 대상 영웅 지정 | HS-TV-29 | 데이터 소스 간 영웅 식별 및 배정 순서; HS-AC-08 |
| HS-17-06 | 유효성 검사 / 파일 구조 및 필수 리소스 검사 | HS-TV-38, HS-TV-44 | Atlas Region 범위; modfiles.txt 범위; HS-AC-07, HS-AC-08 |
| HS-17-07 | Workspace 복사 / 검증된 외부 리소스 복사 | HS-TV-52, HS-TV-53 | Workspace staging 및 실패 처리; symlink·junction·경로 경계 테스트; HS-AC-07 |
| HS-17-08 | 목록 반영 / 가져온 스킨을 후보 목록에 추가 | HS-TV-55 | 구성 스키마·revision·이관; HS-AC-07 |
| HS-17-09 | 실패 처리 / 오류 원인 표시 및 불완전한 가져오기 방지 | HS-TV-52 | Workspace staging 및 실패 처리; HS-AC-08 |
| HS-03-01 | Portrait / 선택한 스킨의 실제 초상화 표시 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-11 |
| HS-03-02 | 기본 이미지 / 실제 스킨의 기본 이미지 표시 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-11 |
| HS-03-05 | 스킨 변경 / 선택한 스킨에 맞춰 이미지 갱신 | HS-TV-12 | 공통 RuntimeAdapter 연동; HS-AC-19 |
| HS-03-07 | Spine 로드 / Spine 2.1.25 / 2.1.27 지원 목표 | HS-TV-10, HS-TV-12 | Spine 2.1.25 / 2.1.27 파싱 정확성; 공통 RuntimeAdapter 연동; HS-AC-12, HS-AC-22 |
| HS-03-08 | 리소스 연결 / Skeleton·Atlas·Texture 연결 | HS-TV-10, HS-TV-38 | Spine 2.1.25 / 2.1.27 파싱 정확성; Atlas Region 범위; HS-AC-12, HS-AC-20 |
| HS-03-09 | 공용 리소스 / Shared Animation과 스킨별 Texture 연결 | HS-TV-13 | Shared Animation 및 PNG 전용 스킨 연결; HS-AC-13 |
| HS-03-10 | 커스텀 Spine / 스킨이 제공하는 별도 Spine 리소스 조회 및 재생 | HS-TV-14 | 커스텀 Spine 재생; HS-AC-12 |
| HS-03-11 | PNG 전용 스킨 / 연결 가능한 공용 Spine을 사용하여 재생 | HS-TV-13, HS-TV-40 | Shared Animation 및 PNG 전용 스킨 연결; PNG 전용 스킨 호환; HS-AC-13 |
| HS-03-12 | Animation 목록 / 실제 리소스에 존재하는 애니메이션 표시 | HS-TV-10 | Spine 2.1.25 / 2.1.27 파싱 정확성; HS-AC-14 |
| HS-03-13 | Animation 선택 / 선택한 애니메이션 재생 | HS-TV-12 | 공통 RuntimeAdapter 연동; HS-AC-14 |
| HS-03-14 | 스킨 전환 / 변경된 스킨 리소스로 재생 화면 갱신 | HS-TV-12 | 공통 RuntimeAdapter 연동; HS-AC-19 |
| HS-03-15 | 버전 확인 / Spine 버전 및 지원 여부 표시 | HS-TV-10 | Spine 2.1.25 / 2.1.27 파싱 정확성; HS-AC-20 |
| HS-03-17 | Skill 선택 / 영웅의 실제 스킬 목록 표시 | HS-TV-15 | Action·Skill·Animation 연결 규칙; HS-AC-15 |
| HS-03-18 | 스킬 모션 / 선택한 스킬에 연결된 애니메이션 재생 | HS-TV-15 | Action·Skill·Animation 연결 규칙; HS-AC-15 |
| HS-03-19 | FX 재생 / 스킬에 연결된 FX 재생 | HS-TV-16 | FX 위치·타이밍·지속형 FX 재생; HS-AC-15 |
| HS-03-23 | FX 연결 정보 / FX 출처, 연결 대상, 누락 정보 표시 | HS-TV-16, HS-TV-48 | FX 위치·타이밍·지속형 FX 재생; FX 제공자 및 게임 적용 순서; HS-AC-20 |
| HS-03-26 | Play / 애니메이션 재생 | HS-TV-12 | 공통 RuntimeAdapter 연동; HS-AC-16 |
| HS-03-27 | Pause / 현재 위치에서 일시 정지 | HS-TV-12 | 공통 RuntimeAdapter 연동; HS-AC-16 |
| HS-03-28 | Stop / 재생 정지 및 시작 위치 복귀 | HS-TV-12 | 공통 RuntimeAdapter 연동; HS-AC-16 |
| HS-03-29 | Reset / 재생 상태 초기화 | HS-TV-12 | 공통 RuntimeAdapter 연동; HS-AC-16 |
| HS-03-30 | Loop / 반복 재생 설정 | HS-TV-12 | 공통 RuntimeAdapter 연동; HS-AC-16 |
| HS-03-31 | Speed / 재생 속도 조절 | HS-TV-12 | 공통 RuntimeAdapter 연동; HS-AC-16 |
| HS-03-32 | Seek / 타임라인을 통한 재생 위치 이동 | HS-TV-17 | Seek·Step 및 FX 시간 동기화; HS-AC-16 |
| HS-03-33 | Step / 이전·다음 시간 단위 이동 | HS-TV-17 | Seek·Step 및 FX 시간 동기화; HS-AC-16 |
| HS-03-34 | Time / 현재 재생 시간 및 전체 길이 표시 | HS-TV-12 | 공통 RuntimeAdapter 연동; HS-AC-16 |
| HS-03-35 | Zoom / 확대·축소 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-17 |
| HS-03-36 | Pan / 미리보기 화면 이동 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-17 |
| HS-03-38 | Flip / 좌우 반전 | HS-TV-12 | 공통 RuntimeAdapter 연동; HS-AC-17 |
| HS-03-39 | Bone / 실제 Runtime Bone 표시·숨김 | HS-TV-18 | Bone·Mesh·IK 렌더링 정확성; HS-AC-18 |
| HS-03-45 | Planned Preview / 팔레트·FX 구성에 따라 결정된 예정 리소스 미리보기 | HS-TV-19 | 작업 구성의 미리보기 재현 정확성; HS-AC-21 |
| HS-03-46 | Preview Source / 현재 재생 중인 리소스 출처 표시 | HS-TV-19 | 작업 구성의 미리보기 재현 정확성; HS-AC-21 |
| HS-03-47 | Preview State / 원본·작업 구성 미리보기 구분 | HS-TV-19 | 작업 구성의 미리보기 재현 정확성; HS-AC-21 |
| HS-03-49 | Read Only / 미리보기 과정에서 원본 수정 금지 | HS-TV-56 | 원본 변경 탐지 및 복원; HS-AC-10, HS-AC-23, HS-AC-58 |
| HS-06-01 | 영웅별 배열 / 영웅별 독립적인 팔레트 구성 관리 | HS-TV-22, HS-TV-23, HS-TV-24 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기본 영웅별 기본 팔레트 구성; 모드 영웅별 팔레트 지원 범위; HS-AC-24 |
| HS-06-06 | 슬롯 교환 / 두 스킨의 배정 슬롯 교환 | HS-TV-22, HS-TV-26 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 스킨 폴더 Prefix 및 슬롯 변경 규칙; HS-AC-31 |
| HS-06-08 | 보호 슬롯 / 기본 및 보호 대상 팔레트 구분 | HS-TV-25 | A\~D 보호 정책의 적용 조건; HS-AC-26 |
| HS-08-01 | 슬롯 정책 / 영웅별 사용 가능 슬롯 정책 적용 | HS-TV-22 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; HS-AC-37 |
| HS-08-02 | 자동 배정 / 선택된 스킨을 빈 슬롯에 자동 배정 | HS-TV-22, HS-TV-30 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 배정값 및 잠금 복원 방식; HS-AC-25 |
| HS-08-03 | 선택 우선 / 선택된 스킨에 슬롯 우선 배정 | HS-TV-22, HS-TV-30 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 배정값 및 잠금 복원 방식; HS-AC-29 |
| HS-08-04 | 잠금 우선 / 잠긴 슬롯을 먼저 확보 | HS-TV-22, HS-TV-30 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 배정값 및 잠금 복원 방식; HS-AC-27, HS-AC-33 |
| HS-08-05 | 기존 배정 유지 / 유효한 이전 배정값 우선 유지 | HS-TV-22, HS-TV-30 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 배정값 및 잠금 복원 방식; HS-AC-28 |
| HS-08-06 | 빈 슬롯 탐색 / 사용 가능한 슬롯 식별 | HS-TV-22, HS-TV-30 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 배정값 및 잠금 복원 방식; HS-AC-25 |
| HS-08-08 | 미선택 스킨 / 잔여 슬롯에 임시 배정 표시 | HS-TV-22, HS-TV-30 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 배정값 및 잠금 복원 방식; HS-AC-29 |
| HS-08-10 | 영웅별 독립 배정 / 다른 영웅의 슬롯 사용량과 분리 | HS-TV-29 | 데이터 소스 간 영웅 식별 및 배정 순서; HS-AC-24 |
| HS-08-11 | 슬롯 부족 / 배정 불가능한 스킨 및 부족 수 표시 | HS-TV-22, HS-TV-30 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 배정값 및 잠금 복원 방식; HS-AC-34 |
| HS-09-01 | 수동 배정 / 사용자가 특정 슬롯 직접 지정 | HS-TV-30 | 기존 배정값 및 잠금 복원 방식; HS-AC-30 |
| HS-09-02 | 슬롯 선택 목록 / 사용 가능·사용 중·보호 슬롯 구분 | HS-TV-22, HS-TV-25 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; A\~D 보호 정책의 적용 조건; HS-AC-30 |
| HS-09-05 | 자동 배정 보호 / 자동 배정 시 잠긴 값 유지 | HS-TV-30 | 기존 배정값 및 잠금 복원 방식; HS-AC-27, HS-AC-33 |
| HS-09-11 | 배정 상태 보존 / Workspace 저장·복원 기능 연동 | HS-TV-55 | 구성 스키마·revision·이관; HS-AC-36 |
| HS-10-01 | 중복 검사 / 동일 영웅의 배정 슬롯 중복 검사 | HS-TV-22, HS-TV-28 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 활성 모드와 슬롯 충돌 판정; HS-AC-32, HS-AC-33 |
| HS-10-02 | 보호 슬롯 검사 / 보호 슬롯과의 충돌 검사 | HS-TV-22, HS-TV-28 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 활성 모드와 슬롯 충돌 판정; HS-AC-26 |
| HS-10-04 | 충돌 대상 / 충돌 스킨, 출처 및 슬롯 표시 | HS-TV-22, HS-TV-28 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 활성 모드와 슬롯 충돌 판정; HS-AC-32 |
| HS-10-07 | 미배정 현황 / 선택됐지만 배정되지 않은 스킨 표시 | HS-TV-22, HS-TV-28 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 활성 모드와 슬롯 충돌 판정; HS-AC-34 |
| HS-10-08 | 충돌 해결 / 수동 재배정·교환·선택 해제 지원 | HS-TV-22, HS-TV-28 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 활성 모드와 슬롯 충돌 판정; HS-AC-31 |
| HS-10-10 | 출력 차단 / 미해결 충돌 및 미배정 상태에서 Export 차단 | HS-TV-22, HS-TV-28 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 활성 모드와 슬롯 충돌 판정; HS-AC-35 |
| HS-10-12 | 정책 미확인 / 슬롯 정책 검증 불가 시 정상 판정 금지 | HS-TV-22, HS-TV-28 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 활성 모드와 슬롯 충돌 판정; HS-AC-37 |
| HS-12-01 | Skeleton 식별 | HS-TV-37 | Skeleton 구조 비교; HS-AC-39 |
| HS-12-02 | Atlas 식별 | HS-TV-38 | Atlas Region 범위; HS-AC-39 |
| HS-12-03 | Texture 식별 | HS-TV-38 | Atlas Region 범위; HS-AC-39 |
| HS-12-10 | Attachment 검사 | HS-TV-38 | Atlas Region 범위; HS-AC-48 |
| HS-12-15 | 파싱 상태 구분 | HS-TV-10 | Spine 2.1.25 / 2.1.27 파싱 정확성; HS-AC-53 |
| HS-12-16 | Base Game·DLC 기준 식별 | HS-TV-33 | 기본·DLC 기준 선정; HS-AC-40 |
| HS-12-17 | 모드 영웅 기준 모드 식별 | HS-TV-34 | 모드 영웅 기준 선정; HS-AC-41 |
| HS-12-18 | 기준 출처 표시 | HS-TV-33, HS-TV-34 | 기본·DLC 기준 선정; 모드 영웅 기준 선정; HS-AC-40, HS-AC-41 |
| HS-12-20 | 동일 상대경로 SHA256 비교 | HS-TV-36 | 해시 차이와 구조 호환성; HS-AC-42 |
| HS-12-21 | 동일 파일 식별 | HS-TV-36 | 해시 차이와 구조 호환성; HS-AC-42 |
| HS-12-22 | 변경 파일 식별 | HS-TV-36 | 해시 차이와 구조 호환성; HS-AC-43 |
| HS-12-24 | 필수 누락 파일 식별 | HS-TV-38, HS-TV-44 | Atlas Region 범위; modfiles.txt 범위; HS-AC-47 |
| HS-12-25 | 비교 불가 표시 | HS-TV-46 | 분류·파서 재사용; HS-AC-53 |
| HS-12-26 | 경로·출처·해시·결과 표시 | HS-TV-36 | 해시 차이와 구조 호환성; HS-AC-43 |
| HS-12-29 | SAFE\_CUSTOM\_FX 공용 FX 변경 | HS-TV-48, HS-TV-49 | FX 제공자 및 게임 적용 순서; FX 세트 일관성 및 타이밍; HS-AC-45 |
| HS-12-31 | CUSTOM\_SPINE 공용 Skeleton 변경 | HS-TV-37, HS-TV-41 | Skeleton 구조 비교; 커스텀 Spine 슬롯 독립 적용; HS-AC-44 |
| HS-12-32 | UNKNOWN 정보 부족 | HS-TV-46 | 분류·파서 재사용; HS-AC-53 |
| HS-12-33 | 분류 우선순위 적용 | HS-TV-46 | 분류·파서 재사용; HS-AC-46 |
| HS-12-35 | 원본 변경 시 재분류 | HS-TV-56 | 원본 변경 탐지 및 복원; HS-AC-57 |
| HS-12-36 | 분류·재생·병합 독립 판정 | HS-TV-19, HS-TV-47 | 작업 구성의 미리보기 재현 정확성; 실제 병합 게임 테스트; HS-AC-49 |
| HS-13-01 | 공용 Skeleton 충돌 | HS-TV-37 | Skeleton 구조 비교; HS-AC-50 |
| HS-13-05 | Attachment-Region 연결 | HS-TV-38 | Atlas Region 범위; HS-AC-48 |
| HS-13-06 | Page-Texture 연결 | HS-TV-38 | Atlas Region 범위; HS-AC-47 |
| HS-13-10 | 외부 모드 의존성 | HS-TV-43 | 외부 모드 의존성; HS-AC-52 |
| HS-13-11 | 원본 슬롯명 참조 | HS-TV-42 | 팔레트 변경 내부 참조; HS-AC-51 |
| HS-13-12 | 재배정 경로 참조 | HS-TV-42, HS-TV-51 | 팔레트 변경 내부 참조; 병합 경로·참조 변경 규칙; HS-AC-51 |
| HS-13-14 | 충돌 경로·출처·근거 | HS-TV-50 | 동일 경로 우선순위 정책; HS-AC-50 |
| HS-13-15 | 변경 시 재검사 | HS-TV-56 | 원본 변경 탐지 및 복원; HS-AC-57 |
| HS-13-18 | 수동 제외 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-54 |
| HS-13-19 | 슬롯 파일 강제 포함 요청 | HS-TV-45 | 강제 포함 게임 호환; HS-AC-55 |
| HS-13-20 | 공용 Spine 덮어쓰기 금지 | HS-TV-45 | 강제 포함 게임 호환; HS-AC-55 |
| HS-13-21 | 위험 확인 | HS-TV-45 | 강제 포함 게임 호환; HS-AC-55 |
| HS-13-22 | 필수 참조·경로 오류 우회 금지 | HS-TV-38, HS-TV-53 | Atlas Region 범위; symlink·junction·경로 경계 테스트; HS-AC-56 |
| HS-13-24 | 미해결 필수 오류 Export 차단 | HS-TV-47 | 실제 병합 게임 테스트; HS-AC-35 |
| HS-14-01 | 영웅별 FX 제공자 탐색 | HS-TV-48, HS-TV-49 | FX 제공자 및 게임 적용 순서; FX 세트 일관성 및 타이밍; HS-AC-59 |
| HS-14-02 | 실제 적용 파일 및 출처 표시 | HS-TV-48, HS-TV-49 | FX 제공자 및 게임 적용 순서; FX 세트 일관성 및 타이밍; HS-AC-59 |
| HS-14-05 | 공용 Runtime 미리보기 | HS-TV-12 | 공통 RuntimeAdapter 연동; HS-AC-22 |
| HS-14-06 | 제공자 활성화·비활성화 | HS-TV-48, HS-TV-49 | FX 제공자 및 게임 적용 순서; FX 세트 일관성 및 타이밍; HS-AC-59 |
| HS-15-03 | 제공자 우선순위 수동 변경 | HS-TV-48, HS-TV-49, HS-TV-50 | FX 제공자 및 게임 적용 순서; FX 세트 일관성 및 타이밍; 동일 경로 우선순위 정책; HS-AC-60 |
| HS-15-04 | 최종 승자 및 제외 파일 표시 | HS-TV-48, HS-TV-49, HS-TV-50 | FX 제공자 및 게임 적용 순서; FX 세트 일관성 및 타이밍; 동일 경로 우선순위 정책; HS-AC-60 |
| HS-15-05 | 동순위 충돌 해결 요청 | HS-TV-48, HS-TV-49, HS-TV-50 | FX 제공자 및 게임 적용 순서; FX 세트 일관성 및 타이밍; 동일 경로 우선순위 정책; HS-AC-61 |
| HS-15-06 | Skeleton·Atlas·Texture 세트 참조 일관성 검사 | HS-TV-48, HS-TV-49, HS-TV-50 | FX 제공자 및 게임 적용 순서; FX 세트 일관성 및 타이밍; 동일 경로 우선순위 정책; HS-AC-62 |
| HS-15-07 | 선택 변경 시 재계산 | HS-TV-48, HS-TV-49, HS-TV-50 | FX 제공자 및 게임 적용 순서; FX 세트 일관성 및 타이밍; 동일 경로 우선순위 정책; HS-AC-60 |
| HS-15-10 | 미해결 필수 충돌 출력 차단 | HS-TV-48, HS-TV-49, HS-TV-50 | FX 제공자 및 게임 적용 순서; FX 세트 일관성 및 타이밍; 동일 경로 우선순위 정책; HS-AC-61 |
| HS-07-01 | 동일 영웅 선택 스킨 병합 계획 생성 | HS-TV-51 | 병합 경로·참조 변경 규칙; HS-AC-63 |
| HS-07-06 | 다른 내용 동일 경로 충돌 차단 | HS-TV-50, HS-TV-51 | 동일 경로 우선순위 정책; 병합 경로·참조 변경 규칙; HS-AC-64 |
| HS-07-09 | 검증된 계획만 Workspace에 복사 | HS-TV-52 | Workspace staging 및 실패 처리; HS-AC-63 |
| HS-07-10 | 실패 시 부분 결과 폐기 또는 격리 | HS-TV-52 | Workspace staging 및 실패 처리; HS-AC-65 |
| HS-07-11 | 원본 불변 | HS-TV-56 | 원본 변경 탐지 및 복원; HS-AC-10, HS-AC-38, HS-AC-58 |
| HS-16-01 | 필수 파일 존재 검사 | HS-TV-38 | Atlas Region 범위; HS-AC-47 |
| HS-16-03 | SHA256 변경 검사 | HS-TV-56 | 원본 변경 탐지 및 복원; HS-AC-67 |
| HS-16-05 | 목적 경로 충돌 검사 | HS-TV-54 | Windows 파일명 충돌; HS-AC-64 |
| HS-16-06 | 절대 경로 및 경로 탈출 차단 | HS-TV-53 | symlink·junction·경로 경계 테스트; HS-AC-66 |
| HS-16-07 | symlink·junction 등 우회 경로 차단 | HS-TV-53 | symlink·junction·경로 경계 테스트; HS-AC-66 |
| HS-16-09 | 허용 Workspace 경계 확인 | HS-TV-53 | symlink·junction·경로 경계 테스트; HS-AC-66 |
| HS-16-10 | 원본 변경 시 검증 무효화 | HS-TV-56 | 원본 변경 탐지 및 복원; HS-AC-67 |
| HS-16-11 | 출력 직전 재검사 | HS-TV-56 | 원본 변경 탐지 및 복원; HS-AC-73 |
| HS-16-13 | 강제 포함으로 안전 검사 우회 금지 | HS-TV-53, HS-TV-54 | symlink·junction·경로 경계 테스트; Windows 파일명 충돌; HS-AC-56 |
| HS-18-04 | 선택·배정·잠금·수동 제외 저장 | HS-TV-55 | 구성 스키마·revision·이관; HS-AC-36, HS-AC-68 |
| HS-18-05 | FX 제공자 및 우선순위 저장 | HS-TV-55 | 구성 스키마·revision·이관; HS-AC-68 |
| HS-18-09 | 누락·변경된 원본 표시 | HS-TV-56 | 원본 변경 탐지 및 복원; HS-AC-69 |
| HS-18-10 | 복원 후 재검사 | HS-TV-56 | 원본 변경 탐지 및 복원; HS-AC-69 |
| HS-18-12 | 저장 실패 시 이전 정상 구성 보호 | HS-TV-55, HS-TV-59 | 구성 스키마·revision·이관; 백업·교체·복구 원자성 및 장애 테스트; HS-AC-70 |
| HS-19-01 | 팩 이름 입력 및 검증 | HS-TV-57, HS-TV-58 | project.xml·modfiles.txt 필수 필드; manifest·로그 형식; HS-AC-71 |
| HS-19-02 | 영웅별 포함 스킨 요약 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-71 |
| HS-19-03 | 최종 팔레트·FX·공용 리소스 목록 | HS-TV-51 | 병합 경로·참조 변경 규칙; HS-AC-71 |
| HS-19-04 | 필요 모드 의존성 표시 | HS-TV-43 | 외부 모드 의존성; HS-AC-71 |
| HS-19-08 | manifest 및 작업 로그 생성 | HS-TV-57, HS-TV-58 | project.xml·modfiles.txt 필수 필드; manifest·로그 형식; HS-AC-77 |
| HS-19-09 | Workspace staging 생성 | HS-TV-52 | Workspace staging 및 실패 처리; HS-AC-72 |
| HS-19-10 | 미해결 오류 시 제작 차단 | HS-TV-52 | Workspace staging 및 실패 처리; HS-AC-72 |
| HS-20-03 | 원본 및 기존 모드 직접 수정 금지 | HS-TV-56 | 원본 변경 탐지 및 복원; HS-AC-10 |
| HS-20-04 | 기존 생성 팩 교체 전 확인 | HS-TV-59 | 백업·교체·복구 원자성 및 장애 테스트; HS-AC-74 |
| HS-20-05 | 교체 전 백업 생성 및 검증 | HS-TV-59 | 백업·교체·복구 원자성 및 장애 테스트; HS-AC-74 |
| HS-20-06 | 임시 출력 검증 후 반영 | HS-TV-59 | 백업·교체·복구 원자성 및 장애 테스트; HS-AC-73, HS-AC-75 |
| HS-20-07 | 실패 시 이전 정상 출력 복원 | HS-TV-59 | 백업·교체·복구 원자성 및 장애 테스트; HS-AC-75 |
| HS-20-08 | 복구 실패 시 백업 보존 및 경로 표시 | HS-TV-59 | 백업·교체·복구 원자성 및 장애 테스트; HS-AC-76 |
| HS-20-09 | 출력 결과·파일 수·오류 로그 표시 | HS-TV-58 | manifest·로그 형식; HS-AC-77 |
| HS-20-10 | 실제 게임 인식 검증 상태 별도 기록 | HS-TV-60 | 실제 게임 Custom Mod 인식; HS-AC-77 |
| HS-01-05 | 리소스 식별 / 스킨 관련 이미지·Spine·FX 파일 연결 | HS-TV-10, HS-TV-15 | Spine 2.1.25 / 2.1.27 파싱 정확성; Action·Skill·Animation 연결 규칙; NEW HS-AC-CAND-001 |
| HS-01-07 | 목록 갱신 / 재탐색을 통한 변경사항 반영 | HS-TV-56 | 원본 변경 탐지 및 복원; NEW HS-AC-CAND-002 |
| HS-01-08 | 기본 스킨 / 영웅 뷰어와 동일한 기본 스킨 규칙 적용 | HS-TV-23, HS-TV-24 | 기본 영웅별 기본 팔레트 구성; 모드 영웅별 팔레트 지원 범위; NEW HS-AC-CAND-003 |
| HS-11-08 | 조건 초기화 / 검색·필터 초기화 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-004 |
| HS-11-09 | 결과 수 / 전체·검색 결과·선택 수 표시 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-005 |
| HS-11-10 | 개별 선택 / 스킨 병합 대상 포함·제외 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-006 |
| HS-11-11 | 다중 선택 / 복수 스킨 선택 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-007 |
| HS-11-12 | 일괄 선택 / 현재 검색·필터 결과 전체 선택 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-008 |
| HS-11-13 | 선택 해제 / 개별·일괄 선택 해제 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-009 |
| HS-11-16 | 경로 열기 / 원본 스킨 폴더 위치 확인 | HS-TV-53 | symlink·junction·경로 경계 테스트; NEW HS-AC-CAND-010 |
| HS-11-17 | 미리보기 연동 / 선택한 스킨을 공통 Runtime에 전달 | HS-TV-12 | 공통 RuntimeAdapter 연동; HS-AC-22 |
| HS-17-01 | 파일 가져오기 / 외부 스킨 관련 파일 선택 | HS-TV-52, HS-TV-53 | Workspace staging 및 실패 처리; symlink·junction·경로 경계 테스트; HS-AC-07, HS-AC-08 |
| HS-17-02 | 폴더 가져오기 / 외부 스킨 폴더 선택 | HS-TV-52, HS-TV-53 | Workspace staging 및 실패 처리; symlink·junction·경로 경계 테스트; HS-AC-07, HS-AC-08 |
| HS-17-03 | Drag & Drop / 파일·폴더 드래그 앤 드롭 | HS-TV-52, HS-TV-53 | Workspace staging 및 실패 처리; symlink·junction·경로 경계 테스트; NEW HS-AC-CAND-014 |
| HS-03-03 | 이미지 선택 / 스킨에 존재하는 이미지 목록 및 개별 조회 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-015 |
| HS-03-04 | 원본 Texture / 원본 PNG 및 Atlas 이미지 확인 | HS-TV-38 | Atlas Region 범위; NEW HS-AC-CAND-016 |
| HS-03-06 | 리소스 정보 / 이미지 출처, 파일명, 경로 확인 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-017 |
| HS-03-16 | Action 선택 / 실제 존재하는 Action 목록 표시 | HS-TV-15 | Action·Skill·Animation 연결 규칙; NEW HS-AC-CAND-018 |
| HS-03-20 | FX 개별 조회 / 실제 FX 애니메이션 선택 및 재생 | HS-TV-16 | FX 위치·타이밍·지속형 FX 재생; NEW HS-AC-CAND-019 |
| HS-03-21 | FX 표시 전환 / FX 표시·숨김 | HS-TV-16 | FX 위치·타이밍·지속형 FX 재생; NEW HS-AC-CAND-020 |
| HS-03-22 | 커스텀 FX / 스킨 모드가 제공하는 FX 미리보기 | HS-TV-16, HS-TV-48 | FX 위치·타이밍·지속형 FX 재생; FX 제공자 및 게임 적용 순서; NEW HS-AC-CAND-021 |
| HS-03-24 | 자세 전환 / 실제 데이터에 정의된 자세 및 변신 동작 반영 | HS-TV-15 | Action·Skill·Animation 연결 규칙; NEW HS-AC-CAND-022 |
| HS-03-25 | 지속 FX / 실제 리소스에 존재하는 지속형 FX 표시 | HS-TV-16 | FX 위치·타이밍·지속형 FX 재생; NEW HS-AC-CAND-023 |
| HS-03-37 | Focus / Fit / 영웅 중심으로 화면 맞춤 | HS-TV-20 | Runtime 메모리·성능 및 배포 환경; NEW HS-AC-CAND-024 |
| HS-03-40 | Background / 미리보기 배경 변경 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-025 |
| HS-03-41 | View Reset / 확대·이동 등 화면 상태 초기화 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-026 |
| HS-03-42 | Mouse Control / 마우스를 통한 화면 조작 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; HS-AC-17 |
| HS-03-43 | Keyboard Control / 키보드 조작 및 Focus 이동 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-028 |
| HS-03-44 | Candidate Preview / 원본 스킨 후보의 리소스 미리보기 | HS-TV-19 | 작업 구성의 미리보기 재현 정확성; HS-AC-11, HS-AC-12 |
| HS-03-48 | Selection Link / 스킨 탐색 및 선택 기능과 연동 | HS-TV-12 | 공통 RuntimeAdapter 연동; HS-AC-19 |
| HS-06-02 | 원본 슬롯 / 스킨의 실제 원본 팔레트 표시 | HS-TV-22, HS-TV-26 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 스킨 폴더 Prefix 및 슬롯 변경 규칙; NEW HS-AC-CAND-031 |
| HS-06-03 | 배정 슬롯 / 작업 구성에서 사용할 팔레트 표시 | HS-TV-22, HS-TV-26 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 스킨 폴더 Prefix 및 슬롯 변경 규칙; HS-AC-30 |
| HS-06-04 | 팔레트 이미지 / 슬롯별 스킨 Portrait 표시 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-033 |
| HS-06-05 | 배열 변경 / 스킨의 배정 슬롯 및 순서 변경 | HS-TV-27 | 게임의 실제 팔레트 표시 순서; HS-AC-30, HS-AC-31 |
| HS-06-07 | 기본 팔레트 / 실제 영웅의 기본 팔레트 식별 | HS-TV-23, HS-TV-24 | 기본 영웅별 기본 팔레트 구성; 모드 영웅별 팔레트 지원 범위; NEW HS-AC-CAND-035 |
| HS-06-09 | 배열 미리보기 / 변경 예정 팔레트 구성 확인 | HS-TV-19 | 작업 구성의 미리보기 재현 정확성; HS-AC-21 |
| HS-06-10 | 변경 정보 / 원본 슬롯과 배정 슬롯의 변경 내역 표시 | HS-TV-22, HS-TV-26 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 스킨 폴더 Prefix 및 슬롯 변경 규칙; NEW HS-AC-CAND-037 |
| HS-08-07 | 일관된 배정 / 동일 입력과 정책에서 동일한 결과 제공 | HS-TV-29 | 데이터 소스 간 영웅 식별 및 배정 순서; NEW HS-AC-CAND-038 |
| HS-08-09 | 배정 갱신 / 선택·해제 및 슬롯 변경 시 배정 상태 갱신 | HS-TV-22, HS-TV-30 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 배정값 및 잠금 복원 방식; NEW HS-AC-CAND-039 |
| HS-08-12 | 자동 배정 결과 / 배정·유지·변경·미배정 결과 표시 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-040 |
| HS-09-03 | 슬롯 잠금 / 지정된 배정값 고정 | HS-TV-30 | 기존 배정값 및 잠금 복원 방식; HS-AC-27 |
| HS-09-04 | 잠금 해제 / 자동 배정 가능한 상태로 변경 | HS-TV-30 | 기존 배정값 및 잠금 복원 방식; NEW HS-AC-CAND-042 |
| HS-09-06 | 개별 초기화 / 특정 스킨의 배정 및 잠금 초기화 | HS-TV-30 | 기존 배정값 및 잠금 복원 방식; NEW HS-AC-CAND-043 |
| HS-09-07 | 일괄 초기화 / 현재 영웅의 배정 구성 초기화 | HS-TV-30 | 기존 배정값 및 잠금 복원 방식; NEW HS-AC-CAND-044 |
| HS-09-08 | 초기화 확인 / 잠금 포함 초기화 전 사용자 확인 | HS-TV-30 | 기존 배정값 및 잠금 복원 방식; NEW HS-AC-CAND-045 |
| HS-09-09 | 수동 변경 확인 / 기존 잠금 슬롯 변경 시 사용자 확인 | HS-TV-30 | 기존 배정값 및 잠금 복원 방식; NEW HS-AC-CAND-046 |
| HS-09-10 | 변경 취소 / 적용 전 수동 배정 변경 취소 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-047 |
| HS-10-03 | 범위 검사 / 허용되지 않은 슬롯 배정 검사 | HS-TV-22, HS-TV-28 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 활성 모드와 슬롯 충돌 판정; NEW HS-AC-CAND-048 |
| HS-10-05 | 사용량 표시 / 사용 가능·사용 중·잔여 슬롯 수 | HS-TV-22, HS-TV-28 | 실제 게임의 팔레트 문자 및 최대 슬롯 범위; 기존 활성 모드와 슬롯 충돌 판정; NEW HS-AC-CAND-049 |
| HS-10-06 | 잠금 현황 / 잠긴 슬롯 수 및 대상 표시 | HS-TV-30 | 기존 배정값 및 잠금 복원 방식; NEW HS-AC-CAND-050 |
| HS-10-09 | 재검사 / 배정 변경 후 충돌 상태 갱신 | HS-TV-30 | 기존 배정값 및 잠금 복원 방식; NEW HS-AC-CAND-051 |
| HS-10-11 | 검사 범위 / 선택 스킨과 실제 적용 예정 구성 검사 | HS-TV-43 | 외부 모드 의존성; NEW HS-AC-CAND-052 |
| HS-12-04 | 공용 anim 식별 | HS-TV-35 | 게임 공용 Spine 우선순위; NEW HS-AC-CAND-053 |
| HS-12-05 | 슬롯 내부 리소스 식별 | HS-TV-26 | 스킨 폴더 Prefix 및 슬롯 변경 규칙; NEW HS-AC-CAND-054 |
| HS-12-06 | 커스텀 Skeleton 식별 | HS-TV-37, HS-TV-41 | Skeleton 구조 비교; 커스텀 Spine 슬롯 독립 적용; HS-AC-44 |
| HS-12-07 | PNG 전용 스킨 식별 | HS-TV-40 | PNG 전용 스킨 호환; HS-AC-13 |
| HS-12-08 | 버전 및 파서 지원 확인 | HS-TV-10 | Spine 2.1.25 / 2.1.27 파싱 정확성; HS-AC-53 |
| HS-12-09 | Bone·IK·Slot 검사 | HS-TV-37, HS-TV-39 | Skeleton 구조 비교; Mesh·IK 참조; NEW HS-AC-CAND-058 |
| HS-12-11 | Mesh·Weighted Mesh 검사 | HS-TV-39 | Mesh·IK 참조; NEW HS-AC-CAND-059 |
| HS-12-12 | Animation·Timeline·Event 검사 | HS-TV-37 | Skeleton 구조 비교; NEW HS-AC-CAND-060 |
| HS-12-13 | Atlas Page·Region 검사 | HS-TV-38 | Atlas Region 범위; NEW HS-AC-CAND-061 |
| HS-12-14 | 리소스 참조 연결 검사 | HS-TV-38 | Atlas Region 범위; HS-AC-48 |
| HS-12-19 | modfiles.txt 적용 파일 확인 | HS-TV-44 | modfiles.txt 범위; NEW HS-AC-CAND-063 |
| HS-12-23 | 신규 파일 식별 | HS-TV-36 | 해시 차이와 구조 호환성; NEW HS-AC-CAND-064 |
| HS-12-27 | 기존 4개 분류 활용 | HS-TV-46 | 분류·파서 재사용; NEW HS-AC-CAND-065 |
| HS-12-28 | SAFE 공용 변경 없음 | HS-TV-36 | 해시 차이와 구조 호환성; NEW HS-AC-CAND-066 |
| HS-12-30 | WARNING 추가 검사 필요 | HS-TV-46 | 분류·파서 재사용; NEW HS-AC-CAND-067 |
| HS-12-34 | 분류 사유 및 파일 표시 | HS-TV-36 | 해시 차이와 구조 호환성; HS-AC-43 |
| HS-13-02 | 공용 Atlas 충돌 | HS-TV-35, HS-TV-38 | 게임 공용 Spine 우선순위; Atlas Region 범위; NEW HS-AC-CAND-069 |
| HS-13-03 | 공용 Texture 충돌 | HS-TV-35, HS-TV-38 | 게임 공용 Spine 우선순위; Atlas Region 범위; NEW HS-AC-CAND-070 |
| HS-13-04 | 동일 경로·내용 식별 | HS-TV-36 | 해시 차이와 구조 호환성; HS-AC-42 |
| HS-13-07 | Region 이미지 범위 | HS-TV-38 | Atlas Region 범위; NEW HS-AC-CAND-072 |
| HS-13-08 | Animation 의존성 | HS-TV-37 | Skeleton 구조 비교; NEW HS-AC-CAND-073 |
| HS-13-09 | 공용 리소스 의존성 | HS-TV-35 | 게임 공용 Spine 우선순위; NEW HS-AC-CAND-074 |
| HS-13-13 | 전체 예정 구성 검사 | HS-TV-43, HS-TV-49 | 외부 모드 의존성; FX 세트 일관성 및 타이밍; NEW HS-AC-CAND-075 |
| HS-13-16 | 자동 병합 후보 식별 | HS-TV-47 | 실제 병합 게임 테스트; NEW HS-AC-CAND-076 |
| HS-13-17 | 미확인·충돌 자동 제외 | HS-TV-45, HS-TV-47 | 강제 포함 게임 호환; 실제 병합 게임 테스트; NEW HS-AC-CAND-077 |
| HS-13-23 | 허용·경고·차단·미확인 표시 | HS-TV-46 | 분류·파서 재사용; NEW HS-AC-CAND-078 |
| HS-13-25 | 검사 및 선택 기록 | HS-TV-58 | manifest·로그 형식; NEW HS-AC-CAND-079 |
| HS-14-03 | 기본·커스텀 FX 구분 | HS-TV-48, HS-TV-49 | FX 제공자 및 게임 적용 순서; FX 세트 일관성 및 타이밍; NEW HS-AC-CAND-080 |
| HS-14-04 | Skill·Action 연결 근거 표시 | HS-TV-15 | Action·Skill·Animation 연결 규칙; NEW HS-AC-CAND-081 |
| HS-14-07 | 선택 스킨과 FX 선택 독립 관리 | HS-TV-48, HS-TV-49 | FX 제공자 및 게임 적용 순서; FX 세트 일관성 및 타이밍; NEW HS-AC-CAND-082 |
| HS-14-08 | 필수 FX 의존성 표시 | HS-TV-48, HS-TV-49 | FX 제공자 및 게임 적용 순서; FX 세트 일관성 및 타이밍; NEW HS-AC-CAND-083 |
| HS-14-09 | 누락·미지원 상태 표시 | HS-TV-16 | FX 위치·타이밍·지속형 FX 재생; NEW HS-AC-CAND-084 |
| HS-15-01 | 동일 출력 상대경로 충돌 탐지 | HS-TV-48, HS-TV-49, HS-TV-50 | FX 제공자 및 게임 적용 순서; FX 세트 일관성 및 타이밍; 동일 경로 우선순위 정책; HS-AC-61 |
| HS-15-02 | 동일 내용 중복 식별 | HS-TV-36, HS-TV-50 | 해시 차이와 구조 호환성; 동일 경로 우선순위 정책; NEW HS-AC-CAND-086 |
| HS-15-08 | Planned Preview 연동 | HS-TV-19, HS-TV-49 | 작업 구성의 미리보기 재현 정확성; FX 세트 일관성 및 타이밍; HS-AC-21 |
| HS-15-09 | 우선순위 저장·복원 | HS-TV-55 | 구성 스키마·revision·이관; HS-AC-68 |
| HS-07-02 | 복수 영웅은 독립 계획으로 구성 | HS-TV-51 | 병합 경로·참조 변경 규칙; NEW HS-AC-CAND-089 |
| HS-07-03 | 배정 슬롯 기준 목적 경로 표시 | HS-TV-51 | 병합 경로·참조 변경 규칙; NEW HS-AC-CAND-090 |
| HS-07-04 | 공용 리소스 및 FX 적용 계획 표시 | HS-TV-51 | 병합 경로·참조 변경 규칙; NEW HS-AC-CAND-091 |
| HS-07-05 | 동일 파일 중복 제거 후보 식별 | HS-TV-51 | 병합 경로·참조 변경 규칙; NEW HS-AC-CAND-092 |
| HS-07-07 | 참조 변경 필요 파일 표시 | HS-TV-51 | 병합 경로·참조 변경 규칙; NEW HS-AC-CAND-093 |
| HS-07-08 | 자동 Skeleton 변환 제외 | HS-TV-51 | 병합 경로·참조 변경 규칙; NEW HS-AC-CAND-094 |
| HS-07-12 | 계획과 실제 결과 차이 표시 | HS-TV-52 | Workspace staging 및 실패 처리; NEW HS-AC-CAND-095 |
| HS-16-02 | 파일 읽기 가능 여부 | HS-TV-53 | symlink·junction·경로 경계 테스트; NEW HS-AC-CAND-096 |
| HS-16-04 | Skeleton·Atlas·Texture 참조 검사 공유 | HS-TV-38 | Atlas Region 범위; NEW HS-AC-CAND-097 |
| HS-16-08 | Windows 대소문자 및 예약명 충돌 검사 | HS-TV-54 | Windows 파일명 충돌; NEW HS-AC-CAND-098 |
| HS-16-12 | 오류·경고·미확인 근거 표시 | UI_OR_RESOURCE_ACCEPTANCE | 새 DD1 엔진 규칙 게이트 해당 없음. UI 상태/이미지 입력/표시 fixture로 개별 수락 검사; NEW HS-AC-CAND-099 |
| HS-18-01 | Workspace별 구성 저장 | HS-TV-55 | 구성 스키마·revision·이관; NEW HS-AC-CAND-100 |
| HS-18-02 | 팩 이름 및 구성 식별자 저장 | HS-TV-55 | 구성 스키마·revision·이관; NEW HS-AC-CAND-101 |
| HS-18-03 | 영웅·후보·출처 식별 정보 저장 | HS-TV-55 | 구성 스키마·revision·이관; NEW HS-AC-CAND-102 |
| HS-18-06 | 구성 형식 버전 기록 | HS-TV-55 | 구성 스키마·revision·이관; NEW HS-AC-CAND-103 |
| HS-18-07 | 저장되지 않은 변경 표시 | HS-TV-55 | 구성 스키마·revision·이관; NEW HS-AC-CAND-104 |
| HS-18-08 | 불러오기 전 변경 확인 | HS-TV-55 | 구성 스키마·revision·이관; NEW HS-AC-CAND-105 |
| HS-18-11 | 이전 형식 호환 여부 표시 | HS-TV-55 | 구성 스키마·revision·이관; NEW HS-AC-CAND-106 |
| HS-19-05 | 파일 작업 계획 확인 | HS-TV-51 | 병합 경로·참조 변경 규칙; NEW HS-AC-CAND-107 |
| HS-19-06 | 검증 결과 표시 | HS-TV-52 | Workspace staging 및 실패 처리; NEW HS-AC-CAND-108 |
| HS-19-07 | Custom Mod 메타데이터 생성 요구 | HS-TV-57, HS-TV-58 | project.xml·modfiles.txt 필수 필드; manifest·로그 형식; NEW HS-AC-CAND-109 |
| HS-19-11 | 기존 팩과 변경 내역 표시 | HS-TV-59 | 백업·교체·복구 원자성 및 장애 테스트; NEW HS-AC-CAND-110 |
| HS-20-01 | 공통 Export 호출 | HS-TV-59 | 백업·교체·복구 원자성 및 장애 테스트; NEW HS-AC-CAND-111 |
| HS-20-02 | 출력 경로 사용자 확인 | HS-TV-53 | symlink·junction·경로 경계 테스트; NEW HS-AC-CAND-112 |
| HS-20-11 | 백업 복구 요청 시 대상 및 덮어쓰기 확인 | HS-TV-59 | 백업·교체·복구 원자성 및 장애 테스트; NEW HS-AC-CAND-113 |
| HS-20-12 | 동시 출력 충돌 방지 | HS-TV-59 | 백업·교체·복구 원자성 및 장애 테스트; NEW HS-AC-CAND-114 |
