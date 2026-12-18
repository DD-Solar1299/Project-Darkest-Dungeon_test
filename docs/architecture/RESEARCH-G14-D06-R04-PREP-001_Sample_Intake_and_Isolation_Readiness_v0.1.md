# R01·R02 잔여 해소 및 R04 격리 시험 준비

## 1. 작업 범위와 현재 판정

RESEARCH-G14-D06-R04-PREP-001 / v0.1 / 2026-12-07 KST. R01·R02 잔여 해결 및 R04 진입 준비. R03 연구 실행기 MOCK_PASS 29/29 사례, 93/93 단계, 추가19/19의 기존 증거를 사용한다. 공개 공식 자산 메타 재검수, 표본 취득 조건, 로컬 환경 확인 절차, 격리 시험 계획 및 진입 체크리스트 작성 완료. 실제 후보 바이너리 취득·정적 파일 검사·사용자 환경/VM 구축·실행은 미완료. R01 PARTIAL, R02 PARTIAL_STATIC, R04 BLOCKED_INPUT_AND_APPROVAL. G14/D06 OPEN_PLAN_VERIFY 및 RIGHTS/역사 예외 유지. 이번 요청은 준비 범위로 해석하며 실제 취득·설치·실행·외부 연결·원본 수정은 별도 승인. 기존 V1~V6 기준선·REQ/AC/TV·Master·제품 코드 불변. V1 우선 및 A02~A06 독립.

근거: [R00 고정 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/bbea16bcbc8efc9722e38221ffddcd6fe8c94564/docs/architecture/RESEARCH-G14-D06-001_Integrated_Technical_Research_Plan_v0.1.md) · [R01 고정 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/30baee41686e52e308d2fcb0bea7071df1999c6c/docs/architecture/RESEARCH-G14-D06-R01-001_Candidate_Version_License_Build_Samples_v0.1.md) · [R02 고정 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/930b57902c1817772ada8c561ed923f4a051fecb/docs/architecture/RESEARCH-G14-D06-R02-001_Static_Engine_Event_Observation_Analysis_v0.1.md) · [R03 고정 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/d47af3904839cd9ca3d0156c14d4f0ec7ba7d1c0/docs/architecture/RESEARCH-G14-D06-R03-RUN-001_Mock_Bridge_Test_Results_v0.2.json) · [V5 고정 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a7f92fff58cab4aa1d06dd2661123f4dc49c6f9b/docs/architecture/INV-V5-FINAL_Requirements_Baseline_v1.0.json) · [V6 고정 원문](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8c9d96841c8d473ee3717d68a3e1c4d885fa2571/docs/architecture/INV-V6-FINAL_Requirements_Baseline_v1.0.json).

## 2. 실제 표본 등록 및 확보 조건

| 표본 | 대상 | 확인된 배포 근거 | 상태 | 다음 조건 |
| --- | --- | --- | --- | --- |
| S01 | DDX | 공식 Workshop item ID·revision·작성자 권리·배포본/소스 대응 미확인 | BLOCKED_RIGHTS_AND_INPUT | 공식 게시물/작성자 허용 범위 먼저; 미러 다운로드 제외 |
| S02 | Loader 0.26fix3 | asset 837428216; 3374382 bytes; 2026-12-05T16:45:26Z | METADATA_MATCH / NOT_ACQUIRED | 공식 자산의 로컬 hash 비교; 설치 없이 정적 검사 |
| S03 | Blindest v1.2.2 ZIP | asset 729446679; 1833904 bytes; 2026-11-09T23:57:39Z | METADATA_MATCH / NOT_ACQUIRED | 우선 정적 패키지 후보; 압축 목록/경로/구성별 권리 확인 |
| S04 | Blindest v1.2.2 installer | asset 729446657; 218624 bytes; 2026-11-09T23:57:38Z | METADATA_MATCH / NOT_ACQUIRED | 비교용, ZIP 우선; 설치 실행 금지 |
| S05 | BeaconDLL 과거 표본 | R01 tag 0.1 / release 0.12, 현재 재조회 생략 | DEFERRED | 현행 DDCore/DDX 호환성 근거 아님 |
| S06 | DDCore 개발 main | 고정 소스 b0e186403feb958312b5ba68ea70385a7afb4e3b, 배포 대응 미확인 | BLOCKED_PACKAGE | 독립 정식 배포/권리·빌드 증거 필요; 0.26fix3에 포함됐다고 가정 금지 |

공식 GitHub REST 릴리스 재조회: [Loader 0.26](https://api.github.com/repos/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/releases/tags/0.26) release ID 462550382, [Blindest v1.2.2](https://api.github.com/repos/Vicorin/Blindest-Dungeon/releases/tags/v1.2.2) release ID 439783945. S02~S04 자산 ID/크기/갱신 시각 및 SHA-256이 R01 값과 일치(자산 ID는 이번 추가). S02 a59b8aab87ea3b0aaa511f32b8b72e88f66478dfe2c8beb0924361145a3e4ca0; S03 aa37b803f4708eddf2f5d205774baaed389a1cb029710a11bfecae7d90b15a1a; S04 656385ff617c0b26e4a81063e173394f406ed5529e389e45395e3e9e53f83f70. 배포처 digest이며 실제 파일 해시 측정 아님. 현재 취득 0건, 실제 PE 검사 0건. 동일 tag에서 파일 교체 가능: 취득 직전 자산 ID/updated_at/digest를 다시 확인하고 불일치 시 차단.

DDX 공개 [고정 README](https://github.com/coderdifference/ddx/blob/6417ea9c36d8e48ebe0a70b3e42236aa656d81a3/README.md) 재확인. [Workshop 설명 미러](https://catalogue.smods.ru/archives/530545) 검색 결과에 /dev/null, revision 4, 2026-11-16 갱신 및 Steam 실행 필요 주장 확인; 원문 직접 열기 실패, 공식 Workshop item ID 및 패키지-소스 대응 미확보. 작성자 직접 배포 및 권리 확인 전 S01 BLOCKED. Steam 활성 연결 요구와 오프라인 격리 원칙이 양립하지 않으면 해당 시험을 보류(인증 우회 금지). 후보 순서 제안: S03 ZIP 정적 인벤토리 먼저(관측 보조 후보), S02 설치 파일 정적 분석 다음, S01/S06 권리·배포 대응 병행. 연구 우선순위 DDX/DDCore는 유지하되 취득 가능성 우선순위와 구분.

## 3. R01-C — 사용자 PC 읽기 전용 메타 수집

프로젝트 첨부 DD_FolderTree.txt의 마지막 4줄(3597~3600)에 _windows/win64 폴더가 있으나 실제 현재 exe 이름·버전·해시는 확인되지 않음. 기존 폴더트리는 참고 경로만 사용. 사용자 PC/게임 설치본 직접 접근 없음. Windows 예시만 제공하며 다른 플랫폼은 플랫폼별 추가 설계. 아래 PowerShell은 파일/폴더 메타·SHA-256을 읽고 화면에 표시하는 예시, 실행/복사/설치/쓰기/다운로드/송신 없음. 게임 및 Steam 경로는 로컬에서 직접 입력하고 공유하지 않는다. 현재 Windows 환경에서 스크립트 자체 실행 검증은 하지 못했다. Microsoft [Get-FileHash](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/get-filehash?view=powershell-7.6) 및 [Get-AuthenticodeSignature](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/get-authenticodesignature?view=powershell-7.6) 참조. 서명 검사는 별도 오프라인 정적 검토 항목으로 남김(신뢰 체인/폐기 조회 통신 가능성, unsigned가 안전/악성 증거 아님). 실행 파일명은 표시 목록에서 실제 게임 exe를 사용; 다른 exe를 선택하면 재확인.

```powershell
# Windows PowerShell: paths are chosen locally; reads only, prints metadata.
# Do not paste a full appmanifest or any actual Save.
$game = Read-Host 'Game root (local only)'
$folder = Join-Path $game '_windows\win64'
Get-ChildItem -LiteralPath $folder -File -Filter '*.exe' |
    Select-Object Name, Length
$exeName = Read-Host 'Choose the game executable filename shown above'
if ([IO.Path]::GetFileName($exeName) -ne $exeName) { throw 'Filename only' }
$exe = Join-Path $folder $exeName
$f = Get-Item -LiteralPath $exe -ErrorAction Stop
if ($f.PSIsContainer -or $f.Extension -ne '.exe' -or
    ($f.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Expected a regular EXE'
}
[pscustomobject]@{
    OS = [Environment]::OSVersion.VersionString
    OS64Bit = [Environment]::Is64BitOperatingSystem
    FileName = $f.Name
    Bytes = $f.Length
    SHA256 = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash
    FileVersion = $f.VersionInfo.FileVersion
    ProductVersion = $f.VersionInfo.ProductVersion
} | Format-List
# Optional: enter only a locally selected appmanifest_262060.acf.
$acf = Read-Host 'Steam appmanifest_262060.acf path (blank to skip)'
if ($acf -and [IO.Path]::GetFileName($acf) -eq 'appmanifest_262060.acf') {
    $m = [regex]::Matches((Get-Content -LiteralPath $acf -Raw),
        '(?im)^\s*"buildid"\s*"([0-9]+)"\s*$')
    if ($m.Count -eq 1) { 'SteamBuildID: ' + $m[0].Groups[1].Value }
    else { 'SteamBuildID: UNKNOWN' }
}
```

게임 표시 버전 또는 svn_revision.txt의 확인된 버전 값만 수동 입력; appmanifest의 BuildID와 별개. 전체 manifest/계정/SteamID/실제 Save/실행 파일 자체/개인 경로·토큰 불필요. 테스트용 파일과 원본 구분. DLC 설치/활성, 모드 ID와 순서, revision은 실제 시험 대상 프로필 기준으로 제출; 첫 시험은 모드 없는 새 테스트 캠페인 기준 권장. 공식 28385 또는 Steam 27064903을 사용자 실측값으로 대신하지 않음.

| 필드 | 제출 값 |
| --- | --- |
| 유통처 | UNKNOWN (Steam/GOG/Epic 등) |
| OS / architecture | UNKNOWN |
| 게임 표시 버전 / svn_revision | UNKNOWN |
| Steam BuildID / branch(해당시) | UNKNOWN |
| 게임 EXE 파일명 / bytes / SHA-256 / version | UNKNOWN |
| 설치·활성 DLC | UNKNOWN |
| 시험 대상 모드 ID·순서·revision | UNKNOWN |
| 격리 VM/별도 테스트 환경 가능 여부 | UNKNOWN |
| 후보별 취득·보관·정적 검사 허용 범위 | 별도 승인 필요 |
| 실제 실행 허용 범위 | 별도 승인 필요 |

## 4. R02 바이너리 정적 분석 및 증거 등록

| 점검 ID | 검사 항목 | 수용 조건 |
| --- | --- | --- |
| B01 | 자산 식별·무결성 | 공식 URL/ID/tag/commit/revision/크기/갱신 시각/실측 SHA-256 일치; 불일치 보류 |
| B02 | 패키지 목록 | 경로 탈출·절대 경로·링크·중복·과도한 압축 크기 등 확인; 자동 실행/추출 금지. 승인된 격리 경로에서만 목록 검사 |
| B03 | PE 정적 메타 | machine/bitness·파일 유형·정적 import/export·서명 상태·버전 기록; 실행/로드 없이 확인 |
| B04 | 의존성 및 권리 | 포함 DLL/라이브러리별 버전·라이선스·출처·해시, 배포본/소스 대응 확인 |
| B05 | 활성화 및 부작용 | 자동 로딩/기본 활성화·설정/로그/저장·네트워크/업데이트·입력 변경 범위를 문서/정적 근거로 구분 |
| B06 | 지원 build·관측 범위 | 실제 사용자 build와 지원 근거, 불일치/미확인 차단, 관측 전용 가능성 증거 및 남은 불확실성 |
| B07 | 보안 검토 | 보안 제품 정상 유지, 악성/의심 경고 시 차단 및 검토, 예외/비활성화 금지. 정적 검사는 안전 보증 아님 |

모든 B01~B07 실제 바이너리 수행 NOT_RUN. 증거 기록: sample_id, official_source, asset_id, tag/revision/commit, acquired_at, observed_bytes/sha256, expected_digest, verification_status, file_manifest, arch/signature, dependency_and_license, automatic_activation, network/write/behavior_claim, verified_scope, unresolved_risk, approval_ref. 실제 바이너리 및 원본 게임/Save를 Notion/GitHub에 올리지 않고 승인된 로컬 보관 및 민감정보 제거 메타만 등록.

## 5. R04 격리 환경 설계

추천은 별도 Windows VM(권한 있는 게임 설치·오프라인 실행 가능 조건 확인), 초기 깨끗한 스냅샷 및 후보별 독립 복제본. 원본 4종/실제 Save/Steam userdata·Cloud 동기화·계정 토큰·호스트 쓰기 공유·클립보드 및 장치 공유 접근 금지. 테스트용 설치본·새 가상 캠페인만 사용. 가상 네트워크 차단, 보안 기능 정상 유지. 호스트 원본 직접 변경이나 보안 정책 완화·인증 우회 없음. VM에서 실제 DD1 정상 실행/그래픽/라이선스 가능 여부는 UNKNOWN. Windows Sandbox는 [Microsoft 설정 문서](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file) 및 [예시](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-sample-configuration) 근거로 네트워크 비활성·호스트 폴더 read-only 설정 가능한 일회성 정적 검사 후보; 실제 게임 반복/스냅샷·DRM/그래픽 지원을 확인하지 않았으므로 R04 주 환경으로 확정하지 않음. 원본 게임 디렉터리 자체를 공유하지 않고 권리 확인된 격리 표본만 사용. VM 구성/파일 전달/네트워크 차단 실제 검증 전 실행 금지. 후보별 동시 설치 금지.

| 환경 구역 | 역할 | 보호 기준 |
| --- | --- | --- |
| Original host | 실제 게임·원본·실제 Save | 접근·쓰기 금지, 전후 보호 해시 목록은 로컬에서만 관리 |
| Quarantine intake | 승인된 후보 표본 | 실행 금지, 정적 목록·해시·권리 검사 전용 |
| VM baseline | 깨끗한 권리 확인 게임 테스트본 | 외부 통신 없음, 신규 테스트 캠페인, 스냅샷 |
| VM candidate A/B | 후보별 독립 시험 | 한 후보만, 관측 범위 승인, 의도하지 않은 동작/쓰기/통신 즉시 중단 |
| Evidence | 독립 기준 사건/관측 로그·결과 | 비밀·실제 Save·원본 바이너리 제거, 승인된 메타만 보관 |

## 6. R04 시험 계약 후보 (기존 L01/L02 하위 준비, 실제 NOT_RUN)

| 시험 | 절차 범위 | 수용 기준 | 기존 TV |
| --- | --- | --- | --- |
| R04-PRE | 승인 전 격리/권리/해시/보안/지원/복구 검사 | P01~P07 모두 해당 후보에서 만족. 실패·미확인 시 실행 금지 | V5-TV-02/03/04/06; V6-TV-03/04 |
| L01-baseline | 무확장 깨끗한 테스트본에서 독립 기준 사건 1종(우선 전투 시작) 확인 | 기준 로그/시각/개체·세션/실행 build 고정, 관측 후보와 분리 | V5-TV-05; V6-TV-05 |
| L01-candidate | 승인된 후보 하나로 동일 기준 사건의 관측 비교 | 독립 기준과 관측 결과 1:1 대조, 누락/중복/불명 명시; 반복 3회 제안, 실제 지원은 시험된 조합/사건만 | V5-TV-05; V6-TV-05 |
| L02-guard | 미확인 build 또는 승인 부재의 실행 요청 거부 검토 | 위험한 불일치 바이너리를 실행해 시험하지 않음; 거부 증거 및 상태 표시 | V5-TV-03/04/06; V6-TV-03/04 |
| L02-recovery | 승인된 시험 후 격리 환경 비활성화 및 초기 스냅샷 복구 | 추가 적용 없음, 복구·재시작 확인 또는 명시 실패/차단, 원본/실제 Save 불변 근거 | V5-TV-03/06; V6-TV-03 |

3회는 최소 연구 반복 제안이지 승인된 통계 기준/성능 SLA 아님. 전투 시작 관측이 입증되어도 피해·처치·아이템·모드 호환성 전체로 일반화 금지. 실제 엔진 변경/게임 명령/외부 송신/장치·보상 실행은 R04 범위 제외. 실행 후보가 자동 기능을 안전하게 격리하지 못하면 해당 후보 제외/보류, 사용자 동의만으로 미확인 위험 제거하지 않음. 중단 조건: 예상 밖 게임 변경·외부 통신 시도·보안 경고·오류/비호환·불명 처리·원본 접근/해시 변경·격리 해제·로그 비밀/복구 실패. 중단 후 실제 종료 확인, 격리본 복구, 원본 검증, 원인/증거 등록; 복구 확인 전 재시도 금지. 실제 실행과 R05 송수신은 독립 승인.

## 7. R04 진입 게이트 및 잔여 작업

| Gate | 작업 | 필수 증거 | 상태 | 기존 참조 |
| --- | --- | --- | --- | --- |
| P01 | 환경 식별 | 게임 유통처/버전·Steam BuildID(해당시)·OS/arch·실행 파일 이름/크기/SHA-256·DLC/모드 순서/revision | BLOCKED_INPUT | R01-C; K01 |
| P02 | 후보별 출처/권리 | 공식 자산 ID/revision/commit 및 소스·구성 요소 권리/취득/시험 승인 | PARTIAL / BLOCKED_RIGHTS | R01-D/E; K02/K07 |
| P03 | 실제 표본 무결성 | 실제 로컬 크기·SHA-256·파일 목록·서명 상태 및 배포처 기록 비교 | NOT_RUN | R01-D; K01/K03 |
| P04 | 패키지 정적 분석 | 실제 PE architecture/imports/exports, 구성/자동 활성화, 의존성·통신·쓰기·업데이트, 라이선스와 지원 빌드 확인 | NOT_RUN | R02 K01–K05/K07 |
| P05 | 격리 환경 준비 | 별도 승인 VM/복사본·깨끗한 테스트 캠페인·원본/실제 Save 접근 불가·네트워크 차단·보안 유지 | DESIGNED_NOT_PROVISIONED | K02/K03/K05/K07 |
| P06 | 기준 및 복구 | 무확장 기준 실행, 보호 hash, 독립 기준 사건, 격리 스냅샷·중단/복구 확인 방법 | DESIGNED_NOT_RUN | L01/L02; K06/K07 |
| P07 | 범위·실행 승인 | 후보 1개·특정 build·관측 사건 1개·세션·기간·실제 데이터 제외·로그 공개 범위·중단 책임 서면 확인 | BLOCKED_APPROVAL | R01-F; R04 |
| P08 | 모의 회귀 증거 | R03 29/29·93/93·추가19/19, 저장본 재실행 동일 | MOCK_PASS_ONLY | K06 일부 설계, 실제 관측 증거 아님 |

P08은 기존 모의 검증 범위에 한해 완료, P01~P07은 미충족. R04 PREP_DOCUMENTED / BLOCKED_INPUT_AND_APPROVAL. R01 A/B 문헌·메타 갱신 완료, C/D/E/F 및 R02 K01~K07 실제 검증 유지. 다음은 사용자 설치 환경 메타 제공 및 실제 후보별 취득·보관/정적 분석 승인. 이후 S03/S02 등 승인된 자산의 실측/정적 검수; DDX·DDCore 공식 표본/권리 별도. 실제 시험 전 후보별 진입 확인 및 별도 실행 승인. G14/D06/RIGHTS와 기존 역사/7 기술 위험 OPEN, 실제 TV NOT_RUN.
