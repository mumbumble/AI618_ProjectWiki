"""Exercise viewer layout and aggregation without requiring a browser or WebGL."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.skipif(not shutil.which("node"), reason="viewer layout check needs Node.js")
def test_leaf_heights():
    template = (Path(__file__).parents[1] / "projectwiki/srcs/view_template.html").read_text(encoding="utf-8")
    layout = template.split("function leafHeights3D(", 1)[1].split("function sync3D()", 1)[0]
    script = r'''
const assert = require('node:assert/strict');
const DIRECTED = new Set(['imports', 'links_to']);
eval(LAYOUT);
const nodes = (...ids) => ids.map(id => ({id}));
const edge = (source, target, relation = 'links_to') => ({source, target, relation});

const chain = leafHeights3D(nodes('root', 'branch', 'leaf'), [edge('root', 'branch'), edge('branch', 'leaf')]);
assert(chain.get('root') > chain.get('branch'));
assert(chain.get('branch') > chain.get('leaf'));
const fork = leafHeights3D(nodes('root', 'a', 'b'), [edge('root', 'a'), edge('root', 'b')]);
assert.equal(fork.get('a'), fork.get('b'));
assert(fork.get('root') > fork.get('a'));
const cycle = leafHeights3D(nodes('a', 'b', 'leaf'), [edge('a', 'b'), edge('b', 'a'), edge('b', 'leaf')]);
assert.equal(cycle.get('a'), cycle.get('b'));
assert(cycle.get('b') > cycle.get('leaf'));
const undirected = leafHeights3D(nodes('a', 'b'), [edge('a', 'b', 'similar')]);
assert.equal(undirected.get('a'), undirected.get('b'));
assert.equal(leafHeights3D([], []).size, 0);
assert.equal(leafHeights3D(nodes('solo'), [edge('missing', 'solo')]).get('solo'), 0);
// Traversal must also handle large cycles without recursive stack overflow.
const large = Array.from({length: 12000}, (_, i) => ({id: String(i)}));
const ring = large.map((n, i) => edge(n.id, large[(i + 1) % large.length].id));
const heights = leafHeights3D(large, ring);
assert.equal(heights.size, large.length);
assert([...heights.values()].every(y => y === 0));
'''.replace("LAYOUT", json.dumps("function leafHeights3D(" + layout))
    result = subprocess.run([shutil.which("node"), "-"], input=script.encode("utf-8"), capture_output=True)
    assert result.returncode == 0, result.stderr.decode("utf-8", errors="replace")


@pytest.mark.skipif(not shutil.which("node"), reason="viewer fit check needs Node.js")
def test_2d_fit_uses_visible_nodes_and_repeats_after_layout():
    template = (Path(__file__).parents[1] / "projectwiki/srcs/view_template.html").read_text(encoding="utf-8")
    fit = "function fitGraph(" + template.split("function fitGraph(", 1)[1].split("function focusGraphNodes(", 1)[0]
    layout = "let layout2D =" + template.split("let layout2D =", 1)[1].split("function nodeView(", 1)[0]
    script = r'''
const assert = require('node:assert/strict');
let graphMode='2d', graph3D=null;
const reducedMotion=true, fits=[], frames=[], graph={dataset:{}}, physics={checked:false};
const $=id=>id==='graph'?graph:physics;
const state={nodes:new Map(['a','b','hidden'].map(id=>[id,{id}]))};
const fileVisible=id=>id!=='hidden';
const visibleEdges=()=>[{id:'ab',source:'a',target:'b',direct:true}];
const nodesDS={update:()=>{}};
const network={redraw:()=>{},getPositions:()=>({}),fit:options=>fits.push(options)};
const requestAnimationFrame=callback=>{frames.push(callback);return frames.length;};
const cancelAnimationFrame=()=>{};
''' + fit + layout + r'''
start2DLayout();
fitGraph();
assert.deepEqual(fits[0].nodes,['a','b']);
assert.deepEqual(pending2DFit,['a','b']);
while(frames.length) frames.shift()();
assert.equal(graph.dataset.layoutState,'settled');
assert.equal(fits.length,2); // The user request also fits the final positions.
assert.deepEqual(fits[1].nodes,['a','b']);
assert.equal(pending2DFit,null);
fitGraph(['b','hidden']);
assert.deepEqual(fits.at(-1).nodes,['b']);
const count=fits.length;
fitGraph(['hidden']);
assert.equal(fits.length,count);
'''
    result = subprocess.run([shutil.which("node"), "-"], input=script.encode("utf-8"), capture_output=True)
    assert result.returncode == 0, result.stderr.decode("utf-8", errors="replace")


@pytest.mark.skipif(not shutil.which("node"), reason="viewer aggregation check needs Node.js")
def test_group_connections():
    template = (Path(__file__).parents[1] / "projectwiki/srcs/view_template.html").read_text(encoding="utf-8")
    aggregate = template.split("function groupGraphData(", 1)[1].split("function transformGroupCards()", 1)[0]
    script = r'''
const assert = require('node:assert/strict');
eval(AGGREGATE);
const nodes = [{id:'a', group:'g1'}, {id:'b', group:'g1'}, {id:'c', group:'g2'}, {id:'d', group:null}];
const groups = [{id:'g1',name:'Code'}, {id:'g2',name:'Docs'}, {id:'g3',name:'Empty'}];
const edges = [
  {id:'ab',source:'a',target:'b'},
  {id:'ac',source:'a',target:'c'},
  {id:'cb',source:'c',target:'b'},
  {id:'cd',source:'c',target:'d'},
  {id:'missing',source:'missing',target:'a'}
];
const graph = groupGraphData(nodes, groups, edges);
assert.equal(graph.cards.length, 3);
assert.equal(graph.cards.find(c=>c.id==='g1').internal, 1);
assert.equal(graph.cards.find(c=>c.id==='g1').external, 2);
const link = graph.links.find(e=>e.a==='g1' && e.b==='g2');
assert.equal(link.count, 2);
assert.equal(link.edges.map(e=>e.id).sort().join(','), 'ac,cb');
assert.equal(graph.links.length, 2);
assert.equal(graph.cards.find(c=>c.id==='').members[0].id, 'd');
const filtered = groupGraphData(nodes.filter(n=>n.group!=='g2'), groups, edges);
assert.equal(filtered.links.length, 0);
assert.equal(filtered.cards.find(c=>c.id==='g1').internal, 1);
const empty = groupGraphData([], groups, edges);
assert.equal(empty.cards.length, 0);
assert.equal(empty.links.length, 0);
'''.replace("AGGREGATE", json.dumps("function groupGraphData(" + aggregate))
    result = subprocess.run([shutil.which("node"), "-"], input=script.encode("utf-8"), capture_output=True)
    assert result.returncode == 0, result.stderr.decode("utf-8", errors="replace")


@pytest.mark.skipif(not shutil.which("node"), reason="2D layout check needs Node.js")
def test_2d_communities_and_edge_clearance():
    template = (Path(__file__).parents[1] / "projectwiki/srcs/view_template.html").read_text(encoding="utf-8")
    layout = template.split("function create2DLayout(", 1)[1].split("function stop2DLayout()", 1)[0]
    script = r'''
const assert = require('node:assert/strict');
eval(LAYOUT);
function settle(model) {
  for (let i=0;i<450;i++) if(step2DLayout(model)) break;
  assert(model.points.every(p=>Number.isFinite(p.x)&&Number.isFinite(p.y)));
  return model;
}
const nodes=[{id:'a'},{id:'b'},{id:'obstacle'}];
const collinear=create2DLayout(nodes,[{source:'a',target:'b',direct:true}],{
  a:{x:-100,y:0}, b:{x:100,y:0}, obstacle:{x:0,y:0}
});
collinear.iteration=210;
settle(collinear);
const gap=edgeNodeGap2D(collinear.points[2],collinear.points[0],collinear.points[1]);
assert(gap && gap.distance>=collinear.points[2].radius+12);
assert.equal(nodes[0].x,undefined); // Visualization must not mutate project data.

// Two dense communities joined by one weak bridge should remain distinguishable.
const files=Array.from({length:9},(_,i)=>({id:String(i),group:'same-semantic-group'}));
const links=[];
for(const start of [0,4]) for(let a=start;a<start+4;a++) for(let b=a+1;b<start+4;b++)
  links.push({source:String(a),target:String(b),direct:true});
links.push({source:'3',target:'4',direct:false});
const communities=settle(create2DLayout(files,links));
const dist=(a,b)=>Math.hypot(communities.points[a].x-communities.points[b].x,communities.points[a].y-communities.points[b].y);
const average=xs=>xs.reduce((a,b)=>a+b,0)/xs.length;
const inside=[],between=[];
for(let a=0;a<4;a++)for(let b=a+1;b<8;b++) (b<4?inside:between).push(dist(a,b));
assert(average(between)>average(inside)*1.8);
assert(communities.points[8].degree===0);
const close=settle(create2DLayout(files.slice(0,3),links,{0:{x:0,y:0},1:{x:0,y:0},2:{x:0,y:0}}));
assert(Math.hypot(close.points[0].x-close.points[1].x,close.points[0].y-close.points[1].y)>20);
assert.equal(create2DLayout([],[]).points.length,0);
'''.replace("LAYOUT", json.dumps("function create2DLayout(" + layout))
    result = subprocess.run([shutil.which("node"), "-"], input=script.encode("utf-8"), capture_output=True)
    assert result.returncode == 0, result.stderr.decode("utf-8", errors="replace")
