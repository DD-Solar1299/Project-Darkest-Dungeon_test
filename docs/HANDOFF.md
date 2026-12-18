# ENV-04 감사 인계

Viewer의 감사 문서 브랜치는 `chore/env-04-codex-review`다. 2026-12-03 KST에 확인한 기준은 Viewer main `c41a9adb7faf9d1c6921ed5b86ad15f25725bb28`, feature/backend-scaffold `84ee914451e8c6d71c6439a2d83cf993318cb752`, 참조 Source-code main `ab7b2553bb513b2f93c8451bd10dc541cc3262fb`다.

- [ENV-04](audit/ENV-04.md)에 저장소·브랜치, Python·JavaScript 45개 및 Viewer 파일의 정의 행, 정적 호출, 파일 I/O, 테스트 명령·결과와 CI 로그를 기록했다.
- [REUSE-MATRIX](audit/REUSE-MATRIX.md)에 코드 위치로 식별한 18개 후보를 기록했다. 공식 REF-01~18 번호 대응과 제3자 배포 조건은 미검증이다.
- [SDD-TRACEABILITY](audit/SDD-TRACEABILITY.md)에 읽을 수 있었던 Review 상태의 Notion 기준선 및 연결 원문을 반영했다. 행은 요구사항 영역 수준이며 개별 ID 수락의 전수 검증은 남아 있다.

## 재검토에 필요한 사실

1. `backend/discovery/source_discovery.py::SourceDiscovery`의 등록과 `backend/parser/loader.py::FileLoader`의 읽기를 제외하면 핵심 파이프라인에 스텁이 많다. Viewer main 9/9는 모델 5개와 스텁 4개다. feature는 수집 0개였다.
2. Source-code의 DDTools 설치 탐색은 15/15, SkinPacker 전체는 77/77 통과했다. 효과검색기는 Debian에서 백엔드 25/26, GUI 0/4였다. Linux에서 Windows 전용 `subprocess.STARTUPINFO`를 사용할 수 없었고 GUI에는 X 디스플레이가 없었다. 참조 [Windows CI](https://github.com/DD-Solar1299/Project-Darkest-Dungeon_Source-code/actions/runs/47021847439)에서는 백엔드 26/26, GUI 3/4였으며 좁은 화면 탐색 콜백이 시간 내 완료되지 않았다.
3. DDTools `assets.py::Catalog`와 효과검색기 `indexer.py::Index`의 휴리스틱은 출처를 보존하는 확정 관계 계약과 다르다. SkinPacker `core/builder.py::SkinPackBuilder.build/recover_incomplete`는 게임의 mods 쪽에 쓰므로 Viewer 원본 보호 경계를 충족하지 않는다.
4. 실물 Spine·Atlas, DSON 프로필, loc2 및 Localization, DD1 로드 순서·패키지 인식, 원본 해시, Workspace 강제 종료·복구는 미검증이다. 테스트는 격리된 커밋 아카이브와 임시 fixture에서 실행했다.

이번 작업에서 감사 문서만 작성했다. 원본 프로그램, 참조 저장소, 게임·모드 및 main에는 변경을 가하지 않았다. ENV-05는 시작하지 않았다.
