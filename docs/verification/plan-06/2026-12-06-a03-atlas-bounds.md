# PLAN-06 A03 — 독립 Atlas region bounds 추가 검증
2026-12-06 KST. 기준: [REV-01~05](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/81ee7516e9079dc459547370201fa3b86871a6e4/docs/verification/plan-06/2026-12-06-final/REPORT.md).
## 실제 실행 범위
Linux 6.18.64 x86_64, Python 3.13.5, zipfile/struct/hashlib. 사용자 첨부 heroes.zip 읽기 전용; SHA256 f5f72f731335f196379a46f964a7f453741e7f8d4225e666a9905f9971f0bdf8 (이전 기록과 일치). ZIP 내부 atlas 텍스트와 PNG IHDR만 읽음. 외부 Spine 코드/게임/Save 실행 또는 원본 변경 없음. PySide6/PyQt6 미설치.
## 방법
411 atlas 단일 페이지의 xy, size, rotate를 해석. rotate=true이면 packed width/height를 교환. x,y>=0, w,h>0, x+w<=width 및 y+h<=height를 선언 page 크기와 실제 PNG IHDR 크기에 각각 대조. 후보는 ZIP 최상위 폴더+역할 폴더 basename+page basename 일치. 별도 비표준 루트 1개도 같은 폴더 내 대조하되 영웅으로 등록하지 않음.
## 관측
- Atlas 411개, region 3805개, 선언 범위 초과 0.
- 후보 PNG 매칭 1127건(1122 크기 일치, 5 불일치), 11452 region-candidate 범위 검사 중 초과 0. 후보 미발견 atlas 1개.
| 대상 | 선언 WxH | PNG WxH | 최대 x+w,y+h | 범위 초과 |
|---|---|---|---|---|
| bounty_hunter attack_axe A/B/C (3건) | 771x536 | 785x536 | 769,534 | 0 |
| grave_robber attack_fade C | 593x480 | 593x479 | 591,478 | 0 |
| grave_robber attack_throw C | 593x480 | 593x479 | 591,478 | 0 |
- leper/anim/leper.sprite.hew.atlas: 본체 후보 없음. 별도 FX PNG 433x617, 본체 선언 2689x620; 자동 대체 금지.
- 비표준 루트 arbalest walk: 4004x675 동일, 46 region 최대 4002,673; 영웅/출처 추정 등록 금지.
## 판정
정적 region 범위 검사 PASS(검사된 후보만), 크기 불일치 5건은 유지. UV 정규화, 실제 픽셀/mesh/attachment 대응, runtime 로딩 및 Body/FX/Sapper 시각 정확성은 미입증. 크기 불일치 시 임의 리사이즈/Atlas 수정 금지. A03 전체 PARTIAL/실제 렌더 NOT_RUN/visual_correctness UNVERIFIED, 권리·실행 승인 유지. A02 기존 COMPLETE_WITH_LIMITATIONS; A04 BLOCKED_MATCHED_SAMPLE_INTAKE; A05 PARTIAL_OBSERVED_ONLY; A06 BLOCKED_INPUT. A01 DEFERRED. 7 risks OPEN, 제품 AC/TV NOT_RUN. SDD V1~V3/PLAN 및 805 AC/TV/69 overlay 불변. 이번에는 실제 Windows/게임/제품 시험 없음.
## 재개
A06 지정 격리 Save 복사본+manifest+독립 SHA 및 읽기 승인; A05 격리 설치/profile/rollback, 동일 build 정상 package와 단계별 승인; A04 동일 build/pipeline XML 전체와 en/ko LOC2 대응 표본+읽기 승인; A03 권리 및 기존 pin 연결, 실제 renderer 승인; A02 목표 Windows 장기 workload/시간/예산/종료 관측 승인. 이미 검증된 합성 시험은 반복하지 않음.
