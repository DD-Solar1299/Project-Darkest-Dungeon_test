# 던전 화면 (뷰어·구성·도감·스킨·설정, 2026-12-22)

요구사항: SDD-V2-DUN-001, DUN-LIST-001, DUN-CONFIG-001, DUN-SETTING-001.

| 파일 | 역할 |
|---|---|
| `modules/dungeon.py`, `modules/dungeon.json` | 화면 모듈 등록, 문구(ko/en) |
| `shared/models/dungeon.py` | 화면 다섯 개가 같이 쓰는 읽기 결과, 장소별 묶음 |
| `backend/services/common/dungeon.py` | 읽기 명령 `dungeon.viewer/build/codex/skin/settings/image` |
| `backend/services/modding/dungeon_mod.py` | 모드 만들기 `dungeon.mod.plan`(읽기), `dungeon.mod.write`(승인 후 쓰기) |
| `frontend/app/dungeon_panel.py` | 화면. 주소 `dd1://dungeon.<화면>?id=<던전>&source=<출처>` |

## 읽는 방법

- 색인에 올라온 파일 가운데 `dungeons/<id>/`와 퀘스트 JSON을 필요할 때 읽는다. 지문이 바뀐 파일은 "읽지 못한 부분"에 적는다.
- 던전 id는 **폴더 이름**이다. `cc.warrens.conditional.5.mash.darkest`의 `cc`는 층 이름이다(색인 정규화도 같이 고침, PARSER_VERSION 9).
- 가중치·조건·보상은 적힌 그대로 보인다. 확률은 계산하지 않는다. 가중치 합은 단순한 더하기다.
- 같은 던전이 여러 출처에 있으면 모두 보이고 어느 쪽이 이기는지는 고르지 않는다.

## 모드 만들기

- 새 몬스터 조합: `dungeons/<던전>/<모드>.<던전>.<난이도>.mash.darkest` 새 파일(공식 DLC와 같은 방식).
- 줄 바꾸기·빼기, 소품 추가, JSON 값: 원본 파일 전체 사본에서 그 부분만 바꾼다. 나머지 바이트는 그대로다.
- 등록된 자료에 없는 몬스터·소품을 새로 넣으면 오류이고 모드를 만들지 않는다. 여러 던전이 같이 쓰는 파일은 주의로 알린다.
- 새 던전 이름: `localization/<던전>_dungeon.string_table.xml`과 게임이 읽는 언어별 `.loc2`(영어·한국어)를 같이 만든다. 변환은 공통 쓰기(`hero_template.write`)가 맡는다.
- 그림: PNG이고 원본과 크기가 같아야 한다.
- 출력: 고른 곳 아래 새 폴더 `<모드 id>`. 원본·등록 모드·프로그램·Steam·Save 폴더와 이미 있는 폴더는 거절한다.

## 가정과 미검증

- 가정: 소품 파일(`*.props.darkest`)은 추가형 근거가 없어 같은 경로 덮어쓰기로 만든다.
- 가정: 한 조합은 몬스터 4마리까지(원본 1,418줄 관측). 몬스터 크기까지 더한 칸 수는 검사하지 않는다.
- 미검증: 만든 모드의 실제 게임 동작, 새 던전이 게임에서 열리는지.
- 없음: 지도 파일(`.dm`, 이진)의 방 배치 표시, 배경 애니메이션·효과 재생, 지역 지도 편집.
