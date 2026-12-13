"""mf: Matrix Factorization (MeanModel 과 AdditiveModel 로 묶어 쓴다)

출처: 교재 `11.Matrix Factorization2.ipynb`
"""
import tensorflow as tf

from .common import EmbModel


# 사용자 임베딩 모델과 영화 임베딩 모델을 받아, Matrix Factorization 모델을 생성합니다.
# user_model과 movie_model은 model 파라미터로 받아들이면 재사용 할 수 있도록, 
# 파라미터화 할 수 있습니다.
class MFModel(tf.keras.Model):
    """
    기본 Matrix Factorization 모델
    
    사용자 벡터와 영화 벡터의 내적(dot product)으로 평점을 예측합니다.
    예측식: rating = user_vector · movie_vector
    """
    def __init__(self, user_ids, movie_ids, rank, l2_user = 0, l2_movie = 0):
        """
        Parameters:
            user_ids - np.array
                사용자 ID
            movie_ids - np.array
                영화 ID
            rank - int
                임베딩 벡터의 차원 수 (랭크)
        """
        super().__init__()

        self.user_ids = user_ids
        self.movie_ids = movie_ids
        self.rank = rank
        
        # 사용자 임베딩 모델 (rank 차원 벡터로 변환)
        self.user_model = EmbModel(user_ids, rank, l2 = l2_user)
        # 영화 임베딩 모델 (rank 차원 벡터로 변환)
        self.movie_model = EmbModel(movie_ids, rank, l2 = l2_movie)
        # axes = -1 로 설정하면 Row-wise(행별)로 내적 계산을 수행합니다.
        self.dot = tf.keras.layers.Dot(axes=-1)

    def build(self):
        """모델 초기화"""
        self.user_model.build()
        self.movie_model.build()

    def call(self, x, training=False):
        """
        평점 예측 (순전파)
        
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
        """모델 가중치와 설정을 딕셔너리로 반환 (저장용)"""
        return {
            'user_ids': self.user_ids,
            'movie_ids': self.movie_ids,
            'user_model': self.user_model.get_weights(),
            'movie_model': self.movie_model.get_weights(),
            'rank': self.rank
        }

    @staticmethod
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
        
        call()에서의 연산은 (사용자1, 아이템1), (사용자2, 아이템2), ... 의 쌍별 예측입니다.
        실제 모델은 사용자 단위로 다수의 아이템에 대한 예측을 하게 됩니다.
        이러한 상황을 고려한 더욱 최적화한 루틴으로,
        한명의 사용자에게 여러 개의 아이템의 평점을 예측합니다.
        
        Args:
            x (dict): {'userId': 사용자ID, 'movieIds': [영화ID 리스트]}
            
        Returns:
            예측 평점 배열
        """
        
        x_user = self.user_model(
            x['userId'], # N
            training=False
        )
        # item id 별로 user id의 임베딩을 가져오는 작업과, item id 별로 반복되는 user_emb를 만들 필요가 없고 단일 벡터와 
        # item id 행렬의 곱의 연산이 되므로 계산량이 줄어 들게 됩니다.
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
        )

    def get_item_vecs(self, item_ids, **argv):
        """여러 영화의 임베딩 벡터들 반환"""
        return self.movie_model(tf.constant(item_ids))
