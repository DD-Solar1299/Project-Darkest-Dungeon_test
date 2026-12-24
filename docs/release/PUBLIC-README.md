# DD Viewer

다키스트 던전 1의 게임과 모드 자료를 보고, 번역하고, 모드를 만들고 관리하는 무료 프로그램입니다. 원본 게임, 모드, 세이브는 읽기만 합니다.

DD Viewer is a free desktop tool for Darkest Dungeon 1: browse game and mod data, translate it, and build and manage mods. Original game, mod and save files are only read. [English below](#english).

> 시험 중인 **알파** 버전입니다. 게임에서 아직 확인하지 못한 기능은 [사용 설명서](src/dd_viewer/modules/help_text/guide.ko.md)의 "게임 안 미검증"에 있습니다.

## 받아서 실행하기

[Releases](https://github.com/DD-Solar1299/DD-Viewer/releases)에서 받습니다. Python은 필요 없습니다.

- **Windows**: ZIP의 압축을 풀고 `DD Viewer` 폴더의 `DD Viewer.exe`를 실행합니다. "Windows의 PC 보호"가 나오면 받은 곳이 맞는지 확인한 뒤 추가 정보 > 실행을 누릅니다. 아직 코드 서명이 없어서 나오는 창입니다.
- **리눅스, macOS**: 시험 중입니다. 실제 게임으로 확인하지 못했습니다.

## 문서

| 찾는 것 | 문서 |
|---|---|
| 쓰는 방법 | [사용 설명서](src/dd_viewer/modules/help_text/guide.ko.md) |
| 바뀐 내용 | [버전 기록](src/dd_viewer/modules/help_text/changes.ko.md) |
| 외부 AI와 프로그램 연결 | [로컬 API와 MCP](docs/api/LOCAL-API-MCP.md) |

오류는 [오류 신고](https://github.com/DD-Solar1299/DD-Viewer/issues/new?template=bug_report.yml)로 알려 주세요. 게임이나 모드의 원본 파일은 올리지 마세요.

## English

This is an **alpha**. Features not yet checked in the game are listed in the [guide](src/dd_viewer/modules/help_text/guide.en.md) under "Not tested in the game yet".

Download from [Releases](https://github.com/DD-Solar1299/DD-Viewer/releases). On Windows, extract the ZIP and run `DD Viewer.exe` in the `DD Viewer` folder. Windows may warn you because the program is not signed yet. Linux and macOS packages are experimental and have not been tried with the real game.

See also the [version history](src/dd_viewer/modules/help_text/changes.en.md). Report problems in [Issues](https://github.com/DD-Solar1299/DD-Viewer/issues/new?template=bug_report.yml), without attaching game or mod files.

## 소스에서 실행하기 / Run from source

Windows x64, Python 3.14

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-windows.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m dd_viewer
```

## 라이선스 / License

프로그램 코드는 [MIT](LICENSE), 외부 구성 요소는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)를 따릅니다. 비공식 팬 제작 도구이며 Red Hook Studios의 제품이 아닙니다. 게임 파일은 들어 있지 않습니다.

Code is under the [MIT License](LICENSE); bundled components follow [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Unofficial fan-made tool, not a Red Hook Studios product. No game files are included.
