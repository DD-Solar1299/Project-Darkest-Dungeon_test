# Release 글 초안: DD Viewer {version} 알파

DD-Viewer의 Release에 올릴 글입니다. 태그는 `v{version}`, 제목은 `DD Viewer {version} 알파 (Alpha)`. DD-Viewer의 GitHub Actions "DD Viewer release draft"를 실행하면 `{version}` 자리에 `pyproject.toml`의 번호가 들어가고, 실행 파일 4개와 SHA-256을 채운 초안 Release가 만들어집니다. 공개는 사람이 초안을 읽고 "Publish release"를 누를 때 됩니다.

---

DD Viewer의 첫 공개 알파입니다. 아직 완성 전의 시험판입니다. 다키스트 던전 1의 게임과 모드 자료를 한곳에서 보고, 번역하고, 모드를 만들고 관리하는 무료 프로그램입니다. 원본 게임, 모드, 세이브는 읽기만 합니다.

**할 수 있는 일**

- 영웅, 몬스터, 던전, 골동품, 마을, 도감을 이름으로 찾고 원본과 모드 비교하기
- 모드의 순서, 충돌, 빠진 파일을 게임을 켜기 전에 확인하기
- 번역, 그림, 소리, 수치를 사본에서 고쳐 모드로 내보내고 여러 모드를 하나로 합치기
- 다키스트 던전 1용 모드를 검은 성물용으로 고친 사본 만들기
- 영웅과 도감 자료를 PowerPoint, Excel, Word 문서로 만들기

화면은 13개 언어로 볼 수 있습니다. 한국어와 영어가 아닌 언어는 원어민이 확인하지 않았습니다.

**받는 파일**

| 파일 | 상태 |
|---|---|
| `DD-Viewer-{version}-windows-x64.zip` | Windows 64비트 |
| `DD-Viewer-Linux-x86_64.tar.gz` | 시험 중. 실제 게임으로 확인하지 못함 |
| `DD-Viewer-macOS-arm64.zip`, `DD-Viewer-macOS-x86_64.zip` | 미검증. 처음 켤 때 시스템 설정에서 "그래도 열기"가 필요함 |

Windows에서는 압축을 풀고 `DD Viewer.exe`를 실행하세요. 코드 서명이 없어 "Windows의 PC 보호"가 나올 수 있습니다. 추가 정보 > 실행을 누르면 켜집니다.

**쓰기 전에**

- 만든 모드가 실제 게임에서 제대로 움직이는지는 아직 확인하는 중입니다. 세이브를 백업하고 새 저장 칸에서 먼저 시험하세요. 미검증 기능은 프로그램의 도움말 > 사용 설명서 끝에 있습니다.
- 게임 파일이나 다른 사람의 모드가 들어 있는 결과는 허락 없이 나누지 마세요.
- 오류는 이 저장소의 Issues에 알려 주세요.

비공식 팬 제작 프로그램이며 Red Hook Studios의 제품이 아닙니다.

---

**English**

First public alpha (an unfinished test version) of DD Viewer, a free desktop tool for Darkest Dungeon 1. Browse game and mod data in one place, check mod order and conflicts before starting the game, edit text, images, sounds and values in copies, export the result as a mod, and merge several mods into one. Original game, mod and save files are only read. The screens are available in 13 languages; those other than Korean and English have not been checked by native speakers.

On Windows, extract the ZIP and run `DD Viewer.exe`. The program is not signed yet, so Windows may show a warning (More info > Run anyway). The Linux build is experimental and the macOS builds are unverified; neither has been tried with the real game.

Mods made with this program are still being tested in the game. Back up your saves and try results in a new save slot. Features not yet checked are listed at the end of the in-app guide. Please do not share results that contain game files or other people's mods without permission. Report problems in Issues.

Unofficial fan-made tool, not a Red Hook Studios product.

**SHA-256**

```
(올릴 때 채움)
```
