# V5 G14 — Local Mod Candidates 2026-12-08 v0.1

Notion: https://app.notion.com/p/42ec68f5db4c81cf9021f3b407ac131d

## G14-L02 — 로컬 모드 DLL 후보 및 동일 해시 확인 (2026-12-08 KST)

사용자가 실제 로컬 모드 폴더를 지정하여 읽기 전용 PowerShell 검색 결과를 제공. 이전 두 파일명 검색 결과 없음은 이번 실제 검색 결과로 보완하며 당시 원인/경로 오류를 확정하지 않음. 사용자 제공 목록/해시이며 AI가 바이너리 자체를 확보하거나 재계산하지 않음. 개인 식별자 및 절대 경로 제외. G14-L01의 19행 이력 보존; 이전 19행 목록과 이번 목록의 시점/검색 범위 차이가 있으므로 동일 시점 전체 설치 인벤토리로 합산하지 않음.

| 로컬 모드 상대 경로 | Bytes | FileVersion | SHA-256 | 판단 |
| --- | --- | --- | --- | --- |
| mods/Hero Skin Viewer 1.5/mods/Hero\_Skin\_Viewer\_1\_5/HeroSkinViewer\_28385\_1\_5.dll | 314368 | 미표기 | 0173D4D6C88EBDC2DA058A9080B102B0DFE721893352351760AC62F199559DBA | G14-05 우선 표본 후보. 28385/1.5는 파일명 표기이며 실제 기능·지원 빌드 미검증 |
| mods/\_windows/win64/TownRules.dll | 2178048 | 미표기 | F2754718BCB0F42BC83C15B6A4C4EA054016E0221625992C29BD54E060CB1157 | G14-L01 게임 실행 폴더 동일 이름/크기/hash 일치 |
| mods/\_windows/win64/winmm.dll | 1126400 | 미표기 | CEA1A447640F7A0710B811803DC1DC62BADB29A850E8B713CF59C14FF114B503 | G14-L01 게임 실행 폴더 동일 이름/크기/hash 일치 |

| 추가 구성 파일 (상대 경로) | Bytes | 분석 목적 |
| --- | --- | --- |
| mods/Hero Skin Viewer 1.5/README\_[ko.md](http://ko.md) | 16482 | 기능·지원 빌드·제작자·설치 구조 및 제한 |
| mods/Hero Skin Viewer 1.5/DDModLoader/Upstream\_LICENSE.txt | 1065 | 상위 로더 라이선스 범위 (Viewer 자체 권리와 구분) |
| mods/Hero Skin Viewer 1.5/mods/Hero\_Skin\_Viewer\_1\_5/project.xml | 739 | 모드 식별 및 버전/메타 |
| mods/Hero Skin Viewer 1.5/mods/Hero\_Skin\_Viewer\_1\_5/audio/hero\_skin\_[viewer.town](http://viewer.town).load\_order.json | 1046 | 음향·마을 리소스 로드 계약 후보 |

7개 검색 결과 중 DLL 3개, 추가 파일 4개. 동일 SHA-256은 동일 바이트 내용의 강한 근거, 복사 방향·제작자·실제 로드·안전·호환성 증거 아님. DDModLoader 폴더와 upstream 라이선스 파일명은 연관성 후보이며 라이선스 본문/Viewer 자체 권리 미확보. 공개 검색에서 해당 정확한 Viewer 파일을 식별할 신뢰할 만한 결과 미확보. 다음 README\_[ko.md](http://ko.md), Upstream\_LICENSE.txt, project.xml 우선 제공 및 audio JSON 추가 제공; 실제 파일 트리/구성·정확한 확대 조절 기능을 확인 후 권한 있는 DLL 자체 정적 분석 별도. 사용자 설명의 두 기능과 각 파일의 정확한 대응 미확정.

G14-05: BLOCKED\_INPUT → CANDIDATE\_IDENTIFIED\_METADATA\_ONLY (연구 자료 부분 확보, 실제 기능 표본/원문·권리 확보 차단은 유지). G14-G02 부분 증거 보강, G01\~07 완전 충족 0/7. G14-02/08 및 통합 R01/R02 참고, V5 TV14/15/16 실제 NOT\_RUN, TV17 별도 미확보 유지. G14/D06/D18 OPEN. E01\~39 및 L01 보존, L02 별도 환경 보충 기록. 실제 실행/설치/교체/삭제/배포 없음, 기준선·제품 코드 변경 없음.
