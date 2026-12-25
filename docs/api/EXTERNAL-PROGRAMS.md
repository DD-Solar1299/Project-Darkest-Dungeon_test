# 외부 프로그램(외부 애드온) 만들기

DD Viewer에 없는 새 기능은 따로 만든 프로그램으로 더한다. 그 프로그램은 로컬 API로 DD Viewer가 읽은 자료를 받아 쓰고, 사용자는 홈의 버튼으로 켠다. 어떤 언어로 만들어도 된다.

## 무엇을 쓸까

| 하고 싶은 것 | 방법 |
|---|---|
| 자주 하는 부탁을 AI에게 맡기기 | 내부 애드온의 AI 요청문(HOME-EXTENSIONS-20261222.md). 프로그램을 만들 필요 없음 |
| 화면으로 바로 가기, 색·배치 바꾸기 | 내부 애드온 |
| 새로운 계산, 새 화면, 다른 프로그램과 연결 | 이 문서의 외부 프로그램 |

## 연결

1. 사용자가 설정 > CFG-09에서 로컬 API를 켜고 DD Viewer를 다시 실행한다.
2. 접속한다.
   - Windows: 명명된 파이프 `\\.\pipe\dd1-api-<12자>`. 12자는 운영체제 사용자 이름의 UTF-8 SHA-256 앞부분이다.
   - Linux: Unix 소켓 `~/.local/share/DDViewer/api.sock`
   - macOS: Unix 소켓 `~/Library/Application Support/DDViewer/api.sock`
   - Linux·macOS에서 홈 폴더 경로가 너무 길면 다른 위치를 쓴다(`default_server_name`, src/dd_viewer/api/server.py). 예제는 이 경우를 다루지 않는다.
3. JSON-RPC 2.0 메시지를 한 줄에 하나씩 UTF-8로 주고받는다. 첫 메시지는 `session.hello`(`client`에 프로그램 이름, `api_version`에 `"1.0"`).
4. `system.capabilities`로 지금 쓸 수 있는 명령을 확인한다. 명령 설명은 LOCAL-API-MCP.md에 있다.

바로 실행되는 예제: [examples/read_api.py](../../examples/read_api.py) (설치할 것 없음).

```
python examples/read_api.py crusader
```

## 홈에 등록

설정 > CFG-08 > 외부 애드온에서 프로그램 파일을 고른다(Windows는 `.exe`). 누르면 인자 없이 따로 실행되므로, 필요한 것은 프로그램이 API로 물어본다.

## 지킬 것

- API는 읽기와 미리보기만 한다. 모드 저장·내보내기는 사용자가 DD Viewer 화면에서 한다. `ui.open`으로 그 화면을 열어 줄 수 있다(확장 기능 허용 필요).
- DD Viewer는 외부 프로그램을 검사하거나 격리하지 않는다. 외부 프로그램은 사용자 권한으로 실행되므로, 게임·모드·세이브 원본을 고치지 않게 만든다.
- 같은 컴퓨터의 같은 사용자만 접속할 수 있다.
