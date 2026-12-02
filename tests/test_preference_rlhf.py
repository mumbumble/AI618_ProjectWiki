from math import exp, log
from types import SimpleNamespace

import numpy as np
import pytest

from projectwiki.config import Config
from projectwiki.models.preference import get_corrector
from projectwiki.models.preference_rlhf import C_LOW, C_SPAN, KLAlignCorrector, RewardBestOfNCorrector, reference_confidence
from projectwiki.schema import Edge, FeedbackEvent, Graph, Node, edge_key
from projectwiki.srcs.finalize import finalize

PAIRS = [("a", "b"), ("a", "c"), ("b", "c"), ("d", "e"), ("d", "f"), ("e", "f"), ("c", "d")]


def setup(scores=None):
    names = "abcdef"
    nodes = [Node(id=n, path=f"{'x' if n in 'abc' else 'y'}/{n}.md", type="text", title=n, group=None) for n in names]
    edges = [Edge(id=edge_key(a, b), source=a, target=b, relation="mentions", reason="similar", direct=False,
                  score=(scores or {}).get((a, b), 0.6)) for a, b in PAIRS]
    rng = np.random.default_rng(0)
    emb = rng.normal(size=(len(names), 8))
    emb[:3] += 2.0  # two clusters: a b c and d e f
    emb /= np.linalg.norm(emb, axis=1, keepdims=True)
    record = SimpleNamespace(file_index={n: i for i, n in enumerate(names)}, file_emb=emb,
                             file_by_id={n.id: SimpleNamespace(path=n.path) for n in nodes})
    return Graph(nodes=nodes, edges=edges, groups=[]), record


FEEDBACK = [FeedbackEvent(type="edge_confirm", source="a", target="b"),
            FeedbackEvent(type="edge_irrelevant", source="d", target="e")]


def test_align_kl_is_the_closed_form_of_the_kl_objective():
    graph, record = setup()
    method = KLAlignCorrector(Config(), beta=0.5)
    reward, label, *_ = method.rm.fit(graph, FEEDBACK, record)
    out = method.correct(graph, FEEDBACK, record)
    for e in graph.edges:
        if e.id in label:
            assert e.id not in out.edge_scores
            continue
        c = reference_confidence(e)
        z = log(c / (1 - c)) + reward[e.id] / 0.5
        p = 1 / (1 + exp(-z))
        assert out.edge_scores[e.id] == pytest.approx(min(1, max(0, (p - C_LOW) / C_SPAN)))
        assert (e.id in out.hide) == (z < 0)
    # the Bradley-Terry fit puts the preferred edge above the dispreferred one
    assert reward[edge_key("a", "b")] > reward[edge_key("d", "e")]


def test_align_kl_large_beta_keeps_the_first_graph():
    graph, record = setup()
    out = KLAlignCorrector(Config(), beta=1e6).correct(graph, FEEDBACK, record)
    assert not out.hide
    for e in graph.edges:
        if e.id in out.edge_scores:
            assert out.edge_scores[e.id] == pytest.approx(e.score, abs=1e-4)


def test_align_kl_needs_both_kinds_of_feedback():
    graph, record = setup()
    out = KLAlignCorrector(Config()).correct(graph, FEEDBACK[:1], record)
    assert not out.edge_scores and not out.hide


def test_best_of_n_rm_picks_the_best_candidate_and_falls_back():
    graph, record = setup()
    cfg = Config()
    out = RewardBestOfNCorrector(cfg).correct(graph, FEEDBACK, record)
    rows = out.selection["candidates"]
    assert [r["scale"] for r in rows] == [0.0] + sorted(cfg.best_of_n_scales)
    assert out.selection["scale"] == max(rows, key=lambda r: r["objective"])["scale"]
    finalize(graph, out, FEEDBACK, cfg)  # the chosen proposal is a valid correction
    # only one kind of feedback: no pair for a reward model, so best-of-n decides
    single = RewardBestOfNCorrector(cfg).correct(graph, [FEEDBACK[1]], record)
    assert "approvals" in single.selection


def test_both_load_by_module_path():
    for cls in (KLAlignCorrector, RewardBestOfNCorrector):
        assert isinstance(get_corrector(f"projectwiki.models.preference_rlhf:{cls.__name__}", Config()), cls)
