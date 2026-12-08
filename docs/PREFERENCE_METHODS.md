# 선호도 반영 방법

모델 단계 ④(선호도 반영)의 방법과 강의 내용의 대응입니다. 식은 코드와 같게 적었습니다. 결과는 [benchmark/RESULTS.md](../benchmark/RESULTS.md) 3절에 있습니다.

| 방법 | 파일 | 강의 |
|---|---|---|
| `baseline` | `models/preference.py` | 대조군. 직접 고친 것만 반영 |
| `drift` | `models/preference.py` | 1강 MMD, 16강 Drifting Models |
| `align` | `models/preference.py` | 22강 RLHF 보상 모델 |
| `best-of-n` | `models/preference.py` | 10강 가이던스 세기, 22·23강 보상 기반 선택 |
| `align-kl` | `models/preference_rlhf.py` | 22강 KL 정규화 목적식, DPO |
| `best-of-n-rm` | `models/preference_rlhf.py` | 16강 + 22강 |

쓰지 않은 것: Gromov–Wasserstein, 최적 수송 매칭(1강). 노드가 파일이고 ID(경로+해시)가 고정이라 두 그래프를 맞출 필요가 없습니다([benchmark/README.md](../benchmark/README.md) 4절).

## 표기

연결 e는 두 파일 임베딩 (a, b)의 쌍입니다. 사용자가 승인·추가한 연결의 집합을 P⁺, "이번 목적에는 필요 없음"으로 거절한 연결의 집합을 P⁻로 둡니다. 두 연결의 유사도는 끝점끼리 맞춘 코사인 평균입니다.

s(e, e') = max( (a·a' + b·b')/2, (a·b' + b·a')/2 )

## drift

사용자가 건드리지 않은 연결의 점수에 다음을 더합니다.

Δscore(e) = gain · ( mean_{e'∈P⁺} k(e, e') − mean_{e'∈P⁻} k(e, e') ),  k(e, e') = exp(−(1 − s(e, e'))/τ)

- 임베딩이 단위 벡터라 1 − s = ‖x − x'‖²/2이고, k는 Gaussian 커널입니다.
- 괄호 안은 P⁺와 P⁻ 사이 MMD의 witness 함수 f(x) = E_{P⁺}k(x,·) − E_{P⁻}k(x,·)입니다(1강, 커널 IPM).
- Gaussian 커널에서 ∇ₓk(x, y) = k(x, y)(y − x)/τ이므로 ∇f ∝ E_{P⁺}[k(y − x)] − E_{P⁻}[k(y − x)]입니다. 16강 drifting field(데이터 쪽 끌림 − 샘플 쪽 밀어냄)의 정규화 전 형태이고, Gaussian 커널에서 drifting field가 score 차이가 된다는 결과와도 같은 식입니다.
- P⁺ = P⁻이면 f = 0이라 아무것도 바뀌지 않습니다(drifting field의 반대칭).
- 강의와 다른 점: 옮길 대상이 "연결을 보일지" 하나라서 field의 포텐셜(witness 값)을 한 번 더합니다. 강의는 Laplacian 커널과 커널 합 정규화를 쓰고, 여기는 Gaussian 커널과 개수 평균입니다.
- 거절 쪽 커널 최댓값이 `drift_margin` 이상이고 승인 쪽보다 크면 숨깁니다.

## align

승인 연결 a와 거절 연결 b의 모든 쌍에 대해 P(a ≻ b) = σ(r(a) − r(b)), r(e) = w·φ(e)로 두고 음의 로그 가능도에 L2를 더해 학습합니다. φ(e)는 두 끝점 임베딩의 곱(PCA 16차원), 코사인, 폴더 거리, 같은 그룹 여부입니다. 22강 RLHF에서 선호 쌍으로 보상 모델을 학습하는 단계와 같은 손실입니다.

학습한 보상을 확률로 바꿔 원래 점수를 덮어쓰고, 거절한 어떤 연결보다도 보상이 낮은 연결만 숨깁니다.

## align-kl

그래프를 연결마다 "보이기/숨기기"를 고르는 정책 π로 보고, 파이프라인이 만든 첫 그래프를 기준 정책 π_ref로 둡니다. 첫 그래프가 연결 e를 보일 확신은 c(e) = 0.5 + 0.45 · clip(score(e), 0, 1)입니다.

보상 r(e)는 align과 같은 Bradley–Terry 모델입니다(특징과 L2도 같음). 22강의 KL 정규화 목적식

max_π E_π[r] − β · KL(π ‖ π_ref)

의 해는 π*(보이기) ∝ π_ref(보이기) · exp(r/β)이고, 보이기/숨기기 두 선택에서는

logit π*(e) = logit c(e) + r(e)/β

입니다. π*가 숨기는 쪽(logit < 0)이면 숨기고, 점수는 c의 역함수로 되돌립니다(보상 0이면 점수 그대로). 거꾸로 읽으면 r(e) = β · log(π*(e)/π_ref(e))로 DPO의 암묵적 보상과 같은 식입니다. 기본 β = 0.5.

## best-of-n, best-of-n-rm

- `best-of-n`: drift 세기 0.5·1·2배 세 후보 중, 관계 종류별 승인·거절 비율로 만든 목표와 제곱 오차가 가장 작은 후보를 고릅니다. drift 세기는 사용자 의도를 얼마나 세게 따를지 정하는 값이라, 가이던스 세기(10강)를 고르는 것과 같은 상충 관계입니다.
- `best-of-n-rm`: 후보는 첫 그래프(일반화 없음)와 drift 세기 0.5·1·2배입니다. 사용자가 건드리지 않은 연결 위에서

  J = Σ_e r(e) · 보임(e) + β · Σ_e log π_ref(선택(e))

  가 가장 큰 후보를 고릅니다. 22강 목적식을 후보 N개 위에서 직접 최대화하는 것이고, 후보는 drifting field가 만듭니다. 보상 모델을 세울 승인·거절 쌍이 없으면 `best-of-n`으로 넘깁니다. 기본 β = 0.25.

## 사용과 재현

`align-kl`, `best-of-n-rm`은 `CORRECTORS`에 등록하지 않았습니다. 모듈 경로로 지정합니다.

```bash
projectwiki build <폴더> --corrector projectwiki.models.preference_rlhf:KLAlignCorrector
projectwiki build <폴더> --corrector projectwiki.models.preference_rlhf:RewardBestOfNCorrector
```

벤치마크(`runs/bench/<프로젝트>`가 있어야 함):

```bash
python benchmark/eval/run_eval_rlhf.py                            # 등록된 방법 + 두 방법
python benchmark/eval/run_eval_rlhf.py --betas 0.1 0.25 0.5 1 2   # β별 변형까지
pytest -q tests/test_preference_rlhf.py
```

언어 모델 없음 그래프는 `projectwiki build benchmark/gt/<p>/project -o runs/bench/<p> --no-llm --corrector baseline`으로 만들었습니다(20개 약 4분, 평가 약 2분).
