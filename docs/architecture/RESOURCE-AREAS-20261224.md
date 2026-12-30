# 자원 관리자 전체 구성 (2026-12-24)

근거: CR-V2-RES-001 R003(6개 기능 영역, 번역 독립 메뉴 삭제), R004(보조 편집 범위).

## 구성
- 탭: 그림 / 텍스트 / 소리·영상 / 게임 UI / 애니메이션·효과 / 북 / 모든 파일(2026-12-30부터, 그림 화면은 RESOURCE-GALLERY-20261230). 분야는 `shared/models/resource_browser.in_area`가 확장자와 폴더로 나눈다.
- 북 하나를 모든 분야가 같이 쓴다(`frontend/app/work_book.py`). 북은 작업공간 저장본이고, 어느 분야에서 고쳐도 같은 저장본에 들어가 한 번에 모드로 내보낸다. 원본은 바뀌지 않는다.
- 주소: `dd1://tools.resource_manager?area=image|text|media|ui|animation[&q=]`, `?copy=<저장본>`.
- 번역 도구 메뉴는 사이드바에서 빠졌다. `tools.translation` 주소, 즐겨찾기, 바로가기는 텍스트 분야로 이어진다(`ScreenModule.moved`).

## 목록 거르기
- 출처, 분류, 자원 종류, 폴더, 확인할 파일만. 주소 `&category=hero|monster|curio|dungeon|hamlet|codex`.
- 분류는 사이드바의 6개 대분류다. 파일이 든 폴더로만 정한다(`shared/models/resource_browser.category_of`). 가정: `props`, `maps`, `campaign/quest`, `panels/icons_map`은 던전, `raid/ai`는 몬스터, `panels/icons_curio_tracker`는 골동품, `fx/town_*`, `fx/estate_*`는 마을, `campaign/provision`, `effects`, `shared/buffs`, `inventory`, `audio`, `video`는 도감. 공용 패널, 폰트, 번역은 어느 분류에도 들지 않아 폴더로 찾는다.

## 텍스트
- 번역: 원문을 보며 바로 고쳐 북에 저장한다. 저장하지 않은 글은 다른 줄로 옮겨도 남는다. 강조 색을 넣고, 색이 적용된 모습을 미리 본다.
- 북에 이미 있는 글은 그 자리에서 고친다. 없는 글은 `localization/<이름>_text.string_table.xml`에 그 글만 넣는다. 내보낼 때 `.loc2`가 만들어진다.
- 같은 키가 여러 번 나오는 글(대사)은 그 키의 글을 모두 함께 넣는다. 한 줄만 바꾸는 방법은 파일에서 확인되지 않는다.
- 값 표시(%s, %d), 색 표시, 줄바꿈이 원문과 다르면 저장 전에 알린다.
- 강조 색: TEXT-COLOURS-20261223.md.
- 폰트: TEXT-FONTS-20261224.md.
- 단어장: TEXT-GLOSSARY-20261224.md.

## 소리·영상
- MEDIA-VIEW-20261224.md.

## 이미지 합성
- IMAGE-COMPOSE-20261224.md.

## 게임 UI
- UI-LAYOUT-20261224.md.

## 애니메이션·효과
- ANIMATION-SETS-20261224.md.

## 아직 없는 것
- 어투집, 번역 메모리, 외부 AI 번역 주고받기, 버전 비교.
- 움직이는 애니메이션 미리보기(Spine 라이선스), 속도·프레임 보기.

## 확인하지 않은 것
- 게임 안 표시, 실제 게임 자료, Windows 화면.
