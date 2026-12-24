# 다른 사람이 만든 구성 요소 안내 (Third-Party Notices)

이 프로그램은 팬이 만든 비공식 도구입니다. Red Hook Studios의 공식 제품이 아니며, 보증이나 후원을 받지 않았습니다. "Darkest Dungeon"과 게임 자료의 권리는 Red Hook Studios에 있습니다. 게임 파일과 다른 사람의 모드는 이 저장소와 배포 묶음에 들어 있지 않습니다.

_This is an unofficial, fan-made tool. It is not a Red Hook Studios product and is not endorsed by Red Hook Studios. Darkest Dungeon and its assets belong to Red Hook Studios._

저장소의 `LICENSE`(MIT)는 이 프로젝트가 직접 쓴 코드에만 적용됩니다. 아래 구성 요소는 각자의 라이선스를 따릅니다. 라이선스 원문은 `licenses` 폴더에 있습니다.

## 실행 파일에 들어가는 것

| 구성 요소 | 라이선스 | 원문 | 소스 |
| --- | --- | --- | --- |
| Python 3.14 | PSF License | `PYTHON-3.14.txt` | <https://www.python.org/downloads/source/> |
| Qt 6.11.3, PySide6 6.11.3, Shiboken6 6.11.3 | LGPL-3.0-only | `LGPL-3.0.txt`, `GPL-3.0.txt` | <https://download.qt.io/official_releases/qt/>, <https://code.qt.io/cgit/pyside/pyside-setup.git/> |
| FFmpeg 7.1 (Qt Multimedia가 영상·소리를 푸는 데 씀, PySide6에 들어 있음) | LGPL-2.1-or-later | `LGPL-2.1.txt` | <https://ffmpeg.org/releases/>, <https://doc.qt.io/qt-6/qtmultimedia-index.html> |
| Pillow 13.0.0과 함께 든 이미지 라이브러리 | MIT-CMU 등 | `PILLOW-13.0.0.txt` | <https://github.com/python-pillow/Pillow> |
| python-docx 1.2.0, openpyxl 3.1.5, python-pptx 1.0.2, et_xmlfile 2.0.0 (문서 내보내기) | MIT | `DOCUMENT-LIBRARIES.txt` | <https://github.com/python-openxml/python-docx>, <https://foss.heptapod.net/openpyxl/openpyxl>, <https://github.com/scanny/python-pptx> |
| lxml 6.2.1 (위 구성 요소가 씀) | BSD-3-Clause, 함께 든 libxml2·libxslt는 MIT, libiconv는 LGPL-2.1 | `DOCUMENT-LIBRARIES.txt`, `LGPL-2.1.txt` | <https://github.com/lxml/lxml>, <https://ftp.gnu.org/gnu/libiconv/> |
| XlsxWriter 3.3.7, typing_extensions 4.16.0 (위 구성 요소가 씀) | BSD-2-Clause, PSF License | `DOCUMENT-LIBRARIES.txt` | <https://github.com/jmcnamara/XlsxWriter>, <https://github.com/python/typing_extensions> |
| PyInstaller 6.22.3 실행기 | GPL-2.0-or-later, 실행기 예외 | `PYINSTALLER.txt` | <https://github.com/pyinstaller/pyinstaller> |

Qt, PySide6, FFmpeg은 수정하지 않았습니다. `_internal` 폴더에 별도 DLL로 들어 있어 같은 버전대의 다른 빌드로 바꿀 수 있고, 이를 위한 역설계를 막지 않습니다.

lxml도 수정하지 않았습니다. `_internal/lxml` 폴더에 별도 파일로 들어 있어 다른 빌드로 바꿀 수 있습니다.

Qt 부품 가운데 GPL로만 쓸 수 있는 것(예: Qt Virtual Keyboard)은 `scripts/build_windows_gui.py`가 묶음에서 뺍니다.

리눅스와 macOS 묶음은 `scripts/build_posix_gui.py`가 만들고, 같은 부품을 빼며 남아 있으면 실패합니다. 부품은 리눅스에서 `_internal` 폴더의 `.so` 파일, macOS에서 `DD Viewer.app/Contents/Frameworks`에 따로 들어 있습니다. 리눅스 묶음에 함께 든 Ubuntu 시스템 라이브러리의 목록과 저작권 글은 `licenses/system-libraries`에 있습니다.

## 소스 코드에 들어 있는 것

| 구성 요소 | 라이선스 | 원문 | 쓰인 곳 |
| --- | --- | --- | --- |
| [robojumper/DarkestDungeonSaveEditor](https://github.com/robojumper/DarkestDungeonSaveEditor)의 필드 종류 표와 형식 설명 | MIT, Copyright (c) 2018 robojumper | `DARKEST-DUNGEON-SAVE-EDITOR-MIT.txt` | `src/dd_viewer/backend/save/dson.py` |
