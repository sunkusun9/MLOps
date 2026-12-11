# 모델 생성 → 서빙 파이프라인 정의

mlapp 추천 모델(후보 생성 모델 하나, D7)을 만들고 서빙하기까지의 흐름. 커리큘럼 2~5일차를 이 흐름에 얹는다.

## 1. 데이터 분할 규칙

기준 시점 `t_end` = DB `rating` 의 마지막 `regtime`. 분할은 DB에서 시점으로만 정의한다.

| 구간 | 정의 | 현재 값 (t_end = 2023-09-12 23:58:49) | 건수 | 신규 사용자 평점 비중 |
|---|---|---|---|---|
| test | `(t_end − 1개월, t_end]` | 2023-08-13 ~ 09-12 | 92,192 | 70.7% |
| train | `≤ t_end − 1개월` | ~ 2023-08-12 | 2,763,832 | |
| └ valid | train 의 마지막 1개월 `(t_end − 2개월, t_end − 1개월]` | 2023-07-13 ~ 08-12 | 103,248 | 72.1% |
| └ valid_train | `≤ t_end − 2개월` | 2021-01-01 ~ 2023-07-12 | 2,660,584 | |

- 신규 사용자 평점 비중 = 그 구간 전에 평점이 없던 사용자의 평점 비율.
- drift 적재(D5) 후에는 `t_end` = 2023-10-13 으로 바뀌어, 같은 규칙으로 test = drift 1개월이 된다. 규칙은 그대로이고 데이터만 밀린다 → 재학습 시나리오.
- 재현성: 실행마다 `t_end` 와 각 구간 경계를 MLflow param 으로 남긴다 (데이터 버전 = 기준 시점).

## 2. 단계

```
 [S1 실험]            [S2 코드화]         [S3 CT: 학습]                 [S4 서빙 빌드]          [S5 CD: GitOps]
 valid_train→valid    학습 루틴           학습 이미지 실행                serving 코드 + pkl      배포 저장소
 파라미터 탐색  ───▶  train.py   ──Git──▶ train 으로 학습         ──▶  Serving 이미지  ──Git──▶ manifest 이미지 태그 갱신
 최적 설정 선택       CI: 학습 이미지      test 로 평가 → pkl              CI 빌드·Registry          Argo CD 동기화 → ml_api 교체
 (MLflow)            빌드·Registry        MLflow 등록, 게이트 통과 시
                                         @champion
```

| 단계 | 입력 | 처리 | 산출물 | 커리큘럼 |
|---|---|---|---|---|
| S1 실험 | valid_train, valid | 모델·하이퍼파라미터 탐색, valid 성능으로 최적 설정 선택 | MLflow 실험·run, 최적 설정(params) | 1일차 4~6 |
| S2 코드화 | S1 의 학습 루틴 | 학습 코드를 모듈·파라미터화, Git 관리, CI 가 학습 이미지 빌드 | Training Image (태그 = 커밋) | 2일차, 3일차 15~17 |
| S3 CT | train, test, 최적 설정 | 학습 이미지로 train 전체 학습 → test 평가 → pkl 생성 → 기존 모델과 비교 → 등록·승격 | MLflow 모델 버전, `@champion` alias, test 지표 | 3일차 18~21 |
| S4 서빙 빌드 | `@champion` pkl, serving 코드(ml_api) | pkl 을 이미지에 넣어 빌드 | Serving Image (태그 = 모델 버전 + 커밋) | 4일차 22~23 |
| S5 CD | Serving Image 태그 | 배포 저장소 manifest 갱신 → Argo CD 동기화 → Rolling Update. 기동 시 pgvector 영화 벡터 세트 준비 | 배포된 ml_api, item_emb_set | 4일차 24~28, 5일차 |
| (drift) | drift 1개월 적재 | `t_end` 이동 → S3 부터 재실행 | 새 모델 버전 | 5일차 35 |

## 3. 계보(lineage) 연결

한 번의 배포를 끝까지 거슬러 올라갈 수 있어야 한다.

`ml_api Pod` → Serving 이미지 태그 → MLflow 모델 버전 → 학습 run (params, `t_end`, test 지표) → Training 이미지 태그 → 학습 코드 커밋

추가로 ml_api 가 만든 `item_emb_set` 은 (모델명, 모델 버전, 기준일) 을 가지므로 모델 버전과 직접 연결된다.

## 4. 정할 것

- [ ] 평가 지표: RMSE(학습 목적) / 추천 지표 Recall@K·NDCG@K / 둘 다. 최적 설정·승격 기준 지표
- [ ] 평가 프로토콜: test 평점마다 사용자 이력(입력)을 무엇으로 줄지. 신규 사용자 비중이 70% 라 결과를 좌우
- [ ] S1 탐색 범위: 모델 종류(mf, mf2, mf2_2, mf3, ns2)까지 탐색 / 모델 종류 고정 후 하이퍼파라미터만
- [ ] 승격 게이트: 새 모델 vs 현재 `@champion` 을 같은 test 에서 비교 후 승격할지
- [ ] 영화 벡터를 pgvector 에 넣는 시점: ml_api 기동 시(현재 구현) / S3·S4 파이프라인 단계
- [ ] 학습 노트북 위치 (S1 학습 루틴의 출발점)
