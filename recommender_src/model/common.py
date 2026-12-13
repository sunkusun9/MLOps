"""여러 모델이 함께 쓰는 기반 모델: 임베딩, 가법 결합, 평균 모델

출처: 교재 `11.Matrix Factorization2.ipynb` (학습 + 서비스용 메서드 포함 원형)
"""
import tensorflow as tf


class EmbModel(tf.keras.Model):
    """
    ID를 임베딩 벡터로 변환하는 기본 모델
    
    정수형 ID(사용자 ID, 영화 ID 등)를 고정 크기의 임베딩 벡터로 변환합니다.
    """
    def __init__(self, ids, size, l2=0):
        """
        Args:
            ids (list): 변환할 ID 목록 (예: [1, 2, 3, ...])
            size (int): 임베딩 벡터의 차원 수
            l2 (float): L2 정규화 계수 (0이면 정규화 없음)
        """
        super().__init__()
        
        # ID를 인덱스로 변환하는 레이어 (0은 OOV - Out Of Vocabulary)
        self.lu_ids = tf.keras.layers.IntegerLookup(
            vocabulary=tf.constant(ids)
        )
        
        # L2 정규화 설정
        if l2 > 0:
            reg = tf.keras.regularizers.L2(l2)
        else:
            reg = None
            
        # 인덱스를 임베딩 벡터로 변환하는 레이어
        self.emb = tf.keras.layers.Embedding(
            len(ids) + 1,  # +1은 OOV를 위한 공간
            size, 
            embeddings_regularizer=reg
        )
        self.output_size = size

    def build(self):
        """레이어들을 초기화합니다"""
        input_shape = (None, 1)
        # 1. Lookup 레이어 build
        self.lu_ids.build(input_shape)
    
        # 2. Lookup 후 Embedding 레이어 shape 계산
        lu_shape = self.lu_ids.compute_output_shape(input_shape)
    
        # 3. Embedding 레이어 build
        self.emb.build(lu_shape)
    
    def call(self, x, training=False):
        """
        x에 대한 임베딩 반환
        
        Args:
            x: ID 텐서 (N, 1) 형태
            training: 학습 모드 여부
            
        Returns:
            임베딩 벡터 (N, size) 형태
        """
        x = self.lu_ids(x) # 정수형 ID(N×1) → Embedding Index (N×1)
        return self.emb(x, training=training) # Embedding Index → 임베딩 벡터 (N×size)


# 제공한 모델 각각의 예측 결과를 더하는 모델을 만듭니다.
class AdditiveModel(tf.keras.Model):
    """
    여러 모델의 예측값을 합산하는 앙상블 모델
    
    여러 개의 서브 모델들의 예측값을 더해서 최종 예측을 만듭니다.
    예: MeanModel + MFModel 처럼 조합 가능
    예측식: rating = model1(x) + model2(x) + ... + modelN(x)
    """
    def __init__(self, models):
        """
        Parameters:
            models: list
                tf.keras.Model 객체로 이루진 리스트입니다.
        """
        super().__init__()
        self.models = models

    def build(self):
        """모든 서브 모델 초기화"""
        for i in self.models:
            i.build()

    def call(self, x, training=False):
        """
        모든 모델의 예측값을 합산
        
        Args:
            x: 입력 데이터
            training: 학습 모드 여부
            
        Returns:
            모든 모델의 예측값 합
        """
        # 각각의 모델에서 나온 출력을 모으기 위한 리스트 입니다.
        y_hat = []
        for i in self.models:
            y_hat.append(i(x, training=training))
        # tf.reduce_sum: 주어진 텐서의 합을 구해줍니다. axis = 0: 첫번째 차원(모델의 위치를 나타내는 차원)에 대한 합을 구합니다.
        return tf.reduce_sum(y_hat, axis=0)

    def predict_by_userid(self, x):
        """
        한 사용자에 대한 여러 영화 예측
        
        call()에서의 연산은 (사용자1, 아이템1), (사용자2, 아이템2), ... 의 쌍별 예측입니다.
        실제 모델은 사용자 단위로 다수의 아이템에 대한 예측을 하게 됩니다.
        이러한 상황을 고려한 더욱 최적화한 루틴으로,
        한명의 사용자에게 여러 개의 아이템의 평점을 예측합니다.
        """
        y_hat = []
        for i in self.models:
            y_hat.append(i.predict_by_userid(x))
        return tf.reduce_sum(y_hat, axis=0)
        
    def get_user_vec(self, user_id, **argv):
        """모든 모델의 사용자 벡터를 연결 (concatenate)"""
        return tf.concat(
            [i.get_user_vec(user_id, **argv) for i in self.models], axis=-1
        )

    def get_item_vecs(self, item_ids, **argv):
        """모든 모델의 영화 벡터들을 연결 (concatenate)"""
        return tf.concat(
            [i.get_item_vecs(item_ids, **argv) for i in self.models], axis=-1
        )


# 평균, 사용자 편향, 영화 편향을 모델링하는 Baseline 모델
class MeanModel(tf.keras.Model):
    """
    평균 기반 예측 모델 (Baseline)
    
    전체 평균 + 사용자 편향 + 영화 편향을 더해서 기본적인 평점을 예측합니다.
    예측식: rating = 전체평균 + 사용자편향 + 영화편향
    """
    def __init__(self, user_ids, movie_ids, initial_mean, l2 = 0, l2_user = 0, l2_movie = 0):
        """
        Args:
            user_ids (list): 사용자 ID 목록
            movie_ids (list): 영화 ID 목록
            initial_mean (float): 초기 평균값
            l2: 이전 평점의 가중치에 대한 규제
            l2_user: 사용자 상대 평균에 대한 규제
            l2_movie: 영화 상대 평균에 대한 규제
        """
        super().__init__()
        self.mean =self.add_weight(shape=(), initializer=tf.keras.initializers.Constant(initial_mean), dtype=tf.float32, name='mean')
        self.prev_weight = self.add_weight(shape=(), initializer=tf.keras.initializers.Constant(0), dtype=tf.float32, name='prev_weight')
        self.weight_regularizer = tf.keras.regularizers.L2(l2)
        self.user_ids = user_ids
        self.movie_ids = movie_ids
        # 사용자별 편향값 (크기 1인 임베딩)
        self.user_mean_model = EmbModel(user_ids, 1, l2 = l2_user)
        
        # 영화별 편향값 (크기 1인 임베딩)
        self.movie_mean_model = EmbModel(movie_ids, 1, l2 = l2_movie)

    def build(self):
        """모델 초기화"""
        self.user_mean_model.build()
        self.movie_mean_model.build()

    def call(self, x, training=False):
        """
        평점 예측
        
        Args:
            x (dict): {'userId': 사용자ID, 'movieId': 영화ID, 'prev_rating': 이전 평점}
            training: 학습 모드 여부
            
        Returns:
            예측 평점 = 전체평균 + 사용자편향 + 영화편향
        """
        if training:
            self.add_loss(self.weight_regularizer(self.prev_weight))
        return self.mean + self.prev_weight * x['prev_rating'] + \
                tf.squeeze(self.user_mean_model(x['userId'], training=training) + self.movie_mean_model(x['movieId'], training=training), axis=-1)
            
    def get_model_data(self):
        """모델 가중치와 설정을 딕셔너리로 반환"""
        return {
            'mean': self.mean.numpy(),
            'prev_weight': self.prev_weight.numpy(),
            'user_ids': self.user_ids,
            'movie_ids': self.movie_ids,
            'user_mean_model': self.user_mean_model.get_weights(),
            'movie_mean_model': self.movie_mean_model.get_weights(),
        }

    @staticmethod
    def from_model_data(model_data):
        """저장된 모델 데이터로부터 모델 복원"""
        model = MeanModel(
            model_data['user_ids'], model_data['movie_ids'], 0
        )
        model.build()
        model.mean.assign(model_data['mean'])
        model.prev_weight.assign(model_data['prev_weight'])
        model.user_mean_model.set_weights(model_data['user_mean_model'])
        model.movie_mean_model.set_weights(model_data['movie_mean_model'])
        return model
    
    def predict_by_userid(self, x):
        """
        한 사용자에 대한 여러 영화의 평점을 한번에 예측
        
        call()은 (사용자1, 영화1), (사용자2, 영화2) 형태의 pair 예측이지만,
        실제로는 한 사용자가 여러 영화를 평가하는 경우가 많으므로
        이를 최적화한 메서드입니다.
        
        Args:
            x (dict): {'userId': 사용자ID, 'movieIds': [영화ID 리스트]}
            
        Returns:
            예측 평점 배열
        """
        x_user = self.user_mean_model(
            x['userId'], # N
            training=False
        )
        # 단일 사용자 벡터와 여러 영화 벡터의 브로드캐스트 연산으로 계산량 감소
        x_movie = self.movie_mean_model(
            x['movieIds'], # N
            training=False
        )
        return tf.squeeze(x_user + x_movie, axis=-1) + self.prev_weight * x['prev_rating'] + self.mean

    def get_user_vec(self, user_id, **argv):
        """사용자 벡터 반환 (MeanModel에서는 편향을 나타내기 위해 1.0 반환)"""
        return tf.constant([1.0])

    def get_item_vecs(self, item_ids, **argv):
        """영화 벡터들 반환 (편향값)"""
        return self.movie_mean_model(
            tf.constant(item_ids)
        )
