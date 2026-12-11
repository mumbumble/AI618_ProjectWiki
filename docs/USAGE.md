# ProjectWiki 사용 안내

README에서 옮긴 자세한 사용법입니다. 개요, 설치, 빠른 시작은 [README](../README.md)에 있습니다.

## 위키 만들기 (`--setup`)

1. 위키 용도를 고르거나 직접 적습니다.
2. 추천된 파일 쌍마다 함께 볼지, 어느 방향으로 이을지 답합니다. 이 답으로 첫 그래프를 만듭니다.
3. 그래프를 고치고 `피드백 반영하기`를 누르면 비슷한 연결까지 같이 정리됩니다.
4. `최종 승인`을 누르면 그래프·뷰어·Markdown 위키가 `approved_wiki/`에 저장됩니다.

## 뷰어 (`view.html`)

브라우저로 엽니다(인터넷 필요).

| 왼쪽: 파일 탐색기 | 가운데: 그래프 | 오른쪽: 내용과 근거 |
|---|---|---|
| 폴더 트리, 파일 검색, 그룹 목록(켜고 끄기, 추가·삭제, 파일 옮기기) | 2D / 3D / 그룹 카드, 연결 편집, 표시 설정, 라이트 모드 | 선택한 파일·연결의 요약과 원문 근거, 반영 대기 중인 피드백 |

- **표시:** 노드 색은 그룹, 크기는 연결 수입니다. 진한 선은 직접 근거, 옅은 선은 추론이고, 방향이 있는 관계는 화살표로 그립니다. 보라 선은 승인, 초록 선은 사용자가 추가한 연결, 빨간 점선은 숨긴 연결('표시 설정 → 숨긴 연결')입니다.
- **연결:** 누르면 관계와 양쪽 원문 인용이 나옵니다. 승인하거나, 사유(관계가 틀림 / 이번 목적에는 필요 없음)를 골라 지우거나, 대상·방향·관계 이름을 바꿉니다. 두 노드를 차례로 눌러 새 연결을 추가합니다.
- **파일:** 누르면 요약과 내용 미리보기가 나오고 중요도를 바꿀 수 있습니다. 그룹은 왼쪽 목록에서 옮기고 추가·삭제합니다.
- **중요도:** 처음에는 표시된 연결의 PageRank 순위로 정하고, 사용자가 바꾸면 그 값으로 고정됩니다.
- `--setup` 없이 연 뷰어에서는 `피드백 파일 저장`으로 받은 `feedback.jsonl`을 `projectwiki correct`로 반영합니다.

## 명령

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
| `--prefs prefs.json` | 군집화 선호 입력 ([예시](../examples/prefs.example.json)) |
| `--clusterer` / `--corrector` | 군집화 `pref`(기본)·`baseline`, 교정 `drift`(기본)·`best-of-n`·`align`·`baseline`. `패키지.모듈:클래스`도 가능(예: `projectwiki.models.preference_rlhf:KLAlignCorrector`) |
| `--llm-backend cli\|api` | Claude 연결 방식 (기본 `cli`) |
| `--llm-model` | 관계 판정·그림 설명 모델 (기본 `claude-sonnet-5-5`, 아끼려면 `claude-haiku-5-5`) |
| `--no-llm` | LLM 단계(요약·그림 설명·관계 판정)를 끔 |
| `--no-rerank` | 근거 쌍을 코사인으로만 고름 |
| `--language English` | 요약·설명 언어 (기본 Korean) |
| `--config cfg.json` | [`config.py`](../projectwiki/config.py)의 다른 설정값 바꾸기 |

## 출력 폴더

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

## 직접 설치

```bash
conda create -n projectwiki python=3.11 -y && conda activate projectwiki
pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cu126   # NVIDIA GPU
# pip install torch==2.7.1                                                    # macOS / CPU
pip install -r requirements-dev.txt
pip install -e . --no-deps
python scripts/download_models.py      # bge-m3, bge-reranker-v2-m3 (약 4.5GB)
```

## Claude 연결

| | 구독 계정 (기본, `--llm-backend cli`) | API 키 (`--llm-backend api`) |
|---|---|---|
| 준비 | Claude Code CLI 설치 후 `claude auth login` | `cp .env.example .env` 후 `ANTHROPIC_API_KEY` 입력 |
| 비용 | 구독 사용 한도에서 차감* | 토큰당 과금 (Sonnet 5.5 $2/$10, Haiku 5.5 $0.10/$0.50 per MTok) |
| 속도 | 호출당 약 5초, 동시 4개 | 더 빠름, 동시 8개 |
| 추천 | 테스트, 작은 폴더 | 큰 폴더, 반복 실험 |

\* 추가 사용량(extra usage)을 켜 두면 한도를 넘긴 만큼 과금됩니다.

Claude Code 설치는 `curl -fsSL https://claude.ai/install.sh | bash`입니다(WSL이면 WSL 안에). 한도를 아끼려면 `--llm-model claude-haiku-5-5`를 씁니다.

## 문제 해결

| 증상 | 해결 |
|---|---|
| `AutoModel requires PyTorch >= 2.6` | torch가 오래됨. 위 직접 설치의 PyTorch 명령을 다시 실행 |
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

## 하지 않은 것

- 그래프 정렬도(Gromov–Wasserstein)와 노드 매칭(최적 수송): 노드가 파일 ID로 고정이라 그래프를 맞출 필요가 없고, 파일 쌍 단위 P/R/F1로 평가합니다.
- 2D 그래프와 그룹 카드를 한 화면에 합치기: 2D 배치 개선으로 대신했습니다.
- 뷰어 이미지 썸네일: 그림은 LLM이 쓴 설명으로 보여 줍니다.

## 실제 폴더 실행 기록 (2026-11-05)

| 확인 항목 | 결과 |
|---|---|
| 예제 폴더, `--llm-backend cli` (Sonnet 판정 + Haiku 요약) | 파일 14개 요약·그림 설명, 연결 33개 모두 관계·라벨·검증된 인용. 52회 호출, 3분 20초 |
| AI618 프로젝트 폴더 (파일 133개), `--llm-model claude-haiku-5-5` | 근거 조각 1008개, 이미지 45개 설명, 그룹 14개, 후보 437개 판정(16개 탈락). 579회 호출, 21분 30초, API 환산 $19.6 |
| 같은 폴더에 예시 피드백 9개 | `drift` 숨김 35·강화 37, `align` 숨김 8·강화 5, 직접 편집 9/9 유지 |
| 증분 갱신 (파일 1개 수정, 1개 추가) | 변경 2건 감지, 새로 인코딩한 조각 2개, 직접 편집 9/9 유지 |
