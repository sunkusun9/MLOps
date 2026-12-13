# model

학습(`ml_train`)과 서빙(`ml_serving`)이 함께 import 하는 모델 패키지.

| 파일 | 내용 |
|---|---|
| `common.py` | `EmbModel`, `AdditiveModel`, `MeanModel` |
| `mf.py` | `MFModel` (mf = `AdditiveModel([MFModel, MeanModel])`) |

교재 `11.Matrix Factorization2.ipynb`의 원형 그대로다 (`from_model_data`에 `@staticmethod`만 붙임).

| 메서드 | 용도 |
|---|---|
| `call` | 학습·평가 (쌍별 예측) |
| `build` | 가중치 생성 (복원 전에 호출) |
| `get_model_data` / `from_model_data` | pkl 저장·복원: 학습이 저장하고 서빙이 읽는 형식 |
| `predict_by_userid` | 한 사용자 × 여러 영화 예측 |
| `get_user_vec` / `get_item_vecs` | 서빙용 벡터: 사용자 벡터 · 영화 벡터 내적 → pgvector 후보 검색 |

벡터는 `AdditiveModel`에 넣은 순서대로 이어 붙는다 (mf: MF 32 + 평균 1 = 33차원).
mlapp(ml_api) 로더는 `[MeanModel, MFModel]` 순서로 조립해 이어 붙인 순서가 반대지만 내적과 순위는 같다.

S1 실험 노트북(`modeling/01_mf_experiment.ipynb`)도 이 패키지를 import 한다.

학습 루틴, 데이터 접근, 서버 코드는 두지 않는다.
