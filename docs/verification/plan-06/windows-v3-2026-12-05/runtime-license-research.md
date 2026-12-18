# TV3-03 Spine Runtime 및 권리 조사

조사일 2026-12-05 KST. 외부 Runtime 설치·소스 복사·제품 통합·배포·조건 동의는 수행하지 않았다. 소스는 커넥터로 읽어 기능 존재만 조사했다. 아래 후보는 실행 호환성 PASS가 아니다.

| 입력 버전 | 정확한 Runtime 근거 | 실제 입력/실행 | 판정 |
| --- | --- | --- | --- |
| 2.1.25 | 공식 repository commit 검색에서 정확한 대응을 찾지 못함. 동일 2.1 계열이라는 이유로 특정 commit 호환성을 확정하지 않음 | 버전 확인된 표본 없음, NOT_RUN | 추가 입력 필요 / 미확인 |
| 2.1.27 | 공식 저장소 issue #882에 c31b2e4를 과거 2.1.27용 후보로 지목한 기록. 커넥터로 전체 SHA c31b2e4344f1196c0225355332d38a05e6f7bfd9 확인 | 설치 게임의 411개 header 재확인. Body/Runtime 로드·재생 NOT_RUN | 후보 확보 / 실행·권리 미확인 |

정확한 tag는 확보하지 못했다. 날짜/이름만으로 임의 tag를 만들지 않는다. Runtime의 major/minor와 export 버전을 맞추라는 공식 설명은 현행 원칙이며, 오래된 개별 binary 표본의 호환성을 대체하지 않는다. [공식 Versioning](https://esotericsoftware.com/spine-versioning), [역사적 후보 기록](https://github.com/EsotericSoftware/spine-runtimes/issues/882), [고정 commit](https://github.com/EsotericSoftware/spine-runtimes/commit/c31b2e4344f1196c0225355332d38a05e6f7bfd9).

후보의 spine-libgdx SkeletonBinary.java를 읽어 readSkeletonData, mesh/skinned mesh, region UV, IK constraint 및 Animation reader의 존재를 확인했다. Java/libGDX 기반 후보이며 libGDX 및 desktop backend 의존성이 필요하다. 이것은 실제 게임 Skeleton Body/UV/Mesh/IK/Animation을 올바르게 복원했다는 증거가 아니다. C reader 후보 경로 조회는 실패했고 C/Python/JavaScript 중 어느 것을 제품에 채택할지는 확정하지 않았다. 코드 복사본을 산출물에 포함하지 않는다. [고정 Binary reader](https://github.com/EsotericSoftware/spine-runtimes/blob/c31b2e4344f1196c0225355332d38a05e6f7bfd9/spine-libgdx/spine-libgdx/src/com/esotericsoftware/spine/SkeletonBinary.java).

PySide6 직접 연동은 별도 native adapter 또는 독립 해석·렌더링 경로가 필요할 수 있다. Java/libGDX 코드를 QWebEngine JavaScript에 그대로 넣을 수는 없다. JavaScript 후보를 선택하더라도 정확한 binary reader, texture/atlas loader, WebGL 지원, bridge·리소스 해제 시험을 따로 확보해야 한다. 현재 QWebEngine 일반 데스크톱 환경부터 미검증이다. 공용 FX 후보41개, 로컬 Action120행/참조302개 및 atlas 예외5개·leper texture 미확인을 재사용한다. Skin attachment/slot/공용 FX의 실제 engine binding은 UNKNOWN이다. [공식 구조 설명](https://esotericsoftware.com/spine-runtime-architecture).

## 과거 LICENSE와 현행 조건의 구분

고정 commit의 LICENSE는 Spine Runtimes Software License Version2.3이고 Git blob815ec1ca1b67987b978c7e9100b24444ba0e8682이다. 개인/내부 사용과, 수정·신규 애플리케이션 개발에 대한 별도 허락을 구분하며 재배포 시 조건을 포함하도록 한다. 개인 검증이라는 명칭만으로 신규 adapter 개발·통합까지 허가됐다고 판단하지 않는다. [당시 LICENSE](https://github.com/EsotericSoftware/spine-runtimes/blob/c31b2e4344f1196c0225355332d38a05e6f7bfd9/LICENSE).

현재 공식 Editor 계약 §2는 통합·수정 시점의 유효 라이선스, 제품의 주된 추가 기능, 배포 시 notice 등의 조건을 둔다. Trial은 §2의 Editor 라이선스로 간주되지 않는다. Exhibit A는 2026-11-14 갱신/이전판 대체라고 표시되어 있고, 개발자 라이선스 경로와 사용자별 라이선스 경로를 구분한다. 과거 commit에 어느 계약이 어떤 범위로 적용되는지는 자동 확정하지 않는다. 구매/동의/권리 해제는 사용자 결정 및 필요 시 공급자 확인 사항이다. [현행 계약과 Exhibit A](https://esotericsoftware.com/spine-editor-license).

개인 실행, 제품 통합, 제품 배포를 각각 승인 범위로 분리한다. 사용자의 보유 라이선스/조건 적용 확인 없이 구매·동의·외부 코드 도입은 진행하지 않는다. 재개 입력: 2.1.25 표본 지문, 선택 Runtime 전체 commit, 당시/현행 조건 적용에 대한 확인, adapter 개발 및 배포 범위. RES-AC08/TV-D08 및 RISK-RUNTIME은 미해제, 제품 AC/TV NOT_RUN.


## 후속 게시 안내

사용자가 승인한 후속 비식별 증거 게시 사본. 원문의 게시/commit/Notion 변경 없음 또는 미승인 표시는 기술 검증 종료 당시 상태이며 이번 후속 게시를 포함하지 않는다. 원본 및 local_source_sha256은 로컬 원본 기준, 게시본 SHA256은 evidence-sha256.txt 기준이다. 비식별 source는 보관용이며 이 형태로 재실행하지 않았다. 위험7개 OPEN, 제품 AC/TV NOT_RUN, PLAN-06-10 미완료 및 쓰기/Export 게이트 유지. 큰 배열이 ordered_array_parts 객체이면 parts를 순서대로 연결한다. Notion 전체 스냅샷은 source-catalog.json의 원문 URL로 확인한다.
