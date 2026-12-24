# DD Viewer

다키스트 던전 1의 게임과 모드 자료를 보고, 번역하고, 모드를 만들고 관리하는 Windows 프로그램입니다. 원본 게임, 모드, 세이브는 읽기만 합니다.

> 아직 완성 전인 **알파** 버전입니다. 지금 되는 것과 남은 것은 [STATUS.md](STATUS.md)에 있습니다.

## 실행하기

이 저장소를 그대로 내려받으면 소스 코드만 있고 **실행 파일은 없습니다**. 실행 파일은 따로 받습니다.

1. [Windows 실행 파일 목록](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_test/actions/workflows/windows-package.yml?query=is%3Asuccess+event%3Aworkflow_dispatch)에서 맨 위 항목을 엽니다. GitHub 로그인이 필요하고, 만든 지 14일이 지나면 받을 수 없습니다. 정식 버전부터는 [Releases](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_test/releases)에 올립니다.
2. 아래쪽 Artifacts의 `DD-Viewer-Windows`를 받아 압축을 풉니다.
3. `DD Viewer` 폴더의 `DD Viewer.exe`를 실행합니다. Python은 필요 없습니다.

## 문서

| 찾는 것 | 문서 |
|---|---|
| 쓰는 방법 | [사용 설명서](src/dd_viewer/modules/help_text/guide.ko.md) · [User guide](src/dd_viewer/modules/help_text/guide.en.md) (프로그램의 도움말과 같은 글) |
| 바뀐 내용 | [버전 기록](src/dd_viewer/modules/help_text/changes.ko.md) |
| 게임 업데이트, 오류 신고, 새 버전 내기 | [유지보수 안내](docs/release/MAINTENANCE.md) |
| 설치와 서명 방식 | [배포 방식](docs/release/DISTRIBUTION.md) |
| 출시 전에 할 일 | [출시 체크리스트](docs/release/RELEASE-CHECKLIST.md) |
| 외부 AI와 프로그램 연결 | [로컬 API와 MCP](docs/api/LOCAL-API-MCP.md) |

오류는 [오류 신고](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_test/issues/new?template=bug_report.yml)로 알려 주세요.

## 개발하기

Windows x64, Python 3.14.10 기준입니다. 저장소 폴더에서 실행합니다.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-windows.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m dd_viewer
```

- 작업 규칙은 [AGENTS.md](AGENTS.md), 새 화면을 붙이는 방법은 [화면 모듈](docs/architecture/SCREEN-MODULES-20261222.md)에 있습니다.
- 요구사항 정본은 Notion의 [SDD-BASELINE-001](https://app.notion.com/p/42bc68f5db4c81f6a45ce87311708a68)입니다.
- `docs/HANDOFF.md`, `docs/BACKEND_PHASE1.md`와 이름이 `T02`~`T05`로 시작하는 문서는 지난 작업 기록이며 현재 상태가 아닙니다.

## 라이선스

비공식 팬 제작 도구이며 Red Hook Studios의 제품이 아닙니다. 프로그램 코드는 [LICENSE](LICENSE)를, 외부 구성 요소는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)를 따릅니다.
