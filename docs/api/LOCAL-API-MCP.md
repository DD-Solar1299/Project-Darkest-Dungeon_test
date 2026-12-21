# 로컬 API와 MCP 연결 (SDD-API-001)

## 켜기
API는 기본으로 꺼져 있다. 앱을 `--api` 옵션으로 실행할 때만 같은 사용자 계정 전용 로컬 서버가 열린다.

```
python -m dd_viewer --api
```

## MCP 클라이언트에 연결
MCP 연결 프로그램은 별도 프로그램(`dd1-mcp`)이다. 게임 데이터나 권한을 갖지 않고, 실행 중인 앱에 요청만 전달한다. 앱이 꺼져 있으면 도구 오류로 "start it with --api"라고 알려 준다.

MCP 클라이언트 설정 예(stdio):

```json
{
  "mcpServers": {
    "dd1-viewer": { "command": "dd1-mcp" }
  }
}
```

`dd1-mcp`가 PATH에 없으면 `"command": "<가상환경>/Scripts/python.exe", "args": ["-m", "dd_viewer.api.mcp_adapter"]`를 쓴다.

## 도구 (모두 읽기 전용)
| MCP 도구 | API 메서드 |
|---|---|
| dd1.system.status | system.status |
| dd1.source.list | source.list |
| dd1.data.search | data.search |
| dd1.data.list | data.list |
| dd1.data.get | data.get |
| dd1.hero.get / build / codex / skins | hero.get / hero.build / hero.codex / hero.skins |

검색 결과 항목의 `record_ref`와 페이지의 `index_revision`을 그대로 넘겨 상세를 조회한다. 파일 경로와 원본 파일 내용은 내보내지 않는다.

## 프로토콜
- 앱 API: JSON-RPC 2.0, UTF-8 JSON 한 줄 = 메시지 하나, Qt QLocalServer(Windows 명명 파이프, macOS·Linux Unix 소켓).
- MCP: 2025-11-25(initialize 방식). 2026-07-28 무상태 방식(server/discover)은 아직 지원하지 않으며, 그 판의 클라이언트는 stdio에서 이전 판으로 되돌아가 연결한다.
