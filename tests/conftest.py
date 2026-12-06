import os, threading, functools, base64
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import pytest
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
MODE=os.environ.get('THREE_MODE','real')
TARGET=os.environ.get('LAB_TARGET','candidate')
PROBE='''
window.__probe={state:()=>({trial,bad,revealed,choice,history:JSON.parse(JSON.stringify(history)),angle,dist,t:window.__lastT,views:views.map(v=>({segments:[v.ball.geometry.parameters.widthSegments,v.ball.geometry.parameters.heightSegments],roughness:v.ball.material.roughness,shadow:v.ball.castShadow,distance:Math.hypot(v.camera.position.x,v.camera.position.z),height:v.ball.position.y,x:v.ball.position.x,boxColors:v.group.children.slice(1).map(o=>o.material.color.getHex()),color:v.ball.material.color.getHex(),cover:v.host.querySelector('.cover').style.display==='block',objectCount:v.group.children.length,camera:v.camera.position.toArray()}))}),setTime:t=>{window.__fixedT=t},trace:()=>window.__trace};
window.__trace=[];
'''
def instrument(s):
    assert s.count('next(true);requestAnimationFrame(render);')==1
    s=s.replace('next(true);requestAnimationFrame(render);',PROBE+'next(true);requestAnimationFrame(render);')
    s=s.replace('const t=(now-t0)/1000;', 'const t=window.__fixedT??(now-t0)/1000;window.__lastT=t;')
    if TARGET=='candidate':
        needle='const start=performance.now();v.renderer.render(v.scene,v.camera);'
        assert s.count(needle)==1
        s=s.replace(needle,needle+'window.__trace.push({block:b.index,side,frame:b.rendered});')
    return s
@pytest.fixture(scope='session')
def base_url():
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self,*a):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)))
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    yield f'http://127.0.0.1:{server.server_port}'
    server.shutdown();server.server_close();thread.join()
@pytest.fixture(scope='session')
def browser():
    with sync_playwright() as pw:
        kwargs={'headless':True,'args':['--no-sandbox','--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']}
        if os.environ.get('CHROMIUM_PATH'):kwargs['executable_path']=os.environ['CHROMIUM_PATH']
        browser=pw.chromium.launch(**kwargs);yield browser;browser.close()
@pytest.fixture
def page(browser,base_url,tmp_path):
    context=browser.new_context(viewport={'width':1100,'height':850},device_scale_factor=1,accept_downloads=True)
    page=context.new_page(); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.add_init_script('window.__random=.1;Math.random=()=>window.__random;')
    file=ROOT/f'lab.{TARGET}.html'
    page.route('**/'+file.name,lambda r:r.fulfill(content_type='text/html',body=instrument(file.read_text())))
    if MODE=='stub':
        page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js',lambda r:r.fulfill(content_type='application/javascript',headers={'access-control-allow-origin':'*'},body=(ROOT/'fixtures/three-test-double.mjs').read_text()))
    elif os.environ.get('THREE_MODULE'):
        module=Path(os.environ['THREE_MODULE']).resolve()
        def serve_module(r):
            filename=r.request.url.split('/')[-1]; path=module if filename=='three.module.js' else module.parent/filename
            if path.exists():r.fulfill(content_type='application/javascript',headers={'access-control-allow-origin':'*'},body=path.read_text())
            else:r.abort()
        page.route('https://cdn.jsdelivr.net/npm/three@0.170.0/build/**',serve_module)
    if os.environ.get('LAB_OFFLINE')=='1':
        source=instrument(file.read_text())
        if MODE=='stub':
            encoded=base64.b64encode((ROOT/'fixtures/three-test-double.mjs').read_bytes()).decode()
            source=source.replace('https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js','data:text/javascript;base64,'+encoded)
        page.evaluate('window.__random=.1;Math.random=()=>window.__random;')
        page.set_content(source,wait_until='load')
    else:page.goto(base_url+'/'+file.name)
    page.wait_for_function("window.__probe || document.querySelector('#error').textContent",timeout=20000)
    assert not page.locator('#error').inner_text(),page.locator('#error').inner_text()
    page.wait_for_function('window.__lastT!==undefined')
    yield page
    assert not errors,errors
    context.close()
