import tensorflow as tf
import pickle
import numpy as np
from . import common

class MFModel2(tf.keras.Model):
    """
    시청 이력 기반 Matrix Factorization 모델

    기본 MFModel에 사용자의 시청 이력을 반영한 버전입니다.
    사용자의 이전 시청 영화와 평점을 고려하여 예측합니다.

    공식: rating = user_hist_vector · movie_vector
    """
    def __init__(self, user_ids, user_emb_size, user_hidden_units, movie_ids, rank, l2_user=0, l2_movie=0):
        """
        Args:
            user_ids (list): 사용자 ID 목록
            user_emb_size (int): 사용자 임베딩 크기
            user_hidden_units (list): 사용자 모델 히든 레이어 크기들
            movie_ids (list): 영화 ID 목록
            rank (int): 최종 벡터 차원 수
            l2_user (float): 사용자 모델 L2 정규화 계수
            l2_movie (float): 영화 모델 L2 정규화 계수
        """
        super().__init__()
        self.user_ids = user_ids
        self.user_emb_size = user_emb_size
        self.user_hidden_units = user_hidden_units
        self.movie_ids = movie_ids
        self.rank = rank

        # 영화 모델 (기본 임베딩)
        self.movie_model = common.EmbModel(movie_ids, rank, l2=l2_movie)
        # 사용자 모델 (시청 이력 활용)
        self.user_model = common.UserHistModel(user_ids, user_emb_size, self.movie_model, rank, user_hidden_units, l2=l2_user)
        # Row-wise dot Product를 하도록 설정합니다.
        self.dot = tf.keras.layers.Dot(axes=-1)
        self.is_built = False

    def build(self):
        """모델 초기화"""
        if self.is_built:
            return
        self.movie_model.build()
        self.user_model.build()
        self.is_built = True

    def call(self, x, training=False):
        """
        평점 예측

        Args:
            x (dict):
                - userId: 사용자 ID
                - prev_movieId: 이전 본 영화 ID
                - prev_rating: 평점 점수
                - movieId: 예측할 영화 ID
            training: 학습 모드 여부

        Returns:
            예측 평점 = user_vector · movie_vector
        """
        # 사용자 벡터 생성 (UserHistModel)에 userId, prev_movieId, prev_rating을 입력하여
        # 사용자 벡터를 생성합니다.
        x_user = self.user_model(
            x['userId'], # N
            x['prev_movieId'], # N
            x['prev_rating'], # N
            training=training
        ) # N×32
        x_movie = self.movie_model(
            x['movieId'], # N
            training=training
        ) # N×32
        return tf.squeeze(self.dot([x_user, x_movie]), axis=-1)

    def get_model_data(self):
        """모델 가중치를 딕셔너리로 반환 (저장용)"""
        return {
            'user_ids': self.user_ids,
            'user_emb_size': self.user_emb_size,
            'user_hidden_units': list(self.user_hidden_units),
            'movie_ids': self.movie_ids,
            'user_model': self.user_model.get_weights(),
            'movie_model': self.movie_model.get_weights(),
            'rank': self.rank
        }

    def from_model_data(model_data):
        """저장된 모델 데이터로부터 모델 복원"""
        model = MFModel2(
            model_data['user_ids'],  model_data['user_emb_size'], model_data['user_hidden_units'],
            model_data['movie_ids'], model_data['rank']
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
                - movieIds: [영화 ID 리스트]
        """

        x_user = self.user_model(
            x['userId'], # N
            x['prev_movieId'], # N
            x['prev_rating'], # N
            training=False
        )
        # item id 행렬 user id의 임베딩을 브로드캐스트 작업시, item id 만큼 반복되는 user_emb는 매번 필요가 없는 경우 벡터와
        # item id 만으로 매우 빠르게 되므로 빠르게 해볼 수도 있습니다.
        x_movie = self.movie_model(
            x['movieIds'], # N
            training=False
        )
        return tf.squeeze(
            tf.matmul(x_movie, x_user, transpose_b=True)
        )

    def get_user_vec(self, user_id, **argv):
        """특정 사용자의 임베딩 벡터 반환 (이력 포함)"""
        return tf.squeeze(
            self.user_model(tf.constant([user_id]), tf.constant([argv['prev_movieId']]), tf.constant([argv['prev_rating']]))
        )

    def get_item_vecs(self, item_ids, **argv):
        """여러 영화의 임베딩 벡터들 반환"""
        return self.movie_model(tf.constant(item_ids))

class MF2():
    def load_model(self, filename):
        with open(filename, 'rb') as f:
            mf2 = pickle.load(f)
        self.movie_ids = mf2['mf_model2']['movie_ids']
        self.rating_mean = mf2['mean_model']['mean']
        self.model = common.AdditiveModel([
            common.MeanModel.from_model_data(mf2['mean_model']), 
            MFModel2.from_model_data(mf2['mf_model2'])
        ])
    
    def get_user_vec(self, user_id, **argv):      
        movieId = argv['rated_movie_ids'][-1] if len(argv['rated_movie_ids']) > 0 else 0
        rating = argv['rated_ratings'][-1] if len(argv['rated_ratings']) > 0 else self.rating_mean
        return tf.squeeze(
            self.model.get_user_vec(
                user_id, prev_movieId=movieId, prev_rating=rating
            )
        ).numpy()

    def get_item_vecs(self, batch_size = 1024, **argv):
        return self.movie_ids, np.vstack([
            self.model.get_item_vecs(self.movie_ids[i: i + batch_size]).numpy()
            for i in range(0, len(self.movie_ids), batch_size)
        ])
    
    def get_item_vecs_by_id(self, movie_ids, batch_size = 1024, **argv):
        return np.vstack([
            self.model.get_item_vecs(movie_ids[i: i + batch_size]).numpy()
            for i in range(0, len(movie_ids), batch_size)
        ])