# 골동품 화면 (목록·뷰어·도감·스킨·설정)

요구사항: SDD-V2-CUR-001, -LIST-001, -VIEWER-001, -CODEX-001, -SKIN-001, -SETTING-001(v1.1).

## 구성

| 파일 | 역할 |
|---|---|
| `modules/curio.py`, `modules/curio.json` | 화면 모듈 등록, 문구 |
| `shared/models/curio.py` | `curio_type_library.csv` 블록 읽기(순수 함수), 화면용 값 |
| `backend/services/common/curio.py` | 읽기 명령 `curio.list/viewer/codex/skin/source` |
| `backend/resources/curio_images.py` | 그림 바이트·atlas 확인(크기 제한, 지문 대조) |
| `backend/services/modding/curio_mod.py` | 설정: `mod.curio.start/plan`(읽기), `mod.curio.write`(승인 쓰기) |
| `frontend/app/curio_panel.py`, `curio_settings.py` | 화면 |

## 지키는 규칙

- 결과 종류의 가중치, 그 안의 가중치, 효과 자체의 확률, 전리품 표 안의 가중치를 섞지 않는다. Loot의 숫자는 뽑는 횟수(`<- # Draws`)라 비율을 내지 않는다.
- 같은 ID의 정의가 여러 출처에 있으면 모두 보여 주고 승자를 고르지 않는다. 전리품 표도 난이도·던전별 정의를 모두 보여 준다.
- 강제 조사 관계는 기벽·질병의 `curio_tag`가 골동품 태그와 같을 때만 보여 준다.
- 스킨은 `props/<구역>/curios/<sprite>/`의 원본 조각 그림이다. Spine 조립·움직임은 지원하지 않는다.
- 설정은 새 폴더나 빈 폴더에만 쓴다. 등록된 게임·모드 폴더, 앱 폴더, Steam·저장 폴더는 거절한다. 원본 파일은 고치지 않는다.

## 가정

- `curios/<이름>_curio_type_library.csv`는 원본 표와 함께 읽히고, 같은 ID는 모드의 정의가 적용된다. 근거는 실행 파일의 파일 이름 규칙과 다른 자료에서 실측한 같은 ID 규칙이다. **골동품으로는 게임에서 확인하지 않았다.**
- `% CHANCE` 칸은 가중치를 고친 묶음에서만 가중치 ÷ 합계로 다시 적는다.
- 전리품 표 자체의 편집은 이 화면에 없다. 같은 표를 쓰는 골동품을 도감에 보여 준다.
- 태그는 표의 두 칸(3·4번째)에 적힌다. 공통 정규화(`catalog_content.py`)의 `tags`는 앞 칸만 읽으므로 이 서비스는 원본 줄에서 다시 읽는다.

## 되돌리기

`modules/curio.py`를 지우면 `curio.list`는 공통 카탈로그 화면으로 돌아가고 나머지 경로는 꺼진다.
