# 애니메이션·시각효과 (CR-V2-RES-001 R004)

자원 관리자 > 애니메이션·효과는 `묶음과 효과`와 `그림과 파일` 두 부분이다. 주소 `?area=animation`은 앞쪽을 연다.

## 묶음
- 묶음은 `.skel`, 같은 이름의 `.atlas`, 그 안에 적힌 그림이다. Spine 버전, 모자란 파일, 효과를 쓰는 기술을 보여 준다.
- 북에 넣기, 등록한 다른 묶음이나 PC의 완성된 묶음으로 바꾸기, 원래대로.
- 바꿀 때 새 파일은 원래 묶음의 이름을 받고 atlas의 그림 이름만 고친다. 뼈대는 고치지 않는다. 스킨마다 있는 그림은 모두 새 그림이 된다.
- 저장 전 알림: Spine 버전 차이, 원래 뼈대에 있던 동작 이름이 새 뼈대에 없음, 그림 크기 차이, 여러 스킨에 적용, 이용 조건.

## 기술의 효과
- `*.art.darkest`의 기술 줄(영웅 `combat_skill`, `riposte_skill`, 몬스터 `skill`)에서 `.fx .targfx .targheadfx .targchestfx`를 보여 주고 바꾸거나 뺀다. 그 값만 고친다.
- 다른 캐릭터의 효과를 고르면 파일을 `<캐릭터>/fx/<캐릭터>.sprite.<이름>`으로 함께 가져온다. 이름이 겹치면 `_2`를 붙이고 알린다.
- 가슴 효과는 공용이라 이미 쓰는 이름에서만 고른다.

## 규칙과 가정
- 동작 이름 검사는 뼈대 안에 그 글자가 있는지만 본다. 뼈대 전체를 해석하지 않으므로 이름이 있어도 재생을 보장하지 않는다.
- `heroes/<id>/fx/<id>.sprite.<이름>` 규칙은 영웅 자료에서 확인했고 몬스터도 같다고 가정했다.
- 움직이는 미리보기는 없다. Spine 런타임은 이용자마다 Spine Editor 라이선스가 필요해 넣지 않았다. 속도 조절과 프레임 보기도 그래서 없다.

## 확인하지 않은 것
- 게임 안 표시, 실제 묶음끼리 바꾼 결과. 시험 자료는 합성이다.

코드: `shared/models/game_animations.py`, `backend/parser/animations.py`, `services/common/game_animations.py`, `services/modding/saved_animations.py`, `frontend/app/animation_view.py`.
