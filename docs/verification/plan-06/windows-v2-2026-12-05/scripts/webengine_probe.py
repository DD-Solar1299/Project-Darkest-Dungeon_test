# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
"""Local data URL only, no external runtime or network; normal GPU configuration."""
import ctypes,json,os,pathlib,sys,tempfile,time
print('stage:before_qt_import',file=sys.stderr,flush=True)
from PySide6 import __version__
from PySide6.QtCore import QTimer,QEventLoop,QCoreApplication,QEvent
from PySide6.QtWidgets import QApplication
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineProfile
print('stage:imports_ok',file=sys.stderr,flush=True)
app=QApplication([])
print('stage:qapplication_created',file=sys.stderr,flush=True)
rows=[];live=[]
kernel=ctypes.WinDLL('kernel32',use_last_error=True)
kernel.GetCurrentProcess.restype=ctypes.c_void_p
kernel.GetProcessHandleCount.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint32)]
class PMC(ctypes.Structure):
    _fields_=[('cb',ctypes.c_uint32),('PageFaultCount',ctypes.c_uint32),('PeakWorkingSetSize',ctypes.c_size_t),('WorkingSetSize',ctypes.c_size_t),('QuotaPeakPagedPoolUsage',ctypes.c_size_t),('QuotaPagedPoolUsage',ctypes.c_size_t),('QuotaPeakNonPagedPoolUsage',ctypes.c_size_t),('QuotaNonPagedPoolUsage',ctypes.c_size_t),('PagefileUsage',ctypes.c_size_t),('PeakPagefileUsage',ctypes.c_size_t)]
psapi=ctypes.WinDLL('psapi',use_last_error=True);psapi.GetProcessMemoryInfo.argtypes=[ctypes.c_void_p,ctypes.POINTER(PMC),ctypes.c_uint32]
def usage():
    p=kernel.GetCurrentProcess();h=ctypes.c_uint32();m=PMC();m.cb=ctypes.sizeof(m)
    hok=kernel.GetProcessHandleCount(p,ctypes.byref(h));mok=psapi.GetProcessMemoryInfo(p,ctypes.byref(m),ctypes.sizeof(m))
    return {'handles':h.value if hok else None,'working_set':m.WorkingSetSize if mok else None,'peak_working_set':m.PeakWorkingSetSize if mok else None,'scope':'Qt host process only; renderer/GPU child processes excluded'}
baseline=usage()
script="""(()=>{let c=document.createElement('canvas');let gl=c.getContext('webgl2')||c.getContext('webgl');if(!gl)return {available:false};let e=gl.getExtension('WEBGL_debug_renderer_info');return {available:true,version:gl.getParameter(gl.VERSION),renderer:gl.getParameter(gl.RENDERER),vendor:gl.getParameter(gl.VENDOR),unmasked:e?gl.getParameter(e.UNMASKED_RENDERER_WEBGL):null};})()"""
def iterate(i):
    print('stage:creating_view:'+str(i),file=sys.stderr,flush=True)
    before=usage();v=QWebEngineView();live.append(v);loop=QEventLoop();loaded=[];destroyed=[]
    print('stage:view_created:'+str(i),file=sys.stderr,flush=True)
    v.loadFinished.connect(lambda ok:(loaded.append(ok),loop.quit()));v.destroyed.connect(lambda:destroyed.append(True));v.setHtml('<html><body><canvas id="c"></canvas>independent probe</body></html>');v.resize(320,240);v.show();QTimer.singleShot(12000,loop.quit);loop.exec()
    js=[];jl=QEventLoop()
    if loaded and loaded[0]:v.page().runJavaScript('JSON.stringify('+script+')',lambda r:(js.append(r),jl.quit()));QTimer.singleShot(10000,jl.quit);jl.exec()
    v.close();v.deleteLater();live.remove(v);QCoreApplication.sendPostedEvents(None,QEvent.DeferredDelete);app.processEvents()
    rows.append({'iteration':i,'load_results':loaded,'webgl':json.loads(js[0]) if js and js[0] else None,'destroyed_signal_count':len(destroyed),'before':before,'after':usage()})
for i in range(5):iterate(i)
out={'PySide6':__version__,'profile_off_the_record':QWebEngineProfile.defaultProfile().isOffTheRecord(),'baseline':baseline,'iterations':rows,'final':usage(),'normal_gpu_flags':{k:v for k,v in os.environ.items() if k.startswith('QTWEBENGINE') or k.startswith('QT_OPENGL')},'Spine_runtime_loaded':False,'product_acceptance':'NOT_RUN','limits':'Five iterations only; no leak-free claim or renderer-process total memory metric'}
print(json.dumps(out,ensure_ascii=True),flush=True)
