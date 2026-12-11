# ProjectWiki

연구 프로젝트 폴더(논문·코드·노트·그림)를 파일 사이 관계와 그 근거를 담은 위키 그래프로 정리합니다. 사용자가 고친 내용은 유지되고, 고치지 않은 비슷한 연결에도 반영됩니다. KAIST AI618 Team 04 텀 프로젝트입니다.

![viewer](assets/viewer.png)

- 파일마다 요약·역할·중요도(상·중·하)가 붙고, 파일끼리의 연결에는 양쪽 원문 근거가 달립니다.
- 위키의 용도(예: 발표 준비, 코드 인수인계)를 정하면 그 용도에 맞게 연결을 정리합니다.
- 연결·그룹·중요도를 화면에서 고치고, 완성한 위키를 그래프·뷰어·Markdown으로 내보냅니다.

## 데모 영상

[![ProjectWiki 데모 영상 (1분 34초)](assets/demo/projectwiki_demo_poster.jpg)](assets/demo/projectwiki_demo.mp4)

<!-- README 안에서 바로 재생하려면: GitHub 웹에서 이 파일을 편집해 이 줄 자리에 assets/demo/projectwiki_demo.mp4를 끌어다 놓고, 바로 위 미리보기 줄을 지운 뒤 커밋합니다. -->

## 논문 자료 (Paper materials)

리포트 “ProjectWiki: Evidence-Grounded, Purpose-Aware Relation Maps for Research Project Folders”에 쓴 코드, 벤치마크, 영상입니다.

| 자료 | 위치 |
|---|---|
| 데모 영상 (1분 34초, 영어 내레이션) | [assets/demo/projectwiki_demo.mp4](assets/demo/projectwiki_demo.mp4) |
| 시스템 코드 (4장) | [projectwiki/](projectwiki/). 다섯 모델 단계는 [projectwiki/models/](projectwiki/models/), 구조는 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| 교정 방법 (4.4절, 부록 C) | [docs/PREFERENCE_METHODS.md](docs/PREFERENCE_METHODS.md) |
| 벤치마크 (5장, 부록 D·E) | [benchmark/](benchmark/): 프로젝트 20개와 정답 그래프([gt/](benchmark/gt/)), 평가 코드([eval/](benchmark/eval/)), 결과([RESULTS.md](benchmark/RESULTS.md)), 정답 그래프 보기([gt_graphs.html](benchmark/gt_graphs.html)) |
| 사용자 스터디 (6장, 부록 F) | [user_study_v3/](user_study_v3/) |

## 빠른 시작

```bash
git clone git@github.com:mumbumble/AI618_ProjectWiki.git && cd AI618_ProjectWiki
bash scripts/setup.sh                      # 환경과 모델 설치
projectwiki build ~/my_project --setup     # 브라우저에서 용도 입력 → 그래프 확인과 교정 → 최종 승인
```

LLM 없이 돌리려면 `--no-llm`을 붙입니다. 예제 폴더는 `examples/sample_project`입니다.

## 사용법

### 위키 만들기 (`--setup`)

1. 위키 용도를 고르거나 직접 적습니다.
2. 추천된 파일 쌍마다 함께 볼지, 어느 방향으로 이을지 답합니다. 이 답으로 첫 그래프를 만듭니다.
3. 그래프를 고치고 `피드백 반영하기`를 누르면 비슷한 연결까지 같이 정리됩니다.
4. `최종 승인`을 누르면 그래프·뷰어·Markdown 위키가 `approved_wiki/`에 저장됩니다.

### 뷰어 (`view.html`)

브라우저로 엽니다(인터넷 필요).

| 왼쪽: 파일 탐색기 | 가운데: 그래프 | 오른쪽: 내용과 근거 |
|---|---|---|
| 폴더 트리, 파일 검색, 그룹 목록(켜고 끄기, 추가·삭제, 파일 옮기기) | 2D / 3D / 그룹 카드, 연결 편집, 표시 설정, 라이트 모드 | 선택한 파일·연결의 요약과 원문 근거, 반영 대기 중인 피드백 |

- **표시:** 노드 색은 그룹, 크기는 연결 수입니다. 진한 선은 직접 근거, 옅은 선은 추론이고, 방향이 있는 관계는 화살표로 그립니다. 보라 선은 승인, 초록 선은 사용자가 추가한 연결, 빨간 점선은 숨긴 연결('표시 설정 → 숨긴 연결')입니다.
- **연결:** 누르면 관계와 양쪽 원문 인용이 나옵니다. 승인하거나, 사유(관계가 틀림 / 이번 목적에는 필요 없음)를 골라 지우거나, 대상·방향·관계 이름을 바꿉니다. 두 노드를 차례로 눌러 새 연결을 추가합니다.
- **파일:** 누르면 요약과 내용 미리보기가 나오고 중요도를 바꿀 수 있습니다. 그룹은 왼쪽 목록에서 옮기고 추가·삭제합니다.
- **중요도:** 처음에는 표시된 연결의 PageRank 순위로 정하고, 사용자가 바꾸면 그 값으로 고정됩니다.
- `--setup` 없이 연 뷰어에서는 `피드백 파일 저장`으로 받은 `feedback.jsonl`을 `projectwiki correct`로 반영합니다.

### 명령

```bash
projectwiki build <폴더> --setup                     # 브라우저에서 용도 입력부터 최종 승인까지
projectwiki build <폴더> --purpose "다음 주 발표 준비" # 용도를 글로 주고 바로 빌드
projectwiki build examples/sample_project -o runs/sample --open
projectwiki correct runs/sample --feedback feedback.jsonl --open   # 저장한 피드백 반영
projectwiki view runs/sample --open                  # 뷰어만 다시 만들기
projectwiki report runs/sample --open                # 단계별 확인 리포트 stages.html
projectwiki obsidian runs/sample vault/              # Obsidian 볼트로 내보내기
projectwiki doctor                                   # 환경 점검
```

| 옵션 | 뜻 |
|---|---|
| `--setup` | 빌드 전에 브라우저에서 용도와 파일 쌍 선호를 받음. 교정 방법 기본값은 `best-of-n` |
| `--purpose "..."` | 위키 용도 |
| `--prefs prefs.json` | 군집화 선호 입력 ([예시](examples/prefs.example.json)) |
| `--clusterer` / `--corrector` | 군집화 `pref`(기본)·`baseline`, 교정 `drift`(기본)·`best-of-n`·`align`·`baseline`. `패키지.모듈:클래스`도 가능(예: `projectwiki.models.preference_rlhf:KLAlignCorrector`) |
| `--llm-backend cli\|api` | Claude 연결 방식 (기본 `cli`) |
| `--llm-model` | 관계 판정·그림 설명 모델 (기본 `claude-sonnet-5-5`, 아끼려면 `claude-haiku-5-5`) |
| `--no-llm` | LLM 단계(요약·그림 설명·관계 판정)를 끔 |
| `--no-rerank` | 근거 쌍을 코사인으로만 고름 |
| `--language English` | 요약·설명 언어 (기본 Korean) |
| `--config cfg.json` | [`config.py`](projectwiki/config.py)의 다른 설정값 바꾸기 |

### 출력 폴더

`-o`가 없으면 `<폴더>/.projectwiki`에 만듭니다.

```
runs/sample/
  view.html            뷰어                     final_graph.json   최종 그래프
  approved_wiki/       최종 승인한 그래프·뷰어·Markdown 위키
  feedback.jsonl       누적 피드백 (실행할 때마다 다시 적용)
  graph.json           교정 전 그래프           correction.json    선호도 반영 결과
  record/              파일·근거 조각·벡터       prefs.json         사전 선호 (--setup)
  stages.html          단계별 확인 리포트        run_info.json      변경 감지·단계별 시간
  cache/               임베딩·LLM 응답 캐시
```

## 설치

필요한 것:

- Python 3.11과 conda(Miniconda/Anaconda). conda가 없으면 스크립트가 `.venv`를 만듭니다.
- NVIDIA GPU 권장. CPU나 Apple MPS에서도 돌지만 느립니다.
- 디스크 약 10GB (PyTorch와 모델 4.5GB)
- LLM: Claude Code CLI 로그인(기본) 또는 Anthropic API 키. 없으면 `--no-llm`

```bash
bash scripts/setup.sh          # Linux / WSL / macOS   (GPU가 없으면 --cpu)
```

```powershell
# Windows PowerShell, conda를 쓸 수 있는 터미널에서
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1     # GPU가 없으면 -Cpu
```

conda 환경, PyTorch 2.7.1, 의존성, 모델 두 개(bge-m3, bge-reranker-v2-m3)를 설치하고 `projectwiki doctor`로 점검합니다.

<details>
<summary>직접 설치</summary>

```bash
conda create -n projectwiki python=3.11 -y && conda activate projectwiki
pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cu126   # NVIDIA GPU
# pip install torch==2.7.1                                                    # macOS / CPU
pip install -r requirements-dev.txt
pip install -e . --no-deps
python scripts/download_models.py      # bge-m3, bge-reranker-v2-m3 (약 4.5GB)
```
</details>

### Claude 연결

| | 구독 계정 (기본, `--llm-backend cli`) | API 키 (`--llm-backend api`) |
|---|---|---|
| 준비 | Claude Code CLI 설치 후 `claude auth login` | `cp .env.example .env` 후 `ANTHROPIC_API_KEY` 입력 |
| 비용 | 구독 사용 한도에서 차감* | 토큰당 과금 (Sonnet 5.5 $2/$10, Haiku 5.5 $0.10/$0.50 per MTok) |
| 속도 | 호출당 약 5초, 동시 4개 | 더 빠름, 동시 8개 |
| 추천 | 테스트, 작은 폴더 | 큰 폴더, 반복 실험 |

\* 추가 사용량(extra usage)을 켜 두면 한도를 넘긴 만큼 과금됩니다.

Claude Code 설치는 `curl -fsSL https://claude.ai/install.sh | bash`입니다(WSL이면 WSL 안에). 한도를 아끼려면 `--llm-model claude-haiku-5-5`를 씁니다.

## 작동 방식

```mermaid
flowchart LR
  S[사전 선호 입력<br/>--setup] -.-> M2
  A[프로젝트 폴더] --> I[파일 입력<br/>근거 조각] --> R1[그림 설명·요약<br/>LLM]
  R1 --> M1[① 인코딩<br/>bge-m3] --> R2[프로젝트 레코드]
  R2 --> M2[② 군집화] --> M3[③ 구조 생성<br/>reranker + LLM 판정]
  M3 --> M4[④ 선호도 반영] --> F[최종 그래프<br/>직접 편집 재적용] --> M5[⑤ 시각화<br/>뷰어]
  M5 -. 사용자 피드백 .-> M4
  M5 --> W[최종 승인<br/>그래프·위키 고정]
  classDef model fill:#dbe9f7,stroke:#4e79a7,color:#1f2328
  class M1,M2,M3,M4,M5 model
```

| 모델 단계 | 파일 | 하는 일 | 모델·방법 |
|---|---|---|---|
| 1 인코딩 | [`encoder.py`](projectwiki/models/encoder.py) | 근거 조각과 파일 요약을 벡터로 | bge-m3 |
| 2 군집화 | [`clustering.py`](projectwiki/models/clustering.py) | 파일 → 그룹, 사용자 선호 반영 | `pref`(중요 파일·쌍 평가·가이드), `baseline` |
| 3 구조 생성 | [`structure.py`](projectwiki/models/structure.py) | 후보 연결 → 근거 쌍 선택 → 관계·방향·직접/추론 판정, 인용 검증 | bge-reranker-v2-m3, LLM 판정(기본 Claude Sonnet 5.5) |
| 4 선호도 반영 | [`preference.py`](projectwiki/models/preference.py), [`preference_rlhf.py`](projectwiki/models/preference_rlhf.py) | 사용자 피드백을 고치지 않은 연결에 일반화 | `drift`, `best-of-n`, `align`, `align-kl`, `best-of-n-rm`, `baseline` |
| 5 시각화 | [`visualization.py`](projectwiki/models/visualization.py) | 뷰어(2D·3D·그룹 카드, 근거, 교정, 피드백), Obsidian 볼트 | vis-network, 3d-force-graph |

단계 사이의 데이터 준비(파일 → 근거 조각, 요약·그림 설명, 직접 편집 재적용)와 사전 선호 입력·최종 승인은 [`projectwiki/srcs/`](projectwiki/srcs)에 있습니다. 단계별 입출력은 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)에 있습니다.

선호도 반영 방법의 식과 강의 내용(MMD·drifting field, RLHF 보상 모델·KL 정규화)의 대응은 [docs/PREFERENCE_METHODS.md](docs/PREFERENCE_METHODS.md)에 있습니다.

## 평가

**벤치마크** ([benchmark/](benchmark/README.md)): 프로젝트 20개(실제 10, 모의 10)의 정답 그래프와 교정 정답 120쌍. 2026-12-01 결과(LLM 판정은 GPT, [RESULTS.md](benchmark/RESULTS.md)):

- 연결 F1은 LLM 단독과 같은 수준(77.8 vs 79.4, 차이의 95% 구간이 0 포함)이고, 관계까지 맞힌 F1은 가장 높습니다(65.4 vs 60.8).
- 모든 연결에 원문 근거가 붙고, 명시적 연결(import·링크)을 하나도 놓치지 않습니다.
- 피드백 16개에서 고치지 않은 연결의 F1이 코드 작업자 +5.8(drift), 문서 작업자 +2.6(Best-of-N) 오릅니다.

**사용자 스터디** ([user_study_v3/](user_study_v3/README.md)): 선배 프로젝트를 이어받는 이야기로 세 정리 비교, 용도별 위키, 피드백 교정, 다시 만든 위키 넘겨주기를 진행하는 HTML 한 파일입니다.

## 개발

### 프로젝트 구조

```
AI618_ProjectWiki/
├── projectwiki/
│   ├── models/               모델 5단계: encoder · clustering · structure · preference(+ preference_rlhf) · visualization
│   ├── srcs/                 단계 사이 데이터 준비, 사전 선호 입력, 피드백, 승인, LLM 연결, 리포트, 뷰어 템플릿
│   ├── pipeline.py · cli.py · config.py · schema.py
├── benchmark/                정답(gt/), 평가 코드(eval/), 설명(README.md), 결과(RESULTS.md)
├── user_study_v3/            사용자 스터디 (user_study/, user_study_v2/는 앞 버전)
├── docs/                     ARCHITECTURE.md, PREFERENCE_METHODS.md
├── examples/                 예제 프로젝트 폴더, prefs·feedback 예시
├── scripts/                  설치·모델 다운로드 스크립트
└── tests/                    pytest
```

폴더별 `README.md`에 파일 역할이, [CONTRIBUTING.md](CONTRIBUTING.md)에 새 방법을 넣는 절차가 있습니다.

### 테스트

```bash
pytest -q
```

GPU와 API 키 없이 돕니다(TF-IDF 인코더, 가짜 LLM 클라이언트). 뷰어 테스트는 Node.js 18 이상이 필요합니다.

### 하지 않은 것

- 그래프 정렬도(Gromov–Wasserstein)와 노드 매칭(최적 수송): 노드가 파일 ID로 고정이라 그래프를 맞출 필요가 없고, 파일 쌍 단위 P/R/F1로 평가합니다.
- 2D 그래프와 그룹 카드를 한 화면에 합치기: 2D 배치 개선으로 대신했습니다.
- 뷰어 이미지 썸네일: 그림은 LLM이 쓴 설명으로 보여 줍니다.

<details>
<summary>실제 폴더 실행 기록 (2026-11-05)</summary>

| 확인 항목 | 결과 |
|---|---|
| 예제 폴더, `--llm-backend cli` (Sonnet 판정 + Haiku 요약) | 파일 14개 요약·그림 설명, 연결 33개 모두 관계·라벨·검증된 인용. 52회 호출, 3분 20초 |
| AI618 프로젝트 폴더 (파일 133개), `--llm-model claude-haiku-5-5` | 근거 조각 1008개, 이미지 45개 설명, 그룹 14개, 후보 437개 판정(16개 탈락). 579회 호출, 21분 30초, API 환산 $19.6 |
| 같은 폴더에 예시 피드백 9개 | `drift` 숨김 35·강화 37, `align` 숨김 8·강화 5, 직접 편집 9/9 유지 |
| 증분 갱신 (파일 1개 수정, 1개 추가) | 변경 2건 감지, 새로 인코딩한 조각 2개, 직접 편집 9/9 유지 |

</details>

## 문제 해결

| 증상 | 해결 |
|---|---|
| `AutoModel requires PyTorch >= 2.6` | torch가 오래됨. 설치 절의 PyTorch 명령을 다시 실행 |
| `ANTHROPIC_API_KEY is not set` | `--llm-backend api`일 때만 필요. `.env`에 키를 넣거나 기본값 `cli`, 또는 `--no-llm` |
| `claude CLI not found` | Claude Code를 설치하고 `claude auth login`. WSL이면 WSL 안에 설치 |
| `claude CLI returned no structured output` 경고가 많음 | 로그인 만료(`claude auth status`) 또는 구독 한도 도달. 같은 명령을 다시 실행하면 성공한 응답은 캐시에서 재사용 |
| 실행 시작이 느림 | 모델을 받은 뒤 `.env`에 `HF_HUB_OFFLINE=1` 추가 |
| `CUDA out of memory` | `--config`로 `batch_size`를 8이나 4로 낮춤 |
| 뷰어가 빈 화면 | 인터넷 연결(CDN) 확인, 브라우저 개발자 도구 콘솔 확인 |
| 그림 설명이 없음 | PyMuPDF가 못 읽는 형식이거나 4.5MB 초과. 로그 경고 확인 |

## 알려진 한계

- 교정 방법은 import·링크를 숨기지 못하고 점수만 바꿉니다. 이런 연결은 사용자만 지울 수 있습니다.
- `drift` 커널은 끝점 하나만 같아도 비슷하다고 봅니다. 예제에서 'meeting – base.yaml'을 거절하자 맞는 연결인 'base.yaml → train.py'도 숨겨졌습니다.
- `align`은 피드백 몇 개로 학습해서, 피드백이 한쪽에 몰리면 그쪽으로 과하게 일반화합니다. `align-kl`은 KL 항으로 이를 줄입니다.
- 파일명 언급은 문자열 일치로 찾습니다. 같은 이름의 파일이 여러 개면 상대 경로가 적혀 있어야 연결됩니다.
- 동영상·오디오는 경로만 씁니다.
- 관계 판정은 `max_judge_edges`(기본 2000)개까지입니다. 큰 폴더는 먼저 `--no-llm`으로 연결 수를 확인하세요.
