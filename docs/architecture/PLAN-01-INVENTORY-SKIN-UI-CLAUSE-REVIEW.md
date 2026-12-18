# Skin and UI current clause review
Exact current Notion table extraction, multi-theme candidate tags, not semantic equivalence. Source skin https://app.notion.com/p/42ac68f5db4c816b8767deef19534586; UI https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1.
{"total":542,"found":542,"groups":{"B-":9,"EL-":15,"G-":14,"H-":9,"HS-":270,"K-":37,"L-":27,"LG-":22,"P-":32,"Q-":52,"R-":9,"S-":12,"T-":11,"UI-HOME-":11,"UI-SB-":12}}
| ID | Evidence | Overlap themes | Current clauses |
|---|---|---|---|
| B-01 | DIRECT_TABLE | source, selection | Data Sources / 최초 실행 시 네 가지 데이터 출처 전체 선택. |
| B-02 | DIRECT_TABLE | write, selection, navigation | Data Sources / 마지막 적용 선택값 저장 및 재시작 시 복원. |
| B-03 | DIRECT_TABLE | source, selection | Data Sources / 전체 해제 허용. 빈 결과 및 출처 선택 안내 표시. |
| B-04 | DIRECT_TABLE | unclassified | Data Sources / 완료 버튼 클릭 시 일괄 적용. 취소 시 기존 적용값 유지. |
| B-05 | DIRECT_TABLE | validation, write | Workspace / 대표 상태 표시 우선순위: 오류 → 작업 진행 → 저장 필요 → 완료 → 대기. |
| B-06 | DIRECT_TABLE | validation | Error / 동일 오류 원인이 재검사 또는 관련 작업 성공으로 해소되었을 때 해결 처리. |
| B-07 | DIRECT_TABLE | validation | Error / 로그 삭제와 오류 해결 상태 분리. 로그 삭제만으로 미해결 오류 개수 감소하지 않음. |
| B-08 | DIRECT_TABLE | unclassified | Back / 최근 방문 기록 최대 100개, 초과 시 가장 오래된 기록 제거. |
| B-09 | DIRECT_TABLE | navigation | Back / 삭제된 데이터 상세 화면 대신 해당 목록 화면으로 이동. |
| EL-01 | DIRECT_TABLE | unclassified | 홈의 커뮤니티/모드/Patreon 그룹 및 사용자 정의 링크 지원 |
| EL-02 | DIRECT_TABLE | source | 링크 고유 ID, 표시 이름, URL, 그룹, 활성 여부, 표시 순서, 기본/사용자 출처 관리 |
| EL-03 | DIRECT_TABLE | unclassified | 추가/수정/삭제/활성화/비활성화 및 순서 변경 |
| EL-04 | DIRECT_TABLE | source | 기본 링크는 사용자 변경값 또는 숨김 상태로 관리, 배포 기본 리소스를 직접 수정하지 않음 |
| EL-05 | DIRECT_TABLE | source, language | 언어별 기본 표시 이름/URL은 UI 언어 리소스에서 제공 |
| EL-06 | DIRECT_TABLE | language | 사용자 재정의 > 현재 UI 언어 기본값 > 영어 기본값. 사용자 비활성/숨김은 최우선으로 유지하여 대체 링크가 다시 표시되지 않음 |
| EL-07 | DIRECT_TABLE | unclassified | 기본 URL은 사용자 제공 전까지 미등록, 유효 URL 없는 항목 홈에서 숨김 |
| EL-08 | DIRECT_TABLE | unclassified | 신규/변경 URL은 HTTP/HTTPS만 허용, 정상 URL 구조 검사. 파일/스크립트 등 다른 스킴 차단 |
| EL-09 | DIRECT_TABLE | unclassified | 사용자가 클릭할 때만 OS 기본 브라우저로 실행, 앱 실행 시 자동 접속하지 않음 |
| EL-10 | DIRECT_TABLE | unclassified | 링크 이름과 도메인/URL을 설정 및 Tooltip에서 확인 가능 |
| EL-11 | DIRECT_TABLE | selection | 연결 상태 확인은 선택적 수동 브라우저 열기로 수행, 네트워크 불통만으로 등록 차단하지 않음 |
| EL-12 | DIRECT_TABLE | validation | 브라우저 열기 실패 시 오류 안내, URL 복사 지원, 다른 기능 사용 유지 |
| EL-13 | DIRECT_TABLE | source, language | UI 언어 변경 및 언어 리소스 갱신에도 사용자 추가/변경/숨김/순서 유지 |
| EL-14 | DIRECT_TABLE | navigation | 개별 기본 링크 재정의 초기화 또는 전체 기본값 복원. 사용자 링크 삭제 여부 별도 확인 |
| EL-15 | DIRECT_TABLE | write, navigation | 적용 버튼으로 저장, 적용 전 취소 시 기존값 복원. 게임/모드 파일 변경 없음 |
| G-01 | DIRECT_TABLE | selection | 테마 / 밝은 테마 / 어두운 테마 / 시스템 선택 |
| G-02 | DIRECT_TABLE | unclassified | 기본 테마 / 어두운 테마 |
| G-03 | DIRECT_TABLE | write | 테마 적용 / 변경 즉시 화면 반영, 적용 버튼으로 영구 저장 |
| G-04 | DIRECT_TABLE | selection | 시작 화면 / 기본 홈, 설정에서 홈 / 마지막 화면 선택 |
| G-05 | DIRECT_TABLE | unclassified | 창 상태 / 마지막 창 크기 및 위치 유지, 기억 기본 활성화 |
| G-06 | DIRECT_TABLE | unclassified | 최대화 / 마지막 최대화 상태 유지, 기억 기본 활성화 |
| G-07 | DIRECT_TABLE | unclassified | 화면 변경 / 모니터 및 해상도 변경 시 화면 영역에 맞춰 자동 보정 |
| G-08 | DIRECT_TABLE | selection | UI 배율 / 80\~150%, 10% 단위 선택 |
| G-09 | DIRECT_TABLE | unclassified | 기본 배율 / 100% |
| G-10 | DIRECT_TABLE | runtime, selection | UI 애니메이션 / 메뉴 전환 애니메이션 활성화/비활성화 선택, 기본 활성화 |
| G-11 | DIRECT_TABLE | runtime, selection | 효과음 / 프로그램 효과음 활성화/비활성화 선택, 기본 비활성화. 게임 사운드 및 영상 재생 설정과 분리 |
| G-12 | DIRECT_TABLE | write | 설정 저장 / 적용 버튼 클릭 시 영구 저장 |
| G-13 | DIRECT_TABLE | navigation | 초기화 / 현재 설정 분류 또는 전체 설정 기본값 복원 |
| G-14 | DIRECT_TABLE | write, navigation | 설정 손상 / 정상 백업 복원, 불가능하면 기본값 적용 |
| H-01 | DIRECT_TABLE | source | 메인 이미지 / 사용자 제공 야영지 이미지, 영웅 캐릭터 제외. PNG/JPG/WebP 지원, 내부 이미지 리소스에서 교체 가능, 기본 정적 이미지. 누락·로드 실패 시 기본 배경, 실패 로그 기록. 실제 파일 제공 대기. |
| H-02 | DIRECT_TABLE | unclassified | 이미지 비율 / Contain 방식, 원본 비율 유지, 잘림·강제 변형 금지, 남는 공간은 배경색 처리. 최대 높이는 와이어프레임에서 결정. |
| H-03 | DIRECT_TABLE | source, validation | 게임 버전 / 등록 게임 경로와 실제 설치 파일 검증 기반 검출. 프로그램 버전 및 Steam Build ID와 구분. 실제 검출 파일·파싱 방식은 분석 후 확정. |
| H-04 | DIRECT_TABLE | source, validation | 모드 식별 / 출처와 고유 ID 기준 식별. Local Mods 내부 ID, Steam Workshop ID, User Custom Mod ID, Workspace Project ID 사용 방향. 동일 실제 경로 중복 등록은 1회 집계. 구체적 ID 구조 검증 필요. |
| H-05 | DIRECT_TABLE | write | 완료 집계 / 프로젝트별 최초 성공 Export 기준 1회 집계. 재Export 성공·실패로 완료 수 증가하지 않음. |
| H-06 | DIRECT_TABLE | unclassified | 완료 유지 / 결과물 삭제 및 후속 수정에도 완료 상태 유지. 프로젝트 자체 삭제 시 완료 집계 제외. 결과물 존재 여부 별도 관리. |
| H-07 | DIRECT_TABLE | validation | 외부 링크 / 사용자 제공 기본 URL 및 사용자 추가·수정·삭제, 활성화, 표시 순서 변경 지원. HTTP/HTTPS 검증, OS 기본 브라우저 실행, 미등록 URL 숨김. |
| H-08 | DIRECT_TABLE | language | 언어별 링크 / 프로그램 언어 파일에서 언어별 기본 링크 관리, 사용자 변경·추가 링크는 별도 사용자 설정에 보존. 사용자 설정 → 현재 언어 → 기본 영어 → 유효 링크 없으면 숨김. |
| H-09 | DIRECT_TABLE | source | 화면 배치 / 컴포넌트 및 정보 우선순위 정의, 실제 이미지·카드·경로 위치는 와이어프레임 단계에서 확정. |
| HS-01-01 | DIRECT_TABLE | selection | 영웅 선택 / 기본·모드 영웅 선택 |
| HS-01-02 | DIRECT_TABLE | source | 전체 탐색 / 등록된 데이터 소스에서 스킨 탐색 |
| HS-01-03 | DIRECT_TABLE | source | 개별 탐색 / 특정 데이터 소스 또는 모드 탐색 |
| HS-01-04 | DIRECT_TABLE | unclassified | 스킨 식별 / 영웅 ID, 스킨 폴더, 원본 팔레트 식별 |
| HS-01-05 | DIRECT_TABLE | source | 리소스 식별 / 스킨 관련 이미지·Spine·FX 파일 연결 |
| HS-01-06 | DIRECT_TABLE | source | 출처 식별 / 원본 모드 및 파일 경로 확인 |
| HS-01-07 | DIRECT_TABLE | unclassified | 목록 갱신 / 재탐색을 통한 변경사항 반영 |
| HS-01-08 | DIRECT_TABLE | unclassified | 기본 스킨 / 영웅 뷰어와 동일한 기본 스킨 규칙 적용 |
| HS-01-09 | DIRECT_TABLE | validation | 탐색 상태 / 진행 상태, 발견 수, 오류 표시 |
| HS-01-10 | DIRECT_TABLE | source | 중복 후보 / 동일 팔레트라도 출처별 개별 후보 유지 |
| HS-03-01 | DIRECT_TABLE | selection | Portrait / 선택한 스킨의 실제 초상화 표시 |
| HS-03-02 | DIRECT_TABLE | unclassified | 기본 이미지 / 실제 스킨의 기본 이미지 표시 |
| HS-03-03 | DIRECT_TABLE | selection | 이미지 선택 / 스킨에 존재하는 이미지 목록 및 개별 조회 |
| HS-03-04 | DIRECT_TABLE | unclassified | 원본 Texture / 원본 PNG 및 Atlas 이미지 확인 |
| HS-03-05 | DIRECT_TABLE | selection | 스킨 변경 / 선택한 스킨에 맞춰 이미지 갱신 |
| HS-03-06 | DIRECT_TABLE | source | 리소스 정보 / 이미지 출처, 파일명, 경로 확인 |
| HS-03-07 | DIRECT_TABLE | unclassified | Spine 로드 / Spine 2.1.25 / 2.1.27 지원 목표 |
| HS-03-08 | DIRECT_TABLE | source | 리소스 연결 / Skeleton·Atlas·Texture 연결 |
| HS-03-09 | DIRECT_TABLE | source | 공용 리소스 / Shared Animation과 스킨별 Texture 연결 |
| HS-03-10 | DIRECT_TABLE | source, runtime | 커스텀 Spine / 스킨이 제공하는 별도 Spine 리소스 조회 및 재생 |
| HS-03-11 | DIRECT_TABLE | runtime | PNG 전용 스킨 / 연결 가능한 공용 Spine을 사용하여 재생 |
| HS-03-12 | DIRECT_TABLE | source, runtime | Animation 목록 / 실제 리소스에 존재하는 애니메이션 표시 |
| HS-03-13 | DIRECT_TABLE | runtime, selection | Animation 선택 / 선택한 애니메이션 재생 |
| HS-03-14 | DIRECT_TABLE | source, runtime | 스킨 전환 / 변경된 스킨 리소스로 재생 화면 갱신 |
| HS-03-15 | DIRECT_TABLE | unclassified | 버전 확인 / Spine 버전 및 지원 여부 표시 |
| HS-03-16 | DIRECT_TABLE | selection | Action 선택 / 실제 존재하는 Action 목록 표시 |
| HS-03-17 | DIRECT_TABLE | selection | Skill 선택 / 영웅의 실제 스킬 목록 표시 |
| HS-03-18 | DIRECT_TABLE | runtime, selection | 스킬 모션 / 선택한 스킬에 연결된 애니메이션 재생 |
| HS-03-19 | DIRECT_TABLE | runtime | FX 재생 / 스킬에 연결된 FX 재생 |
| HS-03-20 | DIRECT_TABLE | runtime, selection | FX 개별 조회 / 실제 FX 애니메이션 선택 및 재생 |
| HS-03-21 | DIRECT_TABLE | unclassified | FX 표시 전환 / FX 표시·숨김 |
| HS-03-22 | DIRECT_TABLE | runtime | 커스텀 FX / 스킨 모드가 제공하는 FX 미리보기 |
| HS-03-23 | DIRECT_TABLE | source | FX 연결 정보 / FX 출처, 연결 대상, 누락 정보 표시 |
| HS-03-24 | DIRECT_TABLE | unclassified | 자세 전환 / 실제 데이터에 정의된 자세 및 변신 동작 반영 |
| HS-03-25 | DIRECT_TABLE | source | 지속 FX / 실제 리소스에 존재하는 지속형 FX 표시 |
| HS-03-26 | DIRECT_TABLE | runtime | Play / 애니메이션 재생 |
| HS-03-27 | DIRECT_TABLE | unclassified | Pause / 현재 위치에서 일시 정지 |
| HS-03-28 | DIRECT_TABLE | runtime | Stop / 재생 정지 및 시작 위치 복귀 |
| HS-03-29 | DIRECT_TABLE | runtime | Reset / 재생 상태 초기화 |
| HS-03-30 | DIRECT_TABLE | runtime | Loop / 반복 재생 설정 |
| HS-03-31 | DIRECT_TABLE | runtime | Speed / 재생 속도 조절 |
| HS-03-32 | DIRECT_TABLE | runtime, navigation | Seek / 타임라인을 통한 재생 위치 이동 |
| HS-03-33 | DIRECT_TABLE | navigation | Step / 이전·다음 시간 단위 이동 |
| HS-03-34 | DIRECT_TABLE | runtime | Time / 현재 재생 시간 및 전체 길이 표시 |
| HS-03-35 | DIRECT_TABLE | unclassified | Zoom / 확대·축소 |
| HS-03-36 | DIRECT_TABLE | runtime, navigation | Pan / 미리보기 화면 이동 |
| HS-03-37 | DIRECT_TABLE | unclassified | Focus / Fit / 영웅 중심으로 화면 맞춤 |
| HS-03-38 | DIRECT_TABLE | unclassified | Flip / 좌우 반전 |
| HS-03-39 | DIRECT_TABLE | unclassified | Bone / 실제 Runtime Bone 표시·숨김 |
| HS-03-40 | DIRECT_TABLE | runtime | Background / 미리보기 배경 변경 |
| HS-03-41 | DIRECT_TABLE | navigation | View Reset / 확대·이동 등 화면 상태 초기화 |
| HS-03-42 | DIRECT_TABLE | unclassified | Mouse Control / 마우스를 통한 화면 조작 |
| HS-03-43 | DIRECT_TABLE | navigation | Keyboard Control / 키보드 조작 및 Focus 이동 |
| HS-03-44 | DIRECT_TABLE | source, runtime | Candidate Preview / 원본 스킨 후보의 리소스 미리보기 |
| HS-03-45 | DIRECT_TABLE | source, runtime | Planned Preview / 팔레트·FX 구성에 따라 결정된 예정 리소스 미리보기 |
| HS-03-46 | DIRECT_TABLE | source, runtime | Preview Source / 현재 재생 중인 리소스 출처 표시 |
| HS-03-47 | DIRECT_TABLE | runtime | Preview State / 원본·작업 구성 미리보기 구분 |
| HS-03-48 | DIRECT_TABLE | selection | Selection Link / 스킨 탐색 및 선택 기능과 연동 |
| HS-03-49 | DIRECT_TABLE | runtime | Read Only / 미리보기 과정에서 원본 수정 금지 |
| HS-06-01 | DIRECT_TABLE | unclassified | 영웅별 배열 / 영웅별 독립적인 팔레트 구성 관리 |
| HS-06-02 | DIRECT_TABLE | unclassified | 원본 슬롯 / 스킨의 실제 원본 팔레트 표시 |
| HS-06-03 | DIRECT_TABLE | selection | 배정 슬롯 / 작업 구성에서 사용할 팔레트 표시 |
| HS-06-04 | DIRECT_TABLE | unclassified | 팔레트 이미지 / 슬롯별 스킨 Portrait 표시 |
| HS-06-05 | DIRECT_TABLE | selection | 배열 변경 / 스킨의 배정 슬롯 및 순서 변경 |
| HS-06-06 | DIRECT_TABLE | selection | 슬롯 교환 / 두 스킨의 배정 슬롯 교환 |
| HS-06-07 | DIRECT_TABLE | unclassified | 기본 팔레트 / 실제 영웅의 기본 팔레트 식별 |
| HS-06-08 | DIRECT_TABLE | unclassified | 보호 슬롯 / 기본 및 보호 대상 팔레트 구분 |
| HS-06-09 | DIRECT_TABLE | runtime | 배열 미리보기 / 변경 예정 팔레트 구성 확인 |
| HS-06-10 | DIRECT_TABLE | selection | 변경 정보 / 원본 슬롯과 배정 슬롯의 변경 내역 표시 |
| HS-07-01 | DIRECT_TABLE | selection | 동일 영웅 선택 스킨 병합 계획 생성 |
| HS-07-02 | DIRECT_TABLE | unclassified | 복수 영웅은 독립 계획으로 구성 |
| HS-07-03 | DIRECT_TABLE | source, selection | 배정 슬롯 기준 목적 경로 표시 |
| HS-07-04 | DIRECT_TABLE | source | 공용 리소스 및 FX 적용 계획 표시 |
| HS-07-05 | DIRECT_TABLE | unclassified | 동일 파일 중복 제거 후보 식별 |
| HS-07-06 | DIRECT_TABLE | source, validation | 다른 내용 동일 경로 충돌 차단 |
| HS-07-07 | DIRECT_TABLE | unclassified | 참조 변경 필요 파일 표시 |
| HS-07-08 | DIRECT_TABLE | unclassified | 자동 Skeleton 변환 제외 |
| HS-07-09 | DIRECT_TABLE | validation | 검증된 계획만 Workspace에 복사 |
| HS-07-10 | DIRECT_TABLE | unclassified | 실패 시 부분 결과 폐기 또는 격리 |
| HS-07-11 | DIRECT_TABLE | unclassified | 원본 불변 |
| HS-07-12 | DIRECT_TABLE | unclassified | 계획과 실제 결과 차이 표시 |
| HS-08-01 | DIRECT_TABLE | unclassified | 슬롯 정책 / 영웅별 사용 가능 슬롯 정책 적용 |
| HS-08-02 | DIRECT_TABLE | selection | 자동 배정 / 선택된 스킨을 빈 슬롯에 자동 배정 |
| HS-08-03 | DIRECT_TABLE | selection | 선택 우선 / 선택된 스킨에 슬롯 우선 배정 |
| HS-08-04 | DIRECT_TABLE | selection | 잠금 우선 / 잠긴 슬롯을 먼저 확보 |
| HS-08-05 | DIRECT_TABLE | selection | 기존 배정 유지 / 유효한 이전 배정값 우선 유지 |
| HS-08-06 | DIRECT_TABLE | unclassified | 빈 슬롯 탐색 / 사용 가능한 슬롯 식별 |
| HS-08-07 | DIRECT_TABLE | selection | 일관된 배정 / 동일 입력과 정책에서 동일한 결과 제공 |
| HS-08-08 | DIRECT_TABLE | selection | 미선택 스킨 / 잔여 슬롯에 임시 배정 표시 |
| HS-08-09 | DIRECT_TABLE | selection | 배정 갱신 / 선택·해제 및 슬롯 변경 시 배정 상태 갱신 |
| HS-08-10 | DIRECT_TABLE | selection | 영웅별 독립 배정 / 다른 영웅의 슬롯 사용량과 분리 |
| HS-08-11 | DIRECT_TABLE | selection | 슬롯 부족 / 배정 불가능한 스킨 및 부족 수 표시 |
| HS-08-12 | DIRECT_TABLE | selection | 자동 배정 결과 / 배정·유지·변경·미배정 결과 표시 |
| HS-09-01 | DIRECT_TABLE | selection | 수동 배정 / 사용자가 특정 슬롯 직접 지정 |
| HS-09-02 | DIRECT_TABLE | selection | 슬롯 선택 목록 / 사용 가능·사용 중·보호 슬롯 구분 |
| HS-09-03 | DIRECT_TABLE | selection | 슬롯 잠금 / 지정된 배정값 고정 |
| HS-09-04 | DIRECT_TABLE | selection | 잠금 해제 / 자동 배정 가능한 상태로 변경 |
| HS-09-05 | DIRECT_TABLE | selection | 자동 배정 보호 / 자동 배정 시 잠긴 값 유지 |
| HS-09-06 | DIRECT_TABLE | selection | 개별 초기화 / 특정 스킨의 배정 및 잠금 초기화 |
| HS-09-07 | DIRECT_TABLE | selection | 일괄 초기화 / 현재 영웅의 배정 구성 초기화 |
| HS-09-08 | DIRECT_TABLE | selection | 초기화 확인 / 잠금 포함 초기화 전 사용자 확인 |
| HS-09-09 | DIRECT_TABLE | selection | 수동 변경 확인 / 기존 잠금 슬롯 변경 시 사용자 확인 |
| HS-09-10 | DIRECT_TABLE | selection | 변경 취소 / 적용 전 수동 배정 변경 취소 |
| HS-09-11 | DIRECT_TABLE | write, selection, navigation | 배정 상태 보존 / Workspace 저장·복원 기능 연동 |
| HS-10-01 | DIRECT_TABLE | selection | 중복 검사 / 동일 영웅의 배정 슬롯 중복 검사 |
| HS-10-02 | DIRECT_TABLE | validation | 보호 슬롯 검사 / 보호 슬롯과의 충돌 검사 |
| HS-10-03 | DIRECT_TABLE | selection | 범위 검사 / 허용되지 않은 슬롯 배정 검사 |
| HS-10-04 | DIRECT_TABLE | source, validation | 충돌 대상 / 충돌 스킨, 출처 및 슬롯 표시 |
| HS-10-05 | DIRECT_TABLE | unclassified | 사용량 표시 / 사용 가능·사용 중·잔여 슬롯 수 |
| HS-10-06 | DIRECT_TABLE | selection | 잠금 현황 / 잠긴 슬롯 수 및 대상 표시 |
| HS-10-07 | DIRECT_TABLE | selection | 미배정 현황 / 선택됐지만 배정되지 않은 스킨 표시 |
| HS-10-08 | DIRECT_TABLE | validation, selection | 충돌 해결 / 수동 재배정·교환·선택 해제 지원 |
| HS-10-09 | DIRECT_TABLE | validation, selection | 재검사 / 배정 변경 후 충돌 상태 갱신 |
| HS-10-10 | DIRECT_TABLE | validation, write, selection | 출력 차단 / 미해결 충돌 및 미배정 상태에서 Export 차단 |
| HS-10-11 | DIRECT_TABLE | selection | 검사 범위 / 선택 스킨과 실제 적용 예정 구성 검사 |
| HS-10-12 | DIRECT_TABLE | validation | 정책 미확인 / 슬롯 정책 검증 불가 시 정상 판정 금지 |
| HS-11-01 | DIRECT_TABLE | search | 검색 / 영웅명, 영웅 ID, 스킨명, 모드명, Workshop ID, 폴더명 |
| HS-11-02 | DIRECT_TABLE | source, search, validation | 정렬 / 이름, 영웅, 출처, 원본 슬롯, 호환성 |
| HS-11-03 | DIRECT_TABLE | search | 영웅 필터 / 전체·특정 영웅 |
| HS-11-04 | DIRECT_TABLE | source, search | 출처 필터 / 데이터 소스 및 모드 |
| HS-11-05 | DIRECT_TABLE | search, validation | 호환성 필터 / 호환성 분류별 조회 |
| HS-11-06 | DIRECT_TABLE | search, selection | 선택 필터 / 전체·선택·미선택 |
| HS-11-07 | DIRECT_TABLE | search, validation | 오류 필터 / 정상·경고·오류·미확인 |
| HS-11-08 | DIRECT_TABLE | search | 조건 초기화 / 검색·필터 초기화 |
| HS-11-09 | DIRECT_TABLE | search, selection | 결과 수 / 전체·검색 결과·선택 수 표시 |
| HS-11-10 | DIRECT_TABLE | selection | 개별 선택 / 스킨 병합 대상 포함·제외 |
| HS-11-11 | DIRECT_TABLE | selection | 다중 선택 / 복수 스킨 선택 |
| HS-11-12 | DIRECT_TABLE | search, selection | 일괄 선택 / 현재 검색·필터 결과 전체 선택 |
| HS-11-13 | DIRECT_TABLE | selection | 선택 해제 / 개별·일괄 선택 해제 |
| HS-11-14 | DIRECT_TABLE | search, selection | 선택 유지 / 검색·필터·정렬 변경 시 선택 상태 유지 |
| HS-11-15 | DIRECT_TABLE | source, selection | 상세 정보 / 선택한 스킨의 정보 및 리소스 확인 |
| HS-11-16 | DIRECT_TABLE | source | 경로 열기 / 원본 스킨 폴더 위치 확인 |
| HS-11-17 | DIRECT_TABLE | runtime, selection | 미리보기 연동 / 선택한 스킨을 공통 Runtime에 전달 |
| HS-12-01 | DIRECT_TABLE | unclassified | Skeleton 식별 |
| HS-12-02 | DIRECT_TABLE | unclassified | Atlas 식별 |
| HS-12-03 | DIRECT_TABLE | unclassified | Texture 식별 |
| HS-12-04 | DIRECT_TABLE | unclassified | 공용 anim 식별 |
| HS-12-05 | DIRECT_TABLE | source | 슬롯 내부 리소스 식별 |
| HS-12-06 | DIRECT_TABLE | unclassified | 커스텀 Skeleton 식별 |
| HS-12-07 | DIRECT_TABLE | unclassified | PNG 전용 스킨 식별 |
| HS-12-08 | DIRECT_TABLE | unclassified | 버전 및 파서 지원 확인 |
| HS-12-09 | DIRECT_TABLE | unclassified | Bone·IK·Slot 검사 |
| HS-12-10 | DIRECT_TABLE | unclassified | Attachment 검사 |
| HS-12-11 | DIRECT_TABLE | unclassified | Mesh·Weighted Mesh 검사 |
| HS-12-12 | DIRECT_TABLE | unclassified | Animation·Timeline·Event 검사 |
| HS-12-13 | DIRECT_TABLE | unclassified | Atlas Page·Region 검사 |
| HS-12-14 | DIRECT_TABLE | source | 리소스 참조 연결 검사 |
| HS-12-15 | DIRECT_TABLE | unclassified | 파싱 상태 구분 |
| HS-12-16 | DIRECT_TABLE | unclassified | Base Game·DLC 기준 식별 |
| HS-12-17 | DIRECT_TABLE | unclassified | 모드 영웅 기준 모드 식별 |
| HS-12-18 | DIRECT_TABLE | source | 기준 출처 표시 |
| HS-12-19 | DIRECT_TABLE | unclassified | modfiles.txt 적용 파일 확인 |
| HS-12-20 | DIRECT_TABLE | source | 동일 상대경로 SHA256 비교 |
| HS-12-21 | DIRECT_TABLE | unclassified | 동일 파일 식별 |
| HS-12-22 | DIRECT_TABLE | unclassified | 변경 파일 식별 |
| HS-12-23 | DIRECT_TABLE | unclassified | 신규 파일 식별 |
| HS-12-24 | DIRECT_TABLE | unclassified | 필수 누락 파일 식별 |
| HS-12-25 | DIRECT_TABLE | unclassified | 비교 불가 표시 |
| HS-12-26 | DIRECT_TABLE | source | 경로·출처·해시·결과 표시 |
| HS-12-27 | DIRECT_TABLE | unclassified | 기존 4개 분류 활용 |
| HS-12-28 | DIRECT_TABLE | unclassified | SAFE 공용 변경 없음 |
| HS-12-29 | DIRECT_TABLE | unclassified | SAFE\_CUSTOM\_FX 공용 FX 변경 |
| HS-12-30 | DIRECT_TABLE | unclassified | WARNING 추가 검사 필요 |
| HS-12-31 | DIRECT_TABLE | unclassified | CUSTOM\_SPINE 공용 Skeleton 변경 |
| HS-12-32 | DIRECT_TABLE | unclassified | UNKNOWN 정보 부족 |
| HS-12-33 | DIRECT_TABLE | unclassified | 분류 우선순위 적용 |
| HS-12-34 | DIRECT_TABLE | unclassified | 분류 사유 및 파일 표시 |
| HS-12-35 | DIRECT_TABLE | unclassified | 원본 변경 시 재분류 |
| HS-12-36 | DIRECT_TABLE | runtime | 분류·재생·병합 독립 판정 |
| HS-13-01 | DIRECT_TABLE | validation | 공용 Skeleton 충돌 |
| HS-13-02 | DIRECT_TABLE | validation | 공용 Atlas 충돌 |
| HS-13-03 | DIRECT_TABLE | validation | 공용 Texture 충돌 |
| HS-13-04 | DIRECT_TABLE | source | 동일 경로·내용 식별 |
| HS-13-05 | DIRECT_TABLE | unclassified | Attachment-Region 연결 |
| HS-13-06 | DIRECT_TABLE | unclassified | Page-Texture 연결 |
| HS-13-07 | DIRECT_TABLE | unclassified | Region 이미지 범위 |
| HS-13-08 | DIRECT_TABLE | unclassified | Animation 의존성 |
| HS-13-09 | DIRECT_TABLE | source | 공용 리소스 의존성 |
| HS-13-10 | DIRECT_TABLE | unclassified | 외부 모드 의존성 |
| HS-13-11 | DIRECT_TABLE | unclassified | 원본 슬롯명 참조 |
| HS-13-12 | DIRECT_TABLE | source, selection | 재배정 경로 참조 |
| HS-13-13 | DIRECT_TABLE | unclassified | 전체 예정 구성 검사 |
| HS-13-14 | DIRECT_TABLE | source, validation | 충돌 경로·출처·근거 |
| HS-13-15 | DIRECT_TABLE | unclassified | 변경 시 재검사 |
| HS-13-16 | DIRECT_TABLE | unclassified | 자동 병합 후보 식별 |
| HS-13-17 | DIRECT_TABLE | validation | 미확인·충돌 자동 제외 |
| HS-13-18 | DIRECT_TABLE | unclassified | 수동 제외 |
| HS-13-19 | DIRECT_TABLE | unclassified | 슬롯 파일 강제 포함 요청 |
| HS-13-20 | DIRECT_TABLE | unclassified | 공용 Spine 덮어쓰기 금지 |
| HS-13-21 | DIRECT_TABLE | unclassified | 위험 확인 |
| HS-13-22 | DIRECT_TABLE | source, validation | 필수 참조·경로 오류 우회 금지 |
| HS-13-23 | DIRECT_TABLE | unclassified | 허용·경고·차단·미확인 표시 |
| HS-13-24 | DIRECT_TABLE | validation, write | 미해결 필수 오류 Export 차단 |
| HS-13-25 | DIRECT_TABLE | selection | 검사 및 선택 기록 |
| HS-14-01 | DIRECT_TABLE | unclassified | 영웅별 FX 제공자 탐색 |
| HS-14-02 | DIRECT_TABLE | source | 실제 적용 파일 및 출처 표시 |
| HS-14-03 | DIRECT_TABLE | unclassified | 기본·커스텀 FX 구분 |
| HS-14-04 | DIRECT_TABLE | unclassified | Skill·Action 연결 근거 표시 |
| HS-14-05 | DIRECT_TABLE | runtime | 공용 Runtime 미리보기 |
| HS-14-06 | DIRECT_TABLE | unclassified | 제공자 활성화·비활성화 |
| HS-14-07 | DIRECT_TABLE | selection | 선택 스킨과 FX 선택 독립 관리 |
| HS-14-08 | DIRECT_TABLE | unclassified | 필수 FX 의존성 표시 |
| HS-14-09 | DIRECT_TABLE | unclassified | 누락·미지원 상태 표시 |
| HS-15-01 | DIRECT_TABLE | source, validation | 동일 출력 상대경로 충돌 탐지 |
| HS-15-02 | DIRECT_TABLE | unclassified | 동일 내용 중복 식별 |
| HS-15-03 | DIRECT_TABLE | unclassified | 제공자 우선순위 수동 변경 |
| HS-15-04 | DIRECT_TABLE | unclassified | 최종 승자 및 제외 파일 표시 |
| HS-15-05 | DIRECT_TABLE | validation | 동순위 충돌 해결 요청 |
| HS-15-06 | DIRECT_TABLE | unclassified | Skeleton·Atlas·Texture 세트 참조 일관성 검사 |
| HS-15-07 | DIRECT_TABLE | selection | 선택 변경 시 재계산 |
| HS-15-08 | DIRECT_TABLE | unclassified | Planned Preview 연동 |
| HS-15-09 | DIRECT_TABLE | write, navigation | 우선순위 저장·복원 |
| HS-15-10 | DIRECT_TABLE | validation | 미해결 필수 충돌 출력 차단 |
| HS-16-01 | DIRECT_TABLE | unclassified | 필수 파일 존재 검사 |
| HS-16-02 | DIRECT_TABLE | unclassified | 파일 읽기 가능 여부 |
| HS-16-03 | DIRECT_TABLE | unclassified | SHA256 변경 검사 |
| HS-16-04 | DIRECT_TABLE | unclassified | Skeleton·Atlas·Texture 참조 검사 공유 |
| HS-16-05 | DIRECT_TABLE | source, validation | 목적 경로 충돌 검사 |
| HS-16-06 | DIRECT_TABLE | source | 절대 경로 및 경로 탈출 차단 |
| HS-16-07 | DIRECT_TABLE | source | symlink·junction 등 우회 경로 차단 |
| HS-16-08 | DIRECT_TABLE | validation | Windows 대소문자 및 예약명 충돌 검사 |
| HS-16-09 | DIRECT_TABLE | unclassified | 허용 Workspace 경계 확인 |
| HS-16-10 | DIRECT_TABLE | validation | 원본 변경 시 검증 무효화 |
| HS-16-11 | DIRECT_TABLE | unclassified | 출력 직전 재검사 |
| HS-16-12 | DIRECT_TABLE | validation | 오류·경고·미확인 근거 표시 |
| HS-16-13 | DIRECT_TABLE | unclassified | 강제 포함으로 안전 검사 우회 금지 |
| HS-17-01 | DIRECT_TABLE | selection | 파일 가져오기 / 외부 스킨 관련 파일 선택 |
| HS-17-02 | DIRECT_TABLE | selection | 폴더 가져오기 / 외부 스킨 폴더 선택 |
| HS-17-03 | DIRECT_TABLE | unclassified | Drag & Drop / 파일·폴더 드래그 앤 드롭 |
| HS-17-04 | DIRECT_TABLE | unclassified | 대상 영웅 식별 / 스킨의 대상 영웅 확인 |
| HS-17-05 | DIRECT_TABLE | unclassified | 수동 지정 / 자동 식별 실패 시 대상 영웅 지정 |
| HS-17-06 | DIRECT_TABLE | source | 유효성 검사 / 파일 구조 및 필수 리소스 검사 |
| HS-17-07 | DIRECT_TABLE | source, validation | Workspace 복사 / 검증된 외부 리소스 복사 |
| HS-17-08 | DIRECT_TABLE | unclassified | 목록 반영 / 가져온 스킨을 후보 목록에 추가 |
| HS-17-09 | DIRECT_TABLE | validation | 실패 처리 / 오류 원인 표시 및 불완전한 가져오기 방지 |
| HS-18-01 | DIRECT_TABLE | write | Workspace별 구성 저장 |
| HS-18-02 | DIRECT_TABLE | write | 팩 이름 및 구성 식별자 저장 |
| HS-18-03 | DIRECT_TABLE | source, write | 영웅·후보·출처 식별 정보 저장 |
| HS-18-04 | DIRECT_TABLE | write, selection | 선택·배정·잠금·수동 제외 저장 |
| HS-18-05 | DIRECT_TABLE | write | FX 제공자 및 우선순위 저장 |
| HS-18-06 | DIRECT_TABLE | unclassified | 구성 형식 버전 기록 |
| HS-18-07 | DIRECT_TABLE | write | 저장되지 않은 변경 표시 |
| HS-18-08 | DIRECT_TABLE | unclassified | 불러오기 전 변경 확인 |
| HS-18-09 | DIRECT_TABLE | unclassified | 누락·변경된 원본 표시 |
| HS-18-10 | DIRECT_TABLE | navigation | 복원 후 재검사 |
| HS-18-11 | DIRECT_TABLE | validation | 이전 형식 호환 여부 표시 |
| HS-18-12 | DIRECT_TABLE | write | 저장 실패 시 이전 정상 구성 보호 |
| HS-19-01 | DIRECT_TABLE | validation | 팩 이름 입력 및 검증 |
| HS-19-02 | DIRECT_TABLE | unclassified | 영웅별 포함 스킨 요약 |
| HS-19-03 | DIRECT_TABLE | source | 최종 팔레트·FX·공용 리소스 목록 |
| HS-19-04 | DIRECT_TABLE | unclassified | 필요 모드 의존성 표시 |
| HS-19-05 | DIRECT_TABLE | unclassified | 파일 작업 계획 확인 |
| HS-19-06 | DIRECT_TABLE | validation | 검증 결과 표시 |
| HS-19-07 | DIRECT_TABLE | unclassified | Custom Mod 메타데이터 생성 요구 |
| HS-19-08 | DIRECT_TABLE | unclassified | manifest 및 작업 로그 생성 |
| HS-19-09 | DIRECT_TABLE | unclassified | Workspace staging 생성 |
| HS-19-10 | DIRECT_TABLE | validation | 미해결 오류 시 제작 차단 |
| HS-19-11 | DIRECT_TABLE | unclassified | 기존 팩과 변경 내역 표시 |
| HS-20-01 | DIRECT_TABLE | write | 공통 Export 호출 |
| HS-20-02 | DIRECT_TABLE | source | 출력 경로 사용자 확인 |
| HS-20-03 | DIRECT_TABLE | unclassified | 원본 및 기존 모드 직접 수정 금지 |
| HS-20-04 | DIRECT_TABLE | unclassified | 기존 생성 팩 교체 전 확인 |
| HS-20-05 | DIRECT_TABLE | validation, write | 교체 전 백업 생성 및 검증 |
| HS-20-06 | DIRECT_TABLE | validation | 임시 출력 검증 후 반영 |
| HS-20-07 | DIRECT_TABLE | navigation | 실패 시 이전 정상 출력 복원 |
| HS-20-08 | DIRECT_TABLE | source, write | 복구 실패 시 백업 보존 및 경로 표시 |
| HS-20-09 | DIRECT_TABLE | validation | 출력 결과·파일 수·오류 로그 표시 |
| HS-20-10 | DIRECT_TABLE | validation | 실제 게임 인식 검증 상태 별도 기록 |
| HS-20-11 | DIRECT_TABLE | write | 백업 복구 요청 시 대상 및 덮어쓰기 확인 |
| HS-20-12 | DIRECT_TABLE | validation | 동시 출력 충돌 방지 |
| K-01 | DIRECT_TABLE | unclassified | 구현된 지원 기능을 단축키 등록 대상으로 제공 |
| K-02 | DIRECT_TABLE | unclassified | 실제 키 조합 입력 감지 |
| K-03 | DIRECT_TABLE | unclassified | Ctrl/Alt/Shift/일반 키/기능 키 지원 |
| K-04 | DIRECT_TABLE | validation | 단일 키 허용, 입력 충돌 방지 |
| K-05 | DIRECT_TABLE | unclassified | 기능별 최대 2개 등록 |
| K-06 | DIRECT_TABLE | unclassified | 신규 조합으로 기존 키 변경 |
| K-07 | DIRECT_TABLE | unclassified | 개별 삭제 |
| K-08 | DIRECT_TABLE | search | 기능명/키 조합 검색 |
| K-09 | DIRECT_TABLE | search | 기능 분류 필터 |
| K-10 | DIRECT_TABLE | search | 전체/지정/미지정 필터 |
| K-11 | DIRECT_TABLE | unclassified | Global/Screen/Component 실행 범위 |
| K-12 | DIRECT_TABLE | unclassified | 실행 범위가 겹치는 동일 조합 차단 |
| K-13 | DIRECT_TABLE | unclassified | 겹치지 않는 범위의 동일 조합 허용 |
| K-14 | DIRECT_TABLE | validation | 충돌 기능 및 범위 표시 |
| K-15 | DIRECT_TABLE | selection | 기존 등록 해제 후 신규 등록 또는 취소를 명시적으로 선택 |
| K-16 | DIRECT_TABLE | unclassified | OS 예약 키 및 기본 편집 키 보호 |
| K-17 | DIRECT_TABLE | unclassified | 텍스트 입력 및 IME 조합 중 일반 단축키 제한 |
| K-18 | DIRECT_TABLE | unclassified | Modal/Dialog 내부 입력 우선, 외부 명령 제한 |
| K-19 | DIRECT_TABLE | unclassified | 현재 실행 불가 기능 차단 |
| K-20 | DIRECT_TABLE | navigation | 안전한 이동 기능만 키 반복 허용 |
| K-21 | DIRECT_TABLE | unclassified | Tooltip에 등록 키 표시 |
| K-22 | DIRECT_TABLE | unclassified | 메뉴 우측에 등록 키 표시 |
| K-23 | DIRECT_TABLE | unclassified | 미등록은 미지정 표시 |
| K-24 | DIRECT_TABLE | unclassified | 키 등록 모드 중 다른 프로그램 단축키 차단 |
| K-25 | DIRECT_TABLE | unclassified | Esc/취소 버튼으로 등록 취소 |
| K-26 | DIRECT_TABLE | unclassified | Ctrl + Shift + S 형태 표기 통일 |
| K-27 | DIRECT_TABLE | unclassified | 현재 화면 사용 가능 단축키 안내 팝업 |
| K-28 | DIRECT_TABLE | write | 적용 버튼으로 저장 |
| K-29 | DIRECT_TABLE | navigation | 적용 전 취소 시 기존 설정 복원 |
| K-30 | DIRECT_TABLE | unclassified | 개별 초기화 시 미지정 |
| K-31 | DIRECT_TABLE | unclassified | 확인 후 전체 사용자 단축키 미지정 |
| K-32 | DIRECT_TABLE | write | 재시작 시 마지막 저장값 유지 |
| K-33 | DIRECT_TABLE | write | 단축키 설정 JSON UTF-8 백업 내보내기 |
| K-34 | DIRECT_TABLE | validation | 가져오기 시 형식/충돌 검사 및 확인 후 적용 |
| K-35 | DIRECT_TABLE | write, navigation | 설정 손상 시 정상 백업, 실패 시 미지정 복원 |
| K-36 | DIRECT_TABLE | unclassified | 제거/미지원 기능의 등록값 비활성화 및 안내 |
| K-37 | DIRECT_TABLE | validation, write | 삭제/종료/Export 등 기존 확인 및 검증 절차 우회 금지 |
| L-01 | DIRECT_TABLE | language | 기본 제공 UI 언어 한국어/영어 |
| L-02 | DIRECT_TABLE | language | 사용자 언어 파일 등록으로 확장 |
| L-03 | DIRECT_TABLE | language | UI 언어 파일 JSON UTF-8 |
| L-04 | DIRECT_TABLE | language | 언어 ID, 표시 이름, 버전, 작성자, 번역 키 |
| L-05 | DIRECT_TABLE | unclassified | 프로그램 폴더 Languages/ 기본 위치 |
| L-06 | DIRECT_TABLE | source, selection | 파일 선택/Drag & Drop/폴더 스캔 |
| L-07 | DIRECT_TABLE | language | 사용자 추가 언어만 삭제 가능 |
| L-08 | DIRECT_TABLE | language | 기본 제공 언어 삭제 및 직접 수정 방지 |
| L-09 | DIRECT_TABLE | unclassified | 시작 시 자동 검사 및 수동 새로고침 |
| L-10 | DIRECT_TABLE | language | 누락 키 대체 언어 사용, 미사용 키 무시 |
| L-11 | DIRECT_TABLE | language | 잘못된 형식/인코딩 등록 차단, 기존 정상 언어 유지 |
| L-12 | DIRECT_TABLE | language | 언어 목록은 해당 언어 고유 표기 |
| L-13 | DIRECT_TABLE | language | 최초 게임 언어는 최초 UI 언어 기준, 미지원 시 영어 |
| L-14 | DIRECT_TABLE | language | 등록 게임 및 모드에서 지원 언어 자동 탐색 |
| L-15 | DIRECT_TABLE | selection, language | Viewer 표시 언어 즉시 변경 및 선택값 유지 |
| L-16 | DIRECT_TABLE | selection, language | 별도 참조 언어 선택 및 동시 조회 |
| L-17 | DIRECT_TABLE | language | 참조 언어 기본 영어 |
| L-18 | DIRECT_TABLE | language | 번역 누락 시 참조 언어 → 영어 → 내부 ID |
| L-19 | DIRECT_TABLE | source, language | 번역 출처 원본/모드/Workspace 구분 표시 |
| L-20 | DIRECT_TABLE | source | 동일 Localization Key 출처별 값 보존, 적용값 별도 표시 |
| L-21 | DIRECT_TABLE | language | 대체 언어 사용 시 Tooltip 및 상태 표시 |
| L-22 | DIRECT_TABLE | validation | 손상/파싱 오류 파일만 제외, 정상 데이터 유지 |
| L-23 | DIRECT_TABLE | unclassified | 파일 추가/변경/삭제 시 해당 파일 및 관련 데이터만 갱신 |
| L-24 | DIRECT_TABLE | search, selection, language | 선택 언어 기본 검색, 참조 언어 및 내부 ID 검색 지원 |
| L-25 | DIRECT_TABLE | language | 번역 수정은 Workspace Copy에서만 |
| L-26 | DIRECT_TABLE | language | 번역 파일 미존재 시 번역 도구에서 신규 생성 지원 |
| L-27 | DIRECT_TABLE | unclassified | LOC2/Localization XML 지원 |
| LG-01 | DIRECT_TABLE | validation | 설정 내 프로그램 정보/로그/미해결 오류 관리 영역 구분 |
| LG-02 | DIRECT_TABLE | unclassified | 프로그램 이름, 실제 버전, 빌드 정보, 실행 환경, 라이선스/고지 표시. 게임 버전과 구분 |
| LG-03 | DIRECT_TABLE | source | 게임 버전·경로 상태·등록 출처 현황 및 인덱스 상태는 해당 공통 서비스 값 참조 |
| LG-04 | DIRECT_TABLE | language | 로그는 내부 코드와 사용자 표시 메시지 분리, 현재 UI 언어로 메시지 표시 가능 |
| LG-05 | DIRECT_TABLE | source | 발생 시각, 심각도, 코드, 분류, 메시지, 화면/기능, 출처, 관련 파일/레코드, 작업 ID(해당 시) 기록 |
| LG-06 | DIRECT_TABLE | validation, write | DEBUG/INFO/WARN/ERROR 레벨 지원, 기본 INFO 이상 저장. 오류 상태는 로그 레벨과 무관하게 유지 |
| LG-07 | DIRECT_TABLE | source, search, write, language | 경로/로드/모드/스킨/번역/검색/Workspace/Export/설정 등 기능 분류 지원 |
| LG-08 | DIRECT_TABLE | source, search | 로그 검색, 기간/레벨/분류/출처/해결 여부 필터, 최신순 기본 |
| LG-09 | DIRECT_TABLE | source, validation | 상세 보기, 오류 코드/메시지 복사, 관련 화면 및 경로 열기. 대상이 없으면 안내 |
| LG-10 | DIRECT_TABLE | validation | 동일 미해결 오류는 원인·대상 식별 기준으로 1건 집계, 최초/최근 발생 및 반복 횟수 기록 |
| LG-11 | DIRECT_TABLE | unclassified | 관련 재검사/작업 성공 등 원인 해소가 확인된 경우에만 해결 처리 |
| LG-12 | DIRECT_TABLE | validation | 로그 삭제/보존기간 만료와 미해결 오류 상태 분리, 오류 개수 임의 감소 금지 |
| LG-13 | DIRECT_TABLE | validation, selection | 로그 보존 기본 30일, 선택 7/30/90일. 만료 로그만 정리, 작업 데이터와 미해결 오류 상태 유지 |
| LG-14 | DIRECT_TABLE | validation, write | 파일 로그 순환 저장. 파일당 10MB, 총 100MB 초기 상한 후보; 초과 시 오래된 로그부터 정리, 미해결 오류 정보 별도 유지 |
| LG-15 | DIRECT_TABLE | selection | 개별/선택/전체 로그 삭제 확인. 해결 여부 및 작업 파일은 변경하지 않음 |
| LG-16 | DIRECT_TABLE | source, search, write | 필터 결과/전체 로그 내보내기 TXT/CSV/JSON UTF-8, CFG-02 Export 경로 사용 |
| LG-17 | DIRECT_TABLE | source, write | 내보내기 전 경로 등 민감 정보 가리기 기본 활성, 포함 범위 사용자 확인 |
| LG-18 | DIRECT_TABLE | source | 로그 파일 위치 열기, 초기 경로는 앱 사용자 데이터 Logs/ 제안. 원본 및 Workspace 내부에 로그 기록하지 않음 |
| LG-19 | DIRECT_TABLE | write, language | 로그에 비밀번호/토큰/불필요한 번역 원문·전체 파일 내용 저장 금지 |
| LG-20 | DIRECT_TABLE | write | 진단 정보 복사/내보내기 수동 실행, 자동 외부 전송하지 않음 |
| LG-21 | DIRECT_TABLE | validation, write | 로그 저장 실패 시 메모리 범위 내 오류 안내 유지, 프로그램 전체 차단 금지 |
| LG-22 | DIRECT_TABLE | validation | 하단 Error 클릭은 미해결 오류 목록, Version 클릭은 프로그램 정보. 로그 화면 및 상태 동기화 |
| P-01 | DIRECT_TABLE | unclassified | 최초 실행 시 자동 탐색 |
| P-02 | DIRECT_TABLE | unclassified | Steam/GOG/수동 설치 지원 방향 |
| P-03 | DIRECT_TABLE | source | 레지스트리, Steam 라이브러리, 기본 설치 경로 중심 탐색 |
| P-04 | DIRECT_TABLE | selection | 복수 게임 설치 후보 발견 시 사용자 선택 |
| P-05 | DIRECT_TABLE | unclassified | 탐색 실패 시 수동 등록 안내 |
| P-06 | DIRECT_TABLE | selection | 직접 입력, 폴더 선택, Drag & Drop |
| P-07 | DIRECT_TABLE | write | Base Game/Workspace/Export 각 단일, Local Mods/Workshop/User Custom Mods 복수 등록 |
| P-08 | DIRECT_TABLE | unclassified | 사용자 요청 시 자동 탐색 재실행 |
| P-09 | DIRECT_TABLE | validation, write | 검증 후 적용 버튼으로 저장 |
| P-10 | DIRECT_TABLE | validation | 필수 폴더 및 실행 파일 기반 설치 검증 |
| P-11 | DIRECT_TABLE | validation | 모드 파일 및 디렉터리 구조 검증 |
| P-12 | DIRECT_TABLE | source | 동일 실제 경로 중복 등록 차단 |
| P-13 | DIRECT_TABLE | validation | 상하위 중첩 충돌 검사 및 중복 탐색 방지 |
| P-14 | DIRECT_TABLE | source | 경로별 필요 읽기/쓰기 권한 검사 |
| P-15 | DIRECT_TABLE | validation | 폴더 소실 시 등록값 유지 및 오류 표시 |
| P-16 | DIRECT_TABLE | navigation | 재검사 성공 시 정상 상태 복원 |
| P-17 | DIRECT_TABLE | unclassified | 빈 모드 폴더 등록 허용, 0개 표시 |
| P-18 | DIRECT_TABLE | write | 미존재 Workspace/Export 폴더는 사용자 확인 후 생성 |
| P-19 | DIRECT_TABLE | source, validation | Symlink/Junction 실제 경로 검증 및 허용 범위 탈출 차단 |
| P-20 | DIRECT_TABLE | source | 변경 출처만 재탐색 및 인덱스 갱신 |
| P-21 | DIRECT_TABLE | source | 경로 삭제는 등록 정보만 제거 |
| P-22 | DIRECT_TABLE | source | 게임 경로 변경 시 기존 Workspace 유지 |
| P-23 | DIRECT_TABLE | selection, navigation | Workspace 변경 시 기존 파일 유지/이동/취소 선택 |
| P-24 | DIRECT_TABLE | source, write | Export 변경 시 기존 결과물 유지, 이후 새 경로 사용 |
| P-25 | DIRECT_TABLE | source, write | 저장/Export 진행 중 관련 경로 변경 제한 |
| P-26 | DIRECT_TABLE | source, navigation | 확인 후 기본 경로 복원, 실제 파일 유지 |
| P-27 | DIRECT_TABLE | source | OS 파일 탐색기로 경로 열기 |
| P-28 | DIRECT_TABLE | source | DDTools 및 SkinPacker 실제 소스의 경로 탐색 알고리즘 분석 후 재사용 |
| P-29 | DIRECT_TABLE | source, validation | 게임/모드 경로 미등록·오류에도 프로그램 실행 및 접근 보장 |
| P-30 | DIRECT_TABLE | source, validation | 오류 경로에 의존하는 기능만 제한, 정상 출처 및 독립 기능 유지 |
| P-31 | DIRECT_TABLE | write | 사용 중 자동 재탐색 및 수동 등록으로 복구 가능 |
| P-32 | DIRECT_TABLE | source | 공통 경로 탐색 서비스로 통합, Viewer별 중복 탐색 금지 |
| Q-01 | DIRECT_TABLE | search, selection | 자동 검색/Enter 검색 선택 |
| Q-02 | DIRECT_TABLE | search | 기본 자동 검색 |
| Q-03 | DIRECT_TABLE | unclassified | 마지막 입력 후 300ms 지연 |
| Q-04 | DIRECT_TABLE | unclassified | 최소 1글자 |
| Q-05 | DIRECT_TABLE | unclassified | 대소문자 구분 옵션, 기본 미구분 |
| Q-06 | DIRECT_TABLE | unclassified | 앞뒤 공백 제거 |
| Q-07 | DIRECT_TABLE | unclassified | AND/OR 지원, 기본 AND |
| Q-08 | DIRECT_TABLE | search | 큰따옴표 정확한 문구 검색 |
| Q-09 | DIRECT_TABLE | search | X 및 Esc 검색어 초기화 |
| Q-10 | DIRECT_TABLE | search | 이전 검색 취소, 최신 검색 우선 |
| Q-11 | DIRECT_TABLE | search | 한글 조합 완료 후 검색 |
| Q-12 | DIRECT_TABLE | unclassified | 전체/시작/부분 일치 |
| Q-13 | DIRECT_TABLE | unclassified | 기본 부분 일치 |
| Q-14 | DIRECT_TABLE | search | 이름/ID/설명/값/파일명 필드 검색 |
| Q-15 | DIRECT_TABLE | selection | 데이터 유형 복수 선택 |
| Q-16 | DIRECT_TABLE | source, search | 공통 출처 범위 내 모드 추가 필터 |
| Q-17 | DIRECT_TABLE | search, language | 현재 표시/참조/전체 언어 검색 |
| Q-18 | DIRECT_TABLE | search | 제외 단어 검색 |
| Q-19 | DIRECT_TABLE | unclassified | Regex 옵션, 기본 비활성 |
| Q-20 | DIRECT_TABLE | search | 유사 검색 옵션, 기본 비활성 |
| Q-21 | DIRECT_TABLE | search, navigation | 검색 옵션 기본값 복원 |
| Q-22 | DIRECT_TABLE | source | 이름/ID/유형/출처/일치 문장 표시 |
| Q-23 | DIRECT_TABLE | search | 검색어 강조 옵션, 기본 활성 |
| Q-24 | DIRECT_TABLE | source, search | 관련도/이름/ID/유형/출처 정렬, 기본 관련도 |
| Q-25 | DIRECT_TABLE | search, selection | 유형별 그룹화 선택, 통합검색 기본 활성 |
| Q-26 | DIRECT_TABLE | unclassified | 그룹별 결과 수 |
| Q-27 | DIRECT_TABLE | runtime | 간단한 결과 미리보기 |
| Q-28 | DIRECT_TABLE | search | 결과 없음 시 검색어/필터 확인 안내 |
| Q-29 | DIRECT_TABLE | unclassified | 가상 스크롤 또는 페이지 로딩 |
| Q-30 | DIRECT_TABLE | search, navigation | Back 정책에 따라 검색 조건 복원 |
| Q-31 | DIRECT_TABLE | navigation | 삭제된 결과는 해당 목록 이동 및 안내 |
| Q-32 | DIRECT_TABLE | search | 최근 검색어 20개 |
| Q-33 | DIRECT_TABLE | search, navigation | 중복 검색어 최신 위치 이동 |
| Q-34 | DIRECT_TABLE | unclassified | 재시작 후 기록 유지 |
| Q-35 | DIRECT_TABLE | unclassified | 개별/전체 기록 삭제 |
| Q-36 | DIRECT_TABLE | write | 기록 저장 기본 활성, 비활성 가능 |
| Q-37 | DIRECT_TABLE | unclassified | 이름/ID 자동완성 옵션, 기본 활성 |
| Q-38 | DIRECT_TABLE | unclassified | 자동완성 최대 10개 |
| Q-39 | DIRECT_TABLE | search, write | 검색 및 필터 조건 저장, 데이터 즐겨찾기와 분리 |
| Q-40 | DIRECT_TABLE | write | 인덱스 디스크 저장 및 재사용 |
| Q-41 | DIRECT_TABLE | unclassified | 수정 시간/크기 확인, 필요 시 해시 |
| Q-42 | DIRECT_TABLE | unclassified | 변경 데이터 자동 백그라운드 증분 갱신, 기본 활성 |
| Q-43 | DIRECT_TABLE | unclassified | 수동 변경 검사 및 갱신 |
| Q-44 | DIRECT_TABLE | unclassified | 확인 후 전체 재구축 |
| Q-45 | DIRECT_TABLE | validation | 정상/갱신 중/오류/미생성 상태 |
| Q-46 | DIRECT_TABLE | unclassified | 마지막 갱신/레코드 수/용량 |
| Q-47 | DIRECT_TABLE | unclassified | 갱신 중 기존 정상 인덱스 사용 |
| Q-48 | DIRECT_TABLE | validation | 오류 데이터만 제외, 정상 데이터 유지 |
| Q-49 | DIRECT_TABLE | unclassified | 안전 시점 취소 및 기존 인덱스 유지 |
| Q-50 | DIRECT_TABLE | unclassified | 백그라운드 처리, UI 응답 유지 |
| Q-51 | DIRECT_TABLE | validation | 업데이트 시 인덱스 호환성 검사 및 필요 시 재구축 |
| Q-52 | DIRECT_TABLE | search | DDTools 효과 검색기 [indexer.py](http://indexer.py) 파싱/검색/요약 로직 분석 및 재사용 |
| R-01 | DIRECT_TABLE | navigation | 몬스터 도감 추가 / 출현 정보, 출현 던전, 관련 퀘스트를 몬스터 구성에서 도감으로 이동 |
| R-02 | DIRECT_TABLE | unclassified | 질병 독립 메뉴 분리 / 기벽과 질병의 데이터 분류 분리, 관련 데이터 참조 유지 |
| R-03 | DIRECT_TABLE | unclassified | 스킬 독립 메뉴 추가 / 영웅·몬스터 공통 스킬 조회 후보 |
| R-04 | DIRECT_TABLE | navigation | 나레이션 복원 / 공통 나레이션 관리 후보 |
| R-05 | DIRECT_TABLE | navigation | 일지 복원 / 게임 내 일지 데이터 관리 후보 |
| R-06 | DIRECT_TABLE | source, navigation | 사운드 / 영상 복원 / 공통 미디어 리소스 관리 후보 |
| R-07 | DIRECT_TABLE | unclassified | 마을 설정 명칭 통일 / 마을 상세 설정 → 마을 설정 |
| R-08 | DIRECT_TABLE | selection | 공통 화면 역할 통일 / 목록: 탐색·선택, 뷰어: 시각화, 구성: 구조·수치 조회, 도감: 설명·관계 조회, 스킨: 외형 관리, 설정: 데이터 편집. 모든 대분류에 동일한 메뉴를 강제하지 않음 |
| R-09 | DIRECT_TABLE | unclassified | 기타 게임 설정 통합 검토 / 게임 데이터 설정으로 통합하는 방향 승인, 세부 범위 및 실제 통합 여부는 후속 검토 |
| S-01 | DIRECT_TABLE | navigation | 반응형 / 창 너비 부족 시 아이콘 전용 자동 축소, 공간 확보 시 이전 상태 복원. 수동 접힘과 자동 축소 상태 분리. |
| S-02 | DIRECT_TABLE | validation | 최소 창 크기 / 와이어프레임 제작 및 주요 Viewer 검증 후 결정. 수치는 미확정. |
| S-03 | DIRECT_TABLE | navigation | 메뉴 확장 / 화면 이동 후 고정 상태 유지. 사이드바 접기/펼치기 시 고정 상태 보존. |
| S-04 | DIRECT_TABLE | unclassified | 재시작 / 모든 소분류 접힘 및 고정 초기화. |
| S-05 | DIRECT_TABLE | unclassified | Hover / 고정 상태 우선. 임시 확장은 최대 한 개, 동시 고정 메뉴 수 제한 없음. |
| S-06 | DIRECT_TABLE | runtime | 최소화 / 화면 렌더링, 애니메이션, 소리, 영상 즉시 중지 또는 일시 정지. |
| S-07 | DIRECT_TABLE | source, search, write | 데이터 작업 / 저장, Export, 검색 인덱스 갱신, 파일 스캔은 최소화 중에도 계속 실행. |
| S-08 | DIRECT_TABLE | runtime, navigation | 복원 / 최소화 이전 재생 위치 및 재생/정지 상태 복원. 일회성 효과음은 재생하지 않음. |
| S-09 | DIRECT_TABLE | validation | 단축키 / 충돌 대상 표시 및 중복 등록 차단. OS 예약 키 제한. |
| S-10 | DIRECT_TABLE | navigation | 초기화 / 확인 후 전체 사용자 지정 단축키 미지정 상태로 복원. 개별 초기화 지원. |
| S-11 | DIRECT_TABLE | search | 현재 메뉴 / Toolbar 프로그램 이름과 통합검색 사이에 대분류 : 소분류 표시. 홈 및 대분류 목록은 해당 이름만 표시. |
| S-12 | DIRECT_TABLE | source | 공간 부족 / 말줄임 및 전체 메뉴 경로 Tooltip. 개별 데이터 이름과 ID는 Viewer 내부 제목에 표시. |
| T-01 | DIRECT_TABLE | search, language | 검색 대상 / 이름, ID, 설명, 데이터 값, 파일명. 데이터 유형별 검색 필드를 정의한다. Raw Data 전체 문자열 및 번역 도구의 독립 번역 검색은 제외한다. |
| T-02 | DIRECT_TABLE | source, search | 정렬 / 이름·ID 완전 일치 → 시작 부분 일치 → 일부 일치 → 설명 → 데이터 값·파일명 일치. 동일 순위는 이름순, 출처 별도 표시. |
| T-03 | DIRECT_TABLE | unclassified | 그룹화 / 동일 레코드의 여러 일치 필드를 하나의 결과로 그룹화. 서로 다른 모드의 동일 ID는 별도 레코드로 표시. |
| T-04 | DIRECT_TABLE | search, navigation | 이동·강조 / 결과 클릭 시 해당 Viewer 레코드 및 가능한 경우 해당 탭·필드로 이동. 검색어 강조 유지, 검색 해제 또는 새 검색 시 초기화. |
| T-05 | DIRECT_TABLE | validation | 인덱스 / 변경 레코드 증분 갱신. 최초 실행 및 손상 시 전체 생성, 일반 실행 시 검증·재사용. |
| T-06 | DIRECT_TABLE | validation, selection, language | 언어 충돌 / 동일 내용은 중복 차단, 동일 언어·역할의 다른 내용은 최신 수정 시각 우선. 수정 시각 동률이면 기존 유지/신규 적용/취소 선택. |
| T-07 | DIRECT_TABLE | selection, language | 대체 언어 / 영어를 기본 언어로 지정. 선택 언어에 키가 없으면 영어, 영어에도 없으면 내부 번역 키 표시. 누락 키는 중복 없이 로그 기록. |
| T-08 | DIRECT_TABLE | write, selection, language | 언어 유지 / 최초 실행 시 OS 언어 감지, 미지원 시 영어. 변경 즉시 적용·저장, 재시작 시 마지막 선택 유지. 선택 언어 파일 삭제 시 영어 적용 및 알림. |
| T-09 | DIRECT_TABLE | unclassified | 페이지 즐겨찾기 / Toolbar 아이콘 클릭으로 현재 페이지 등록, 재클릭으로 해제. |
| T-10 | DIRECT_TABLE | unclassified | 데이터 즐겨찾기 / 목록 및 Viewer 상세 화면에 개별 레코드 즐겨찾기 버튼 배치. |
| T-11 | DIRECT_TABLE | validation, write | 종료 / 미저장 변경 확인, 진행 중인 저장·Export 완료 대기 또는 안전한 취소. 실패 시 오류 표시 및 종료 중단. |
| UI-HOME-001 | DIRECT_TABLE | unclassified | 기본 화면 / 프로그램 실행 시 표시한다. |
| UI-HOME-002 | DIRECT_TABLE | navigation | 로고 버튼 / 상단 로고 클릭 시 기본 화면으로 이동한다. |
| UI-HOME-003 | DIRECT_TABLE | unclassified | 게임 버전 / 설치된 다키스트 던전의 게임 버전을 표시한다. 프로그램 버전과 구분한다. |
| UI-HOME-004 | DIRECT_TABLE | navigation | 로드된 모드 / Data Sources에서 정상 로드한 모드 개수를 표시한다. 카드 클릭 시 모드 관리 화면으로 이동한다. |
| UI-HOME-005 | DIRECT_TABLE | navigation | 미완료 모드 / Workspace에서 작업 중인 미완료 모드 개수를 표시한다. 카드 클릭 시 미완료 작업 목록으로 이동한다. |
| UI-HOME-006 | DIRECT_TABLE | write, navigation | 완료 모드 / Export가 완료된 제작 모드 개수를 표시한다. 카드 클릭 시 완료 작업 목록으로 이동한다. |
| UI-HOME-007 | DIRECT_TABLE | source | 경로 표시 / 설정에 등록한 경로를 표시한다. 클릭 시 OS 파일 탐색기를 열며 미설정 및 접근 불가 상태를 표시한다. |
| UI-HOME-008 | DIRECT_TABLE | unclassified | 외부 링크 / 커뮤니티 / 모드 / Patreon 링크를 제공하며 기본 웹 브라우저에서 연다. |
| UI-HOME-009 | DIRECT_TABLE | language | 링크 설정 / 프로그램 언어 설정에서 외부 링크의 표시 이름과 URL을 수정할 수 있다. |
| UI-HOME-010 | DIRECT_TABLE | unclassified | 메인 이미지 / 영웅이 없는 야영 화면을 사용한다. 실제 이미지 파일은 사용자가 추후 제공한다. |
| UI-HOME-011 | DIRECT_TABLE | unclassified | 자동 갱신 / 모드 로드 및 작업 상태 변경 시 표시 데이터를 자동 갱신한다. |
| UI-SB-001 | DIRECT_TABLE | unclassified | 다중 대분류 확장 / 여러 대분류의 하위 메뉴를 동시에 펼칠 수 있다. 다른 대분류를 열어도 기존에 열린 메뉴를 자동으로 닫지 않는다. |
| UI-SB-002 | DIRECT_TABLE | source | 창 크기 / 전체화면, 최소화, 창 크기에 따른 반응형 UI를 지원한다. 최소화 시 소리 및 리소스를 사용하는 동작을 중지한다. |
| UI-SB-003 | DIRECT_TABLE | unclassified | 키보드 조작 / 설정창에서 사용자 단축키를 지정할 수 있다. 기본 단축키는 지정하지 않는다. |
| UI-SB-004 | DIRECT_TABLE | source, search | 현재 메뉴 표시 / 현재 메뉴 경로를 상단 Toolbar의 프로그램 로고와 통합검색 사이에 표시한다. |
| UI-SB-005 | DIRECT_TABLE | navigation | 스크롤 연동 / 대분류 및 펼쳐진 모든 하위 메뉴를 사이드바 전체의 단일 스크롤 영역으로 처리한다. 여러 메뉴를 펼칠수록 전체 스크롤 가능 길이가 증가한다. |
| UI-SB-006 | DIRECT_TABLE | navigation | Version / 실제 프로그램 버전 표시, Hover 상세 버전·빌드 정보, 클릭 시 설정 > 로그 및 정보 이동 |
| UI-SB-007 | DIRECT_TABLE | search, selection | Data Sources / 다중 선택 기반 공통 조회 범위 필터 |
| UI-SB-008 | DIRECT_TABLE | source | Path / 현재 메인 콘텐츠의 데이터 소스 경로 확인 및 OS 파일 탐색기 실행 |
| UI-SB-009 | DIRECT_TABLE | search | Records / 검색·필터 결과 개수 / 전체 개수 표시 |
| UI-SB-010 | DIRECT_TABLE | write | Workspace / 제작·수정·저장·Export 상태 표시 |
| UI-SB-011 | DIRECT_TABLE | validation, navigation | Error / 오류 개수만 표시, 클릭 시 설정 > 로그 및 정보 > 오류 로그 이동 |
| UI-SB-012 | DIRECT_TABLE | navigation | Back / 이전 방문 화면 및 화면 상태 복원 |
## Explicit semantic crosswalk (reviewed clauses)
| IDs | Relation | Preserve |
|---|---|---|
| HS-03-14 / HS-03-48 / HS-11-17 | shared selection/runtime pipeline | selection link, resource refresh, runtime handoff separately |
| HS-12-14 / HS-13-05 / HS-16-04 | shared reference validator | general reference check, Attachment-Region specific check, shared Skeleton/Atlas/Texture validation |
| HS-07-05 / HS-13-04 / HS-15-02 | shared identity comparison | candidate dedup, same path/content, FX same content; no automatic deletion |
| HS-07-03 / HS-16-05 / HS-20-02 | related not duplicate | planned destination display, collision check, user confirmation |
| HS-15-09 / HS-18-05 | overlapping persistence | single configuration persistence, preserve FX provider and priority |
| HS-20-01 / HS-20-11 / HS-20-12 | common Export boundary | call, restore overwrite confirmation, concurrent output protection |
| HS-12-27 / HS-12-32 | distinct | four compatibility categories and UNKNOWN insufficient evidence separate |
| UI-HOME-010 / H-01 | parent/detail | user image, no hero, formats, fallback, failure log |
| UI-SB-007 / B-01–04 | parent/detail | default all, persistence, empty selection, apply/cancel |
| UI-SB-012 / B-08–09 | parent/detail | history limit 100, deleted target fallback |
| S-09 / K-14 / K-04 | shared shortcut policy | conflict display/block and OS reserved restrictions |
| S-10 / K-30 | parent/detail | confirmed reset and individual unassigned |
| B-06 / LG-11 | overlapping rule | only confirmed cause resolution changes status |
| B-07 / LG-12 / LG-15 | shared rule plus action | log deletion/expiry separate from unresolved error; deletion confirmation |
| UI-SB-011 / LG-22 | parent/detail | error count and direct route, status sync |
| T-09 / T-10 | distinct | Page vs Record favorite identity |
| R-01–09 | scope/design review | not automatic v1 leaf functions; R08 common screen roles, R09 unresolved integration |
No source ID deleted. 17 crosswalk groups, not exhaustive pairwise semantic review. 542 current table IDs matched (270 skin, 272 UI); earlier 291 UI estimate included other families, not verified denominator. Remaining 266 of 808 outside this extraction. NOT_RUN.
