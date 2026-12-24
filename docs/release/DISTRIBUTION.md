# 배포 방식

## 고른 안 (가정, 2026-12-23)

**첫 정식 버전은 압축을 풀어 쓰는 ZIP으로, 서명 없이 GitHub Releases에 냅니다.** 그다음 SignPath의 무료 오픈소스 서명을 신청합니다. 사용자가 바꾸면 고칩니다.

이유: ZIP은 지금 자동으로 만들고 켜 보는 시험까지 됩니다. 관리자 권한과 설치 기록이 필요 없고, 지울 때는 폴더만 지우면 됩니다. SignPath는 이미 공개한 프로그램을 조건으로 하므로 첫 공개가 먼저입니다.

## 설치 방식 비교

| 방식 | 좋은 점 | 걸리는 점 | 결정 |
|---|---|---|---|
| ZIP | 이미 됨. 권한이 필요 없음 | 압축을 풀지 않고 누르는 실수. 시작 메뉴에 없음 | 첫 버전 |
| 설치 프로그램 | 시작 메뉴와 제거 기능 | 만들고 시험해야 함. 서명이 없으면 경고는 같음 | 요청이 많으면 |
| Microsoft Store(MSIX) | 서명 무료, 자동 업데이트 | MSIX로 만드는 시험을 하지 않음. Store 심사 | 나중에 검토 |

## 서명 비교

서명이 없으면 Windows가 처음 실행할 때 "Windows의 PC 보호"를 띄울 수 있습니다. 받는 사람은 추가 정보 > 실행을 눌러야 합니다.

| 방식 | 비용 | 조건 |
|---|---|---|
| 서명 없음 | 0 | SHA-256을 함께 올려 파일이 같은지 확인하게 함 |
| [SignPath Foundation](https://signpath.org/terms) | 0 | 아래 참고 |
| 개인 인증서(OV) | 연 약 150~300달러 | 신원 확인. [Microsoft 안내](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options) |

SignPath 조건과 우리 상태(2026-12-23 확인):

| 조건 | 우리 상태 |
|---|---|
| OSI가 인정한 라이선스, 상업용 이중 라이선스 없음 | MIT로 바뀜. 유료 판매용 라이선스를 따로 두면 맞지 않음 |
| 서명할 모양 그대로 이미 공개됨 | 아직 아님 |
| 공개 저장소에서 자동으로 만듦 | 됨. 저장소를 비공개로 바꾸면 다시 확인 |
| 홈페이지에 서명 정책과 담당자 표시 | 신청할 때 추가 |
| 버전마다 사람이 서명을 승인, 다단계 인증 | 배포자가 할 일 |
| 어느 정도의 평판 | 보장할 수 없음. 심사에서 정해짐 |

## 묶음 안에 있는 것

`DD Viewer.exe`, AI 연결용 `dd1-mcp.exe`, 부품 폴더 `_internal`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `licenses/`, 바깥에 `실행방법.txt`와 `How to start.txt`. 게임이나 모드 파일은 들어 있지 않습니다. 빌드는 GPL 전용 Qt 부품을 빼고, 남아 있으면 실패합니다.

## 리눅스와 macOS (2026-12-24)

GitHub Actions "DD Viewer Linux and macOS packages"(`posix-package.yml`)를 손으로 실행하면 세 묶음이 나옵니다. 비공개 저장소에서는 macOS 시간이 무료 한도를 많이 쓰므로 push마다 돌지 않고, 묶음 만드는 파일이 바뀐 PR에서만 저절로 돕니다. 모든 시험까지 돌리려면 `full_tests`를 켭니다.

| 묶음 | 만드는 곳 | 필요한 것 | 상태 |
|---|---|---|---|
| `DD-Viewer-Linux-x86_64.tar.gz` | Ubuntu 22.04 | glibc 2.35 이상 | 창이 켜지고 dd1-mcp가 연결되는 것까지 자동 확인. 실제 게임 미검증 |
| `DD-Viewer-macOS-arm64.zip`, `-x86_64.zip` | macOS 15 | macOS 13 이상 | 위와 같음. Mac이 없어 사람이 써 보지 못함(미검증) |

- macOS 묶음은 Apple 개발자 서명과 공증이 없어(연 99달러) 처음 켤 때 시스템 설정 > 개인정보 보호 및 보안 > 그래도 열기가 필요합니다.
- 게임 위치: 리눅스는 게임 폴더의 `_linux/darkest.bin.x86_64`, macOS는 `_osx/Darkest.app/Contents/Resources/data`를 알아봅니다. 근거는 [SteamDB의 실행 설정](https://steamdb.info/app/262060/config/)과 [Mac 사용자의 글](https://morrowindnostalgia.bearblog.dev/darkest-dungeon-custom-party-names-mac-osx/)이고, 실제 설치본으로는 확인하지 못했습니다.
- 처음 쓸 때 Steam의 기본 위치에 게임이 있으면 경로 칸에 미리 채워 줍니다. 등록은 사람이 누릅니다.
- DLL 모드는 Windows용 게임(리눅스에서는 Proton)에서만 동작하고, 화면에도 그렇게 나옵니다.
