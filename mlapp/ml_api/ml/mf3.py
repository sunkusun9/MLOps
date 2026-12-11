import tensorflow as tf
import pickle
import numpy as np
from . import common

class MFModel3(tf.keras.Model):
    """
    RNN 기반 Matrix Factorization 모델

    MFModel2_2를 확장하여 여러 개의 시청 이력을 RNN으로 처리합니다.
    사용자의 최근 N개 이력을 LSTM/GRU로 학습하여 시계열 패턴을 반영합니다.

    구성:
    - 사용자 모델: UserHistModel2 (RNN 기반 이력 처리)
    - 영화 모델: MovieInfoModel (메타데이터 활용)

    공식: rating = user_hist_vector(RNN) · movie_vector
    """
    def __init__(self,
                 user_ids, user_emb_size, user_hidden_units, rnn, hist_cnt,
                 movieinfo, movie_ids, movie_emb_config, movie_hidden_units,
                 rank, l2_user=0, l2_movie=0
        ):
        """
        Args:
            user_ids: 사용자 ID 목록
            user_emb_size: 사용자 임베딩 크기
            user_hidden_units: 사용자 모델 히든 레이어 크기들
            rnn: RNN 설정 {'type': 'lstm'|'gru', 'unit': 크기} 또는 None
            hist_cnt: 시청 이력 개수
            movieinfo: 영화 메타데이터
            movie_ids: 영화 ID 목록
            movie_emb_config: 영화 임베딩 설정
            movie_hidden_units: 영화 모델 히든 레이어 크기들
            rank: 최종 벡터 차원
        """
        super().__init__()
        self.user_ids = user_ids
        self.user_emb_size = user_emb_size
        self.user_hidden_units = user_hidden_units
        self.rnn = rnn
        self.hist_cnt = hist_cnt
        self.movie_ids = movie_ids
        self.movie_emb_config = movie_emb_config
        self.movie_hidden_units = movie_hidden_units
        self.rank = rank
        self.is_built = False

        # 영화 모델 (메타데이터 활용)
        self.movie_model = common.MovieInfoModel(movieinfo, movie_ids, movie_emb_config, rank, movie_hidden_units, l2=l2_movie)
        # 사용자 모델 (RNN 기반 이력 처리)
        self.user_model = common.UserHistModel2(user_ids, user_emb_size, self.movie_model, rank, user_hidden_units, rnn=rnn, hist_cnt=hist_cnt, l2=l2_user)
        # Row-wise dot Product를 하도록 설정합니다.
        self.dot = tf.keras.layers.Dot(axes=-1)

    def build(self):
        """모델 초기화 (중복 방지)"""
        if self.is_built:
            return
        self.user_model.build()
        self.movie_model.build()
        self.is_built = True

    def call(self, x, training=False):
        """
        평점 예측 (RNN 기반 이력 활용)

        Args:
            x (dict):
                - userId: 사용자 ID
                - prev_movieIds: 최근 N개 영화 ID들
                - prev_ratings: 최근 N개 평점들
                - prev_ts: 최근 N개 시청 시간들
                - movieId: 예측할 영화 ID
                - ts: 현재 시간
            training: 학습 모드 여부

        Returns:
            예측 평점 = user_vector(RNN) · movie_vector
        """
        x_movie = self.movie_model(
            x['movieId'], # N
            x['ts'], # N
            training=training
        ) # N×32
        x_user = self.user_model(
            x['userId'],
            x['prev_movieIds'],
            tf.expand_dims(x['prev_ratings'], axis=-1),
            x['prev_ts'],
            training=training
        )
        return tf.squeeze(self.dot([x_user, x_movie]), axis=-1)

    def get_model_data(self):
        """모델 가중치를 딕셔너리로 반환 (저장용)"""
        return {
            'user_ids': self.user_ids,
            'user_emb_size': self.user_emb_size,
            'user_hidden_units': list(self.user_hidden_units),
            'rnn': dict(self.rnn) if self.rnn is not None else None,
            'hist_cnt': self.hist_cnt,
            'movieinfo': self.movie_model.get_movieinfo(),
            'movie_ids': self.movie_ids,
            'movie_emb_config': dict(self.movie_emb_config),
            'movie_hidden_units': list(self.movie_hidden_units),
            'user_model': self.user_model.get_weights(),
            'movie_model': self.movie_model.get_weights(),
            'rank': self.rank
        }

    def from_model_data(model_data):
        """저장된 모델 데이터로부터 모델 복원"""
        model = MFModel3(
            model_data['user_ids'],  model_data['user_emb_size'], model_data['user_hidden_units'], model_data.get('rnn', None), model_data['hist_cnt'],
            model_data['movieinfo'], model_data['movie_ids'], model_data['movie_emb_config'], model_data['movie_hidden_units'],
            model_data['rank']
        )
        model.build()
        model.user_model.set_weights(model_data['user_model'])
        model.movie_model.set_weights(model_data['movie_model'])
        return model

    def predict_by_userid(self, x):
        """
        한 사용자에 대한 여러 영화 평점 예측

        call()에서는 배치별 (사용자1, 아이템1), (사용자2, 아이템2), ... 를 쌍별 계산입니다.
        그런 상황 사용자 아이디 텐서는 아이템갯수에 대한 반복을 하게 됩니다.
        이러한 상황이 비효율 경우 최적화를 해야하며,
        하나의 사용자에게 대한 여러 아이템들의 평점을 계산합니다.

        Args:
            x (dict):
                - userId: 사용자 ID
                - prev_movieIds: 최근 N개 영화 ID들
                - prev_ratings: 최근 N개 평점들
                - prev_ts: 최근 N개 시청 시간들
                - movieIds: [영화 ID 리스트]
                - ts: 현재 시간
        """

        x_user = self.user_model(
            x['userId'],
            x['prev_movieIds'],
            tf.expand_dims(x['prev_ratings'], axis=-1),
            x['prev_ts'],
            training=False
        )
        # item id 행렬 user id의 임베딩을 브로드캐스트 작업시, item id 만큼 반복되는 user_emb는 매번 필요가 없는 경우 벡터와
        # item id 만으로 매우 빠르게 되므로 빠르게 해볼 수도 있습니다.
        x_movie = self.movie_model(
            x['movieIds'], # N
            x['ts'], # N
            training=False
        )
        return tf.squeeze(
            tf.matmul(x_movie, x_user, transpose_b=True)
        )

    def get_user_vec(self, user_id, **argv):
        """특정 사용자의 임베딩 벡터 반환 (RNN 기반 이력 포함)"""
        return tf.squeeze(
            self.user_model(
                tf.constant([user_id], tf.int64), tf.constant([argv['prev_movieIds']], tf.int64),
                tf.expand_dims(tf.constant([argv['prev_ratings']]), axis=-1), tf.constant([argv['prev_ts']], tf.int64)
            )
        )

    def get_item_vecs(self, item_ids, **argv):
        """여러 영화의 임베딩 벡터들 반환"""
        return self.movie_model(tf.constant(item_ids, tf.int64), tf.constant(argv['ts'], tf.int64))
    
    def get_movieIds(self, ts):
        return self.movie_model.get_movieIds(ts)

class MF3():
    def __init__(self):
        self.ts = 0
    def load_model(self, filename):
        with open(filename, 'rb') as f:
            mf3 = pickle.load(f)
        self.hist_cnt = mf3['mf_model3']['hist_cnt']
        self.movie_ids = None
        mean_model = mf3['mean_model']['mean']
        self.mf_model = MFModel3.from_model_data(mf3['mf_model3'])
        self.model = common.AdditiveModel([
            common.MeanModel2.from_model_data(mf3['mean_model']),
            self.mf_model
        ])
        self.mean_rating = mean_model
    
    def get_user_vec(self, user_id, **argv):
        prev_movieIds = argv['rated_movie_ids'][:self.hist_cnt]
        if len(prev_movieIds) == 0:
            prev_movieIds = [0]
        prev_ratings = argv['rated_ratings'][:self.hist_cnt]
        prev_ts = argv['rated_timestamps'][:self.hist_cnt]
        if len(prev_ts) == 0:
            prev_ts = [self.ts]
            mean_rating = self.mean_rating
        else:
            mean_rating = np.mean(prev_ratings)
        prev_movieIds = np.pad(prev_movieIds, (0, self.hist_cnt - len(prev_movieIds)), constant_values=0)
        prev_ratings = np.pad(prev_ratings, (0, self.hist_cnt - len(prev_ratings)), constant_values=mean_rating)
        prev_ts = np.pad(prev_ts, (0, self.hist_cnt - len(prev_ts)), constant_values=np.max(prev_ts) + 1)
        ts_sort = np.argsort(prev_ts)
        return tf.squeeze(
            self.model.get_user_vec(
                user_id, prev_movieIds = prev_movieIds[ts_sort], prev_ratings = prev_ratings[ts_sort], prev_ts = prev_ts[ts_sort]
            )
        ).numpy()
    
    def get_item_vecs(self, batch_size = 1024, **argv):
        self.ts = argv['ts']
        self.movie_ids = self.mf_model.get_movieIds(self.ts)
        return self.movie_ids, np.vstack([
            self.model.get_item_vecs(self.movie_ids[i: i + batch_size], ts = self.ts).numpy()
            for i in range(0, len(self.movie_ids), batch_size)
        ])

    def get_item_vecs_by_id(self, movie_ids, batch_size = 1024, **argv):
        return np.vstack([
            self.model.get_item_vecs(movie_ids[i: i + batch_size], ts = self.ts).numpy()
            for i in range(0, len(movie_ids), batch_size)
        ])
