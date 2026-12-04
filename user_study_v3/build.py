"""Build the v3 study page: check the data files, then put them into study_template.html (one HTML file).

  python user_study_v3/make_data.py      # data/story from the v2 study data (one folder in three states)
  python user_study_v3/build.py          # -> user_study_v3/study.html

Same sending as v2: user_study_v3/send.json {"url": ".../exec"} posts {kind:"result"} to the Apps Script web app;
without it the end page offers a file download. Every data file says where it came from in meta.source; the page
shows "시험판" while any "hand" file is left.
"""
from __future__ import annotations

import ast
import base64
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "data" / "story"
MAIN, PRACTICE = "mock_plant_fewshot", "mock_sleep_grades"
FOLDER = ROOT / "benchmark" / "gt" / MAIN / "project"
VISIBLE = ("proposed", "confirmed")

INTRO = {
    MAIN: {"who": "식물 잎 사진 몇 장으로 병을 가려내는 모델(LeafProto)을 연구하는 연구실 선배의 폴더입니다. 방법 설계부터 메인 결과까지 들어 있습니다.",
           "dirs": [["src", "모델, 학습, 평가, 그림 그리는 코드"], ["configs", "학습 설정"], ["logs", "학습 기록"],
                    ["results", "실험 결과 표"], ["figures", "논문과 발표에 쓰는 그림"], ["paper", "논문 초안"],
                    ["docs", "방법 설명, 관련 연구 정리"], ["papers", "다른 논문을 읽고 쓴 노트"], ["notes", "랩미팅 회의록"],
                    ["README.md", "프로젝트 소개와 실행 방법"], ["admin, reading", "연구와 상관없는 파일"]],
           "flow": ["학습·평가 코드", "결과 표", "그림", "논문"]},
    PRACTICE: {"who": "통계 수업 팀 과제 폴더입니다. 대학생의 수면 시간과 성적의 관계를 분석했습니다.", "dirs": []},
}
METHODS = {
    "obsidian": "Obsidian식: 파일 안에 적힌 참조(import, 링크, 파일 이름 언급)만 선으로 잇는 방식입니다. Obsidian의 그래프 뷰가 이렇게 그립니다.",
    "similar": "내용 유사도: 내용이 비슷한 파일끼리 잇는 방식입니다. 많은 문서 정리 도구가 ‘관련 문서’를 이렇게 찾습니다.",
    "ours": "ProjectWiki: 파일 사이의 관계를 판단해 근거를 붙이고 비슷한 역할의 파일끼리 그룹으로 묶습니다. 이번 연구에서 만든 도구입니다.",
}
# Look-ups. Each starts from a named file and is answered from the links next to it, without opening files.
# Scene 1 (one per organisation): two relations that no file writes down as a link (only a tool that reads the
# content and judges the relation shows them) and one written reference as a baseline.
FINDS = [
    {"id": "f_base", "start": "docs/method.md", "kind": "inferred",
     "q": "방법 문서(method.md)가 바탕으로 삼은 기존 방법을 정리한 노트는 어느 파일일까요?", "ok": ["papers/notes_protoclass2019.md"]},
    {"id": "f_code", "start": "src/freq_mix.py", "kind": "inferred",
     "q": "FreqMix 코드(freq_mix.py)가 구현한 방법을 글로 설명한 문서는 어느 파일일까요?", "ok": ["docs/method.md"]},
    {"id": "f_out", "start": "src/evaluate.py", "kind": "written",
     "q": "평가 코드(evaluate.py)를 돌리면 결과가 기록되는 파일은 어느 것일까요?", "ok": ["results/main_results.csv"]},
]
# Scene 5: the next student's look-ups on the rebuilt wiki. Each answer is a link the participant fixed in scene 4,
# so it shows only because the feedback was kept.
SUCC_FINDS = [
    {"id": "n_model", "start": "src/leafproto_model.py", "q": "모델 코드(leafproto_model.py)가 불러 쓰는 코드는 어느 파일일까요?", "ok": ["src/freq_mix.py"],
     "note": "화살표는 쓰는 쪽에서 쓰이는 쪽으로 납니다. leafproto_model.py에서 나가는 ‘사용’ 화살표는 freq_mix.py로 갑니다. train.py와 evaluate.py는 반대로 모델 코드를 불러 씁니다."},
    {"id": "n_log", "start": "logs/train_2026-10-08.log", "q": "학습 로그(train_2026-10-08.log)와 바로 이어진 실험 설정 파일은 어느 것일까요?", "ok": ["configs/fewshot_5way.yaml"],
     "note": "fewshot_5way.yaml은 로그와 ‘사용’ 선으로 바로 이어져 있습니다. base.yaml은 이 설정이 물려받는 기본값이라 로그와 바로 이어져 있지 않습니다."},
]
STUDY = {"who": "KAIST AI618 수업 팀 프로젝트", "delete_by": "2026년 12월 31일"}


def dict_literal(path: Path, name: str):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        targets = [t.id for t in getattr(node, "targets", []) if isinstance(t, ast.Name)]
        if name in targets:
            return ast.literal_eval(node.value)
    raise KeyError(name)


def content(path: Path) -> dict:
    ext = path.suffix.lower()
    if ext == ".png":
        return {"kind": "image", "data": "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()}
    if ext == ".pdf":
        return {"kind": "pdf", "data": base64.b64encode(path.read_bytes()).decode()}
    if ext == ".ipynb":
        nb = json.loads(path.read_text(encoding="utf-8"))
        return {"kind": "nb", "data": [[c["cell_type"], "".join(c.get("source", []))] for c in nb["cells"]]}
    return {"kind": "text", "ext": ext.lstrip("."), "data": path.read_text(encoding="utf-8", errors="replace")}


def read(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


class Check:
    def __init__(self):
        self.errors, self.sources = [], []

    def need(self, ok: bool, msg: str):
        if not ok:
            self.errors.append(msg)

    def graph(self, name: str, g: dict, files: list[str]):
        self.sources.append((name, g.get("meta", {}).get("source", "?")))
        self.need(sorted(n["path"] for n in g["nodes"]) == sorted(files), f"{name}: files differ from the folder")
        ids, gids = {n["id"] for n in g["nodes"]}, {x["id"] for x in g["groups"]}
        for n in g["nodes"]:
            self.need(n["group"] is None or n["group"] in gids, f"{name}: {n['path']} in unknown group {n['group']}")
        for e in g["edges"]:
            self.need(e["source"] in ids and e["target"] in ids, f"{name}: link {e['id']} has an unknown file")
            for k in ("relation", "reason", "direct", "score", "status"):
                self.need(k in e, f"{name}: link {e['id']} has no {k}")


def edge_keys(g: dict) -> set:
    return {"|".join(sorted((e["source"], e["target"]))) for e in g["edges"]}


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "study.html"
    ck = Check()
    every = sorted(p.relative_to(FOLDER).as_posix() for p in FOLDER.rglob("*") if p.is_file())
    final = read(DATA / "final.json")
    s2 = [f for f in every if f not in final["new"]]
    s1 = [f for f in s2 if f not in final["added2"]]
    states = {"s1": s1, "s2": s2, "s3": every}

    graphs = {}
    for f in sorted((DATA / "s1").glob("*.json")):
        graphs[f.stem] = read(f)
        ck.graph(f"s1/{f.name}", graphs[f.stem], s1)
    ck.need(set(METHODS) <= set(graphs), "scene 1 needs the three organisations")
    intents = read(DATA / "intents.json")
    ck.graph("intents.json ours_s2", intents["ours_s2"], s2)
    for i in ("talk", "handover"):
        x = intents[i]
        for st in ("s1", "s2"):
            if st in x:
                ck.graph(f"intents.json {i}/{st}", x[st]["graph"], states[st])
                ck.need(all(p in states[st] for p in x[st]["priority_files"]), f"intent {i}/{st}: unknown priority file")
    check = read(DATA / "check.json")
    ck.graph("check.json", check["graph"], s2)
    keys = edge_keys(check["graph"])
    for cid, c in check["corr"].items():
        ck.need("|".join(sorted(c["edge"])) in keys, f"correction {cid}: its link is not in the graph")
    for x in check["items"] + final["items"]:
        ck.need(all(p in every for p in x["files"]), f"item {x['id']}: unknown file")
    ck.graph("final.json", final["graph"], every)
    look = {"ours": graphs["ours"], "final": final["graph"]}
    for f in FINDS + [dict(x, graph="final") for x in SUCC_FINDS]:
        g = look[f.get("graph", "ours")]
        hops = [f["start"]] + ([f["via"]] if f.get("via") else [])
        ck.need(all(any(a in k.split("|") and b in k.split("|") for k in edge_keys(g)) for a, b in zip(hops, hops[1:] + [f["ok"][0]])),
                f"find {f['id']}: ProjectWiki has no path from the start file to the answer")

    proot = ROOT / "benchmark" / "gt" / PRACTICE / "project"
    pfiles = sorted(p.relative_to(proot).as_posix() for p in proot.rglob("*") if p.is_file())
    pg = read(ROOT / "user_study_v2" / "data" / PRACTICE / "graphs" / "ours.json")
    ck.graph(f"{PRACTICE}/graphs/ours.json", pg, pfiles)

    if ck.errors:
        print("data check failed:\n  " + "\n  ".join(ck.errors))
        sys.exit(1)
    hand = [n for n, s in ck.sources if s == "hand"]
    print("data sources:")
    for n, s in ck.sources:
        print(f"  {s:6} {n}")
    if hand:
        print(f"WARNING: {len(hand)} stand-in (hand) data files are included. Replace them before the real study.")

    projects = {
        MAIN: {"name": "leafproto_project", "intro": INTRO[MAIN], "files": s1, "graphs": graphs,
               "content": {f: content(FOLDER / f) for f in every}},
        PRACTICE: {"name": "stat_hw_sleep", "intro": INTRO[PRACTICE], "files": pfiles, "graphs": {"ours": pg},
                   "content": {f: content(proot / f) for f in pfiles}},
    }
    send = read(HERE / "send.json") if (HERE / "send.json").exists() else {}
    D = {"projects": projects, "main": MAIN, "practice": PRACTICE, "methods": METHODS, "states": states,
         "finds": FINDS, "succ_finds": SUCC_FINDS, "intents": intents, "check": check, "final": final, "hand": hand,
         "relations": dict_literal(ROOT / "projectwiki" / "models" / "visualization.py", "RELATION_NAMES"),
         "feedback_types": dict(dict_literal(ROOT / "projectwiki" / "schema.py", "FEEDBACK_TYPES"), node_level="파일 중요도 변경"),
         "visible": list(VISIBLE)}
    data = ("const D=" + json.dumps(D, ensure_ascii=False) + ";const STUDY=" + json.dumps(STUDY, ensure_ascii=False)
            + ";const SEND=" + json.dumps({"url": send.get("url", "")}) + ";")
    html = (HERE / "study_template.html").read_text(encoding="utf-8")
    html = html.replace("/*CSS*/", (HERE / "base.css").read_text(encoding="utf-8"), 1)
    html = html.replace("/*DATA*/", data.replace("</", "<\\/"), 1)
    out.write_text(html, encoding="utf-8")
    print(out, f"{out.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
