"""Real renderer only: nonblank rendered canvas and distinct silhouettes, not a calibrated image-quality score."""
import io
import pytest
from PIL import Image, ImageChops, ImageStat
from conftest import MODE
from test_lab import select, frame, EVIDENCE
@pytest.mark.skipif(MODE!='real',reason='requires genuine Three.js/WebGL')
def test_real_canvas_screenshot(page):
    select(page,0,0);frame(page)
    imgs=[]
    for i in (0,1):
        raw=page.locator(f'#v{i} canvas').screenshot(path=str(EVIDENCE/f'real-geometry-canvas-{i}.png'))
        im=Image.open(io.BytesIO(raw)).convert('RGB');assert min(im.size)>100
        assert max(ImageStat.Stat(im).stddev)>5,'canvas appears blank or nearly uniform'
        imgs.append(im)
    a,b=imgs;size=(min(a.width,b.width),min(a.height,b.height));a=a.resize(size);b=b.resize(size)
    diff=ImageChops.difference(a,b);assert sum(ImageStat.Stat(diff).mean)/3>.2,'faceted and smooth screenshots appear identical'
