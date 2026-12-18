# 오픈소스 라이선스 및 활용 결정 v0.1

2026-12-09 KST / USER_APPROVED_REFERENCE_ADOPTION / INTEGRATION_PENDING. 사용자 명시 지시: MIT 라이선스 확인·Notion 저장, 해당 오픈소스 사용. 아래는 프로젝트 연구/도입 대상 선택이며 새 의존성 설치, 제품 구현, 기존 승인 SDD/AC/TV 변경, main 병합 및 실제 배포 완료를 의미하지 않는다.

## 1. MIT 및 배포·후원
[OSI MIT 라이선스](https://opensource.org/license/mit) 원문 확인. 사용·복제·수정·결합·배포·재라이선스·판매 허용. 복제본 또는 상당 부분의 배포 시 원본 저작권과 MIT 허가/면책 전문 유지. 소스 비공개/자체 코드 컴파일·난독화·암호화와 자발적 후원은 MIT 자체에서 금지하지 않음. 자체 암호화는 복제 방지를 보장하지 않는다. 원본 라이선스/고지를 암호화하여 사용자에게 숨기거나 MIT 코드에 대한 제3자의 원 권리를 제거하지 않는다. 라이선스 적용 대상이 아닌 자산·상표·다른 의존성에는 해당 허가가 확대되지 않는다.

[Red Hook 공식 On Mod Creation](https://www.darkestdungeon.com/contact/) 본문 확인. 모드 배포의 비공식 표시/책임 및 저작권·상표 고지, 공식 제품 오인 금지, 모드 상업적 수익화 금지, 모드 콘텐츠에 유료 접근 제한을 두지 않는 후원 허용. 독립 도구에 대한 동일 정책 적용 범위는 명확하지 않음. 무료 배포 + 자발적 후원 + 게임/모더 원본 자산 미포함을 권장 운영안으로 기록(후원 시스템 실제 개설 및 프로그램 암호화 구현 승인 아님). 유료 기능/후원자 전용 모드 등은 별도 권리 검토. 이는 법률 자문이나 배포 적법성 최종 확인 아님.

## 2. 채택 대상과 실제 라이선스 원문 확인
세 저장소 LICENSE 원문을 GitHub connector로 직접 조회. LICENSE blob SHA는 원문 식별자이며 소스 코드 전체 commit pin이 아니다.

| MR | 저장소 | 라이선스 / 저작권 | LICENSE blob SHA | 채택 및 사용 범위 |
| --- | --- | --- | --- | --- |
| MR-29 | [Darkest Stagecoach](https://github.com/LeoVen/darkest-stagecoach) | MIT, Copyright (c) 2021 Leonardo Vencovsky | 27a36388f4f88be67d8f2b0c496d85b341bdb210 | 채택. root_finder, mod_reader, parser, xml_parser, mod_parser 등의 파일 탐색·구조화·현지화 연결 참고 및 필요한 코드 포팅 검토. 기존 영웅 스킨 독립 구현 원칙 유지 |
| MR-30 | [darkest-editor](https://github.com/awlsn/darkest-editor) | MIT, Copyright (c) 2020 awlsn | 7e0b4402802a6f926c2572b6cae1b0ac9fed5e8d | 채택. trinket/Buff 모델·편집 검증·UI 흐름, GR06/04 및 생성 규격과 비교. 기존 Workspace/Export 책임 유지 |
| MR-15 | [robojumper/DarkestDungeonSaveEditor](https://github.com/robojumper/DarkestDungeonSaveEditor) | MIT, Copyright (c) 2018 robojumper | 168011a273827ab425a239dee92a4af795895827 | 채택. DSON 읽기/구조 해석 및 검증 후보. 중복 필드 손실과 타입 추론 한계 보완 필요. Save 쓰기 금지 유지 |

원문 확인 경로: Stagecoach main/LICENSE, darkest-editor master/LICENSE, robojumper master/LICENSE. README의 MIT 표시만이 아니라 원문 확인 완료. 소스 전체 파일별 권리, 적용 commit, 포함 자산, 전이 의존성 및 취약점은 아직 미검토. robojumper README는 Apache-2.0 GSON/Google API/Jackson, MIT BuildConfig, Modified BSD RSyntaxTextArea 등 별도 라이선스 표기. 배포 대상만 선별하여 정확 버전/고지 의무 확인.

| 다른 도구 | 처분 |
| --- | --- |
| [darkest-parser](https://github.com/syrinka/darkest-parser), [DDMT](https://github.com/IlyaKhml/DDMT) | 명시 라이선스 미확인. 문서/기능 참고, 독립 구현만. 직접 복사·번들 보류 |
| [Class Creator](https://github.com/Koella1337/Darkest_Dungeon_Class_Creator) | 자체 이용·수정·재배포 허가에 대한 기존 확인 기록, 적용 파일/상업 이용 조건 재검토 전 직접 도입 보류. README의 .info 자동 생성은 계획 기능, 구현 완료로 정정하지 않음 |
| [BzhChara Save Editor](https://github.com/BzhChara/darkest_dungeon_save_editor) | GPL-3.0-or-later. 문서와 독립 도구 참고; 폐쇄형 제품에 코드 직접 결합은 보류. 별도 배포하더라도 GPL 의무를 준수해야 하며 단순 프로세스 분리만으로 모든 법률 문제 해결 아님 |

## 3. 프로젝트 자체 라이선스와 암호화 제약
main LICENSE blob fdddb29aa445bf3d6a5d843d6dd77e10a9f99657 확인: [Unlicense](https://opensource.org/license/unlicense). 기존 공개 코드에 부여된 권리는 암호화나 이후 라이선스 변경만으로 소멸하지 않음. 향후 자체 비공개 코드 정책은 기여자 권리/기존 라이선스 및 배포 이력 검토 후 별도 결정. 현재 LICENSE 변경 없음.
main pyproject.toml blob 80e87e31809168744f4f4aa4783e03630d0371d1: Python 3.14, gui PySide6==6.11.3. [Qt for Python](https://doc.qt.io/qtforpython-6.11/) 및 [Qt LGPL 의무](https://www.qt.io/development/open-source-lgpl-obligations) 확인. LGPL 사용 시 라이브러리 교체·재연결과 해당 수정 디버깅을 위한 역공학 허용, 고지 및 해당 소스 제공 의무 등 준수. 전체 단일 암호화 EXE가 조건을 충족한다고 단정하지 않음. GPL 전용 모듈·Qt 내 제3자 구성요소/배포 방식 검토 필요. 상용 라이선스는 별도 계약.
[Spine 런타임 라이선스](https://esotericsoftware.com/spine-runtimes-license) 및 FMOD 도구/자산 권리 역시 MIT와 별개.
기존 AGENTS.md blob c4657efdec9d202ace7226d7fcf36c91876f24a8: 참조 저장소 런타임 의존성 아님, 스킨 독립 구현, 기타 재사용 라이선스 확인, 새 의존성 별도 승인, 원본/Save RO. 사용자 사용 지시는 참조 채택 및 검증된 선택적 재사용 방향으로 해석. 무단 의존성 추가·기존 기술/권한 변경 금지.

## 4. 적용 순서
1. 세 대상의 정확 source commit 및 LICENSE blob, 사용 파일 목록/파일별 고지·자산권리·전이 의존성 고정.
2. 기존 코드·승인 요구사항/AC와 기능별 차이 분석. Stagecoach 파서/탐색과 기존 V1 파서, darkest-editor 편집과 GR/TQ, robojumper DSON과 A06 대조. 현행 Python 구조에 맞는 최소 포팅 또는 독립 구현 결정. 직접 도입이 필요한 라이브러리는 별도 검증/승인.
3. 필요한 코드만 작업 브랜치에서 적용, 합성 fixture 및 기존 검증 기반으로 테스트. 출처/버전/수정 내용 기록, 원본 RO 및 Workspace/Export 게이트 유지.
4. 배포 전 THIRD_PARTY_NOTICES.txt + licenses/ 원문(저작권·MIT 전문 포함), About 라이선스 접근 경로, 실제 배포 SBOM/의존성 버전·권리 감사 및 Qt 배포 검증. 파일명은 권장안이며 제품 구현 완료 아님.
5. 실제 채택 코드와 배포 고지 일치 검수, 별도 사용자 승인 후 병합/배포. 현재 제품 코드/의존성/라이선스 파일 변경 0.

## 5. 새 사용자 제공 자료 MR-34/35 확보
MR-34 Sherin 자료로 제공된 drive-download-20261209T002720Z-1-001.zip: 30027349 bytes, SHA256 7a3958c6f4c9356a369eb5c3287cdcdd78c8635fda5a3c04d68b8d9bf453da22. 외부 ZIP 81파일(39880942 bytes uncompressed), CRC 정상. Dungeon Template58, Blank files11, Template Files3, raid_settings/rules_guide, Map_Maker xlsx2, Fix_Transparency.tpproj, bank 등. 내부 ZIP3 CRC 정상: Mod Starter Pack2, DD_Scripts13 VBS, Fmod_Bank_Tools17(2 EXE/9 DLL/5 TXT/1 config). 파일 목록/CRC 검토만, 스크립트/바이너리 실행0, 생성 템플릿의 실제 작동/권리 미확인. 게임/모더 자산을 공개 저장소에 복제하지 않음.
MR-35 Darkest Dungeon FMOD tutorial.docx: 672960 bytes, SHA256 2a674223b51ee505a9700a0a3fb76438ca3115969179e6c9aebde0dc2bb56000, 152문단/인라인 이미지16. 텍스트 확인: Studio1.06.07 제작자 권장, 신규 event → bank → audio/secondary_banks → .campaign.load_order.json/.campaign.guid_overrides.json → event_id/GUID 연결, mode ID 접미사 및 퀘스트/발소리 참고. 이미지16 별도 검증 안 함, 2026 최신 지원·FMOD 라이선스·외부 설치 파일 안전성·실제 재생 검증 없음. 이전 MR34/35 미확보를 사용자 제공본 확보로 갱신. 외부 원본 Revision 동일성 미확인. 두 실제 원본 [개인 Library](https://chatgpt.com/library/d/6b1844a7ba9c8191b32b9674c9c60c08) 저장 완료, Project source 자동 추가 및 Notion 직접 파일 첨부 아님. V4-2 후속 상세 분석 및 GR/생성 규격/오디오 자료에 연결.

출처·연구 범위: [공식 자료 Master](https://app.notion.com/p/430c68f5db4c81c39322ea88209e460a), [생성 규격](https://app.notion.com/p/430c68f5db4c814daceec23df4348b12), [BM Master](https://app.notion.com/p/42ec68f5db4c818a8a6fc1bd58ad316c). 기존 02~06 단계 및 기술 게이트 불변.