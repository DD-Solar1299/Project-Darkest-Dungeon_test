# ChatGPT 재검토 요청

## 결과 요약

U-01~29: PARTIAL 12 / BLOCKED 17 / 그룹 PASS 0. 하위 239개: 독립 진단 PASS 14 / PARTIAL 9 / BLOCKED 216. 7개 위험 OPEN, 제품 AC·TV 모두 NOT_RUN. 제품이 없는 효과 경계를 독립 probe로 대체 수락하지 않았다. GitHub 게시 자체는 후속 사용자 지시이며 기술 검증 당시 Git 불변 기록과 구분한다.

| 위험 | 확보 증거 | 미해결 및 다음 검증 | 설계 검토 질문 |
|---|---|---|---|
| IDENTITY | 입력/출처 지문 및 로컬 코드 상태 | identity_map·재스캔·이동/복제·tombstone·backup/link 모두 실제 서비스 부재 | source/record/index/workspace revision 분리와 모호 이동 UNKNOWN 계약을 그대로 소비할 수 있는가 |
| WRITE | NTFS 6 checkpoint os._exit 두 파일 세대·old 보존, writer 경쟁 차단, 두 역할 fixture 실제 교체 오류 | 경로/handle TOCTOU, 승인 4경계, 손상 recovery, ACL/ENOSPC, lease/GC/autosave/index 미검증 | pointer 공개와 Export 기존 폴더 교체, 파일과 SQLite commit을 별도 게이트로 유지했는가 |
| RUNTIME | 411개 2.1.27 헤더, motion120/FX97 이름 쌍, 공용 FX 후보 발견, PNG1443 Qt decode/atlas region 사각형 | 2.1.25·body/animation·UV/mesh·render/GPU/fallback/수명·정확 runtime 권리 없음 | 후보 binding과 실제 binding 구분, atlas 불일치 5건·leper hew를 UNKNOWN으로 유지할 UI/차단 정책이 필요한가 |
| SAVE | 승인된 입력 부재를 명시하고 active Save 미접근 | 선택 테스트 복사본·일관성·전체 DSON·게임 화면 대조·보유 클래스 필터 | 실제 데이터 확보 전 schema/필터 동작을 확정하지 않았는가 |
| LOC2 | 실제 LOC/LOC2 27개 raw header, XML10개 UTF8/토큰/cardinality 통계 | offsets/hash/group/flags/raw 미확정, compiler 미확보, roundtrip/게임 표시 없음 | unknown bytes/aliases/tail과 raw 보존·EXPORT_BLOCK 규칙의 추가 명세가 필요한가 |
| LOADORDER | 실제 실행 없음, 탐색과 활성 상태 분리 | 승인된 격리 프로필 A/B 매트릭스·타입/언어/DLC·manager profile 필요 | guide 예상/탐색 순서를 실제 winner로 승격하지 않았는가 |
| PACKAGE | 공식 sample root/필드 관측, 실제 modfiles 표본 mismatch 1/47/1/0 및 누락2/self-ref | 최신 schema/필수 의존·record 경계, publish recovery, 생성→인식→활성화→적용 필요 | stale size/self-reference를 엔진 오류로 단정하지 않고 추가 실증 질문으로 남겼는가 |

## 판정 시 주의

- PASS 14개는 축소 독립 관측만이다. U-07의 협력적 os._exit를 외부 kill/전원 장애·실제 recovery로 간주하지 않는다.
- WinError 5는 sandbox 영향 배제가 안 된다. 실제 ACL/ENOSPC·Windows 일반 보장으로 확대하지 않는다.
- PNG decode/사각형 검사와 Spine 재생/UV/mesh는 다르다. 공용 FX 파일 존재와 엔진 선택도 다르다.
- Workshop 표본은 정상 게임 인식이 확인되지 않았다. mismatch/누락은 path+size 가설 관측이며 수정 원인/엔진 정책은 미확정이다.
- read subset 전후 SHA와 전체 path/size 목록 불변을 구분한다. 전체 game/Workshop 콘텐츠 SHA·Save 지문은 수집하지 않았다.
- 로컬 checkout HEAD c5086a6은 최신 원격 main을 실행한 결과가 아니다. 제품 서비스 부재 판단은 해당 로컬 checkout 범위다.

## 요청하는 검토 결과

1. group/case/기존 TV·AC 연결에서 누락·과도한 PASS·분류 오류를 지적한다.
2. 위험별 증거로 주장할 수 있는 범위를 확인하고 미확정 규칙을 분리한다.
3. 기존 설계 변경 없이 설명 보완할 항목과 별도 변경 승인이 필요한 항목을 구분한다.
4. 다음 실증에 필요한 입력/격리 환경/사용자 통제/권리·버전 조건을 우선순위로 제시한다.
5. 7 OPEN 및 제품 쓰기/Export 게이트·PLAN-06-10 보류를 유지한다. 본 자료만으로 위험을 해제하지 않는다.
