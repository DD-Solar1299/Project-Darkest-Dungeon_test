# PLAN-01 기존 Viewer 33개 개별 조항 원문 및 역추적

2026-12-04. Confirmed Phase1 구 Viewer의 실제 제목에서 33개 개별 ID를 추출했다. 32개는 기존 1392 문자열 인벤토리에 없고 REQ-HERO-020만 있었다. 원문에 정의되지 않은 번호는 확장하지 않았다. 같은 문자열의 문서 ID와 조항 ID는 source URL+kind로 구별한다. 신규 기능 추가가 아닌 기존 조항의 추적 누락 보완이다.

원문 [02.01 Hero Viewer](https://app.notion.com/p/40fc68f5db4c81b682c8f0b55012fd0d), 현행 [SDD-HERO v1.1](https://app.notion.com/p/42ac68f5db4c8136ae2ac5e04f173926). 아래 범위 AC는 정의된 개별 조항 전체를 공동 검사하며 미확인 AC 순번별 의미를 추정하지 않는다. 실행 NOT_RUN.

| 조항 ID | 제목 | 원문 조건 | 현행 AC | 직접 게이트 | 조건별 확인 |
|---|---|---|---|---|---|
| REQ-HERO-001 | 원본 보호 | Base Game, Local Mod, Steam Workshop Mod의 원본 데이터는 읽기 전용으로 처리해야 한다. / 편집 또는 추가 작업은 Workspace / User Custom 영역에서 처리한다. | AC-G01; HV-NFR-001 | P1-TV-WRITE | User Custom 원본 보호 포함, 편집은 Workspace 전용 |
| REQ-HERO-002 | 실제 데이터 우선 | Viewer에 표시하는 데이터는 실제 DD1 파일 또는 확인된 Backend 데이터에서 가져와야 한다. / 추측으로 Hero 데이터, 파일 경로, 관계를 만들면 안 된다. | HV-NFR-002; HV-AC-032~034 | P1-TV-GAME | 확인된 Backend 자료만 표시, 추측 데이터/경로/관계 금지 |
| REQ-HERO-003 | Frontend 직접 파싱 금지 | Frontend는 게임 파일을 직접 파싱하지 않고 Backend Service가 제공하는 정규화 데이터를 사용해야 한다. /  | HV-NFR-003 | P1-TV-SOURCE | Frontend 서비스 경계·직접 파싱 import/호출 검사 |
| REQ-HERO-010 | Hero 목록 | 사용자는 사용 가능한 Hero 목록에서 Hero를 선택할 수 있어야 한다. | HV-AC-005~008 | P1-TV-SOURCE | 실제 후보/없는 후보/복수 출처 각각 조회 |
| REQ-HERO-011 | Hero 선택 기준 이미지 | Hero 선택 UI의 기본 식별 이미지는 다음 Portrait를 사용한다. / <code>{HeroID}_portrait_roster.png</code> | HV-AC-005~008; AC-REM-GAP-002 | P1-TV-RESOURCE | 정확한 roster 파일/누락/손상/동일 basename 출처 비교 |
| REQ-HERO-012 | Hero 이름 표시 | Hero를 선택하면 시스템 언어에 맞는 Localization 이름을 표시해야 한다. / Localization 값을 찾을 수 없는 경우에는 Hero ID를 대체 표시한다. /  | HV-AC-005~008; AC-REM-GAP-009 | P1-TV-LOC2 | 표시 언어 및 최종 HeroID fallback의 각 단계 누락 검사 |
| REQ-HERO-020 | 기본 정보 조회 | 선택한 Hero의 확인 가능한 기본 정보를 표시할 수 있어야 한다. / 최소 확인 대상: / - Data ID / - Source / - Localization / - Skin / - Combat Skill / - Action / Animation / - Weapon / Armour / - Art Resource / - Related Files / 실제 데이터에 존재하지 않는 정보는 임의로 생성하지 않는다. /  | REQ-HERO-020; HV-NFR-002/007 | P1-TV-GAME | DataID/Source/Localization/Skin/Skill/Action/Equipment/Art/RelatedFiles 각각 존재/부재 표본 |
| REQ-HERO-030 | Skin 목록 | 선택한 Hero가 실제로 가진 Skin 목록을 조회할 수 있어야 한다. | HV-AC-005~008 | P1-TV-SOURCE | 실제 스킨/스킨 없음/동일ID 출처 비교 |
| REQ-HERO-031 | Skin 선택 | 사용자는 조회 가능한 Skin 중 하나를 선택할 수 있어야 한다. | HV-AC-004/005~008 | P1-TV-RESOURCE | 선택 스킨 바인딩 및 전환중 stale 결과 거부 |
| REQ-HERO-032 | 기본 Skin | 기본 Skin은 Frontend가 추측하지 않는다. / Backend Service가 제공하는 <code>default_skin_id</code>를 사용한다. / 기본 선택 우선순위: / 1. Workspace / User Change 선택 / 2. Source가 명시한 Default / 3. 확인 가능한 Skin ID 정렬의 첫 항목 | HV-AC-005~008 | P1-TV-SOURCE | 사용자 선택→명시 메타→정렬 첫 항목, 빈 목록은 가짜 기본값 금지 |
| REQ-HERO-033 | Portrait | Skin별 Portrait가 존재하는 경우 해당 Skin의 실제 파일을 사용한다. / 기준 파일: / <code>{hero}_portrait_roster.png</code> /  | HV-AC-005~008; AC-REM-GAP-003 | P1-TV-RESOURCE | 선택 스킨 실제 roster Portrait 및 누락 Placeholder |
| REQ-HERO-040 | Combat Skill 조회 | 선택한 Hero의 실제 Combat Skill 목록을 조회할 수 있어야 한다. | HV-AC-009~011 | HV-TECH-002; P1-TV-GAME | 실제 스킬 목록, 빈 값·오류·출처 유지 |
| REQ-HERO-041 | Action 조회 | 선택한 Hero의 실제 Action / Animation 목록을 조회할 수 있어야 한다. | HV-AC-009~011 | HV-TECH-003 | 실제 Action/Animation 목록 및 잘못된 참조 |
| REQ-HERO-042 | Action 선택 | 사용자는 실제 존재하는 Action을 선택할 수 있어야 한다. | HV-AC-009~011 | HV-TECH-003 | 실제 Action만 선택, 미존재 이름 거부 |
| REQ-HERO-043 | 관계 생성 금지 | Skill과 Animation 사이에 명확한 실제 근거가 없는 경우 이름이 비슷하다는 이유만으로 관계를 생성하면 안 된다. /  | HV-AC-009~011; AC-G05 | HV-TECH-003 | 이름 유사하지만 명시 연결 없는 스킬과 모션은 자동 연결 금지 |
| REQ-HERO-050 | Preview | 선택한 Hero, Skin, Action을 기준으로 Animation Preview를 표시할 수 있어야 한다. | HV-AC-009~011 | HV-TECH-001/011 | Hero/Skin/Action 조합과 실제 리소스 재생, 누락·미지원 버전 안내 |
| REQ-HERO-051 | Spine 리소스 | Preview는 확인된 Spine 리소스를 사용한다. / 대상: / - <code>.skel</code> / - <code>.atlas</code> / - Texture PNG / 필요한 경우 FX Spine 리소스도 실제 파일 기준으로 사용한다. | HV-AC-009~011 | HV-TECH-001/003 | skel/atlas/png 및 FX 존재·참조·배포 호환성 검사 |
| REQ-HERO-052 | Animation 이름 | 표시 가능한 Animation은 실제 리소스에서 확인된 이름을 기준으로 한다. /  | HV-AC-009~011 | HV-TECH-001/003 | 실제 스켈레톤 애니메이션 이름만 반환 |
| REQ-HERO-060 | 기본 제어 | 다음 Playback 제어를 지원해야 한다. / - Play / - Pause / - Stop / Reset / - Loop / - Speed / - Timeline Seek | HV-AC-012~014 | HV-TECH-001/011 | Play/Pause/Stop/Reset/Loop/Speed/Seek 각각 정상·경계 시각·오류 |
| REQ-HERO-061 | 시간 기반 | Playback은 시간 기반으로 처리한다. / 원본 Frame Index API가 존재한다고 가정하면 안 된다. / Previous / Next Frame 기능이 필요한 경우: / - 고정 Δt 이동 / - 또는 확인 가능한 Keyframe Time 스냅 / 방식으로 처리한다. /  | HV-AC-012~014 | HV-TECH-001/011 | 시간기반 Δt/확인된 keyframe snap, 원본 Frame Index API 가정 금지 |
| REQ-HERO-070 | Horizontal Flip | 사용자는 Preview의 좌우 반전을 사용할 수 있어야 한다. | HV-AC-012~014 | P1-TV-RESOURCE | Flip 전후 렌더 좌우·입력 상태 검사 |
| REQ-HERO-071 | Bone Overlay | 사용자는 Bone 표시를 켜고 끌 수 있어야 한다. / Bone Overlay는 실제 Runtime의 Bone 정보를 사용한다. | HV-AC-012~014 | HV-TECH-001/011 | 실제 Runtime Bone 켜기/끄기, Bone 부재 미지원 구분 |
| REQ-HERO-072 | Vector Overlay 제외 | Phase 1에서는 Vector Overlay를 지원하지 않는다. / 별도의 Vector 파일 또는 데이터가 없는 상태에서 임의 데이터를 생성하면 안 된다. | HV-C-09; VIEW-P137 | SCOPE_POLICY | Phase1 Vector 제외, 임의 Vector 데이터 생성 금지 |
| REQ-HERO-073 | Background | 사용자는 Preview Background를 선택할 수 있어야 한다. /  | HV-AC-012~014 | P1-TV-RESOURCE | 배경 변경/로드 실패 fallback |
| REQ-HERO-080 | Pan | 사용자는 Preview 화면을 이동할 수 있어야 한다. | HV-AC-012~014 | P1-TV-UI | Pan 및 화면 상태 초기화·입력 처리 |
| REQ-HERO-081 | Zoom | 사용자는 Preview 확대/축소를 사용할 수 있어야 한다. | HV-AC-012~014 | P1-TV-UI | Zoom 및 화면 상태 초기화·입력 처리 |
| REQ-HERO-082 | 입력 방식 | Preview 조작은 마우스 입력과 필요한 키보드 입력을 지원할 수 있어야 한다. / 세부 입력 방식은 04 — 프론트엔드 문서에서 관리한다. /  | HV-AC-012~014 | P1-TV-UI | 마우스·키보드·Focus 및 텍스트/모달 입력 충돌 방지 |
| REQ-HERO-090 | 관련 파일 조회 | 선택한 Hero와 직접 관련된 실제 파일 목록을 조회할 수 있어야 한다. / 최소 파일 정보: / - Path / - Absolute Path (가능한 경우) / - File Type / - Source / - Exists | HV-AC-018~020 | P1-TV-PATH | Path/AbsolutePath가능시/Type/Source/Exists 각각 확인, 누락값 허위 생성 금지 |
| REQ-HERO-091 | 읽기 전용 | Related Files 조회 자체는 읽기 전용이다. / 원본 파일을 Viewer에서 직접 수정하지 않는다. | HV-AC-018~020; AC-G01 | P1-TV-WRITE | 조회 전후 원본 해시 및 쓰기 호출 없음 |
| REQ-HERO-092 | 파일 열기 | Frontend는 사용 가능한 관련 파일을 OS 또는 내부 File Viewer에서 열 수 있어야 한다. /  | HV-AC-018~020 | P1-TV-LINK | 내부Viewer/OS열기 정상·삭제·권한 실패 |
| REQ-HERO-100 | Drop 대상 | 사용자가 파일을 Drop하면 Hero 원본을 직접 수정하지 않는다. / 파일은 Workspace Import 기능을 통해 Workspace / User Custom 영역으로 가져온다. | HV-AC-018~020; AC-GROUP-IMP-FLOW | P1-TV-WRITE/PATH | 보관 복사와 Workspace 편집 흐름, Hero원본 불변 |
| REQ-HERO-101 | 서비스 분리 | File Drop / Import는 HeroService가 아닌 WorkspaceService 책임으로 처리한다. | HV-AC-018~020 | P1-TV-WRITE | Import는 WorkspaceService 경계, HeroService 직접 쓰기 금지 |
| REQ-HERO-102 | 충돌 처리 | Phase 1 기본 충돌 정책: / - 기존 파일 유지 / - 새 파일 Skip / - 사용자에게 결과 알림 / Overwrite는 사용자의 명시적인 선택이 있을 때 별도 지원할 수 있다. /  | HV-AC-018~020; IMP-007 | P1-TV-WRITE | 동일경로 기존유지·신규Skip·결과알림, 승인없는overwrite 금지 |
