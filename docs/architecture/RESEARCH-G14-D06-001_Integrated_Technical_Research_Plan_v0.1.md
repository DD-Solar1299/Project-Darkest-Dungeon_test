# V5 G14 · V6 D06 통합 기술 연구 계획 및 선행 증거 조사

## 연구 목적 및 상태

RESEARCH-G14-D06-001 / v0.1 / 2026-12-06 KST. 사용자 요청에 따른 V5 G14·V6 D06의 선행 문헌 조사 및 통합 기술 연구 계획. V5 전체 G14의 기술 근거 부족 중 엔진 접근·관측·격리·호환성과 V6 Bridge의 연결 경계를 우선 다룬다. V1 개발 및 A02~A06 독립 기술 검증은 그대로 유지한다. V1~V6 동결 기준선·REQ/AC/TV·기존 Master Inventory·코드 변경 없음. 실제 Plan 전체 착수, 구현, 설치, 게임 실행, 외부 계정 연결/송수신, 비용, 기기 출력, 원본/실제 Save 쓰기, 배포는 이 연구 승인에 포함하지 않는다.

현행 G14/D06 OPEN_PLAN_VERIFY, 사용자 보고 DLL과 BM01~12 원본 표본 BLOCKED_INPUT, 모든 실제 TV NOT_RUN. 공개 문헌과 소스 텍스트의 확인은 선행 증거 확보이지 게임 실증이나 샘플 패키지 확보가 아니다.

근거: [V5 최종 기준선](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a7f92fff58cab4aa1d06dd2661123f4dc49c6f9b/docs/architecture/INV-V5-FINAL_Requirements_Baseline_v1.0.json) (blob 4c33de77077ecb8383b3c7e21cbdc984ba0fcdf4), [V6 최종 기준선](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8c9d96841c8d473ee3717d68a3e1c4d885fa2571/docs/architecture/INV-V6-FINAL_Requirements_Baseline_v1.0.json) (blob aee5b0a567be5eb572e466c08b346c5be5eb656f), [V5 ENG](https://app.notion.com/p/42ec68f5db4c818c83e6ef20a859470a), [V6 BRG](https://app.notion.com/p/42ec68f5db4c81c09b01c8e38ec13106), [V3 PERF R002](https://app.notion.com/p/42ec68f5db4c81b5a049d1cdc8275198).

## 1. 선행 증거 등록부

E01~E09는 연구 증거 식별자이며 신규 정식 REQ/AC/TV가 아니다. 확인일 2026-12-06 KST. 외부 저장소는 직접 조회한 텍스트 blob SHA를 기록한다. 브랜치 HEAD는 변경 가능하므로 실제 표본 선정 때 커밋·릴리스·패키지 SHA-256 추가 고정. 문서 자체 확인, 작성자 주장, 우리 프로젝트 실증을 별도 분류한다.

| 증거 | 출처 | 확인 사실 | 한계 및 처분 |
| --- | --- | --- | --- |
| E01 | [Red Hook 공식 모딩 가이드](https://steamcommunity.com/sharedfiles/filedetails/?id=819597757) | 기존 데이터 파일·상대 경로를 통한 모딩 및 별도 게임 복사본 시험 설명 | 오래된 공식 가이드; 현재 빌드 기능/런타임 이벤트 API를 증명하지 않음. 기존 형식 우선 |
| E02 | [Red Hook Ode to Mods 2026-11-04](https://www.darkestdungeon.com/news/darkest-dungeon-ode-to-mods-update/), [Steam 공지](https://steamcommunity.com/app/262060/allnews/?l=english), [12-01 패치 기록](https://steamdb.info/patchnotes/27064903/) | 11월 모딩 확장 업데이트와 12월 1일 공식 모드 매니저 배포 공지 확인 | 공식 뉴스 검색 결과/패치 기록 기준. 현재 사용자 설치 build·게임 exe 해시·ABI 미확인. 모드 매니저는 V2/V3 설정 책임, 런타임 API 증거 아님 |
| E03 | [robojumper Save Editor](https://github.com/robojumper/DarkestDungeonSaveEditor), [DSON 문서](https://github.com/robojumper/DarkestDungeonSaveEditor/blob/master/docs/dson.md) | README에 binary .json 읽기/해독 및 Google Sheets 연동 기능 명시. DSON 문서에 build revision/필드/해시 형식 설명. DSON blob 61b53f829f66d8da2014f09c747c47835aa0b03c. README에 MIT 표시 | 기존 외부 데이터 전달 사례. 실제 동작·현재 빌드·연동 기능 권리 및 필드 정확도 미실증. 수동 읽기·모의 출력만 우선, 쓰기 기능/상시 수집/실제 Sheets 전송 채택 금지. A06 증거 자동 승계 없음 |
| E04 | [DDX README](https://github.com/coderdifference/ddx), [전투 이벤트](https://github.com/coderdifference/ddx/blob/HEAD/docs/combat-mods.md), [Hook points](https://github.com/coderdifference/ddx/blob/HEAD/docs/12-hook-points.md), [아키텍처](https://github.com/coderdifference/ddx/blob/HEAD/docs/architecture.md) | 작성자 문서에 코드 수준 확장, 명명된 hook, C/C# 클라이언트, 전투 사건/저장 카운터 예제 및 Windows x64/macOS Intel 대상 설명. Hook 문서는 49개 포인트와 확인/미확인 구분을 명시 | 유력한 런타임 관측 조사 후보, 공식 API 아님. 실제 지원은 주장 수준. README는 Windows에서 발견 클라이언트 전체 활성화 제한, 아키텍처 문서는 캠페인 활성화 설명: 플랫폼별 적용 차이/격리 직접 검증 필요. LICENSE 및 LICENSE.md 조회 404; 권리 불명, 사용·복제·설치·배포 승인 없음 |
| E05 | [InuiDame DD DLL Mod Loader](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader), [LICENSE](https://github.com/InuiDame/Darkest-Dungeon-DLL-Mod-Loader/blob/HEAD/LICENSE) | README의 DLL 로더·로그·플러그인 활성화·포함 기능 설명. MIT LICENSE 직접 조회 | 사용자 설치 파일/패키지 미확보. 작성자는 exe 수정 없음 주장하지만 네이티브 코드 로딩 및 포함 기능의 프로세스 변경이 있음. 기본 포함 DLL 항상 활성화, 일반 신규 DLL 기본 OFF 예외 존재. 자동 로딩·원본 디렉터리 쓰기·보호 충돌로 실제 설치/실행 금지; 구성별 권리 별도 |
| E06 | [Blindest Dungeon](https://github.com/Vicorin/Blindest-Dungeon), [LICENSE](https://github.com/Vicorin/Blindest-Dungeon/blob/HEAD/LICENSE) | 작성자 문서에 DD1 접근성·게임 텍스트 읽기/음성·실시간 메모리 읽기 및 DLL 접근 기술 설명. MIT LICENSE 직접 조회 | 텍스트 관측 사례이지 피해/아이템/사망의 구조적 이벤트 보장 아님. 보안 경고 및 자동 업데이트/선택 로그 전송 가능성을 별도 위험으로 기록. 보안 기능 비활성화나 예외 등록 제안 금지, 실행·전송 미승인 |
| E07 | [Twitch EventSub](https://dev.twitch.tv/docs/eventsub/), [Webhook 검증](https://dev.twitch.tv/docs/eventsub/handling-webhook-events/) | 공식 문서에 Webhook/WebSocket/Conduits, 재전송 동일 메시지 ID, 서명 검증·취소 통지·모의 CLI 지원 명시 | V6 외부 이벤트 수신 설계 참고. Twitch 구독·Cheer·포인트와 타사 현금 후원은 별도 사건 유형. 계정/권리·실제 연결·현금 처리 미승인 |
| E08 | [OBS WebSocket](https://github.com/obsproject/obs-websocket), [프로토콜](https://github.com/obsproject/obs-websocket/blob/master/docs/generated/protocol.md) | OBS 원격 제어용 WebSocket RPC·이벤트 규격 문서 확인 | 방송 표시/출력 후보. DD1 이벤트 공급·실제 표시 성공·외부 방송 공개는 독립 검증 필요. 대상 서비스 채택/실제 송신 없음 |
| E09 | V5/V6 고정 기준선의 G14/D06 및 V3 PERF R002 | 공식 요구사항과 TV 및 기존 보호 경계 직접 조회 | 실제 지원 근거 아님. 전체 G14의 17 TV 및 V4 THM/CM R002 참조 잔여 유지 |

E04 직접 조회 blob: README b153e34a0298cb2db48b7b64e5255dddb3977e73; combat-mods 6f6a34bca7d4e77279ae12485953ce8f83534106; architecture dbbe2ef7676f670d6f89d58a6c8132fcc5de8427; 12-hook-points ca4c971e86e1b6ea906103b585275c601730a8ce. E05 README 662045364eb5b86e58487b99f808bc59ebabaf02 / LICENSE 9cc4a81fa9d1667d88e068020fbf52e7d2096efe. E06 README 0b895a0977f61659cce1f4a134a802289d98830d / LICENSE d21227d7637918253531c15eafd61ad0642725f8. 각 문서는 GitHub connector로 직접 읽었다. 라이선스 파일의 MIT는 해당 코드의 조건일 뿐 게임 바이너리/에셋/제3자 구성/실험/배포 권리를 일괄 부여하지 않는다. 공개 문헌 이외 실제 소스 전체·빌드 패키지·바이너리·사용자 DD1 설치·실제 Save는 확보/실행/검증하지 않았다.

## 2. 접근 경로 비교 및 연구 우선순위

| 후보 | 기대 범위 | 증거 수준 | 제한 | 우선 |
| --- | --- | --- | --- | --- |
| 기존 게임 파일/데이터 정의 | 정적 정의·기법·모드 비교 | 공식 문서 | 실시간 사건/외부 API 보장 없음 | 1 |
| 수동 DSON 읽기·두 시점 비교 | 저장된 상태/차이·가상 이벤트 추론 | 문서/소스 텍스트 | 정확한 발생 시간/순서/개별 사건 직접 관측 불가; A06 연계 별도 | 2 |
| 게임 외부 안전 계측 | 프로세스 성능·환경 관찰 | 기존 PERF-018 정책 | 계측이 gameplay 이벤트를 증명하지 않음 | 2 |
| DDX 관측 전용 후보 | 전투/원정/피해·처치 등 명명된 사건 | 작성자 API 문서 및 소스 문서 | 권리 미확인, 빌드/플랫폼별 실제 지원·격리 미실증 | 3 조건부 |
| DD DLL Mod Loader | 네이티브 플러그인 탐색/로드·진단 후보 | README/LICENSE 확인 | 이벤트 의미 자체는 별도 API, 자동 포함 기능·충돌 위험 | 3 비교 |
| Blindest Dungeon | 접근성 텍스트 관측 후보 | README/LICENSE 확인 | 구조화 사건·정확한 ID 보장 없음; 보안/업데이트 위험 | 3 비교 |
| 외부 mock API/EventSub/OBS 규격 | 수신·송신·검증·모의 표시 | 외부 공식 규격/문서 | DD1 런타임 기능과 독립, 실제 계정/송신/공개 미승인 | 1 병렬 |

추천 방향: 기존 데이터/수동 Save 검증과 완전 격리된 가상 이벤트 Bridge를 우선 분리 설계; 런타임 경로는 권리·격리·빌드 확인 후 관측 전용 최소 실증을 별도 승인. DDX를 우선 조사하되 의존성/로더를 채택하거나 설치하지 않는다. DLL 종류와 게임 상태 변경 기능은 관측 지원과 별개 판정. 미확인 후보는 UNKNOWN, 권리/격리 차단은 BLOCKED, 실제 실패만 FAIL, 실제 특정 조합 증거가 있는 경우만 VERIFIED.

## 3. 통합 연구 작업 계획

| 연구 작업 | 내용 | 선행/완료 증거 | 관련 기존 TV | 상태 |
| --- | --- | --- | --- | --- |
| R00 | 기준선 및 공개 증거 등록 | E01~E09, 기존 G14/D06 범위 대조 | V5-TV-01/04, V6-TV-01/04 | 문헌 조사 완료; 제품 시험 NOT_RUN |
| R01 | 권리·빌드·표본 등록 | 정확한 배포 URL/커밋/릴리스/원본 해시·라이선스, 설치 build/OS/arch/DLC/mod 순서/revision, 사용자 보고 DLL 및 BM01~12 별도 | V5-TV-02/04/06, V6-TV-02/04 | BLOCKED_INPUT/권리 확인 필요 |
| R02 | 정적 접근 후보 및 제한 검토 | 코드/설계 원문, 의존성/자동 로딩/통신/쓰기 여부, 관측 API 범위·버전 비교; 허용된 범위에서만 자료 검토 | V5-TV-04/06, V6-TV-04/05 | 후보; R01 적용 조건 |
| R03 | 독립 mock Bridge 및 검증 설계 | 가상 fixture, 외부 네트워크/게임/기기 부작용 0, 인증·위조·중복·역순·철회·오류·비밀 제거·미리보기 기준 | V6-TV-02/03/06/07/08/14 | 설계 후보, 시험 NOT_RUN |
| R04 | 관측 전용 격리 최소 실증 | R01/R02 승인 및 별도 실행 승인; 독립 기준 사건/관측 로그, 빌드·개체·순서·누락·중복 비교, 전후 원본 불변 | V5-TV-02/03/04/05/06, V6-TV-03/04/05 | BLOCKED; 실제 시험 별도 승인 |
| R05 | 승인된 DD1 관측→Bridge 연결 검증 | R03 모의 검증 + R04 특정 사건 지원 증거; 직접/추정/모의 구분, 허용 필드 및 송신 미리보기, 결과·중단 구분 | V6-TV-02/03/04/05/06/07/08 | BLOCKED; 실제 연결/전송 별도 승인 |
| R06 | 실제 동작/외부 서비스·출력 연구 후보 | 대상별 동작 지원·권리·승인·현재 상태·중단/복구·비용/보존 조건; 실제 송신/기기/게임 동작 각각 독립 | V6-TV-02/03/06 및 해당 09~14 | 범위 후속, 실행 미승인 |
| R07 | 결과 검수·게이트 처분 | 시험 대상별 증거, 예상/실제 결과, 실패/복구, 원본 불변 및 권리 승인, 미해결 목록 | G14/D06 관련 기존 TV | OPEN |

R03은 실제 엔진/게임과 독립적으로 설계 가능하며 R04 실증과 병렬 후보. R04 전에 실제 게임에 로더 설치/실행 금지. 외부 연결 준비는 모의 payload의 메모리 내 처리 또는 격리 fixture로 제한한다. 원본 게임/모드/Save의 직접 변경, 실제 사용자 Save 사용, 미승인 자동 감시·상주·무인 실행, 임의 코드 실행, 기기 출력·실제 결제/후원 생성 금지. 정상 게임 자체 저장은 도구의 직접 쓰기와 다름. 고정 요구사항과 실행 권한을 혼동하지 않는다.

## 4. 최소 시험 계약 후보 (기존 TV의 하위 시나리오, 신규 TV ID 아님)

| 사례 | 입력/검증 | 예상 결과 | 기존 TV |
| --- | --- | --- | --- |
| M01 | 정상 가상 damage/kill 이벤트·서로 다른 source/instance | 실제 동작 0, ID/단위/근거 구분, 미리보기만 | V6-TV-04/05/07 |
| M02 | 두 가상 Save의 HP/자원 변화·중간 사건 미상 | 관측 직접 사건으로 승격 금지, 시점 차이/불명 표시 | V6-TV-05 |
| M03 | 정상/위조/중복/오래된 외부 이벤트·철회 | 검증/격리/차단 상태; 중복 action/부작용 0 | V6-TV-02/06/08 |
| M04 | 모의 수신 확인·상대 처리 실패·응답 유실 | 송신/수신/실제 동작 구분, 불명 결과 자동 재실행 금지 | V6-TV-03/06/08 |
| M05 | 민감정보 표식 및 승인 범위 밖 필드 | 화면/로그/Export·모의 송신 비밀 원문 0, 차단 근거 | V6-TV-02/06/14 |
| M06 | 격리 mock의 실제 I/O 차단·보호 fixture hash | 실제 네트워크/게임/장치 부작용 0, fixture 불변 | V5-TV-02/03, V6-TV-02/03 |
| L01 | 승인된 격리본에서 독립적으로 확인한 전투 시작/피해/치명타/처치 중 지원 가능한 최소 한 사건 | 관측과 기준 대조, 누락/중복/시점/개체 불명 기록; 원본 불변 | V5-TV-05, V6-TV-05 |
| L02 | 빌드 불일치·비활성화·복구/재시작·모드 조합 변화 | 미지원 실행 거부, 실제 정상 복귀 또는 실패/차단 증거, 미확인 조합 지원 표시 금지 | V5-TV-03/04/06, V6-TV-03/04 |

모두 시험 시나리오 제안, NOT_RUN. L01/L02은 실제 실행·환경·권리·중단/복구 계획 별도 승인 후만. 최소 사건은 연구 편의 후보이며 사용자의 신규 기능 선택이 아니다. 제3자 문서에 기재된 hook 수·예제를 우리 지원 사건 수로 집계하지 않는다.

## 5. 지원 판정 및 증거 템플릿

각 행: 대상/배포 URL·커밋/버전·파일 SHA-256, 플랫폼/OS/arch·game build/실행 파일 해시·DLC 및 모드 순서·Source/revision, capability 및 권위/근거(정적/모의/직접 관측/추정), 자료/권리/실행 승인, 환경·fixture·기준 사건, 예상/실제 결과·누락·중복·불명, 전후 보호 해시·중단/복구, 검증 상태·증거 링크·stale 조건. 로그/스크린샷에는 비밀/실제 사용자 Save/개인정보 원문 제외.

지원 상태 UNKNOWN/BLOCKED/UNSUPPORTED/VERIFIED는 자료·승인·시험 NOT_RUN/PASS/FAIL과 별개. 미확인≠미지원. 실제 동작 확인 없는 API 응답/연결 성공 및 mock 통과는 지원 확정 아님. 빌드·모드/revision·권리/승인 변화 시 적용 증거 재검토. 같은 소스/환경·TV 조건을 확인한 A02~A06 결과만 근거로 참조.

## 6. G14 전체 범위와 D06 종료 조건

| G14 인계 영역 | 기존 TV | 이번 범위 |
| --- | --- | --- |
| 공통 분류·보호·복구 | V5-TV-01/02/03 | 선행 공통 연구 |
| 엔진 접근·관측·환경 | V5-TV-04/05/06 | 우선 연구 |
| 실시간 AI | V5-TV-07/08 | 후속 별도 |
| 상태·진행·저장 | V5-TV-09/10 | 후속 별도 |
| 경제 | V5-TV-11/12 | 후속 별도 |
| 던전·난이도 | V5-TV-13/17, 공유10 | 후속 별도 |
| GFX 및 리소스 | V5-TV-14/15/16 | 사용자 보고 DLL 표본 미확보, 후속 별도 |
| V4 THM/CM R002 | THM T01~10, CM CT01~07 | BM01~12 원본 미확보, 별도 검증 |

D06: BRG-001/002·EVT-004의 관측/동작 분리, V3 PERF-018 외부 안전 계측 조건, V5 ENG-001~005의 검증된 대상별 엔진 경로와 V6-TV-04/05 및 필요한 공통/송수신 시험의 실제 증거를 확인하고 관련 위험의 처분이 승인되면 해당 범위 종료 가능. 관측만 입증되면 실제 동작 지원은 계속 UNKNOWN/BLOCKED; 기능 범위 축소/보류의 최종 승인 없이 D06 전체 종료 금지. G14는 나머지 AI/SYS/ECO/DUN/GFX/THM/CM 시험과 7 위험 및 RIGHTS의 해당 처분이 남으므로 이 선행 연구만으로 종료하지 않는다.

## 7. 현재 결론 및 다음 작업

선행 문헌 조사 R00 완료. 연구 계획 v0.1 작성, 실제 기술 시험 NOT_RUN. DDX 등 신규 공개 문헌은 유력한 후보로 추가했으나 사용자 보고 DLL과 BM01~12 자료를 대체하지 않는다. DDX 라이선스 미확인; 공개 자료 확인이 실행/배포 권리를 뜻하지 않음. 공식 가이드와 최근 업데이트 사이 실제 설치 환경 차이 확인 필요. Twitch/OBS 등은 비교 사례이며 선택하지 않음. 현재 문서 수준에서 실제 게임 이벤트 API/ABI 지원이나 불가능을 확정하지 않는다.

다음: R01 — 사용자 환경의 정확한 빌드/플랫폼·권리 확인 및 후보 표본 목록 고정, DDX/로더/접근성 사례의 릴리스·라이선스·자동 활성화/통신/쓰기 정책 비교. 병렬로 R03 mock 시험 fixture·수용 기준 설계 가능. 자료·시험 환경·사용자 승인 없이는 바이너리 취득/실행/설치/외부 연결 진행 금지. 기존 G14/D06 OPEN 및 BL-R04 PARTIAL/BL-R05 82/16, RISK-IDENTITY/LOC2/LOADORDER/RUNTIME/SAVE/WRITE/PACKAGE, RIGHTS OPEN 유지.
