import json,math
import pytest
from playwright.sync_api import expect
from conftest import ROOT,MODE,TARGET
DIMS=json.loads((ROOT/'fixtures/dimensions.json').read_text())
EVIDENCE=ROOT/'evidence'/f'{TARGET}-{MODE}';EVIDENCE.mkdir(parents=True,exist_ok=True)
def state(p):return p.evaluate('window.__probe.state()')
def frame(p):p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
def select(p,index,bad):
    p.evaluate('(n)=>window.__random=n',.1 if bad==0 else .9)
    if p.locator('#case').input_value()==str(index):p.locator('#blind').click()
    else:p.locator('#case').select_option(str(index))
    frame(p);assert state(p)['bad']==bad;assert not state(p)['revealed']
def export(p,name):
    with p.expect_download() as download:p.locator('#export').click()
    d=download.value;assert d.suggested_filename=='3dael-trial.json';path=EVIDENCE/(name+'.json');d.save_as(path);return json.loads(path.read_text())
def screenshot(p,name):p.screenshot(path=str(EVIDENCE/(name+'.png')),full_page=True,animations='disabled')
def compare(actual,expected):
    if isinstance(expected,(int,float)) and not isinstance(expected,bool):assert actual==pytest.approx(expected)
    else:assert actual==expected
@pytest.mark.parametrize('d',DIMS,ids=[d['id'] for d in DIMS])
@pytest.mark.parametrize('bad',[0,1],ids=['defect-A','defect-B'])
def test_dimensions(page,d,bad):
    select(page,d['index'],bad);p=page;expect(p.locator('#topic')).to_contain_text(d['name']);expect(p.locator('#requirement')).to_contain_text('Criterion:');expect(p.locator('#protocol')).to_contain_text('Test:')
    expect(p.locator('#name0')).to_have_text('A');expect(p.locator('#name1')).to_have_text('B');assert 'Injected defect:' not in p.locator('#answer').inner_text()
    oracle=d['oracle'];good=1-bad
    if oracle=='color':p.locator('#color').select_option('dc604a');frame(p)
    if oracle in ('motion','trajectory'):
        t=.21 if oracle=='motion' else .6;p.evaluate('(t)=>window.__probe.setTime(t)',t);frame(p);v=state(p)['views']
        if oracle=='motion':
            assert v[good]['x']==pytest.approx(.35*math.sin(2*t));assert v[bad]['x']==pytest.approx(.35*math.sin(2*t)+.22*math.copysign(1,math.sin(25*t)))
            t0=math.pi/25;xs=[]
            for x in (t0-.0001,t0+.0001):
                p.evaluate('(t)=>window.__probe.setTime(t)',x);frame(p);xs.append([v['x'] for v in state(p)['views']])
            assert abs(xs[1][good]-xs[0][good])<.001;assert abs(xs[1][bad]-xs[0][bad])>.4
        else:
            for side,g in ((good,9.81),(bad,3)):
                assert v[side]['height']==pytest.approx(.75+max(0,math.sqrt(2*g*1.27)*t-.5*g*t*t))
            expect(p.locator('#metric0')).to_contain_text('Height:')
    elif oracle=='measurement':
        if TARGET=='candidate':expect(p.locator('#measure')).to_be_visible();expect(p.locator('#metric0')).to_contain_text('Not measured')
        else:expect(p.locator('#metric0')).to_contain_text('Shared p95');assert p.evaluate("document.querySelector('#metric0').textContent===document.querySelector('#metric1').textContent")
    else:
        v=state(p)['views'];compare(v[good][oracle],d['baseline']);compare(v[bad][oracle],d['defect'])
    screenshot(p,f"{d['id']}-defect-{bad}")
    if oracle=='measurement':p.locator('#abstain').click()
    else:p.locator('#voteA' if good==0 else '#voteB').click()
    data=export(p,f"{d['id']}-defect-{bad}");assert data['criterion']==d['id'];assert data['trial']['correct'] is (None if oracle=='measurement' else True);assert data['trial']['defect']==('A' if bad==0 else 'B')
    assert data['environment']['viewport']==[1100,850];assert data['history'][-1]==data['trial'];assert len(data['history'])==1

def test_stale_export(page):
    f=json.loads((ROOT/'fixtures/stale-export.json').read_text());page.locator('#voteB').click();first=export(page,'stale-before');assert first['trial']['correct'] is True
    page.evaluate('window.__random=.9');page.locator('#blind').click();new=export(page,'stale-after');assert len(new['history'])==f['candidate']['historyLength']
    if TARGET=='candidate':assert new['trialId']==first['trialId']+1;assert first['trial']['trialId']==first['trialId']
    assert new['trial'] is None, f"stale judgment: {new['trial']}"

def test_scoring_and_reveal(page):
    p=page;p.locator('#voteA').click();p.locator('#voteB').click();assert len(state(p)['history'])==1;assert state(p)['history'][0]['correct'] is False
    select(p,1,1);p.locator('#reveal').click();p.locator('#voteA').click();assert len(state(p)['history'])==1;assert export(p,'revealed-unjudged')['trial'] is None
    select(p,2,0);p.locator('#abstain').click();select(p,3,1);p.locator('#voteA').click();expect(p.locator('#score')).to_have_text('Recorded trials: 3; correct: 1; inconclusive: 1')
    assert len(export(p,'score-history')['history'])==3

def test_drag_zoom_reset_and_mobile(page):
    p=page;select(p,0,0);before=state(p);box=p.locator('#v0 canvas').bounding_box();x=box['x']+100;y=box['y']+100;p.mouse.move(x,y);p.mouse.down();p.mouse.move(x+100,y,steps=5);p.mouse.up();frame(p);after=state(p);assert after['angle']>before['angle'];assert after['views'][0]['camera']==after['views'][1]['camera'];p.mouse.wheel(0,400);p.wait_for_function('window.__probe.state().dist>6');frame(p);assert state(p)['views'][0]['distance']>6;p.locator('#reset').click();frame(p);assert state(p)['angle']==pytest.approx(.55);assert state(p)['dist']==6
    p.set_viewport_size({'width':390,'height':844});frame(p);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');screenshot(p,'mobile')

@pytest.mark.skipif(TARGET!='candidate',reason='candidate measurement contract')
@pytest.mark.parametrize('bad',[0,1])
def test_independent_benchmark(page,bad):
    p=page;select(p,10,bad);p.locator('#voteA').click();assert not state(p)['history'];p.locator('#measure').click();expect(p.locator('#measure')).to_be_disabled();p.wait_for_function("!document.querySelector('#measure').disabled && document.querySelector('#metric0').textContent.includes('n=120')",timeout=90000)
    data=export(p,f'benchmark-{bad}');m=data['measurement'];f=json.loads((ROOT/'fixtures/performance-contract.json').read_text());assert m['trialId']==data['trialId'];assert m['method']==f['method'];assert m['order']==f['orders'][bad];assert m['warmupFrames']==20;assert m['samplesPerBlock']==60;assert m['stallMs']==28;assert m['stallEvery']==5
    trace=p.evaluate('window.__probe.trace()');(EVIDENCE/f'benchmark-trace-{bad}.json').write_text(json.dumps(trace,indent=2));assert len(trace)==4*80;p.screenshot(path=str(EVIDENCE/f'benchmark-blind-{bad}.png'),full_page=False,animations='disabled')
    for i,b in enumerate(m['blocks']):
        assert b['side']==m['order'][i];assert len(b['intervalsMs'])==len(b['cpuRenderMs'])==60;assert all(x>0 for x in b['intervalsMs']);assert all(x>=0 for x in b['cpuRenderMs']);block=[x for x in trace if x['block']==i];assert [x['frame'] for x in block]==list(range(80));assert all(x['side']==(0 if b['side']=='A' else 1) for x in block)
    for side in ('A','B'):
        xs=sorted(x for b in m['blocks'] if b['side']==side for x in b['intervalsMs']);assert m['perSide'][side]['count']==120;assert m['perSide'][side]['p95Ms']==pytest.approx(xs[math.ceil(.95*120)-1]);assert m['perSide'][side]['p50Ms']==pytest.approx(xs[59]);cpu=sorted(x for b in m['blocks'] if b['side']==side for x in b['cpuRenderMs']);assert m['perSide'][side]['cpuP95Ms']==pytest.approx(cpu[113])
    assert data['trial'] is None;good=1-bad;p.locator('#voteA' if good==0 else '#voteB').click();scored=export(p,f'benchmark-scored-{bad}');assert scored['trial']['correct'] is True;assert scored['measurement']==m;screenshot(p,f'benchmark-{bad}')
    p.locator('#blind').click();cleared=export(p,f'benchmark-cleared-{bad}');assert cleared['measurement'] is None;assert cleared['trial'] is None

@pytest.mark.skipif(TARGET!='candidate',reason='candidate measurement contract')
def test_cancel_benchmark(page):
    p=page;select(p,10,0);p.locator('#measure').click();p.locator('#reset').click();assert export(p,'benchmark-canceled')['measurement'] is None;expect(p.locator('#measure')).to_be_enabled();p.locator('#measure').click();p.locator('#case').select_option('1');assert export(p,'benchmark-switch')['measurement'] is None


def test_blind_boundary_and_repeat(page):
    p=page
    for value,expected in ((0,0),(.499999,0),(.5,1),(.999999,1),(.1,0)):
        p.evaluate('(n)=>window.__random=n',value);p.locator('#blind').click();frame(p)
        assert state(p)['bad']==expected;assert not state(p)['revealed'];assert state(p)['choice'] is None
        assert 'Injected defect:' not in p.locator('#answer').inner_text()
    assert not state(p)['history']
