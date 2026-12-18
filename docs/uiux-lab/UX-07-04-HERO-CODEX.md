# UX-07-04 — 영웅 도감 Hero Codex v0.1

## UX-07-07 통합 검수 후 적용 주의 (2026-12-07)

본 개별 HTML은 독립 합성 화면의 역사 자료이며 실제 제품 화면 연동이 아님. V1/V2 Viewer 전달·파티 매칭 표현은 기존 역사 계약 참조용. V3+에서는 CS가 구성 데이터를 가져오며(NM-010), 카드 이외 동일 목적 버튼 반복 금지(R004), 일반 route 이동의 미저장 draft 폐기 금지(PLAN-05-04). 작업 교체/종료의 저장·폐기·취소는 별도. 현행 통합 선택/복귀/상태 계약은 [UX-07-07](https://app.notion.com/p/42fc68f5db4c81b68dc4d95b423d0c7d) 및 [GitHub 통합 검수](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/acd48b2a7ef4cb8452cff517f45fa3a3cb2192b3/docs/uiux-lab/UX-07-07-HERO-INTEGRATION.md) 우선.

## 2026-12-07 — V3+ 책임 정정 (CR-V3-NAV-001 C05/C06, NM-009)

V1/V2 기존 계약 및 이력 유지. V3+에서는 영웅 뷰어 독립 전투 확장 화면 폐지. 전투 위치/사용·대상 범위 UI, 유효 대상 판정, 파티 배치/이름 매칭, 피해·회복·잔여 HP 및 실행은 분석 및 연구 > 전투 시뮬레이션 전담. 영웅 구성의 가상 입력·능력치 계산·원본 스킬 정보와 도감의 파티 정의 조회는 유지. CS가 영웅/몬스터 구성 데이터 및 정확 참조/revision을 가져오며 가상 전투 상태를 역전파하지 않음. 기존 Viewer 전달/파티 매칭은 V1/V2 범위의 역사 참조. V3+ 별도 직접 버튼 신규 승인 아님. [현행 UX-07-02](https://app.notion.com/p/42fc68f5db4c8173be05e7d2d313acec) · [CR C05/C06](https://app.notion.com/p/42ec68f5db4c815ba4dbcaf59e2db9a7).

2026-12-07 · Draft / 사용자 시각 검토 대기. SDD-HERO-CODEX-001 및 REQ-HERO-CODEX-001 최신 2026-12-07 만화 출처 명확화, 2026-12-06 HD-U01/U02 A안, CL-A, HC-C01~04/10, PLAN-07-06/08, COMMON-HERO-001, PLAN-04-07, TEST-001, AC-REM-GAP013 기준. 11개 고유 HD 및 구성의 SM-010 공유 추적(중복 합산 금지). SDD V1~V3 동결, 기존 우선순위·40모듈/97간선·7 위험·69 overlay·제품 AC/TV/게이트 불변. UX-04 토큰, UX-05 간략 AppShell, UX-06 CS/CD/CN/CU 재사용. 별도 대분류 도감 V2 범위 확대 금지. Figma 보류.

## HD-WF-01 화면
```text
[영웅 검색 / Roster + 정확 이름·출처 Dropdown] [‹/›]
[Data ID / RecordRef / READ ONLY]
[배경·일지 | 대사 | 배경 만화 | 파티 | 마을 | 특수 이벤트 | 더보기 | 등록 관계 | 특수 메커니즘]
[선택 영역: 요약 + 목록/상세 / 근거 / 출처 / 상태 / 관련 링크]
[CD Basic / Source / Raw / Localization / User Changes / Related Data / FileRef]
[Status Bar / Back]
```
상단 탭은 화면 내부 영역(독립 사이드바 추가 아님), 실제 존재/탐색 상태에 따라 노출. 최초 배경·일지 후보. 좁은 폭 탭 줄바꿈·목록/상세 단일열, 넓은 폭 1.2:1; 프리셋 1920/1280/800, UX-05 sidebar240/56·bar48/32, gap12 및 panel14 후보. 실제 Windows DPI, 장문·언어, 접근성, 배율 검증 필요. 만화는 배경 콘텐츠의 내부 조회 영역, 독립 만화 소분류 없음. 기존 관계 내 만화 표현은 현재 HD002/U01 배경·일지·만화와 관계 섹션 내 조회로 연결 가능; 배치 후보일 뿐 요구 변경 아님.

## HD-WF-02 요구사항 매핑
| ID | 단계 | 화면/동작 |
| --- | --- | --- |
| HD-001 | P0 | 전투/야영/상호작용/이동/소개/강화·미분류, 대사 검색·목록/상세, Default Name(클래스) 별도 이름/언어, localization key/occurrence/조건/근거; 대사 작성·번역·수정 Settings |
| HD-002 | P0 | 실제 스토리·배경·일지 및 링크; 기본 영웅 관계 자동 생성 금지 |
| HD-003 | P1 | 선택 영웅을 실제 포함하는 파티 정의 이름/구성원/순서/출처, Viewer 매칭·Settings 편집 동일 ref |
| HD-004 | P1 | 전용 Town 이벤트 및 관련 건물, 이름/설명/발동/진행/결과/보상 중 확인값, Build와 동일 건물 ref |
| HD-005 | P1 | 전용 Special 이벤트(야영/전투/던전) 독립, 실제 조건/결과/보상/관련 ref, 기제와 분리 |
| HD-006 | P0 | 확인된 미존재만 숨김, 미탐색/부분/실패/미지원은 표시, Base/Mod 동일 기준 |
| HD-007 | P1 | 더보기 12 유형(몬스터, 보스, 인카운터, 일지, 퀘스트, 버프, 디버프, 효과, 아이템, 장신구, 기벽, 질병) 이름/요약/실제 ref, 상세 편집 없음 |
| HD-U01 | P1 | 검증된 해당 영웅의 내부 등록 만화만 조회, 미등록/불일치/실패/미검증 분리, Settings 등록/교체/순서/삭제 |
| HD-U02 | P1 | 사용자 등록 관계만, 양끝 exact ref, 유형/근거/설명, 미등록 숨김, Settings CRUD |
| HD-U03 | P2 | 직접 근거로 전용/관련 분류, 동일 모드 포함만으로 판정 금지, 사용자 관계와 별도 |
| HD-U04 | P2 | 등록 관계 목록 기본, 관계도 추가, 동일 ID 집합/복수 관계/미해결 유지, 자동 edge 금지 |
| SM-010 | P2 공유 | Build와 동일 기제 ref, 배경/스토리/전용 콘텐츠 링크, 동작/계산 중복 금지 |

P0 3/P1 6/P2 2 = 고유 HD 11, SM010 공유 1. 모든 실제 AC/TV NOT_RUN 유지. 대사 기본 이름/클래스 각각 선택→참조→영어→ID 등 적용 가능한 실제 localization fallback, 누락 명시; 샘플은 한·영만, 실제 참조 언어 없음. 동일 문자열을 합치지 않고 key/occurrence별 유지. 사용 조건 미확인 생성 금지. 대사 검색은 공통 A05 계약, 샘플 단순 합성 부분 일치/Enter. 파티 그림의 위치는 표시용 순서, 실제 파티 규칙 아님.

## HD-WF-03 만화 출처 및 등록 경계
| 출처 | 판정 |
| --- | --- |
| 제작사가 배포한 공식 배경 만화 | 허용 후보, 실제 공식성/영웅 매칭 및 안전 검증 필요 |
| 해당 영웅 모드 파일에 포함된 만화 | 허용 후보, 공식과 별도 출처, 실제 포함·연결 검증 |
| 별도 만화 모드 | 제외, 독립 탐색/출처 유형 등록 금지 |
| 일반 유저 창작 만화 | 제외 |
| 외부 파일 경로/URL 참조 | 금지 |

2026-12-07 사용자 명확화 우선. 단순 파일명/URL/사용자 선택으로 공식·영웅 연결 확정 금지. 영웅이름.cartoon은 명명 후보, 형식·컨테이너·용량·페이지·디코딩·매칭 미검증. A11/I11 승인된 앱 내부 등록/asset capability 읽기, 정확 hero/registration/page/revision, 외부 원본 경로 전달 금지. 실제 등록/교체/순서/삭제는 Settings만, preview/명시 확인·입력 지문·권한·안전/복구 별도. A1 실증 전 실제 쓰기 활성화 금지. 도감에는 읽기 전용 페이지/이전·다음/현재 페이지 수 표시(유효 asset만). 미등록 안내, 불일치, 손상, 미검증, 미지원 구분. 페이지 수 오류도 표시 차단. 샘플 실제 공식/모드 만화 이미지 없음, 모든 렌더링과 페이지 이동 차단. 출처 정책 모의 시나리오와 순수 모델의 verified 가정은 제품 검증 아님.

## HD-WF-04 관계 및 더보기
사용자 등록 관계의 유형 '공식/데이터/분석/사용자'는 사용자 제공 분류이며 공식 사실 검증이 아님. 원본 RelationIndex(A08)와 A11/I11 등록 relation 분리. 목록/관계도 같은 등록 ID 집합, 양끝 exact ref, 다중 edge, 모호/삭제 참조 보존. 등록이 없는 경우 영역 숨김, 탐색 실패 안내. 자동 관계 생성/승격/임의 동명 대체 금지. P2 관계도에는 동일 ID 목록을 접근 가능한 대안으로 유지. 샘플 4 등록 관계(동일 두 endpoint 다중 2, 미해결 1), 양끝에서 동일 등록 ID 조회 및 미등록 영웅의 영역 숨김, 실제 공식 관계 아님. 그래프 선은 방향/인과를 추론하지 않음.
더보기는 실제 직접 근거의 전용/관련 콘텐츠만 요약. P1 기본 링크 P2 분류/근거 확장. 같은 모드 포함 후보는 제외. 장신구/세트 요약·링크만, 장착·조건·효과 계산 Build. 이벤트/기제 분리. V1 미지원 상세(대분류 도감 등)는 비활성 및 사유, 정확 지원 route만 A09. 설정/Viewer/Build 링크는 샘플 intent만. 관련 영웅 도감 모의 이동 및 Back은 exact ref, 검색/상황/선택/영역/필터/관계도/스크롤 복원. 실제 전체 navigation registry 및 비동기 검증 별도. 4 합성 영웅(동일 ID 2 출처, 관계 미등록 영웅 포함), 8 대사, 13 확인 근거 합성 콘텐츠 + 1 제외 후보, 관계 4, 내부 등록 후보 2. 실제 게임 자산 없음.

## HD-WF-05 서비스와 상태
P02→A06/A05/A09/A11 독립, A06→A04/A08/A07(read)/A12/D03 기존 허용 계약, A08 원본 관계 A11 앱 등록 분리, A06→A11/A08→I11/I13→A11 금지. 앱 등록 CRUD Settings에서만 P02→A11→I11, 실제 게임/대사/파티 편집 Workspace A13, 원본/Save/Workspace/committed registry 불변인 앱 등록. 별도 공유/Custom Mod 출력 없음. SM010 같은 projection 참조. Result coverage/status/diagnostic, 정확 RecordRef·index/record/app registration revision·generation/언어. 오래된 응답 폐기. 정상 결과 다른 섹션 유지, 오류/부분/미지원 표시, 미존재만 숨김. 실제 role/route/DTO/asset read/권한/페이지/스키마/저장·삭제 복구 미검증. HTML은 합성 상태 전이/표시만.

## 검증 및 인계
- [HTML 미리보기](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/23d4a651e8f9987694c9e7eb8cba1b0b9b15e8f9/docs/uiux-lab/hero-codex.html) · 9개 영역, 4 영웅, 한·영 데이터 표시, 대사 상황/검색, 만화 정책 시나리오(이미지 미표시), 파티/이벤트/더보기, 관계 목록·그래프, exact 이동/Back, 공통 상세, 테마/폭.
- 순수 상태 모델 39/39 통과: same id separate exact source; speaker name and class separate; name language fallback; seven dialogue categories incl unknown; same text distinct lines; dialogue search category intersection; missing ko fallback; source scoped dialogues; confirmed absence hidden; error not hidden; partial not hidden; unsupported not hidden; unregistered distinct; publisher eligibility only with evidence; hero mod eligible only when validated; standalone comic mod excluded; fan work excluded; external ref blocked; mismatch distinct; read error distinct; no actual sample rendering; page clamped verified model only; only evidenced related items; filter type; registered edges exactly incl unresolved; same list graph id set; relation filter same dataset; unresolved stays no substitution; unsupported route keeps context; exact relation destination; back restores context; current response accepted; language stale rejected; selection stale rejected; registered endpoints both visible; third endpoint retains registered edge; no registrations hides relation section; unsupported comic blocked; invalid page count blocked. JS 구문 통과. 실제 브라우저/DOM/Notion embed/Qt/DPI/접근성/게임 관계·대사·이벤트·파티/.cartoon/asset 보호/저장/서비스/UAT NOT_RUN. 기존 제품 AC/TV 및 기술 게이트 유지. 사용자 시각 승인 대기. 탭 순서/배치, 폭, 그래프 레이아웃과 합성 데이터는 설계 후보.
- 다음 UX-07-05 영웅 스킨. Draft PR #53 유지, main/제품 코드 변경 없음.

## 근거
- [SDD-HERO-CODEX-001](https://app.notion.com/p/42ac68f5db4c818eb386e7b42c009ae7)
- [REQ-HERO-CODEX-001](https://app.notion.com/p/42ac68f5db4c81cc892ad4cc53d222b7)
- [COMMON-HERO-001](https://app.notion.com/p/42ac68f5db4c81569ac7f88ebeb76f79)
- [PLAN-07](https://app.notion.com/p/42ec68f5db4c8182b30bc3cbf1b9e25d)
- [PLAN-04-07](https://app.notion.com/p/42cc68f5db4c816fa577fb4250f6af23)
- [TEST-001](https://app.notion.com/p/418c68f5db4c818c9ab2de5773027a13)
- [UX-06](https://app.notion.com/p/42fc68f5db4c81518b66c9e019e8b1a7)
- [UX-07-03](https://app.notion.com/p/42fc68f5db4c8187b538e3d2b881f75d)
