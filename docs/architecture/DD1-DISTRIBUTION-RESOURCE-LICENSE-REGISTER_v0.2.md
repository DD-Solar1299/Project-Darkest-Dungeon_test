# DD1 배포 정책 확정 및 자원 관리자 라이선스 통합 등록 v0.2

2026-12-09 KST. USER_APPROVED_DISTRIBUTION_DIRECTION / REUSE_REVIEW_PENDING / RIGHTS_OPEN. 사용자 결정: 무료 배포 + 선택적 후원 + 자체 프로그램 코드 보호 + 원본 게임 자산 미포함. 자원 관리자의 프로그램 개발용 오픈소스와 모드 제작용 오픈소스는 별도 종류로 관리하고 동일 라이선스 목록으로 연결. 제작 예제 포함 및 추가 오픈소스 조사·활용. 기존 DEC-DIST-001, CR-V2-RES-001 R003~005, SDD-V2-MC-001, LIB-DD1-OSS-001 원문 재조회.

## 1. 배포 정책
- 전 기능 무료, 선택적 후원, 결제/후원 차등 및 모드 콘텐츠 paywall 없음. 원본 게임/DLC, 타인 모드 및 미허가 자산 배포 제외. 사용자 모드 소유권 존중/수수료·DRM 없음. [Red Hook On Mod Creation](https://www.darkestdungeon.com/contact/) 재조회.
- 자체 코드 보호는 실행 파일 컴파일·난독화·무결성 보호로 해석. 실제 기술/배포 방식 미정. 기존 DEC-DIST-001의 무료 소스 공개 및 의무 대응 소스·빌드 자료 제공 정책은 이번 요청만으로 폐기하지 않음. 비공개 소스로 변경하려면 별도 명시 결정 및 권리 검토 필요. 독립 개발 자료 판매에 대한 기존 결정도 이번에 자동 취소/출시 승인하지 않음; 유료 자료는 기존 정책 및 Red Hook 권리 검수 전 출시 보류. 현행 main LICENSE Unlicense 및 기존 배포 권리 그대로, LICENSE 변경 없음.
- [MIT](https://opensource.org/license/mit) 원문·저작권 및 허가/면책 전문 유지. LGPL의 교체·재연결/해당 디버깅 권리, GPL/AGPL 등 대응 소스 의무와 양립해야 함. 코드 보호는 복사 방지 보장이나 전체 프로젝트 권리 독점 의미 아님. 자체 암호화가 외부 코드·사용자 모드 권리를 제한하지 않아야 함. 법률/권리 최종 감사는 출시 전 별도.
- 독자 작성 설명서/빈 템플릿/합성 데이터·직접 제작 예제는 포함 허용 방향. 실제 배포 예제의 출처·권리·안전·엔진 동작 검토 필요. MIT 예제는 고지 전문 포함, 공식/커뮤니티 원문·Sherin 템플릿·FMOD 문서 이미지·Bank/도구 등의 전체 복제는 권리 확인 전 금지. 기술적 사실/필드명을 바탕으로 독자 설명·예제 작성, 외부 문서 링크 제공. 기존 TQ 합성 예제는 연구 상태로 유지(LOC2 및 엔진 등록 미검증), 실제 배포 준비 완료 아님.

## 2. 자원 관리자 공통 라이선스 목록
CR-V2-RES-001의 V2 이후 기존 6개 기능군과 제작자 가이드 R005 유지. 사용자 요청에 따라 자원 관리자 내부 라이선스 관리 목록(세부 탭/Route/물리 구조는 Plan 정합화 후보)에 프로그램 개발용 및 DD1 모딩용을 유형별 분리해 표시. 모드 생성 제작자 가이드, 모드 내보내기 검증에서 동일 권위 레코드를 참조하고 중복 목록/권위 DB를 생성하지 않는다. 개발팀 배포 의존성 목록과 사용자 Workspace의 자원 권리 관측을 분리; 사용자 입력이 제품 SBOM/검증 결과를 자동 변경하지 않는다. 공개 소스 목록 자체가 런타임 기능 활성화/배포 권한은 아님.

공통 필드 후보: 자원 식별자/종류, 이름·버전/commit·파일 범위, 출처 URL·권리자, SPDX 또는 custom/unknown, 라이선스 원문 참조·hash, 사용 방식(reference-only/selected port/runtime/external/asset/template), 직접·전이 의존성, 수정/재배포/상업 이용 조건, 고지/대응 소스/교체 의무, 배포물 포함 여부, 검증 증거/날짜/상태, 제한/관련 기존 기능. 권리 unknown은 포함 허용 아님. 등록부에서 후보/채택 검토/실제 사용/배포 확인 구분. 기존 RIGHTS OPEN 및 Workspace/Export 차단 유지. 신규 메뉴/서비스/정식 REQ/AC/TV 번호 추가 없음.

기존 프로그램 개발 자원(PLAN-RES-001 고정본 cee946d16e56e29dff9a75a4eaa6000bde602dc7)과 연결:
| 자원 | 상태 | 용도/권리 검토 |
| --- | --- | --- |
| PySide6/Qt Graphics View | 현행 GUI PySide6 6.11.3, 세부 Qt 기능 후보 | LGPL/GPL/상용 조건 및 모듈별 권리·배포 확인 |
| Pillow | 후보 | 이미지 처리, 해당 배포판 라이선스/codec 확인 |
| Qt Multimedia/FFmpeg | 후보 | 지원 미디어 재생, 빌드·옵션·전이 라이선스 확인 |
| fontTools | 후보 | 폰트/글리프 검증, 폰트 자산 권리 별도 |
| SQLite | 후보 | 데이터 저장·검색, 실제 포함 라이브러리 확인 |
| Spine/FMOD | 별도 계약/외부 도구 | 게임 버전·SDK·런타임·Bank 권리, 전문 제작 가이드 |
| DDTools/SkinPacker | reference only | 기존 직접 복사 금지 |
기존 프로그램 개발 자원 모두가 실제 채택 또는 MIT인 것은 아님. 이번 조사에서 이들의 정확 배포 버전·라이선스 원문 전수 검증하지 않음.

## 3. DD1 모딩용 자원 목록 및 추가 탐색
기존 MIT 3종(LICENSE 원문/저작권/blob은 LIB-DD1-OSS-001 v0.1 참조): Darkest Stagecoach (MR29), darkest-editor (MR30), robojumper SaveEditor (MR15) 채택 유지. 기존 라이선스 미확인 darkest-parser, DDMT는 기능 참조·독립 구현; Class Creator custom 권리 조건 미확인; BzhChara GPL-3.0-or-later는 별도 도구/문헌 참고, 직접 결합 보류. 모든 항목 공통 등록부로 연결.

이번 추가 탐색 5개 직접 본문 확인, 3개 LICENSE 원문 확인(MIT), 2개 LICENSE 경로 404. 아래 MR36~40은 참고자료 ID만, 기존 번호 유지.
| ID | 자료 | 권리 및 출처 | 적용/제약 |
| --- | --- | --- | --- |
| MR-36 | [TheRealMorgenfrue/dd-xml-extractor](https://github.com/TheRealMorgenfrue/dd-xml-extractor) | MIT, Copyright 2023 TheRealMorgenfrue, main/LICENSE blob a8c065509743e9c5b542e425a79cb47b7bd68f90 | 선택적 활용 채택. README의 중국어/영어 수동 번역과 XML 생성; 실제 requirements.txt blob 7c62ba83a1f43c4a9259e77bfa2d116b72833f41: tomlkit,pydantic,typing_extensions,colorama,PyQt6-Fluent-Widgets,PyQt6. 기존 PySide6 유지, 해당 UI/의존성 그대로 도입 금지, XML 변환/검증 로직 검토. LOC2 컴파일 지원 증명 아님 |
| MR-37 | [RavelMaurice/DarkestDungeon_Translation_Assistor](https://github.com/RavelMaurice/DarkestDungeon_Translation_Assistor) | MIT, Copyright 2020 JunseoHo, master/LICENSE.md blob 0ddc4008d9e7fdb815f5aba73a80deb26f7b1f35 | 선택적 활용 채택. 저장소 src/lang/GUI 및 EXE 확인, 번역 도구 구조 분석 후보. 상세 지원 언어/동작 미확인, 기존 EXE·이미지 재배포 안 함 |
| MR-38 | [Munvik/DarkestDungeonStatsEditor](https://github.com/Munvik/DarkestDungeonStatsEditor) | MIT, Copyright 2025 Monfikowsky, main/LICENSE blob b426677e906341271b05d6c133d580ff4735d22b | 선택적 활용 채택. C#/.NET8 WPF, 무기/방어구 능력치 및 비율 일괄 조정. README 원본 파일 직접 저장/.original 백업 방식은 기존 RO 정책과 불일치하여 채택 금지. 순수 변환·입력 검증만 기존 Batch/Workspace와 비교, 새 .NET 런타임 금지. 게임 수치 계산 검증 아님 |
| MR-39 | [Qazzquimby/DarkestWorkbench](https://github.com/Qazzquimby/DarkestWorkbench) | 공개 README 본문, LICENSE master 경로 404, 권리 미확인 | 중단된 JSON schema→GUI 편집 시도, 설계 참고만. schema 복사/배포 보류 |
| MR-40 | [eraether/DarkestDungeonParser](https://github.com/eraether/DarkestDungeonParser) | 공개 README 본문, LICENSE master 경로 404, 권리 미확인 | Java .darkest API/일괄 수정 방식 참고. 원본에 직접 변경하는 절차 채택 금지, 코드 복사/배포 보류 |
추가 검색에서 VS Marketplace Darkest Dungeon Modding Support의 MIT 표시 발견했으나 직접 본문/원본 저장소 라이선스 미확보, 별도 후보로만 보존. DLL hook loader/Save write 도구는 현재 범위 밖으로 제외. 추가 3종과 기존 3종은 총6개 MIT 원문 확인·활용 대상이며 도입 완료나 전체 재배포 권리 확보 아님. LICENSE blob은 라이선스 파일 지문, 소스 커밋 아님. 기존 Python/PySide6 및 공통 서비스, 라이선스/전이 의존성 검수 후 필요한 코드만 포팅하거나 독립 구현. 실제 소스 전체/테스트/권리 감사/코드 도입/패키지 설치/외부 EXE 실행 0.

## 4. 인계·실행 순서
DEC-DIST-001 정책 및 CR-V2-RES-001 자원 관리자, SDD-V2-MC-001 제작자 가이드와 LIB-DD1-OSS-001에 연결. V4-2 및 GR/생성 규격 연구에서 공유. 1) 각 MIT 프로젝트 commit·사용 파일/자산·의존성 고정, 2) 기존 구현 및 승인 AC 대비 중복/위험/필요성, 3) 선택적 재사용 검토 및 테스트, 4) 실제 배포 SBOM/THIRD_PARTY_NOTICES/라이선스 원문·재현성/Qt 검수. 정확 원문·권한 확보된 독자 예제 목록을 생성 규격에 연결, 실제 등록·부여·효과 시험 전 실효 기능 확정 금지. 사용자 방향 승인으로 정책/자료 목록만 최신화, 제품 코드/기존 승인 기능/기존 ID 및 게이트 불변. V1 동결, V2/V3 상세 Plan 영향 검토, 전체 Tasks NO-GO 기존 조건 유지. PR54 문서 브랜치, main 미병합.