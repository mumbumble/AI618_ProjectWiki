# ProjectWiki: Evidence-Grounded, Purpose-Aware Relation Maps for Research Project Folders

**Inhyeok Jeong · Hyewon Park · Junyeong Song · Suhjung Koo**<br>
KAIST AI618 term project, Team 04

[Demo video](#demo-video) · [Benchmark](benchmark/) · [Results](benchmark/RESULTS.md) · [User study](user_study_v3/) · [Detailed usage (Korean)](docs/USAGE.md)

![ProjectWiki viewer](assets/viewer.png)

ProjectWiki turns a research project folder (papers, code, configs, data, figures, notes) into a map of how its files relate. Every link has a relation type, a direction, and a passage from each file, so the user can check why two files are connected. The map is built for a stated purpose, such as preparing a talk or handing over code, and the user corrects it with direct edits: move files between groups, approve, add or remove links, set importance. Direct edits are always kept, and the system carries them over to similar links the user did not touch.

## Demo video

[![ProjectWiki demo (1:36)](assets/demo/projectwiki_demo.webp)](assets/demo/projectwiki_demo.mp4)

The demo plays here without sound. [Watch it with narration (1:36, mp4)](assets/demo/projectwiki_demo.mp4).

## Highlights

- **Evidence-grounded links.** For each candidate file pair, a cross-encoder picks the best pair of passages, an LLM judges the relation (one of twelve types such as *implements*, *uses*, *produces*, *describes*) and its direction, and quotes are checked against the source text.
- **Purpose before the map.** A setup page asks what the wiki is for and a few yes/no questions on file pairs. The answers shape the first map.
- **Corrections as preferences.** Structured edits are replayed last. Removals marked "not needed for this purpose" carry over to similar links through the kernel and KL-regularized preference methods covered in the course (drift, Best-of-N, align-KL).
- **Overview first.** Groups, three importance levels, and 2D, group-card and 3D views.

## Results

The benchmark has 20 project folders (10 open-source, 10 synthetic; 433 files) with human-annotated ground-truth maps and 120 purpose and correction pairs. Both LLM conditions used a GPT model for the LLM steps. Macro average over projects, %:

| | ProjectWiki | Similarity only | LLM only |
|---|---:|---:|---:|
| Link F1 | 77.8 | 76.5 | **79.4** |
| Typed F1 (relation type also correct) | **65.4** | – | 60.8 |
| Relation accuracy on matched pairs | **82.2** | – | 75.2 |
| Links with a verified quote | **100** | 100 | 0 |
| Explicit-link recall | **100** | 100 | 81.3 |

The link F1 gap to LLM only is not significant (−1.6, 95% interval −6.0 to +1.8). With up to 16 simulated feedback events, F1 on links the user did not touch rises from 68.4 to 74.2 for a code-focused user (drift) and from 57.4 to 60.1 for a document-focused user (Best-of-N). Full results are in [benchmark/RESULTS.md](benchmark/RESULTS.md).

In a user study with 17 participants, 16 found the right file with ProjectWiki, against 8 each with a map of the links written in the files (as in Obsidian) and a similarity map. Fifteen chose ProjectWiki as the most useful map.

## Installation

You need Python 3.11 with conda (without conda, the script creates `.venv`), about 10 GB of disk for PyTorch and two models, and a logged-in [Claude Code](https://claude.ai/code) CLI or an Anthropic API key. An NVIDIA GPU is recommended; CPU and Apple MPS work but are slow.

```bash
git clone https://github.com/mumbumble/AI618_ProjectWiki.git && cd AI618_ProjectWiki
bash scripts/setup.sh                                           # Linux, WSL, macOS (--cpu without a GPU)
```

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1      # Windows (-Cpu without a GPU)
```

The script installs the environment, PyTorch 2.7.1, the dependencies and the two models (bge-m3, bge-reranker-v2-m3), then runs `projectwiki doctor`.

## Quick start

```bash
projectwiki build ~/my_project --setup --language English     # purpose and pair questions → map → corrections → approve
projectwiki build examples/sample_project -o runs/sample --open
projectwiki build ~/my_project --no-llm                       # without LLM calls
```

`--setup` opens the browser. After the user approves the map, the graph, the viewer and a Markdown wiki are saved to `approved_wiki/`. Summaries are in Korean unless `--language English` is given. Other commands (`correct`, `view`, `report`, `obsidian`, `doctor`) and every option are listed in [docs/USAGE.md](docs/USAGE.md).

## How it works

```mermaid
flowchart LR
  S[Purpose and pair answers<br/>--setup] -.-> M3
  S -.-> M4
  A[Project folder] --> I[Ingest<br/>evidence chunks] --> R1[Summaries, image descriptions<br/>LLM]
  R1 --> M1[1 Encoding<br/>bge-m3] --> M2[2 Clustering] --> M3[3 Structure<br/>reranker + LLM judgment]
  M3 --> M4[4 Preference] --> F[Final graph<br/>direct edits replayed] --> M5[5 Viewer]
  M5 -. user feedback .-> M4
  M5 --> W[Approved wiki]
  classDef model fill:#dbe9f7,stroke:#4e79a7,color:#1f2328
  class M1,M2,M3,M4,M5 model
```

| Stage | Code | What it does |
|---|---|---|
| 1 Encoding | [`encoder.py`](projectwiki/models/encoder.py) | Embeds evidence chunks and file summaries with bge-m3 |
| 2 Clustering | [`clustering.py`](projectwiki/models/clustering.py) | Groups files by embedding and folder distance; an LLM names each group |
| 3 Structure | [`structure.py`](projectwiki/models/structure.py) | Picks the best evidence pair for each candidate link (bge-reranker-v2-m3), judges relation and direction with an LLM, verifies quotes |
| 4 Preference | [`preference.py`](projectwiki/models/preference.py), [`preference_rlhf.py`](projectwiki/models/preference_rlhf.py) | Carries feedback over to untouched links: `drift` (default), `best-of-n` (default with `--setup`), `align`, `align-kl`, `best-of-n-rm` |
| 5 Viewer | [`visualization.py`](projectwiki/models/visualization.py) | 2D, group-card and 3D views, evidence, corrections, Obsidian export |

The code between stages is in [`projectwiki/srcs/`](projectwiki/srcs). [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) gives each stage's inputs and outputs, and [docs/PREFERENCE_METHODS.md](docs/PREFERENCE_METHODS.md) relates the correction methods to the course material (MMD and drifting fields, reward models and KL regularization).

## Benchmark

[`benchmark/`](benchmark/) holds the 20 project folders with their ground truth ([`gt/`](benchmark/gt/)), the evaluation code ([`eval/`](benchmark/eval/)), and a page that draws every ground-truth map ([`gt_graphs.html`](benchmark/gt_graphs.html)). The ground-truth design and the metrics are described in [benchmark/README.md](benchmark/README.md) (Korean).

```bash
for d in benchmark/gt/*/; do p=$(basename $d)                  # 1. maps from the three systems
  projectwiki build $d/project -o runs/bench_nollm/$p --no-llm --corrector baseline
  projectwiki build $d/project -o runs/bench/$p --llm-model claude-haiku-5-5 --corrector baseline
  python benchmark/eval/llm_only_baseline.py runs/bench/$p
done
python benchmark/eval/run_eval.py      # 2. scores and feedback simulation -> runs/bench/results/RESULTS.md
python benchmark/eval/analyze.py       # 3. analysis -> runs/bench/results/ANALYSIS.md
```

These commands use Claude for the LLM steps; the reported numbers used a GPT model with the same prompts.

## Repository

```
projectwiki/     models/ (the five stages), srcs/ (ingest, setup, feedback, approval, LLM, viewer template), cli.py
benchmark/       ground truth, evaluation code, results
user_study_v3/   the user study (user_study/ and user_study_v2/ are earlier versions)
docs/            ARCHITECTURE.md, PREFERENCE_METHODS.md, USAGE.md
examples/        sample project folder, preference and feedback examples
scripts/         setup and model download
tests/           pytest (no GPU or API key needed; viewer tests need Node.js 18+)
```

Run the tests with `pytest -q`. [CONTRIBUTING.md](CONTRIBUTING.md) describes how to add a new clustering or correction method.

## Acknowledgments

ProjectWiki uses [bge-m3](https://huggingface.co/BAAI/bge-m3), [bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3), [vis-network](https://visjs.github.io/vis-network/) and [3d-force-graph](https://github.com/vasturiano/3d-force-graph). The open-source projects in the benchmark keep their original licenses, stored in `benchmark/gt/<project>/LICENSE`.
