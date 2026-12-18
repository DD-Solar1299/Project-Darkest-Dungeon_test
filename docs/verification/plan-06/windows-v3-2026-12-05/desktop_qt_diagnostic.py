# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
"""Run only with verified project Python in a normal Windows desktop.
No Chromium sandbox disabling, external runtime, network, game or Save access.
One stage per process; supervisor records exit code and captures process resources.
"""
import argparse,json,os,pathlib,sys,time,subprocess,importlib.metadata
def log(event,**kw):print(json.dumps({'time':time.time(),'event':event,**kw}),flush=True)
def child(stage,iterations):
    log('before_import');import PySide6
    from PySide6.QtCore import QTimer,qVersion,QCoreApplication,QEvent
    from PySide6.QtWidgets import QApplication,QWidget
    log('after_import',pyside=PySide6.__version__,qt=qVersion(),platform=os.environ.get('QT_QPA_PLATFORM','default'))
    log('before_QApplication');app=QApplication([]);log('after_QApplication',platform_name=app.platformName(),qt_environment={k:os.environ.get(k) for k in ['QT_QPA_PLATFORM','QT_OPENGL','QTWEBENGINE_CHROMIUM_FLAGS','QT_QUICK_BACKEND']})
    if stage==1:
        log('before_widget');w=QWidget();w.show();log('after_widget');QTimer.singleShot(100,w.close);QTimer.singleShot(200,app.quit);app.exec();log('after_event_loop');return
    log('before_WebEngine_import');from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWebEngineCore import qWebEngineVersion,qWebEngineChromiumVersion
    log('after_WebEngine_import',webengine=qWebEngineVersion(),chromium=qWebEngineChromiumVersion())
    done=[0];current=[]
    def finish_view():
        v=current.pop();log('before_close');v.close();log('after_close');log('before_deleteLater');v.deleteLater();log('after_deleteLater')
        QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete);log('after_deferred_delete');done[0]+=1
        if stage>=7 and done[0]<iterations:QTimer.singleShot(100,start)
        else:app.quit()
    def loaded(ok):
        log('after_load',ok=ok,iteration=done[0])
        if not ok:app.exit(3);return
        if stage>=4:
            log('before_javascript');current[-1].page().runJavaScript('1+1',javascript)
        else:QTimer.singleShot(50,finish_view)
    def javascript(value):
        log('after_javascript',value=value)
        if value!=2:app.exit(4);return
        if stage>=5:
            log('before_webgl');current[-1].page().runJavaScript("!!document.createElement('canvas').getContext('webgl')",webgl)
        else:QTimer.singleShot(50,finish_view)
    def webgl(value):log('after_webgl',context=value);QTimer.singleShot(50,finish_view)
    def start():
        log('before_view',iteration=done[0]);v=QWebEngineView();current.append(v);log('after_view');v.show()
        if stage==2:QTimer.singleShot(100,finish_view);return
        v.loadFinished.connect(loaded);log('before_setHtml');v.setHtml('<!doctype html><meta charset="utf-8"><title>local diagnostic</title><p>PLAN-06</p>');log('after_setHtml')
    QTimer.singleShot(0,start);QTimer.singleShot(15000,lambda:app.exit(124));rc=app.exec();log('after_event_loop',rc=rc,completed=done[0]);sys.exit(rc)
def main():
    p=argparse.ArgumentParser();p.add_argument('--child',type=int);p.add_argument('--iterations',type=int,default=5);p.add_argument('--out',type=pathlib.Path);p.add_argument('--software',action='store_true');p.add_argument('--software-approved',action='store_true');a=p.parse_args()
    forbidden=['QTWEBENGINE_DISABLE_SANDBOX']
    if any(os.environ.get(k) for k in forbidden) or '--no-sandbox' in os.environ.get('QTWEBENGINE_CHROMIUM_FLAGS',''):raise SystemExit('Sandbox disabling environment rejected')
    if a.software and not a.software_approved:raise SystemExit('Separate software rendering approval required')
    if a.child:child(a.child,a.iterations);return
    if not a.out:raise SystemExit('--out must name a new isolated output folder')
    a.out.mkdir(parents=True,exist_ok=False);env=os.environ.copy()
    if a.software:env['QT_OPENGL']='software';env['QTWEBENGINE_CHROMIUM_FLAGS']='--disable-gpu'
    results=[]
    for stage in range(1,9):
        t=time.time();proc=subprocess.Popen([sys.executable,str(pathlib.Path(__file__).resolve()),'--child',str(stage),'--iterations',str(a.iterations)],stdout=(a.out/f'stage-{stage}.jsonl').open('w'),stderr=(a.out/f'stage-{stage}.stderr.log').open('w'),env=env)
        samples=[]
        while proc.poll() is None and time.time()-t<25:
            # Native counters for host and descendants. No command lines or unrelated processes are retained.
            command=f"$all=Get-CimInstance Win32_Process; $ids=@({proc.pid}); 1..3 | ForEach-Object {{ $ids+=@($all | Where-Object {{ $ids -contains $_.ParentProcessId }} | Select-Object -ExpandProperty ProcessId) }}; $all | Where-Object {{ $ids -contains $_.ProcessId }} | ForEach-Object {{ $p=Get-Process -Id $_.ProcessId -ErrorAction SilentlyContinue; [pscustomobject]@{{pid=$_.ProcessId;parent=$_.ParentProcessId;name=$_.Name;role=if($_.CommandLine -match '--type=([^ ]+)'){{$Matches[1]}}else{{'host'}};working_set=$p.WorkingSet64;private_bytes=$p.PrivateMemorySize64;cpu=$p.CPU;handles=$p.HandleCount}} }} | ConvertTo-Json -Compress"
            try:
                q=subprocess.run(['powershell','-NoProfile','-Command',command],capture_output=True,text=True,timeout=10);samples.append({'elapsed':time.time()-t,'exit':q.returncode,'counters':q.stdout.strip(),'stderr':q.stderr})
            except subprocess.TimeoutExpired:samples.append({'elapsed':time.time()-t,'error':'native resource query timeout'})
            time.sleep(.2)
        if proc.poll() is None:proc.kill();proc.wait();timed=True
        else:timed=False
        results.append({'stage':stage,'exit_code':proc.returncode,'hex':hex(proc.returncode&0xffffffff),'timeout':timed,'resource_samples':samples})
    (a.out/'supervisor.json').write_text(json.dumps({'software_attempt':a.software,'qt_environment':{k:env.get(k) for k in ['QT_QPA_PLATFORM','QT_OPENGL','QTWEBENGINE_CHROMIUM_FLAGS','QT_QUICK_BACKEND']},'results':results},indent=2),encoding='utf-8')
if __name__=='__main__':main()
