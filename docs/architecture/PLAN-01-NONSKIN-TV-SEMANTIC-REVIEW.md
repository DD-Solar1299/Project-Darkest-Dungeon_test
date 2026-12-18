# PLAN-01 비스킨 538개 TV 의미 적용 검토

2026-12-04. 원문 조건과 기존 수락 기준을 읽고 요구사항별 적용 분야를 지정했다. 게이트는 이번 계획 식별자 P1-TV-분야로 정의하며 실행 상태 NOT_RUN이다. UI 정책은 DD1 엔진 검증과 분리한다. 그룹은 하위·공동 조건을 보존한다. 메뉴 정책의 상세 v2 범위는 v1 데이터 참조와 분리한다. 기술 규칙/성능 한계값의 미확정은 게이트에 남고 해당 구현 수락 전에 검증한다.

## 계획 게이트 정의

| 게이트 | 책임 영역 | 확인할 조건 | 완료 증거 및 시점 |
|---|---|---|---|
| P1-TV-UI | Frontend | 실제 화면에서 원문 상태 전이·표시·키보드/마우스·접근성을 비교한다. 빈 상태/오류/미지원 화면을 정상 화면과 구별한다. | UI fixture·스크린샷·입력 로그. UI 수락 전 수행 |
| P1-TV-CONFIG | Settings | 정상/손상 JSON, 적용/취소/초기화, 재시작·형식 이관·쓰기 실패에서 사용자 설정과 배포 원본을 보호한다. | 기존 설정·백업 해시 및 재시작 결과. 설정 저장 수락 전 |
| P1-TV-PATH | Discovery/Workspace | Steam/GOG/수동·복수 설치·빈/소실/중첩 경로, 읽기/쓰기 권한, symlink/junction·대소문자·예약명 및 이동 실패를 격리 표본으로 검사한다. | 경로별 canonical root·권한·탐색/이동 결과. 경로 기능 수락 전 |
| P1-TV-SOURCE | Data/Index | 동일 ID·동일 상대경로의 복수 출처를 분리하고 삭제·실패·취소·revision 변경 후 정상 출처 유지 및 오래된 결과 표시를 검사한다. | SourceRef/RecordRef와 입력·결과·revision. 출처/인덱스 수락 전 |
| P1-TV-SEARCH | Search/Index | 정확/부분/AND/OR/한글 IME/Regex·유사 검색, 필터·정렬·기록·증분·재구축·취소·오류를 원문 정책과 대조한다. 성능/Regex 한계는 별도 측정 결정이다. | 검색 fixture 및 순서·최신 revision·응답 계측. 검색 수락 전 |
| P1-TV-RESOURCE | Resource/Runtime | PNG/JPG/WebP·GIF·음성·영상의 지원 형식, 손상/누락·디코딩·선택 바인딩, 최소화·복원·해제와 렌더러 배포 호환성을 확인한다. | 리소스 지문·형식·환경·재생 및 해제 결과. 미디어 수락 전 |
| P1-TV-LOC2 | Localization | 실제 XML/LOC2 변종의 키/Hash/문자열·복수 대사·보호 토큰·언어 버전과 왕복 변환을 확인한다. 미복원 ID는 미확인, 후보는 검수 전 적용 금지. | 파일 지문·언어·출처·매핑·오류·원문 보존. 게임 번역 생성/출력 수락 전 |
| P1-TV-GAME | Backend/게임 규칙 | 실제 영웅·DLC·모드 정의의 필드/직접 참조·공식·조건/단위를 표본별로 대조한다. 동일 ID만으로 관계·충돌을 확정하지 않고 미확인 규칙은 차단한다. | 원문 필드·버전·출처·관련 ID와 격리 게임 비교 결과. 계산/지원 필드 출력 수락 전 |
| P1-TV-SAVE | Save/Build | 격리 Save 복사본에서 클래스/개체 식별·누락값·저장/계산값·보유/사망/해고 구분을 검증하고 원본 해시를 보존한다. | Save 표본 지문·파서 버전·필드별 추출 가능 여부. Save 기능 수락 전 |
| P1-TV-WRITE | Workspace/Validation | 명시 저장/초안/백업/복구·동시 revision·부분 실패·재시도·용량/권한 실패를 검사한다. 정상본/원본·Save 불변, 성공 등록 1회, 최신 검증 유지. | 단계별 저널·전후 해시·revision·복구 재현. 쓰기 기능 수락 전 |
| P1-TV-PACKAGE | Export | project.xml/modfiles.txt·상대경로·필수 필드·의존성과 검증 Workspace 출력, 교체 백업·실패 복구 및 실제 격리 게임 인식을 확인한다. | 출력 manifest·해시·게임 build·적용 로그. 게임 패키지 출력 수락 전 |
| P1-TV-AUTH | MCP/Interface | 기본 OFF·범위/도구 제한·조회/변경/Export 별도 승인, 승인 취소·만료·revision 충돌·재시도/중단의 중복 적용 방지·로그 비밀 제외를 검사한다. | 권한·대상·작업 ID·revision·승인·거부 결과. 외부 AI 연결/변경 수락 전 |
| P1-TV-LINK | Navigation/OS | Source/RecordRef 및 복귀 컨텍스트, 미구현·삭제 대상·경로/브라우저 실행 실패, HTTP/HTTPS만 허용 및 수동 실행을 검사한다. | 정상/미지원/실패 route 및 OS 실행 결과. 탐색 기능 수락 전 |
| P1-TV-RIGHTS | 참조 소스/배포 | 원본 소스 버전·파일·권리자·자체 라이선스·제3자 고지와 의존성을 개별 기록한다. 제3자 고지만으로 프로젝트 코드 사용 허가를 추론하지 않는다. | 소스별 라이선스 원문·버전·선택 재사용 범위. 코드 이관/배포 전 |
| P1-TV-INSTALL | Discovery | Steam build ID와 게임 버전을 구분하고 실제 설치 검출 파일 및 버전 의미를 검증한다. 폴더/앱 manifest 존재만으로 DLC 활성·게임 버전을 확정하지 않는다. | 앱manifest·실제 버전 파일·환경 비교. 게임 버전 표기 수락 전 |
| P1-TV-LOG | Logging | 내부코드/표시 번역·발생/해결/중복 오류·보존·회전·내보내기·마스킹·기록 실패를 검사한다. 삭제/만료가 미해결 개수를 임의 감소시키지 않음. | 발생·재시도·해결 전후 로그/오류 상태. 로그 수락 전 |

## 538개 개별 적용

| 요구사항 | 적용 게이트 | 범위 처분 | 원문 조건 |
|---|---|---|---|
| ADV-001 | P1-TV-GAME | V1_PLAN | [MOD](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9): MODMETA-001\~002, MOD-001\~005, ADV-001\~004. ; - ADV-001: Mod Load Order. |
| ADV-002 | P1-TV-GAME, P1-TV-SOURCE | V1_PLAN | [MOD](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9): - ADV-002: Conflict Analyzer(동일 ID·동일 파일·동일 리소스·Override 가능성). |
| ADV-003 | P1-TV-PACKAGE, P1-TV-RESOURCE | V1_PLAN | [MOD](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9): - ADV-003: Skin / Palette 선택·병합·Export(파일 복사·파일명 충돌 규칙 필요). |
| ADV-004 | 게이트 제외 | V1_EXCLUDED | [MOD](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9): MB-01\~20 확정. 모드 관리 MOD-001\~005는 설치 모드 관리, 모드 생성은 제작 Workspace 구성·통합 담당. ADV-004는 CSET-013으로 연결. ; 모드 생성 상세 요구사항은 <mention url="https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351">SDD-MOD-BUILDER-001 — 모드 생성 요구사항 — v1.0</mention> 참조. ADV-004 게임 규칙 편집 및 미지원 데이터 보완은 <mention url="https://app.notion.com/p/42bc68f5db4c8186a208da78ac6c7d1d">SDD-CODEX-SETTING-001 — 도감 설정 요구사항 — v1.0</mention>에서 담당하며 실제 Override 가능성 검증 유지. MOD-001\~005 기존 모드 관리 책임 유지. ; - ADV-004: Game Settings Mod Generator: Animation Speed, Game Speed, Inventory/Bag, Quirk 확률 등 실제 Mod Override 가능 항목만 지원. |
| B-01 | P1-TV-SOURCE, P1-TV-CONFIG | V1_PLAN | Data Sources / 최초 실행 시 네 가지 데이터 출처 전체 선택. |
| B-02 | P1-TV-SOURCE, P1-TV-CONFIG | V1_PLAN | Data Sources / 마지막 적용 선택값 저장 및 재시작 시 복원. |
| B-03 | P1-TV-SOURCE, P1-TV-CONFIG | V1_PLAN | Data Sources / 전체 해제 허용. 빈 결과 및 출처 선택 안내 표시. |
| B-04 | P1-TV-SOURCE, P1-TV-CONFIG | V1_PLAN | Data Sources / 완료 버튼 클릭 시 일괄 적용. 취소 시 기존 적용값 유지. |
| B-05 | P1-TV-UI, P1-TV-WRITE | V1_PLAN | Workspace / 대표 상태 표시 우선순위: 오류 → 작업 진행 → 저장 필요 → 완료 → 대기. |
| B-06 | P1-TV-LOG | V1_PLAN | Error / 동일 오류 원인이 재검사 또는 관련 작업 성공으로 해소되었을 때 해결 처리. |
| B-07 | P1-TV-LOG | V1_PLAN | Error / 로그 삭제와 오류 해결 상태 분리. 로그 삭제만으로 미해결 오류 개수 감소하지 않음. |
| B-08 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | Back / 최근 방문 기록 최대 100개, 초과 시 가장 오래된 기록 제거. |
| B-09 | P1-TV-LINK | V1_PLAN | Back / 삭제된 데이터 상세 화면 대신 해당 목록 화면으로 이동. |
| CFG-01 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): 사용자 확정: AI 연동은 프로그램 전역 공통 기능. 기존 CFG-01\~08 유지, CFG-09 추가. 요구사항 원문은 <mention url="https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d">SDD-MCP-001 — 외부 AI 연동 요구사항 — v1.0</mention> MCP-001\~015/C01\~12/T01\~10을 참조하며 중복 ID를 생성하지 않는다. 기본 OFF, 연결 상태/재연결, Source/Workspace 범위, 조회 기본 허용, 도구 목록, 변경·삭제·덮어쓰기·Export 명시 승인, 로그 및 연결 테스트. 자체 AI 채팅 제외. 실제 전송/인증/승인 UI와 기술 검증 미완료. 기존 276개 집계는 CFG-01\~08 당시 집계로 보존. 공통 설계: <mention url="https://app.notion.com/p/42bc68f5db4c818fb930c7f3bee82241">프로젝트 공통 설계 (Common Design)</mention>. ; ## 2026-12-01 확정 — CFG-01 일반 설정 (G-01\~G-14) ; CFG-01\~08 기능 요구사항 방향 승인 완료. CFG-05 기존 추천안 37개, CFG-06 위임 설계 26개, CFG-07 위임 설계 22개, CFG-08 위임 설계 15개, 이번 추가 100개. 기존 메인 프레임 포함 누적 276개(51+14+32+27+52+37+26+22+15). 기술 검증/실제 UI 및 컴포넌트 배치/개별 Viewer 및 Workspace 상세 명세는 미완료. 기존 Master v1.1 Draft/미검증 유지. 다른 문서와의 전체 정합성 검토 및 별도 버전 문서화는 후속. 다음 작업: 공통 Viewer 요구사항 및 상세 설계 → 공통 UI 컴포넌트 → Figma 메인 프레임 와이어프레임 → 개별 Viewer 설계. ; [COM2](https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8): Toolbar T-01\~11, Sidebar S-01\~12, Home H-01\~09, StatusBar B-01\~09 및 CFG-01\~07 참조. 통합검색은 전체 문장·일치 강조·대분류 : 소분류·정확한 결과 이동; 번역 도구 검색 분리, 모드 관리 독립 출처 필터. 검색 설정 Q-01\~52 우선. Toolbar 즐겨찾기는 현재 페이지 등록, Sidebar 전용 화면은 전체/메뉴·화면/개별 데이터 탭; Pin과 Favorite는 구분. 등록된 동일 즐겨찾기 버튼 재클릭 시 해제하며 전용 목록과 상태를 동기화한다. Pin은 독립 유지. 언어 전환 즉시 반영, 상태 코드와 표시 문구 분리. 종료 시 미저장 확인, 저장 성공 후 종료. 설정 기본값/적용 정책은 Master CFG 참조. |
| CFG-02 | P1-TV-PATH | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): - 다음 작업: CFG-02 경로 설정. 공통 설정 전체 문서 대조 및 별도 문서 구조 정리는 후속 작업. ; ## 2026-12-01 확정 — CFG-02 경로 설정 (P-01\~P-32) ;  /  W-01  /  Workspace 경로는 CFG-02 단일 설정 참조, 기본 프로그램 폴더 Workspace/. 이 화면에서 경로 확인 및 경로 설정 이동  /  ;  /  LG-16  /  필터 결과/전체 로그 내보내기 TXT/CSV/JSON UTF-8, CFG-02 Export 경로 사용  /  ; RES-04: CFG-02/P07/P14/P18/P26 및 W01 기본 프로그램 폴더 Workspace/, Export/ 유지. ENV-06 local data boundary는 저장소 외부 실제 사용자 데이터 분리 및 %LOCALAPPDATA% 앱 데이터 후보로 해석; 기본 Workspace/Export 경로 변경 승인으로 간주하지 않는다. 사용자 지정 가능, 원본 네 출처 RO, Workspace/Export RW, 실제 경로 중첩 차단, 미존재 폴더 확인 후 생성. 설치 폴더 쓰기 불가 시 안내 및 경로 변경 후보, 자동 무단 fallback 금지 후보. 개발 저장소 실제 데이터 커밋 금지. 권한/경로 이동/실제 경로 검증 NOT\_RUN. ; [COM1](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee): SRC-001\~004는 CFG-02 P-01\~32를 참조한다. 원본 네 출처(사용자 커스텀 포함)는 읽기 전용, 편집은 Workspace Copy만 허용한다. 기존 User Custom 편집 가능 문구는 이 기준으로 대체한다. 동일 실제 경로 중복 방지, 권한·실경로·중첩 검증, 정상 출처 독립 사용, 오류 경로 의존 기능만 제한. Viewer는 공통 경로/Scanner/Index를 사용하며 개별 탐색 금지. 동일 data\_id 복수 출처 유지, RecordRef와 NAV-001\~006 설계 방향 참조. 게임 Override 미검증. ; [EDIT](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2): CFG Workspace W-01\~26 및 CFG-02 경로 정책 참조. 자동 저장은 복구용 초안, 명시 저장/완료/Export 구분. 저장 실패 시 dirty 및 마지막 정상본 보호. Main Content Import는 User Custom 보관→Workspace 편집→Index 갱신→이동, 기본 Skip+알림. 영웅 설정/스킨은 검증 Workspace 전달; 모드 생성은 복수 모드 통합·의존성·충돌·메타데이터, 데이터 파일 > 모드 내보내기는 Custom Mod 출력. 도구 > 내보내기는 PPTX/XLSX/DOCX/TXT 문서·데이터 출력(PDF 제외). 필수 오류/미확인 필수 규칙 출력 차단은 공통 설계 방향. 부분 실패 및 트랜잭션은 Plan. |
| CFG-03 | P1-TV-CONFIG, P1-TV-LOC2 | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): DDTools\_Source\_[0.2.0.zip](http://0.2.0.zip), [SkinPacker-main.zip](http://SkinPacker-main.zip) 및 각 분석 문서를 참고한다. 실제 알고리즘 추출·통합 및 실행 검증은 구현 단계에서 수행하고, 라이선스 및 재사용 조건 확인. GOG 탐색 범위, 필수 설치 판별 조건, 경로 이동 안전성, 쓰기 권한, 서비스 분리 단위는 기술 검증 대상. 서비스 후보: PathService, PathDiscoveryService, PathValidationService, PathSafetyService, SettingsService, DataSourceService, IndexService, WorkspaceService, ExportService. 기존 Master v1.1 Draft/미검증 유지. 다음 CFG-03 언어 설정. ; ## 2026-12-01 확정 — CFG-03 언어 설정 (L-01\~L-27) ; [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8): <mention url="https://app.notion.com/p/418c68f5db4c814c8d44ef3dd9312fad">REQ-LOC-001 — Localization 기능 요구사항 — v1.0</mention>의 LOC-001\~004 및 2026-11-26 UI 언어·영웅 이름 표시 기준을 유지한다. 프로그램 UI 언어와 게임 번역 파일은 분리한다. 표시값 누락 시 선택 언어 → 참조 언어 → 영어 → data\_id (CFG-03), Source/파일 표시, ID 보존, 사용자 검토 후 저장. 원본 읽기 전용, Workspace Copy 편집, Custom Mod Export. 기존 ID와 충돌하지 않도록 신규 기능은 LOC-005부터 부여한다(초안). |
| CFG-04 | P1-TV-SEARCH | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): LOC2/XML 파싱·생성, 실제 언어 ID 매핑, 게임 모드 로딩 및 번역 적용 우선순위, 프로그램 폴더 쓰기 권한 및 기본 파일 보호 방식. 서비스 후보: UILanguageService, LocalizationService, LanguageFileService, LocalizationParser, LocalizationIndex, SearchService, SettingsService, WorkspaceService. 명칭 및 분리 단위는 기술 설계에서 검증. 기존 Master v1.1 Draft/미검증 유지. 다음 CFG-04 검색 설정. ; ## 2026-12-01 확정 — CFG-04 검색 설정 (Q-01\~Q-52) |
| CFG-05 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): 통합검색/Viewer/즐겨찾기/번역/효과/버프/모드/로그 검색 범위 구분, 공통 엔진 사용 방향. 번역 도구의 독립 검색 및 모드 관리 독립 출처 필터 유지. Workspace는 작업 문맥에 따라 별도 조회. 설정 적용 버튼 정책 유지. 검색 수치 초기값은 성능 검증 대상. 후속 검증: SQLite FTS5 등 저장 기술, 한글 처리, Regex 시간 제한, 대량 모드 성능, DDTools 실제 알고리즘 재사용 범위, 유사 검색/자동완성, 서비스 분리 단위. 후보 SearchService, SearchQueryParser, SearchScopeResolver, SearchRankingService, SearchHistoryService, IndexService, FileChangeMonitor, LocalizationService, SettingsService. Master v1.1 Draft/미검증 유지. 다음 CFG-05 단축키 설정. ; ## 2026-12-01 확정 — CFG-05 단축키 설정 (K-01\~K-37) ; 사용자가 CFG-05\~08 추천사항의 설계 및 Notion 반영을 위임함. 기존 S-09\~10 유지. ; CFG-01\~08 기능 요구사항 방향 승인 완료. CFG-05 기존 추천안 37개, CFG-06 위임 설계 26개, CFG-07 위임 설계 22개, CFG-08 위임 설계 15개, 이번 추가 100개. 기존 메인 프레임 포함 누적 276개(51+14+32+27+52+37+26+22+15). 기술 검증/실제 UI 및 컴포넌트 배치/개별 Viewer 및 Workspace 상세 명세는 미완료. 기존 Master v1.1 Draft/미검증 유지. 다른 문서와의 전체 정합성 검토 및 별도 버전 문서화는 후속. 다음 작업: 공통 Viewer 요구사항 및 상세 설계 → 공통 UI 컴포넌트 → Figma 메인 프레임 와이어프레임 → 개별 Viewer 설계. |
| CFG-06 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): ## 2026-12-01 위임 승인 설계 — CFG-06 Workspace 설정 (W-01\~W-26) ; CFG-01\~08 기능 요구사항 방향 승인 완료. CFG-05 기존 추천안 37개, CFG-06 위임 설계 26개, CFG-07 위임 설계 22개, CFG-08 위임 설계 15개, 이번 추가 100개. 기존 메인 프레임 포함 누적 276개(51+14+32+27+52+37+26+22+15). 기술 검증/실제 UI 및 컴포넌트 배치/개별 Viewer 및 Workspace 상세 명세는 미완료. 기존 Master v1.1 Draft/미검증 유지. 다른 문서와의 전체 정합성 검토 및 별도 버전 문서화는 후속. 다음 작업: 공통 Viewer 요구사항 및 상세 설계 → 공통 UI 컴포넌트 → Figma 메인 프레임 와이어프레임 → 개별 Viewer 설계. |
| CFG-07 | P1-TV-LOG | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): ## 2026-12-01 위임 승인 설계 — CFG-07 로그 및 정보 (LG-01\~LG-22) ; CFG-01\~08 기능 요구사항 방향 승인 완료. CFG-05 기존 추천안 37개, CFG-06 위임 설계 26개, CFG-07 위임 설계 22개, CFG-08 위임 설계 15개, 이번 추가 100개. 기존 메인 프레임 포함 누적 276개(51+14+32+27+52+37+26+22+15). 기술 검증/실제 UI 및 컴포넌트 배치/개별 Viewer 및 Workspace 상세 명세는 미완료. 기존 Master v1.1 Draft/미검증 유지. 다른 문서와의 전체 정합성 검토 및 별도 버전 문서화는 후속. 다음 작업: 공통 Viewer 요구사항 및 상세 설계 → 공통 UI 컴포넌트 → Figma 메인 프레임 와이어프레임 → 개별 Viewer 설계. |
| CFG-08 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): ## 2026-12-01 위임 승인 설계 — CFG-08 외부 링크 (EL-01\~EL-15) ; CFG-01\~08 기능 요구사항 방향 승인 완료. CFG-05 기존 추천안 37개, CFG-06 위임 설계 26개, CFG-07 위임 설계 22개, CFG-08 위임 설계 15개, 이번 추가 100개. 기존 메인 프레임 포함 누적 276개(51+14+32+27+52+37+26+22+15). 기술 검증/실제 UI 및 컴포넌트 배치/개별 Viewer 및 Workspace 상세 명세는 미완료. 기존 Master v1.1 Draft/미검증 유지. 다른 문서와의 전체 정합성 검토 및 별도 버전 문서화는 후속. 다음 작업: 공통 Viewer 요구사항 및 상세 설계 → 공통 UI 컴포넌트 → Figma 메인 프레임 와이어프레임 → 개별 Viewer 설계. |
| CFG-09 | P1-TV-AUTH | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): ## 2026-12-03 — CFG-09 AI 연동 설정 ; 사용자 확정: AI 연동은 프로그램 전역 공통 기능. 기존 CFG-01\~08 유지, CFG-09 추가. 요구사항 원문은 <mention url="https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d">SDD-MCP-001 — 외부 AI 연동 요구사항 — v1.0</mention> MCP-001\~015/C01\~12/T01\~10을 참조하며 중복 ID를 생성하지 않는다. 기본 OFF, 연결 상태/재연결, Source/Workspace 범위, 조회 기본 허용, 도구 목록, 변경·삭제·덮어쓰기·Export 명시 승인, 로그 및 연결 테스트. 자체 AI 채팅 제외. 실제 전송/인증/승인 UI와 기술 검증 미완료. 기존 276개 집계는 CFG-01\~08 당시 집계로 보존. 공통 설계: <mention url="https://app.notion.com/p/42bc68f5db4c818fb930c7f3bee82241">프로젝트 공통 설계 (Common Design)</mention>. |
| CG-R01 | P1-TV-UI | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  CG-R01  /  내부 Program Guide / Help: 시작·Source 경로·Sidebar·검색/정렬/필터·Viewer·Workspace/Custom Mod·Import/복사·경로/오류·번역기·사용자 커스텀·단축키  /  해당 주제별 가이드 조회 가능  /  |
| CG-R02 | P1-TV-RESOURCE, P1-TV-LINK | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  CG-R02  /  화면/기능별 가이드 확장, 이미지/GIF/동영상/외부 링크 추가 가능  /  각 유형의 콘텐츠 추가 및 표시 지원  /  |
| CG-R03 | P1-TV-RESOURCE, P1-TV-CONFIG | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  CG-R03  /  사용자 프로그램 이미지 리소스 선택/교체, 사용자 UI 설정 저장 및 기본값 복원, 원본/사용자 리소스 분리  /  사용자 이미지 적용·저장·복원 후 배포 원본 불변  /  |
| CG-R04 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  CG-R04  /  Settings에서 사용자 단축키 전체 ON/OFF  /  OFF에서 등록된 사용자 단축키 실행 안 됨; OS/기본 편집 키 유지(K16)  /  |
| CG-R05 | P1-TV-CONFIG, P1-TV-LOC2 | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  CG-R05  /  언어 파일 등록/불러오기/목록/선택 및 원문·번역 결과 확인  /  UI 언어 파일은 최신 L01–12 JSON UTF-8 적용, 게임 번역은 L13–27 및 REQ-LOC-001 담당; TXT UI 형식은 이전 기록으로 보존  /  |
| CG-R06 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  CG-R06  /  즐겨찾기 메뉴/화면 및 개별 데이터, 전용 화면 전체/메뉴·화면/개별 데이터 탭, 재클릭 해제  /  T09/10 및 DEC-UI-002 유지; FAV004 원문 미확보로 임의 의미 부여 금지  /  |
| COM-X01 | P1-TV-PATH, P1-TV-SOURCE | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a): COM-X01\~12 및 NAV/VIEW-COM의 사용자 동작 기준 채택. 타입/서비스명은 설계 후보. 도감 CV-01\~15에 적용. 데이터 없음/탐색 실패/미지원/미검증 구분, 출처별 Pin 및 복귀 상태 유지. ;  /  COM-X01  /  Source/Scanner: 등록 경로, 상대 경로, DLC/feature/mode 문맥 보존  /  같은 이름의 파일이 다른 출처에 있어도 구분  /  |
| COM-X02 | P1-TV-SOURCE, P1-TV-GAME | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  COM-X02  /  Parser/Index: 원문 및 근거, 유형별 정규화, 오류 보존  /  미지원 필드를 추측하지 않고 부분 결과 표시  /  |
| COM-X03 | P1-TV-SOURCE | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  COM-X03  /  RecordRef: entity\_type, record\_id, data\_id, source, source\_mod\_id, revision 참조  /  동일 ID 복수 후보를 임의 병합하지 않음  /  |
| COM-X04 | P1-TV-GAME, P1-TV-LINK | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  COM-X04  /  Relation Index: 직접 관계, 역참조, 근거 및 사용자/AI 관계 분리  /  미확인 관계로 자동 이동하지 않음  /  |
| COM-X05 | P1-TV-LOC2 | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  COM-X05  /  Localization: 언어 선택, ID fallback, 원문/사용자 표시값 분리  /  번역 누락과 파싱 실패 구분  /  |
| COM-X06 | P1-TV-SEARCH, P1-TV-UI | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  COM-X06  /  검색/필터/정렬/Pin/Favorite 공통 동작  /  출처별 레코드 상태 유지, 화면별 필터 허용  /  |
| COM-X07 | P1-TV-LINK | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  COM-X07  /  NavigationService/RouteRegistry/NavigationContext  /  메뉴 재배치 후에도 정확한 레코드 이동 및 복귀 상태 복원  /  |
| COM-X08 | P1-TV-SOURCE, P1-TV-UI | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  COM-X08  /  공통 상세/설명/Raw/Related/FileRef 표시  /  데이터 없음, 오류, 미검증, 미지원 구분  /  |
| COM-X09 | P1-TV-WRITE, P1-TV-PACKAGE | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  COM-X09  /  Workspace/Validation/Export 공통 경계  /  원본 불변, 명시 승인 없는 덮어쓰기 금지, 필수 오류 출력 차단  /  |
| COM-X10 | P1-TV-AUTH | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  COM-X10  /  UI/MCP 동일 서비스 및 권한  /  MCP 기본 OFF, 조회와 변경 승인 분리, revision 충돌 거부  /  |
| COM-X11 | P1-TV-SOURCE | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  COM-X11  /  변경 감지 및 Index refresh  /  수정 대상만 재조회 가능한 구조, 오래된 결과 표시  /  |
| COM-X12 | P1-TV-LOG | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  COM-X12  /  검증 근거와 상태  /  폴더 확인/파일 파싱/엔진 동작/구현 테스트를 독립 기록  /  |
| EL-01 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 홈의 커뮤니티/모드/Patreon 그룹 및 사용자 정의 링크 지원 |
| EL-02 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 링크 고유 ID, 표시 이름, URL, 그룹, 활성 여부, 표시 순서, 기본/사용자 출처 관리 |
| EL-03 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 추가/수정/삭제/활성화/비활성화 및 순서 변경 |
| EL-04 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 기본 링크는 사용자 변경값 또는 숨김 상태로 관리, 배포 기본 리소스를 직접 수정하지 않음 |
| EL-05 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 언어별 기본 표시 이름/URL은 UI 언어 리소스에서 제공 |
| EL-06 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 사용자 재정의 > 현재 UI 언어 기본값 > 영어 기본값. 사용자 비활성/숨김은 최우선으로 유지하여 대체 링크가 다시 표시되지 않음 |
| EL-07 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 기본 URL은 사용자 제공 전까지 미등록, 유효 URL 없는 항목 홈에서 숨김 |
| EL-08 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 신규/변경 URL은 HTTP/HTTPS만 허용, 정상 URL 구조 검사. 파일/스크립트 등 다른 스킴 차단 |
| EL-09 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 사용자가 클릭할 때만 OS 기본 브라우저로 실행, 앱 실행 시 자동 접속하지 않음 |
| EL-10 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 링크 이름과 도메인/URL을 설정 및 Tooltip에서 확인 가능 |
| EL-11 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 연결 상태 확인은 선택적 수동 브라우저 열기로 수행, 네트워크 불통만으로 등록 차단하지 않음 |
| EL-12 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 브라우저 열기 실패 시 오류 안내, URL 복사 지원, 다른 기능 사용 유지 |
| EL-13 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | UI 언어 변경 및 언어 리소스 갱신에도 사용자 추가/변경/숨김/순서 유지 |
| EL-14 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 개별 기본 링크 재정의 초기화 또는 전체 기본값 복원. 사용자 링크 삭제 여부 별도 확인 |
| EL-15 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 적용 버튼으로 저장, 적용 전 취소 시 기존값 복원. 게임/모드 파일 변경 없음 |
| EXPORT-001 | P1-TV-WRITE, P1-TV-PACKAGE | V1_PLAN | [EDIT](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2): READ-001, WRITE-001, EXPORT-001, Import 충돌 상태, Excel/PowerPoint. ;  /  EXPORT-001  /  Workspace 변경 데이터  /  개별 데이터, Localization, 사용자 모드, Excel, PowerPoint Export  /  별도 결과 파일  /  ; - 기존 EXPORT-001의 Custom Mod 생성은 데이터 파일 > 모드 내보내기(Mod Export)로 구분하며 원본 보호 및 Workspace Copy 원칙을 유지한다. |
| FAV-001 | P1-TV-UI, P1-TV-CONFIG, P1-TV-LINK | V1_PLAN | [COM2](https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8): - FAV-001\~003: 메뉴·화면 및 개별 데이터 모두 등록 가능; 사이드바 즐겨찾기 클릭 시 전용 Main Content 화면. ; 사용자 지정 원문 구간 <mention url="https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8#424c68f5db4c81e998bcf7d9479b5aae">FAV-001~003: 메뉴·화면 및 개별 데이터 모두 등록 가능; 사이드바 즐겨찾기 클릭 시 전용 Main Content 화면.</mention> 재조회 결과 FAV-001\~003 다음에 FAV-005가 직접 이어진다. 문서 작성 시 번호 누락 가능성이 있으나 원래 FAV-004 기능 존재 여부는 입증되지 않았다. 기존 등록/해제·상태 동기화·전용 화면·3개 탭·통합 목록은 유지한다. FAV-004는 원문 미확보/번호 공백으로 기록하고 임의 기능 배정 또는 재번호화하지 않는다. REM-02 최종 처분은 사용자 확인 후 결정. |
| FAV-002 | P1-TV-UI, P1-TV-CONFIG, P1-TV-LINK | V1_PLAN | [COM2](https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8): - FAV-001\~003: 메뉴·화면 및 개별 데이터 모두 등록 가능; 사이드바 즐겨찾기 클릭 시 전용 Main Content 화면. ; 사용자 지정 원문 구간 <mention url="https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8#424c68f5db4c81e998bcf7d9479b5aae">FAV-001~003: 메뉴·화면 및 개별 데이터 모두 등록 가능; 사이드바 즐겨찾기 클릭 시 전용 Main Content 화면.</mention> 재조회 결과 FAV-001\~003 다음에 FAV-005가 직접 이어진다. 문서 작성 시 번호 누락 가능성이 있으나 원래 FAV-004 기능 존재 여부는 입증되지 않았다. 기존 등록/해제·상태 동기화·전용 화면·3개 탭·통합 목록은 유지한다. FAV-004는 원문 미확보/번호 공백으로 기록하고 임의 기능 배정 또는 재번호화하지 않는다. REM-02 최종 처분은 사용자 확인 후 결정. |
| FAV-003 | P1-TV-UI, P1-TV-CONFIG, P1-TV-LINK | V1_PLAN | [COM2](https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8): - FAV-001\~003: 메뉴·화면 및 개별 데이터 모두 등록 가능; 사이드바 즐겨찾기 클릭 시 전용 Main Content 화면. ; 사용자 지정 원문 구간 <mention url="https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8#424c68f5db4c81e998bcf7d9479b5aae">FAV-001~003: 메뉴·화면 및 개별 데이터 모두 등록 가능; 사이드바 즐겨찾기 클릭 시 전용 Main Content 화면.</mention> 재조회 결과 FAV-001\~003 다음에 FAV-005가 직접 이어진다. 문서 작성 시 번호 누락 가능성이 있으나 원래 FAV-004 기능 존재 여부는 입증되지 않았다. 기존 등록/해제·상태 동기화·전용 화면·3개 탭·통합 목록은 유지한다. FAV-004는 원문 미확보/번호 공백으로 기록하고 임의 기능 배정 또는 재번호화하지 않는다. REM-02 최종 처분은 사용자 확인 후 결정. |
| FAV-004 | 게이트 제외 | NUMBER_GAP | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): ## FAV-004 최종 처분 ; 2026-12-04 사용자 결정: FAV-004는 원래 없는 번호 공백으로 처리. 복원 대상 제외, FAV-005 및 기존 기능 유지, 재번호화 금지. RES-07 종료(사용자 처분, 원문 복원 아님). RES-06 HERO-VIS 개별 원문 및 전체 기능 보존 검사는 계속. ; [COM2](https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8): ## 2026-12-04 — FAV-004 번호 누락 재확인 ; 사용자 지정 원문 구간 <mention url="https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8#424c68f5db4c81e998bcf7d9479b5aae">FAV-001~003: 메뉴·화면 및 개별 데이터 모두 등록 가능; 사이드바 즐겨찾기 클릭 시 전용 Main Content 화면.</mention> 재조회 결과 FAV-001\~003 다음에 FAV-005가 직접 이어진다. 문서 작성 시 번호 누락 가능성이 있으나 원래 FAV-004 기능 존재 여부는 입증되지 않았다. 기존 등록/해제·상태 동기화·전용 화면·3개 탭·통합 목록은 유지한다. FAV-004는 원문 미확보/번호 공백으로 기록하고 임의 기능 배정 또는 재번호화하지 않는다. REM-02 최종 처분은 사용자 확인 후 결정. ; ## FAV-004 최종 처분 ; 2026-12-04 사용자 결정: FAV-004는 원래 없는 번호 공백으로 처리. 복원 대상 제외, FAV-005 및 기존 기능 유지, 재번호화 금지. RES-07 종료(사용자 처분, 원문 복원 아님). RES-06 HERO-VIS 개별 원문 및 전체 기능 보존 검사는 계속. |
| FAV-005 | P1-TV-UI, P1-TV-CONFIG, P1-TV-LINK | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): 2026-12-04 사용자 결정: FAV-004는 원래 없는 번호 공백으로 처리. 복원 대상 제외, FAV-005 및 기존 기능 유지, 재번호화 금지. RES-07 종료(사용자 처분, 원문 복원 아님). RES-06 HERO-VIS 개별 원문 및 전체 기능 보존 검사는 계속. ; [COM2](https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8): - FAV-005: B안 확정 — 전체 / 메뉴·화면 / 개별 데이터 탭 완전 분리. 전체 탭은 하나의 통합 목록. ; 사용자 지정 원문 구간 <mention url="https://app.notion.com/p/418c68f5db4c81368988e0e6378cd8a8#424c68f5db4c81e998bcf7d9479b5aae">FAV-001~003: 메뉴·화면 및 개별 데이터 모두 등록 가능; 사이드바 즐겨찾기 클릭 시 전용 Main Content 화면.</mention> 재조회 결과 FAV-001\~003 다음에 FAV-005가 직접 이어진다. 문서 작성 시 번호 누락 가능성이 있으나 원래 FAV-004 기능 존재 여부는 입증되지 않았다. 기존 등록/해제·상태 동기화·전용 화면·3개 탭·통합 목록은 유지한다. FAV-004는 원문 미확보/번호 공백으로 기록하고 임의 기능 배정 또는 재번호화하지 않는다. REM-02 최종 처분은 사용자 확인 후 결정. ; 2026-12-04 사용자 결정: FAV-004는 원래 없는 번호 공백으로 처리. 복원 대상 제외, FAV-005 및 기존 기능 유지, 재번호화 금지. RES-07 종료(사용자 처분, 원문 복원 아님). RES-06 HERO-VIS 개별 원문 및 전체 기능 보존 검사는 계속. |
| G-01 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 테마 / 밝은 테마 / 어두운 테마 / 시스템 선택 |
| G-02 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 기본 테마 / 어두운 테마 |
| G-03 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 테마 적용 / 변경 즉시 화면 반영, 적용 버튼으로 영구 저장 |
| G-04 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 시작 화면 / 기본 홈, 설정에서 홈 / 마지막 화면 선택 |
| G-05 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 창 상태 / 마지막 창 크기 및 위치 유지, 기억 기본 활성화 |
| G-06 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 최대화 / 마지막 최대화 상태 유지, 기억 기본 활성화 |
| G-07 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 화면 변경 / 모니터 및 해상도 변경 시 화면 영역에 맞춰 자동 보정 |
| G-08 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | UI 배율 / 80\~150%, 10% 단위 선택 |
| G-09 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 기본 배율 / 100% |
| G-10 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | UI 애니메이션 / 메뉴 전환 애니메이션 활성화/비활성화 선택, 기본 활성화 |
| G-11 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 효과음 / 프로그램 효과음 활성화/비활성화 선택, 기본 비활성화. 게임 사운드 및 영상 재생 설정과 분리 |
| G-12 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 설정 저장 / 적용 버튼 클릭 시 영구 저장 |
| G-13 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 초기화 / 현재 설정 분류 또는 전체 설정 기본값 복원 |
| G-14 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 설정 손상 / 정상 백업 복원, 불가능하면 기본값 적용 |
| H-01 | P1-TV-RESOURCE | V1_PLAN | 메인 이미지 / 사용자 제공 야영지 이미지, 영웅 캐릭터 제외. PNG/JPG/WebP 지원, 내부 이미지 리소스에서 교체 가능, 기본 정적 이미지. 누락·로드 실패 시 기본 배경, 실패 로그 기록. 실제 파일 제공 대기. |
| H-02 | P1-TV-UI, P1-TV-RESOURCE | V1_PLAN | 이미지 비율 / Contain 방식, 원본 비율 유지, 잘림·강제 변형 금지, 남는 공간은 배경색 처리. 최대 높이는 와이어프레임에서 결정. |
| H-03 | P1-TV-INSTALL | V1_PLAN | 게임 버전 / 등록 게임 경로와 실제 설치 파일 검증 기반 검출. 프로그램 버전 및 Steam Build ID와 구분. 실제 검출 파일·파싱 방식은 분석 후 확정. |
| H-04 | P1-TV-SOURCE, P1-TV-PATH | V1_PLAN | 모드 식별 / 출처와 고유 ID 기준 식별. Local Mods 내부 ID, Steam Workshop ID, User Custom Mod ID, Workspace Project ID 사용 방향. 동일 실제 경로 중복 등록은 1회 집계. 구체적 ID 구조 검증 필요. |
| H-05 | P1-TV-WRITE, P1-TV-PACKAGE | V1_PLAN | 완료 집계 / 프로젝트별 최초 성공 Export 기준 1회 집계. 재Export 성공·실패로 완료 수 증가하지 않음. |
| H-06 | P1-TV-WRITE | V1_PLAN | 완료 유지 / 결과물 삭제 및 후속 수정에도 완료 상태 유지. 프로젝트 자체 삭제 시 완료 집계 제외. 결과물 존재 여부 별도 관리. |
| H-07 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 외부 링크 / 사용자 제공 기본 URL 및 사용자 추가·수정·삭제, 활성화, 표시 순서 변경 지원. HTTP/HTTPS 검증, OS 기본 브라우저 실행, 미등록 URL 숨김. |
| H-08 | P1-TV-LINK, P1-TV-CONFIG | V1_PLAN | 언어별 링크 / 프로그램 언어 파일에서 언어별 기본 링크 관리, 사용자 변경·추가 링크는 별도 사용자 설정에 보존. 사용자 설정 → 현재 언어 → 기본 영어 → 유효 링크 없으면 숨김. |
| H-09 | P1-TV-UI | V1_PLAN | 화면 배치 / 컴포넌트 및 정보 우선순위 정의, 실제 이미지·카드·경로 위치는 와이어프레임 단계에서 확정. |
| HB-001 | P1-TV-GAME | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-001  /  기본정보  /  뷰어 REQ-HERO-020, 구성 HB-001, 카드 HC-004\~005  /  대응  /  ; [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-001  /  영웅 ID·출처·레벨·장비  /  기본 스탯 조회 및 레벨·무기·방어구 단계 가상 변경  /  Max HP, DMG, Protection, DODGE, SPD, ACC, CRIT, Virtue Chance 및 Stun, Debuff, Move, Blight, Disease, Bleed, Deathblow, Trap 저항력 표시; 레벨·무기·방어구 단계 구분  /  P0  /  ; - <b>HB-001·002·005·006·007 실파일 입력.</b> 노상강도 무기 코드 <code>0</code>의 금화 750 및 대장간 선행 조건, 성녀 <code>divine_grace</code> 레벨 0의 원본 회복값 <code>4 5</code>, Shieldbreaker <code>Block Guard</code>→<code>block_guard</code>를 대조했다. 비용·기본값과 계산 결과를 구분한다. 장신구 세트, 실제 전투 계산, 세이브 추출은 후속 검증 항목이다. <mention url="https://app.notion.com/p/418c68f5db4c813d9fb7ddcec37d12e0">DATA-002 — 게임 파일 구조 및 Parser 입력 — v1.0</mention> ;  /  HERO-001  /  HB-001  /    /  |
| HB-002 | P1-TV-GAME | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-002  /  Skill  /  구성 HB-002, 뷰어 REQ-HERO-040\~043/HV-RANGE-001\~003  /  대응  /  ; [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-002  /  전투·야영 스킬 및 레벨  /  스킬 선택·레벨 가상 변경 및 조건 조회  /  전투 스킬 사용 가능 아군 1\~4열, 아군/적군 대상 위치, 단일·다중·자신·무작위 등 실제 대상 유형과 레벨 표시; 야영 스킬은 별도 실제 사용 조건 표시  /  P0  /  ;  /  HERO-002  /  HB-002  /    /  |
| HB-003 | P1-TV-GAME | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-003  /  전용 장신구  /  구성 HB-003  /  대응  /  ; [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-003  /  장신구 및 클래스 조건  /  일반·전용 장신구 가상 장착  /  전용 조건·효과·관련 링크 표시  /  P0  /  ;  /  HERO-003  /  HB-003  /    /  ;  /  HB-003\~005의 장신구·세트·기벽·질병·효과는 가상 구성에서 변경·적용·해제하며 원본 불변. HB-009 P0은 모드 구조 기반이며 실제 세이브 추출 HB-010은 P1. 모든 AC 미검증. 기술 검증 및 상세 설계는 Plan 인계.  /    /    /  |
| HB-004 | P1-TV-GAME | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-004  /  세트  /  구성 HB-004  /  대응  /  ; [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-004  /  장신구 세트  /  세트 조건 판정  /  세트 충족 여부 및 효과 표시  /  P0  /  ;  /  HERO-004  /  HB-004  /    /  |
| HB-005 | P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-005  /  기벽·질병·효과·스킬  /  가상 적용 및 효과 구분  /  현재 적용 효과와 부여 가능 효과 분리; 기절·출혈·중독·표식·이동 등 표시  /  P0  /  |
| HB-006 | P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-006  /  기본 스탯 및 가상 구성  /  검증된 조건·효과 기반 계산  /  기본값·최종값 구분, 영웅 뷰어에 최종값·스킬 범위·대상 유형 전달; 미검증 값 명시  /  P0  /  |
| HB-007 | P1-TV-GAME, P1-TV-LINK | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-007  /  건물·영웅·기벽·효과  /  관련 건물 조회  /  장비/스킬 강화·치료·스트레스 해소, 이용 제한·비용·회복량·조건 중 근거 있는 값 및 링크  /  P1  /  |
| HB-008 | P1-TV-UI, P1-TV-LINK | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-008  /  전역/화면별 설정·Hover·클릭  /  설명 토글·짧은/상세 설명·Pin·ESC  /  화면별 설정 우선; Hover 이탈 닫힘, Pin 유지, ESC 닫힘, OFF에서도 클릭 상세 및 관련 링크; 존재하는 수치·조건·지속·범위·출처 표시  /  P1  /  |
| HB-009 | P1-TV-UI, P1-TV-SAVE | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-009  /  기본/사용자/세이브 모드  /  모드 선택 및 슬롯→클래스→캐릭터 선택  /  동일 클래스 복수 캐릭터 Dropdown, 이름·레벨 및 고유 ID 구분; 별도 사이드바 없음  /  P0  /  ;  /  HB-003\~005의 장신구·세트·기벽·질병·효과는 가상 구성에서 변경·적용·해제하며 원본 불변. HB-009 P0은 모드 구조 기반이며 실제 세이브 추출 HB-010은 P1. 모든 AC 미검증. 기술 검증 및 상세 설계는 Plan 인계.  /    /    /  |
| HB-010 | P1-TV-SAVE, P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-010  /  세이브 및 게임/모드 정의  /  읽기 전용 조회·가상 복사  /  이름·ID·클래스·레벨·XP·HP·스트레스·장비·스킬·장신구·기벽·질병·효과·스킨·특수 상태 중 추출 가능한 값; 저장값/계산값 구분, 원본 불변, 뷰어 전달  /  P1  /  ;  /  HB-003\~005의 장신구·세트·기벽·질병·효과는 가상 구성에서 변경·적용·해제하며 원본 불변. HB-009 P0은 모드 구조 기반이며 실제 세이브 추출 HB-010은 P1. 모든 AC 미검증. 기술 검증 및 상세 설계는 Plan 인계.  /    /    /  |
| HB-U01 | P1-TV-UI, P1-TV-CONFIG, P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-U01  /  초기 추천표·원본 정보·분석·사용자 선택  /  딜러/탱커(보호)/힐러/스트레스 힐러/서포터(기절·표식·도트) 복수 분류  /  주력·보조·추천 배치 표시, 화면 하단 사용자 역할군 해시태그 지정·저장·재조회; 추천과 공식 원본 구분  /  P1  /  ; 사용자 승인: REV-01\~09 및 기능별 우선순위. HB-011은 HB-U01/U02 및 SM-001\~012로 통합한다. HB-C04/05/07, HC-C03 결정은 현행 명세에 포함한다.<br />특수 메커니즘 전체 P2 확정. 조회와 시뮬레이션 지원 범위를 분리하고 실제 근거만 사용한다. 일반 효과·특수 이벤트와 구분한다. ;  /  HERO-010  /  HB-U01/U02, SM-001\~012  /    /  ; [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc): RES-01/02/03: 공용 Effect/Buff는 v1 지원 공통 편집기 재사용, 도감 설정 강제 이동 금지. 미지원 이슈는 문맥 유지 및 안내. HSET-001 실제 모드 메타데이터 편집은 Workspace에서만; Build HB-U01/U02 사용자 역할군/태그 관리는 가상 구성/프로그램 데이터로 분리. 세부 필드 및 저장 계약은 Plan.<br />기존 원문 및 승인 이력 보존. 구현/검증 완료 아님. |
| HB-U02 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-U02  /  원본·분석·사용자 태그  /  출처별 분류 및 사용자 태그 관리  /  원본 불변, 사용자 태그 추가·수정·삭제·저장, 분석 태그 구분  /  P1  /  |
| HB-U03 | P1-TV-WRITE, P1-TV-SAVE | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-U03  /  기본 또는 세이브 복사 구성  /  기벽·질병·장신구·장비·스킬·효과·특수 상태 등 가상 구성 저장/불러오기/복사/삭제/공유  /  복수 독립 구성 관리; 공유 Import/Export 및 누락 의존성 표시; Custom Mod와 구분  /  P1  /  |
| HB-U04 | P1-TV-UI, P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-U04  /  동일 영웅의 두 구성  /  기본↔사용자 및 사용자↔사용자 구성 비교  /  능력치·저항력·장비·스킬·장신구·기벽·질병·효과 및 차이 표시  /  P1  /  |
| HB-U05 | P1-TV-UI, P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HB-U05  /  가상 구성 및 직접 수치 입력  /  일반 계산 모드와 별도 직접 변경 모드  /  정상 계산값과 직접 변경값 구분, 직접 변경값 초기화 및 정상 계산 모드 복귀 가능, 원본·실제 모드 불변  /  P1  /  |
| HC-001 | P1-TV-UI | V1_PLAN | [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1): 사용자가 추천사항 자동 적용을 위임함에 따라 아래 정책을 영웅 목록·카드 범위에서 채택한다. 기존 HL-001\~008, HC-001\~007 유지. 아래 결정은 본문 이전 초안·후보·미확정 기록보다 우선하며 다른 Viewer의 공통 정책까지 확정하지 않는다. ;  /  D-10  /  HC-001\~003  /  이름 체크 시 현재 카드 이름 강조 및 배경 표시 활성화. 이후 배경 토글로 독립 숨김 가능. 이름 해제 시 강조 제거, 다른 카드에 전파 금지. 이름·이미지·경로 표시 독립 유지.  /  ;  /  HC-001\~003  /  현재 카드 한정 강조, 배경 fallback 및 독립 표시 토글  /  ;  /  HC-001  /  선택 영웅  /  큰 상세 팝업. 이름 체크 시 강조 효과 및 Card 배경 표시, 현재 열린 카드에만 적용  /  ;  /  HC-001\~005  /  영웅 카드  /  표시 토글·강조  /  배경 fallback, 현재 카드만 강조, 스탯 8종·저항력 4×2  /  미검증  /  |
| HC-002 | P1-TV-RESOURCE | V1_PLAN | [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1):  /  D-08  /  HL-002, HC-002  /  서 있는 이미지→Hero Viewer 렌더→공통 대체 이미지 순. 실패 안내 및 다른 데이터 조회 유지. 카드 배경은 guild header→기본 배경.  /  ;  /  HC-002  /  이미지 리소스  /  \{HeroID\}\_guild\_header.png 배경, 없으면 기본 배경  /  |
| HC-003 | P1-TV-UI | V1_PLAN | [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1):  /  HC-003  /  표시 설정  /  영웅 이름, 배경, 이미지, 경로 각각 표시 토글  /  |
| HC-004 | P1-TV-GAME | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-001  /  기본정보  /  뷰어 REQ-HERO-020, 구성 HB-001, 카드 HC-004\~005  /  대응  /  ; [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1):  /  HC-004\~005  /  기존 능력치 8종 및 저항력 8종 아이콘 4×2, 누락값은 미확인 표시  /  ;  /  HC-004  /  기본 능력치  /  Max HP, DMG, Protection, DODGE, SPD, ACC, CRIT, Virtue Chance  /  |
| HC-005 | P1-TV-GAME | V1_PLAN | [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1):  /  HC-005  /  저항력  /  Stun, Debuff, Move, Blight, Disease, Bleed, Deathblow, Trap. 아이콘 포함 4×2  /  |
| HC-006 | P1-TV-LINK | V1_PLAN | [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1):  /  D-11  /  HC-006  /  기존 Custom 바로가기를 영웅 설정으로 연결. 영웅 뷰어·구성·도감·스킨·설정 모두 선택 레코드 및 출처 유지. 미구현 목적지는 비활성화하고 안내. 복귀 시 검색·필터·정렬·보기 모드·스크롤·선택 상태 복원.  /  ;  /  HC-006  /  5개 목적지의 선택 레코드·출처 유지, 미구현 안내, 이전 상태 복원  /  ;  /  HC-006  /  바로가기  /  영웅 뷰어, 영웅 구성, 영웅 도감, 영웅 스킨. 선택 영웅 식별 유지. 기존 Custom 이동의 영웅 설정 연결 여부는 검토  /  ; - HC-006: 기존 Custom 바로가기를 영웅 설정으로 연결하는 후보를 명시한다. 선택 Hero ID와 Source를 유지한다. ;  /  HC-006  /  선택 카드  /  확정 바로가기 실행  /  Hero ID·Source 유지 및 공통 복귀  /  미검증  /  ;  /  HC-006\~007 후보  /  설정 이동·복사 연동  /  설정 호출  /  승인 후 대상·출처·Workspace 유지  /  미검증  /  |
| HC-007 | P1-TV-WRITE, P1-TV-PATH | V1_PLAN | [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1):  /  D-12  /  HC-007  /  전체 모드 또는 해당 영웅 관련 파일 및 확인된 필수 의존 파일 복사 선택. 복사 전 목록·출처·대상·누락 의존성 표시. Base Game 전체 복사는 제공하지 않고 관련 파일 복사만 허용. 추측 의존성 복사 금지. 성공 시 Workspace 영웅 설정으로 연결, 미구현 시 복사 결과 표시.  /  ;  /  D-13  /  HC-007  /  기본 기존 파일 유지·신규 충돌 파일 Skip·결과 통지. 명시 승인 없는 덮어쓰기 금지. 성공·Skip·실패 구분 및 실패 파일 재시도 제공. 원본 불변, Export 별도 실행.  /  ;  /  HC-007  /  복사 범위 미리보기, 기본 Skip, 결과 보고, 설정 연동, 원본 불변  /  ;  /  HC-007  /  복사 요청  /  선택 창에서 해당 Hero 전체 모드 복사 또는 Hero 관련 파일만 복사. 원본 읽기 전용, Workspace Copy 편집 및 Export 원칙 유지  /  ; - HC-007: 전체 모드/관련 파일 복사 결과를 Workspace에서 영웅 설정으로 전달하는 흐름을 후보로 기록한다. 복사 범위·충돌 처리·실패 시 복귀는 Plan 및 Test에서 구체화한다. ;  /  HC-007  /  전체/관련 파일 복사 선택  /  Workspace 복사  /  두 범위 구분 및 원본 불변  /  미검증  /  |
| HD-001 | P1-TV-LOC2 | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-006  /  대사  /  도감 HD-001, 설정 HSET-009 후보  /  대응  /  ; [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7):  /  HD-001  /  상황별 대사·언어·기본 이름  /  전투·야영·상호작용·이동·소개·강화 대사 조회·검색  /  기본 이름(클래스) 표시, 두 이름 별도 데이터 및 현재 언어 적용; 작성·번역·수정은 설정  /  P0  /  ;  /  HERO-006  /  HD-001  /  |
| HD-002 | P1-TV-GAME, P1-TV-LINK | V1_PLAN | [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7):  /  HD-002  /  스토리·일지·배경 자료  /  근거 있는 배경 및 일지 조회  /  관련 콘텐츠 설명 및 링크; 영웅 간 기본 관계 생성 없음  /  P0  /  |
| HD-003 | P1-TV-GAME, P1-TV-LOC2 | V1_PLAN | [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7):  /  HD-003  /  파티 정의·영웅 ID  /  해당 영웅 포함 파티 조회  /  실제 파티 이름 및 구성원, 뷰어 매칭/설정 편집 연동  /  P1  /  |
| HD-004 | P1-TV-GAME, P1-TV-LINK | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-005  /  이벤트  /  도감 HD-004\~005, 설정 HSET-CORE-004  /  대응  /  ; [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7):  /  HD-004  /  전용 마을 이벤트·건물  /  영입 등 마을 이벤트 및 관련 건물 조회  /  이벤트 이름·설명·발동·진행·결과·보상 중 근거 있는 값, 건물 설명과 링크, 구성과 동일 원본 참조  /  P1  /  ;  /  HERO-005  /  HD-004/005  /  |
| HD-005 | P1-TV-GAME, P1-TV-LINK | V1_PLAN | [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7):  /  HD-005  /  전용 특수 이벤트  /  야영·전투·던전 이벤트를 별도 영역으로 조회  /  이름·설명·발동·진행·결과·보상 중 근거 있는 값 및 관련 링크; 특수 메커니즘과 구분  /  P1  /  |
| HD-006 | P1-TV-SOURCE, P1-TV-UI | V1_PLAN | [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7):  /  HD-006  /  이벤트 탐색 결과  /  존재·미존재·실패 구분  /  미존재 영역 숨김, 탐색 실패 별도 표시; 원본·모드 동일 기준  /  P0  /  |
| HD-007 | P1-TV-GAME, P1-TV-LINK | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-009  /  전용 몬스터  /  도감 HD-007  /  대응  /  ; [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7):  /  HD-007  /  전용/관련 데이터 참조  /  더보기 유형별 요약  /  몬스터·보스·인카운터·일지·퀘스트·버프/디버프·효과·아이템·장신구·기벽·질병 등 이름·짧은 요약·링크; 상세 편집 없음  /  P1  /  ;  /  HERO-009  /  HD-007  /  |
| HD-U01 | P1-TV-RESOURCE, P1-TV-WRITE | V1_PLAN | [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7):  /  HD-U01  /  공식 배경 만화 사용자 업로드 또는 지정 폴더 영웅이름.cartoon  /  영웅 매칭 후 내부 저장된 자료 조회  /  등록된 해당 영웅 만화만 표시; 미등록/불일치 구분; 외부 경로 참조 제외; 등록·수정·삭제 설정 담당  /  P1  /  |
| HD-U02 | P1-TV-UI, P1-TV-WRITE | V1_PLAN | [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7): HD-U02 사용자 관계 관리 기능은 영웅 설정 담당으로 권장 처리 확정. 영웅 도감 읽기 전용, 등록·수정·삭제는 사용자 관계만 대상으로 하며 공식 원본 불변. 구체 UI 위치 Plan. 기존 HD 우선순위 유지. ;  /  HD-U02  /  사용자가 등록한 영웅 관계  /  공식·데이터·분석·사용자 유형과 근거·설명 연결  /  기본 관계 및 자동 추론 없음; 등록 관계만 표시, 없으면 조회 영역 숨김; 사용자 관계 추가·수정·삭제 지원, 담당 화면은 Plan  /  P1  /  ; [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc): HD-U02 연동: 사용자 등록 관계의 추가·수정·삭제 담당. 공식 관계 및 원본 불변, 근거/유형 구분. 공통 Effect 편집은 도감 설정, 영웅 전용 연결/편집은 영웅 설정, 동일 공통 편집 기능 재사용. |
| HD-U03 | P1-TV-GAME, P1-TV-LINK | V1_PLAN | [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7):  /  HD-U03  /  콘텐츠 연결 근거  /  전용/관련 콘텐츠 분류  /  근거·유형·요약·링크 표시, 동일 모드 포함만으로 판정 금지; 영웅 간 관계와 별개  /  P2  /  ;  /  HD-U03, HD-U04, SM-010은 P2 확정. P1 더보기는 기본 관련 데이터 참조로 제공하고 전용/관련 분류 확장은 P2에서 구현한다. SM-010은 구성의 동일 요구사항을 참조하는 연동이며 독립 중복 구현하지 않는다. 모든 AC 미검증. 기술 검증 및 상세 설계는 Plan 인계.  /    /  |
| HD-U04 | P1-TV-UI | V1_PLAN | [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7):  /  HD-U04  /  등록 관계·조회 방식  /  목록 기본 및 관계도 추가 조회  /  동일 등록 관계 데이터 표시, 자동 생성 없음  /  P2  /  ;  /  HD-U03, HD-U04, SM-010은 P2 확정. P1 더보기는 기본 관련 데이터 참조로 제공하고 전용/관련 분류 확장은 P2에서 구현한다. SM-010은 구성의 동일 요구사항을 참조하는 연동이며 독립 중복 구현하지 않는다. 모든 AC 미검증. 기술 검증 및 상세 설계는 Plan 인계.  /    /  |
| HERO-001 | P1-TV-GAME | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049): 추천 역할군·특수 메커니즘·태그의 담당 위치 및 자동 관계 분석 범위는 검토. 기존 HERO-001\~010, HERO-VIS-001\~005의 세부 ID 매핑은 원본 대조 필요. 기존 문서와 SDD 문서는 승인 전 폐기하지 않는다. ; 후속 문서 정리: HERO-001\~010 및 HERO-VIS-001\~005의 원본별 ID 매핑, 승인 후 기준 문서 지정, 개별 ID 수락 기준 및 구현 우선순위 정리. 정확한 원본 ID 대조 없이 매핑을 확정하지 않는다. Phase 1과 후속 범위 구분 유지. ;  /  HERO-001  /  기본정보  /  뷰어 REQ-HERO-020, 구성 HB-001, 카드 HC-004\~005  /  대응  /  ; [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c): 영웅 구성(03)은 기본/사용자/세이브 기반 가상 구성, 능력치·스킬·효과·조건 확인 및 비교를 제공한다. 실제 모드 편집은 제외한다. 2026-12-02 사용자 승인으로 확정한 Specify 기준 문서다.<br />근거: <mention url="https://app.notion.com/p/42ac68f5db4c81d2a202d4406c6829a9">REQ-HERO-BUILD-001 — 영웅 구성 요구사항 — v1.0</mention>, <mention url="https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049">REQ-HERO-001 — 영웅 공통 요구사항 — v1.1</mention>. 기존 HERO-001\~004, HERO-010 대응은 공통 문서의 추적 매핑을 참조한다. ;  /  HERO-001  /  HB-001  /    /  |
| HERO-002 | P1-TV-GAME | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-002  /  Skill  /  구성 HB-002, 뷰어 REQ-HERO-040\~043/HV-RANGE-001\~003  /  대응  /  ; [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HERO-002  /  HB-002  /    /  |
| HERO-003 | P1-TV-GAME | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-003  /  전용 장신구  /  구성 HB-003  /  대응  /  ; [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HERO-003  /  HB-003  /    /  |
| HERO-004 | P1-TV-GAME | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-004  /  세트  /  구성 HB-004  /  대응  /  ; [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  HERO-004  /  HB-004  /    /  |
| HERO-005 | P1-TV-GAME | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-005  /  이벤트  /  도감 HD-004\~005, 설정 HSET-CORE-004  /  대응  /  ; [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7): 영웅 도감(04)은 선택 영웅의 배경·대사·일지·파티·이벤트·전용/관련 콘텐츠 조회와 사용자 등록 관계 조회를 제공한다. 대분류 도감과 별도다. 2026-12-02 사용자 승인으로 확정한 Specify 기준 문서다.<br />근거: <mention url="https://app.notion.com/p/42ac68f5db4c81cc892ad4cc53d222b7">REQ-HERO-CODEX-001 — 영웅 도감 요구사항 — v1.0</mention>, <mention url="https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049">REQ-HERO-001 — 영웅 공통 요구사항 — v1.1</mention>. 기존 HERO-005/006/009 대응은 공통 문서의 추적 매핑 참조. ;  /  HERO-005  /  HD-004/005  /  |
| HERO-006 | P1-TV-LOC2 | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-006  /  대사  /  도감 HD-001, 설정 HSET-009 후보  /  대응  /  ; [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7):  /  HERO-006  /  HD-001  /  |
| HERO-007 | P1-TV-RESOURCE | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-007  /  Skin  /  스킨 HS-01, 뷰어 REQ-HERO-030\~033  /  대응  /  |
| HERO-008 | P1-TV-PACKAGE, P1-TV-RESOURCE | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-008  /  Skin 적용  /  스킨 HS-06\~07/20, 뷰어 REQ-HERO-031/050  /  대응  /  |
| HERO-009 | P1-TV-GAME | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-009  /  전용 몬스터  /  도감 HD-007  /  대응  /  ; [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7):  /  HERO-009  /  HD-007  /  |
| HERO-010 | P1-TV-GAME, P1-TV-CONFIG | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-010  /  역할군 메타  /  구성 HB-011 후보, 설정 HSET-001 후보  /  담당 미확정  /  ; HERO-VIS-001, 002, 003, 004, 005 각각의 정확한 원문 기능은 현재 확인한 원본 요약에 없으므로 개별 매핑 보류. 임의 순번 배정 금지. Vector Overlay Phase 1 제외 유지. HERO-010의 담당 위치는 승인 필요. HSET 세부 편집 후보는 조회 요구와 별도 승인. ; [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c): 영웅 구성(03)은 기본/사용자/세이브 기반 가상 구성, 능력치·스킬·효과·조건 확인 및 비교를 제공한다. 실제 모드 편집은 제외한다. 2026-12-02 사용자 승인으로 확정한 Specify 기준 문서다.<br />근거: <mention url="https://app.notion.com/p/42ac68f5db4c81d2a202d4406c6829a9">REQ-HERO-BUILD-001 — 영웅 구성 요구사항 — v1.0</mention>, <mention url="https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049">REQ-HERO-001 — 영웅 공통 요구사항 — v1.1</mention>. 기존 HERO-001\~004, HERO-010 대응은 공통 문서의 추적 매핑을 참조한다. ;  /  HERO-010  /  HB-U01/U02, SM-001\~012  /    /  ; [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7):  /  HERO-010 관련 특수 메커니즘  /  SM-010 (구성 공통 참조)  /  |
| HL-001 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1): 사용자가 추천사항 자동 적용을 위임함에 따라 아래 정책을 영웅 목록·카드 범위에서 채택한다. 기존 HL-001\~008, HC-001\~007 유지. 아래 결정은 본문 이전 초안·후보·미확정 기록보다 우선하며 다른 Viewer의 공통 정책까지 확정하지 않는다. ;  /  D-09  /  HL-001  /  충분한 화면 폭에서 기본 6열, 좁은 화면은 카드 가독성을 유지하도록 열 수 축소. 횡스크롤 모드는 사용자 선택 유지.  /  ;  /  HL-001  /  기본 6열, 좁은 화면 열 축소, 횡스크롤 전환 및 복귀 상태 유지  /  ;  /  HL-001  /  영웅 데이터  /  기본 Grid 가로 6개, Grid/횡스크롤 전환  /  ;  /  HL-001\~004  /  실제 영웅 목록  /  Grid/횡스크롤 전환 및 클릭  /  6열 기본, 서 있는 이미지 우선/렌더 fallback, 이름 또는 ID, 카드 표시  /  미검증  /  |
| HL-002 | P1-TV-RESOURCE | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-VIS-001\~005  /  이미지/애니메이션 표시  /  뷰어 REQ-HERO-030\~082 중 관련 기능, 목록 HL-002, 스킨 HS-01/03 후보  /  그룹 대응, 개별 원문 미확보  /  ; [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1):  /  D-08  /  HL-002, HC-002  /  서 있는 이미지→Hero Viewer 렌더→공통 대체 이미지 순. 실패 안내 및 다른 데이터 조회 유지. 카드 배경은 guild header→기본 배경.  /  ;  /  HL-002\~004  /  이미지 3단계 fallback, 우측 하단 이름/ID, 선택 출처의 카드 호출  /  ;  /  HL-002  /  영웅 이미지  /  서 있는 이미지 우선, 없으면 Hero Viewer 렌더링 결과 사용. Dropdown roster portrait와 구분  /  |
| HL-003 | P1-TV-LOC2 | V1_PLAN | [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1):  /  D-03  /  HL-003\~007  /  동일 ID라도 출처 및 모드별 별도 항목 유지. 중복 시 출처·모드명 표시. 자동 병합 및 임의 Override 금지.  /  ;  /  D-07  /  HL-003, HL-005  /  표시 이름은 현재 언어 Localization 우선, 누락 시 ID. 검색은 현재 언어·영어·ID·등록된 기본 이름 및 별칭·사용자 편집 표기 포함, 대소문자 무시 및 부분 일치. 임의 별칭 생성 금지.  /  ;  /  HL-003  /  Localization  /  우측 하단 이름 표시, 누락 시 data\_id 표시  /  |
| HL-004 | P1-TV-UI | V1_PLAN | [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1):  /  HL-004  /  영웅 클릭  /  화면 대부분을 차지하는 Hero Card 팝업 호출  /  |
| HL-005 | P1-TV-SEARCH, P1-TV-LOC2 | V1_PLAN | [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1):  /  D-07  /  HL-003, HL-005  /  표시 이름은 현재 언어 Localization 우선, 누락 시 ID. 검색은 현재 언어·영어·ID·등록된 기본 이름 및 별칭·사용자 편집 표기 포함, 대소문자 무시 및 부분 일치. 임의 별칭 생성 금지.  /  ;  /  HL-005\~006  /  지정 검색 대상 일치, 정렬 집계 중복 제외, 역순·동률·누락값 규칙 적용  /  ;  /  HL-005  /  검색어  /  Localization 이름, 현재 언어 게임 데이터 이름, Hero ID, 기본 고유 이름·별칭, 기본 이름의 언어별 표시 검색. 공통 SearchService의 Hero 범위 사용  /  ;  /  HL-005\~008  /  검색·정렬·필터·Pin 입력  /  각 조건 적용  /  문서에 명시된 검색/정렬/출처 필터 및 Pin·즐겨찾기 구분; Save 판정 검증 전 보류  /  미검증  /  |
| HL-006 | P1-TV-GAME, P1-TV-SEARCH | V1_PLAN | [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1):  /  D-01  /  HL-006  /  장신구는 확인된 관련 레코드 수, 버프·디버프는 전투 스킬 전체에서 참조하는 고유 효과/버프 레코드를 유형별 집계, 대사는 고유 대사 항목 수, 스킨은 확인된 팔레트/스킨 수. 중복 참조 제외. 능력치는 기본 1레벨 기준, DMG는 최소·최대 평균으로 정렬. 불완전 집계는 미확인 표시.  /  ;  /  D-02  /  HL-006  /  기본 이름 오름차순, 정순/역순 지원. 동률은 이름→ID→출처→레코드 식별자 순으로 고정. 누락값은 양방향 모두 마지막, 실제 0과 구분.  /  ;  /  HL-006  /  정렬 조건  /  이름, ID, 공격력·생명력·회피 등 스탯, 관련 장신구, 스킬 버프/디버프, 대사 횟수, 스킨, 역순  /  |
| HL-007 | P1-TV-SAVE | V1_PLAN | [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1):  /  D-04  /  HL-007  /  사용자가 Save 슬롯을 선택하면 해당 슬롯의 현재 보유 영웅 클래스만 필터링. 사망·해고·과거 기록 제외. 동일 클래스 복수 보유는 목록 중복 생성하지 않음. 출처 불명은 미확인으로 표시하고 임의 연결 금지. 파싱 실패 시 오류 및 필터 해제 선택 제공. Save는 읽기 전용.  /  ;  /  HL-007  /  4개 출처 및 전체 필터, Save 슬롯별 현재 보유 클래스 조회, 실패·출처 불명 안내  /  ;  /  HL-007  /  필터  /  전체, 기본 게임, 로컬 모드, Steam Workshop, Custom Mod, Save 확인 후 실제 보유 Hero  /  |
| HL-008 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | [LIST](https://app.notion.com/p/42ac68f5db4c810bbbc1e2c39a0789c1):  /  D-05  /  HL-008  /  Pin은 목록 상단 고정, 고정 그룹 내부도 현재 정렬 적용. 검색·필터 적용 대상이며 재실행 후 유지. 해제 시 일반 정렬 복귀.  /  ;  /  D-06  /  HL-008  /  개별 영웅 항목과 카드에서 즐겨찾기 등록·해제, 상태 동기화. 기존 공통 즐겨찾기 개별 데이터 탭에서 조회. Pin과 독립, 출처별 관리.  /  ;  /  HL-008  /  Pin 상단·재실행 유지, 즐겨찾기 독립 등록 및 공통 화면 동기화  /  ;  /  HL-008  /  Pin/즐겨찾기  /  공통 Viewer Pin 및 개별 데이터 즐겨찾기 연동. 서로 동일 기능으로 간주하지 않음  /  |
| HSET-001 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049): 영웅 설정 세부 편집 범위(HSET-001\~014), 목록의 설정 이동·복사 연동, 구성의 역할군·태그·특수 메커니즘, 도감의 조회·편집 책임, 스킨의 설정 연동 후보를 각 소분류에 기록했다. 기존 확정 요구사항과 신규 후보를 구분하고 Draft 및 미검증 상태를 유지한다. ;  /  HERO-010  /  역할군 메타  /  구성 HB-011 후보, 설정 HSET-001 후보  /  담당 미확정  /  ; [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-001  /  기본 정보  /  Hero ID/클래스명/기본 이름/태그/역할군/설명/제작 메타데이터; 게임 태그와 프로그램 분류 구분  /  P0  /  ; HSET-001\~014 전부 승인. 영웅 설정은 영웅 데이터/리소스 편집, 영웅 단위 검증 및 제작용 기본 메타데이터. 영웅 스킨은 동일 영웅의 팔레트/슬롯/Spine/FX 병합. 모드 생성은 복수 모드/영웅 통합, 의존성/충돌 및 최종 메타데이터 구성. 모드 내보내기는 최종 검증 및 Custom Mod 출력. 영웅 설정은 직접 패키징하지 않는다. 영웅 구성의 가상 변경과 실제 Workspace 편집 구분. 도감은 조회, 설정은 편집·번역·구성. ;  /  HSET-001\~014  /  각 편집 대상  /  해당 필드 편집  /  지원 필드 변경/참조/오류 확인, Workspace 저장, 원본 불변  /  ; RES-01/02/03: 공용 Effect/Buff는 v1 지원 공통 편집기 재사용, 도감 설정 강제 이동 금지. 미지원 이슈는 문맥 유지 및 안내. HSET-001 실제 모드 메타데이터 편집은 Workspace에서만; Build HB-U01/U02 사용자 역할군/태그 관리는 가상 구성/프로그램 데이터로 분리. 세부 필드 및 저장 계약은 Plan.<br />기존 원문 및 승인 이력 보존. 구현/검증 완료 아님. |
| HSET-002 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-002  /  능력치  /  HP/ACC/DMG 최소·최대/CRIT/DODGE/PROT/SPD, 기절·중독·출혈·이동·질병·약화·죽음의 일격·함정 저항, 성장 및 지원 특수 능력치; 실제 원본 필드와 계산값 구분  /  P0  /  |
| HSET-003 | P1-TV-GAME, P1-TV-RESOURCE, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-003  /  전투 스킬  /  ID/이름/설명/아이콘, 공격 유형, 사용 위치 1\~4, 아군·적군·자신 및 단일/복수/무작위 대상, 명중/피해/치명타, 이동, 제한/조건, 효과, 강화, Animation/FX/Sound, 지원 특수 메커니즘  /  P0  /  |
| HSET-004 | P1-TV-GAME, P1-TV-LOC2, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-004  /  야영 스킬  /  ID/이름/설명/아이콘, 시간 비용, 대상, HP/스트레스 회복, 효과, 조건, 제한, 대사  /  P0  /  |
| HSET-005 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-005  /  효과  /  Effect ID 생성/수정/참조, 발동 조건/대상/확률/지속/중첩, Buff/Debuff/상태 변화 및 관련 데이터 연결  /  P0  /  |
| HSET-006 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-006  /  장비  /  무기/방어구 이름·설명·이미지·수치, 강화 단계·비용·조건·리소스  /  P0  /  |
| HSET-007 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-007  /  전용 콘텐츠  /  장신구/세트/기벽/질병/아이템, 마을/특수 이벤트, 몬스터/보스/인카운터/퀘스트, 특수 메커니즘 구성·연결  /  P1  /  ; HSET-007\~011 및 HSET-014 관련 콘텐츠를 선택 옵션으로 제공. 기본 필수와 선택 구분, 미선택 빈 파일 임의 생성 금지. 추가/제거 시 의존성·참조 검사. 독립 콘텐츠 편집기는 공통 도구 호출. 마을 이벤트(영입/전용)와 특수 이벤트(야영/전투/던전)를 별도 유형으로 유지하고 이름·설명·조건·진행·결과·보상 및 관련 몬스터/인카운터/일지/효과를 실제 근거로 구성. 특수 스킬/메커니즘과 이벤트 구분. |
| HSET-008 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-008  /  마을 건물  /  영웅별 이용 가능 여부/제한/비용/회복/효과/대사; 공용 건물 설정 구분  /  P1  /  |
| HSET-009 | P1-TV-LOC2, P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-006  /  대사  /  도감 HD-001, 설정 HSET-009 후보  /  대응  /  ; [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-009  /  대사·스토리  /  전투/야영/탐험/마을/특수 대사, 만화 등록·교체·순서, 일지, 파티 이름·구성·배치, 번역  /  P1  /  |
| HSET-010 | P1-TV-RESOURCE, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-010  /  리소스  /  Skill/Action/Animation/Spine Skeleton·Atlas·Texture/FX/Icon/Portrait/Background/Sound 등록·참조·연결  /  P1  /  |
| HSET-011 | P1-TV-LOC2, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-011  /  Localization  /  문자열 ID, 언어별 편집, 누락 생성, 타 언어 참조, 검색, 중복 검사, 변경 비교, 지원 형식 출력용 데이터  /  P0  /  |
| HSET-012 | P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-012  /  변경 관리  /  Raw Data/User Changes, 비교, 이력, Undo/Redo, Reset, 검증  /  P0  /  |
| HSET-013 | P1-TV-PATH, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-013  /  파일 관리  /  전체/선택 복사, Import, Workspace 파일 생성/수정/삭제, 경로·의존성·충돌 검사  /  P0  /  |
| HSET-014 | P1-TV-RESOURCE, P1-TV-PACKAGE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-014  /  스킨 연동  /  등록/선택/팔레트/병합/기본 스킨/호환성/미리보기 공통 기능 재사용  /  P1  /  ; HSET-007\~011 및 HSET-014 관련 콘텐츠를 선택 옵션으로 제공. 기본 필수와 선택 구분, 미선택 빈 파일 임의 생성 금지. 추가/제거 시 의존성·참조 검사. 독립 콘텐츠 편집기는 공통 도구 호출. 마을 이벤트(영입/전용)와 특수 이벤트(야영/전투/던전)를 별도 유형으로 유지하고 이름·설명·조건·진행·결과·보상 및 관련 몬스터/인카운터/일지/효과를 실제 근거로 구성. 특수 스킬/메커니즘과 이벤트 구분. |
| HSET-CORE-001 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-CORE-001  /  기존 영웅  /  수정  /  Workspace 변경 데이터  /  P0  /  |
| HSET-CORE-002 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-CORE-002  /  신규 정보  /  생성  /  검증된 기본 구조·데이터·가이드 (SET-02)  /  P0  /  |
| HSET-CORE-003 | P1-TV-LOC2, P1-TV-RESOURCE, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-CORE-003  /  문자열·리소스  /  번역·등록  /  Localization 및 참조 구성  /  P0/P1  /  |
| HSET-CORE-004 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-005  /  이벤트  /  도감 HD-004\~005, 설정 HSET-CORE-004  /  대응  /  ; [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-CORE-004  /  전용 콘텐츠  /  생성·수정  /  마을/특수 이벤트 구분, 근거 있는 조건·결과·관계  /  P1  /  |
| HSET-CORE-005 | P1-TV-GAME, P1-TV-LOC2, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-CORE-005  /  파티 이름·구성원  /  생성·수정  /  원본 ID/조합/배치/Localization 규칙 준용  /  P1  /  |
| HSET-CORE-006 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-CORE-006  /  영웅 Workspace  /  충돌 검사  /  영웅 단위 데이터·참조 충돌 결과 및 해결  /  P0  /  |
| HSET-CORE-007 | P1-TV-GAME, P1-TV-RESOURCE, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-CORE-007  /  UI 대상  /  공통 편집기 호출  /  지원 속성 편집 및 미리보기  /  P1  /  |
| HSET-CORE-008 | P1-TV-RESOURCE, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  HSET-CORE-008  /  이미지 대상  /  공통 편집기 호출  /  규격에 맞는 Workspace 결과, Atlas 보호  /  P1  /  |
| HSET-CORE-009 | P1-TV-WRITE, P1-TV-PACKAGE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc): HSET-CORE-009 및 SET-07/08 연동 보강: 명시 저장된 영웅 작업은 모드 생성 목록에 자동 등록하되 직접 Export 경로 유지. 통합 누락 이슈는 담당 설정으로 이동하며 전용 설정이 없는 데이터는 도감 설정으로 연결. 수정 후 영향 범위 재검증. 영웅 전용 편집·스킨 책임 유지. ;  /  HSET-CORE-009  /  검증 Workspace  /  제작 완료  /  기본 모드 내보내기 전달, 추가 통합 시 모드 생성 경유  /  P0  /  |
| HV-PARTY-001 | P1-TV-GAME, P1-TV-LOC2 | V1_PLAN | [VIEWER](https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926):  /  HV-PARTY-001  /  확장  /  원본 규칙 일치 시 파티 이름 표시  /  기존  /  |
| HV-RANGE-001 | P1-TV-GAME | V1_PLAN | [HERO](https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049):  /  HERO-002  /  Skill  /  구성 HB-002, 뷰어 REQ-HERO-040\~043/HV-RANGE-001\~003  /  대응  /  ; [VIEWER](https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926):  /  HV-RANGE-001  /  기본/확장  /  선택 스킬 사용 가능 아군 1\~4열 표시  /  기존  /  ; - <b>HV-RANGE-001\~003 및 HV-AC-005\~011 입력 근거.</b> 성녀 <code>divine_grace</code>의 <code>.launch 43</code>·<code>.target @4321</code>, Workshop <code>nebula_miller_JN1</code>의 <code>.target ~1234</code>·<code>.icon "1"</code>, 성전사 <code>smite</code>의 <code>.anim attack_sword</code>와 Atlas·Skel·PNG를 확인했다. 위치 토큰 의미와 실제 재생은 별도 검증이 필요하다. <mention url="https://app.notion.com/p/418c68f5db4c813d9fb7ddcec37d12e0">DATA-002 — 게임 파일 구조 및 Parser 입력 — v1.0</mention> |
| HV-RANGE-002 | P1-TV-GAME | V1_PLAN | [VIEWER](https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926):  /  HV-RANGE-002  /  기본/확장  /  공격·회복·지원 대상 위치, 단일/다중, 자신/아군/적군/무작위 유형 표시  /  기존  /  |
| HV-RANGE-003 | P1-TV-GAME | V1_PLAN | [VIEWER](https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926):  /  HV-RANGE-003  /  확장  /  현재 배치 기반 스킬 사용 가능 여부 및 유효 대상 판별  /  기존  /  ; HV-C-01\~12: 목록과 Dropdown 분리; Tab 대신 버튼; Build 관리/Viewer 참조; 기본 범위 표시/확장 판정; Skin 관리 분리; Settings 파티 관리/Viewer 표시; Save 읽기 전용 Build 참조; 원본/Workspace 분리; Bone 지원/Vector 제외; 기존 ID 의미 보존; 승인/구현 검증 분리; 기존 Phase 1/확장 단계 분리.<br />특히 HV-RESULT-001은 피해량 및 잔여 HP, HV-RESULT-002는 관련 이동 및 애니메이션 유지, HV-RANGE-003은 사용 가능 및 유효 대상 판별로 유지한다. |
| HV-RESULT-001 | P1-TV-GAME | V1_PLAN | [VIEWER](https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926):  /  HV-RESULT-001  /  확장  /  구성 최종 능력치·선택 스킬·대상 방어력/HP 기반 피해량 및 잔여 HP  /  기존  /  ; HV-C-01\~12: 목록과 Dropdown 분리; Tab 대신 버튼; Build 관리/Viewer 참조; 기본 범위 표시/확장 판정; Skin 관리 분리; Settings 파티 관리/Viewer 표시; Save 읽기 전용 Build 참조; 원본/Workspace 분리; Bone 지원/Vector 제외; 기존 ID 의미 보존; 승인/구현 검증 분리; 기존 Phase 1/확장 단계 분리.<br />특히 HV-RESULT-001은 피해량 및 잔여 HP, HV-RESULT-002는 관련 이동 및 애니메이션 유지, HV-RANGE-003은 사용 가능 및 유효 대상 판별로 유지한다. |
| HV-RESULT-002 | P1-TV-LINK, P1-TV-RESOURCE | V1_PLAN | [VIEWER](https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926):  /  HV-RESULT-002  /  확장  /  Skill/Effect/Monster 바로가기 및 기존 애니메이션 유지  /  기존  /  ; HV-C-01\~12: 목록과 Dropdown 분리; Tab 대신 버튼; Build 관리/Viewer 참조; 기본 범위 표시/확장 판정; Skin 관리 분리; Settings 파티 관리/Viewer 표시; Save 읽기 전용 Build 참조; 원본/Workspace 분리; Bone 지원/Vector 제외; 기존 ID 의미 보존; 승인/구현 검증 분리; 기존 Phase 1/확장 단계 분리.<br />특히 HV-RESULT-001은 피해량 및 잔여 HP, HV-RESULT-002는 관련 이동 및 애니메이션 유지, HV-RANGE-003은 사용 가능 및 유효 대상 판별로 유지한다. |
| IMP-001 | P1-TV-WRITE, P1-TV-PATH | V1_PLAN | [EDIT](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2): - IMP-001\~005: 파일/폴더를 Main Content에 Drop하면 유형/내용 검사 → User Custom으로 원본 보관 복사 → Workspace Copy로 편집 복사 → 해당 편집 Viewer로 자동 이동. |
| IMP-002 | P1-TV-WRITE, P1-TV-PATH | V1_PLAN | [EDIT](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2): - IMP-001\~005: 파일/폴더를 Main Content에 Drop하면 유형/내용 검사 → User Custom으로 원본 보관 복사 → Workspace Copy로 편집 복사 → 해당 편집 Viewer로 자동 이동. |
| IMP-003 | P1-TV-WRITE, P1-TV-PATH | V1_PLAN | [EDIT](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2): - IMP-001\~005: 파일/폴더를 Main Content에 Drop하면 유형/내용 검사 → User Custom으로 원본 보관 복사 → Workspace Copy로 편집 복사 → 해당 편집 Viewer로 자동 이동. |
| IMP-004 | P1-TV-WRITE, P1-TV-PATH | V1_PLAN | [EDIT](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2): - IMP-001\~005: 파일/폴더를 Main Content에 Drop하면 유형/내용 검사 → User Custom으로 원본 보관 복사 → Workspace Copy로 편집 복사 → 해당 편집 Viewer로 자동 이동. |
| IMP-005 | P1-TV-WRITE, P1-TV-PATH | V1_PLAN | [EDIT](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2): - IMP-001\~005: 파일/폴더를 Main Content에 Drop하면 유형/내용 검사 → User Custom으로 원본 보관 복사 → Workspace Copy로 편집 복사 → 해당 편집 Viewer로 자동 이동. |
| IMP-006 | P1-TV-SOURCE | V1_PLAN | [EDIT](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2): - IMP-006: Import 후 검색 Index 및 Viewer 갱신. |
| IMP-007 | P1-TV-WRITE, P1-TV-PATH | V1_PLAN | [EDIT](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2): - IMP-007: 동일 경로/파일 충돌 시 기존 파일 유지·새 파일 Skip·사용자 알림(기존 기본 정책 유지). |
| K-01 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 구현된 지원 기능을 단축키 등록 대상으로 제공 |
| K-02 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 실제 키 조합 입력 감지 |
| K-03 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | Ctrl/Alt/Shift/일반 키/기능 키 지원 |
| K-04 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 단일 키 허용, 입력 충돌 방지 |
| K-05 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 기능별 최대 2개 등록 |
| K-06 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 신규 조합으로 기존 키 변경 |
| K-07 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 개별 삭제 |
| K-08 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 기능명/키 조합 검색 |
| K-09 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 기능 분류 필터 |
| K-10 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 전체/지정/미지정 필터 |
| K-11 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | Global/Screen/Component 실행 범위 |
| K-12 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 실행 범위가 겹치는 동일 조합 차단 |
| K-13 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 겹치지 않는 범위의 동일 조합 허용 |
| K-14 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 충돌 기능 및 범위 표시 |
| K-15 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 기존 등록 해제 후 신규 등록 또는 취소를 명시적으로 선택 |
| K-16 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | OS 예약 키 및 기본 편집 키 보호 |
| K-17 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 텍스트 입력 및 IME 조합 중 일반 단축키 제한 |
| K-18 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | Modal/Dialog 내부 입력 우선, 외부 명령 제한 |
| K-19 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 현재 실행 불가 기능 차단 |
| K-20 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 안전한 이동 기능만 키 반복 허용 |
| K-21 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | Tooltip에 등록 키 표시 |
| K-22 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 메뉴 우측에 등록 키 표시 |
| K-23 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 미등록은 미지정 표시 |
| K-24 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 키 등록 모드 중 다른 프로그램 단축키 차단 |
| K-25 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | Esc/취소 버튼으로 등록 취소 |
| K-26 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | Ctrl + Shift + S 형태 표기 통일 |
| K-27 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 현재 화면 사용 가능 단축키 안내 팝업 |
| K-28 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 적용 버튼으로 저장 |
| K-29 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 적용 전 취소 시 기존 설정 복원 |
| K-30 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 개별 초기화 시 미지정 |
| K-31 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 확인 후 전체 사용자 단축키 미지정 |
| K-32 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 재시작 시 마지막 저장값 유지 |
| K-33 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 단축키 설정 JSON UTF-8 백업 내보내기 |
| K-34 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 가져오기 시 형식/충돌 검사 및 확인 후 적용 |
| K-35 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 설정 손상 시 정상 백업, 실패 시 미지정 복원 |
| K-36 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 제거/미지원 기능의 등록값 비활성화 및 안내 |
| K-37 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 삭제/종료/Export 등 기존 확인 및 검증 절차 우회 금지 |
| L-01 | P1-TV-CONFIG | V1_PLAN | 기본 제공 UI 언어 한국어/영어 |
| L-02 | P1-TV-CONFIG | V1_PLAN | 사용자 언어 파일 등록으로 확장 |
| L-03 | P1-TV-CONFIG | V1_PLAN | UI 언어 파일 JSON UTF-8 |
| L-04 | P1-TV-CONFIG | V1_PLAN | 언어 ID, 표시 이름, 버전, 작성자, 번역 키 |
| L-05 | P1-TV-CONFIG | V1_PLAN | 프로그램 폴더 Languages/ 기본 위치 |
| L-06 | P1-TV-CONFIG | V1_PLAN | 파일 선택/Drag & Drop/폴더 스캔 |
| L-07 | P1-TV-CONFIG | V1_PLAN | 사용자 추가 언어만 삭제 가능 |
| L-08 | P1-TV-CONFIG | V1_PLAN | 기본 제공 언어 삭제 및 직접 수정 방지 |
| L-09 | P1-TV-CONFIG | V1_PLAN | 시작 시 자동 검사 및 수동 새로고침 |
| L-10 | P1-TV-CONFIG | V1_PLAN | 누락 키 대체 언어 사용, 미사용 키 무시 |
| L-11 | P1-TV-CONFIG | V1_PLAN | 잘못된 형식/인코딩 등록 차단, 기존 정상 언어 유지 |
| L-12 | P1-TV-CONFIG | V1_PLAN | 언어 목록은 해당 언어 고유 표기 |
| L-13 | P1-TV-LOC2 | V1_PLAN | 최초 게임 언어는 최초 UI 언어 기준, 미지원 시 영어 |
| L-14 | P1-TV-LOC2 | V1_PLAN | 등록 게임 및 모드에서 지원 언어 자동 탐색 |
| L-15 | P1-TV-LOC2 | V1_PLAN | Viewer 표시 언어 즉시 변경 및 선택값 유지 |
| L-16 | P1-TV-LOC2 | V1_PLAN | 별도 참조 언어 선택 및 동시 조회 |
| L-17 | P1-TV-LOC2 | V1_PLAN | 참조 언어 기본 영어 |
| L-18 | P1-TV-LOC2 | V1_PLAN | 번역 누락 시 참조 언어 → 영어 → 내부 ID |
| L-19 | P1-TV-LOC2 | V1_PLAN | 번역 출처 원본/모드/Workspace 구분 표시 |
| L-20 | P1-TV-LOC2 | V1_PLAN | 동일 Localization Key 출처별 값 보존, 적용값 별도 표시 |
| L-21 | P1-TV-LOC2 | V1_PLAN | 대체 언어 사용 시 Tooltip 및 상태 표시 |
| L-22 | P1-TV-LOC2 | V1_PLAN | 손상/파싱 오류 파일만 제외, 정상 데이터 유지 |
| L-23 | P1-TV-LOC2 | V1_PLAN | 파일 추가/변경/삭제 시 해당 파일 및 관련 데이터만 갱신 |
| L-24 | P1-TV-LOC2 | V1_PLAN | 선택 언어 기본 검색, 참조 언어 및 내부 ID 검색 지원 |
| L-25 | P1-TV-LOC2 | V1_PLAN | 번역 수정은 Workspace Copy에서만 |
| L-26 | P1-TV-LOC2 | V1_PLAN | 번역 파일 미존재 시 번역 도구에서 신규 생성 지원 |
| L-27 | P1-TV-LOC2 | V1_PLAN | LOC2/Localization XML 지원 |
| LG-01 | P1-TV-LOG | V1_PLAN | 설정 내 프로그램 정보/로그/미해결 오류 관리 영역 구분 |
| LG-02 | P1-TV-LOG | V1_PLAN | 프로그램 이름, 실제 버전, 빌드 정보, 실행 환경, 라이선스/고지 표시. 게임 버전과 구분 |
| LG-03 | P1-TV-LOG | V1_PLAN | 게임 버전·경로 상태·등록 출처 현황 및 인덱스 상태는 해당 공통 서비스 값 참조 |
| LG-04 | P1-TV-LOG | V1_PLAN | 로그는 내부 코드와 사용자 표시 메시지 분리, 현재 UI 언어로 메시지 표시 가능 |
| LG-05 | P1-TV-LOG | V1_PLAN | 발생 시각, 심각도, 코드, 분류, 메시지, 화면/기능, 출처, 관련 파일/레코드, 작업 ID(해당 시) 기록 |
| LG-06 | P1-TV-LOG | V1_PLAN | DEBUG/INFO/WARN/ERROR 레벨 지원, 기본 INFO 이상 저장. 오류 상태는 로그 레벨과 무관하게 유지 |
| LG-07 | P1-TV-LOG | V1_PLAN | 경로/로드/모드/스킨/번역/검색/Workspace/Export/설정 등 기능 분류 지원 |
| LG-08 | P1-TV-LOG | V1_PLAN | 로그 검색, 기간/레벨/분류/출처/해결 여부 필터, 최신순 기본 |
| LG-09 | P1-TV-LOG | V1_PLAN | 상세 보기, 오류 코드/메시지 복사, 관련 화면 및 경로 열기. 대상이 없으면 안내 |
| LG-10 | P1-TV-LOG | V1_PLAN | 동일 미해결 오류는 원인·대상 식별 기준으로 1건 집계, 최초/최근 발생 및 반복 횟수 기록 |
| LG-11 | P1-TV-LOG | V1_PLAN | 관련 재검사/작업 성공 등 원인 해소가 확인된 경우에만 해결 처리 |
| LG-12 | P1-TV-LOG | V1_PLAN | 로그 삭제/보존기간 만료와 미해결 오류 상태 분리, 오류 개수 임의 감소 금지 |
| LG-13 | P1-TV-LOG | V1_PLAN | 로그 보존 기본 30일, 선택 7/30/90일. 만료 로그만 정리, 작업 데이터와 미해결 오류 상태 유지 |
| LG-14 | P1-TV-LOG | V1_PLAN | 파일 로그 순환 저장. 파일당 10MB, 총 100MB 초기 상한 후보; 초과 시 오래된 로그부터 정리, 미해결 오류 정보 별도 유지 |
| LG-15 | P1-TV-LOG | V1_PLAN | 개별/선택/전체 로그 삭제 확인. 해결 여부 및 작업 파일은 변경하지 않음 |
| LG-16 | P1-TV-LOG | V1_PLAN | 필터 결과/전체 로그 내보내기 TXT/CSV/JSON UTF-8, CFG-02 Export 경로 사용 |
| LG-17 | P1-TV-LOG | V1_PLAN | 내보내기 전 경로 등 민감 정보 가리기 기본 활성, 포함 범위 사용자 확인 |
| LG-18 | P1-TV-LOG | V1_PLAN | 로그 파일 위치 열기, 초기 경로는 앱 사용자 데이터 Logs/ 제안. 원본 및 Workspace 내부에 로그 기록하지 않음 |
| LG-19 | P1-TV-LOG | V1_PLAN | 로그에 비밀번호/토큰/불필요한 번역 원문·전체 파일 내용 저장 금지 |
| LG-20 | P1-TV-LOG | V1_PLAN | 진단 정보 복사/내보내기 수동 실행, 자동 외부 전송하지 않음 |
| LG-21 | P1-TV-LOG | V1_PLAN | 로그 저장 실패 시 메모리 범위 내 오류 안내 유지, 프로그램 전체 차단 금지 |
| LG-22 | P1-TV-LOG | V1_PLAN | 하단 Error 클릭은 미해결 오류 목록, Version 클릭은 프로그램 정보. 로그 화면 및 상태 동기화 |
| LOC-001 | P1-TV-LOC2 | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8): <mention url="https://app.notion.com/p/418c68f5db4c814c8d44ef3dd9312fad">REQ-LOC-001 — Localization 기능 요구사항 — v1.0</mention>의 LOC-001\~004 및 2026-11-26 UI 언어·영웅 이름 표시 기준을 유지한다. 프로그램 UI 언어와 게임 번역 파일은 분리한다. 표시값 누락 시 선택 언어 → 참조 언어 → 영어 → data\_id (CFG-03), Source/파일 표시, ID 보존, 사용자 검토 후 저장. 원본 읽기 전용, Workspace Copy 편집, Custom Mod Export. 기존 ID와 충돌하지 않도록 신규 기능은 LOC-005부터 부여한다(초안). ; - v1.1: 사용자 확인 기능 범위 및 HTML 소스 분석 추가. v1.0 원본 보존. 기존 LOC-001\~004 유지. 실제 구현 및 게임 테스트 미수행. |
| LOC-002 | P1-TV-CONFIG | V1_PLAN | [LOCOLD](https://app.notion.com/p/418c68f5db4c814c8d44ef3dd9312fad):  /  LOC-002  /  프로그램 UI 언어 파일  /  UI 자체의 다국어 선택, 별도 번역 파일 확장  /  UI 텍스트  /  |
| LOC-003 | P1-TV-LOC2 | V1_PLAN | [LOCOLD](https://app.notion.com/p/418c68f5db4c814c8d44ef3dd9312fad):  /  LOC-003  /  실제 Data ID  /  Localization 키/값 누락 탐지  /  Missing 목록  /  |
| LOC-004 | P1-TV-LOC2 | V1_PLAN | [LOCOLD](https://app.notion.com/p/418c68f5db4c814c8d44ef3dd9312fad):  /  LOC-004  /  게임 설정·기존/타 언어 loc2·다른 Source  /  Localization 생성 후보 및 사용자 검토  /  사용자 변경/Export  /  |
| LOC-005 | P1-TV-LOC2 | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8): 권장 처리 승인: LOC-005/006/009/013 중 CSET/HSET에 필요한 최소 조회·생성·수정·보호 토큰 검증·Workspace 저장 P0 선행. 전체 파일 변환 및 고급 작업은 기존 우선순위 유지. 단어장/어투집/외부 AI P1, 버전 비교/번역 메모리 P2. LOC-015\~027 기존 사용자 요구 유지. 실제 형식/Hash 복원 미검증. ; <mention url="https://app.notion.com/p/418c68f5db4c814c8d44ef3dd9312fad">REQ-LOC-001 — Localization 기능 요구사항 — v1.0</mention>의 LOC-001\~004 및 2026-11-26 UI 언어·영웅 이름 표시 기준을 유지한다. 프로그램 UI 언어와 게임 번역 파일은 분리한다. 표시값 누락 시 선택 언어 → 참조 언어 → 영어 → data\_id (CFG-03), Source/파일 표시, ID 보존, 사용자 검토 후 저장. 원본 읽기 전용, Workspace Copy 편집, Custom Mod Export. 기존 ID와 충돌하지 않도록 신규 기능은 LOC-005부터 부여한다(초안). ;  /  LOC-005  /  파일 읽기·생성  /  LOC/LOC2/string\_table.xml  /  파싱, 편집, 재생성  /  게임 번역 파일  /  P1  /  ; 사용자 확정 요구: XML 부재 시 LOC2 기반 XML 생성 및 원문/번역 연동, 파일 경계를 넘는 동일 용어 번역 일관성, ID별 사용 상황 설명. 아래 기능 ID와 우선순위는 설계 제안이며 기존 LOC-005/009/010/011을 구체화한다. |
| LOC-006 | P1-TV-LOC2, P1-TV-WRITE | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-006  /  번역 편집  /  원문·기존 번역  /  비교·직접 수정  /  Workspace 변경  /  P1  /  |
| LOC-007 | P1-TV-CONFIG | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-007  /  사용자 번역 자료  /  단어장·어투집·규칙  /  등록·수정·작업별 선택  /  참조 자료  /  P1  /  |
| LOC-008 | P1-TV-LOC2 | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8): LOC-014 내부 AI API는 과거 P3 제안이며 SDD v1 제외. LOC-008 외부 AI 프롬프트 및 결과 가져오기 유지. MCP는 전역 SDD-MCP-001 권한 및 승인 정책 재사용. 번역 후보는 사용자 검수 후 Workspace 반영. 기존 LOC ID 및 우선순위 보존. ;  /  LOC-008  /  외부 AI 번역  /  문자열·참조 자료  /  JSONL 및 프롬프트 생성, 결과 가져오기  /  번역 후보  /  P1  /  |
| LOC-009 | P1-TV-LOC2 | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-009  /  검증  /  원문·번역 후보  /  ID·Hash·태그·변수·누락·중복 검사  /  오류 목록·검수 결과  /  P1  /  |
| LOC-010 | P1-TV-LOC2 | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-010  /  파일 변환  /  XML/LOC2  /  키·Hash 매핑 검증 및 변환  /  대상 형식  /  P2  /  |
| LOC-011 | P1-TV-LOC2 | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-011  /  버전 비교·동기화  /  기존/최신 번역  /  신규·변경·동일 분류, 기존 번역 유지  /  최신 번역 후보  /  P2  /  |
| LOC-012 | P1-TV-LOC2 | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-012  /  번역 메모리  /  승인된 번역  /  검색·재사용  /  참조 후보  /  P2  /  |
| LOC-013 | P1-TV-LOC2, P1-TV-WRITE, P1-TV-PACKAGE | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-013  /  작업 관리·Export  /  Workspace  /  저장·이력·승인·출력  /  LOC/LOC2/XML/Custom Mod  /  P1  /  |
| LOC-014 | 게이트 제외 | V1_EXCLUDED | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8): LOC-014 내부 AI API는 과거 P3 제안이며 SDD v1 제외. LOC-008 외부 AI 프롬프트 및 결과 가져오기 유지. MCP는 전역 SDD-MCP-001 권한 및 승인 정책 재사용. 번역 후보는 사용자 검수 후 Workspace 반영. 기존 LOC ID 및 우선순위 보존. ;  /  LOC-014  /  내부 AI API  /  모델·키·프롬프트  /  자동 요청·응답  /  번역 후보  /  P3, 제안  /  |
| LOC-015 | P1-TV-LOC2, P1-TV-PATH | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8): 권장 처리 승인: LOC-005/006/009/013 중 CSET/HSET에 필요한 최소 조회·생성·수정·보호 토큰 검증·Workspace 저장 P0 선행. 전체 파일 변환 및 고급 작업은 기존 우선순위 유지. 단어장/어투집/외부 AI P1, 버전 비교/번역 메모리 P2. LOC-015\~027 기존 사용자 요구 유지. 실제 형식/Hash 복원 미검증. ;  /  LOC-015  /  외부 참조 자료 관리  /  공식 XML 및 사용자 자료  /  독립 경로 등록, 버전별 보관, 활성 버전 선택  /  참조 데이터  /  P1  /  |
| LOC-016 | P1-TV-LOC2, P1-TV-SOURCE | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-016  /  공식 자료 갱신  /  신규 게임 번역 파일  /  가져오기, 검증, 신규·변경·삭제 비교, 인덱스 재생성  /  최신 참조 버전  /  P1  /  |
| LOC-017 | P1-TV-WRITE | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-017  /  백업 및 복구  /  기존 참조 버전  /  이전 버전 보존 및 복원, 실패 시 기존 활성 버전 유지  /  복구된 참조 데이터  /  P1  /  |
| LOC-018 | P1-TV-LOC2, P1-TV-WRITE | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-018  /  XML 자동 생성  /  LOC2·언어 정보  /  XML 헤더, 언어 블록, Entry 및 CDATA 생성  /  Workspace XML  /  P1  /  ; 변경 기록: 2026-11-28 — LOC-018\~027 추가, 기존 v1.1 Draft 유지. |
| LOC-019 | P1-TV-LOC2 | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-019  /  XML·LOC2 양방향 매핑  /  XML·LOC2  /  ID/Hash/문자열 그룹 매핑, 불일치 비교  /  연동 데이터  /  P1  /  |
| LOC-020 | P1-TV-LOC2 | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-020  /  ID·Hash 복원  /  Hash·게임 데이터·참조 XML  /  후보 ID 검색 및 검증  /  확인된 ID·미복원 목록  /  P1  /  |
| LOC-021 | P1-TV-SEARCH, P1-TV-LOC2 | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-021  /  통합 번역 검색  /  작업 범위 전체 파일  /  ID·원문·부분 용어·유사 문자열 검색  /  파일별 검색 결과  /  P1  /  |
| LOC-022 | P1-TV-LOC2 | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-022  /  일관성 검사  /  단어장·번역·어투집  /  파일 간 용어 및 문체 충돌 탐지  /  검토 목록  /  P1  /  |
| LOC-023 | P1-TV-LOC2, P1-TV-WRITE | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-023  /  동일 용어 그룹·일괄 수정  /  검색 결과·승인 번역  /  변경 미리보기·선택 적용·예외 관리  /  Workspace 변경  /  P1  /  |
| LOC-024 | P1-TV-LOC2 | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-024  /  ID 구조 분석  /  Localization ID  /  명명 규칙 및 대상 분류  /  ID 구성 설명  /  P1  /  |
| LOC-025 | P1-TV-LOC2, P1-TV-GAME | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-025  /  게임 데이터 문맥 분석  /  ID·관련 데이터  /  참조 관계 및 사용 조건 분석  /  상황 설명·근거·신뢰도  /  P1  /  |
| LOC-026 | P1-TV-LINK | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-026  /  관련 Viewer 연결  /  관련 데이터 ID  /  공통 인덱스로 탐색  /  Viewer 상세 연결  /  P2  /  |
| LOC-027 | P1-TV-LOC2 | V1_PLAN | [LOC](https://app.notion.com/p/425c68f5db4c81f4918ff2787d216af8):  /  LOC-027  /  AI 문맥 자동 전달  /  문맥·용어 그룹·참조 자료  /  관련 정보만 프롬프트에 포함  /  AI 번역 입력  /  P2  /  |
| MB-01 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): 직전 Clarify 보완 추천 사용자 위임으로 채택. 도감 조회 CV-01\~15 및 설정 CSET-001\~024, 모드 생성 MB-01\~20, 영웅 스킨 원문 참조 SDD 등록. 영웅 사용자 관계 편집은 영웅 설정, 도감 조회 전용. 상세 UI Plan. 기존 문서 전체 승인 상태 및 미결정 항목 유지. ; SDD v1 범위: 메인 프레임, 데이터 파일(6), 영웅(6), 도감(12), 도구(4), 해당 공통 기능 및 MCP. 몬스터·골동품·던전·마을은 후속 상세 정의 대상이며 현재 기능의 필수 참조 연동만 포함. 아래 과거 메뉴 수 및 논의 필요 기록은 이력이다. 현행 도감 → 설정(CSET-001\~024), 도구 → 모드 생성(MB-01\~20) 확정. 문서 출력 PPTX/XLSX/DOCX/TXT, Custom Mod 출력 별도. UI Master 자체 Draft 유지. ; [EDIT](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2): CSET-016\~022 및 MB-01/03/15\~20 연동 확정. 명시 저장 작업 자동 등록, 병합은 새 Workspace, 변경 후 검증 무효화 및 재검증. 직접 Export 유지. ; [MOD](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9): 직전 보완 추천 채택. 모드 관리 실제 적용과 내부 계획 구분, 적용 전 영향 확인, 실패 상태 명시, 충돌 후보 근거. MB-01\~20 유지. ; MOD-001\~005/ADV 기존 유지. 설치 모드 목록·태그·활성화·순서·Diff·충돌 후보와 제작 Workspace 통합(MB-01\~20) 분리. 활성화/순서 내부 계획과 실제 게임 적용 구분, 적용 전 영향 확인, 실패 시 상태 명시, 동일 ID만으로 충돌 확정 금지. 문서 출력은 PPTX/XLSX/DOCX/TXT, Custom Mod 별도. 수락 기준 후보: 설치 모드 원본 불변, 충돌 후보 근거 표시, 순서 변경 결과와 실제 적용 여부 구분. 신규 추천 승인 대기. ; MB-01\~20 확정. 모드 관리 MOD-001\~005는 설치 모드 관리, 모드 생성은 제작 Workspace 구성·통합 담당. ADV-004는 CSET-013으로 연결. ; [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351): ## 2026-12-03 — Clarify: MB-01\~20 개별 수락 기준 전수 매핑 ;  /  MB-01  /  AC-MB-01  /  명시 저장된 작업 자동 등록  /  저장 후 목록에 한 건 표시; 재저장/재시작 중복 없음  /  자동저장·저장 실패는 신규 등록하지 않음  /  01  /  ; MB-01\~20 Confirmed 유지. Specify/Clarify 기준선 확정, 개별 AC 전수 대조는 Plan 인계. 후속 권장 순서: 1 화면 구조 및 기능 배치, 2 구성 및 세부 데이터 유형, 3 병합/분리, 4 관계/의존성, 5 충돌/호환 패치, 6 누락 보완/완성도/재검증, 7 메타/버전, 8 모드 내보내기 연동, 9 MB-01\~20 정합성 및 AC 전수 대조. 공통 엔진 상세는 별도 대화; 기존 API-COM-001 참조. 화면 및 구현 방식은 아직 확정하지 않음. ; 사용자 결정: 이 대화의 후속 작업은 도구 > 모드 생성에 집중. 공통 서비스 상세 설계는 별도 대화에서 관리하며 기존 API-COM-001 논리 계약을 참조한다. MB-01\~20 유지. 다음 설계는 모드 생성 화면, 구성 명세, 병합/분리/관계/충돌/검증/버전 사용자 흐름 및 개별 AC 추적. 공통 엔진 구현 및 다른 대분류 상세 설계는 범위 밖. ; MB-01\~20과 HSET/CSET/W/LOC 대조: 명시 저장 등록, 전문 편집 라우팅, 구성 유형별 조회, 병합/분리 새 Workspace, 검증 revision 및 직접 Export 공통 계약 <mention url="https://app.notion.com/p/418c68f5db4c818c96ecf0c0581f5def">API-COM-001 — 공통 Viewer Service 계약 — v1.0</mention>에 상세화. 후속 몬스터/골동품/던전/마을은 capability 확장만 설계. 요구사항 승인 유지. ; 도구 → 모드 생성: 개별 설정 결과 통합·병합·분리·의존성·상하위·호환·충돌 관리. MB-01\~16 방향 채택, 세부 유형별 구성 승인. MB-01\~20 상세 요구사항 및 우선순위 사용자 승인(2026-12-03). 기술 검증 별도. 도감 → 설정으로 미지원 데이터 보완. ;  /  MB-01  /  목록  /  Workspace 목록  /  자동 등록·상태 조회  /  중복 없는 목록  /  P0  /  ; [WORK](https://app.notion.com/p/41cc68f5db4c815dad90f2931cf3eb83): 저장 Workspace 자동 등록은 MB-01/CSET-020 참조. 자동 저장 복구 초안과 명시 저장 구분. 병합은 새 Workspace; 직접 Export 유지. 실제 트랜잭션/패키징은 기술 검증 대상. |
| MB-02 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-02  /  AC-MB-02  /  구성 포함/제외  /  선택 변경 및 출처가 구성 명세에 반영  /  필수 참조 제외 시 영향 표시, 원본 불변  /  02,05  /  ;  /  MB-02  /  구성  /  선택 레코드  /  포함/제외·출처 추적  /  구성 명세  /  P0  /  |
| MB-03 | P1-TV-WRITE, P1-TV-GAME | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-03  /  AC-MB-03  /  복수 모드 병합  /  비교 및 승인 후 새 Workspace 생성  /  취소/실패 시 입력과 정상본 불변; 스킨 전문 기능 재사용  /  03,06  /  ;  /  MB-03  /  병합  /  복수 Workspace/모드  /  비교·선택 후 새 Workspace  /  입력 불변  /  P0  /  |
| MB-04 | P1-TV-WRITE, P1-TV-GAME | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-04  /  AC-MB-04  /  구성 분리  /  선택 항목으로 새 Workspace 생성  /  필수 참조 누락 표시; 실패 시 입력 불변  /  03,05  /  ;  /  MB-04  /  분리  /  선택 구성  /  필수 참조 검사  /  새 Workspace  /  P1  /  |
| MB-05 | P1-TV-GAME, P1-TV-SOURCE | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-05  /  AC-MB-05  /  누락 확인  /  누락 항목과 근거 및 담당 설정 표시  /  탐색 실패와 실제 누락 구분  /  04  /  ;  /  MB-05  /  누락  /  구성/참조  /  누락과 탐색 실패 구분  /  담당 설정 연결  /  P0  /  |
| MB-06 | P1-TV-GAME, P1-TV-LINK | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-06  /  AC-MB-06  /  관계 조회  /  직접/역참조와 근거 표시  /  미확인 관계를 확정하지 않음  /  02,04  /  ;  /  MB-06  /  관계  /  데이터 ID  /  근거 있는 관계 조회  /  관계 목록  /  P0  /  |
| MB-07 | P1-TV-GAME | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-07  /  AC-MB-07  /  의존성  /  필수/선택/외부 및 버전 조건 표시  /  필수 누락·순환 후보 표시, 필수 오류 출력 차단  /  05  /  ;  /  MB-07  /  의존성  /  모드/버전  /  필수·선택·외부 구분  /  누락/순환 후보  /  P0  /  |
| MB-08 | P1-TV-GAME | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-08  /  AC-MB-08  /  상하위 관계  /  부모/자식 관계 별도 기록  /  상하위 관계만으로 필수 의존성 단정 금지  /  05,07  /  ;  /  MB-08  /  상하위  /  모드 관계  /  부모/자식과 필수 의존성 분리  /  관계 명세  /  P1  /  |
| MB-09 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-09  /  AC-MB-09  /  호환 패치  /  대상 버전과 변경 근거 비교 후 새 패치 Workspace  /  대상 변경 시 재검증; 미확인 호환성 표시  /  03,07  /  ;  /  MB-09  /  호환 패치  /  대상 모드  /  버전·충돌 비교  /  패치 Workspace  /  P1  /  |
| MB-10 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-10  /  AC-MB-10  /  충돌  /  ID/경로/언어 키 비교 및 사용자 해결 이력  /  동일 ID만으로 확정 금지; 승인 없는 덮어쓰기 금지  /  02,03  /  ;  /  MB-10  /  충돌  /  ID/경로/언어 키  /  공통 Diff·사용자 선택  /  근거/해결 이력  /  P0  /  |
| MB-11 | P1-TV-GAME | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-11  /  AC-MB-11  /  권장 순서  /  근거와 제약을 포함한 권장 순서 표시  /  순환/미확인 규칙 표시; 실제 적용 금지  /  05,09  /  ;  /  MB-11  /  권장 순서  /  의존성  /  제약 및 순환 검사  /  권장 순서; 실제 적용 별도  /  P1  /  |
| MB-12 | P1-TV-PACKAGE | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-12  /  AC-MB-12  /  메타데이터  /  편집된 최종 정보가 출력 대상에 반영  /  내부 메타와 게임 메타 구분; 필수 누락 표시  /  08  /  ;  /  MB-12  /  메타  /  구성/기본 메타  /  최종 정보 편집  /  패키지 메타  /  P0  /  |
| MB-13 | P1-TV-WRITE | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-13  /  AC-MB-13  /  버전  /  저장 이력 조회 및 승인 복원  /  복원 실패 시 정상본 보존; 복원 후 재검증  /  03,07  /  ;  /  MB-13  /  버전  /  변경본  /  공통 이력·복원  /  버전 기록  /  P1  /  |
| MB-14 | P1-TV-UI, P1-TV-GAME | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-14  /  AC-MB-14  /  관계 시각화  /  관계 목록과 일치하는 그래프 표시  /  근거와 추정 구분; 미확인 관계 표시  /  04,05  /  ;  /  MB-14  /  시각화  /  관계 명세  /  근거/추정 구분  /  관계 그래프  /  P1  /  |
| MB-15 | P1-TV-GAME, P1-TV-PACKAGE | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-15  /  AC-MB-15  /  완성도 검증  /  오류/경고/미확인 및 근거 표시  /  필수 오류 및 미확인 필수 규칙 출력 차단  /  05  /  ;  /  MB-15  /  완성도  /  구성/검증  /  필수 오류·미확인 검사  /  검증 결과  /  P0  /  |
| MB-16 | P1-TV-PACKAGE | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-16  /  AC-MB-16  /  Export 전달  /  선택 저장본과 검증 결과를 모드 내보내기로 전달  /  직접/통합 경로 동일 최종 검증; 실패 기존 결과 보호  /  08,09  /  ;  /  MB-16  /  Export  /  검증 Workspace  /  데이터 파일 > 모드 내보내기 전달  /  최종 검증 요청  /  P0  /  |
| MB-17 | P1-TV-SOURCE | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-17  /  AC-MB-17  /  유형별 구성  /  유형별 개수·ID·출처·포함 상태 표시  /  미분류 항목 Custom/Unknown 표시; 중복 집계 금지  /  02  /  ;  /  MB-17  /  유형별 구성  /  레코드/리소스  /  메뉴와 독립된 유형 분류  /  유형별 개수·ID·출처·포함 상태  /  P0  /  |
| MB-18 | P1-TV-UI, P1-TV-SOURCE | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-18  /  AC-MB-18  /  다중 조회  /  출처/상태/관계/파일 전환 시 동일 구성 및 선택 유지  /  전환으로 구성 변경·중복 집계 금지  /  02  /  ;  /  MB-18  /  다중 조회  /  동일 구성 명세  /  출처/상태/관계/파일 기준 전환  /  선택 유지; 집계 중복 방지  /  P0  /  |
| MB-19 | P1-TV-LINK, P1-TV-WRITE | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-19  /  AC-MB-19  /  설정 연동  /  전문 설정 우선, 없으면 도감 설정으로 이슈 문맥 전달  /  미지원 편집을 성공으로 표시하지 않음  /  04  /  ;  /  MB-19  /  도감 설정 연동  /  누락/미지원 이슈  /  담당 설정 없으면 도감 설정 이동  /  Workspace/이슈 문맥 유지  /  P0  /  ; RES-02: MB-19 및 AC-MB-19의 과거 도감 설정 fallback을 v1에서 적용하지 않는다. 지원되는 담당 설정으로 이슈/Workspace 문맥 전달, 미지원이면 사유 표시 및 이슈 문맥 유지, 성공 처리 금지. v2 라우팅은 이력 보존.<br />기존 원문 및 승인 이력 보존. 구현/검증 완료 아님. |
| MB-20 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [MB](https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351):  /  MB-20  /  AC-MB-20  /  재검증  /  수정 후 영향 참조·상하위·패치 상태 갱신  /  이전 검증 무효화; 최신 검증 전 출력 차단  /  07,08  /  ;  /  MB-20  /  재검증  /  수정 결과  /  영향 참조 및 상하위/패치 재검증  /  이전 검증 무효화·상태 갱신  /  P0  /  |
| MCP-001 | P1-TV-AUTH | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): 사용자 확정: AI 연동은 프로그램 전역 공통 기능. 기존 CFG-01\~08 유지, CFG-09 추가. 요구사항 원문은 <mention url="https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d">SDD-MCP-001 — 외부 AI 연동 요구사항 — v1.0</mention> MCP-001\~015/C01\~12/T01\~10을 참조하며 중복 ID를 생성하지 않는다. 기본 OFF, 연결 상태/재연결, Source/Workspace 범위, 조회 기본 허용, 도구 목록, 변경·삭제·덮어쓰기·Export 명시 승인, 로그 및 연결 테스트. 자체 AI 채팅 제외. 실제 전송/인증/승인 UI와 기술 검증 미완료. 기존 276개 집계는 CFG-01\~08 당시 집계로 보존. 공통 설계: <mention url="https://app.notion.com/p/42bc68f5db4c818fb930c7f3bee82241">프로젝트 공통 설계 (Common Design)</mention>. ; [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-001  /  설정 ON/OFF  /  외부 연결 허용 상태 관리, 기본 OFF  /  비활성 상태 호출 거부, 일반 UI 유지  /  P0  /  |
| MCP-002 | P1-TV-AUTH | V1_PLAN | [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-002  /  외부 클라이언트 연결  /  MCP 초기화·기능 협상·연결 확인  /  연결 상태, 실패 사유, 재연결 가능  /  P1  /  |
| MCP-003 | P1-TV-AUTH | V1_PLAN | [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-003  /  도구 목록 요청  /  구현 및 권한 확인된 서비스만 등록  /  도구 이름·설명·입력 규격, 미구현 도구 미노출  /  P1  /  |
| MCP-004 | P1-TV-AUTH | V1_PLAN | [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-004  /  검색어·필터·Source  /  기존 Search/Data Index 조회  /  페이지 단위 결과, record\_id·data\_id·Source 보존  /  P1  /  |
| MCP-005 | P1-TV-AUTH | V1_PLAN | [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-005  /  record\_id·언어  /  기존 Viewer/Localization 서비스 호출  /  정규화 값·원본 근거·누락 상태, ID fallback 유지  /  P1  /  |
| MCP-006 | P1-TV-AUTH | V1_PLAN | [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-006  /  record\_id·관계 범위  /  기존 Relation Index 정방향/역방향 조회  /  근거 있는 연결, 추론은 별도 제안으로만 표시  /  P1  /  |
| MCP-007 | P1-TV-AUTH | V1_PLAN | [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-007  /  분석 대상·비교 기준  /  검증된 스탯·스킬·효과·전투/던전 데이터 제공  /  외부 AI 분석에 필요한 수치·조건·출처·미지원 상태  /  P1  /  |
| MCP-008 | P1-TV-AUTH | V1_PLAN | [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-008  /  Workspace 대상·변경 요청  /  기존 편집 서비스로 변경안 미리보기  /  변경 전후·영향 범위·충돌·검증 결과; 아직 저장 안 함  /  P1  /  |
| MCP-009 | P1-TV-AUTH | V1_PLAN | [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-009  /  승인된 변경안·revision  /  승인과 현재 상태 재확인 후 Workspace에만 적용  /  성공/Skip/실패 구분, 변경 이력, 원본 불변  /  P0  /  |
| MCP-010 | P1-TV-AUTH | V1_PLAN | [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-010  /  Workspace·검증 요청  /  기존 Validation 서비스 호출  /  오류·경고·미검증 구분, 오류 시 Export 차단  /  P1  /  |
| MCP-011 | P1-TV-AUTH | V1_PLAN | [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-011  /  검증된 Workspace·출력 요청  /  별도 승인 후 기존 Custom Mod Export  /  출력 경로·결과·실패 원인; 원본 덮어쓰기 금지  /  P1  /  |
| MCP-012 | P1-TV-AUTH | V1_PLAN | [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-012  /  접근 정책·도구 호출  /  최소 권한·등록 경로·대상 검사  /  범위 밖/원본 쓰기/임의 명령 거부  /  P0  /  |
| MCP-013 | P1-TV-AUTH | V1_PLAN | [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-013  /  요청 및 결과  /  작업 이력·오류 기록, 민감정보 제외  /  시각·도구·대상·승인·결과 추적  /  P0  /  |
| MCP-014 | P1-TV-AUTH | V1_PLAN | [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-014  /  실패·중단·동시 변경  /  중복 적용 방지, 저장 충돌 검출, 기존 저장본 보호  /  안전 실패 및 재시도 가능, 부분 성공 명시  /  P0  /  |
| MCP-015 | P1-TV-AUTH | V1_PLAN | [MCP](https://app.notion.com/p/42ac68f5db4c819f9672dd39f814921d):  /  MCP-015  /  지원 기능 요청  /  기존 모드/스킨/번역/설명집 서비스 재사용  /  기존 기능의 범위 내 결과; 미구현은 미지원  /  P2  /  |
| MOD-001 | P1-TV-GAME, P1-TV-SOURCE | V1_PLAN | [MOD](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9): MOD-001\~005/ADV 기존 유지. 설치 모드 목록·태그·활성화·순서·Diff·충돌 후보와 제작 Workspace 통합(MB-01\~20) 분리. 활성화/순서 내부 계획과 실제 게임 적용 구분, 적용 전 영향 확인, 실패 시 상태 명시, 동일 ID만으로 충돌 확정 금지. 문서 출력은 PPTX/XLSX/DOCX/TXT, Custom Mod 별도. 수락 기준 후보: 설치 모드 원본 불변, 충돌 후보 근거 표시, 순서 변경 결과와 실제 적용 여부 구분. 신규 추천 승인 대기. ; MB-01\~20 확정. 모드 관리 MOD-001\~005는 설치 모드 관리, 모드 생성은 제작 Workspace 구성·통합 담당. ADV-004는 CSET-013으로 연결. ; 모드 생성 상세 요구사항은 <mention url="https://app.notion.com/p/42bc68f5db4c81df84b2c21e9d959351">SDD-MOD-BUILDER-001 — 모드 생성 요구사항 — v1.0</mention> 참조. ADV-004 게임 규칙 편집 및 미지원 데이터 보완은 <mention url="https://app.notion.com/p/42bc68f5db4c8186a208da78ac6c7d1d">SDD-CODEX-SETTING-001 — 도감 설정 요구사항 — v1.0</mention>에서 담당하며 실제 Override 가능성 검증 유지. MOD-001\~005 기존 모드 관리 책임 유지. ; MODMETA-001\~002, MOD-001\~005, ADV-001\~004. ;  /  MOD-001  /  이름/Title/Version/Language/Tags/Source 목록  /  원본 메타 존재 여부 확인  /  |
| MOD-002 | P1-TV-SOURCE | V1_PLAN | [MOD](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9):  /  MOD-002  /  Local/Steam 등 Source 구분  /  Source Manager 연동  /  |
| MOD-003 | P1-TV-GAME, P1-TV-CONFIG | V1_PLAN | [MOD](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9):  /  MOD-003  /  Mod 활성화 관리  /  프로그램 내부 상태와 실제 게임 적용 분리  /  |
| MOD-004 | P1-TV-GAME, P1-TV-CONFIG | V1_PLAN | [MOD](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9):  /  MOD-004  /  Mod 적용 순서 관리  /  게임의 실제 Load/Override 규칙 조사 필요  /  |
| MOD-005 | P1-TV-GAME, P1-TV-SOURCE | V1_PLAN | [MOD](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9):  /  MOD-005  /  동일 Data ID/Resource 변경으로 충돌 후보 탐지  /  동일 ID ≠ 실제 충돌, 유형별 분석 규칙 필요  /  |
| MODMETA-001 | P1-TV-GAME, P1-TV-PACKAGE, P1-TV-WRITE | V1_PLAN | [MOD](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9): MODMETA-001\~002, MOD-001\~005, ADV-001\~004. |
| MODMETA-002 | P1-TV-GAME, P1-TV-PACKAGE, P1-TV-WRITE | V1_PLAN | [MOD](https://app.notion.com/p/418c68f5db4c81e2bd5df2d5e7bd7cc9): MODMETA-001\~002, MOD-001\~005, ADV-001\~004. |
| NAV-001 | P1-TV-LINK | V1_PLAN | [COM1](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee): SRC-001\~004는 CFG-02 P-01\~32를 참조한다. 원본 네 출처(사용자 커스텀 포함)는 읽기 전용, 편집은 Workspace Copy만 허용한다. 기존 User Custom 편집 가능 문구는 이 기준으로 대체한다. 동일 실제 경로 중복 방지, 권한·실경로·중첩 검증, 정상 출처 독립 사용, 오류 경로 의존 기능만 제한. Viewer는 공통 경로/Scanner/Index를 사용하며 개별 탐색 금지. 동일 data\_id 복수 출처 유지, RecordRef와 NAV-001\~006 설계 방향 참조. 게임 Override 미검증. |
| NAV-002 | P1-TV-LINK | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  NAV-002  /  특정 데이터 직접 이동  /  대상 record\_id 등 식별자를 전달하여 상세 데이터 자동 선택. 동일 ID의 출처 구분 유지  /  |
| NAV-003 | P1-TV-LINK | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  NAV-003  /  미구현 Viewer 처리  /  목적지를 등록하고 미구현 안내 또는 비활성화. 가짜 상세 화면 생성 금지  /  |
| NAV-004 | P1-TV-LINK | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  NAV-004  /  이전 화면 복귀  /  기존 영웅 및 선택 상태 복원  /  |
| NAV-005 | P1-TV-LINK | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  NAV-005  /  공통 연결 컴포넌트  /  모든 Viewer에서 재사용하며 대상 Viewer 구현과 분리  /  |
| NAV-006 | P1-TV-LINK | V1_PLAN | [VIEW](https://app.notion.com/p/41cc68f5db4c81c9a3cacb5a56eca69a):  /  NAV-006  /  데이터 연결 검증  /  Direct ID 또는 실제 파일 참조 등 근거가 확인된 관계만 연결  /  |
| P-01 | P1-TV-PATH | V1_PLAN | 최초 실행 시 자동 탐색 |
| P-02 | P1-TV-PATH | V1_PLAN | Steam/GOG/수동 설치 지원 방향 |
| P-03 | P1-TV-PATH | V1_PLAN | 레지스트리, Steam 라이브러리, 기본 설치 경로 중심 탐색 |
| P-04 | P1-TV-PATH | V1_PLAN | 복수 게임 설치 후보 발견 시 사용자 선택 |
| P-05 | P1-TV-PATH | V1_PLAN | 탐색 실패 시 수동 등록 안내 |
| P-06 | P1-TV-PATH | V1_PLAN | 직접 입력, 폴더 선택, Drag & Drop |
| P-07 | P1-TV-PATH | V1_PLAN | Base Game/Workspace/Export 각 단일, Local Mods/Workshop/User Custom Mods 복수 등록 |
| P-08 | P1-TV-PATH | V1_PLAN | 사용자 요청 시 자동 탐색 재실행 |
| P-09 | P1-TV-PATH | V1_PLAN | 검증 후 적용 버튼으로 저장 |
| P-10 | P1-TV-PATH | V1_PLAN | 필수 폴더 및 실행 파일 기반 설치 검증 |
| P-11 | P1-TV-PATH | V1_PLAN | 모드 파일 및 디렉터리 구조 검증 |
| P-12 | P1-TV-PATH | V1_PLAN | 동일 실제 경로 중복 등록 차단 |
| P-13 | P1-TV-PATH | V1_PLAN | 상하위 중첩 충돌 검사 및 중복 탐색 방지 |
| P-14 | P1-TV-PATH | V1_PLAN | 경로별 필요 읽기/쓰기 권한 검사 |
| P-15 | P1-TV-PATH | V1_PLAN | 폴더 소실 시 등록값 유지 및 오류 표시 |
| P-16 | P1-TV-PATH | V1_PLAN | 재검사 성공 시 정상 상태 복원 |
| P-17 | P1-TV-PATH | V1_PLAN | 빈 모드 폴더 등록 허용, 0개 표시 |
| P-18 | P1-TV-PATH | V1_PLAN | 미존재 Workspace/Export 폴더는 사용자 확인 후 생성 |
| P-19 | P1-TV-PATH | V1_PLAN | Symlink/Junction 실제 경로 검증 및 허용 범위 탈출 차단 |
| P-20 | P1-TV-PATH | V1_PLAN | 변경 출처만 재탐색 및 인덱스 갱신 |
| P-21 | P1-TV-PATH | V1_PLAN | 경로 삭제는 등록 정보만 제거 |
| P-22 | P1-TV-PATH | V1_PLAN | 게임 경로 변경 시 기존 Workspace 유지 |
| P-23 | P1-TV-PATH | V1_PLAN | Workspace 변경 시 기존 파일 유지/이동/취소 선택 |
| P-24 | P1-TV-PATH | V1_PLAN | Export 변경 시 기존 결과물 유지, 이후 새 경로 사용 |
| P-25 | P1-TV-PATH | V1_PLAN | 저장/Export 진행 중 관련 경로 변경 제한 |
| P-26 | P1-TV-PATH | V1_PLAN | 확인 후 기본 경로 복원, 실제 파일 유지 |
| P-27 | P1-TV-PATH | V1_PLAN | OS 파일 탐색기로 경로 열기 |
| P-28 | P1-TV-PATH, P1-TV-RIGHTS | V1_PLAN | DDTools 및 SkinPacker 실제 소스의 경로 탐색 알고리즘 분석 후 재사용 |
| P-29 | P1-TV-PATH | V1_PLAN | 게임/모드 경로 미등록·오류에도 프로그램 실행 및 접근 보장 |
| P-30 | P1-TV-PATH | V1_PLAN | 오류 경로에 의존하는 기능만 제한, 정상 출처 및 독립 기능 유지 |
| P-31 | P1-TV-PATH | V1_PLAN | 사용 중 자동 재탐색 및 수동 등록으로 복구 가능 |
| P-32 | P1-TV-PATH | V1_PLAN | 공통 경로 탐색 서비스로 통합, Viewer별 중복 탐색 금지 |
| Q-01 | P1-TV-SEARCH | V1_PLAN | 자동 검색/Enter 검색 선택 |
| Q-02 | P1-TV-SEARCH | V1_PLAN | 기본 자동 검색 |
| Q-03 | P1-TV-SEARCH | V1_PLAN | 마지막 입력 후 300ms 지연 |
| Q-04 | P1-TV-SEARCH | V1_PLAN | 최소 1글자 |
| Q-05 | P1-TV-SEARCH | V1_PLAN | 대소문자 구분 옵션, 기본 미구분 |
| Q-06 | P1-TV-SEARCH | V1_PLAN | 앞뒤 공백 제거 |
| Q-07 | P1-TV-SEARCH | V1_PLAN | AND/OR 지원, 기본 AND |
| Q-08 | P1-TV-SEARCH | V1_PLAN | 큰따옴표 정확한 문구 검색 |
| Q-09 | P1-TV-SEARCH | V1_PLAN | X 및 Esc 검색어 초기화 |
| Q-10 | P1-TV-SEARCH | V1_PLAN | 이전 검색 취소, 최신 검색 우선 |
| Q-11 | P1-TV-SEARCH | V1_PLAN | 한글 조합 완료 후 검색 |
| Q-12 | P1-TV-SEARCH | V1_PLAN | 전체/시작/부분 일치 |
| Q-13 | P1-TV-SEARCH | V1_PLAN | 기본 부분 일치 |
| Q-14 | P1-TV-SEARCH | V1_PLAN | 이름/ID/설명/값/파일명 필드 검색 |
| Q-15 | P1-TV-SEARCH | V1_PLAN | 데이터 유형 복수 선택 |
| Q-16 | P1-TV-SEARCH | V1_PLAN | 공통 출처 범위 내 모드 추가 필터 |
| Q-17 | P1-TV-SEARCH | V1_PLAN | 현재 표시/참조/전체 언어 검색 |
| Q-18 | P1-TV-SEARCH | V1_PLAN | 제외 단어 검색 |
| Q-19 | P1-TV-SEARCH | V1_PLAN | Regex 옵션, 기본 비활성 |
| Q-20 | P1-TV-SEARCH | V1_PLAN | 유사 검색 옵션, 기본 비활성 |
| Q-21 | P1-TV-SEARCH | V1_PLAN | 검색 옵션 기본값 복원 |
| Q-22 | P1-TV-SEARCH | V1_PLAN | 이름/ID/유형/출처/일치 문장 표시 |
| Q-23 | P1-TV-SEARCH | V1_PLAN | 검색어 강조 옵션, 기본 활성 |
| Q-24 | P1-TV-SEARCH | V1_PLAN | 관련도/이름/ID/유형/출처 정렬, 기본 관련도 |
| Q-25 | P1-TV-SEARCH | V1_PLAN | 유형별 그룹화 선택, 통합검색 기본 활성 |
| Q-26 | P1-TV-SEARCH | V1_PLAN | 그룹별 결과 수 |
| Q-27 | P1-TV-SEARCH | V1_PLAN | 간단한 결과 미리보기 |
| Q-28 | P1-TV-SEARCH | V1_PLAN | 결과 없음 시 검색어/필터 확인 안내 |
| Q-29 | P1-TV-SEARCH | V1_PLAN | 가상 스크롤 또는 페이지 로딩 |
| Q-30 | P1-TV-SEARCH | V1_PLAN | Back 정책에 따라 검색 조건 복원 |
| Q-31 | P1-TV-SEARCH | V1_PLAN | 삭제된 결과는 해당 목록 이동 및 안내 |
| Q-32 | P1-TV-SEARCH | V1_PLAN | 최근 검색어 20개 |
| Q-33 | P1-TV-SEARCH | V1_PLAN | 중복 검색어 최신 위치 이동 |
| Q-34 | P1-TV-SEARCH | V1_PLAN | 재시작 후 기록 유지 |
| Q-35 | P1-TV-SEARCH | V1_PLAN | 개별/전체 기록 삭제 |
| Q-36 | P1-TV-SEARCH | V1_PLAN | 기록 저장 기본 활성, 비활성 가능 |
| Q-37 | P1-TV-SEARCH | V1_PLAN | 이름/ID 자동완성 옵션, 기본 활성 |
| Q-38 | P1-TV-SEARCH | V1_PLAN | 자동완성 최대 10개 |
| Q-39 | P1-TV-SEARCH | V1_PLAN | 검색 및 필터 조건 저장, 데이터 즐겨찾기와 분리 |
| Q-40 | P1-TV-SEARCH | V1_PLAN | 인덱스 디스크 저장 및 재사용 |
| Q-41 | P1-TV-SEARCH | V1_PLAN | 수정 시간/크기 확인, 필요 시 해시 |
| Q-42 | P1-TV-SEARCH | V1_PLAN | 변경 데이터 자동 백그라운드 증분 갱신, 기본 활성 |
| Q-43 | P1-TV-SEARCH | V1_PLAN | 수동 변경 검사 및 갱신 |
| Q-44 | P1-TV-SEARCH | V1_PLAN | 확인 후 전체 재구축 |
| Q-45 | P1-TV-SEARCH | V1_PLAN | 정상/갱신 중/오류/미생성 상태 |
| Q-46 | P1-TV-SEARCH | V1_PLAN | 마지막 갱신/레코드 수/용량 |
| Q-47 | P1-TV-SEARCH | V1_PLAN | 갱신 중 기존 정상 인덱스 사용 |
| Q-48 | P1-TV-SEARCH | V1_PLAN | 오류 데이터만 제외, 정상 데이터 유지 |
| Q-49 | P1-TV-SEARCH | V1_PLAN | 안전 시점 취소 및 기존 인덱스 유지 |
| Q-50 | P1-TV-SEARCH | V1_PLAN | 백그라운드 처리, UI 응답 유지 |
| Q-51 | P1-TV-SEARCH | V1_PLAN | 업데이트 시 인덱스 호환성 검사 및 필요 시 재구축 |
| Q-52 | P1-TV-SEARCH, P1-TV-RIGHTS | V1_PLAN | DDTools 효과 검색기 [indexer.py](http://indexer.py) 파싱/검색/요약 로직 분석 및 재사용 |
| R-01 | P1-TV-UI | MENU_POLICY_V2_DETAIL_SEPARATE | 몬스터 도감 추가 / 출현 정보, 출현 던전, 관련 퀘스트를 몬스터 구성에서 도감으로 이동 |
| R-02 | P1-TV-UI | MENU_POLICY_V2_DETAIL_SEPARATE | 질병 독립 메뉴 분리 / 기벽과 질병의 데이터 분류 분리, 관련 데이터 참조 유지 |
| R-03 | P1-TV-UI | MENU_POLICY_V2_DETAIL_SEPARATE | 스킬 독립 메뉴 추가 / 영웅·몬스터 공통 스킬 조회 후보 |
| R-04 | P1-TV-UI | MENU_POLICY_V2_DETAIL_SEPARATE | 나레이션 복원 / 공통 나레이션 관리 후보 |
| R-05 | P1-TV-UI | MENU_POLICY_V2_DETAIL_SEPARATE | 일지 복원 / 게임 내 일지 데이터 관리 후보 |
| R-06 | P1-TV-UI | MENU_POLICY_V2_DETAIL_SEPARATE | 사운드 / 영상 복원 / 공통 미디어 리소스 관리 후보 |
| R-07 | P1-TV-UI | MENU_POLICY_V2_DETAIL_SEPARATE | 마을 설정 명칭 통일 / 마을 상세 설정 → 마을 설정 |
| R-08 | P1-TV-UI | MENU_POLICY_V2_DETAIL_SEPARATE | 공통 화면 역할 통일 / 목록: 탐색·선택, 뷰어: 시각화, 구성: 구조·수치 조회, 도감: 설명·관계 조회, 스킨: 외형 관리, 설정: 데이터 편집. 모든 대분류에 동일한 메뉴를 강제하지 않음 |
| R-09 | P1-TV-UI | MENU_POLICY_V2_DETAIL_SEPARATE | 기타 게임 설정 통합 검토 / 게임 데이터 설정으로 통합하는 방향 승인, 세부 범위 및 실제 통합 여부는 후속 검토 |
| READ-001 | P1-TV-PATH, P1-TV-SOURCE | V1_PLAN | [EDIT](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2): READ-001, WRITE-001, EXPORT-001, Import 충돌 상태, Excel/PowerPoint. ;  /  READ-001  /  Base/Local/Steam/User Custom 파일  /  읽기 전용 조회  /  원본 Record  /  |
| S-01 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 반응형 / 창 너비 부족 시 아이콘 전용 자동 축소, 공간 확보 시 이전 상태 복원. 수동 접힘과 자동 축소 상태 분리. |
| S-02 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 최소 창 크기 / 와이어프레임 제작 및 주요 Viewer 검증 후 결정. 수치는 미확정. |
| S-03 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 메뉴 확장 / 화면 이동 후 고정 상태 유지. 사이드바 접기/펼치기 시 고정 상태 보존. |
| S-04 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 재시작 / 모든 소분류 접힘 및 고정 초기화. |
| S-05 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | Hover / 고정 상태 우선. 임시 확장은 최대 한 개, 동시 고정 메뉴 수 제한 없음. |
| S-06 | P1-TV-UI, P1-TV-RESOURCE | V1_PLAN | 최소화 / 화면 렌더링, 애니메이션, 소리, 영상 즉시 중지 또는 일시 정지. |
| S-07 | P1-TV-WRITE, P1-TV-SOURCE | V1_PLAN | 데이터 작업 / 저장, Export, 검색 인덱스 갱신, 파일 스캔은 최소화 중에도 계속 실행. |
| S-08 | P1-TV-UI, P1-TV-RESOURCE | V1_PLAN | 복원 / 최소화 이전 재생 위치 및 재생/정지 상태 복원. 일회성 효과음은 재생하지 않음. |
| S-09 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 단축키 / 충돌 대상 표시 및 중복 등록 차단. OS 예약 키 제한. |
| S-10 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 초기화 / 확인 후 전체 사용자 지정 단축키 미지정 상태로 복원. 개별 초기화 지원. |
| S-11 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 현재 메뉴 / Toolbar 프로그램 이름과 통합검색 사이에 대분류 : 소분류 표시. 홈 및 대분류 목록은 해당 이름만 표시. |
| S-12 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 공간 부족 / 말줄임 및 전체 메뉴 경로 Tooltip. 개별 데이터 이름과 ID는 Viewer 내부 제목에 표시. |
| SET-02-01 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  SET-02-01  /  기본/참조/빈 템플릿 선택  /  검증된 기본 구조/참조 기반/최소 Workspace  /  ;  /  SET-02-01\~04  /  신규 정보/템플릿  /  생성  /  방식별 구조 및 ID 오류  /  |
| SET-02-02 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  SET-02-02  /  단계별 제작 마법사  /  방식→정보→Workspace→데이터→리소스→추가 콘텐츠→편집→검증  /  |
| SET-02-03 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  SET-02-03  /  Hero ID 입력·검사  /  유효 ID 또는 중복/오류 안내  /  |
| SET-02-04 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  SET-02-04  /  템플릿별 자동 생성  /  검증된 폴더·데이터; 빈 템플릿 최소 구조  /  |
| SET-02-05 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  SET-02-05  /  참조 영웅 항목 선택  /  선택 복사 또는 지원되는 참조  /  ;  /  SET-02-05\~08  /  참조 영웅/리소스/언어  /  복사·연결  /  선택 범위, 올바른 참조 및 Localization  /  |
| SET-02-06 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  SET-02-06  /  ID 변경  /  소유 데이터/공용 참조 구분 및 내부 참조 검사; 일괄 치환 금지  /  |
| SET-02-07 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  SET-02-07  /  기존/사용자 리소스  /  등록·연결  /  |
| SET-02-08 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  SET-02-08  /  언어/문자열  /  Localization 초기 구조  /  |
| SET-02-09 | P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  SET-02-09  /  작업 중 저장·재개  /  Created/Editing/Incomplete/Invalid/Ready/Transferred 상태(명칭 설계용)  /  ;  /  SET-02-09\~10  /  미완성/완성 Workspace  /  저장·검증  /  상태/누락 안내, 오류 전달 차단  /  |
| SET-02-10 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc):  /  SET-02-10  /  필수 파일/ID/참조 검증  /  누락 안내, 미완성 저장 허용, 오류 전달 차단  /  |
| SET-03 | P1-TV-GAME | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc): 현행 단일 기준 문서. 기존 영웅 수정 및 신규 영웅 제작을 위한 요구사항. SET-01/02 사용자 개별 승인, SET-03\~10 사용자 위임에 따른 권장안 채택. Confirmed는 요구사항 결정 상태이며 구현/게임 검증 완료가 아니다.<br />원본: <mention url="https://app.notion.com/p/42ac68f5db4c8160b39eccb19556bc24">REQ-HERO-SETTING-001 — 영웅 설정 요구사항 — v1.0</mention><br />공통: <mention url="https://app.notion.com/p/42ac68f5db4c8125a96bdad453fb2049">REQ-HERO-001 — 영웅 공통 요구사항 — v1.1</mention> ; ### SET-03 — 추가 콘텐츠 ;  /  SET-03  /  선택 콘텐츠  /  추가/제거  /  선택 범위 및 의존성, 근거 있는 관계  /  ; 2026-12-03 KST: 기존 영웅 설정 문서의 승인 사항 및 위임 결정을 통합하여 SDD 단일 기준으로 이관. 기존 문서는 이력 보존. SET-01/02 직접 승인, SET-03\~10 위임 결정. 기술 검증 미완료. 기존 HERO/HERO-VIS 공통 추적 매핑은 공통 문서 유지; HERO-VIS 개별 원본 매핑 미확인. |
| SET-04 | P1-TV-GAME, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc): ### SET-04 — 중복 및 충돌 ;  /  SET-04  /  충돌 데이터  /  검사·해결  /  출처/근거/해결 결과, 무단 덮어쓰기 없음  /  |
| SET-05 | P1-TV-RESOURCE, P1-TV-PATH | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc): ### SET-05 — 의존성 ;  /  SET-05  /  리소스  /  등록·검증  /  의존성/누락/경로 오류, 원본 불변  /  |
| SET-06 | P1-TV-UI, P1-TV-GAME | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc): ### SET-06 — 제작 가이드 ;  /  SET-06  /  필드/누락  /  도움말  /  근거 있는 규격/예시/제작법 및 미검증 표시  /  |
| SET-07 | P1-TV-PACKAGE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc): HSET-CORE-009 및 SET-07/08 연동 보강: 명시 저장된 영웅 작업은 모드 생성 목록에 자동 등록하되 직접 Export 경로 유지. 통합 누락 이슈는 담당 설정으로 이동하며 전용 설정이 없는 데이터는 도감 설정으로 연결. 수정 후 영향 범위 재검증. 영웅 전용 편집·스킨 책임 유지. ; ### SET-07 — 출력 목적 ;  /  SET-07  /  목적/검증 결과  /  전달  /  담당 도구 전달, 직접 패키징 없음  /  |
| SET-08 | P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc): ### SET-08 — 흐름 ;  /  SET-08  /  Workspace  /  편집·저장·검증  /  중간 복구/오류 복귀/재검증/기본 내보내기 경로  /  |
| SET-09 | P1-TV-GAME, P1-TV-RESOURCE, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc): ### SET-09 — 공통 편집 엔진 ;  /  SET-09  /  UI/이미지  /  공통 엔진 호출  /  지원 편집/미리보기/Workspace 결과, Atlas 보호  /  |
| SET-10 | P1-TV-RESOURCE, P1-TV-WRITE | V1_PLAN | [SETTING](https://app.notion.com/p/42ac68f5db4c81979413d14d06016adc): ### SET-10 — GIF ;  /  SET-10  /  GIF  /  미리보기·추출  /  선택/전체 PNG, 원본 불변, 직접 게임 적용 제외  /  |
| SM-001 | P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  SM-001  /  고유 규칙 및 관련 데이터 탐색  /  ; 사용자 승인: REV-01\~09 및 기능별 우선순위. HB-011은 HB-U01/U02 및 SM-001\~012로 통합한다. HB-C04/05/07, HC-C03 결정은 현행 명세에 포함한다.<br />특수 메커니즘 전체 P2 확정. 조회와 시뮬레이션 지원 범위를 분리하고 실제 근거만 사용한다. 일반 효과·특수 이벤트와 구분한다. ;  /  SM-001  /  고유 규칙이 있는 데이터에서 근거와 관련 참조를 반환  /  P2  /  ;  /  HERO-010  /  HB-U01/U02, SM-001\~012  /    /  |
| SM-002 | P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  SM-002  /  존재하는 영웅만 표시  /  ;  /  SM-002  /  존재 확인 시 표시, 미존재 시 숨김, 탐색 실패 별도 표시  /  P2  /  |
| SM-003 | P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  SM-003  /  복수 메커니즘 지원  /  ;  /  SM-003  /  복수 규칙이 존재하면 각각 조회 가능  /  P2  /  |
| SM-004 | P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  SM-004  /  형태·태세·자원·단계 상태 표시  /  ;  /  SM-004  /  실제 지원 상태와 현재 값을 표시  /  P2  /  |
| SM-005 | P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  SM-005  /  발동 조건·사용 제한 표시  /  ;  /  SM-005  /  실제 발동 조건 및 제한 표시  /  P2  /  |
| SM-006 | P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  SM-006  /  지원 가능한 가상 상태 변경  /  ;  /  SM-006  /  지원 상태만 가상 변경, 원본 불변  /  P2  /  |
| SM-007 | P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  SM-007  /  최종 능력치 연동  /  ;  /  SM-007  /  검증된 상태 변화에 따른 최종 스탯 반영  /  P2  /  |
| SM-008 | P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  SM-008  /  사용 가능 스킬 연동  /  ;  /  SM-008  /  검증된 상태에 따른 사용 가능 스킬 반영  /  P2  /  |
| SM-009 | P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  SM-009  /  뷰어에 상태 및 관련 데이터 전달  /  ;  /  SM-009  /  가상 상태 및 관련 데이터를 뷰어에 전달  /  P2  /  |
| SM-010 | P1-TV-GAME, P1-TV-LINK | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  SM-010  /  도감 배경·스토리·전용 콘텐츠 연결  /  ;  /  SM-010  /  동일 메커니즘 참조로 도감 배경 및 콘텐츠 연결, 중복 파싱 금지  /  P2  /  ; [CODEX](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7):  /  SM-010  /  특수 메커니즘 참조  /  배경·스토리·전용 콘텐츠 연결  /  게임 동작·계산은 구성, 도감은 근거 있는 배경 및 링크  /  P2  /  ;  /  HERO-010 관련 특수 메커니즘  /  SM-010 (구성 공통 참조)  /  ;  /  HD-U03, HD-U04, SM-010은 P2 확정. P1 더보기는 기본 관련 데이터 참조로 제공하고 전용/관련 분류 확장은 P2에서 구현한다. SM-010은 구성의 동일 요구사항을 참조하는 연동이며 독립 중복 구현하지 않는다. 모든 AC 미검증. 기술 검증 및 상세 설계는 Plan 인계.  /    /  |
| SM-011 | P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  SM-011  /  원본·모드 동일 기준  /  ;  /  SM-011  /  원본 및 모드에 동일 근거 기준 적용  /  P2  /  |
| SM-012 | P1-TV-GAME | V1_PLAN | [BUILD](https://app.notion.com/p/42ac68f5db4c810cb520f5f6ea9b738c):  /  SM-012  /  분석 불가·미지원 구분  /  ;  /  SM-012  /  분석 불가와 미지원 구분, 임의 계산 금지  /  P2  /  |
| SRC-001 | P1-TV-SOURCE, P1-TV-PATH | V1_PLAN | [COM1](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee): SRC-001\~004는 CFG-02 P-01\~32를 참조한다. 원본 네 출처(사용자 커스텀 포함)는 읽기 전용, 편집은 Workspace Copy만 허용한다. 기존 User Custom 편집 가능 문구는 이 기준으로 대체한다. 동일 실제 경로 중복 방지, 권한·실경로·중첩 검증, 정상 출처 독립 사용, 오류 경로 의존 기능만 제한. Viewer는 공통 경로/Scanner/Index를 사용하며 개별 탐색 금지. 동일 data\_id 복수 출처 유지, RecordRef와 NAV-001\~006 설계 방향 참조. 게임 Override 미검증. ; SRC-001\~004, VIEW-COM-001\~005, Data ID·이름·Source·Localization·Raw Data. ;  /  SRC-001  /  게임 설치 폴더  /  게임 파일 스캔, 유형 분류, Index 구성  /  Base Game 데이터  /  |
| SRC-002 | P1-TV-SOURCE, P1-TV-PATH | V1_PLAN | [COM1](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee):  /  SRC-002  /  로컬 Mod 폴더  /  모드 파일 재귀 탐색 및 구분  /  Local Mod 데이터  /  |
| SRC-003 | P1-TV-SOURCE, P1-TV-PATH | V1_PLAN | [COM1](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee):  /  SRC-003  /  Steam Workshop 경로  /  Workshop 모드 구조 분석  /  Steam Mod 데이터  /  |
| SRC-004 | P1-TV-SOURCE, P1-TV-PATH | V1_PLAN | [COM1](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee):  /  SRC-004  /  사용자 지정 파일/폴더  /  지정 리소스 분석  /  User Custom Mod 데이터  /  |
| T-01 | P1-TV-SEARCH | V1_PLAN | 검색 대상 / 이름, ID, 설명, 데이터 값, 파일명. 데이터 유형별 검색 필드를 정의한다. Raw Data 전체 문자열 및 번역 도구의 독립 번역 검색은 제외한다. |
| T-02 | P1-TV-SEARCH | V1_PLAN | 정렬 / 이름·ID 완전 일치 → 시작 부분 일치 → 일부 일치 → 설명 → 데이터 값·파일명 일치. 동일 순위는 이름순, 출처 별도 표시. |
| T-03 | P1-TV-SOURCE, P1-TV-SEARCH | V1_PLAN | 그룹화 / 동일 레코드의 여러 일치 필드를 하나의 결과로 그룹화. 서로 다른 모드의 동일 ID는 별도 레코드로 표시. |
| T-04 | P1-TV-SEARCH, P1-TV-LINK | V1_PLAN | 이동·강조 / 결과 클릭 시 해당 Viewer 레코드 및 가능한 경우 해당 탭·필드로 이동. 검색어 강조 유지, 검색 해제 또는 새 검색 시 초기화. |
| T-05 | P1-TV-SEARCH, P1-TV-SOURCE | V1_PLAN | 인덱스 / 변경 레코드 증분 갱신. 최초 실행 및 손상 시 전체 생성, 일반 실행 시 검증·재사용. |
| T-06 | P1-TV-CONFIG | V1_PLAN | 언어 충돌 / 동일 내용은 중복 차단, 동일 언어·역할의 다른 내용은 최신 수정 시각 우선. 수정 시각 동률이면 기존 유지/신규 적용/취소 선택. |
| T-07 | P1-TV-CONFIG | V1_PLAN | 대체 언어 / 영어를 기본 언어로 지정. 선택 언어에 키가 없으면 영어, 영어에도 없으면 내부 번역 키 표시. 누락 키는 중복 없이 로그 기록. |
| T-08 | P1-TV-CONFIG | V1_PLAN | 언어 유지 / 최초 실행 시 OS 언어 감지, 미지원 시 영어. 변경 즉시 적용·저장, 재시작 시 마지막 선택 유지. 선택 언어 파일 삭제 시 영어 적용 및 알림. |
| T-09 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 페이지 즐겨찾기 / Toolbar 아이콘 클릭으로 현재 페이지 등록, 재클릭으로 해제. |
| T-10 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 데이터 즐겨찾기 / 목록 및 Viewer 상세 화면에 개별 레코드 즐겨찾기 버튼 배치. |
| T-11 | P1-TV-WRITE | V1_PLAN | 종료 / 미저장 변경 확인, 진행 중인 저장·Export 완료 대기 또는 안전한 취소. 실패 시 오류 표시 및 종료 중단. |
| UI-HOME-001 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 기본 화면 / 프로그램 실행 시 표시한다. |
| UI-HOME-002 | P1-TV-LINK | V1_PLAN | 로고 버튼 / 상단 로고 클릭 시 기본 화면으로 이동한다. |
| UI-HOME-003 | P1-TV-INSTALL | V1_PLAN | 게임 버전 / 설치된 다키스트 던전의 게임 버전을 표시한다. 프로그램 버전과 구분한다. |
| UI-HOME-004 | P1-TV-SOURCE, P1-TV-LINK | V1_PLAN | 로드된 모드 / Data Sources에서 정상 로드한 모드 개수를 표시한다. 카드 클릭 시 모드 관리 화면으로 이동한다. |
| UI-HOME-005 | P1-TV-WRITE, P1-TV-LINK | V1_PLAN | 미완료 모드 / Workspace에서 작업 중인 미완료 모드 개수를 표시한다. 카드 클릭 시 미완료 작업 목록으로 이동한다. |
| UI-HOME-006 | P1-TV-WRITE, P1-TV-LINK | V1_PLAN | 완료 모드 / Export가 완료된 제작 모드 개수를 표시한다. 카드 클릭 시 완료 작업 목록으로 이동한다. |
| UI-HOME-007 | P1-TV-PATH, P1-TV-LINK | V1_PLAN | 경로 표시 / 설정에 등록한 경로를 표시한다. 클릭 시 OS 파일 탐색기를 열며 미설정 및 접근 불가 상태를 표시한다. |
| UI-HOME-008 | P1-TV-LINK | V1_PLAN | 외부 링크 / 커뮤니티 / 모드 / Patreon 링크를 제공하며 기본 웹 브라우저에서 연다. |
| UI-HOME-009 | P1-TV-CONFIG, P1-TV-LINK | V1_PLAN | 링크 설정 / 프로그램 언어 설정에서 외부 링크의 표시 이름과 URL을 수정할 수 있다. |
| UI-HOME-010 | P1-TV-RESOURCE | V1_PLAN | 메인 이미지 / 영웅이 없는 야영 화면을 사용한다. 실제 이미지 파일은 사용자가 추후 제공한다. |
| UI-HOME-011 | P1-TV-SOURCE, P1-TV-WRITE | V1_PLAN | 자동 갱신 / 모드 로드 및 작업 상태 변경 시 표시 데이터를 자동 갱신한다. |
| UI-SB-001 | P1-TV-UI | V1_PLAN | 다중 대분류 확장 / 여러 대분류의 하위 메뉴를 동시에 펼칠 수 있다. 다른 대분류를 열어도 기존에 열린 메뉴를 자동으로 닫지 않는다. |
| UI-SB-002 | P1-TV-UI, P1-TV-RESOURCE | V1_PLAN | 창 크기 / 전체화면, 최소화, 창 크기에 따른 반응형 UI를 지원한다. 최소화 시 소리 및 리소스를 사용하는 동작을 중지한다. |
| UI-SB-003 | P1-TV-UI, P1-TV-CONFIG | V1_PLAN | 키보드 조작 / 설정창에서 사용자 단축키를 지정할 수 있다. 기본 단축키는 지정하지 않는다. |
| UI-SB-004 | P1-TV-UI | V1_PLAN | 현재 메뉴 표시 / 현재 메뉴 경로를 상단 Toolbar의 프로그램 로고와 통합검색 사이에 표시한다. |
| UI-SB-005 | P1-TV-UI | V1_PLAN | 스크롤 연동 / 대분류 및 펼쳐진 모든 하위 메뉴를 사이드바 전체의 단일 스크롤 영역으로 처리한다. 여러 메뉴를 펼칠수록 전체 스크롤 가능 길이가 증가한다. |
| UI-SB-006 | P1-TV-UI, P1-TV-LINK | V1_PLAN | Version / 실제 프로그램 버전 표시, Hover 상세 버전·빌드 정보, 클릭 시 설정 > 로그 및 정보 이동 |
| UI-SB-007 | P1-TV-SOURCE, P1-TV-CONFIG | V1_PLAN | Data Sources / 다중 선택 기반 공통 조회 범위 필터 |
| UI-SB-008 | P1-TV-PATH, P1-TV-LINK | V1_PLAN | Path / 현재 메인 콘텐츠의 데이터 소스 경로 확인 및 OS 파일 탐색기 실행 |
| UI-SB-009 | P1-TV-SOURCE | V1_PLAN | Records / 검색·필터 결과 개수 / 전체 개수 표시 |
| UI-SB-010 | P1-TV-WRITE | V1_PLAN | Workspace / 제작·수정·저장·Export 상태 표시 |
| UI-SB-011 | P1-TV-LOG, P1-TV-LINK | V1_PLAN | Error / 오류 개수만 표시, 클릭 시 설정 > 로그 및 정보 > 오류 로그 이동 |
| UI-SB-012 | P1-TV-LINK | V1_PLAN | Back / 이전 방문 화면 및 화면 상태 복원 |
| VIEW-COM-001 | P1-TV-UI, P1-TV-SOURCE | V1_PLAN | [COM1](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee): SRC-001\~004, VIEW-COM-001\~005, Data ID·이름·Source·Localization·Raw Data. ;  /  VIEW-COM-001  /  Viewer 종류·Source  /  데이터 목록 및 이름 오름/내림, Data ID, Source 정렬  /  목록  /  |
| VIEW-COM-002 | P1-TV-UI, P1-TV-SOURCE | V1_PLAN | [COM1](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee):  /  VIEW-COM-002  /  Pin 대상  /  일반 목록과 고정 목록 구분, 재실행 후 유지 가능 구조  /  고정 목록  /  |
| VIEW-COM-003 | P1-TV-SEARCH | V1_PLAN | [COM1](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee):  /  VIEW-COM-003  /  이름·ID·Localization·사용자 입력  /  해당 조건 검색  /  검색 결과  /  |
| VIEW-COM-004 | P1-TV-UI, P1-TV-SOURCE | V1_PLAN | [COM1](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee):  /  VIEW-COM-004  /  선택 Record  /  기본 정보·Source·Raw Data·Localization·User Changes·Related Data 조회  /  상세 보기  /  |
| VIEW-COM-005 | P1-TV-LINK | V1_PLAN | [COM1](https://app.notion.com/p/418c68f5db4c81b09b91cbb019176dee):  /  VIEW-COM-005  /  관련 Record 선택  /  데이터 유형에 해당하는 Viewer로 이동  /  관련 Viewer  /  |
| W-01 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): ## 2026-12-01 위임 승인 설계 — CFG-06 Workspace 설정 (W-01\~W-26) ;  /  W-01  /  Workspace 경로는 CFG-02 단일 설정 참조, 기본 프로그램 폴더 Workspace/. 이 화면에서 경로 확인 및 경로 설정 이동  /  ; [EDIT](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2): CFG Workspace W-01\~26 및 CFG-02 경로 정책 참조. 자동 저장은 복구용 초안, 명시 저장/완료/Export 구분. 저장 실패 시 dirty 및 마지막 정상본 보호. Main Content Import는 User Custom 보관→Workspace 편집→Index 갱신→이동, 기본 Skip+알림. 영웅 설정/스킨은 검증 Workspace 전달; 모드 생성은 복수 모드 통합·의존성·충돌·메타데이터, 데이터 파일 > 모드 내보내기는 Custom Mod 출력. 도구 > 내보내기는 PPTX/XLSX/DOCX/TXT 문서·데이터 출력(PDF 제외). 필수 오류/미확인 필수 규칙 출력 차단은 공통 설계 방향. 부분 실패 및 트랜잭션은 Plan. ; [WORK](https://app.notion.com/p/41cc68f5db4c815dad90f2931cf3eb83): 기존 W-01\~26 및 MB/CSET 유지. Workspace 저장/복구/변경 비교/등록 상태 표시; 가상 영웅 구성과 실제 편집 분리. 출력 전 대상·포함 파일·필수 검증 결과 확인. 출력 실패 시 이전 정상 결과 보호, 성공/실패 구분. 수락 기준 후보: 저장 실패 시 정상본 유지, 명시 저장 후 중복 없는 등록, 필수 오류 출력 차단, 직접 Export 유지. 추천 승인 대기; 기술 검증 별도. |
| W-02 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-02  /  원본은 읽기 전용. 모든 편집은 작업 복사본 또는 Workspace 신규 데이터에서만  /  |
| W-03 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-03  /  프로젝트별 독립 작업 디렉터리 및 고유 ID, 원본 출처/ID/파일 상대경로 연결 보존  /  |
| W-04 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-04  /  기존 복사본 발견 시 기존 열기/별도 작업 복사본 생성/취소. 묵시적 덮어쓰기 금지  /  |
| W-05 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-05  /  자동 저장 활성 기본. 기본 주기 5분, 선택 1/3/5/10/15분 및 비활성  /  |
| W-06 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-06  /  자동 저장 대상은 변경된 작업 데이터의 별도 복구 초안. 명시적 저장본 및 Export 결과에 덮어쓰지 않음  /  |
| W-07 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-07  /  자동 저장과 수동 저장 구분 표시. 복구 초안 존재만으로 저장 필요 상태 해제 금지  /  |
| W-08 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-08  /  수동 저장은 검증 후 작업본에 반영, 성공한 경우에만 해당 변경의 dirty 상태 해제  /  |
| W-09 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-09  /  저장 실패 시 미저장 변경 유지, 재시도/경로 확인 안내, 마지막 정상 저장본 보호  /  |
| W-10 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-10  /  작업 파일 저장 전 임시 파일/검증/안전 교체. 여러 파일 작업 중 실패 시 복구 가능한 상태 보존  /  |
| W-11 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-11  /  저장 중 동시 쓰기 충돌 차단, 프로젝트 단위 작업 잠금. 다른 프로젝트 읽기 및 독립 작업 허용  /  |
| W-12 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-12  /  비정상 종료 후 복구 초안 감지, 복구/기존 저장본 열기/나중에 선택. 묵시적 덮어쓰기 금지  /  |
| W-13 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-13  /  복구 초안 삭제는 명시적 확인. 정상 저장 성공 시 해당 변경을 포함하는 오래된 초안만 안전 정리  /  |
| W-14 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-14  /  자동 백업 기본 활성, 성공적인 명시 저장 전 이전 정상본 보존  /  |
| W-15 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-15  /  자동 백업 프로젝트별 최근 10개 기본, 5/10/20 선택. 정상 저장본 및 사용자가 별도 보관한 백업 제외  /  |
| W-16 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-16  /  백업 복원 전 현재 작업본 보호, 미저장 변경 확인. 복원 결과를 새 작업 상태로 표시  /  |
| W-17 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-17  /  원본 변경 감지 시 알림 및 비교 제공, 작업본 자동 덮어쓰기/자동 재병합 금지  /  |
| W-18 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-18  /  원본 사라져도 작업본 유지. 원본 연결 누락 표시, 가능한 편집/저장 유지  /  |
| W-19 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-19  /  프로젝트 변경·닫기 시 미저장 변경 저장/폐기/취소, 일반 Viewer 이동은 미저장 상태 보존  /  |
| W-20 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-20  /  프로그램 종료는 T-11 준수. 저장/Export 실패 시 종료 중단, 안전한 취소만 허용  /  |
| W-21 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-21  /  Workspace 삭제는 프로젝트 이름/대상/영향 확인 후 해당 작업 데이터만 처리. 원본 및 Export 결과는 삭제하지 않음  /  |
| W-22 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-22  /  Workspace 경로 변경 시 P-23 유지/이동/취소. 이동은 대상 권한·용량·충돌 검증 및 복사 검증 후 전환, 실패 시 기존 경로 유지  /  |
| W-23 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-23  /  Workspace 저장 및 모드 Export는 독립. 최초 성공 Export만 완료 집계, 후속 수정/실패/결과 삭제에도 완료 상태 유지  /  |
| W-24 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-24  /  Export 대상은 명시적으로 저장 및 검증된 작업 상태. 미저장 변경이 있으면 저장 후 진행/취소 선택  /  |
| W-25 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1):  /  W-25  /  Workspace 오류는 해당 작업만 제한, 홈/설정/다른 정상 데이터 조회 유지  /  |
| W-26 | P1-TV-WRITE | V1_PLAN | [UI](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1): ## 2026-12-01 위임 승인 설계 — CFG-06 Workspace 설정 (W-01\~W-26) ;  /  W-26  /  설정 적용/초기화는 사용자 작업본·백업·Export 결과 삭제를 유발하지 않음. 경로 기본값 변경은 P-23/26 준수  /  |
| WRITE-001 | P1-TV-WRITE | V1_PLAN | [EDIT](https://app.notion.com/p/418c68f5db4c811cae07d792f293d8c2): READ-001, WRITE-001, EXPORT-001, Import 충돌 상태, Excel/PowerPoint. ;  /  WRITE-001  /  편집 대상  /  원본 복사 → Workspace 변경값 별도 저장  /  User Changes  /  |

## 교차 정책 정정

- UI-HOME-001의 초기 홈은 G-04의 홈/마지막 화면 선택과 연결한다. 기본 홈 및 사용자 선택 복원을 함께 검사한다.
- UI-HOME-009의 언어 설정 내 링크 수정은 현행 EL-01~15 외부 링크 설정으로 연결한다. 언어별 기본 링크와 사용자 재정의 보존은 EL-05/06/13을 적용한다.
- UI-SB-002의 최소화 중 리소스 중지는 S-06~08을 적용한다. 미디어/렌더만 중지하고 저장·Export·인덱스·스캔은 계속한다. 이전 재생 상태 복원 및 일회성 소리 재생 금지를 검사한다.
- MB-19의 옛 도감 설정 fallback은 RES-02로 대체한다. 지원 담당 전달 또는 미지원 안내·문맥 유지이며 v2 도감 설정을 v1 의존성으로 강제하지 않는다.
- LG-14 회전 용량·LG-18 로그 경로는 원문의 후보값 상태를 유지한다. 수치가 미확정인 성능·최소 화면 크기는 원문에 없는 임계값을 추가하지 않는다.

[스킨 270개 별도 의미 검토](PLAN-01-SKIN-TV-SEMANTIC-REVIEW.md). [기존 AC 역연결](PLAN-01-808-AC-TV-RECONCILIATION.md). 새 계획 게이트의 채택과 실행 검증 완료는 독립이다.
