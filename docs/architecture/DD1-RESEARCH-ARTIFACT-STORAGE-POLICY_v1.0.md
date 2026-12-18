# DD1 연구 산출물·제공 자료 보존 정책 v1.0
2026-12-09 KST. 사용자 결정: 이후 프로젝트 산출물 및 제공 자료를 GitHub에 보존하고 버전 관리한다. 정책 기록 완료와 실제 파일 업로드 완료를 구분한다.

## 저장 책임
- 기존 Project-Darkest-Dungeon_Viewer: 프로그램 코드, 설계 기술 문서, 연구 근거 링크.
- Notion: 확정 요구사항/결정, 연구 색인, 상태 및 보존 위치.
- 신규 제안 Private 저장소 DD-Solar1299/DD1-Mod-Tool-Research: 연구 자료의 일반 텍스트 인덱스/파생 데이터 + Releases 원본 산출물 보존. 현재 미생성/미연결, 실제 URL 또는 자산 ID는 생성 후 기록. 기존 Source-code 저장소의 용도는 변경하지 않는다.
- GitHub Releases: 권리 및 개인정보 검토가 완료된 BM Review/Full ZIP, GR 통합 연구 ZIP, 생성 규격, 시험 자료, 분석 도구·보고서 등. 파일별 제한에 맞게 저장. 기존 파일을 임의 덮어쓰거나 삭제하지 않는다.
- Git 일반 파일: README, manifest, MD/JSON/JSONL/CSV, 기법·관계·검증 인덱스 중 필요한 파생 자료. 대량 데이터는 도메인별 분할 및 필요 범위만 조회. 원본 ZIP의 보존과 분석 환경 접근은 별도 검증.
- 로컬 및 Library: 기존 사본을 유지한다. GitHub를 유일 백업으로 사용하지 않는다.

## 매 작업 처리
1. 자료별 출처, 버전, 권리, 민감정보 및 업로드 허용 범위 확인. 사용자의 자료 제공/보존 요청은 제3자 저작물 전체 재배포 권리를 보장하지 않는다. 원본 게임/모드 리소스, 개인 Save, 자격 증명, 계정 정보, 민감 경로, 권리 미확인 자료는 GitHub에 올리지 않고 별도 보호/검토. 비공개 저장소라도 동일하다.
2. 산출물 자체와 파생 인덱스 생성 및 검증. 파일명, bytes, SHA256, 생성일, 원본/분석 기준 버전, 자료 종류, 관련 BM/GR/문서 ID, 라이선스/권리 상태 기록. ZIP은 CRC/manifest 검사 및 중복 경로·개인정보 확인. 같은 SHA256은 중복 업로드 대신 기존 자산 참조.
3. 저장소에 검색 가능한 소형 텍스트를 commit하고, 대용량 ZIP 등은 Release 첨부. 버전 예: bm01-lle-20261207-r1, gr-research-20261209-r1. 새 변경은 새 버전, 이전 버전 보존. Release는 tag 대상 commit과 연계. GitHub Releases를 일반 개인 파일 덤프나 무제한 백업 서비스로 사용하지 않는다.
4. 실제 업로드 결과, release tag/asset ID, URL, 크기, SHA256(가능하면 재다운로드 후 비교), 인덱스 commit SHA를 기록. 실제 다운로드·압축 해제 시험으로 읽기 가능 여부를 확인한다.
5. Notion에 보존 위치/상태/검증 범위를 반영. 상태 분리: PENDING_UPLOAD / UPLOADED / HASH_VERIFIED / READBACK_VERIFIED / BLOCKED_ACCESS / RIGHTS_REVIEW. 분석 완료나 엔진 검증 완료와 저장 상태는 독립.
6. 이후 BM 및 Codex 인계문은 공통으로 이 정책을 참조하고, Review/Full ZIP은 저장 여부와 링크를 반환한다. 실제 자산 접근 실패 시 로컬 소형 파생 파일을 별도 저장하고 막힌 상태를 기록.

## 초기 이관 대기 목록 (Library metadata 확인; 업로드 미실시)
| 자료 | Review bytes | Full bytes |
|---|---:|---:|
| BM01 LLE | 3534987 | 303947297 |
| BM02 Sunward Isles | 2151519 | 63627474 |
| BM03 KCC | 2288883 | 71958302 |
| BM05 PBD | 3189217 | 149383817 |
| BM06 Nightmare | 2544190 | 69839893 |

GR 통합 연구 보존 ZIP DD1_GR_Mod_Research_Archive_20261209.zip (1658253 bytes), GR-01_12_Dictionary_v1.0.zip (1213046 bytes), DD1_TQ_Creation_Lab_v0.1.zip (20031 bytes), Ode delta CSV 및 기타 자료는 후속 색인·중복·권리 확인 후 이관. 통합 ZIP에 동일한 바이트가 포함된 경우 별도 자산 중복 여부 검토. 위 초기 목록은 실제 GitHub 자산 목록이 아니다. BM04 보류, BM07 결과 수령 후 동일 정책 적용. 기존 연구/실행 게이트는 불변.

## 도구 경계 및 최초 구축
현재 확인된 GitHub 연결은 기존 비공개 Viewer 및 Source-code 저장소에 관리자/쓰기 접근 가능. 일반 텍스트 파일 생성·수정 및 브랜치 관리 지원. 새 저장소 생성·Release 생성/첨부 업로드·Release 첨부 바이너리 다운로드 기능은 현재 연결된 도구에서 확인되지 않음. Library BM01 ZIP 원본 materialization도 실패한 이력이 있어 실제 바이너리 접근을 보장하지 않는다.
신규 연구 저장소는 사용자가 GitHub에서 Private으로 생성하거나 인증된 로컬 Codex/gh CLI로 생성하고 연결 권한을 부여. 로컬 파일이 실제 존재하고 권리/개인정보 검토가 통과한 경우에만 로컬 Codex가 Release 업로드. API 토큰을 대화에 붙여 넣지 않는다. 최초에는 BM01 Review/Full의 로컬 SHA256 확인 및 Release 업로드, 필요한 파생 텍스트 분리, 읽기/재다운로드 검사부터 실시. ZIP을 올렸다고 ChatGPT가 내부를 분석할 수 있다고 간주하지 않는다.
본 정책은 기존 Viewer의 문서 브랜치에만 저장. main, 기존 요구사항, 프로그램 코드, 기존 원본 및 Save 불변.
