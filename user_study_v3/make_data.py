"""Data for the v3 study: one project folder that grows while the participant works on it.

  python user_study_v3/make_data.py   # -> user_study_v3/data/story/...

The folder (benchmark/gt/mock_plant_fewshot) is shown in three states, in the order the project made its files:
  s1  23 files  up to the main results            scene 1 (join: compare three organisations), scene 2 (talk)
  s2  26 files  + ablation, talk outline, draft v2  scene 3 (hand-over intent), scene 4 (check list)
  s3  28 files  + idea memo, project web page       scene 5 (last update, approve)

  s1/{obsidian,similar,ours}.json   scene 1, the three organisations of s1 (ours with file levels)
  intents.json                      the two wiki purposes with their PR 9 setup (purpose + three file pairs),
                                    the intent graph at each folder state, and ours at s2 (the "no purpose" view)
  check.json                        scene 4: the hand-over graph at s2 with what is wrong in it, the check list,
                                    and the prepared reports (v2 corrections) for the two links that change others
  final.json                        scene 5: the hand-over graph at s3 before the earlier feedback is replayed,
                                    what the new files bring, and which link follows an earlier feedback

Everything here is stand-in data ("hand") until the pipeline is run on the folder.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

SRC = HERE.parent / "user_study_v2" / "data" / "mock_plant_fewshot"
OUT = HERE / "data" / "story"
FOLDER = HERE.parent / "benchmark" / "gt" / "mock_plant_fewshot" / "project"
ADD2 = ["paper/leafproto_draft_v2.pdf", "paper/talk_outline.md", "results/ablation.md"]
ADD3 = ["notes/ideas.md", "site/index.html"]
HAND = "make_data.py from the v2 study data (stand-in until the pipeline output exists)"
META = {"source": "hand", "made_from": HAND}
VISIBLE = ("proposed", "confirmed")
DIRECTED = {"imports", "links_to", "mentions", "implements", "describes", "uses", "produces", "extends",
            "supports", "contradicts"}


def read(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def write(p: Path, x: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False, indent=1), encoding="utf-8")


def key(a: str, b: str) -> str:
    return "|".join(sorted((a, b)))


def cut(g: dict, files: list[str]) -> dict:
    keep = set(files)
    g = copy.deepcopy(g)
    g["nodes"] = [n for n in g["nodes"] if n["id"] in keep]
    g["edges"] = [e for e in g["edges"] if e["source"] in keep and e["target"] in keep]
    for gr in g["groups"]:
        gr["members"] = [m for m in gr["members"] if m in keep]
    g["groups"] = [gr for gr in g["groups"] if gr["members"]]
    ids = {gr["id"] for gr in g["groups"]}
    for n in g["nodes"]:
        if n["group"] not in ids:
            n["group"] = None
    return g


def levels(g: dict) -> None:
    """projectwiki/srcs/levels.py: PageRank over visible links (undirected relations both ways), three tiers."""
    ids = [n["id"] for n in g["nodes"]]
    ix = {x: i for i, x in enumerate(ids)}
    src, dst = [], []
    for e in g["edges"]:
        if e["status"] not in VISIBLE:
            continue
        a, b = ix[e["source"]], ix[e["target"]]
        src.append(a)
        dst.append(b)
        if e["relation"] not in DIRECTED:
            src.append(b)
            dst.append(a)
    n = len(ids)
    deg = [0] * n
    for a in src:
        deg[a] += 1
    s = [1 / n] * n
    for _ in range(200):
        inc = [0.0] * n
        for a, b in zip(src, dst):
            inc[b] += s[a] / deg[a]
        dangling = sum(s[i] for i in range(n) if not deg[i])
        new = [0.15 / n + 0.85 * (inc[i] + dangling / n) for i in range(n)]
        delta = sum(abs(x - y) for x, y in zip(new, s))
        s = new
        if delta < 1e-12:
            break
    r = [round(x, 12) for x in s]
    distinct = sorted(set(r))
    tier = {v: ("bottom", "middle", "top")[int(3 * (k + 0.5) / len(distinct))] for k, v in enumerate(distinct)}
    for node, v in zip(g["nodes"], r):
        node["pagerank"] = v
        if not node.get("manual_level"):
            node["level"] = tier[v]


def at(x: dict, files: list[str]) -> dict:
    """An intent at one folder state: its graph cut to the files, file levels, and what is left of its notes."""
    g = cut(x["graph"], files)
    levels(g)
    return {"graph": g, "priority_files": [p for p in x["priority_files"] if p in files],
            "why": {k: v for k, v in x["why"].items() if all(p in files for p in k.split("|"))}}


def edge_of(g: dict, a: str, b: str) -> dict:
    return next(e for e in g["edges"] if e["id"] == key(a, b))


def node_of(g: dict, p: str) -> dict:
    return next(n for n in g["nodes"] if n["id"] == p)


def plant(g: dict) -> None:
    """What the hand-over graph gets wrong, the same on every rebuild (only the participant's feedback fixes it)."""
    e = edge_of(g, "src/evaluate.py", "results/main_results.csv")       # arrow drawn from the table to the code
    e["source"], e["target"] = "results/main_results.csv", "src/evaluate.py"
    assert edge_of(g, "src/train.py", "configs/base.yaml")["score"] < 0.5          # faint (v2 issue2)
    assert edge_of(g, "paper/talk_outline.md", "figures/accuracy_vs_shots.png")["score"] > 0.8   # strong (v2 issue1)


WHY = {
    "결과 표가 나온 곳": "결과표를 만드는 코드입니다.",
    "발표 Figure 2가 나온 곳": "발표에 쓰는 정확도 그림을 그리는 코드입니다.",
    "그림↔표 직접 연결 유지": "그림의 숫자가 이 결과표에서 나옵니다.",
    "결과 리뷰 회의: v2 수치로 통일 결정": "9월 회의에서 이 결과표의 수치를 정했습니다.",
    "논문 수치 출처": "논문에 들어간 수치가 이 결과표에서 나옵니다.",
    "Ablation 슬라이드 출처": "ablation 슬라이드에 쓰는 결과입니다.",
    "논문 Figure 2": "논문에도 같은 그림이 들어갑니다.",
    "발표 자료의 기반": "발표 개요가 논문 초안을 바탕으로 합니다.",
    "발표에 쓰는 그림": "발표 개요에 이 그림이 들어갑니다.",
    "Figure 2 캡션 수정 결정": "9월 회의에서 이 그림의 설명을 고치기로 했습니다.",
    "학습 코드 의존": "학습 코드가 이 파일을 씁니다.",
    "모델이 FreqMix 사용. 발표엔 코드 구조 불필요": "모델 코드가 FreqMix를 씁니다.",
    "평가 코드 의존": "평가 코드가 이 파일을 씁니다.",
    "그림 ← csv": "그림을 그릴 때 이 결과표를 읽습니다.",
    "학습 로그": "학습을 돌리면 이 기록이 남습니다.",
    "로그가 어떤 설정으로 돌았는지": "이 기록이 어떤 설정으로 돌았는지 알 수 있습니다.",
    "README의 실행 방법": "README에 실행 방법이 있습니다.",
    "평가 설정": "평가할 때 이 설정을 읽습니다.",
    "공용 함수": "평가 코드가 공용 함수를 씁니다.",
}
LEARNED = {
    "‘인수인계’에서는 발표·논문 자료끼리 잇는 연결을 중요하지 않게 보셨습니다. 후배가 학습과 평가를 다시 돌리는 데 쓰이지 않는 연결이기 때문입니다.":
        "인수인계에는 발표·논문 자료끼리의 연결이 필요 없다고 보셨습니다.",
    "‘인수인계’에서도 발표·논문 자료끼리 잇는 연결이 필요하다고 보셨습니다. 후배가 결과가 어디에 쓰였는지도 알아야 한다는 뜻으로 읽었습니다.":
        "인수인계에도 발표·논문 자료끼리의 연결이 필요하다고 보셨습니다.",
    "‘인수인계’에서는 학습 코드와 설정 파일 사이 연결이 중요하다고 보셨습니다. 후배가 학습을 다시 돌리려면 어떤 설정을 읽는지 알아야 하기 때문입니다.":
        "인수인계에는 학습 코드와 설정 파일 사이의 연결이 중요하다고 보셨습니다.",
    "‘인수인계’에서는 학습 코드와 설정 파일 사이 연결이 필요 없다고 보셨습니다.":
        "인수인계에는 학습 코드와 설정 파일 사이의 연결이 필요 없다고 보셨습니다.",
}
REASON = {
    "발표 개요가 논문 초안을 설명하는 연결입니다. 학습·평가를 다시 돌리는 데는 쓰이지 않아 흐리게 했습니다.": "발표 개요가 논문 초안을 설명합니다. 학습과 평가에는 쓰지 않아 흐리게 했습니다.",
    "회의록에서 논문 초안을 다룬 연결입니다. 학습·평가를 다시 돌리는 데는 쓰이지 않아 흐리게 했습니다.": "회의록에서 논문 초안을 다룹니다. 학습과 평가에는 쓰지 않아 흐리게 했습니다.",
    "발표 개요가 논문 초안을 설명하는 연결입니다. 같은 기준으로 보면 이 연결도 필요해서 조금 굵게 했습니다.": "발표 개요가 논문 초안을 설명합니다. 같은 기준으로 조금 굵게 했습니다.",
    "회의록에서 논문 초안을 다룬 연결입니다. 같은 기준으로 보면 이 연결도 필요해서 조금 굵게 했습니다.": "회의록에서 논문 초안을 다룹니다. 같은 기준으로 조금 굵게 했습니다.",
    "5-way 설정이 기본 설정을 이어받는 연결입니다. 학습을 다시 돌릴 때 함께 봐야 하는 설정이라 다시 굵게 했습니다.": "5-way 설정이 기본 설정을 이어받습니다. 학습을 다시 돌릴 때 같이 봐야 해서 굵게 했습니다.",
    "학습 코드가 5-way 설정을 읽는 연결입니다. 학습을 다시 돌릴 때 함께 봐야 하는 설정이라 다시 굵게 했습니다.": "학습 코드가 5-way 설정을 읽습니다. 같은 이유로 굵게 했습니다.",
    "5-way 설정이 기본 설정을 이어받는 연결입니다. 같은 기준으로 이 연결도 필요 없다고 보고 숨겼습니다.": "5-way 설정이 기본 설정을 이어받습니다. 같은 기준으로 숨겼습니다.",
    "학습 코드가 5-way 설정을 읽는 연결입니다. 같은 기준으로 이 연결도 필요 없다고 보고 숨겼습니다.": "학습 코드가 5-way 설정을 읽습니다. 같은 기준으로 숨겼습니다.",
}

def main():
    every = sorted(p.relative_to(FOLDER).as_posix() for p in FOLDER.rglob("*") if p.is_file())
    s1 = [f for f in every if f not in ADD2 + ADD3]
    s2 = sorted(s1 + ADD2)
    s3 = every
    print(len(s1), len(s2), len(s3), "files")

    for m in ("obsidian", "similar", "ours"):
        g = cut(read(SRC / "graphs" / f"{m}.json"), s1)
        if m == "ours":
            levels(g)
        write(OUT / "s1" / f"{m}.json", g)

    talk, hand = read(SRC / "intents" / "talk.json"), read(SRC / "intents" / "handover.json")
    ours2 = cut(read(SRC / "graphs" / "ours.json"), s2)
    levels(ours2)
    # PR 9 setup: a purpose, then a yes / no / can't-tell question on three file pairs (projectwiki/srcs/setup_server.py).
    # The participant never used this folder, so the answers are given ("given") with a short note from the senior
    # ("memo"); the participant clicks them in. The direction of a "함께 보고 싶어요" is set with the answer.
    intents = {
        "meta": META, "ours_s2": ours2,
        "talk": {"id": "talk", "label": "랩미팅 발표 준비", "chip": "발표 준비",
                 "purpose": "다음 주 랩미팅에서 메인 결과를 발표합니다. 발표에 넣을 표와 그림이 어디서 나왔는지 확인하려고 합니다.",
                 "pairs": [
                     {"files": ["figures/accuracy_vs_shots.png", "results/main_results.csv"], "given": {"c": "edge_confirm", "dir": "fwd"},
                      "q": "발표에서 정확도 그림(accuracy_vs_shots.png)을 설명할 때 이 그림과 결과표를 함께 볼까요?",
                      "memo": "그림에 나온 숫자가 결과표에서 온 거라 같이 봐야 해."},
                     {"files": ["notes/meeting_2026-09-17.md", "results/main_results.csv"], "given": {"c": "edge_confirm", "dir": "fwd"},
                      "q": "결과를 발표하기 전에 지난 회의록과 결과표를 함께 볼까요?",
                      "memo": "9월 회의에서 이 결과표를 같이 봤어. 그때 나온 질문이 또 나올 거야."},
                     {"files": ["src/train.py", "configs/base.yaml"], "given": {"c": "edge_irrelevant"},
                      "q": "발표 자료를 만들 때 학습 코드와 기본 설정을 함께 볼까요?",
                      "memo": "학습 설정은 발표에 안 나와."}],
                 "s1": at(talk, s1), "s2": at(talk, s2)},
        "handover": {"id": "handover", "label": "후배에게 코드 인수인계", "chip": "후배 인수인계",
                     "purpose": "다음 학기에 들어오는 후배가 이 코드로 실험을 이어 갑니다. 후배가 학습과 평가를 직접 다시 돌려 볼 수 있게 넘겨주려고 합니다.",
                     "pairs": [
                         {"files": ["configs/fewshot_5way.yaml", "src/evaluate.py"], "given": {"c": "edge_confirm", "dir": "fwd"},
                          "q": "후배가 평가를 다시 돌릴 때 실험 설정과 평가 코드를 함께 볼까요?",
                          "memo": "평가는 이 설정으로 돌려. 둘은 꼭 같이 봐야 해."},
                         {"files": ["docs/related_work.md", "papers/notes_protoclass2019.md"], "given": {"c": "edge_irrelevant"},
                          "q": "후배가 코드를 이어받을 때 관련 연구 정리와 선행 논문 메모를 함께 볼까요?",
                          "memo": "논문 메모는 학습이나 평가를 다시 돌리는 데는 안 쓰여."},
                         {"files": ["README.md", "paper/leafproto_draft_v2.pdf"], "given": {"c": "skip"},
                          "q": "후배가 처음 폴더를 열 때 README와 논문 초안을 함께 볼까요?",
                          "memo": "이건 나도 잘 모르겠어. 판단하기 어렵다고 해 둬."}],
                     "s2": at(hand, s2)},
    }
    for i in ("talk", "handover"):
        for p in intents[i]["pairs"]:
            assert all(f in (s1 if i == "talk" else s2) for f in p["files"]), p
    # the purposes' short notes become the sentence a participant reads next to a changed link
    for it in intents.values():
        for st in ("s1", "s2"):
            if st in it:
                it[st]["why"] = {k: WHY.get(v, v) for k, v in it[st]["why"].items()}
    write(OUT / "intents.json", intents)

    # scene 4: the hand-over wiki at s2, and what the next student will need from it. The guide fades: the first need
    # is done step by step ("guide"), the second names the problem and leaves the button ("problem"), the last three
    # say only where to look ("self"), with hints on request. One of the three needs no fix.
    g = copy.deepcopy(intents["handover"]["s2"]["graph"])
    plant(g)
    corr = {c: read(SRC / "corrections" / f"{c}.json") for c in ("issue1", "issue2")}
    for c in corr.values():  # shorter wording for what the page shows; the changes themselves stay as they were
        for o in c["options"].values():
            rep = o["report"]
            if rep.get("learned") in LEARNED:
                rep["learned"] = LEARNED[rep["learned"]]
            for row in rep["direct"] + rep["automatic"]:
                row["reason"] = REASON.get(row.get("reason", ""), row.get("reason", ""))
    ids = {e["id"] for e in g["edges"]}
    for c in corr.values():
        for o in c["options"].values():
            for row in o["report"]["direct"] + o["report"]["automatic"]:
                assert key(*row["files"]) in ids, row["files"]
    T, B, EV, R, P, PNG, M = ("src/train.py", "configs/base.yaml", "src/evaluate.py", "results/main_results.csv",
                              "src/plot_results.py", "figures/accuracy_vs_shots.png", "src/leafproto_model.py")
    items = [
        {"id": "c_cfg", "level": "guide", "need": "train.py가 어떤 설정 파일을 읽는지 그래프에 안 보인다", "files": [T, B], "fix": "edge_confirm", "corr": "issue2",
         "guide": ["train.py와 base.yaml 사이 선이 너무 흐려서 평소에는 숨겨져 있습니다. 깜빡이는 선을 눌러 보세요.",
                   "오른쪽 [이 연결 고치기]에서 [중요한 연결로 표시]를 누르세요."],
         "notyet": "선이 아직 흐립니다. [중요한 연결로 표시]를 눌러야 굵어집니다.",
         "after": "선이 굵어졌습니다. 주황색으로 깜빡인 선은 ProjectWiki가 같이 굵게 한 연결입니다. 납득이 안 되면 오른쪽에서 [동의하지 않음]에 체크해 주세요.",
         "goal": {"edge": [T, B], "visible": True, "status": "confirmed"}},
        {"id": "c_out", "level": "problem", "need": "결과표(main_results.csv)가 evaluate.py를 만드는 것처럼 보인다", "files": [EV, R], "fix": "flip",
         "problem": "깜빡이는 선을 눌러 고쳐 보세요.",
         "hints": ["선을 누른 뒤 [방향 바꾸기]를 누르면 됩니다."],
         "wrongs": {"edge_wrong": "관계는 맞고 화살표만 거꾸로입니다. 숨기면 후배가 이 연결을 못 봅니다.",
                    "edge_irrelevant": "후배에게 필요한 연결이라 숨기면 안 됩니다. 화살표만 바로잡으면 됩니다.",
                    "edge_confirm": "선은 원래 굵었습니다. 문제는 화살표 방향입니다."},
         "after": "이제 evaluate.py에서 결과표로 화살표가 갑니다.",
         "goal": {"edge": [EV, R], "visible": True, "source": EV}},
        {"id": "c_plot", "level": "self", "need": "정확도 그림을 그리는 코드가 그 그림과 다른 그룹(다른 색)에 들어가 있다", "files": [P], "fix": "node_move", "look": [P, PNG], "where": "plot_results.py와 accuracy_vs_shots.png",
         "hints": ["두 파일을 눌러 오른쪽 그룹 표시를 비교해 보세요. 점 색이 다르면 다른 그룹입니다.",
                   "plot_results.py를 누르고 [그룹 옮기기]를 누른 다음, 그래프의 ‘결과와 그림’ 상자나 왼쪽 목록의 같은 그룹을 누르세요."],
         "wrongs": {"edge_confirm": "선은 굵어졌지만 plot_results.py는 여전히 다른 그룹(다른 색)입니다. 파일의 그룹은 [그룹 옮기기]로 바꿉니다."},
         "nofix": "그림을 그리는 코드가 그 그림과 같은 그룹에 있는지 한 번 더 보세요.",
         "after": "plot_results.py가 결과표, 정확도 그림과 같은 그룹으로 옮겨졌습니다.",
         "goal": {"node": P, "with": PNG}},
        {"id": "c_readme", "level": "self", "need": "README.md가 작은 점이라 처음에 열어 볼 파일인지 알기 어렵다", "files": ["README.md"], "fix": "node_level", "look": "README.md", "where": "README.md",
         "hints": ["점 크기는 파일의 중요도입니다. README.md를 누르면 오른쪽 [이 파일 고치기]에 중요도 버튼이 있습니다.",
                   "README.md를 누르고 중요도를 [상]으로 바꾸세요."],
         "wrongs": {"node_level": "중요도는 바뀌었지만 아직 가장 크지 않습니다. 처음 열어 볼 파일이면 [상]이 맞습니다.",
                    "edge_confirm": "선은 굵어졌지만 README.md 점은 그대로 작습니다. 점 크기는 파일의 중요도로 바꿉니다."},
         "after": "README.md가 큰 점이 되어 처음에 눈에 띕니다.",
         "goal": {"level": "README.md", "is": "top"}},
        {"id": "c_talk", "level": "self", "need": "정확도 그림에 코드와 상관없는 자료가 굵게 이어져 있다", "files": ["paper/talk_outline.md", PNG], "fix": "edge_irrelevant", "corr": "issue1", "look": PNG, "where": "accuracy_vs_shots.png와, 이 그림에 굵은 선으로 이어진 파일들",
         "hints": ["정확도 그림과 굵게 이어진 파일을 하나씩 눌러 보세요. 그림을 그리는 데도, 숫자를 만드는 데도 쓰이지 않는 파일이 하나 있습니다.",
                   "talk_outline.md는 발표 개요입니다. 그 선을 누르고 [숨기기] 줄에서 [이번 용도엔 필요 없음]을 누르세요."],
         "wrongs": {"edge_wrong": "선은 숨겨졌지만 [관계가 틀림]으로 숨겼습니다. 발표 개요에 이 그림이 들어가는 건 사실이라 [이번 용도엔 필요 없음]이 맞습니다."},
         "nofix": "정확도 그림과 굵게 이어진 파일 중에 그림을 다시 만드는 데 쓰이지 않는 것이 있는지 보세요.",
         "after": "선이 숨겨졌습니다. 같은 기준으로 발표·논문 자료끼리의 연결도 흐려졌습니다. 납득이 안 되면 [동의하지 않음]에 체크해 주세요.",
         "goal": {"edge": ["paper/talk_outline.md", PNG], "visible": False, "status": "removed_irrelevant"}},
    ]
    for it in items:
        if it.get("goal", {}).get("edge"):
            assert key(*it["goal"]["edge"]) in ids, it["id"]
    write(OUT / "check.json", {"meta": META, "graph": g, "corr": corr, "items": items})

    # scene 5: the wiki is rebuilt on s3. The same base mistakes come back (the generator does not know about the
    # feedback); the page replays the participant's feedback on top, as finalize.py does, and can show both. The
    # page's link to the paper follows the earlier feedback. The next student's look-ups are in build.py.
    g3 = at(hand, s3)["graph"]
    plant(g3)
    W = edge_of(g3, "site/index.html", "docs/method.md")
    W["score"] = 0.6        # "same method" between a web page and the method note: shown, and wrong
    readme = node_of(g3, "README.md")
    if readme["level"] == "top":
        readme["level"] = "bottom"
    F = edge_of(g3, "site/index.html", "paper/leafproto_draft_v2.pdf")
    follow = {"after": "c_talk", "rows": [{
        "files": [F["source"], F["target"]],
        "before": {"visible": True, "status": F["status"], "relation": F["relation"], "score": F["score"]},
        "after": {"visible": False, "status": "removed_by_corrector", "relation": F["relation"], "score": F["score"]},
        "reason": "새 프로젝트 페이지가 논문 초안을 소개합니다. 앞에서 발표 자료끼리의 연결이 인수인계에 필요 없다고 하셔서 같은 기준으로 숨겼습니다."}]}
    write(OUT / "final.json", {"meta": META, "graph": g3, "new": ADD3, "added2": ADD2, "follow": follow, "items": []})
    print("wrote", OUT)


if __name__ == "__main__":
    main()
