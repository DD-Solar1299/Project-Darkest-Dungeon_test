# DEIDENTIFIED ARCHIVAL SOURCE: replace <GAME_ROOT>, <LOCAL_REPO>, <GIT_EXE> locally before use.
# This copy was not rerun; original executed script remains local.
"""Assemble reports from recorded observations. Does not rerun probes."""
import collections,hashlib,json,pathlib,re
R=pathlib.Path(__file__).resolve().parent
def load(n):return json.loads((R/n).read_text(encoding='utf-8-sig'))
o=load('observations-final.json');a=load('asset-observations.json');perf=load('performance-observations.json')
rows={}
for line in (R/'references/bundle/PLAN-06-UNIFIED-CODEX-VERIFICATION.md').read_text(encoding='utf-8').splitlines():
    m=re.match(r'\| (U-\d+) \| (.*?) \| (.*?) \|',line)
    if m:rows[m[1]]=(m[2],m[3])
rows['U-01']=('COMMON / 환경 및 입력','OS/도구/파일시스템/commit/build/권한/입력 지문/자료 범위 확인')
P='제품 효과 경계가 로컬 checkout에 구현되어 있지 않음. 제품 AC/TV NOT_RUN. 구현 승인과 검증 가능한 서비스·fixture 확보 후 재시험.'
S='사용자가 지정한 게임 종료 후 테스트 Save 복사본과 게임 화면 대조 자료 없음. 활성 Save를 열거나 복사하지 않았음.'
G='사용자 통제 격리 게임 설치/프로필과 별도 실행·설정 변경 승인 없음. 게임·매니저 실행 및 설치/활성화/업로드 미수행.'
L='정확한 Spine runtime/decoder 버전 및 사용 권리, 검증 가능한 독립 실행 환경 없음. 외부 코드 도입 안 함.'
cases=[]
def add(u,label,status,scope,actual,need='',evidence=None):
    ref,expected=rows[u];n=sum(c['group_id']==u for c in cases)+1
    risks=['RISK-'+x for x in re.findall(r'\b(?:IDENTITY|WRITE|RUNTIME|SAVE|LOC2|LOADORDER|PACKAGE)\b',ref)]
    if u=='U-01':risks=['RISK-'+x for x in ['IDENTITY','WRITE','RUNTIME','SAVE','LOC2','LOADORDER','PACKAGE']]
    cases.append({'case_id':f'{u}.{n:02}','group_id':u,'risk_ids':risks,'related_tv_ac_requirement_ids_verbatim':ref,'case':label,'execution_scope':scope,'environment_ref':'environment','input_fingerprint_ref':'observations-final.json#/input_integrity; asset-observations.json#/inputs; protected/snapshot hashes in diagnostics','command_ref':'reproduction','expected_group_contract':expected,'actual':actual,'status':status,'original_integrity':'All actually-read input hashes equal before/after; unaccessed originals and active Save not claimed fully hashed. See integrity.','last_good_integrity':'Independent fixture hashes recorded where applicable; product last good unavailable.','errors_and_limits':need,'additional_conditions':need or '제품 AC 및 위험 해제와 별도 판정.','evidence':evidence or ['observations-final.json'],'product_acceptance':'NOT_RUN'})
add('U-01','환경·Git·NTFS·입력','PARTIAL','actual_environment','Windows 11 build 26300 AMD64 / Python 3.14.10 / SQLite 3.50.4 / PySide6 6.11.3 / pytest 9.2.0 / NTFS. Steam buildid 27064903. Git head/status 전후 동일.','GPU/WebGL·DLC 활성 상태·manager launcher 정확 버전 미확인. API 파일 버전은 executable-versions.json 참조.')
add('U-01','기존 자료 14개 pinned Git blob 무결성','PASS','static_reference_integrity','14/14 Git blob SHA-1 일치, 파일별 SHA256 별도 기록. 기존 결과를 재실행/승격하지 않음.','ZIP 자체 미확보. 텍스트 bundle 14개에 한정.')
for label in ['source UUID/type/id/location/context 분리','재시작/재스캔/순서/cache 재생성','명시 이동/복제/모호 이동','반복 정의/누락 DataID UNKNOWN','level 복합 키/가짜 ID 금지']:
    add('U-02',label,'BLOCKED','product_not_executable',P,P)
for label in ['삭제 tombstone','backup/restore','즐겨찾기와 Workspace 원본 링크','백업 이후 변경 유실 안내']:
    add('U-03',label,'BLOCKED','product_not_executable',P,P)
for boundary in ['Workspace','Export']:
    for label in ['보호 루트 겹침','traversal','절대 경로','UNC','device','예약명','ADS','case collision','파일-폴더 충돌','symlink','junction/reparse','hardlink','중간 디렉터리 교체','경쟁 접근/handle parent identity']:
        add('U-04',boundary+' / '+label,'BLOCKED','product_not_executable',P,('독립 hardlink 생성도 WinError 5로 거부됨. ' if label=='hardlink' else '')+P)
for label in ['D05 신규 acquisition 후 RO','별도 Workspace commit','기존 overwrite 거부','등록 실패 재시도/중복 방지','source/record/index/workspace revision 분리']:
    add('U-05',label,'BLOCKED','product_not_executable',P,P)
for boundary in ['Workspace','직접 Export','Mod Builder','MCP']:
    for label in ['stale revision','scope','만료','fingerprint','ruleset','payload','의존성','목적지','기존 출력 지문','승인 replay','operation_id 재실행']:
        add('U-06',boundary+' / '+label,'BLOCKED','product_not_executable',P,P)
for x in o['diagnostics']['snapshot_process_exit']:
    add('U-07','독립 snapshot '+x['checkpoint'],'PASS' if x['pass'] else 'FAIL','synthetic_fixture_actual_windows_process_exit',f"자식 os._exit(17); 공개 pointer={x['expected']}; 두 파일 일치; 이전 old hash 불변; pointer 두 번 조회 동일.",'협력적 checkpoint 자가 종료이며 외부 강제 kill/전원 장애 아님. journal 내구성·오류 복구 알고리즘·서비스 통합 미증명.')
for label in ['실제 제품 복구/멱등','journal/pointer/manifest 손상·불일치 RO','디렉터리 flush/전원 장애 내구성']:
    add('U-07',label,'BLOCKED','not_run',P if '제품' in label else '독립 probe에서 미구현/미실행.',P+' 독립 VM/가상 디스크 및 별도 전원 장애 승인 필요.')
for x in o['diagnostics']['actual_share_lock_errors']:
    add('U-08',x['boundary']+' 실제 share-denial 교체 오류','PASS' if x['pass'] else 'FAIL','synthetic_fixture_actual_os_error',f"CreateFileW handle 유지 중 os.replace WinError {x.get('winerror')}; last-good SHA256 전후 동일.",'WinError 5 관측; share-denial 외 sandbox 영향 배제 못함. ACL 오류나 디스크 가득 참 증거가 아님.')
for label in ['실제 격리 ACL 실패','실제 ENOSPC','pointer 응답 유실','백업 실패/dirty 보존/불명 RO','별도 오류 주입 매트릭스']:
    add('U-08',label,'BLOCKED','not_run','안전한 제한 볼륨/ACL 시험 환경 또는 실제 서비스 없음. 시스템 볼륨 고갈/ACL 변경 안 함.',P+' 격리 제한 볼륨/최소 ACL fixture 확보.')
x=o['diagnostics']['writer_lock'];add('U-09','별도 writer 경쟁/해제','PASS' if x['pass'] else 'FAIL','synthetic_fixture_actual_windows_lock','경쟁 자식 errno 13; 정상 해제 후 자식 획득 성공.','msvcrt byte-range lock 한정; 제품 writer/비정상 종료/reader lease 아님.')
for label in ['writer 종료 후 회수','reader lease 유지 중 GC','해제 뒤 허용 대상만 정리']:
    add('U-09',label,'BLOCKED','not_run',P,P)
for label in ['autosave OFF/dirty','저장 중 새 generation','stale base','backup 5/10/20/OFF','restore 새 revision','보호 참조/멱등 recovery']:
    add('U-10',label,'BLOCKED','not_run',P,P)
for label in ['commit 후 index 실패/stale 표시','재시작/rebuild','재요청 중복 등록 방지']:
    add('U-11',label,'BLOCKED','not_run',P,P)
for boundary in ['직접','MCP']:
    for label in ['SAVE_BLOCK','EXPORT_BLOCK','가상 build 파일/registry 불변']:
        add('U-12',boundary+' / '+label,'BLOCKED','not_run',P,P)
add('U-12','소/중/대 독립 I/O 관측','PARTIAL','synthetic_fixture_actual_windows_io',json.dumps(perf['measurements'],ensure_ascii=False),'승인된 대표 workload/성능 기준 없음. GUI/CPU/GPU/handle/RSS 미측정. 복사+SHA256 시간이며 durable snapshot 엔진 성능 아님.',['performance-observations.json'])
add('U-13','실제 2.1.27 헤더','PASS','actual_file_static','411/411 header version 2.1.27; header parse 오류 0.','body parse와 재생을 증명하지 않음.')
for label in ['2.1.25 표본/body','2.1.27 animation 이름/길이/bone/slot/IK/mesh/attachment','미지원·절단 body 거부']:
    add('U-13',label,'BLOCKED','not_run',L,L+' 2.1.25 입력 미확보.')
add('U-14','15 클래스 motion/performer FX 참조','PASS','actual_file_static','120 motion 및 97 performer FX의 이름 기반 local skel/atlas 후보 쌍을 확인.','Action→실제 animation→선택 skin의 semantic binding은 UNKNOWN.')
add('U-14','공용 FX 41개 참조 후보','PARTIAL','actual_file_static','41개 blood_splatter/mark_target 비로컬 참조. 실제 fx 하위에서 두 토큰 각각 skel/atlas/PNG 발견.','최초 이름 검색은 *.sprite.<token> 관례에 맞지 않아 후보 0. 추가 조사로 리소스 존재 확인; 엔진 binding/배치·동기화 UNKNOWN.',['observations-final.json','asset-observations.json'])
add('U-14','PNG decode/atlas 사각형/5개 크기 불일치','PARTIAL','actual_qt_png_decode_and_static','PNG 1443개 QImage decode 성공/오류 0. atlas 411개/region 3805개; 후보 1127쌍/region 11452회 검사. 기존 불일치 5건 재현, 이 후보들의 사각형 범위 이탈 0.','UV/mesh/offset 및 실제 재생 비교 미실행. 기존 ZIP과 설치본은 입력 집합이 달라 건수 차이를 회귀로 단정하지 않음.',['asset-observations.json'])
add('U-14','leper hew/비표준 폴더','PARTIAL','actual_file_static','leper.sprite.hew 본체 역할 PNG 후보 없음; fx 동명 대체 안 함. 비표준 新建文件夹 표본 미확보/자동 등록 안 함.','원래 heroes.zip/비표준 폴더 출처 확보 및 실제 binding 필요.',['asset-observations.json'])
for label in ['실제 Spine 렌더','PNG-only/shared/custom','다중 page/누락/오류','play/pause/stop/reset/loop/speed/seek/step','skin switch/bone','FX timing/placement/sync','flip/pan/zoom/시간별 screenshot','재생과 병합 독립 판정']:
    add('U-15',label,'BLOCKED','not_run',L,L)
add('U-16','Windows QWebEngineView import','PASS','actual_environment_import','PySide6 6.11.3 QWebEngineView import 성공.','view 생성/GPU/WebGL/software fallback·Spine 실행 증거 아님.',['asset-observations.json'])
for label in ['GPU/WebGL/software fallback','반복 load/release/view 전환/종료','GPU/CPU/memory/handle 관측','정확 runtime 라이선스/버전']:
    add('U-16',label,'BLOCKED','not_run',L,L)
for u,labels in [('U-17',['실제 signature/DSON 전체 decode','64B header/Meta1/Meta2/data/context type','손상 offset/count/string/중복/타입/버전/자원 제한','decoder 권리']),('U-18',['roster 경로/identity/class hash 화면 대조','다중 출처/hash 충돌/미등록 UNKNOWN','scan revision과 Save snapshot']),('U-19',['현재 보유/중복 제거','사망/해고/과거/미확인','실패 안내/필터 해제','가상 HeroBuild 분리']),('U-20',['슬롯 전환','stale/부분/쓰기 중 snapshot','읽기 실패/잘못된 경로','원본 해시/MCP 기본 제외'])]:
    for label in labels:add(u,label,'BLOCKED','not_run',S,S+' '+L)
add('U-21','실제 LOC/LOC2 header 지문','PARTIAL','actual_file_static','설치 localization 내 27개 .loc/.loc2 파일 크기/header hex/u32 관측.','offset/hash/value-list/flags 의미 및 지원 플랫폼·구버전 조합 미검증. Header 숫자를 semantic 판정하지 않음.')
for label in ['hash 알고리즘/XML key/group/ordinal 대조','중복/충돌/미복원 후보 보존','무변경 byte-copy와 실제 roundtrip','선택 수정 외 raw/flags/hash/group/순서 보존','unknown gap/tail/alias 수정 차단','손상 LOC2 fallback 거부']:
    add('U-21',label,'BLOCKED','not_run','검증된 decoder/compiler 및 제품 적용 경계 없음.','버전별 형식 계약/입력 쌍/독립 구현 또는 권리 확인된 도구 필요.')
add('U-22','실제 XML UTF8/토큰/cardinality 관측','PARTIAL','actual_file_static','XML 10개 strict UTF8 및 ElementTree 분석; language별 entries/중복 ID/printf/개행/CDATA/entity 횟수 기록.','정규식은 토큰 validator 아님. binary 색상/제어바이트·추가 문법·복수대사 의미·언어 cardinality 수락 기준 미확정.')
for label in ['binary 색상/제어바이트','job/source fingerprint/범위/중복/버전/토큰 gate','실패 초안 유지','UI/game fallback 분리','참조 버전 갱신 실패 보존/승인 번역 유지']:
    add('U-22',label,'BLOCKED','not_run',P,P+' 실제 포맷/구·신버전 쌍 필요.')
for label in ['공식 compiler 버전/격리 실행','no-op/선택 수정 왕복','게임 색상/변수/개행/복수대사','언어/legacy/build별 차이/게임용 차단']:
    add('U-23',label,'BLOCKED','not_run','탐색 범위 내 localization.exe 미발견. compiler 실행 안 함. '+G,'해당 build compiler·의존성·권리 및 격리 경로 확인. '+G)
for profile in ['A만','B만','A 위 B 아래','B 위 A 아래','둘 다 비활성']:
    for label in ['동일 경로','다른 파일 동일 ID: 영웅','기벽','장신구','버프','언어/키/복수대사/LOC·LOC2·XML','DLC on/off/불명·manifest']:
        add('U-24',profile+' / '+label,'BLOCKED','not_run',G,G)
for label in ['공식 매니저 승인 프로필 복사본','활성/순서/내보내기/가져오기 대조','탐색·화면·계획·실제 순서·winner 분리']:
    add('U-25',label,'BLOCKED','not_run',G,G+' 승인된 프로필 복사본 필요. V1/V2/V3 변경 없음.')
add('U-26','실제 sample_project/Workshop schema 관측','PARTIAL','actual_file_static','공식 sample_project.xml root=project 및 표본 project.xml 필드 이름 관측. 값/계정 경로는 보고서에 복사하지 않음.','최소 필수 필드/최신 manager 수락 규칙 미확정; sample은 구형 uploader 표본. 로컬 mods에서 project/modfiles 표본 없음.')
add('U-26','실제 modfiles path-size 후보 검사','PARTIAL','actual_file_static','4개 manifest 크기 불일치 1/47/1/0; 셋째 표본 누락 파일 2. 셋째/넷째 modfiles self-reference 있음.','path+decimal-size 가설 하의 관측. 정상 인식 모드로 확인되지 않은 읽기 표본; 게임 동작/무시 규칙 추론 금지.',['asset-observations.json'])
for label in ['필수 누락/손상/중복 title/ID','신규 vs 업데이트','case/공백/한글/추가/중복/동일 크기 변조','metadata 포함/제외/self-reference 엔진 효과']:
    add('U-26',label,'BLOCKED','not_run',G,G+' 격리 패키지·공식 schema 필요. 기존 Workshop ID 재사용/발급 제외.')
for label in ['영웅 최소 패키지','스킨 최소 패키지','효과 최소 패키지','번역 최소 패키지','파일/레코드 선택 경계','Base/외부/내부/선택 의존','누락/불명/충돌/버전/DLC/FX/texture/순환','U06/U12 최종 승인 연계']:
    add('U-27',label,'BLOCKED','not_run','완전 패키지 입력/검증된 의존성 규칙/서비스 없음. 자동 복사·winner 선택 안 함.',P+' '+G)
add('U-28','비어 있지 않은 디렉터리 os.replace 관측','PASS','synthetic_fixture_actual_windows_api','os.replace(new, existing nonempty old) WinError 5; old hash 불변.','기대는 OS 동작 관측. 원자적 폴더 게시/복구 성공을 의미하지 않음. sandbox 영향도 배제 못함.')
for label in ['신규 출력 staging→검증→publish→재조회','기존 출력 교체/백업','copy/publish 전후 외부 강제 종료','이전 정상 출력 보호/멱등 복구','U04/U06/U08 실제 게이트 연결']:
    add('U-28',label,'BLOCKED','not_run','제품 안전 게이트 미검증; 독립 OS 관측 이외 게시 시험 중단.',P)
for label in ['정상/불완전 파일 생성','공식 매니저 목록 인식','사용자 수동 활성화','실제 게임 적용']:
    add('U-29',label,'BLOCKED','not_run',G,G)

groups=[]
for i in range(1,30):
    u=f'U-{i:02}';cs=[c for c in cases if c['group_id']==u];ss=[c['status'] for c in cs]
    status='FAIL' if 'FAIL' in ss else ('PASS' if all(s=='PASS' for s in ss) else 'PARTIAL' if any(s in ['PASS','PARTIAL'] for s in ss) else 'BLOCKED')
    groups.append({'id':u,'status':status,'related_ids':rows[u][0],'expected':rows[u][1],'case_ids':[c['case_id'] for c in cs]})
integrity={'read_inputs_probe':len(o['input_integrity']),'read_inputs_assets':len(a['inputs']),'all_read_hashes_unchanged':all(x['unchanged'] for x in o['input_integrity']) and all(x['sha256_before']==x['sha256_after'] for x in a['inputs']),'game_path_size_inventory_unchanged':o['game_path_inventory_unchanged'],'protected_fixture_unchanged':o['protected_fixture']['unchanged'],'git_unchanged':o['environment']['git_before']==o['environment']['git_after'],'scope_limit':'Read subset SHA256 only; game full inventory checks paths and sizes, not all content hashes. Workshop full inventory/active Save hash not collected. No original writes attempted.'}
commands=['<VERIFIED_VENV_PYTHON> -B probe.py | Out-File -Encoding utf8 observations-final.json','<VERIFIED_VENV_PYTHON> -B asset_probe.py | Out-File -Encoding utf8 asset-observations.json','<VERIFIED_VENV_PYTHON> -B performance_probe.py | Out-File -Encoding utf8 performance-observations.json','<VERIFIED_VENV_PYTHON> -B finalize.py -> JSON report envelope; PowerShell writes new report/results files']
result={'schema_version':1,'task':'PLAN-06','date_kst':'2026-12-05','pinned_reference_commit':'409907c871ab31c83f9f4fb6dc8794089aef8bf4','environment':o['environment'],'reproduction':{'commands':commands,'steps':['원본 위치를 로컬에서 확인하고 스크립트 상수와 일치 확인','새 검증 폴더에 references/probe scripts 준비; 기존 산출물 덮어쓰지 않음','기존 검증 venv 사용; 의존성 설치 없음','probe fixture는 OS sandbox temp에 매번 새로 생성; PowerShell이 결과를 로컬 폴더로 저장','실행 로그/JSON과 입력 전후 해시 대조; 게임·Save·manager 실행 금지']},'integrity':integrity,'groups':groups,'cases':cases,'counts':{'groups':dict(collections.Counter(g['status'] for g in groups)),'cases':dict(collections.Counter(c['status'] for c in cases))},'risks':[{'id':'RISK-'+n,'status':'OPEN','product_ac':'NOT_RUN'} for n in ['IDENTITY','WRITE','RUNTIME','SAVE','LOC2','LOADORDER','PACKAGE']],'plan_06_10':'NOT_COMPLETED','product_implementation':'NOT_PERFORMED','external_state_changes':'NONE','screenshots':'NOT_RUN: no game/Spine rendering was performed; no visual success claimed','evidence_files':['observations-final.json','asset-observations.json','performance-observations.json','executable-versions.json','references/bundle/','probe.py','asset_probe.py','performance_probe.py','execution.log','probe-stderr.log','probe-final-stderr.log','asset-stderr.log','performance-stderr.log']}
report=['# PLAN-06 통합 기술 검증 보고서','', '2026-12-05 KST. 기술 검증 수행 범위의 반환 보고서. **7개 위험 모두 OPEN / 제품 AC·TV NOT_RUN / PLAN-06-10 보류.**','', '## 판정과 환경','',f"U-01~29: {result['counts']['groups']}. 독립 하위 사례 {len(cases)}개: {result['counts']['cases']}. 그룹 PASS 0이며 독립 진단 PASS를 제품 통과로 승격하지 않았다.",'', 'Windows 11 10.0.26300 AMD64, NTFS, Python 3.14.10, SQLite 3.50.4, PySide6 6.11.3, pytest 9.2.0. 게임 Steam buildid 27064903. 로컬 branch chore/sdd-v1-environment, HEAD c5086a6ff21a96d7f8d4763c77a6007b1b754643. 전후 HEAD/status 동일. Manager Desktop 파일 버전 0.9.22.0; launcher 버전 리소스 없음. 실행하지 않았다. DLC 설치 경로 존재와 실제 활성 상태는 구분했다.','', '## 기준·승인 계약 확인','', '현재 GitHub AGENTS.md, 로컬 checkout AGENTS.md, ENV-06/07, Notion baseline·PLAN-06·PLAN-06-09·PLAN-02-08·PLAN-03-10을 확인했다. 로컬 AGENTS와 GitHub는 환경 진행 상태 문구가 다르나 본 시험은 최신 Notion/실행 요청서 및 원본 RO 규칙을 적용한다. 설계 보완은 검토 대기이며 승인 상태를 변경하지 않았다. 참조 GitHub commit 409907c871ab31c83f9f4fb6dc8794089aef8bf4 텍스트 14개 Git blob 해시 14/14 일치. 기존 Linux/합성 결과는 이력이다. 기존 스크립트는 실행하지 않았다.','', '## IDENTITY 및 WRITE 공통 안전성','', '로컬 checkout에서 identity_map·승인 경계·journal 복구·Export/Mod Builder/MCP 서비스가 실행 가능하게 구현되어 있지 않다. 기존 stub을 제품 시험으로 사용하지 않았다. 6 checkpoint 자식 프로세스 os._exit(17) 독립 시험에서 pointer 공개값과 두 파일 세대가 일치했고 이전 old 지문이 유지됐다. 정상 pointer를 두 번 읽은 것으로 멱등 recovery를 주장하지 않는다. 외부 kill·전원 장애·journal 손상 복구는 미실행이다.','', '실제 Windows byte-range 잠금은 경쟁 자식 획득을 차단하고 정상 해제 후 획득을 허용했다. Workspace/Export 역할 fixture 각각 CreateFileW handle 유지 중 교체는 WinError 5였고 last-good hash는 불변이었다. ACL/ENOSPC 시험과 구분한다. hardlink 생성은 WinError 5로 BLOCKED. 중간 경로 race·handle identity·junction 등의 효과 경계는 검증되지 않았다. 비어 있지 않은 폴더 전체 os.replace도 WinError 5였다. sandbox 영향이 있을 수 있어 Windows 일반 보장으로 확대하지 않는다.','', '## RUNTIME 및 SAVE','', '실제 설치 heroes에서 skeleton 411개 2.1.27 헤더, 15 클래스 motion 120/performer FX 97의 이름 기반 쌍을 재확인했다. 실제 animation 이름·길이/body/UV/mesh/재생은 미검증이다. 공용 blood_splatter/mark_target 각각 fx 하위 실제 skel/atlas/PNG가 발견되어 이전 41개 비로컬 참조의 리소스 후보를 보강했다. 엔진 binding/동기화는 UNKNOWN이다.','', 'Qt로 PNG 1,443개 decode 성공, 오류 0. atlas 411개/region 3,805개, 후보 1,127쌍/사각형 11,452회 검사. bounty_hunter attack_axe A/B/C 771×536 선언 대 785×536 및 grave_robber fade/throw C 593×480 대 593×479 불일치 5건 재현, 해당 사각형 이탈 0. leper hew 본체 역할 PNG 후보 미발견. FX 대체 및 자동 수정 안 함. ZIP과 설치본의 표본 범위 차이로 총건수가 다르며 회귀로 단정하지 않는다. QWebEngineView import 성공만 확인했으며 GPU/WebGL/fallback/실제 렌더는 미실행이다.','', '승인된 게임 종료 후 테스트 Save 복사본이 없어 U-17~20 BLOCKED. 활성 Save 본문·캐릭터명·계정 값 수집/복사/해시/외부 저장 없음. 합성 DSON을 실제 decode로 대체하지 않았다.','', '## LOC2 및 LOADORDER','', '실제 LOC/LOC2 27개 header 지문과 XML 10개 UTF8·언어별 entry/중복 ID/토큰·개행·CDATA/entity 통계를 기록했다. binary 구조/offset/hash/flags 의미, 색상, 선택 수정 roundtrip, 구·신버전 대응과 import gate는 미검증이다. 탐색 범위 내 localization.exe 미발견. 공식 compiler는 실행하지 않았다. 사용자 통제 격리 게임/프로필이 없어 U-23~25의 게임·매니저 동작은 BLOCKED이며 guide 기대값을 winner로 기록하지 않았다.','', '## PACKAGE','', '공식 sample_project.xml 및 Workshop metadata 표본을 읽어 root/필드 이름만 기록했다. 필수 field나 최신 manager schema로 확정하지 않는다. 로컬 mods에서는 project/modfiles 표본을 찾지 못했다. Workshop 표본은 정상 게임 인식이 확인되지 않은 로컬 읽기 표본이다.','', '4개 modfiles.txt의 path+decimal-size 가설 검사에서 크기 불일치가 각각 1/47/1/0건, 셋째 표본에 누락 파일 2개가 있었다. 셋째와 넷째 표본은 modfiles self-reference를 포함한다. 수정된 로컬 상태/manifest 자체 포함/엔진 무시 여부를 구분할 자료가 없으므로 게임 오류나 모드 인식 실패로 확정하지 않는다. 공개 게시/안전 교체·필수 의존성/실제 인식·활성화·적용은 BLOCKED다.','', '## 오류·무결성·실행 한계','', f"원본 읽기 집합: 기본 probe {len(o['input_integrity'])}회 파일 항목, asset probe {len(a['inputs'])}회(중복 포함). 두 집합 모두 before/after SHA256 동일. 전체 게임은 path/size inventory 동일. 전체 게임·Workshop 콘텐츠 전수 SHA나 활성 Save 지문을 확보했다는 주장은 하지 않는다. 합성 RO fixture 및 기존 정상 snapshot 지문 불변. Git 변경 없음.",'', 'Python의 workspace 신규 폴더 생성은 WinError 2로 실패했고 검토된 sandbox escalation 실행에서도 동일했다. 자동 승인 거절은 없었다. 시스템 설정/관리자 권한을 변경하지 않고 계약이 허용한 OS sandbox temp로 fixture를 옮겼다. PowerShell로 로컬 결과를 저장했다. 첫 재시도는 hardlink WinError 5에서 중단되어 최종 재실행에 예외 기록을 추가했다. 실패 로그는 보존했다. Get-Volume CIM 접근 불가로 GetVolumeInformationW에서 NTFS를 확인했다. PATH git 부재로 설치된 절대 경로 git을 사용했다.','', '소/중/대 bounded 합성 I/O 수치는 performance-observations.json에 있다. probe가 선택한 10/100/1000개 파일로 대표 workload·제품 성능 기준이 아니다. tracemalloc은 RSS가 아니며 GUI·CPU·GPU·handle은 미측정이다. 실제 화면을 재생하지 않아 screenshot 증거는 생성하지 않았다.','', '## 재현','', '검증된 기존 venv 사용, 신규 의존성 설치 없음. 각 실행은 새 OS temp fixture를 사용하고 원본 경로는 읽기만 한다. 실행 전 로컬 경로 상수를 확인하며 산출물은 새 목적지에 저장한다. 결과는 실행 시점의 파일 상태에 의존한다.','', '```powershell',*commands,'```','', '## U-01~29 결과','', '| 그룹 | 상태 | 기존 연결 |','|---|---|---|']
report.extend(f"| {g['id']} | {g['status']} | {g['related_ids']} |" for g in groups)
report+=['','각 하위 사례의 위험/TV/AC/요구사항, 원문 기대값, 관측, 실행 범위, 재현 참조, 무결성, 오류·한계 및 추가 조건은 verification-results.json cases에 있다. 원시 입력 지문은 observations-final.json과 asset-observations.json에 있다. evidence-sha256.txt는 산출물 지문이며 게임 원문을 포함하지 않는다.','', '## 재검토 및 설계 보완 필요 사항','', '- IDENTITY: 권위 identity_map·tombstone·move/clone·backup reference를 실제 서비스에서 입증해야 한다. bytes hash는 identity로 충분하지 않다.','- WRITE: Windows 경로/handle race·독립 승인 경계·손상 복구·ACL/제한 볼륨·reader lease/GC·autosave/index/retention은 미해결. pointer 교체와 directory 게시, 파일과 SQLite commit을 구분하는 기존 계약을 유지한다.','- RUNTIME: 후보 이름 검색 관례가 공용 FX에 적용되지 않는 사례를 확인했다. 실제 body parse/skin binding/UV/mesh/render·정확 runtime 권리가 필요하다.','- SAVE: 명시 선택된 일관 복사본과 게임 화면 대조·권리 확인된 decoder가 필요하다.','- LOC2: 원본 보존·hash/group/ordinal·unknown 영역 의미와 실제 compiler roundtrip/게임 표시가 필요하다.','- LOADORDER: 타입/언어/경로별 A/B 활성화 매트릭스·DLC·실제 profile 증거가 필요하다.','- PACKAGE: sample과 최신 schema를 구분하고 self-reference·stale size·누락의 엔진 정책을 실증해야 한다. 안전 게시와 실제 네 단계 인식 결과를 별도로 검증해야 한다.','', '새 요구사항/설계 변경은 확정하지 않았다. 위험별 OPEN 유지, 해제 0/7. 실제 제품 코드 구현, 기존 원본·설정 수정, manager/compiler/게임 실행, commit/push/merge, PLAN-06-10 완료 처리를 하지 않았다.']
print(json.dumps({'results':result,'report':'\n'.join(report)+'\n'},ensure_ascii=True))
