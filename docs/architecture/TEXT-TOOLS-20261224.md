# 자원 관리자 > 텍스트: 문제 찾기, 어투·말투, AI 번역

상태: 구현 완료. 합성 시험과 실제 번역표 시험 통과. 게임 안 확인과 모드 전체 폴더 시험은 아직 안 함.

## 하는 일

| 탭 | 하는 일 | 코드 |
|---|---|---|
| 문제 찾기 | 게임에서 파란 글씨가 되는 글을 찾고 고치는 XML을 만들어 북에 넣음 | `texttools/reader.py`, `text_problems_view.py` |
| 어투·말투 | 공통 원칙, 글 종류·상태·인물별 규칙을 언어마다 저장 | `texttools/guide.py`, `text_guide_view.py` |
| AI 번역 | 번역 탭의 글로 요청 글을 만들고, 붙여 넣은 답을 검사해 북에 넣음 | `texttools/exchange.py`, `text_ai_view.py` |
| 번역 | 고른 글이 무엇인지 설명과 어투를 보여 줌. 출처 "지금 북의 글" 추가 | `localization/key_info.py`, `text_translation_view.py` |

`texttools/desk.py`의 `TextDesk`가 화면이 쓰는 유일한 입구다. 읽기는 `MODULE_READ`의 `texttools.scan`, `texttools.make`이고, 저장은 북의 확인·되돌리기를 그대로 쓴다. 프로그램은 AI에 아무것도 보내지 않는다. 단어장은 `GlossaryService.terms`를 받아 쓴다.

## 문제 다섯 가지

| 코드 | 뜻 | 만드는 것 |
|---|---|---|
| LOC2_ONLY | .loc2만 있음 | .loc2를 XML로 되돌림 |
| BROKEN_XML | XML을 읽지 못함 | 읽을 수 있는 글을 살려 다시 씀 |
| NOT_BUILT | XML에는 있고 .loc2에는 없음 | 그 XML을 북에 넣음(내보낼 때 .loc2 생성) |
| MISSING | 번역 언어에 없음 | 원문을 넣은 줄 |
| NO_TEXT | 데이터에는 있고 이름이 없음 | ID로 만든 임시 이름 줄 |

## .loc2 되돌리기

.loc2에는 글 ID가 없고 32비트 해시만 있다. 모드와 게임의 XML, 데이터 파일의 낱말로 ID를 찾고, 못 찾으면 **같은 해시를 갖는** `unknown_text_XXXXXXX`를 만든다. 그래서 다시 만든 .loc2에서도 글은 원래 자리에 나온다. 강조 색 이름도 같다(`unknown_colour_`).

## 가정과 한계

- 게임은 .loc2만 읽고, 그 언어에 ID가 없으면 파란 ID를 보여 준다고 본다.
- 기본 게임을 등록하지 않으면 게임에 이미 있는 글도 없다고 나온다. 화면에 알린다.
- NO_TEXT는 몬스터, 장신구, 기벽, 질병, 골동품, 영웅의 이름만 본다.
- 깨진 XML의 주석은 남지 않는다.
- 본편 글 ID의 약 14%는 종류를 설명하지 못하고 "알 수 없음"으로 나온다.
