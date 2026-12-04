"""Check the compiled study and its adapter to the production 2D solver."""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


@pytest.mark.skipif(not shutil.which("node"), reason="study viewer check needs Node.js")
def test_study_build_and_layout_lifecycle(tmp_path):
    output = tmp_path / "study.html"
    subprocess.run([sys.executable, str(ROOT / "user_study/build_study.py"), str(output)], check=True, capture_output=True)
    html = output.read_text(encoding="utf-8")
    viewer = (ROOT / "projectwiki/srcs/view_template.html").read_text(encoding="utf-8")
    core = "function create2DLayout(" + viewer.split("function create2DLayout(", 1)[1].split("function stop2DLayout()", 1)[0]
    assert core in html
    assert "/*__VIEWER_2D_LAYOUT__*/" not in html
    assert "/*DATA*/" not in html
    for script in re.findall(r"<script[^>]*>(.*?)</script>", html, re.S):
        result = subprocess.run([shutil.which("node"), "--check"], input=script.encode(), capture_output=True)
        assert result.returncode == 0, result.stderr.decode(errors="replace")

    data = "const FD=" + html.split("const FD=", 1)[1].split("const $=", 1)[0]
    adapter = "let studyFrame=" + html.split("let studyFrame=", 1)[1].split("function controls()", 1)[0]
    script = r'''
const assert=require('node:assert/strict');
const frames=new Map();let seq=0,moves=[];
const requestAnimationFrame=fn=>{frames.set(++seq,fn);return seq};
const cancelAnimationFrame=id=>frames.delete(id);
const document={createElement:()=>({getContext:()=>({measureText:text=>({width:text.length*7})})})};
const base=p=>p.split('/').pop();
const canvas={clientWidth:900,clientHeight:650,getBoundingClientRect:()=>({bottom:650})};
const $=id=>id==='net'?canvas:id==='bottom'?{getBoundingClientRect:()=>({top:500})}:null;
let W,net,nodes,edges,POS=null;
const groupOf=i=>W.d.groups.findIndex(g=>g[1].includes(i));
function fitCards(){throw Error('Unexpected card fit')}
''' + data + core + adapter + r'''
for(const d of Object.values(FD)){
 let positions={};
 W={d,view:'tool',mode:'2d',id:'practice',ghide:new Set(),opt:{moving:false}};
 net={getPositions:()=>positions,redraw:()=>{},moveTo:options=>moves.push(options)};
 nodes={update:items=>items.forEach(p=>positions[p.id]={x:p.x,y:p.y})};
 edges={get:()=>({hidden:false})};
 startStudyLayout();fitView();
 assert(W.pendingFit);
 while(frames.size){const [id,fn]=frames.entries().next().value;frames.delete(id);fn()}
 assert(!W.arranging);assert(W.fitted);
 assert.equal(W.layout.points.length,d.files.length);
 assert(moves.at(-1).scale>0&&Number.isFinite(moves.at(-1).scale));
 assert(Object.values(positions).every(p=>Number.isFinite(p.x)&&Number.isFinite(p.y)));
 W.ghide.add(0);startStudyLayout();
 assert(W.layout.points.every(p=>!d.groups[0][1].includes(p.id)));
 stopStudyLayout();assert.equal(frames.size,0);
 W.mode='cards';startStudyLayout(true);assert.equal(frames.size,0);
}
'''
    result = subprocess.run([shutil.which("node"), "-"], input=script.encode(), capture_output=True, timeout=30)
    assert result.returncode == 0, result.stderr.decode(errors="replace")
