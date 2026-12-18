# PLAN-06 — A3 독립 Spine 렌더 검증 재개 인계 (2026-12-06 KST)

## 상태 및 기록 범위
사용자 결정: 경로 설정 기능의 추가 확장보다 실제 Body/FX/Sapper 결합 렌더 검증을 우선한다. 이 문서는 대화에서 전달된 최신 결과와 기존 검토의 인계 요약이며, 새 소스 감사/시험 실행/제품 승인/원시 증거 게시가 아니다. 기존 [3차 고정 자료](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/tree/d8f7a1019fc83390f4d29c9e7489b197df55690e/docs/verification/plan-06/windows-v3-2026-12-05)는 변경하지 않는다.

- A1 DEFERRED; IDENTITY/WRITE/RUNTIME/SAVE/LOC2/LOADORDER/PACKAGE 7개 OPEN.
- 제품 AC/TV NOT_RUN; visual_correctness=UNVERIFIED; PLAN-06-10 INCOMPLETE (문서 검수 완료, 최종 사용자 승인 대기).
- 기존 승인 조건, 원본/Save RO, 쓰기/Export 안전 게이트, 외부 코드 권리 조건 유지. 새 실행 승인 아님.
- GAP-07 8개 영역 명세 사용자 채택 완료; WORKS01~08 역사적 번호별 정의 UNKNOWN. 기존 판정 생성기 별도 패치와 69개 추적성 overlay 보존, 제품 판정에 병합하지 않음.

## 1. 최신 A2~A6 인계
| ID | 보고/검토 범위 | 잔여 |
| --- | --- | --- |
| A2 | 기본 환경 1~7 PASS 보고, v3 lifecycle 23회(3 warmup+20 settled), private memory 중앙값 145.19→147.70 MiB, handle 2085→2079, v4 in-process GPU thread 관측 및 종료 후 약10초 추적 프로세스 잔류 미관측 | COMPLETE_WITH_LIMITATIONS, 자원 수락 PARTIAL, 제품/장시간 부하 미검증. 기본 환경 반복 종료. |
| A3 | DDTools 정적 분석: 2,843 skel 중 2.1.27 2,813개, 2.1.08 30개; 2.1.08 독립 메타데이터 30/30, 손상9/9 거부 기록. 실제 렌더 runner 별도 수정/검토 | 실제 참조 렌더 NOT_RUN, 내부 skin/FFD, hover, event dispatch, release/outro, 실제 playSkill 및 시각 정확성 미검증. 기능 요구 삭제 금지. |
| A4 | Compiler 입력/출력 계약 및 XML/LOC2 비교 계획 준비 | 정확한 compiler 및 동일 출처/build 언어 쌍, no-op/선택 수정/게임 표시 대기 |
| A5 | 5대 대조군 및 패키지 4단계 시험 양식 준비 | 승인된 격리 프로필/게임 및 실제 파일 생성/인식/활성화/적용 NOT_RUN |
| A6 | 사용자 지정 Save 복사본 검증 준비, Steam/Non-Steam 경로 복수 등록 보고 | 실제 Save 내용 접근/복사/DSON decode/게임 화면 대조 NOT_RUN |

## 2. 독립 runner 변경분 및 증거 계보
아래 파일은 대화 첨부/로컬 자료 식별자 및 기록된 SHA-256이다. 이번 GitHub 게시에는 파일 자체·원시 로그·참조 코드·게임 입력을 포함하지 않는다.
| 자료 | SHA-256 |
| --- | --- |
| PLAN06-render-source-review-20261206.zip | e87991c619673858044fe2a3e4444537751c33d26ed70981190ab5d976dba8f7 |
| PLAN06-render-SR01-SR07-review-20261206.zip | 1a00f4b9dfdd3b1113050eb98a1a916230c852381539d97bcde4df9572078558 |
| PLAN06-render-R01-R05-static-patch-20261206.zip | 6982147cdf29f74f770d265c45282f2b7a8947321e1ddc8e9a0942b13c9c99a0 |
| PLAN06-render-R01-R05-delta-review-20261206.zip | dd9385246685a3844e190aa5b8a8aded323e2f336d7f3bef1f8827c2d4c98aeb |
| 최신 실행용 review-manifest.json | b3b0fa42e5696a7a8f6016f4be2fd4ce2bf11b994e8fab6b516f7acd09da37aa |

- SR-01~07 보완 및 R-01~05 잔여 수정: frozen worker/source identity, 명시 출력 보호 계약, Qt 실패/종료, PNG alpha/layer draw/anchor/참조/context 검사, 실패 증거 보존.
- 변경분 보고: 필수 코드 결함 미발견. 실행 manifest 15/15, baseline 14/14, 기존 reference parser/renderer/inputs/schedule 불변. Python 신규 합성9 + JS3 PASS 기록, 구문 검사 통과. 기존 Python22/JS25 전체 반복 없음. fake Qt/mock process/synthetic PNG 사용. 실제 Worker/Qt/Spine 미실행.
- 코드 검토와 실행 입력 상태는 독립. output-contract.template.json은 inventory_confirmed=false, 실제 계약/독립 SHA 미확인. 사용자 홈 bootstrap 결과가 이 계약을 자동 충족시키지는 않음. 실제 게임 입력13개 SHA 및 경로는 다음 preflight에서만 확인.
- Sapper Body duration0, FX는 5개 독립 시각; 조합은 fxskill anchor의 독립 진단이지 원본 playSkill 전체 검증 아님.

## 3. 사용자 홈 bootstrap — 사용자 전달 Codex 결과
로컬 브랜치 chore/sdd-v1-environment, 로컬 commit a86604a, feat(bootstrap): initialize user-local resources and safe diagnostics, 8개 파일 commit, clean working tree, push/merge 미실행(사용자 보고).
로컬 인계 경로 docs/architecture/USER-HOME-BOOTSTRAP-HANDOFF.md. 이번 연결된 원격 브랜치 head는 6ebd0e601f6aa5388a7f2f9f29dd620d5e8f67df로 확인. 따라서 a86604a/인계 원문 및 새 제품 소스를 직접 조회/검증하지 못했으며 원격에 게시됐다고 기록하지 않는다.

```text
%USERPROFILE%\DD1-Diagnostics\
  Project\
    user_custom\
    Workspace\
    export\
    evidence\
    repository\
    diagnostics\
    settings.json
  diagnostic_temp\
```

보고된 적용: python -m dd_viewer 초기화, --import-paths 절대 설정 JSON 최초 가져오기(기존 설정 덮어쓰기 거부), --diagnose 읽기 전용 진단. 일반 시작에서 진단/렌더 자동 실행 없음. 경로 범주 배열/복수 Save, 개인별 설정 로컬 저장. 기존 실제 파일과 Git 저장소는 외부 참조, 이동/삭제/덮어쓰기 없음. repository 관리 폴더는 Git 저장소 이동 아님. GUI 및 패키징 미구현.
보고된 시험: bootstrap 19/19, 전체28/28 skip0(19는 전체의 부분집합), 실제 게임/모드 파일21개 제한 표본 읽기 전후 SHA 일치, Steam/Non-Steam Save 경로2개 및 프로필 폴더 존재, 기존 파일699개 SHA 일치, 설정 재시작 보존, 출력 중첩/상대 경로/traversal/junction/hardlink 거부 및 무덮어쓰기. 원시 시험/소스 독립 검증 미수행.
한계: 바이트 접근 및 경로 연결이지 전체 데이터 의미 파싱/Viewer/게임 표시 PASS가 아니다. Save 내용 접근·복사·decode, Export, Qt/Spine/게임/compiler 미실행. 동시 링크 교체에 대한 OS handle 수준 원자적 보호 미완료. 기존 W01/CFG-02 프로그램 폴더 기본값과 사용자 홈 bootstrap 초기값의 문서 정합화는 제품 소스 검토와 후속 변경관리에서 확인; 기존 승인 보호 계약을 암묵적으로 변경하지 않는다. 외부 참조가 원본 내부에 있으면 쓰기 차단 유지. 개인 경로·Steam 계정·설정 JSON은 공개 기록에서 제외.

## 4. 다음 작업 — A3 preflight와 최초 독립 진단
1. 사용자 홈 settings.json과 독립 runner output-contract.json의 9개 보호 범주(base_game/local_mods/workshop/user_custom/save/workspace/export/evidence/repository)를 대조. 기존 외부 참조 및 실제 진단 TEMP와 Project의 분리 확인. 경로 추정/자동 Save 탐색 금지. 미확정 입력은 차단.
2. 실제 계약 파일과 독립 SHA, 고정 manifest SHA, 입력13개 파일의 identity/SHA, 기존 실행 조건 충족 여부 확인. R-01~05/기존 합성 시험/A2/전체 scan 반복 금지. 미충족 항목만 보고하고 중단. 실행 승인은 별도.
3. 모든 기존 조건과 별도 실행 승인 충족 이후에만 최초 독립 진단 1회 검토: 원본 .08 거부 vs 시험용 동일 bytes, Brigand Blood combat body, point_blank_shot FX, Sapper attack_ranged/throw 단독 및 fxskill 결합 5시각. 최대25장 캡처, layer/pose/geometry/alpha/draw/anchor, Qt scheme/CSP/IPC ACK, 종료·오류/프로세스 추적·입출력 SHA 기록.
4. 결과는 관측 완료/기술 smoke/visual correctness/제품 AC를 분리. 기준 그림 미확보 visual_correctness UNVERIFIED 유지. 실제 실행이 없으면 NOT_RUN.

## 5. Notion 연결
- [PLAN-06 상위 계획](https://app.notion.com/p/42dc68f5db4c8130ac1ce37734e80dc6)
- [PLAN-06-09 기술 검증](https://app.notion.com/p/42dc68f5db4c81e4b008f6ab8e5740d7)
- [PLAN-06-02 모델/경로](https://app.notion.com/p/42dc68f5db4c8197920dcfe5dfddaf4f)
- [기존 2·3차 인계](https://app.notion.com/p/42dc68f5db4c81d39907ecb36a01362b)

이 기록은 사용자 요청에 따른 별도 문서 게시이며 제품 commit push/merge, 실제 경로 변경, 렌더 실행, 위험 해제 또는 PLAN-06 완료 승인이 아니다.
