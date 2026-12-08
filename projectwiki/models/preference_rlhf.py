"""Model stage 4, two more preference methods that follow the RLHF recipe of Lecture 22 (reward model, then a
KL-regularized policy) on the graph.

The graph is read as a policy: for every proposed edge e it shows or hides e. The pipeline's graph is the reference
policy pi_ref. Its confidence that e should be shown is c(e) = 0.5 + 0.45 * clip(score(e), 0, 1): an edge on screen is
at least an even bet, and a high score makes it harder to move.

- align-kl: a Bradley-Terry reward model r(e) fit on (preferred, dispreferred) edge pairs from the feedback, exactly
  the reward-modelling step of RLHF, then the closed-form optimum of the KL-regularized objective
      max_pi  E_pi[r] - beta * KL(pi || pi_ref)   =>   pi*(show e) ∝ pi_ref(show e) * exp(r(e) / beta)
  For a show/hide choice this is logit pi*(e) = logit c(e) + r(e) / beta. An edge is hidden when pi* prefers hiding
  it. beta is the KL weight: small beta follows the reward model, large beta stays with the first graph. Read the
  other way, r(e) = beta * log pi*(e) / pi_ref(e) is the implicit reward of DPO.
- best-of-n-rm: Best-of-N under the same objective. The N candidates are the drift method at several kernel scales
  (attraction and repulsion fields, Lecture 16) plus the first graph itself (no generalization). The reward model
  above scores each candidate with J = sum_e r(e) * shown(e) + beta * sum_e log pi_ref(choice(e)), over the edges the
  user did not touch, and the best candidate is returned. With feedback of one kind only (no pair to fit a reward
  model) it falls back to best-of-n.

Feedback read as preferences: edge_confirm and edge_add are preferred, edge_irrelevant and edge_wrong dispreferred
(as in align). Every (preferred, dispreferred) pair is one Bradley-Terry comparison.

The two methods are not registered in preference.CORRECTORS, so this file adds them without changing preference.py.
Use them by module path, the way preference.py describes for any method:
    projectwiki build <folder> --corrector projectwiki.models.preference_rlhf:KLAlignCorrector
    projectwiki build <folder> --corrector projectwiki.models.preference_rlhf:RewardBestOfNCorrector
benchmark/eval/run_eval_rlhf.py adds them to the benchmark. Lecture links and results: docs/PREFERENCE_METHODS.md.
"""
from __future__ import annotations

from dataclasses import replace
from math import log

import numpy as np

from ..config import Config
from ..schema import VISIBLE_STATUS, Edge, FeedbackEvent, Graph, edge_key
from ..srcs.finalize import finalize
from ..srcs.record import Record
from .preference import LR, STEPS, AlignCorrector, BestOfNCorrector, Correction, DriftCorrector

# KL weight beta. Chosen from the benchmark sweep (docs/PREFERENCE_METHODS.md): smaller follows the reward model further
# and also loses more correct edges; larger leaves the first graph as it is.
ALIGN_KL_BETA = 0.5
BON_RM_BETA = 0.25
C_LOW, C_SPAN = 0.5, 0.45  # reference confidence c(e) = C_LOW + C_SPAN * clip(score)
POS = ("edge_confirm", "edge_add")
NEG = ("edge_irrelevant", "edge_wrong")


def reference_confidence(edge: Edge) -> float:
    return C_LOW + C_SPAN * min(1.0, max(0.0, edge.score))


def logit(p: float) -> float:
    return log(p / (1.0 - p))


class _RewardModel:
    """Bradley-Terry reward over edges, P(a preferred to b) = sigmoid(r(a) - r(b)), fit on the feedback pairs."""

    def __init__(self, cfg: Config):
        self.align = AlignCorrector(cfg)  # same features and L2 as align, so the two differ only in the update

    def fit(self, graph: Graph, feedback: list[FeedbackEvent], record: Record):
        edges = {e.id: e for e in graph.edges}
        label: dict[str, int] = {}
        for ev in feedback:  # later events win
            if ev.type in POS or ev.type in NEG:
                key = edge_key(ev.source, ev.target)
                label[key] = 1 if ev.type in POS else 0
                if key not in edges and ev.type in POS:  # a user-added edge needs features too
                    edges[key] = Edge(id=key, source=ev.source, target=ev.target, relation=ev.relation or "user",
                                      reason="user", direct=True, score=1.0, origin="user")
        pos = [k for k, v in label.items() if v == 1 and k in edges]
        neg = [k for k, v in label.items() if v == 0 and k in edges]
        if not pos or not neg:
            return None
        order = list(edges)
        row = {k: i for i, k in enumerate(order)}
        x = self.align.features([edges[k] for k in order], record, {n.id: n.group for n in graph.nodes})
        diff = np.stack([x[row[a]] - x[row[b]] for a in pos for b in neg])
        w = np.zeros(x.shape[1])
        for _ in range(STEPS):  # gradient descent on the Bradley-Terry negative log-likelihood, L2 as in align
            p = 1.0 / (1.0 + np.exp(-(diff @ w)))
            w -= LR * (-(diff * (1.0 - p)[:, None]).mean(0) + self.align.l2 * w)
        s = x @ w
        # BT rewards are defined up to a constant; 0 is set halfway between preferred and dispreferred edges
        mid = (s[[row[k] for k in pos]].mean() + s[[row[k] for k in neg]].mean()) / 2
        reward = {k: float(s[row[k]] - mid) for k in order}
        acc = float(((diff @ w) > 0).mean())
        return reward, label, len(pos), len(neg), acc


class KLAlignCorrector:
    name = "align-kl"

    def __init__(self, cfg: Config, beta: float = ALIGN_KL_BETA):
        self.rm, self.beta = _RewardModel(cfg), beta

    def correct(self, graph: Graph, feedback: list[FeedbackEvent], record: Record) -> Correction:
        fit = self.rm.fit(graph, feedback, record)
        if fit is None:
            return Correction(notes=["align-kl needs at least one preferred and one dispreferred edge"])
        reward, label, n_pos, n_neg, acc = fit
        out = Correction(notes=[f"Bradley-Terry reward on {n_pos} x {n_neg} pairs (train accuracy {acc:.2f}), "
                                f"KL weight beta={self.beta:g}"])
        for e in graph.edges:
            if e.id in label or e.status != "proposed":
                continue
            c, r = reference_confidence(e), reward[e.id]
            z = logit(c) + r / self.beta  # logit of the KL-regularized optimum pi*(show e)
            p = 1.0 / (1.0 + np.exp(-z))
            # back on the score scale through the inverse of c(e), so zero reward leaves the score as it was
            out.edge_scores[e.id] = float(min(1.0, max(0.0, (p - C_LOW) / C_SPAN)))
            if z < 0:
                out.hide.append(e.id)
                out.explanations[e.id] = (f"선호 보상 {r:+.2f}: 처음 그래프 확신 {c:.2f}에서 KL 정규화 최적 정책이 숨기는 쪽 "
                                          f"(표시 확률 {p:.2f}, beta={self.beta:g})")
            elif r > 0 and p > c + 0.02:
                out.explanations[e.id] = f"선호 보상 {r:+.2f}: 표시 확률 {c:.2f} → {p:.2f} (beta={self.beta:g})"
        out.notes.append(f"{len(out.hide)} edges hidden, {len(out.explanations) - len(out.hide)} reinforced")
        return out


class RewardBestOfNCorrector:
    name = "best-of-n-rm"

    def __init__(self, cfg: Config, beta: float = BON_RM_BETA):
        self.cfg, self.beta = cfg, beta
        self.rm = _RewardModel(cfg)
        self.scales = sorted(set(cfg.best_of_n_scales))

    def correct(self, graph: Graph, feedback: list[FeedbackEvent], record: Record) -> Correction:
        fit = self.rm.fit(graph, feedback, record)
        if fit is None:
            out = BestOfNCorrector(self.cfg).correct(graph, feedback, record)
            out.notes.append("best-of-n-rm: no preferred/dispreferred pair for a reward model, used best-of-n")
            return out
        reward, label, n_pos, n_neg, acc = fit
        held = [e for e in graph.edges if e.id not in label and e.status == "proposed"]
        conf = {e.id: reference_confidence(e) for e in held}

        def objective(candidate: Graph) -> float:
            status = {e.id: e.status for e in candidate.edges}
            j = 0.0
            for e in held:
                shown = status.get(e.id) in VISIBLE_STATUS
                j += reward[e.id] * shown + self.beta * log(conf[e.id] if shown else 1.0 - conf[e.id])
            return j

        rows, best = [], None
        for scale in [0.0] + self.scales:  # 0: the first graph, no generalization
            if scale == 0.0:
                config, proposal = self.cfg, Correction()
            else:
                config = replace(self.cfg, drift_gain=self.cfg.drift_gain * scale, drift_tau=self.cfg.drift_tau * scale)
                proposal = DriftCorrector(config).correct(graph, feedback, record)
            j = objective(finalize(graph, proposal, feedback, config))
            rows.append({"scale": scale, "objective": j, "hidden": len(proposal.hide)})
            if best is None or j > best[0] + 1e-9:  # ascending scales, so ties keep the weaker drift
                best = (j, proposal, scale)
        _, winner, chosen = best
        winner.selection = {"scale": chosen, "candidates": rows, "beta": self.beta, "pairs": n_pos * n_neg,
                            "reward_train_accuracy": acc, "scored_edges": len(held)}
        winner.notes.append(f"Best-of-N (reward model + KL, beta={self.beta:g}) chose drift scale {chosen:g} "
                            f"from {len(rows)} candidates")
        return winner
