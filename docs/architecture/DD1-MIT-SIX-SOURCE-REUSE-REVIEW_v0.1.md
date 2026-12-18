# MIT 6종 실제 소스 분석 및 재사용 기능 선정 v0.1

2026-12-09 KST / SCOPED_STATIC_REVIEW_COMPLETE / REUSE_SELECTION_READY / IMPLEMENTATION_NOT_RUN / RIGHTS_OPEN.
사용자 요청에 따라 6개 외부 저장소의 branch head 및 recursive tree를 조회(모두 truncated=false), 정확 commit에서 핵심 코드/설정 26개 파일과 LICENSE 6개를 읽고, 현행 프로젝트 main e9852893a250fd8237a044a68aca328052c17550의 관련 코드·AGENTS 11개 파일을 대조. 전수 소스/보안/전이 의존성 감사 또는 실행 검증이 아니다. 이전 LIB-DD1-OSS-001 v0.2의 채택 결정을 기능별 선택으로 구체화. 기존 V1 구현 작업, V2/V3 Plan 및 기술 검증 담당과 충돌하지 않게 연구/인계만 수행. 제품 코드/새 의존성/외부 원문 복제/실제 테스트/실행/배포/merge 0.

## 1. 소스 및 권리 고정
| MR | 저장소 | 정확 source commit | LICENSE blob | 확인 |
| --- | --- | --- | --- | --- |
|29|[Stagecoach](https://github.com/LeoVen/darkest-stagecoach/tree/258db78a18b2b411c84d4c5f43a9628d2b895cb6)|258db78a18b2b411c84d4c5f43a9628d2b895cb6|27a36388f4f88be67d8f2b0c496d85b341bdb210|MIT / Leonardo Vencovsky 2021|
|30|[darkest-editor](https://github.com/awlsn/darkest-editor/tree/1e8f070726eca179551e90d0ee9b853b2ea5ba7d)|1e8f070726eca179551e90d0ee9b853b2ea5ba7d|7e0b4402802a6f926c2572b6cae1b0ac9fed5e8d|MIT / awlsn 2020|
|15|[robojumper SaveEditor](https://github.com/robojumper/DarkestDungeonSaveEditor/tree/b5223a48e33bc3e6774d7f9ae4a53f38511b1b00)|b5223a48e33bc3e6774d7f9ae4a53f38511b1b00|168011a273827ab425a239dee92a4af795895827|MIT / robojumper 2018|
|36|[DD XML Extractor](https://github.com/TheRealMorgenfrue/dd-xml-extractor/tree/1e0124553a00178f11cccbc1828d799cc4bda5dc)|1e0124553a00178f11cccbc1828d799cc4bda5dc|a8c065509743e9c5b542e425a79cb47b7bd68f90|MIT / TheRealMorgenfrue 2023|
|37|[Translation Assistor](https://github.com/RavelMaurice/DarkestDungeon_Translation_Assistor/tree/26948b1391479d8b3dcb8f3891e3de046adebed5)|26948b1391479d8b3dcb8f3891e3de046adebed5|0ddc4008d9e7fdb815f5aba73a80deb26f7b1f35|MIT / JunseoHo 2020|
|38|[Stats Editor](https://github.com/Munvik/DarkestDungeonStatsEditor/tree/646a91955f6b73f4262e02b785b02909603eb72a)|646a91955f6b73f4262e02b785b02909603eb72a|b426677e906341271b05d6c133d580ff4735d22b|MIT / Monfikowsky 2025|

LICENSE 원문을 위 commit에서 재확인(Assistor LICENSE.md, 나머지 LICENSE). root MIT는 각 자산·node_modules·외부 바이너리 및 파일별 권리까지 확인한 것이 아님. darkest-editor server/package.json의 ISC 표기는 root MIT와 구분하여 해당 배포 코드 권리 감사 필요. 프로그램 자체 Unlicense·Qt 및 무료 공개 정책 유지. 직접 재사용 확정 시 원문/commit/변경 부분/원 저작권과 허가·면책 전문 기록; reference-only 자료를 배포 SBOM의 실제 의존성으로 표시하지 않는다.

## 2. 실제 코드 분석 (26파일)
아래 경로는 §1의 정확 commit 기준이다. line range는 핵심 위치. 파일 전체 또는 핵심 코드의 구조적 정적 검토로 범위를 제한한다.

### MR29 Stagecoach — Rust / React
- parser/src/lib.rs (blob 896f4a97428dd421c38cc3f02f5098f19e98c78d, L6–105, tests L111–172): unquoted .[A-Za-z] 분할, quoted values, decimal 및 glued field 처리. HashMap은 중복 필드를 덮어쓰고 빈 필드 제외. 비인용 dotted literal 오분리, escape/인라인 주석/닫히지 않은 quote 등의 처리 한계; 코드의 게임 허용 주장 자체는 실행 근거 아님.
- root_finder/src/lib.rs (L7–80): 최대 32 directory 동시 처리, file_type으로 symlink 미추적, heroes/<id>/<id>.info.darkest exact pattern, 접근 불가 경로 skip. 기존 I02가 출처/identity/증분/diagnostics를 제공하므로 교체 안 함. Windows reparse 보장은 별도.
- mod_reader/src/reader.rs (L19–385): portrait, locale, skill/equip icon, Steam ID 및 XML merge. 첫 후보/첫 값 채택은 모호성 숨김 가능. 기존 projection/asset binding 유지.
- mod_reader/src/effects.rs (L8–86): 모든 하위 폴더 effects/buffs 검색, sorted first-wins, lossy UTF8, malformed JSON의 id/stat_type 문자열 추출. 백업까지 포함 가능, key association과 engine winner 불확실. 진단 탐색 힌트만; 권위 해석/자동 수리/first-wins 금지.
- xml_parser/src/lib.rs (L12–63): language별 CDATA 및 동일 ID 다중 값 보존, 중간 오류 시 일부 block 반환. 기존 XML reader가 exact source/occurrence/fingerprint를 보존하므로 유지. partial 상태를 정상으로 승격하지 않음.
- mod_parser/src/synergy.rs (L84–312): skill target/mode-specific effects, local→base Effect 및 Buff lookup, heal/guard/move/status 시너지 태그. 다른 rank/mode 첫 target 재사용, 미인식 수치 0, 단순 대상/부호 heuristic. 근거 후보로만 적용; 기존 추천/가상 계산을 검증 없이 확정하지 않음.

### MR30 darkest-editor — Node/Svelte prototype
- server/index.js (blob e6b5cf390d9bdae38d8305ce20de80938a198a22, L5–137): XML tooltip key + buff.stat_type/sub_type, amount의 %/정수 대입 및 색상 tag→HTML, trinket id→name. 결과 JSON 별도 출력. 제한된 placeholder/rounding/CDATA 정규식, 첫 match/언어 및 unknown 처리 미흡. 사용자의 locale/원문/실제 단위와 분리한 표시 projection만 채택.
- client/src/App.svelte (L15–93): Buff ID를 object로 치환, find first, 미해결 undefined 가능. 주요 목록 주석 처리, download(filename,text)가 정의되지 않은 obj를 참조. 완성 CRUD/새 ID/의존성/패키지 생성 없음. 이전 '장신구 편집기' 표현을 prototype으로 정정.
- server/package.json: ISC 표시 및 cheerio/fast-xml-parser/xml2js, test script placeholder. client/package.json: Svelte/Rollup/sirv. node_modules와 game data/asset이 tree에 포함. 전체 프로젝트, UI, 저장/다운로드, 원본 data 및 의존성 복제 금지. 기존 GR/TQ 규격과 PySide6로 독립 표시.

### MR15 robojumper SaveEditor — Java / Rust
- src/main/java/de/robojumper/ddsavereader/file/DsonFile.java (blob f5547d3798a070a89072703a082fa71a38a0c659, L39–215, L244–332): LE header, Meta1/2/data offset/size, hash, parent stack/child count, field offset. 실제 구조 검증의 근거 후보. 매 필드 다음 offset 탐색 비용 및 비정상 allocation/overflow/경계 별도 검토.
- 같은 file/ DsonField.java (L45–161 및 나머지 field handlers): hardcoded type 우선, alignment/size heuristic, bool pair/int/vector/embedded file. 추론을 확정 타입으로 보지 않음.
- 같은 file/ DsonTypes.java (L11–141): field/path 기반 타입 특례, UTF8 byte hash *53, int32 overflow, NAME_TABLE 단일 name map. 충돌/오인식 위험; 원시 정수 및 후보 다중 보존.
- src/main/java/de/robojumper/ddsavereader/model/Roster.java (L26–135): hero GUID map, dismissed count, lastPartyGuids. 현재 보유/사망/해고 상태 및 실제 현재 빌드 typed schema 별도 검증.
- rust/ddsaveedit/ddsavelib/src/file/bin.rs (L18–651): read/write offset, alignment 및 여러 타입 처리. unwrap/비정상 입력과 write 경로 분리 필요.
- src/test/java/de/robojumper/ddsavereader/file/ConverterTests.java (L25–130): decode→encode→decode, duplicate files size comparison 제외. 원본 byte equality 증명 아님; upstream 테스트 실행 안 함. real Save fixtures/제3자 데이터 미복제. A06의 기존 read guard/actual identity/roster/UI 미검증 상태 유지. Java/Rust runtime·watcher·writer 도입 없음.

### MR36 DD XML Extractor — Python / PyQt6
- module/xml_tools/xml_parser.py (L33–215): multiline CDATA, 원문 줄 위치, malformed CDATA repair, color code extraction. sanitize 단계에서 file.writelines 호출 존재, multiline strip 및 dict key 충돌로 원문 손실 가능. read-only repair proposal, token/색상 추출 아이디어만 선택.
- module/xml_tools/xml_substituter.py (L25–105): target language replacement preview, extracted lines와 번역 line index 결합, strict zip으로 color fragment count 검사, failed list. 동일 문장/순서 변경/중복 occurrence/공백/escape에 위험. exact FileRef/key/occurrence/fingerprint 기반 매핑으로 변경.
- module/xml_tools/xml_validator.py (L30–100): source/target ID difference, missing entries 및 failed translations. membership 검사로 반복 ID 개수와 target-only 차이 부족; 양방향 multiset/occurrence와 placeholder sequence 비교로 보완. PyQt6 signalBus 의존 분리. 기존 PySide6 유지, LOC2 compiler 구현 증거 아님.

### MR37 Translation Assistor — Java
- src/file/Language.java (L6–66): ordered Vector<Entry>, index로 get/set. repeated key 보존 가능하지만 exact provenance 없음.
- src/file/Localization.java (L29–117): DOM XML 파싱, 첫 language를 기준으로 missing/extra ID를 remove로 비교(반복 개수 차이도 비교 가능). index로 번역 대응하면 재정렬 위험. DOM 외부 entity/DTD 차단 설정 검토 필요; 기존 parser의 DOCTYPE/ENTITY 차단 유지.
- src/file/IntegrityReport.java (L19–60): HTML report file 직접 쓰기 및 issue text 삽입. 기존 diagnostics/명시 문서 출력으로 대체, raw HTML/자동 파일 생성 금지.
MR36과 중복되는 key 검사 구현은 하나의 기존 Localization/Validation 책임으로 통합한다.

### MR38 Stats Editor — C#/.NET8 WPF
- Source/DarkestDungeonParser.cs (L12–99): 정규식으로 고정 순서 양의 정수 필드, weapon/armour 줄 삭제/재생성, File.WriteAllLines. 음수/소수/추가/중복/순서 변형 보존 불가. parser/writer 모두 채택하지 않음.
- Source/StatModifier.cs (L9–27): original list index 기반 DMG min/max 및 HP에 (1 + percent/100) 적용 후 Math.Round. 기준값으로 반복 변경시 누적 방지. index 대응, 반올림/허용 범위/overflow/정체성/불일치 검증 없음. 게임 능력치 계산이 아닌 제작자가 요청한 원시값 변환으로만 사용.
- Source/FileManager.cs (L6–21): .bak 생성/직접 덮어쓰기 복구. 원본 RO/transaction 정책 위반, 제외.
- DDStatsMod.csproj (L3–17): .NET8-windows WPF/WinForms, ico 포함. .NET/GUI/아이콘 이식 금지. 기존 Python/Workspace 사용.

## 3. 기존 main 코드 대조
main e9852893a250fd8237a044a68aca328052c17550 고정. 다음 실제 파일을 검토(AGENTS 포함 11개):
- AGENTS.md blob c4657efdec9d202ace7226d7fcf36c91876f24a8: 원본/Save RO, Workspace/명시 Export, reference runtime dependency 금지, 스킨 독립 구현, 신규 의존성 별도 승인.
- backend/parser/formats.py blob 3d3aedcccaf74e44a246229d58c27e63d89286cb L15–74/92–137: 공백 기반 lexer/필드·원문·duplicate JSON order·strict UTF8·XML DTD 차단, PARTIAL/ERROR, dedicated binary unsupported. glued token 일부가 SYMBOL로 해석될 수 있으므로 실제 새 fixture로 차이 확인. Stagecoach 통째 교체 금지.
- backend/discovery/scanner.py blob 8f6b0f22265085af8fe9a9860d72dee219d5589d: scope, increment, fingerprint/identity, diagnostics. 기존 유지.
- backend/normalization/hero_class.py blob e885dc7354ad0fd6df80e82f62834e2d0c23bf96 L26–95: exact hero root/ID + evidence. 유지.
- backend/localization/xml_entries.py blob 50da8f449260afe43853ff4fe6603a18b4e372f2 L10–106, backend/services/common/localization.py blob 7e48711c6fe139ad241d6935dde2f80a51ef8f94: language/key/occurrence/fingerprint 및 exact lookup, source scoped display fallback. 기존 유지; 검증/색상/placeholder 추가 후보.
- backend/services/common/hero_recommendations.py blob 174cab9f5382f0e7dbc310c5f68cdbed4ec42176: 정적 Base ID 추천. backend/services/common/hero_mechanics.py blob a3822c1365b3e0c5494f799686cbae7eab5b6f3b: mode/riposte exact evidence. hero_build_projection.py blob 247f0c220944da16eb813112856f0b5ed821bccb: equipment raw evidence 및 selected skill Effect claims, 게임 계산 없음. synergy는 evidence candidate만 보완.
- backend/workspace/serializer.py blob 269c239866f22778567f1d3a50eb5319ef40aea1: byte-level exact .darkest token/JSON string edit; XML exact-byte preservation only. 새 구조/다중 수치/번역 쓰기 승인·검증 필요.
- backend/services/common/workspace.py blob 4ca09f247f3cd9744a8c3c082e6ea3009ba6c499: preview/approval/apply/undo/redo/commit/recovery. 보존. raw file write 금지.
경로 prefix src/dd_viewer/. recursive tree의 선별 범위에서 별도 DSON decoder 모듈 미발견. legacy/다른 branch/A06 automation 전체 감사 아님. 현재 A06 실제 Save/roster 검증 미완료 기록을 참조. A06 기술 검증과 A06 서비스 구분.

## 4. 선정한 기능 8개 (연구 ID, 기존 SDD/AC/TV 번호 아님)
| ID | 후보 | 출처 | 대상/방식 | 우선순위 및 게이트 |
| --- | --- | --- | --- | --- |
| OSS-R01 | glued field 및 decimal/quoted token 보존 | MR29 parser | 기존 I03 lexer 확장 검토, exact byte span 유지 | P0 연구; V1 진행 중인 parser 소유자 및 회귀 승인, 884 historical anomalies 재사용 |
| OSS-R02 | skill→Effect→Buff→role evidence | MR29 synergy | I04/A04 기존 관계, A06 projection; first-wins/heuristic 제외 | P1; GR02/03/04/08, V1/후속 범위 정합화 |
| OSS-R03 | DSON envelope/object tree/read bounds | MR15 DsonFile/Rust bin | 기존 A06 기술 검증, I03/I04 read-only 후보 | P0 기술; A06 기존 승인·실제 격리 evidence 요구 |
| OSS-R04 | DSON typed field/hash/roster | MR15 DsonTypes/Field/Roster | raw/typed/unknown/multi-candidate 분리 | P0 기술; 실제 Save/HL-007/RPT 확인 전 unbound |
| OSS-R05 | Trinket/Buff tooltip & localized title | MR30 server, MR19/03 | GR/TQ 및 기존 Localization projection; raw amount와 displayed value 분리 | P1; V2 편집/도감, 2026 description_tooltip_id 및 placeholder 지원 검증 |
| OSS-R06 | 번역 색상/placeholder/CDATA 보호·미리보기 | MR36 parser/substituter | 기존 Localization 및 Workspace 경로, read-only repair proposal | P1; exact occurrence/revision, LOC2/실제 XML write 별도 |
| OSS-R07 | 번역 누락/추가/중복 개수 차이 | MR36 validator + MR37 Localization | 하나의 공통 검증 및 기존 diagnostics/report | P1; duplicate dialogue 합법 사례 유지 |
| OSS-R08 | 기준값 기반 HP/DMG 비율 일괄 조정 | MR38 StatModifier | 기존 CL03/Batch/Workspace preview, decimal rounding 정책 후보 | P2; V2 범위 및 기존 숫자 수정 계약/AC/atomic batch 검증 전 차단 |

우선순위는 연구 순서이지 승인된 Tasks/REQ 변경이 아님. 별도 외부 runtime dependency 0, 선택된 동작은 현재 Python 구조에 맞게 독립 구현 또는 파일별 권리 검토 후 최소 포팅. scanner/identity, XML reader, UI/serializer/workspace 유지. 기존 Stagecoach image pipeline/스킨 코드 사용하지 않음. MR30/MR38 저장·export·rollback은 제외. MR37 GUI/HTML writer 및 MR36 자동 원본 정리 제외. Java/Rust/JS/.NET/PyQt6 의존성 설치 금지. 원문 그대로 복제하는 파일 없음.

## 5. 검증 후보 및 인계
R01: glued fields, quoted dots/escape, .5/7.5%/signed/paths, empty/repeated fields, comments/unclosed quote, UTF8 span and unchanged raw, malformed ambiguity, round-trip.
R02: same ID multiple source/mode/rank, ambiguous/unknown provider, disabled/zero chance, performer/target/group/new selectors, Daze legacy/native, no invented winner or combat result.
R03/04: synthetic header/offset/truncated/overflow/tree cycles/duplicate keys/alignment/embedded depth/unknown type/hash collision, no external write, existing A06 approved copied Save & game display comparison, current profile identity; no real Save fixtures in public repo.
R05: positive/negative/zero, exact locale/missing/ambiguous reference, percent-vs-absolute/precision, color/placeholder escape, custom tooltip, shard/price variants, no game UI parity claim.
R06/07: duplicate dialogue/occurrence mismatch, same key repeated/different order, two-way missing/extra, CDATA multiline/escaped chars, placeholders/color tags, preview not write, stale revision, untrusted XML, LOC2 unsupported remains.
R08: exact identity not list order, repeat from same baseline, min/max, negative/decimal/unknown/overflow/rounding, preview/no-op/stale, all-or-nothing through existing Workspace authority, no engine HP calculation.
No tests run. Existing tests/gates not upgraded. File-level license and transitive audit, precise approved AC mapping, owner coordination, actual isolated tests required before product changes. User selection scope is reuse analysis, not mass source import. No new official ID/service/route/REQ/AC/TV. [LIB-DD1-OSS-001](https://app.notion.com/p/431c68f5db4c81b98211cf8ddc44907f), [CR-V2-RES-001](https://app.notion.com/p/42ec68f5db4c81fd8f4ad90fe4165673), [SDD-V2-MC-001](https://app.notion.com/p/42dc68f5db4c81c18e6cd91993b40f3e), [PLAN06-09](https://app.notion.com/p/42dc68f5db4c81e4b008f6ab8e5740d7) 재조회. V2/V3 전체 Tasks NO-GO 유지. 우선 다음: R01 차이 회귀 후보를 기존 V1 parser 담당에 인계하고 A06에 R03/04를 기존 기술 검증 참고로 제공. 나머지는 해당 승인 버전의 Plan에서 추적 후 수행. 기존 배포 결정·RIGHTS OPEN·원본/Save RO·무료 소스 및 예제 권리 정책 유지.