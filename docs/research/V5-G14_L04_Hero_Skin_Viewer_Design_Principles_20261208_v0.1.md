# V5 G14 — L04 Hero Skin Viewer Design Principles 2026-12-08 v0.1

Notion: https://app.notion.com/p/42ec68f5db4c81cf9021f3b407ac131d

## G14-L04 — Hero Skin Viewer 1.5 기능별 설계 원리 및 독립 구현 분류 (2026-12-08 KST)

STATIC\_DESIGN\_REVIEW\_COMPLETE. G14-L03의 후속으로 사용자가 제공한 Hero\_Skin\_Viewer\_1\_[5.zip](http://5.zip) 원문을 다시 직접 읽음. ZIP SHA-256 fadc7c6d1a8a25fa9de791725420f0af5eaf92b5d97d5a56820f98ee0ac9bfd1. 22 항목/20 파일, source/ 16개 파일. viewer.c, [motion.inc](http://motion.inc), motion\_[audio.inc](http://audio.inc), motion\_[label.inc](http://label.inc), [raid.inc](http://raid.inc), raid\_[bark.inc](http://bark.inc), raid\_[objective.inc](http://objective.inc), generate\_fx\_[map.py](http://map.py) 및 6개 생성 매핑 파일을 기능별 대조; project.xml과 audio JSON 확인. [verified.inc/build.txt는](http://verified.inc/build.txt%EB%8A%94) L03과 동일 역할의 참고. 소스 실행·컴파일·DLL 로드·게임 실행·패치·원본 변경·실제 음향 재생 없음. 저작권/라이선스 확정 전 소스/생성 테이블/바이너리 직접 복사·배포 금지, 승인된 V1 독립 구현 정책 유지. 분석 요약과 근거 위치만 저장. 28385 지원 표기는 실제 현재 설치 빌드27064903 호환 증명 아님.

### A. 기존 권위와 분석 범위

<mention url="https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68">SDD-BASELINE-001 — SDD v1 요구사항 기준선 및 개발 인계 — v1.0</mention>의 독립 구현/공통 Runtime 정책 및 <mention url="https://app.notion.com/p/42ac68f5db4c816b8767deef19534586">REQ-HERO-SKIN-001 — 영웅 스킨 요구사항 — v1.0</mention> SPEC-06-02의 49 요구/13 AC/12 TV(HS-TV-10\~21), <mention url="https://app.notion.com/p/42ac68f5db4c81e582e3cce7cfaf86bf">REQ-HERO-VIEWER-001 — 영웅 뷰어 요구사항 — v1.0</mention>의 REQ-HERO-050\~052, 060\~061, 071 및 HV-RESULT-001/002, <mention url="https://app.notion.com/p/42ec68f5db4c81d5a32ee3ae599c10d6">SDD-V5-GFX-001 — Graphics & Runtime UI Expansion — v1.0</mention> GFX001\~010/TV14\~16과 대조. 첨부 Hero\_Viewer\_Service\_Interface\_[Draft.md](http://Draft.md) §2.2\~2.4/3.4 및 Hero\_Viewer\_Backend\_Confirmation\_[Response.md](http://Response.md) §1/4/5/10의 기존 get\_spine\_resources / SpineResourceSet / RuntimeAdapter 계약도 참고. 이 두 첨부 문서는 설계 자료이지 현재 구현 검증 증거 아님. 본 검토는 관련 확정 문서의 기능 범위 대조이며 현재 제품 코드/Tasks 전체 구현 감사 아님. V1\~V6 기준선/순서 변경 없음.

분류 A = 기존 범위의 독립 재구현 설계에 활용 가능, B = 기존 정책·데이터 제약에 맞춰 재설계/검증, C = 추가 범위 후보(승인 전 구현하지 않음), D = 실제 DD1 엔진 접근이 필요한 V5 연구로 분리, X = 직접 이식 제외. 모든 분류는 AI 연구 제안; 코드 도입 승인 아님.

### B. 기능별 상세 분석 및 적용 원리 20개

| 연구 ID | 기능 | 소스 근거(원문 위치) | 관찰 사실 | 독립 설계 활용 및 제한 | 분류 |
| --- | --- | --- | --- | --- | --- |
| HSV-R01 | Viewport 확대/이동/복원 | viewer.c 57\~129,153\~187,206\~221 | 논리 1920x1080 좌표, 드래그를 창 비율로 환산. 100% OFF/200% 확대 기본, 105\~250% 5% 단계, 변환 인식 실패 시 zoom-only. 행렬 임시 변환 후 복귀. | 자체 Canvas의 뷰 변환과 자산 본래 좌표 분리, fit/pan/zoom/reset. 실제 bounding box·DPI·viewport 사용; 고정 수치/추정 pivot은 채택하지 않음. | A |
| HSV-R02 | 렌더 레이어/정렬 | viewer.c 227\~240; [raid.inc](http://raid.inc) 279\~298,344\~374 | 특정 hero draw entry만 교체/앞 순서 조정, pass 보존 의도. 던전 렌더 스택/게시 행렬의 임시 변경 후 원복. | 명시적 layer/group과 render-local transform 사용. 게임 queue/주소·sort key 이식 금지. exception 시 원복 또는 격리 컨텍스트. | B |
| HSV-R03 | 던전/전투 배율·간격 | [raid.inc](http://raid.inc) 87\~197,311\~342 | 파티 포인터로 세션 구분, 최대 4명, 영웅별/전체 배율. 전체 조정 시 개별값 초기화. 최대 스케일 기반 대칭 간격 및 rank 방향. | 독립 preview의 장면 레이아웃 참고. 실제 탐험/전투에서 조정은 V5 GFX002/003/004/005/009 별도. V1 파티/전투 연출 범위 자동 확대 금지. | D |
| HSV-R04 | FX 좌표·부착점 | [raid.inc](http://raid.inc) 200\~225,382\~425 | 활성 bone 조회와 방어 위치 보정, 몸체 배율·대형 이동을 FX 위치에 반영. halo는 크기 유지/위치 이동. | body-local/world/screen 좌표를 분리하고 bone/attachment anchor, inherit-scale 정책 명시. 몸체·FX·입력 좌표를 동일 scene transform으로 계산. 실제 bone 의미 검증. | B |
| HSV-R05 | 대사/목표 UI 배치 | raid\_[bark.inc](http://bark.inc) 93\~158; raid\_[objective.inc](http://objective.inc) 18\~72 | 몸체 경계 투영·최근 그려진 body만 사용, 후보 Y 위치의 겹침 면적 최소화·viewport 제한. 목표 텍스트 폭 휴리스틱 및 제한된 축소. | V5 GFX008 참고. 독립 뷰어의 overlay 필요 시 실제 글꼴 측정·bounds 기반 배치, 최소 가독성 유지. 고정 좌표·문자 폭 휴리스틱 복사 금지. | D |
| HSV-R06 | 모션 목록 구축 | [motion.inc](http://motion.inc) 103\~144,205\~252 | 영웅 정의 리소스에서 .skel 파일명 분해, 모션명 중복 제거, FX 전용 리소스 제외, idle/walk/combat 우선. 한 영웅 최대128 모션, 일부 예외. | 실제 skel animation\_names와 Action/Skill/리소스 연결 구분, 안정된 ID, 전체 후보/누락 표시. 파일명·중복 name만으로 레코드 병합 금지. | A |
| HSV-R07 | 스킬/모션 변형 | [motion.inc](http://motion.inc) 40\~49,160\~193,345\~354; motion\_[skills.inc](http://skills.inc); generate\_fx\_[map.py](http://map.py) 240\~271,358\~381 | 같은 body를 공유하는 여러 Skill ID와 clip/form별 preview choice, defend 일반 모션 유지, 특정 영웅 fallback. | Skill→Body/Clip/Variant 모델; 동일 모션 공유 시 스킬별 독립 표시. 실제 데이터와 명시 override만 허용; 추정 대체는 별도 표시. | A |
| HSV-R08 | 스킨 전환 및 선택 복원 | [motion.inc](http://motion.inc) 205\~262,561\~582 | hero pointer+id, idle/atlas dir 비교; 같은 영웅의 스킨 교체 시 기존 모션/effect/skill을 가능한 경우 복원; 새 영웅이면 reset. | SourceRef+record\_id+skin\_id+revision+stable choice key; 비동기 요청 세대 토큰, 리소스 준비 성공 시 원자적 교체. 실패는 명시하고 이전/새 스킨 혼용 금지. | B |
| HSV-R09 | 텍스처 재연결/검증 | [motion.inc](http://motion.inc) 264\~343 | atlas page의 basename을 선택 스킨 anim 폴더에 연결, 모든 texture 존재 및 재바인딩 handle 검사. 실패 시 retire. 단일 clip인 경우 실제 내부 이름 사용. | 공통 asset resolver에서 Skeleton/Atlas/Texture(모든 page) 세트 검증, Source/경로/대소문자/충돌 및 revision 확인. basename 단독 fallback 금지; 선택 실패와 병합 실패 분리. | A |
| HSV-R10 | 리소스 수명주기 | [motion.inc](http://motion.inc) 23\~28,64\~79,311\~343,507\~520,583\~608 | 게임 지연 삭제 큐, 새 body 먼저 확보 후 교체, 재생성/전환 시 이전 preview/target/FX 해제; 누락 항목 순환 건너뜀. | RuntimeAdapter의 handle 소유·release 계약 및 취소, 로딩/실패 상태; 이전 정상 preview를 표시할 경우 명확히 stale 표시. 메모리 제한·실패 반복 누수 검증. | B |
| HSV-R11 | 시전자 FX 연결 | generate\_fx\_[map.py](http://map.py) 35\~42,185\~196,280\~298,333\~337; [motion.inc](http://motion.inc) 438\~454 | art .anim/.fx, 실제 anim/fx 파일, shared FX 및 내부 token 추정 매핑; 선택 스킨 경로 우선, FX 원래 폴더 대체. 동일 key 후보 다수 가능. | FX relation과 asset provider/texture binding 분리. 기존 파서·Spine 내부 clip 목록 사용, 모든 후보/우선순위/출처 확인. 임의 basename·바이트 검색을 확정 연결로 사용 금지. | B |
| HSV-R12 | FX 교체/모드 관계 | generate\_fx\_[map.py](http://map.py) 316\~331; [motion.inc](http://motion.inc) 145\~153,183\~190 | base와 mod의 skill별 body/effect 차이에서 distinct animation replacement 16행 생성, 새 모션 존재 시 기존 FX choice 억제. | 기존 source precedence 및 HS-15 동순위 차단 사용. 레코드/asset 차이와 override provenance, 기존 모션은 원본 조회에서 보존. 교체=삭제/출력 승인 아님. | B |
| HSV-R13 | 시간축/반복 | [motion.inc](http://motion.inc) 80\~95,463\~482,523\~551,561\~608 | idle/walk/combat은 연속, 나머지 body/FX/target 길이 최대값을 기반으로 반복; duration+0.65초 최소1.6초, dt 최대0.1초. 소리 cycle 동기. | 공통 seconds clock, track별 start/end/loop, play/pause/seek/step/speed. 긴 dt·seek·반복 경계의 결정적 재구성, 프레임 인덱스 API 가정 금지. 수치와 반복 정책은 별도 Plan. | A |
| HSV-R14 | 변신·소멸·자세 초기화 | [motion.inc](http://motion.inc) 456\~520,533\~545; [raid.inc](http://raid.inc) 284\~293 | 형태별 effect clip, transform cycle에 clean skeleton 재생성, 소멸 시 일정 시점 body 숨김, 일부 Y 보정. | 변형/attachment/visibility를 preview track 상태로 관리, seek/reset/전환에서 상태 재현. 특정 영웅 하드코딩과 미확인 임계값은 data-driven 검증된 예외로만. | B |
| HSV-R15 | 대상 선택/피격/지원 | generate\_fx\_[map.py](http://map.py) 140\~170,198\~225; [motion.inc](http://motion.inc) 356\~421; [raid.inc](http://raid.inc) 246\~278 | info .target/.type과 art targfx/targchestfx/targheadfx, enemy/riposte hit·ally support 분리. skeleton\_common 고정 대체 대상, root/chest/head 3 FX 슬롯. | visual-only recipient scene 후보. 실제 대상 규칙·대상 수와 분리, 대상 선택/지원군·적군 및 가상 표본 명시. 공용 파서와 검증된 Bone anchor 사용. 현행 V1 범위 확인 전 신규 구현 금지. | C |
| HSV-R16 | 피격 타이밍 | generate\_fx\_[map.py](http://map.py) 54\~88; [motion.inc](http://motion.inc) 423\~436,463\~482 | 명시 cue frame/30초 환산, 없으면 body duration 30%를 0.08\~0.42초로 제한. hit playback 최소0.58초 +0.22초 회복; FX 길이 고려. 381 target 행 중 316개 frame=-1. | 타격 cue 출처(실제 animation event/검토된 override/추정)와 신뢰도 구분; body/FX/target tracks 동기. 실제 피해 적용 시간·전투 결과 증거로 사용 금지. 기존 FX 타이밍 검증은 HS-TV16/17, 신규 대상 기능은 C. | C |
| HSV-R17 | Localization·표시명 | generate\_fx\_[map.py](http://map.py) 280\~286,338\~344; motion\_[label.inc](http://label.inc) 5\~79 | body+effect의 유일 localization key만 생성; 명시 skill label/key 우선, 공통 한국어/asset 이름 대체. UTF-8 경계 잘림 방지. | 공통 localization resolver와 raw ID 보존. UI 언어/Source/revision 적용, 다의성 표시. 한국어 고정명·게임 hash 함수 이식 금지. | A |
| HSV-R18 | 음향 이벤트 매핑 | generate\_fx\_[map.py](http://map.py) 101\~137,255\~279,372\~397; motion\_[sounds.inc](http://sounds.inc); motion\_[audio.inc](http://audio.inc) 35\~44,106\~145 | event path/선택 mode/GUID overrides, 동일 GUID alias 및 일부 수동 대체. 스킬별 또는 body/effect key, 모호한 sound는 제외. 걷기/공통 모션 fallback. | AudioEventRef 후보와 bank/provider/권리/출처, exact/verified alias/heuristic 구분. 실제 bank decode·playback 기술 및 라이선스 별도 검증. 신규 기능 후보. | C |
| HSV-R19 | 음향 playback·scene gate | motion\_[audio.inc](http://audio.inc) 14\~32,48\~90,94\~151; audio/hero\_skin\_[viewer.town](http://viewer.town).load\_order.json; [motion.inc](http://motion.inc) 556\~608 | town 활성/raid 비활성, FMOD one-shot 확인, event name→GUID 대체, 3D listener 위치, release. 21개 bank load order 참조, preview cycle 시점에서 재생. | 독립 Runtime clock의 cue 및 AudioAdapter 후보, 기본 mute/명시 opt-in·stop/seek/loop 중복 방지, 실제 은행/권리·지원 전 disabled. 게임 mixer/주소/그룹 값 이식 금지. 재생 결과 미검증. | C |
| HSV-R20 | 게임 내부 접근/고정 예외 | viewer.c 245\~487; [verified.inc](http://verified.inc); build.txt; generate\_fx\_[map.py](http://map.py) 54\~99,203\~215,240\~267 | 빌드 특정 검증/게임 native 호출/attach 변경, 일부 예외·고정 ID/clip/음향 추정. 생성기는 설치 데이터 기반 정적 inc 출력. | 독립 뷰어에는 DLL hook/게임 메모리/고정 주소/컴파일된 전체 매핑 직접 이식 제외. V5에서 원리만 별도 연구, 독립 데이터·런타임 설계. 권리 및 승인 필수. | X |

A 6개, B 7개, C 4개, D 2개, X 1개. 같은 원리가 여러 버전에 조건부 적용될 수 있으며 분류는 주된 활용 범위. 기존 기능 수 또는 신규 REQ 수가 아님.

### C. 생성 데이터 분석 및 개선 방향

| 원문 파일 | 실제 행 수 | 관계 의미 | 독립 서비스의 개선 원리 |
| --- | --- | --- | --- |
| fx\_[map.inc](http://map.inc) | 190 | body path → FX path/name; 165 body, 188 고유 body+effect key | 복수 경로의 Source별 provenance와 ambiguity 보존 |
| fx\_[replacements.inc](http://replacements.inc) | 16 | old body+effect → replacement body | 기존/변경 분리; 우선순위와 revision 명시 |
| motion\_[names.inc](http://names.inc) | 354 | body+effect → 유일 localization key | 실제 locale resolver, 다중 후보는 선택 또는 UNKNOWN |
| motion\_[skills.inc](http://skills.inc) | 139 | body/effect/clip/skill ID/label/event/GUID | Skill identity와 form/clip을 분리; 재생 데이터와 게임 동작 분리 |
| motion\_[sounds.inc](http://sounds.inc) | 341 | body+effect → event/GUID | bank/provider와 alias 근거, 미지원 음향은 차단 |
| motion\_[targets.inc](http://targets.inc) | 381 | body+performer+skill → react/impact frame/3개 FX 위치 | root/chest/head anchor, cue 출처 및 가상 대상 표시 |

합계 1,421개 초기화 행(각 파일 안에서 동일 문자열 행 중복 0). 동일 스킬/모션이 여러 테이블에 나타나므로 독립 기능/스킬 수가 아님. target impact frame=-1 316/381(82.94%); 추정 시간의 한계가 크다. generator의 입력 폴더 heroes/fx/dlc/mods 및 .art.darkest, .info.darkest, 선택 event 목록, .guid\_overrides.json; file name 우선, 내부 바이너리 token fallback, shared FX 대체. source 우선순위는 일부 mod 우선+문자열 경로 비교이며 Steam Workshop/custom mod/사용자 effective policy 전체를 모델링하지 않음. regex의 제한된 field/ID 패턴, 유일 매핑 필터, 수동 override·예외가 존재. 원문의 매핑 자료는 제작자가 생성한 특정 설치본 스냅샷이므로 직접 DB import 금지. 우리 Parser/Index의 실제 SourceRef/Revision, active load order 및 작업 구성 기준으로 독립 생성. 생성기 자체는 실행하지 않았고 실제 installed assets와 테이블 전수 대조는 미실시.

### D. 독립 Preview Runtime 설계 후보

현행 공통 get\_spine\_resources(record\_id, action\_key, skin\_id?) / SpineResourceSet / RuntimeAdapter 책임 유지. 아래 이름은 구현 확정 API·DB schema가 아닌 논리 책임 후보. 별도 Spine parser/renderer/file scanner 중복 금지.

| 논리 구성 | 입력 → 출력 | 책임/안전 경계 |
| --- | --- | --- |
| Source Resolver | record\_id/Source/revision/skin/action → effective resource references | Base/Local/Workshop/User Custom 및 Workspace 예정 구성 구분. 공용 기존 규칙/충돌 정책 재사용. |
| Preview Mapping | 실제 Skill/Action/Animation/art → Body/FX/Variant references | 연결 원문과 해석 결과, missing/ambiguous/unsupported; 모션 공유와 스킬 identity 구분. |
| Asset Validation | Skeleton/Atlas/Texture all pages 및 FX refs → resource set/diagnostics | Spine version, named clip, 페이지/파일 세트, Source 일관성, 권리·해시. preview 가능≠병합/Export 가능. |
| Preview Session | 검증 resource set 및 선택/세대 → scene handle | 로드 취소·stale 결과 폐기·원자적 교체·release. Hero Viewer와 Hero Skins 공유. |
| Timeline Coordinator | seconds clock, duration, loop, seek/speed → body/FX tracks | 재생 시간 동기화, track state reset, 이벤트 중복 방지. 대상/음향은 승인된 별도 확장일 때만. |
| Render Context | viewport/zoom/pan/flip/bone anchors → draw layers | 카메라/view transform과 body-local/FX world coordinates 분리; actual bounds/fit; 논리 규칙 변경 없음. |
| Recipient Preview (후속 후보) | 검증된 target mapping/impact cue → 가상 body/hit/FX tracks | 전투 계산/실제 게임 상태와 독립, mock/추정 명시. 미승인 구현 금지. |
| Audio Adapter (후속 후보) | event/GUID/bank ref, cue, 승인 → audio result | 현재 구현·provider·bank decoder 미선정, mute/unsupported, 실제 game mixer 호출 금지. |

UI → 공통 Hero/Skin Service → 공통 자산/관계 검증 → RuntimeAdapter → PreviewCanvas. 상태 분리 후보: 요청(Record/Source/skin/action) / 로드 상태 / 리소스 세트 revision / 재생 time·speed·loop / viewport / track 상태 / 진단. 실패한 준비와 현재 정상 scene의 출처를 구분; source 변경 시 새 request generation, pending 결과 불일치 폐기. 모션/FX는 동일 clock; 대상·음향은 확장 승인 후 독립 track. 예시 독립 view transform은 scale·translation·mirror를 장면에 적용하고 실제 skeleton의 logic/data를 수정하지 않는 방향. V1 기존 RuntimeAdapter의 load/set\_animation/set\_skin\_textures/set\_time/set\_playing/set\_speed/set\_flip\_x/get\_duration/get\_bones\_world/render를 유지하며 필요한 확장 계약은 Plan/승인에서 판단.

### E. 기존 요구사항·CR 범위 판단

| 관련 확정 범위 | 활용 | 처분 |
| --- | --- | --- |
| V1 HS-03-07\~15 / REQ-HERO-050\~052 | 스킨/리소스/animation 검증, R06/R08/R09/R10 | 기존 범위 설계 보강; HS-TV10\~15,20/21 유지 |
| V1 HS-03-16\~25 | Action/Skill/FX/변신 및 지속 FX, R07/R11/R12/R14/R17 | 기존 범위 보강; HS-TV15/16/19/21. 지속 FX 실제 지원은 이번 소스로 입증 안 됨. |
| V1 HS-03-26\~43 / REQ-HERO-060\~061,071 | 재생·뷰 조작·Bone, R01/R02/R04/R13 | 기존 범위 보강; HS-TV12/16\~18/20. 실제 frame API/새 벡터 기능 불채택. |
| V1 HS-03-44\~49, HS-12\~16 | 후보/예정 구성·출처·원본 보호, FX 동순위 차단, R08/R09/R12 | 기존 범위 보강; preview success≠Export/merge safe. HS-TV19 및 CL04/05 유지. |
| V1 대상 피격·지원 연출 | R15/R16; HV-RESULT001/002는 계산/관련 링크 및 기존 애니메이션 유지, 새 가상 대상 연출 전 범위가 명시된 근거 없음 | 추가 후보 C; 기존 FX timing 검증과 분리. 승인 범위 확인 후 실제 확대 필요 시 CR. |
| V1 음향 미리보기 | R18/R19; 조회한 HS-03-01\~49에 독립 음향 playback 계약 없음 | 후속 연구 C; 다른 버전의 기존 audio 계약 범위 재검토 후 신규 요구이면 CR. 이번에 신규 승인 없음. |
| V5 GFX001/002/004/005 | R01/R03/R04, 캐릭터 창·던전 배율/위치/영웅 개별 | 직접 정적 근거 보강; TV14/15 실제 NOT\_RUN |
| V5 GFX003/008/009 | FX·전투/대사/목표·장면별 처리 | 부분 정적 근거; 독립 전투 규칙/전환/필수 UI 및 입력 시험 필요 |
| V5 GFX006/007/010 | 스킨별 scale·실제 카메라·영속 프리셋 | 해당 완전한 기능의 원문 구현 근거 없음; 기존 G11 정책 유지, 지원 단정 금지 |
| V5 TV16 / V4 CM·THM | FX/음향/기존 game load order 참고 | 호환/실제 재생·두 로드 순서/회귀 미실행. CM 신규 슬롯/codec 근거 아님. |
| V6 D06/D18 | 독립 preview 결과와 실제 엔진 상태 구별 | V6 실제 event source/Bridge 근거 아님. OPEN 유지. |

기존 V1 HS-03 및 V5 GFX 계약 안의 설계 상세화는 신규 CR 불필요. 대상 연출/음향·복수 대상/비교 동기화 등 기존 범위를 넘어서는 제안은 범위 확인 및 사용자 승인/CR 필요 시 별도 등록. 자동 채택/신규 REQ/AC/TV 생성 없음. 기존 V1 스킨 동순위 차단과 독립 구현 정책은 모드 generator의 path 순서/고정 예외보다 우선.

### F. 후속 검증 후보 12개 (실행하지 않음)

| 후보 ID | 검증 대상 | 검증 계약/필수 기대 |
| --- | --- | --- |
| HSV-T01 | 소스/모드 충돌 및 revision | 동일 Hero/Skin ID 다른 Source, 동일 상대경로, stale 작업 구성; 기존 우선순위/동순위 차단, provenance 표시. |
| HSV-T02 | Body/Clip/Skill 관계 | 같은 skeleton 여러 skill, 하나의 이름 여러 clip, 변신; 실제 이름/선택 유지, 모호하면 UNKNOWN. |
| HSV-T03 | 다중 atlas page/스킨 전환 | 일부 texture 누락/다른 skin stale load, PNG only/custom spine; 혼합 없음, 오류 표시/안전한 전환. |
| HSV-T04 | 리소스 수명주기 | 빠른 변경·실패 반복·취소/close, handle release와 메모리 제한; 원본 불변. |
| HSV-T05 | 공통 clock | Pause/seek/step/speed/loop, 긴 dt·끝 경계; body/FX 재현·중복 trigger 방지. |
| HSV-T06 | 변신/attachment 복원 | clean state 및 visibility, 반복/seek·전환 후 이전 pose 잔류 없음. |
| HSV-T07 | 좌표/레이어 | zoom/pan/fit/flip/DPI·다중 page, FX bone/anchor·겹침·클리핑; 뷰 변환과 게임 논리 분리. |
| HSV-T08 | FX provider/지속/누락 | 원본과 예정 구성, 복수/동순위/texture missing, FX hide; 기본 body 가능 여부 별도/병합 안전 판정 분리. |
| HSV-T09 | Localization | 공유 모션의 여러 skill/다국어·누락 key, raw ID fallback·출처 정확. |
| HSV-T10 | 대상 연출(추가 후보) | 적/아군/지원/riposte/다중 대상, root/chest/head/추정 cue, actual combat 결과 오표기 0; 별도 승인. |
| HSV-T11 | 음향(추가 후보) | 이벤트 alias/GUID/누락 bank, one-shot/loop·정지/seek/mute/권리, 중복 및 실제 game mixer 접근 0; 별도 승인. |
| HSV-T12 | V5 실제 게임 표시 및 복구 | 정확한 build·rights/approval, TV14\~16 및 G01\~07, 두 로드 순서, 클릭/판정/기본 복원; 현재 실제 실행 금지. |

### G. 적용 순서 및 한계

추천 순서(기존 Tasks 변경 아님): V1 공통 자산 관계·검증 → 모션/스킨 전환·공통 clock·FX/좌표 → 기존 HS-TV 및 관련 Viewer 수락 검증 → 승인 범위 확인 후 대상/음향 별도 연구 → V5 실제 엔진 증거. 20 원리/6 테이블/8 논리 책임/11 영향 행/12 시험 후보, 신규 정식 ID/계약 0. 소스 내 최대128 motion·4 raid party·1920x1080·배율/FX 타이밍/특정 대상 모델은 예시 모드의 구현 제약으로만 기록; 우리의 데이터/설계 기준값으로 채택하지 않음. 원문 함수/행 위치는 ZIP 내 파일 기준. 전체 바이너리와 소스의 빌드 동치·Spine 정확성·실제 playback·모드 충돌·rights 미확인. 31 TV 모두 NOT\_RUN, G14-05 STATIC\_PARTIAL, TV17 BLOCKED\_INPUT, G14/D06/D18 및 7 위험/RIGHTS OPEN. 기존 L03의 연구 재분류 제안 14/16/1 유지(실제 PASS 아님), G01\~07 충족 0/7. V1 우선, A02\~A06 별개, 기존 제품 코드/main/기준선/권한 정책 불변.
