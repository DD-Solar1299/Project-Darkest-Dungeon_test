# V5 G14-09 — Integrated Static Review and Verification Handoff v0.5

Notion research authority: https://app.notion.com/p/42ec68f5db4c81cf9021f3b407ac131d

## G14-09 — 통합 정적 검수 및 후속 검증 인계 v0.5 (2026-12-07 KST)

STATIC\_INTEGRATION\_REVIEW\_COMPLETE / G14 OPEN\_PLAN\_VERIFY. 사용자 요청: G14-01\~08 결과, 39개 누적 증거, V5 17 TV/V6 14 TV, 7 게이트, V6 D06/D18, 미확보 자료, 잔여 기술 검증 및 CR 판단 통합. 본 연구 단계의 문서 통합 완료만 표시. 실제 게임/DLL/fixture runner/코드 실행·빌드·설치·패치, 실제 Save 쓰기, 계정/서버/기기 연결·송수신·출력·비용·배포 없음. 이번에는 기존 기록의 재조회 및 정적 정합성 확인만 수행했으며 외부 후보의 최신 릴리스 재조사나 새로운 실제 증거 확보는 하지 않았다. V1\~V6 동결 기준선·기존 Master Inventory·제품 코드 변경 없음. V1 개발/A02\~A06 별도 작업 유지.

### 1. 권위 및 증거 무결성

| 연구 기록 | 고정 사본 | 증거 ID 범위 | 행 수 |
| --- | --- | --- | --- |
| v0.1 | [c5f4fdbe](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/c5f4fdbe79c2c0475513c4b800daf5a529c83914/docs/research/V5-G14_Engine_DLL_Verification_Plan_Static_Research_v0.1.md) | E01\~09 | 9 |
| v0.2 | [fea3194e](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/fea3194ec38b45fb34d0d096115abd50ed92a3a2/docs/research/V5-G14_01-04_Static_Analysis_v0.2.md) | E10\~19 | 10 |
| v0.3 | [02870272](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/028702720a68802dd0aba7d98a5e7aacf1eb721d/docs/research/V5-G14_06-08_State_Safety_Analysis_v0.3.md) | E20\~31 | 12 |
| v0.4 | [2f7a5492](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/2f7a549232de25c25993f45343bf3e51155b3a02/docs/research/V5-G14_07_V6_Bridge_External_IO_Analysis_v0.4.md) | E32\~39 | 8 |

Notion 기존 G14 페이지의 E01\~39 39행과 4개 GitHub 고정 사본의 39행을 순서 및 ID 포함 비교: 39/39 일치(자동 갱신 가능 Notion mention 표시명 정규화), 고유 ID 39/39, 누락·중복 0. 고정 소스에 대한 기록 일치이지 제3자 주장/실제 패키지/지원 재검증 아님. E01\~39 번호 유지; 이번 통합 문서에는 신규 증거 번호 부여 없음.

<mention url="https://app.notion.com/p/42ec68f5db4c810987cee2117dcdb27b">SDD-V5-BASELINE-001 — V5 최종 요구사항 기준선 — v1.0</mention> · [V5 고정 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/a7f92fff58cab4aa1d06dd2661123f4dc49c6f9b/docs/architecture/INV-V5-FINAL_Requirements_Baseline_v1.0.json) blob 4c33de77077ecb8383b3c7e21cbdc984ba0fcdf4: 35 REQ/35 AC/17 TV/6 CL, 115관계(D35/C56/R24), 외부 참조17. <mention url="https://app.notion.com/p/42ec68f5db4c818f8b91c0aefd37b154">SDD-V6-BASELINE-001 — V6 최종 요구사항 기준선 — v1.0</mention> · [V6 고정 JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/8c9d96841c8d473ee3717d68a3e1c4d885fa2571/docs/architecture/INV-V6-FINAL_Requirements_Baseline_v1.0.json) blob aee5b0a567be5eb572e466c08b346c5be5eb656f: 24/24/14/7, 133관계(D24/C70/R39). V5/V6 TV ID 및 고정 원문을 재조회하여 아래 31행의 대상 확인. 기존 직접/조건/회귀 관계에 신규 관계 추가/삭제/수정 0; 연구 참조표일 뿐 정규 Traceability 아님.

### 2. 증거 39개 종합 분류 및 중복 처리

| 증거 범위 | 분류/주요 판단 | 증거 수준·중복 처리 |
| --- | --- | --- |
| E01/07/19 | 공식 기존 형식 및 최근 모딩 변경 | 가이드 본문·공식 공지/패치 검색 수준 혼재. E07/19는 업데이트 보강, 최신 상세 명세 미열람. |
| E02/03/10/11/12/15/28/29/30 | Loader 구조·ABI·의존·빌드·활성화 | 동일 main 고정 소스의 재조회/심화. main≠release; P7 이전 버전 호환 미보장, 미확인 build 예외 채택 안 함. |
| E04/13/21 | 런타임 사건/생명주기·관측 | 제작자 보고와 정적 코드. 156행/144 사용 가능/67 수신 보고, 79 미관측/10 후속 항목; 중복 표현·시점 차이. 실제 기능 수/PASS 아님. |
| E05/06/16/17/18 | Blindest UI 관측·쓰기/통신·의존 라이선스 | 같은 고정 commit 및 릴리스 후보. UI 읽기≠구조화 이벤트/렌더 제어, 쓰기/HTTPS 경로 존재. 실제 패키지 및 권리 미검증. |
| E08/09 | 정확한 GFX DLL/BM01\~12 | BLOCKED\_INPUT. 이름·파일·hash·build/실제 패키지 미확보. 대체 후보·공개 설명으로 채우지 않음. |
| E14/20/22/23/24/25/26/27/31 | 개체·Sidecar·Lua·파일 권한/시험 소스 | 정적 구조·설계/제작자 제한 및 시험 소스. S06-R01\~06/S08-R01\~08 검증 공백 보존, 실행 결과 없음. |
| E32/33/34/35 | V5/V6 권위 및 통합 연구 연계 | 프로젝트 승인 정책·기존 연구 재참조. 기술 구현 증거 아님; 통합 R00\~03의 번호 별도. |
| E36/37/38/39 | Twitch/OBS/CloudEvents/MQTT | 공개 규격/공식 문헌. E36/37은 통합 연구 재확인. 메시지/전송 확인≠효과·권한; provider/프로토콜 미선정. |

분류 8행은 모든 E01\~39를 한 번씩 배치. 여러 파일/소스/문헌이 한 E 그룹에 포함되며 반복 조회도 있음. 39개는 증거 기록 수이지 독립 실험/실제 지원 개수가 아니다. DDCore의 후속 [campaign.save](http://campaign.save) 코드와 과거 coverage 목록 불일치, 150 topic U1 모의/156행 과거 표의 분모 차이 유지. v0.3의 Sidecar raid 후속 불일치 및 unavailable write 예외가 v0.2의 초기 로드 설명을 보완; 미확인 상태 사용/추가 쓰기 차단은 우리 설계 제안.

### 3. V5 TV 17개 정적 검수 및 잔여 기술 시험

연구 분류 S=해당 범위에 관련 정적 소스/계약 분석 존재(부분), M=간접 문헌·설계/시험 방법 참고만(실제 기능 근거 부족), B=핵심 표본 부족으로 해당 범위 연구 차단(일부 간접 자료 존재 가능). 범위 전체 검증 완료나 지원 분류 VERIFIED가 아니다. 실행 상태와 차단 원인 독립. 모든 행 NOT\_RUN; 별도 승인된 모의/실제 시험만 실행할 수 있음. 증거 표기 E##는 G14-E##를 뜻한다.

| TV | 정식 범위 | 연구 분류 | 근거 | 확보한 범위 및 한계 | 잔여 증거/시험 | 실행 |
| --- | --- | --- | --- | --- | --- | --- |
| V5-TV-01 | 범위 판정·기존 계약 | S | E01/07/19/32 | 17 기능 단위 5분류 및 기준선 재사용 비교. 최신 공식 기능 세부 미확보. | 공식 변경 명세·동일 빌드 파일 대조 및 지원 분류 검수 | NOT\_RUN |
| V5-TV-02 | 원본·권리·승인 | S | E02/06/18/25/26/28/30/33 | 권리·강제 로드·쓰기 가능성/보호 계약 정적 비교. | 권리·모든 구성 및 승인, 보호 fixture 해시/차단 로그 | NOT\_RUN |
| V5-TV-03 | 실패·격리·비활성화·복구 | S | E22/23/24/27/29/31/33 | 두 세대 복원·실패 경계/테스트 소스; 실제 원복 증거 없음. | 정상 기준·격리·중단/실패/정상 재실행·원본 비교 | NOT\_RUN |
| V5-TV-04 | 엔진 접근·확장 대안 | S | E02/03/10/11/15/16/29/30 | 접근 후보 및 ABI, main과 release 구분. 실제 접근 허용/지원 불명. | 허용 인터페이스·build/패키지/권리·정상 최소 기능 증거 | NOT\_RUN |
| V5-TV-05 | 런타임 읽기 관측 | S | E04/06/13/17/20/21/35 | 이벤트 표 67 수신 보고, 스레드·샘플링/개체 누락; 자체 관측 0. | 독립 기준 사건·승인 세션 로그·누락/중복/순서·원본 불변 | NOT\_RUN |
| V5-TV-06 | 환경·호환성 | S | E10/11/12/15/16/18/29/30 | 빌드 기준·의존·unknown/candidate 차단 차이. | 실제 exe/build/DLC/모드·두 순서/로드·revision 및 실패/회귀 | NOT\_RUN |
| V5-TV-07 | 실시간 대사·문맥 | M | E04/13/17/20/33/35 | 사건·텍스트 관측 참고만. 실제 AI 대사 표시/문맥 실증 없음. | 승인된 표시 경로·발화자/장면·언어/fixture·실제 표시 증거 | NOT\_RUN |
| V5-TV-08 | AI 응답·연결·비용 | M | E25/27/32/33/36/38 | 권한·비밀·지연/결과 계약 참고. AI 호출/비용 실증 없음. | 격리 mock 별도 승인, OFF/응답·취소·비용/실제 호출 별도 | NOT\_RUN |
| V5-TV-09 | 상태·개체·기법 | S | E14/20/21/24/31 | ActorRef와 epoch·수명주기/직렬화 제한. 상태 기법별 효과 미검증. | 정의/개체 식별 및 부여/누적/해제·전환, 개별 기법/조합 | NOT\_RUN |
| V5-TV-10 | 지속성·스토리·캠페인 | S | E14/20/21/22/23/24/26/31 | Sidecar·세대·raid pending/unavailable·공동 거래 없음. | 계정/캠페인·승인 저장 후보·재로드/분기·복구·중복/원본 불변 | NOT\_RUN |
| V5-TV-11 | 통화·가격·주기 | M | E01/19/22/24/34 | 기존 규칙과 상태 후보 참고; 신규 통화/가격·주기 구현 증거 없음. | 통화·가격·생산/투자/세금 기준값·부족/주기·재로드 | NOT\_RUN |
| V5-TV-12 | 거래·시설 일관성 | M | E22/23/24/34 | 공동 원자성 없음; 실제 경제/시설 차감·지급 근거 없음. | 양측(내부 거래의 차감/지급) 결과·재고/실패·복구·소유 | NOT\_RUN |
| V5-TV-13 | 던전 구조·생성 | M | E01/09/13/19/21/22 | 기존 생성과 관측 참고. 런타임 구조 변경 경로 미입증. | 고정/RNG/실제 변경 분리, 위치/경로/목표·부분 실패·복구 | NOT\_RUN |
| V5-TV-14 | 표시·입력·논리 규칙 | B | E06/08/17/19/20 | 정확한 확대 DLL 미확보; UI 읽기≠렌더/입력 변경. | 확대 DLL/동일 build·장면 기준·실제 표시/입력/FX·논리 규칙 불변 | NOT\_RUN |
| V5-TV-15 | 대상별 설정·프리셋 | S | E08/14/20/21/22/24 | 개체·저장 후보와 승인 G11 정책 참고; 실제 프리셋/표시 미검증. | Source/skin/개체/장면·충돌/저장/복원 및 표시 제어 증거 | NOT\_RUN |
| V5-TV-16 | GFX 호환성·회귀 | B | E08/09/15/18/19/29/30 | 정확한 DLL/BM 미확보; 호환성 정책만 부분 확인. | 두 로드 순서·실제 BGM/재생/UI·스킨/FX/환경 및 복원/회귀 | NOT\_RUN |
| V5-TV-17 | 신규 난이도 등록 | B | E01/07/09/19 | 기존 난이도 수치 문서·최신 기능 변경 가능성; 실제 신규 단계 등록 불명. | 난이도 표본/등록·해금·퀘스트/출현/보상·신규/기존 격리 Save | NOT\_RUN |

V5 S 9/M 5/B 3. TV-03 COM/ENG 공유, TV-10 SYS/DUN 공유, TV-16 GFX 회귀 공통은 고유 TV 한 개씩. AC별 직접/조건/회귀 수락 증거는 고정 기준선의 115관계 그대로 적용. TV-07/08의 독립 AI 승인·전송/비용·대사만 경계 유지. GFX-001/002 연구 우선 후보와 003\~010 개별 지원 구분. 새 음향 슬롯·신규 CM 엔진 요구사항 미승인.

### 4. V6 TV 14개 정적 검수 및 의존성

| TV | 정식 범위 | 연구 분류 | 근거 | 확보한 범위 및 한계 | 잔여 증거/시험 | 실행 |
| --- | --- | --- | --- | --- | --- | --- |
| V6-TV-01 | 범위 분류·기존 계약 회귀 | S | E01/19/32/33/35 | V5/기존 기능/V6 차별 범위 정적 분류. | 개별 기능/동일 build 증거와 변경 책임·미지원 구분 | NOT\_RUN |
| V6-TV-02 | 원본·권리·승인·철회 | M | E25/26/28/30/32/33/36 | 권리·승인/철회·최소 데이터 및 모의 후보. | R03 M03/M05/M06; 가짜 권한·비밀·보호 hash, 실제 미승인 차단 | NOT\_RUN |
| V6-TV-03 | 격리·실패·중단·복구·원본 불변 | M | E22/23/24/27/31/33/35 | 격리/실패/복구 조건 설계; 코드 시험 미실행. | R03 M04/M06; 부작용 탐지·결과 불명/중단·보호 fixture | NOT\_RUN |
| V6-TV-04 | 연동 대상·버전·기능 식별 | S | E10/11/15/16/29/32/33 | 후보 레지스트리·DD1 빌드/ABI 및 연결/지원 분리. | R01/R02 및 R03 M01; 대상별 version/capability/권리 재판정 | NOT\_RUN |
| V6-TV-05 | 게임 관측 및 Save 읽기 근거 | S | E04/13/17/20/21/32/35 | 관측 후보·Save 스냅샷/추정 분리; V5 실제 관측 미확보. | R03 M01/M02 먼저, R04 별도 승인 기준 사건·V5 05 | NOT\_RUN |
| V6-TV-06 | 외부 API/Webhook 인증·송수신·기기 입력 | M | E33/36/37/38/39 | 외부 규격/수신·송신 권한 및 전달/효과 분리. | R03 M03/M04/M05, BR07-T03/04/11/12; 실제 I/O 별도 | NOT\_RUN |
| V6-TV-07 | 이벤트 매핑·규칙 미리보기 | M | E33/34/35/38 | 정규화/매핑·조건·미리보기 계약 후보. | R03 M01/M03 및 BR07-T01/02/05; rule revision·부작용 0 | NOT\_RUN |
| V6-TV-08 | 중복·순서·재연결·불명확 결과 | M | E21/23/24/33/36/38/39 | 중복·순서·불명 결과 모델/재전송 문헌. | R03 M03/M04, BR07-T04/05/06; 재실행/보상 금지 | NOT\_RUN |
| V6-TV-09 | 게임 간 교환·권위 상태·충돌 | M | E20/21/22/24/34 | 식별/권위/단방향·충돌 연구 후보; 외부 게임 미선정. | BR07-T02/07; 두 모의 게임·ID/단위/revision/반향 | NOT\_RUN |
| V6-TV-10 | 경제 단위·지급 차감·부분 실패 | M | E22/23/24/34 | Sidecar 원자성 제한과 양측 경제 결과 후보; 실제 양측 API 없음. | BR07-T08; 가상 단위/잔액/차감·지급/부분 실패 | NOT\_RUN |
| V6-TV-11 | 후원 인증·게임 동작 후보 | M | E33/34/36 | Twitch 문헌·후원 의미/보상 분리; 실제 서비스/결제/지급 없음. | BR07-T09; 가상 위조/재전송/취소·보상 미리보기 | NOT\_RUN |
| V6-TV-12 | 방송 오버레이·공개 범위 | M | E33/34/37 | OBS RPC/공개 후보, 실제 표시 미확인. | BR07-T10; 공개 필드·추정 표지·표시 결과/중단 | NOT\_RUN |
| V6-TV-13 | 기기 식별·안전 한도·중단 | M | E33/34/39 | MQTT 전달 특성, 기기별 안전 한도/정지 증거 없음. | BR07-T11; 가상 기기/한도·시간·빈도·정지 불명 차단 | NOT\_RUN |
| V6-TV-14 | 연동 상태·로그·비밀 보호 | M | E17/32/33/36/37 | 업데이트 통신 사례·비밀/권한/감사 후보. | R03 M05/M06, BR07-T10/12; 비밀 표식·상태 구분/Export | NOT\_RUN |

V6 S 3/M 11/B 0. M의 실제 서비스/게임/기기 선정·실증은 별도 차단 조건이며 M은 차단 없음이라는 뜻이 아님. G14-07의 BR07-D01\~12 및 BR07-T01\~12는 참조/시험 후보. V6 자체 모의 설계는 V5 실제 PASS가 선행 필수 아님. 실제 DD1 읽기/동작 경로가 필요한 경우 V5 해당 엔진 관측·식별/상태/권리·호환성 증거 및 승인 필요. 수신/송신/게임 action/기기 출력/비용/보존/배포 독립. V6 133관계의 직접 수락 및 조건/회귀 증거 자동 승계 없음.

### 5. V4 R002 외부 시험 참조 17개

기존 V5 고정 JSON의 시나리오 ID 및 TV 참조 그대로 인계. <mention url="https://app.notion.com/p/42ec68f5db4c81c88020c5b400a1276b">SDD-V5-R002-001 — V4 추가 요구사항 영향 및 V5 반영 — v1.0</mention> · <mention url="https://app.notion.com/p/42ec68f5db4c818a8a6fc1bd58ad316c">BM-V4-THM-001 — 오버홀 비교 표본 확보 및 분석 준비 — v0.1</mention> 원문 대조. THM 10, CM 7은 정규 V5/V6 TV 분모 제외. 미확보 표본의 시험은 BLOCKED\_INPUT 원인/NOT\_RUN 상태; 표본 의존 없는 별도 문서 부분은 연구 가능.

| 외부 시나리오 | 기존 V5 TV 참조 | 잔여 근거 | 상태 |
| --- | --- | --- | --- |
| THM T01 | V5-TV-01, V5-TV-17 | 현행 형식/신규 등록 구분·표본 | BLOCKED\_INPUT / NOT\_RUN |
| THM T02 | V5-TV-01, V5-TV-03, V5-TV-06 | 의도/실제 diff·두 로드/복구 | BLOCKED\_INPUT / NOT\_RUN |
| THM T03 | V5-TV-07, V5-TV-08 | 실시간 대사/번역 실제 표시 및 권한 | BLOCKED\_INPUT / NOT\_RUN |
| THM T04 | V5-TV-09, V5-TV-10, V5-TV-13 | 복합 조건·분기·지속·실제 구조 | BLOCKED\_INPUT / NOT\_RUN |
| THM T05 | V5-TV-06, V5-TV-14, V5-TV-16 | 실제 리소스 경쟁·렌더/음향/로드 | BLOCKED\_INPUT / NOT\_RUN |
| THM T06 | V5-TV-17 | 실제 신규 난이도 등록·해금 | BLOCKED\_INPUT / NOT\_RUN |
| THM T07 | V5-TV-06, V5-TV-10, V5-TV-17 | 필수 DLC/실제 로드 및 신규/기존 시험 Save | BLOCKED\_INPUT / NOT\_RUN |
| THM T08 | V5-TV-02, V5-TV-03, V5-TV-06 | 독립 승인/진행·revision·회귀 근거 | BLOCKED\_INPUT / NOT\_RUN |
| THM T09 | V5-TV-02, V5-TV-03 | 권리/패키지 인식·정상 복구 | BLOCKED\_INPUT / NOT\_RUN |
| THM T10 | V5-TV-03, V5-TV-06 | 기존 V3 PERF 규모별 측정 | BLOCKED\_INPUT / NOT\_RUN |
| CM CT01 | V5-TV-04, V5-TV-16 | 영상 형식/코덱/등록·실제 재생 | BLOCKED\_INPUT / NOT\_RUN |
| CM CT02 | V5-TV-05, V5-TV-10 | 보스 처치/퀘스트 완료·실제 최초 재생/해금 | BLOCKED\_INPUT / NOT\_RUN |
| CM CT03 | V5-TV-14, V5-TV-16 | 자막/폰트/리소스·재생/표시 | BLOCKED\_INPUT / NOT\_RUN |
| CM CT04 | V5-TV-04, V5-TV-05, V5-TV-10 | 회고록 등록/교체·정상 해금/재감상 | BLOCKED\_INPUT / NOT\_RUN |
| CM CT05 | V5-TV-10 | 격리 Save 재진입/정상 저장/재로드 | BLOCKED\_INPUT / NOT\_RUN |
| CM CT06 | V5-TV-06, V5-TV-16 | 실제 두 로드 순서 및 normal/lore/cheat 회귀 | BLOCKED\_INPUT / NOT\_RUN |
| CM CT07 | V5-TV-02, V5-TV-03 | 권리·출력·복구, 기존 패키지 조건 | BLOCKED\_INPUT / NOT\_RUN |

기존 V4 R001+THM R002+CM R002 8개 개정, 96/96/40 및 G11/G13 정책/범위 종료 유지. CM 기존 형식 V4; 차별 신규 엔진 필요 증거 후에만 독립 범위 CR 검토. 실제 재생/정상 해금·강제 공개 구분.

### 6. 통합 연구 R00\~07과 중복 조정

<mention url="https://app.notion.com/p/42ec68f5db4c81698f0fd34c6f8700aa">RESEARCH-G14-D06-001 — V5·V6 통합 기술 연구 및 선행 증거 — v0.1</mention>와 최신 R01/R02/R03 기록 재조회. 이 문서와 통합 연구의 기록 수를 합산하지 않으며 원래 작업 상태를 덮어쓰지 않는다.

| 통합 연구 | 실제 확인한 현행 상태 | G14 연결 및 다음 처리 |
| --- | --- | --- |
| R00 | 문헌 9개, 계획 8개, 문헌 조사 완료 | E01\~39와 중복 출처 참조, 별도 ID 유지. |
| R01 | <mention url="https://app.notion.com/p/42ec68f5db4c81e3aee4f697503253d1">RESEARCH-G14-D06-R01-001 — 후보 버전·라이선스·빌드·표본 조건 — v0.1</mention>: 후보3, 고정소스4, 표본메타5/asset digest4, 로컬 해시 검증0 | G14-01/02/05/08. Loader tag 0.26/release 0.26fix3, Blindest v1.2.2. DDX main 6417ea9c… 권리 미확인·공식 GitHub 릴리스 없음(조회 당시). 정확한 사용자 빌드/원본 미확보; 메타는 취득/검증 아님. |
| R02 | <mention url="https://app.notion.com/p/42ec68f5db4c813e960bddab00638d7f">RESEARCH-G14-D06-R02-001 — 엔진·이벤트·관측·의존성 정적 분석 — v0.1</mention>: 고정파일18, 사건 매핑9, 위험7 | G14-02/03/04/08. DDX와 DDCore 개발 main 구조화 사건 병렬 후보, Loader 0.26fix3의 DDCore 미완성 경고, U1 수락/패키지 대응 미확인. 동일 E13 coverage 집계 중복 시험 아님. |
| R03 | <mention url="https://app.notion.com/p/42ec68f5db4c81ac8a0adcb6fce3cd43">RESEARCH-G14-D06-R03-001 — Mock Bridge 이벤트·Fixture·검증 설계 — v0.1</mention>: 29 사례/93단계/39 매핑, 정적 형식 51/51 | [고정 fixture JSON](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Viewer/blob/5853310d0779c9a4ac9ce61fc07f7663937fe84c/docs/architecture/RESEARCH-G14-D06-R03-001_Mock_Bridge_Fixture_Contract_v0.1.json) 직접 조회. 기존 TV10(V5 02/03, V6 02\~08/14). G14-T01\~12·BR07-T01\~12 중 중복 M01\~06은 목적·입력·기대·환경 일치 시 동일 검증 기록 참조. V6 09\~13은 R03 기존 TV10 범위 밖, 별도 연구 후보. 51/51은 정적 형식 검수이지 runtime PASS 아님. |
| R04 | BLOCKED — 실제 관측 최소 실증 | G14-04/06/08, G01\~07 관련 게이트 및 별도 실행 승인, 기준 사건 필요. |
| R05 | BLOCKED — DD1 관측→Bridge 실제 경로 | R03 모의 검증과 R04 해당 사건 증거 후 별도 연결/송신 승인. G14-07 및 D06. |
| R06 | 후속 실제 동작/서비스/기기 연구 | G14-06/07, G2G/STR/DEV 및 AI/경제/DUN/GFX 별개 기능 검증; 실제 동작/연결 미승인. |
| R07 | OPEN — 결과 검수/처분 | G14-09 문서 통합과 연결하되 실제 결과 및 위험 처분 미완료. 자동 완료 금지. |

R03 29 사례는 구체화된 설계 후보, G14/BR07 24개 후보와 합산하여 53개 독립 실행 사례로 세지 않는다. S06 6/S08 8개 차이, R02 7개 위험, BR07-D12 참조는 서로 목적/범위가 다르며 중복 가능. 향후 수행 전 case ID·전제·환경·기대·근거의 교차표를 만들고 중복 실행을 줄인다. 이번 단계는 새 runner·스키마 선택·fixture 실행 없음.

### 7. 실행 게이트 7개 및 차단 자료

| 기존 게이트 | 현행 | 해결 조건 |
| --- | --- | --- |
| G14-G01 | BLOCKED\_INPUT / RIGHTS OPEN | 권한 있는 원본/패키지/종속 라이선스·게임/플랫폼 권리, DDX 권리 확인. MIT 본문≠전체 배포 권리. |
| G14-G02 | BLOCKED\_INPUT | 사용자 actual game build/OS/arch/DLC/mod 실제 로드·revision·exe SHA-256, 패키지 local hash/import/ABI. |
| G14-G03 | NOT\_APPROVED | 강제 구성·자동 업데이트/파일/메모리·통신 포함 전체 capability 조사, 별도 권한·대상별 실행 승인. |
| G14-G04 | NOT\_APPROVED / NOT\_RUN | 격리 시험본/합성 fixture, 실제 사용자 Save 제외, 정상 기준·보호 해시·중단/복구 계획 검토 및 승인. |
| G14-G05 | STATIC\_PARTIAL | ActorRef·세대·권위/미확인 차단 계약 검토, 모의/실제 검증 분리. |
| G14-G06 | NOT\_RUN | 실행 전에는 안전 종료/복구 방법 및 검증 계획 승인만 필요. 실제 중단/복구/호환성 결과는 승인된 시험 후 기록; 실행 전 결과 PASS를 요구하는 순환 방지. |
| G14-G07 | NOT\_APPROVED | 해당 실제 시험 별도 사용자 승인. 전송/비용/기기 출력/배포 독립. |

충족 0/7. G06의 계획과 실행 후 결과 구분은 기존 게이트 의미의 명확화 제안이며 실행 허용 완화 아님. 실제 격리 시험 전 G01/G02/G03/G04/G07 및 해당 G05 조건과 복구 계획 충족 필요; 실제 실행 후 G06 결과 검토. R03 순수 합성 mock은 실제 게임·네트워크·장치와 격리, 별도 mock runner/시험 승인 필요. G14 실제 실행 게이트를 모두 통과한 것으로 보지 않음.

| 우선 자료 | 현재 상태 | 확보 대상/활용 |
| --- | --- | --- |
| P1 — 정확한 확대 DLL | BLOCKED\_INPUT | 모드명/공식 배포 URL/권한 있는 압축본·version/hash/build. G14-05, V5 14\~16. |
| P1 — 실제 설치 환경 | BLOCKED\_INPUT | DD1 game version과 Steam BuildID 구분, OS/arch/platform/DLC, exe SHA-256/메타, 모드 순서·실제 로드·revision. 실제 Save/계정 비밀 제외. |
| P1 — 후보 배포물/권리 | PARTIAL\_METADATA | R01 메타5/digest4, 로컬 해시0. 허용된 loader/Blindest/DDX 표본·라이선스/의존성/서명/빌드 대응 확보 전 실제 이용 금지. |
| P2 — BM01\~12 | BLOCKED\_INPUT | 권한 있는 동일 빌드 파일 인벤토리/표본. LLE 1.8.7 및 대체 표본 등 기존 BM 문서 우선순위 재사용; BM12 별도 CM. |
| P2 — 최신 공식 변경 명세 | PARTIAL\_DOCUMENT | E19 세부 명세 및 현행 파일 기능 근거. 기존 모딩 가능 범위 다시 분류. |
| P2 — 관측 기준/로그 및 상태 | BLOCKED\_INPUT | 독립 기준 사건·제작자 원본 로그/환경·허가 격리 fixture/시험 Save 설계; 개인 실제 Save 제공 불필요. |
| P3 — 외부 대상 및 안전 근거 | NOT\_SELECTED | 필요 시 대상 API/서비스·모의 게임/기기 모델/안전 한도·종료 권리. 실제 연결/구매/설치/전송 없음. |

### 8. CR 판단 및 기존 위험 처분

| 판정 대상 | 현행 처분 | 추가 CR 트리거 |
| --- | --- | --- |
| G14 연구 보완 | NO\_CR\_NOW | 현행 COM/ENG/SYS/ECO/DUN/GFX/AI 및 TV 안에서 명시 가능한 시험 상세. 안전 보완/데이터 계약은 후보. 구현 방식 선택·범위 변경은 별도 승인. |
| G11 GFX 정책 | NO\_CR\_NOW | 기존 단일 값 대체/충돌 차단, 기존 메뉴 재사용 유지. 새로운 우선순위/합성/게임 저장/실제 논리 규칙 변경 필요 시 CR. |
| G13 CM/난이도/슬롯 | DEFER\_CR\_PENDING\_EVIDENCE | 기존 파일 방식 신규 지원 확인 또는 기존 범위를 넘어서는 등록/코덱/슬롯·재생·논리 기능 확인 시 영향 검토 후 별도 CR. 신규 ID 지금 추가 금지. |
| Sidecar/Actor/Lua | NO\_CR\_NOW | CL-V5-03/05 범위 내 별도 상태/안전 연구. 원본 Save 쓰기, 새로운 영속 정책/SDK·스크립트·자동 적용 등 승인 계약 변경 시 별도 심의. 실제 사용자 Save RO는 유지. |
| V6 Bridge/외부 서비스 | NO\_CR\_NOW | CL-V6 A안 내 단방향 mock·최소 필드·독립 권한. 지속 감시/상주/자동 동작·양방향 실행·권한/범위/보존 변경은 CR 및 별도 승인. |
| 새 기술/중복 책임 | REVIEW\_IF\_EVIDENCE | 기존 형식으로 충분하다는 실제 근거 또는 기존 버전과 역할 중복 확인 시 책임/관계 영향 검토. 근거 부족 자체를 신규 요구사항으로 변환하지 않음. |

V5 G14 OPEN\_PLAN\_VERIFY; V6 D06 OPEN\_PLAN\_VERIFY(실제 DD1 접근·관측·동작 근거 및 V3 PERF-018 조건부 계측), D18 OPEN\_EVIDENCE\_PLAN\_VERIFY(역사 및 기술/권리 전체). D06은 G14 실제 특정 지원 근거를 조건 참조할 뿐, 전체 V5 G14와 동일 작업이 아님. D18은 G14만 종료되어도 닫을 수 없음. BL-R04 PARTIAL, BL-R05 82/16 및 854 관리 Revision 전수 의미 재감사 미완료 보존. 7 위험 RISK-IDENTITY/LOC2/LOADORDER/RUNTIME/SAVE/WRITE/PACKAGE 및 RIGHTS OPEN; A02\~A06 별도 증거는 동일 조건 확인 후 참조, 자동 승계 없음. G14-09로 기준선/권리/위험 상태 변경 없음.

### 9. 현행 작업 상태 및 인계

| 작업 | 현행 상태 | 잔여 |
| --- | --- | --- |
| G14-01 | STATIC\_PARTIAL | 정확한 DLL/BM01\~12/최신 명세·사용자 build·권리 |
| G14-02 | STATIC\_PARTIAL | release-main/ABI/패키지/의존성·실제 허용 접근 |
| G14-03 | STATIC\_PARTIAL | 현행 파일 방식 기능 비교·분류 보완 |
| G14-04 | STATIC\_PARTIAL | 기준 사건/실제 관측·개체/누락·복구 |
| G14-05 | BLOCKED\_INPUT | 확대 DLL 원본 및 실제 GFX 표시/입력 |
| G14-06 | STATIC\_PARTIAL | 개체·상태/Sidecar·도메인별 실증 |
| G14-07 | STATIC\_PARTIAL | R03 독립 mock 시험 및 외부/게임/기기 독립 증거 |
| G14-08 | STATIC\_PARTIAL | 7 게이트 및 권리/호환/원복 실증 |
| G14-09 | STATIC\_INTEGRATION\_REVIEW\_COMPLETE | 이번 문서 통합 완료. 실제 R07 및 G14/D06/D18 종료 아님. |

다음 권고: ① P1 자료/권리·빌드/정확한 GFX DLL 확보 및 정적 확인(R01/R02, 실행 금지), ② 별도 승인 시 R03 독립 mock runner 시험(가상 데이터만, 외부 연결/실제 게임/장치 부작용 0), ③ 해당 게이트 및 별도 실행 승인 후 R04 최소 관측→R05 실제 Bridge 경로→R06 도메인별 검증, ④ R07 실제 증거 및 위험·CR 최종 처분. 위 우선순위는 AI 연구 제안이며 승인된 REQ 우선순위/구현 일정 변경 아님. 현행 연구 7 STATIC\_PARTIAL, 1 BLOCKED\_INPUT, 1 정적 통합 완료. 31 TV 참조 31/31, 실제 통과 0/31. 외부 R002 17행 별도. 39개 증거 고정 기록 일치. CR 지금 필요 근거 없음; 후속 실증에서 변경 필요성 확인 시 별도 검토. 원본 4종/실제 Save RO, WorkspaceService·명시 Export, A0\~A5 독립, MCP OFF, A16→A13 registry, SAVE\_BLOCK/EXPORT\_BLOCK, 보상 소유·공용 Loot 제한 유지. V1 우선, 기준선/제품 코드/main/타 브랜치 불변.
