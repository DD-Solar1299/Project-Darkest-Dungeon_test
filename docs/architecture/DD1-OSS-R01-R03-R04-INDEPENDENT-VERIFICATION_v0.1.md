# OSS-R01 / R03 / R04 — 독립 기술 검증 v0.1

2026-12-09 KST / INDEPENDENT_RESEARCH_CHECKS_PASS / PRODUCT_INTEGRATION_NOT_RUN / SAVE_GATE_OPEN. 사용자 요청으로 기존 OSS 재사용 8개 후보 중 R01 공통 파서, R03 DSON envelope/tree, R04 DSON type/hash를 실행 가능한 연구 harness로 검증. 현행 main e9852893a250fd8237a044a68aca328052c17550 및 AGENTS.md 재조회. [기존 MIT 검토](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/59e80b350d0019185bf0ab35e2f681eabea69460/docs/architecture/DD1-MIT-SIX-SOURCE-REUSE-REVIEW_v0.1.md), [A06 기존 기술 기록](https://app.notion.com/p/42dc68f5db4c81e4b008f6ab8e5740d7) 참조. A06 envelope 합성 10/10 및 기존 read guard/HL-007 합성 근거는 별도 이력; 이번 결과로 실제 제품 상태나 권한을 승격하지 않는다.

## 1. 방법 및 재현 증거
- Linux Python 3.13.5 / stdlib only. Windows 프로젝트 환경 3.14.10과 다름. 실제 명령 python verify.py --root /mnt/data. 총39/39 assertions: R01 18, R03 14, R04 7. 실패0(최종 실행). 본인이 작성한 연구 검사이며 독립 리뷰/전체 CI/제품 AC가 아님.
- main src/dd_viewer/backend/parser/formats.py blob 3d3aedcccaf74e44a246229d58c27e63d89286cb의 lexer 발췌(2408 chars incl LF, FNV1a 671272764; connector 원문 slice와 전사본 일치 확인). parsed.py Token/Field/Node 생성자 확인 후 동일 필드 모양 namedtuple 사용. 전체 모듈 import/ParseResult/serializer/제품 통합 시험 아님. FNV는 단순 비교 지문, cryptographic authenticity 아님.
- [Stagecoach parser](https://github.com/LeoVen/darkest-stagecoach/blob/258db78a18b2b411c84d4c5f43a9628d2b895cb6/parser/src/lib.rs)와 [robojumper DSON docs](https://github.com/robojumper/DarkestDungeonSaveEditor/blob/b5223a48e33bc3e6774d7f9ae4a53f38511b1b00/docs/dson.md), [DsonFile](https://github.com/robojumper/DarkestDungeonSaveEditor/blob/b5223a48e33bc3e6774d7f9ae4a53f38511b1b00/src/main/java/de/robojumper/ddsavereader/file/DsonFile.java), [DsonTypes](https://github.com/robojumper/DarkestDungeonSaveEditor/blob/b5223a48e33bc3e6774d7f9ae4a53f38511b1b00/src/main/java/de/robojumper/ddsavereader/file/DsonTypes.java) 직접 재열람. 외부 Rust/Java 실행 및 코드 복제/런타임 도입0. 구조/필드 규칙에 근거한 독립 Python 연구 코드.
- 사용자 제공 heroes.zip/effects.zip/262060.zip/maps.zip/modes.zip/shared.zip 읽기 전용. 입력 ZIP SHA/크기 및 해당 멤버 SHA를 산출물에 보존. 원본/게임/Save/기존 제품 코드 변경 없음.
- 실제 보존 ZIP DD1_OSS_R01_R03_R04_Lab_v0.1.zip 12316 bytes, SHA256 dbf6932164d29e3c22f3a5109a9c6880e7e9981a55ec76bdf6760c87d516a018, CRC 정상, 5파일(verify.py, results.json, checks.csv, source_archives.csv, README.md). [개인 Library](https://chatgpt.com/library/d/6b1844a7ba9c8191b32b9674c9c60c08) 업로드 성공. libfile_7e86bffb46788191bcff4728e2d006bb. 원본 게임 데이터/Save/바이너리/원본 ZIP 미포함, Notion 직접 첨부/Project source 자동 추가 아님.

## 2. R01 — 기존 lexer 차이 재현
합성 armor .hp 38.spd 0은 현행 parse_darkest가 hp values 내 38.spd 및 0으로 반환, spd 별도 필드 없음, diagnostics0. 숫자 prefix+known field의 비인용 토큰만 진단 후보로 잡는 좁은 detector와 span proposal 작성. 원문 수정/자동 분리 확정 없음. 정수/부호/소수/%/따옴표/escaped/인라인 주석/중복 및 빈 필드/미종결 quote/비인용 dotted identifier/unknown suffix/Unicode 케이스 포함. 18 checks PASS. split_candidate는 original raw concatenation과 해당 line/column slice 일치 검증. 실제 serializer span/reparse/roundtrip 및 UTF8 byte 위치 전수 검증 미수행.
458 .darkest 멤버, 14874 lines, 기존 lexer diagnostic line events356, UTF8 decode skip0. 좁은 whitelist에서 effects.zip/base.effects.darkest 3건 후보(파일 SHA b1e91e56deb6fa8a7c679d4572e694efac55390c955098af2b35ab21b9f5d4e2). 356은 실제 엔진 구문 오류 수 아님. historical LLE 884 anomalies는 이번 원본 범위에서 재검사 안 함. unknown field와 quoted glue, 숫자처럼 보이는 dotted identifier, schema 미확인 경계는 자동 확정 금지. Stagecoach HashMap/first-wins/empty drop 불채택. 현재 I03 유지, 향후 담당자가 명시적 diagnostic/보존형 lexer를 기존 approved AC와 정합화하고 회귀 시험 후 적용. 현행 제품 parser 수정0.

## 3. R03 — DSON 실제 구조 및 합성 오류 검증
14 checks PASS: synthetic root/subtree, physical offset 순서와 Meta2 순서 차이, depth guard, truncation/magic/count/layout/parent/object index/direct/all child counts/name hash/name length/duplicate offsets 거부. 64-byte header, Meta1 16B, Meta2 12B, sorted physical offset boundaries, UTF8 name and hash, exact parent/index/child counts, bounded single-root/depth profile. 비정상 allocation 및 누적 resource/CPU/전체 공격 표면 감사 미완료. embedded depth 시험은 depth parameter guard; 전체 nested depth9 fixture 재현 아님.
| 파일 | 객체 | 필드 | 결과 |
| --- | ---: | ---: | --- |
| crow_map1.dm | 7 | 23 | STRUCTURE_PASS |
| DD_map1.dm | 193 | 1139 | STRUCTURE_PASS |
| DD_map2.dm | 243 | 1458 | STRUCTURE_PASS |
| DD_map3.dm | 441 | 2658 | STRUCTURE_PASS |
| DD_map4.dm | 43 | 274 | STRUCTURE_PASS |
| town_invasion_0.dm | 90 | 528 | STRUCTURE_PASS |
| tutorial_crypts.dm | 92 | 527 | STRUCTURE_PASS |
| NG+ town_invasion_0.dm | 90 | 528 | STRUCTURE_PASS |
| NG+ starting_save/persist.map.json | 18 | 88 | STRUCTURE_PASS |
| hero/backer_heroes.json | 382 | 3423 | STRUCTURE_PASS |
| 합계 | 1599 | 10646 | 10/10 |
9 unique SHA (town invasion 동일 bytes 2회), top-level counts만. 9 embedded DSON 후보 재귀 구조 검사 성공, 내부 객체/필드 수 합계에 미포함. 실제 top-level Meta2 offset disorder0, duplicate same-object name0. NG+ starting_save는 설치본 초기화 map 자료이며 활성 profile Save 아님.

## 4. R04 — type 후보 및 hash 검증
7 checks PASS: synthetic duplicate occurrence0/1 보존, int32/float32 모호성, unknown raw bytes, 명시된 합성 int32 값42, raw payload, az/bE 5263 hash collision 및 multi-candidate 보존. 동일 hash winner 선택 안 함. 실제 top-level fields 중 INT32 및 FLOAT32 모두 후보6069, UNKNOWN_RAW9; heuristic candidates 겹침, 타입 확정 아님.
DsonTypes.java의 일부 field-path 규칙을 대상으로 shape 검사:
| 규칙 | 범위 | 일치 |
| --- | --- | ---: |
| backer_heroes/*/(combat_skills,camping_skills,quirks) | top-level | 1140 |
| map/bounds, areas/*/bounds, areas/*/tiles/*/(mappos,sidepos) | top-level | 9 |
| 위 map rules | embedded | 1759 |
| 합계 | 10 member occurrences | 2908 |
IntVector count/length 일치, FloatArray aligned bytes/finite values 확인. 선택한 규칙 내 shape mismatch0, 실제 게임 의미·유효값·모든 필드 타입·class mapping·roster/status 확인 아님. 중복 실제 데이터가 없어서 duplicate 검증은 합성만. DSON writer/roundtrip/개인 Save/실제 영웅 현황/HL-007/RPT/UI 모두 미실행.

## 5. 처분
| 후보 | 이번 검증 | 잔여 |
| --- | --- | --- |
| OSS-R01 | SCOPED_DEFECT_REPRODUCED / DIAGNOSTIC_PROPOSAL_PASS | 전체 field schema/역사 LLE 예외, 기존 I03 통합·AC/Windows 회귀 |
| OSS-R03 | SYNTHETIC_AND_INSTALLATION_STRUCTURE_PASS | 기존 A06 read guard/identity 및 실제 격리 Save, 입력 전체 보안/리소스 경계 |
| OSS-R04 | PARTIAL_TYPE_SHAPE_EVIDENCE | 현재 build typed fields, 실제 roster/상태 및 class hash 후보 mapping, 화면 비교 |
현재 research harness는 제품 module/서비스로 배치하지 않는다. 실제 제품 적용은 기존 I03 및 A06 담당과 조율, V1 동결/기존 V2/V3 Plan·승인 AC 추적, 별도 작업 branch, 권리/안전 검토 및 테스트 필요. R01 후보 detection이 엔진 허용 증명 아님. A06 자동화 중복/변경 없음. 실제 Save 쓰기 금지, RISK-SAVE OPEN, 제품 AC/TV NOT_RUN 유지. 기존 라이선스 정책 및 RIGHTS OPEN 유지. 제품 코드/요구사항/의존성 변경0, main 병합0. 이번 자체 검증 결과만 문서 기록.