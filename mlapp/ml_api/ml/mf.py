import tensorflow as tf
import pickle
import numpy as np
from . import common

class MFModel(tf.keras.Model):
    """
    기본 Matrix Factorization 모델

    사용자 벡터와 영화 벡터의 내적(dot product)으로 평점을 예측합니다.
    공식: rating = user_vector · movie_vector
    """
    def __init__(self, user_ids, movie_ids, rank, l2_user=0, l2_movie=0):
        """
        Parameters:
            user_ids - np.array
                사용자 ID
            movie_ids - np.array
                영화 ID
            rank - int
                임베딩 벡터의 차원 수 (랭크)
            l2_user - float
                사용자 임베딩 L2 정규화 계수
            l2_movie - float
                영화 임베딩 L2 정규화 계수
        """
        super().__init__()

        self.user_ids = user_ids
        self.movie_ids = movie_ids
        self.rank = rank

        # 사용자 임베딩 층 (rank 차원 벡터로 변환)
        self.user_model = common.EmbModel(user_ids, rank, l2=l2_user)
        # 영화 임베딩 층 (rank 차원 벡터로 변환)
        self.movie_model = common.EmbModel(movie_ids, rank, l2=l2_movie)
        # axes = -1 을 지정하면 Row-wise(행별)로 내적 계산을 수행합니다.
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
        평점 예측 (배치별)

        Args:
            x (dict): {'userId': 사용자ID, 'movieId': 영화ID}
            training: 학습 모드 여부

        Returns:
            예측 평점 = user_vector · movie_vector
        """
        x_user = self.user_model(x['userId'], training=training)
        x_movieId = self.movie_model(x['movieId'], training=training)
        return tf.squeeze(self.dot([x_user, x_movieId]), axis=-1)

    def get_model_data(self):
        """모델 가중치를 딕셔너리로 반환 (저장용)"""
        return {
            'user_ids': self.user_ids,
            'movie_ids': self.movie_ids,
            'user_model': self.user_model.get_weights(),
            'movie_model': self.movie_model.get_weights(),
            'rank': self.rank
        }

    def from_model_data(model_data):
        """저장된 모델 데이터로부터 모델 복원"""
        model = MFModel(
            model_data['user_ids'], model_data['movie_ids'], model_data['rank']
        )
        model.build()
        model.user_model.set_weights(model_data['user_model'])
        model.movie_model.set_weights(model_data['movie_model'])
        return model

    def predict_by_userid(self, x):
        """
        한 사용자에 대한 여러 영화의 평점을 한번에 예측

        call()에서는 배치별 (사용자1, 아이템1), (사용자2, 아이템2), ... 를 쌍별 계산입니다.
        그런 상황 사용자 아이디 텐서는 아이템갯수에 대한 반복을 하게 됩니다.
        이러한 상황이 비효율 경우 최적화를 해야하며,
        하나의 사용자에게 대한 여러 아이템들의 평점을 계산합니다.

        Args:
            x (dict): {'userId': 사용자ID, 'movieIds': [영화ID 리스트]}

        Returns:
            예측 평점 배열
        """

        x_user = self.user_model(
            x['userId'], # N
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
        """특정 사용자의 임베딩 벡터 반환"""
        return tf.squeeze(
            self.user_model(tf.constant([user_id]))
        ).numpy()

    def get_item_vecs(self, item_ids, **argv):
        """여러 영화의 임베딩 벡터들 반환"""
        return self.movie_model(tf.constant(item_ids)).numpy()
    
class MF():
    def load_model(self, filename):
        with open(filename, 'rb') as f:
            mf = pickle.load(f)
        self.movie_ids = mf['mf_model']['movie_ids']
        self.rating_mean = mf['mean_model']
        self.model = common.AdditiveModel([
            common.MeanModel.from_model_data(mf['mean_model']), 
            MFModel.from_model_data(mf['mf_model'])
        ])
    
    def get_user_vec(self, user_id, **argv):      
        return tf.squeeze(
            self.model.get_user_vec(user_id)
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