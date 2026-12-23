# 다른 사람이 만든 구성 요소 안내 (Third-Party Notices)

이 프로그램은 팬이 만든 비공식 도구입니다. Red Hook Studios의 공식 제품이 아니며, 보증이나 후원을 받지 않았습니다. "Darkest Dungeon"과 게임 자료의 권리는 Red Hook Studios에 있습니다. 게임 파일과 다른 사람의 모드는 이 저장소와 배포 묶음에 들어 있지 않습니다.

_This is an unofficial, fan-made tool. It is not a Red Hook Studios product and is not endorsed by Red Hook Studios. Darkest Dungeon and its assets belong to Red Hook Studios._

저장소의 `LICENSE`(Unlicense)는 이 프로젝트가 직접 쓴 코드에만 적용됩니다. 아래 구성 요소는 각자의 라이선스를 따릅니다. 라이선스 원문은 `licenses` 폴더에 있습니다.

## 실행 파일에 들어가는 것

| 구성 요소 | 라이선스 | 원문 | 소스 |
| --- | --- | --- | --- |
| Python 3.14 | PSF License | `PYTHON-3.14.txt` | <https://www.python.org/downloads/source/> |
| Qt 6.11.3, PySide6 6.11.3, Shiboken6 6.11.3 | LGPL-3.0-only | `LGPL-3.0.txt`, `GPL-3.0.txt` | <https://download.qt.io/official_releases/qt/>, <https://code.qt.io/cgit/pyside/pyside-setup.git/> |
| Pillow 13.0.0과 함께 든 이미지 라이브러리 | MIT-CMU 등 | `PILLOW-13.0.0.txt` | <https://github.com/python-pillow/Pillow> |
| PyInstaller 6.22.3 실행기 | GPL-2.0-or-later, 실행기 예외 | `PYINSTALLER.txt` | <https://github.com/pyinstaller/pyinstaller> |

Qt와 PySide6는 수정하지 않았습니다. `_internal` 폴더에 별도 DLL로 들어 있어 같은 버전대의 다른 빌드로 바꿀 수 있고, 이를 위한 역설계를 막지 않습니다.

Qt 부품 가운데 GPL로만 쓸 수 있는 것(예: Qt Virtual Keyboard)은 `scripts/build_windows_gui.py`가 묶음에서 뺍니다.

## 소스 코드에 들어 있는 것

| 구성 요소 | 라이선스 | 원문 | 쓰인 곳 |
| --- | --- | --- | --- |
| [robojumper/DarkestDungeonSaveEditor](https://github.com/robojumper/DarkestDungeonSaveEditor)의 필드 종류 표와 형식 설명 | MIT, Copyright (c) 2018 robojumper | `DARKEST-DUNGEON-SAVE-EDITOR-MIT.txt` | `src/dd_viewer/backend/save/dson.py` |

## 따로 설치했을 때만 쓰는 것

문서 내보내기는 python-docx(MIT), openpyxl(MIT), python-pptx(MIT)가 설치되어 있으면 사용합니다. 지금 실행 파일 묶음에는 넣지 않습니다. 넣게 되면 이 문서와 `licenses` 폴더에 추가해야 합니다.
