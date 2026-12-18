# UX-09 — 인터랙션 및 프로토타입 검증 v0.1

2026-12-08 KST · REVIEWED_WITH_OPEN_ITEMS / Draft. UX01~08 설계 검토 환경의 검사이며 제품 AC/TV/UAT 합격이 아니다. 기준 [UI-MASTER-001](https://app.notion.com/p/419c68f5db4c8102ad33cfa98ef1edc1), [PLAN-05](https://app.notion.com/p/42dc68f5db4c8132be91cec79caa1b5c), [PLAN-08](https://app.notion.com/p/42ec68f5db4c81f194bbf180bc5ee91f), [UX-07-07](https://app.notion.com/p/42fc68f5db4c81b68dc4d95b423d0c7d), [UX-08](https://app.notion.com/p/42fc68f5db4c810098cdcbc291dcc3c6). Draft PR #53, 기준 f9e6f3723f24c1fadff560efb7d742e7d19e1ceb, 보완 16975a36e3a3b8ddc01cac2642169f306f13ddb7. SDD V1~V3 동결, PLAN 승인, 제품 코드/main/40·97/기존 위험 및 AC/TV 상태 불변. Figma 보류 유지.

## 1. 파일별 검사 기록
| HTML | 기준 Git blob SHA | 최종 Git blob SHA | 검사 수준 |
| --- | --- | --- | --- |
| [index](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/index.html) | 753b9205d8eb6ace6a830fa46f52f89b78939788 | 753b9205d8eb6ace6a830fa46f52f89b78939788 | 실제 Chromium 검사(초기 샘플) |
| [component-gallery](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/component-gallery.html) | de4d45ceb4b97735c805507dd2350b829258b792 | de4d45ceb4b97735c805507dd2350b829258b792 | 구문/정적 ID |
| [design-system](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/design-system.html) | 9b86621268f0f5cfe0ca54c0ee6769c2eb5a6e49 | 9b86621268f0f5cfe0ca54c0ee6769c2eb5a6e49 | 구문/정적 ID |
| [appshell-wireframe](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/appshell-wireframe.html) | 8411033678e762ec2590e6f9ebdb24ed0129380c | 8411033678e762ec2590e6f9ebdb24ed0129380c | 구문/정적 ID 및 C06 source 비교 |
| [common-viewer](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/common-viewer.html) | 966dadbc06052d8e5871614f43057fe811a02fa0 | 966dadbc06052d8e5871614f43057fe811a02fa0 | 모의 DOM 초기 render |
| [hero-list-card](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/hero-list-card.html) | c96a5af928c908d092ea64703ae6ae4a05be0b85 | c96a5af928c908d092ea64703ae6ae4a05be0b85 | 모의 DOM 초기 render |
| [hero-viewer](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/hero-viewer.html) | 683a71b367e41961cd9cd894a6593ad04f1f5254 | 683a71b367e41961cd9cd894a6593ad04f1f5254 | 모의 DOM 초기 render |
| [hero-build](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/hero-build.html) | ef8a407b673a15ba0ca6cac5bc31516fb0b09f5c | ef8a407b673a15ba0ca6cac5bc31516fb0b09f5c | 모의 DOM 초기 render |
| [hero-codex](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/hero-codex.html) | d9cfe4d9597b7e3cda73b5401769533f2778ea45 | d9cfe4d9597b7e3cda73b5401769533f2778ea45 | 모의 DOM 초기 render |
| [hero-skin](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/hero-skin.html) | f7c164a7e952e068f0ee8af927387955eaed6a7c | f7c164a7e952e068f0ee8af927387955eaed6a7c | 모의 DOM 초기 render |
| [hero-settings](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/hero-settings.html) | 00798b08749846a0444deb48e811bcd89efb8003 | 00798b08749846a0444deb48e811bcd89efb8003 | 모의 DOM 초기 render |
| [hero-integration](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/hero-integration.html) | 11b004360c93554ec0977c8b3b169bb9bd748515 | f589df159acffa349a2f1196978deaec7f7bde28 | 모의 DOM 초기 render/수정 후 회귀6 |
| [v1-workbench](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/16975a36e3a3b8ddc01cac2642169f306f13ddb7/docs/uiux-lab/v1-workbench.html) | 2aa634fbe87064e79ce282b28e2f2b932a4092e1 | 1272b7c8f851cfedf6e1f2dc2200777a1b728c94 | 모의 DOM 초기 render/수정 후 회귀12 |
초기 13/13 JS 구문, 최종 13/13 JS 구문 재검사; 정적 id 속성 중복 0/13 및 초기 literal ID 참조 미해결 0/13. 동적 DOM ID 중복까지 증명하는 것은 아님. 외부 HTTP 리소스 src/href 초기 정적 검출 0; 보안/권리 검증 아님. 13개 모두 focus-visible 규칙 텍스트 존재, keyboard event 직접 등록은 화면별 차이; 실제 tab 순서/보조기술 검증 아님. 기존 모델 검사 수치는 이력이며 모두 다시 실행하지 않았다.

## 2. 실제 Chromium 증거
Linux headless Chromium 144.0.7559.96 + Playwright. 직접 GitHub 네트워크 접근 DNS 불가. connector에서 index.html 원문을 컨테이너에 옮겨 9232 bytes, Git blob SHA1 753b9205d8eb6ace6a830fa46f52f89b78939788 정확 일치 확인. file:// 열기는 환경 제한으로 실패하여 동일 바이트를 page.set_content로 렌더. 실제 브라우저 확인 범위는 UX01 index 한 개뿐. 다른 12 HTML은 브라우저에 옮기지 않았음. 외부 연결 및 제품 데이터 없음.
20개 assertion 중 19 정상 동작 및 JS 오류 없음, 1 과거 계약 불일치의 재현을 성공으로 기록(합격으로 집계 금지). Gallery 초기 표시, Segment 선택/단일 선택, Dropdown, Dialog 열기/Escape/포커스 복원, Loading/Empty/Error/정상, Bone disabled, Wire 이동, Hover 열기/leave 닫기, Pin 유지, 영웅 하위 이동, collapse, 축소 대분류 click이 expand 및 기존 영웅 구성 유지(관찰), JS 오류 0.
| viewport | Wire scrollWidth/clientWidth | Gallery scrollWidth/clientWidth |
| --- | --- | --- |
| 1920×1080 | 1920/1920 | 1920/1920 |
| 1280×800 | 1280/1280 | 1280/1280 |
| 800×600 | 800/800 | 800/800 |
| 384×832 | 384/384 | 384/384 |
캡처 4개 로컬 evidence zip으로 전달. 1280/384 캡처 시각 확인; 384에서 메뉴 라벨 다중 줄바꿈, 매우 긴 세로 페이지. 폭 검사만이며 모든 clipping/가독성/키보드/DPI 증명 아님. UX01 역사 샘플의 고정 초기 라이트 테마/다른 색상은 UX04 최신 토큰 불일치로 간주해 전역 변경하지 않음. 사용자 현재 설계 검토는 UX05 이후 우선.

## 3. 발견 및 처리
| 로컬 검수 ID | 관찰 | 처분 |
| --- | --- | --- |
| UXV-01 | 초기 index 축소 대분류 클릭 expand, 최신 C06은 목록 이동 | 역사 샘플 보존. 최신 AppShell buildNav에서 collapsed 시 go('hero.list'/group) source 확인. 최신 실제 브라우저 미검증 |
| UXV-02 | hero-integration applyScope에서 indexRevision 증가: UI-MASTER Data Sources 범위만 적용 원칙과 불일치 | 보완: index 불변, generation 갱신/late response 폐기, 선택/draft 보존. 6/6 신규 순수 검사 |
| UXV-03 | V1 Workbench job id가 gen만 사용해 동일 generation에서 재생성 시 충돌, job 수신 검사가 현재 workspace/scope 부족 | 보완: 순번 ID, index/gen/workspace/revision/scope/resource version, exact XML 포함 및 현재 source 확인 |
| UXV-04 | 조회 범위 변경 후 번역 검수 후보 적용 가능 | 범위 변경 review 무효화, source 범위/scan 상태/정확 XML 확인. UXV03/04 합계 12/12 신규 순수 검사 |
| UXV-05 | 전문 화면/통합 화면은 많은 컨트롤이 DOM 재생성 방식, keyboard/focus/scroll 유지 위험 | 실제 브라우저·Qt 접근성 별도. hero-build app named-element global 의존 확인(모의 환경에서 명시 global 필요), product 이식 시 명시 참조 권장. 실제 브라우저 실패라고 단정하지 않음 |
| UXV-06 | 태그/관계 그래프/고급 번역/설정 일부 자리표시, 전체 상세 HTML 실제 통합 미구현 | UX08 및 UX07 제한 유지, 사용자 검토 및 구현 이후 검증 |
로컬 ID는 신규 정식 SDD/AC/TV 아님. 수정 파일 2개, 기존 UI/UX 승인 및 제품 구현 상태 불변. 원본/실제 write/Export 차단 유지.

## 4. 신규 상태 모델 회귀
hero integration 6/6: scope index 불변; generation 변경; 빈 범위; 이전 응답 폐기; dirty Workspace 유지; 선택 대체 없음.
workbench 12/12: 정확 job 대상; 새 job 고유; 이전 job 거부; 현재 후보 검수 필요; scope 변경 무효; 범위 밖 job 차단; XML target 없음 차단; Workspace 변경 거부; resource revision 거부; scope 변경 approval 무효; 범위 밖 apply 차단; 실제 Export 불가.
새 18/18만 이번 실행. 기존 UX07 59건 및 UX08 누적57건과 합산하여 최종 전수 검사라고 표시하지 않음. 이전 기록 중 scope 변경으로 index가 증가한다는 해석은 폐기, generation으로 stale 처리. 실제 A07/A11/A13 snapshot/approval/fingerprint/권한/serializer 미연동. 번역 승인 boolean은 합성 모델이며 제품은 정확 작업/entry/승인/revision binding 추가 필요.

## 5. 모의 DOM
공통 Viewer, 영웅 전문 6, hero-integration, v1-workbench 9/9 초기 렌더 함수 실행. 최소 JS mock Node/children/lastChild/id/attributes/placeholder selectors, timer/RAF no-op 및 named element global을 공급. 초기 mock에서 hero-viewer/hero-build 및 skin/settings 4개는 mock API 부족/이름 충돌로 inconclusive, 보완 mock으로 9/9. 실제 DOM 구조, 이벤트 dispatch, CSS, focus, 실제 브라우저 측정 아님. 9개 초기 render만, 전체 경로/모든 버튼 전수 아님.

## 6. UX-10 인계 및 종료 판정
UX09 검증 작업 수행, REVIEWED_WITH_OPEN_ITEMS. UX01~09 초안/검수 기록 완료(9/10 단계 기준); UX10은 사용자 시각 승인 및 개발 인계 자료 준비. 전체 prototype 승인 또는 실제 제품 합격 선언 금지. 잔여: 최신 12 HTML 실제 브라우저 DOM/버튼·keyboard/Tab·focus/스크롤·modal/반응형 1920/1280/800 및 배율·dark/light/언어·색상대비·접근성 전수, 브라우저·Notion embed, Qt DPI/Windows 실제 제품/서비스/Save/Spine/LOC2/파일/권리/영속성, 270 스킨 및 전체 요구 ID 역추적·AC/TV/UAT. 사용자 시각 승인 대기. 7 위험 및 기술 게이트 기존 상태 유지. 실제 제품 개발/배포/쓰기 승인과 무관. 별도 실제 브라우저 검사 가능한 환경에 아래 재현 조건 인계: 고정 commit의 HTML을 로컬에 확보하고 blob SHA 대조, Chromium/Playwright 실행, desktop/small width, 오류/console/스크린샷 및 각 상태 체크. UX01 실제 검증 evidence는 대화 다운로드 제공(저장소에는 이 문서로 기록, 스크린샷 바이너리 업로드하지 않음).

## 7. 추가 검수 — 2026-12-08 KST (최신 보완 우선)

기존 1~6절의 Chromium index 1개 검증과 18개 순수 상태 모델 기록은 당시 증거로 보존. 이번 추가 검수의 시작은 f9e6f3723f24c1fadff560efb7d742e7d19e1ceb, 최종 HTML 검수 3603890f355f876062922e749c97ea5684c426c7. 실제 GitHub 파일 13개 재조회 및 최종 JS 구문 13/13 통과. 실제 Chromium 추가 실행은 원본 전달 경로 미확보 및 Python sync API asyncio 충돌로 미실행; 기존 1개 실브라우저 기록을 이번 재실행으로 계산하지 않음. 나머지 12개 실제 브라우저 NOT_RUN.

| 화면 | 추가 모의 DOM 확인 | assertion |
|---|---|---:|
| index | 초기, wire/gallery, collapse | 4 |
| component-gallery | 초기, 72 카드, 빈 검색, reset | 4 |
| design-system | 초기, 2개 테마, scale150, modal, focus 복귀 | 5 |
| appshell-wireframe | 초기, 9그룹, width800/999/1000/1001/1280/1920, light, dirty | 9 |
| common-viewer | 초기, 3폭, 7 상태, light | 12 |
| hero-list-card | 초기, 3폭, light, error/ok | 7 |
| hero-viewer | 초기, 3폭, light, missing/mock, ArrowRight 처리 | 8 |
| hero-build | 초기, 3폭, light, user mode | 6 |
| hero-codex | 초기, 3폭, light, en | 6 |
| hero-skin | 초기, 3폭, light, error, Export 차단 | 7 |
| hero-settings | 초기, 3폭, light, 14영역, unsafe, Export 차단 | 21 |
| hero-integration | 초기, 3폭, light, 6 route, V2 | 12 |
| v1-workbench | 초기, 3폭, light, 11 route, settings, CFG9 | 26 |

1차 8화면 81개 + 보완 모의 DOM 5화면 46개 = 누적 127개(초기 실행 포함). 13/13 초기 실행 도달. 각 회차의 파일/검사 범위가 다르므로 최종 13개 전수 재실행/실제 브라우저/Qt 합격 아님. timers/confirm 명칭 충돌 및 lastChild 부족은 mock 자체 결함으로 보완. UX04 이후 11개 HTML의 dark/light 각 21색 토큰, 총 462/462 정의 일치; 초기 index/gallery는 역사 예시. 실제 대비 및 geometry/접근성 합격 아님.

| 추가 수정 | 확인 |
|---|---|
| hero-build | app 명시 요소 참조, V1/V2 역사 Viewer 전달 표시, 작업 교체와 일반 이동 구분; 보완 모의 DOM 통과 |
| hero-integration | 이탈 취소 시 preview/route 보존, CS Back 임시 입력 무효화 및 재가져오기 안내; 순수 회귀 2/2 |
| v1-workbench | 번역 승인 workspace/rev/index/gen/resourceRev/value 결합, 다른 작업/이전 승인 차단, 병합 명시 승인, 동일 메뉴 중복 history 차단; 순수 회귀 11/11(기존 동시 보완 job identity/scope/revision 검사 포함) |

409 파일 SHA 충돌 후 branch 재조회, 기존 1~6절의 동시 수정(job 및 범위 index 계약) 보존. 신규 공식 요구 ID/제품 코드/main/SDD/PLAN 변경 없음. 과거 첨부/고정 링크는 이력 보존. 최종 HTML [hero-build](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/3603890f355f876062922e749c97ea5684c426c7/docs/uiux-lab/hero-build.html), [hero-integration](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/3603890f355f876062922e749c97ea5684c426c7/docs/uiux-lab/hero-integration.html), [v1-workbench](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/3603890f355f876062922e749c97ea5684c426c7/docs/uiux-lab/v1-workbench.html).

[verify-ux09.mjs](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/9e82df9913426f0390a8b51b75a70aa69412a39c/docs/uiux-lab/verify-ux09.mjs) 독립 Playwright runner: 별도 환경 준비 후 checkout에서 node docs/uiux-lab/verify-ux09.mjs. 78개 viewport/theme 관측 + 8개 대표 interaction 예정, screenshot/report.json 임시 폴더, 외부 요청 차단, 실제 게임 데이터 접근 없음. 함수 body 구문 검사 통과(ESM import/meta 치환); 실제 실행 NOT_RUN. 전체 시각/접근성/Windows Qt/DPI/IME/제품 AC·TV·UAT 및 270행 전수 추적 잔여. UX09 REVIEWED_WITH_OPEN_ITEMS 유지, UX10 승인/개발 인계 준비 가능. 사용자 승인 없이 합격·병합 처리하지 않음.
