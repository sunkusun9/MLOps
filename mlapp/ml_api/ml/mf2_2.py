import tensorflow as tf
import pickle
import numpy as np
from . import common

class MFModel2_2(tf.keras.Model):
    """
    최고급 Matrix Factorization 모델

    MFModel2에서 UserHistModel의 prev_movieId(이전 시청 영화 ID), prev_rating(평점 점수),
    prev_ts(시청 한 날짜)를 받을 수 있도록 업그레이드한 버전입니다.

    모든 가용 정보를 활용합니다:
    - 사용자 시청 이력 (UserHistModel_ts)
    - 영화 메타데이터: 장르, 컬렉션, 다각도 임베딩 (MovieInfoModel)
    - 시간 정보: 시청 시간, 경과 일수

    공식: rating = user_hist_vector(with time) · movie_info_vector(with time)
    """
    def __init__(self,
                 user_ids, user_emb_size, user_hidden_units,
                 movieinfo, movie_ids, movie_emb_config, movie_hidden_units,
                 rank, l2_user=0, l2_movie=0
        ):
        """
        Args:
            user_ids (list): 사용자 ID 목록
            user_emb_size (int): 사용자 임베딩 크기
            user_hidden_units (list): 사용자 모델 히든 레이어 크기들
            movieinfo (dict): 영화 메타데이터
            movie_ids (list): 영화 ID 목록
            movie_emb_config (dict): 영화 임베딩 설정
            movie_hidden_units (list): 영화 모델 히든 레이어 크기들
            rank (int): 최종 벡터 차원 수
        """
        super().__init__()
        self.user_ids = user_ids
        self.user_emb_size = user_emb_size
        self.user_hidden_units = user_hidden_units
        self.movie_ids = movie_ids
        self.movie_emb_config = movie_emb_config
        self.movie_hidden_units = movie_hidden_units
        self.rank = rank

        # 영화 모델 (메타데이터 활용)
        self.movie_model = common.MovieInfoModel(movieinfo, movie_ids, movie_emb_config, rank, movie_hidden_units, l2=l2_movie)
        # 사용자 모델 (시청 이력 + 시간 정보)
        self.user_model = common.UserHistModel_ts(user_ids, user_emb_size, self.movie_model, rank, user_hidden_units, l2=l2_user)
        # Row-wise dot Product를 하도록 설정합니다.
        self.dot = tf.keras.layers.Dot(axes=-1)
        self.is_built = False

    def build(self):
        """모델 초기화"""
        if self.is_built:
            return
        self.user_model.build()
        self.movie_model.build()
        self.is_built = True

    def call(self, x, training=False):
        """
        평점 예측 (모든 정보 활용)

        Args:
            x (dict):
                - userId: 사용자 ID
                - prev_movieId: 이전 본 영화 ID
                - prev_rating: 평점 점수
                - prev_ts: 이전 시청 시간
                - movieId: 예측할 영화 ID
                - ts: 현재 시간
            training: 학습 모드 여부

        Returns:
            예측 평점
        """
        # 사용자 벡터 생성 (UserHistModel)에 userId, prev_movieId, prev_rating을 입력하여
        # 사용자 벡터를 생성합니다.
        x_user = self.user_model(
            x['userId'], # N
            x['prev_movieId'], # N
            x['prev_rating'], # N
            x['prev_ts'], # N
            training=training
        ) # N×32
        x_movie = self.movie_model(
            x['movieId'], # N
            x['ts'], # N
            training=training
        ) # N×32
        return tf.squeeze(self.dot([x_user, x_movie]), axis=-1)

    def get_model_data(self):
        """모델 가중치를 딕셔너리로 반환 (저장용)"""
        return {
            'user_ids': self.user_ids,
            'user_emb_size': self.user_emb_size,
            'user_hidden_units': list(self.user_hidden_units),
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
        model = MFModel2_2(
            model_data['user_ids'],  model_data['user_emb_size'], model_data['user_hidden_units'],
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
                - prev_movieId: 이전 본 영화 ID
                - prev_rating: 평점 점수
                - prev_ts: 이전 시청 시간
                - movieIds: [영화 ID 리스트]
                - ts: 현재 시간
        """
        x_user = self.user_model(
            x['userId'], # N
            prev_movieId=x['prev_movieId'], # N
            prev_rating=x['prev_rating'], # N
            prev_ts=x['prev_ts'], # N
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
        """특정 사용자의 임베딩 벡터 반환 (이력 + 시간 포함)"""
        return tf.squeeze(
            self.user_model(
                tf.constant([user_id]),
                prev_movieId=tf.constant([argv['prev_movieId']]),
                prev_rating=tf.constant([argv['prev_rating']]),
                prev_ts=tf.constant([argv['prev_ts']], dtype = tf.int64)
            )
        )

    def get_item_vecs(self, item_ids, **argv):
        """여러 영화의 임베딩 벡터들 반환 (메타데이터 + 시간 포함)"""
        return self.movie_model(tf.constant(item_ids), ts=tf.constant([argv['ts']] * len(item_ids), dtype=tf.int64))
    
    def get_movieIds(self, ts):
        return self.movie_model.get_movieIds(ts)
    
class MF2_2():
    def load_model(self, filename):
        with open(filename, 'rb') as f:
            mf2 = pickle.load(f)
        self.movie_ids = None
        # 원본은 rating_mean 을 설정하지 않아 평점 이력이 없는 사용자에서 AttributeError (MF2 와 동일하게 설정)
        self.rating_mean = mf2['mean_model']['mean']
        self.mf_model = MFModel2_2.from_model_data(mf2['mf_model2'])
        self.model = common.AdditiveModel([
            common.MeanModel.from_model_data(mf2['mean_model']), 
            self.mf_model
        ])
    
    def get_user_vec(self, user_id, **argv):
        movieId = argv['rated_movie_ids'][-1] if len(argv['rated_movie_ids']) > 0 else 0
        rating = argv['rated_ratings'][-1] if len(argv['rated_ratings']) > 0 else self.rating_mean
        prev_ts = argv['rated_timestamps'][-1] if len(argv['rated_timestamps']) > 0 else 0
        return tf.squeeze(
            self.model.get_user_vec(
                user_id, prev_movieId=movieId, prev_rating=rating, prev_ts=prev_ts
            )
        ).numpy()

    def get_item_vecs(self, batch_size = 128, **argv):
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