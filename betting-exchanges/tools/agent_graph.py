"""Build a graph of the paper betting agent: its role, the code that carries
each part of the role, and the data it touches.

Pure standard library. Code edges (imports and calls) are EXTRACTED from the
source with `ast`; role edges are written by hand and marked DECLARED, so the
two kinds can be told apart (the same convention graphify uses for
EXTRACTED vs INFERRED edges).

    python3 tools/agent_graph.py   # writes graph/graph.json and graph/agent_graph.html
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "paperbet"
OUT = ROOT / "graph"

# The agent's role, step by step, and which code carries each step.
ROLE = [
    ("role:settle", "Settle open paper bets", "Downloads real results and settles each open bet; "
     "turns settled qualifiers into free bets.", ["agent.Agent.settle", "agent.load_results",
                                                   "agent.PaperBet.settle"]),
    ("role:scan", "Read upcoming prices", "Downloads Tuesday/Friday fixtures with UK bookmaker and "
     "Betfair Exchange prices; drops stale exchange prices and matches about to start.",
     ["agent.parse_fixtures", "agent._fetch_csv"]),
    ("role:offers", "Work the offer queue", "One sign-up per bookmaker, assumed reloads, and "
     "restriction risk per offer.", ["agent.Agent.take_offers", "agent.Agent.use_free_bets"]),
    ("role:pick", "Pick and size bets", "Chooses the match that loses least (qualifier) or keeps most "
     "(free bet) and sizes the exchange lay.", ["agent.Agent._best", "odds.hedge", "odds.free_bet_snr",
                                                 "odds.move_ticks"]),
    ("role:book", "Book on paper", "Checks free cash, reserves capital, records the bet. Never bets "
     "real money.", ["agent.Agent._book"]),
    ("role:report", "Report", "Writes REPORT.md, bets.csv and state.json; the scheduled run commits "
     "them and posts a summary.", ["agent.report", "agent.State.save"]),
]
DATA = [
    ("data:fixtures", "football-data.co.uk fixtures.csv", "role:scan"),
    ("data:results", "football-data.co.uk season results", "role:settle"),
    ("data:state", "agent_state/ (state.json, bets.csv, REPORT.md)", "role:report"),
    ("data:schedule", "Scheduled task: Tue and Fri 7:23 PM UK", "role:settle"),
]


def _defs(tree: ast.Module, mod: str):
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            yield f"{mod}.{node.name}", node
            if isinstance(node, ast.ClassDef):
                for sub in node.body:
                    if isinstance(sub, ast.FunctionDef):
                        yield f"{mod}.{node.name}.{sub.name}", sub


def build() -> dict:
    nodes: dict[str, dict] = {}
    edges: list[dict] = []
    defs: dict[str, ast.AST] = {}
    names: dict[str, set[str]] = {}
    for path in sorted(PKG.rglob("*.py")):
        mod = ".".join(path.relative_to(PKG).with_suffix("").parts)
        if mod.endswith("__init__"):
            continue
        tree = ast.parse(path.read_text())
        nodes[f"mod:{mod}"] = {"id": f"mod:{mod}", "label": f"{mod}.py", "kind": "module",
                               "doc": (ast.get_docstring(tree) or "").split("\n")[0]}
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and node.module and node.level:
                target = node.module.lstrip(".")
                edges.append({"source": f"mod:{mod}", "target": f"mod:{target}",
                              "kind": "imports", "provenance": "EXTRACTED"})
        for qual, node in _defs(tree, mod):
            defs[qual] = node
            names.setdefault(qual.split(".")[-1], set()).add(qual)
            kind = "class" if isinstance(node, ast.ClassDef) else "function"
            nodes[qual] = {"id": qual, "label": qual.split(".", 1)[1], "kind": kind,
                           "module": mod, "doc": (ast.get_docstring(node) or "").split("\n")[0]}
            edges.append({"source": f"mod:{mod}", "target": qual, "kind": "defines",
                          "provenance": "EXTRACTED"})
    # calls between our own functions (resolved by name; ambiguous names skipped)
    for qual, node in defs.items():
        seen = set()
        for sub in ast.walk(node):
            if isinstance(sub, ast.Call):
                f = sub.func
                name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
                cands = names.get(name or "", set()) - {qual}
                if len(cands) == 1:
                    tgt = next(iter(cands))
                    if tgt not in seen:
                        seen.add(tgt)
                        edges.append({"source": qual, "target": tgt, "kind": "calls",
                                      "provenance": "EXTRACTED"})
    nodes["role:agent"] = {"id": "role:agent", "label": "Paper matched-betting agent",
                           "kind": "role", "doc": "Runs twice a week on its own; paper money only."}
    prev = None
    for rid, label, doc, impl in ROLE:
        nodes[rid] = {"id": rid, "label": label, "kind": "role_step", "doc": doc}
        edges.append({"source": "role:agent", "target": rid, "kind": "has_step",
                      "provenance": "DECLARED"})
        if prev:
            edges.append({"source": prev, "target": rid, "kind": "then", "provenance": "DECLARED"})
        prev = rid
        for q in impl:
            if q in nodes:
                edges.append({"source": rid, "target": q, "kind": "implemented_by",
                              "provenance": "DECLARED"})
            else:
                raise SystemExit(f"role step {rid} points at missing code {q}")
    for did, label, step in DATA:
        nodes[did] = {"id": did, "label": label, "kind": "data", "doc": ""}
        edges.append({"source": did, "target": step, "kind": "feeds", "provenance": "DECLARED"})
    return {"nodes": list(nodes.values()), "edges": edges}


HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Paper betting agent: role graph</title>
<style>
:root{--bg:#fbfaf7;--ink:#1d1d1b;--mute:#6b6a65;--line:#cfcac0;--role:#2f5d8a;--step:#4b7fb3;
--code:#5b8a4b;--data:#b07a2a;--hl:#d1495b}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--ink:#ecebe6;--mute:#9b9a94;--line:#3d3b37}}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,-apple-system,sans-serif}
header{padding:20px 24px 8px}h1{font-size:20px;margin:0 0 4px}p{margin:0;color:var(--mute)}
.legend{display:flex;gap:16px;flex-wrap:wrap;padding:8px 24px;color:var(--mute);font-size:13px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:-1px}
svg{display:block;width:100%;height:auto}
.n rect{rx:8;stroke-width:1.5;fill:var(--bg)}.n text{font-size:12.5px;fill:var(--ink)}
.n.dim{opacity:.25}.e{fill:none;stroke:var(--line);stroke-width:1.2}.e.decl{stroke-dasharray:4 3}
.e.hl{stroke:var(--hl);stroke-width:2;opacity:1}.e.dim{opacity:.12}
#info{margin:8px 24px 24px;padding:12px 14px;border:1px solid var(--line);border-radius:8px;min-height:40px}
#info b{display:block;margin-bottom:2px}
</style></head><body>
<header><h1>Paper matched-betting agent: what it does and which code does it</h1>
<p>Hover or tap a box to trace its links. Solid lines were read from the code (imports and calls);
dashed lines are the declared role. Paper money only.</p></header>
<div class="legend"><span><i style="background:var(--data)"></i>Data and schedule</span>
<span><i style="background:var(--step)"></i>Role step</span>
<span><i style="background:var(--code)"></i>Code (paperbet)</span></div>
<svg id="g" role="img" aria-label="Role graph of the paper betting agent"></svg>
<div id="info">Select a box to see what it is.</div>
<script>
const G = __GRAPH__;
const byId = Object.fromEntries(G.nodes.map(n => [n.id, n]));
const steps = G.nodes.filter(n => n.kind === 'role_step');
const data = G.nodes.filter(n => n.kind === 'data');
const impl = new Set(G.edges.filter(e => e.kind === 'implemented_by').map(e => e.target));
const callees = new Set();
G.edges.forEach(e => { if (e.kind === 'calls' && impl.has(e.source)) callees.add(e.target); });
const code1 = [...impl], code2 = [...callees].filter(id => !impl.has(id));
const cols = [[byId['role:agent'], ...data], steps, code1.map(i => byId[i]), code2.map(i => byId[i])];
const W = 1180, colX = [20, 300, 600, 900], boxW = [240, 250, 260, 260], rowH = 44;
const H = Math.max(...cols.map(c => c.length)) * rowH + 40;
const svg = document.getElementById('g'); svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
const NS = 'http://www.w3.org/2000/svg', pos = {};
cols.forEach((col, ci) => { const top = (H - col.length * rowH) / 2;
  col.forEach((n, ri) => { pos[n.id] = {x: colX[ci], y: top + ri * rowH, w: boxW[ci]}; }); });
const shown = G.edges.filter(e => pos[e.source] && pos[e.target] && e.kind !== 'defines' && e.kind !== 'imports');
const edgeEls = shown.map(e => { const a = pos[e.source], b = pos[e.target];
  const p = document.createElementNS(NS, 'path');
  let x1 = a.x + a.w, y1 = a.y + 17, x2 = b.x, y2 = b.y + 17;
  if (a.x === b.x) { x1 = a.x + a.w - 20; y1 = a.y + 34; x2 = b.x + b.w - 20; y2 = b.y; }
  const mx = (x1 + x2) / 2;
  p.setAttribute('d', a.x === b.x ? `M${x1},${y1} L${x2},${y2}` : `M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}`);
  p.setAttribute('class', 'e' + (e.provenance === 'DECLARED' ? ' decl' : ''));
  svg.appendChild(p); return [e, p]; });
const color = {role:'--role', role_step:'--step', data:'--data', function:'--code', class:'--code', module:'--code'};
const nodeEls = Object.entries(pos).map(([id, p]) => { const n = byId[id];
  const g = document.createElementNS(NS, 'g'); g.setAttribute('class', 'n'); g.setAttribute('tabindex', '0');
  const r = document.createElementNS(NS, 'rect');
  r.setAttribute('x', p.x); r.setAttribute('y', p.y); r.setAttribute('width', p.w); r.setAttribute('height', 34);
  r.setAttribute('stroke', `var(${color[n.kind]})`);
  const t = document.createElementNS(NS, 'text'); t.setAttribute('x', p.x + 10); t.setAttribute('y', p.y + 21);
  const label = n.label.length > 34 ? n.label.slice(0, 33) + '…' : n.label; t.textContent = label;
  g.append(r, t); svg.appendChild(g);
  const show = () => focus(id); g.addEventListener('mouseenter', show); g.addEventListener('focus', show);
  g.addEventListener('click', show); return [id, g]; });
const info = document.getElementById('info');
function focus(id) { const near = new Set([id]);
  edgeEls.forEach(([e, p]) => { const on = e.source === id || e.target === id;
    p.classList.toggle('hl', on); p.classList.toggle('dim', !on); if (on) { near.add(e.source); near.add(e.target); } });
  nodeEls.forEach(([nid, g]) => g.classList.toggle('dim', !near.has(nid)));
  const n = byId[id]; info.replaceChildren();
  const b = document.createElement('b'); b.textContent = n.label + (n.module ? `  (${n.module}.py)` : '');
  const d = document.createElement('span'); d.textContent = n.doc || n.kind; info.append(b, d); }
</script></body></html>
"""


def write_html(g: dict) -> Path:
    path = OUT / "agent_graph.html"
    path.write_text(HTML.replace("__GRAPH__", json.dumps(g).replace("</", "<\\/")))
    return path


if __name__ == "__main__":
    g = build()
    OUT.mkdir(exist_ok=True)
    (OUT / "graph.json").write_text(json.dumps(g, indent=1))
    print(f"{len(g['nodes'])} nodes, {len(g['edges'])} edges -> graph/graph.json")
    print(f"wrote {write_html(g)}")
