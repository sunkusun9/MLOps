"""
추천 시스템 TensorFlow 모델 모듈

Matrix Factorization 기반의 다양한 추천 모델을 제공합니다:
- 기본 임베딩 모델
- Baseline 평균 모델
- Matrix Factorization
- 사용자 시청 이력 기반 모델
- 영화 메타데이터 기반 모델
- 통합 고급 모델
- RNN 기반 모델 (LSTM/GRU)

note/7.Matrix Factorization2.ipynb, note/8.Matrix Factorization3.ipynb에서 추출
"""

import tensorflow as tf
import numpy as np


class EmbModel(tf.keras.Model):
    """
    ID를 임베딩 벡터로 변환하는 기본 층

    정수형 ID(사용자 ID, 영화 ID 등)를 고정 크기의 임베딩 벡터로 변환합니다.
    """
    def __init__(self, ids, size, l2=0):
        """
        Args:
            ids (list): 변환할 ID 목록 (예: [1, 2, 3, ...])
            size (int): 임베딩 벡터의 차원 수
            l2 (float): L2 정규화 계수 (0이면 정규화 미사용)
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
        self.is_built = False

    def build(self):
        """레이어들을 초기화합니다"""
        if self.is_built:
            return
        input_shape = (None, 1)
        # 1. Lookup 레이어 build
        self.lu_ids.build(input_shape)

        # 2. Lookup 후 Embedding 레이어 shape 계산
        lu_shape = self.lu_ids.compute_output_shape(input_shape)

        # 3. Embedding 레이어 build
        self.emb.build(lu_shape)
        self.is_built = True

    def call(self, x, training=False):
        """
        x를 받아 임베딩 변환

        Args:
            x: ID 텐서 (N, 1) 형태
            training: 학습 모드 여부

        Returns:
            임베딩 벡터 (N, size) 형태
        """
        x = self.lu_ids(x)  # 원래의 ID(N×1) 를 Embedding Index (N×1)
        return self.emb(x, training=training)  # Embedding Index 를 임베딩 벡터 (N×size)


class MeanModel(tf.keras.Model):
    """
    평균 기반 예측 모델 (Baseline)

    전체 평균 + 이전 평점 가중치 + 사용자 편향 + 영화 편향을 합쳐서 기본적인 예측을 수행합니다.
    공식: rating = 전체평균 + prev_weight * prev_rating + 사용자편향 + 영화편향
    """
    def __init__(self, user_ids, movie_ids, initial_mean, l2=0, l2_user=0, l2_movie=0):
        """
        Args:
            user_ids (list): 사용자 ID 목록
            movie_ids (list): 영화 ID 목록
            initial_mean (float): 전체 평점 평균 초기값
            l2 (float): prev_weight L2 정규화 계수
            l2_user (float): 사용자 편향 L2 정규화 계수
            l2_movie (float): 영화 편향 L2 정규화 계수
        """
        super().__init__()

        # 전체 평균 (학습 가능한 가중치)
        self.mean = self.add_weight(
            shape=(), initializer=tf.keras.initializers.Constant(initial_mean),
            dtype=tf.float32, name='mean'
        )
        # 이전 평점 반영 가중치 (학습 가능)
        self.prev_weight = self.add_weight(
            shape=(), initializer=tf.keras.initializers.Constant(0),
            dtype=tf.float32, name='prev_weight'
        )
        self.weight_regularizer = tf.keras.regularizers.L2(l2)
        self.user_ids = user_ids
        self.movie_ids = movie_ids

        # 사용자별 편향값 (크기 1인 임베딩)
        self.user_mean_model = EmbModel(user_ids, 1, l2=l2_user)

        # 영화별 편향값 (크기 1인 임베딩)
        self.movie_mean_model = EmbModel(movie_ids, 1, l2=l2_movie)
        self.is_built = False

    def build(self):
        """모델 초기화"""
        if self.is_built:
            return
        self.user_mean_model.build()
        self.movie_mean_model.build()
        self.is_built = True

    def call(self, x, training=False):
        """
        평점 예측

        Args:
            x (dict): {'userId': 사용자ID, 'movieId': 영화ID, 'prev_rating': 이전 평점}
            training: 학습 모드 여부

        Returns:
            예측 평점 = 전체평균 + prev_weight * prev_rating + 사용자편향 + 영화편향
        """
        if training:
            self.add_loss(self.weight_regularizer(self.prev_weight))
        return self.mean + self.prev_weight * x['prev_rating'] + \
            tf.squeeze(
                self.user_mean_model(x['userId'], training=training) +
                self.movie_mean_model(x['movieId'], training=training),
                axis=-1
            )

    def get_model_data(self):
        """모델 가중치를 딕셔너리로 반환"""
        return {
            'mean': self.mean.numpy(),
            'prev_weight': self.prev_weight.numpy(),
            'user_ids': self.user_ids,
            'movie_ids': self.movie_ids,
            'user_mean_model': self.user_mean_model.get_weights(),
            'movie_mean_model': self.movie_mean_model.get_weights()
        }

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

        call()은 (사용자1, 영화1), (사용자2, 영화2) 형태의 pair 단위이지만,
        실사용시는 한 사용자가 여러 영화를 보는 경우가 많으므로
        이를 최적화한 메서드입니다.

        Args:
            x (dict): {'userId': 사용자ID, 'movieIds': [영화ID 리스트], 'prev_rating': 이전 평점}

        Returns:
            예측 평점 배열
        """
        x_user = self.user_mean_model(
            x['userId'], # N
            training=False
        )
        # 여러 영화의 편향에 대한 영화 편향을 브로드캐스트 방식으로 빠르게 계산
        x_movie = self.movie_mean_model(
            x['movieIds'], # N
            training=False
        )
        return tf.squeeze(x_user + x_movie, axis=-1) + self.prev_weight * x['prev_rating'] + self.mean

    def get_user_vec(self, user_id, **argv):
        """사용자 벡터 반환 (MeanModel에서는 의미가 없어서 단순 1.0 반환)"""
        return tf.constant([1.0])

    def get_item_vecs(self, item_ids, **argv):
        """영화 벡터들 반환 (편향값)"""
        return self.movie_mean_model(
            tf.constant(item_ids)
        )

class MeanModel2(tf.keras.Model):
    """
    이전 N개 평점을 Dense 레이어로 처리하는 평균 기반 예측 모델

    MeanModel의 단일 스칼라 prev_weight 대신, hist_cnt개의 이전 평점을 Dense(1)로 집약합니다.
    공식: rating = 전체평균 + Dense(prev_ratings) + 사용자편향 + 영화편향
    """
    def __init__(self, user_ids, movie_ids, initial_mean, hist_cnt=1, l2=0, l2_user=0, l2_movie=0):
        """
        Args:
            user_ids (list): 사용자 ID 목록
            movie_ids (list): 영화 ID 목록
            initial_mean (float): 전체 평점 평균 초기값
            hist_cnt (int): 이전 평점 개수 (Dense 입력 차원)
            l2 (float): prev_weights Dense 레이어 L2 정규화 계수
            l2_user (float): 사용자 편향 L2 정규화 계수
            l2_movie (float): 영화 편향 L2 정규화 계수
        """
        super().__init__()
        self.mean = self.add_weight(
            shape=(), initializer=tf.keras.initializers.Constant(initial_mean),
            dtype=tf.float32, name='mean'
        )
        self.hist_cnt = hist_cnt
        self.prev_weights = tf.keras.layers.Dense(
            1,
            kernel_initializer='glorot_normal',
            kernel_regularizer=tf.keras.regularizers.L2(l2) if l2 > 0 else None
        )
        self.user_ids = user_ids
        self.movie_ids = movie_ids
        self.user_mean_model = EmbModel(user_ids, 1, l2=l2_user)
        self.movie_mean_model = EmbModel(movie_ids, 1, l2=l2_movie)
        self.is_built = False

    def build(self):
        """모델 초기화"""
        if self.is_built:
            return
        self.prev_weights.build((None, self.hist_cnt))
        self.user_mean_model.build()
        self.movie_mean_model.build()
        self.is_built = True

    def call(self, x, training=False):
        """
        평점 예측

        Args:
            x (dict): {'userId': 사용자ID, 'movieId': 영화ID, 'prev_ratings': 이전 평점 배열}
            training: 학습 모드 여부

        Returns:
            예측 평점 = 전체평균 + Dense(prev_ratings) + 사용자편향 + 영화편향
        """
        return self.mean + tf.squeeze(
            self.prev_weights(x['prev_ratings'], training=training) +
            self.user_mean_model(x['userId'], training=training) +
            self.movie_mean_model(x['movieId'], training=training),
            axis=-1
        )

    def get_model_data(self):
        """모델 가중치를 딕셔너리로 반환"""
        return {
            'mean': self.mean.numpy(),
            'prev_weights': self.prev_weights.get_weights(),
            'user_ids': self.user_ids,
            'movie_ids': self.movie_ids,
            'user_mean_model': self.user_mean_model.get_weights(),
            'movie_mean_model': self.movie_mean_model.get_weights(),
            'hist_cnt': self.hist_cnt
        }

    def from_model_data(model_data):
        """저장된 모델 데이터로부터 모델 복원"""
        model = MeanModel2(
            model_data['user_ids'], model_data['movie_ids'], 0,
            hist_cnt=model_data['hist_cnt']
        )
        model.build()
        model.mean.assign(model_data['mean'])
        model.prev_weights.set_weights(model_data['prev_weights'])
        model.user_mean_model.set_weights(model_data['user_mean_model'])
        model.movie_mean_model.set_weights(model_data['movie_mean_model'])
        return model

    def predict_by_userid(self, x):
        """
        한 사용자에 대한 여러 영화의 평점을 한번에 예측

        Args:
            x (dict): {'userId': 사용자ID, 'movieIds': [영화ID 리스트], 'prev_ratings': 이전 평점 배열}

        Returns:
            예측 평점 배열
        """
        x_user = self.user_mean_model(x['userId'], training=False)
        x_movie = self.movie_mean_model(x['movieIds'], training=False)
        return tf.squeeze(x_user + x_movie + self.prev_weights(x['prev_ratings']), axis=-1) + self.mean

    def get_user_vec(self, user_id, **argv):
        """사용자 벡터 반환 (MeanModel에서는 의미가 없어서 단순 1.0 반환)"""
        return tf.constant([1.0])

    def get_item_vecs(self, item_ids, **argv):
        """영화 벡터들 반환 (편향값)"""
        return self.movie_mean_model(tf.constant(item_ids))


class AdditiveModel(tf.keras.Model):
    """
    여러 모델 예측값을 합산하는 앙상블 모델

    여러 서로 다른 모델들의 예측값을 합쳐서 최종 평점을 만듭니다.
    예: MeanModel + MFModel 처럼 조합 가능
    공식: rating = model1(x) + model2(x) + ... + modelN(x)
    """
    def __init__(self, models):
        """
        Parameters:
            models: list
                tf.keras.Model 객체들 이루어진 리스트입니다.
        """
        super().__init__()
        self.models = models
        self.is_built = False

    def build(self):
        """모든 하위 모델 초기화"""
        if self.is_built:
            return
        for i in self.models:
            i.build()
        self.is_built = True

    def call(self, x, training=False):
        """
        모든 모델 예측값을 합산

        Args:
            x: 입력 데이터
            training: 학습 모드 여부

        Returns:
            모든 모델 출력의 합
        """
        # 개별로 모델에게 예측 값들의 리스트를 저장할 리스트 입니다.
        y_hat = []
        for i in self.models:
            y_hat.append(i(x, training=training))
        # tf.reduce_sum: 주어진 텐서의 값을 더합니다. axis = 0: 첫번째 축(여러 모델을 나타내는 축)을 따라 값을 합칩니다.
        return tf.reduce_sum(y_hat, axis=0)

    def predict_by_userid(self, x):
        """
        한 사용자에 대한 여러 영화 예측

        call()에서는 배치별 (사용자1, 아이템1), (사용자2, 아이템2), ... 를 쌍별 계산입니다.
        그런 상황 사용자 아이디 텐서는 아이템갯수에 대한 반복을 하게 됩니다.
        이러한 상황이 비효율 경우 최적화를 해야하며,
        하나의 사용자에게 대한 여러 아이템들의 평점을 계산합니다.
        """
        y_hat = []
        for i in self.models:
            y_hat.append(i.predict_by_userid(x))
        return tf.reduce_sum(y_hat, axis=0)

    def get_user_vec(self, user_id, **argv):
        """모든 모델 사용자 벡터를 결합 (concatenate)"""
        return tf.concat(
            [i.get_user_vec(user_id, **argv) for i in self.models], axis=-1
        )

    def get_item_vecs(self, item_ids, **argv):
        """모든 모델 영화 벡터들을 결합 (concatenate)"""
        return tf.concat(
            [i.get_item_vecs(item_ids, **argv) for i in self.models], axis=-1
        )


class UserHistModel(tf.keras.Model):
    """
    사용자 시청 이력 기반 모델

    사용자가 이전에 본 영화의 정보를 입력 받아
    사용자의 현재 선호도를 나타내는 벡터를 생성합니다.

    입력: 사용자ID + 이전 본 영화ID + 평점 점수
    출력: 사용자 선호 벡터
    """
    def __init__(self, user_ids, user_emb_size, movie_model, output_size, hidden_units = [], l2=0):
        """
        Parameters
            user_ids: np.array
                사용자 ID 목록
            user_emb_size: int
                사용자 기본 임베딩 크기
            movie_model: tf.keras.Model
                영화 모델 (영화 벡터를 생성)
            output_size: int
                출력 벡터의 크기
            hidden_units: list
                히든 레이어 크기들 (예: [64, 32])
            l2: float
                L2 정규화 계수, 0이면 정규화를 적용하지 않습니다.
        """
        super().__init__()
        # 사용자 기본 임베딩
        self.user_model = EmbModel(user_ids, user_emb_size)
        # 영화 임베딩 (외부에서 주입)
        self.movie_model = movie_model

        # L2 정규화 설정
        if l2 > 0:
            reg = tf.keras.regularizers.L2(l2)
        else:
            reg = None

        # 히든 레이어들 (ReLU 활성화)
        self.hidden_layers = [
            tf.keras.layers.Dense(
                i, activation='relu',
                kernel_initializer=tf.keras.initializers.HeNormal(),
                kernel_regularizer=reg
            ) for i in hidden_units
        ]

        # 출력층(Output Layer)
        if output_size > 0:
            self.o = tf.keras.layers.Dense(
                output_size, kernel_initializer = tf.keras.initializers.GlorotNormal(), kernel_regularizer=reg
            )
        else:
            self.o = None

        self.output_size = output_size
        # 사용자 벡터, 이전 시청 영화 벡터, 평점을 결합하기 위한 연결층(Concatenate Layer)을 생성합니다.
        self.cc = tf.keras.layers.Concatenate(axis = -1)
        self.is_built = False

    def build(self):
        """모델 초기화"""
        if self.is_built:
            return
        movie_model_shape = (None, self.movie_model.output_size)
        self.user_model.build()
        user_model_shape = (None, self.user_model.output_size)
        # Concatenate 후 shape 계산: [사용자벡터, 영화벡터, 평점]
        shape_ = self.cc.compute_output_shape([user_model_shape, movie_model_shape, (None, 1)])
        # 히든 레이어들 구성
        for i in self.hidden_layers:
            i.build(shape_)
            shape_ = i.compute_output_shape(shape_)
        # 출력 레이어 구성
        if self.o is not None:
            self.o.build(shape_)
        else:
            self.output_size = shape_[-1]
        self.is_built = True

    def call(self, x, prev_movieId, prev_rating, training=False):
        """
        사용자 선호 벡터 생성

        Args:
            x: 사용자 ID
            prev_movieId: 이전에 본 영화 ID
            prev_rating: 평점 점수
            training: 학습 모드 여부

        Returns:
            사용자 선호 벡터 (output_size 차원)
        """
        # 3가지 정보를 결합: 사용자 벡터 + 영화 벡터 + 평점
        x = self.cc([
             self.user_model(x), # 사용자 벡터를 가져옵니다. N×rank
             self.movie_model(prev_movieId), # 이전 시청 영화 벡터를 가져옵니다. N×rank
             tf.expand_dims(prev_rating, axis=-1) # 평점 점수. N×1
        ]) # N×(2×rank + 1)

        # 히든 레이어를 통과
        for i in self.hidden_layers:
            x = i(x)
        # 출력 레이어
        if self.o is not None:
            return self.o(x) # 출력값. N×rank
        else:
            return x


class UserHistModel_ts(UserHistModel):
    """
    시간 정보를 포함한 사용자 시청 이력 모델

    UserHistModel을 확장하여 시청 시간(timestamp) 정보를 추가로 활용합니다.
    """
    def call(self, x, prev_movieId, prev_rating, prev_ts, training=False):
        """
        사용자 선호 벡터 생성 (시간 포함)

        Args:
            x: 사용자 ID
            prev_movieId: 이전에 본 영화 ID
            prev_rating: 평점 점수
            prev_ts: 이전 시청 시간 (timestamp)
            training: 학습 모드 여부

        Returns:
            사용자 선호 벡터 (output_size 차원)
        """
        x = self.cc([
             self.user_model(x), # 사용자 벡터를 가져옵니다. N×rank
             self.movie_model(prev_movieId, prev_ts), # 이전 시청 영화 벡터를 가져옵니다 (시간 포함). N×rank
             tf.expand_dims(prev_rating, axis=-1) # 평점 점수. N×1
        ]) # N×(2×rank + 1)

        for i in self.hidden_layers:
            x = i(x)
        if self.o is not None:
            return  self.o(x) # 출력값. N×output_size
        else:
            return self.x

class MovieInfoModel(tf.keras.Model):
    """
    영화 메타데이터 기반 모델

    영화의 다양한 정보를 활용하여 영화 벡터를 생성합니다:
    - 장르 (Genre)
    - 컬렉션 (Collection)
    - 다각도 임베딩 (OpenAI API로 생성된 텍스트 임베딩)
    - 출시일 (시간 경과 반영)
    """
    def __init__(self, movieinfo, movie_ids, emb_config, output_size, hidden_units = [], l2=0):
        """
        Args:
            movieinfo (dict): 영화 메타데이터
                - ids: 영화 ID 목록
                - genre: 장르 원-핫 벡터
                - collection: 컬렉션 ID
                - ov_emb: OpenAI 임베딩
                - release_date: 출시일 (timestamp)
            movie_ids (list): 영화 ID 목록
            emb_config (dict): 임베딩 설정 {'movie': 크기, 'collection': 크기}
            output_size (int): 출력 벡터 크기
            hidden_units (list): 히든 레이어 크기들
            l2 (float): L2 정규화 계수
        """
        super().__init__()
        self.ids = movieinfo['ids']
        # 영화 ID를 인덱스로 변환
        self.lu_movie = tf.keras.layers.IntegerLookup(
            vocabulary=movieinfo['ids'][1:]
        )
        # 영화 별 장르 정보를 담는 상수텐서입니다
        self.genres = tf.constant(movieinfo['genre'])
        # 영화별 컬렉션 정보를 담고 있는 상수값 텐서
        self.collection = tf.constant(movieinfo['collection'])
        # 영화의 제목 + 다각도를 OpenAI에서 생성 Embedding 한걸 상수값 텐서
        self.ov_emb = tf.constant(movieinfo['ov_emb'])
        # 출시일 텐서
        self.release_date = tf.constant(movieinfo['release_date'], dtype=tf.int64)
        # 영화 기본 임베딩
        self.movie_model = EmbModel(movie_ids, emb_config['movie'], l2=l2)

        # L2 정규화 설정
        if l2 > 0:
            reg = tf.keras.regularizers.L2(l2)
        else:
            reg = None

        # 컬렉션 임베딩 레이어
        self.emb_collection = tf.keras.layers.Embedding(
            np.max(movieinfo['collection']) + 1,
            emb_config['collection'],
            embeddings_regularizer = reg
        )

        # 결합 레이어
        self.cc = tf.keras.layers.Concatenate(axis = -1)

        # 히든 레이어
        self.hidden_layers = [
            tf.keras.layers.Dense(
                i, activation='relu',
                kernel_initializer=tf.keras.initializers.HeNormal(),
                kernel_regularizer=reg
            ) for i in hidden_units
        ]

        # 출력 레이어: Dense(rank)
        if output_size > 0:
            self.o = tf.keras.layers.Dense(
                output_size, kernel_initializer = tf.keras.initializers.GlorotNormal(), kernel_regularizer=reg
            )
        else:
            self.o = None
        self.output_size = output_size
        self.is_built = False

    def get_movieinfo(self):
        """저장된 영화 메타데이터 반환"""
        return {
            'ids': self.ids,
            'genre': self.genres.numpy(),
            'collection': self.collection.numpy(),
            'ov_emb': self.ov_emb.numpy(),
            'release_date': self.release_date.numpy(),
        }
    
    def get_movieIds(self, ts):
        return np.array([
            i for i, j in zip(self.ids, self.release_date.numpy()) if j < ts 
        ])
    
    def build(self):
        """모델 초기화"""
        if self.is_built:
            return
        movie_model_shape = (None, self.movie_model.output_size)
        self.movie_model.build()
        self.emb_collection.build((None, ))
        # Concatenate 후 shape 계산: [기본임베딩, 장르, 컬렉션, 텍스트임베딩, 시간]
        shape_ = self.cc.compute_output_shape(
            [
                movie_model_shape, (None, self.genres.shape[-1]),
                self.emb_collection.compute_output_shape((None, )),
                (None, self.ov_emb.shape[-1]),(None, 1)
            ]
        )
        # 히든 레이어들 구성
        for i in self.hidden_layers:
            i.build(shape_)
            shape_ = i.compute_output_shape(shape_)
        # 출력 레이어 구성
        if self.o is not None:
            self.o.build(shape_)
        else:
            self.output_size = shape_[-1]
        self.is_built = True

    def call(self, x, ts, training=False):
        """
        영화 벡터 생성

        Args:
            x: 영화 ID
            ts: 현재 시간 (timestamp)
            training: 학습 모드 여부

        Returns:
            영화 특성 벡터
        """
        # 기본 영화 임베딩
        x_movie = self.movie_model(x, training=training)

        # 인덱스로 변환
        x = self.lu_movie(x)
        # 장르 벡터를 가져옵니다.
        x_genre = tf.gather(self.genres, x)
        # 컬렉션 번호 가져옵니다.
        x_collection = tf.gather(self.collection, x)
        # 컬렉션 임베딩을 가져옵니다.
        x_collection = self.emb_collection(x_collection)
        # OpenAI API로 생성 영화 다각도의 Embedding 벡터를 불러 옵니다.
        x_ov_emb =  tf.gather(self.ov_emb, x)
        # 출시일 가져옵니다
        x_ts = tf.gather(self.release_date, x)
        # 경과 시간을 Log로 -1 ~ 1로 정규화로 변환합니다.
        x_ts = tf.cast(
            (tf.minimum(
                tf.math.log(
                    tf.maximum(
                        tf.cast(ts  - x_ts, tf.float64) // 3600 // 24, 1  # 일 단위 계산
                    )
                ), 10  # 최대 log(10)
            ) - 5) / 5,  # -1 ~ 1 범위로 정규화
            tf.float32
        )
        # x_movie, x_genre, x_collection, x_ov_emb를 합쳐서 하나의 텐서로 만듭니다.
        x =  self.cc([
            x_movie, x_genre, x_collection, x_ov_emb, tf.expand_dims(x_ts, axis = -1)
        ])
        # 히든 레이어를 통과
        for i in self.hidden_layers:
            x = i(x)
        # 출력
        if self.o is not None:
            return self.o(x)
        else:
            return x

class UserHistModel2(UserHistModel):
    """
    RNN 기반 사용자 시청 이력 모델
    
    UserHistModel을 확장하여 RNN(LSTM/GRU)으로 여러 개의 시청 이력을 처리합니다.
    단일 이전 영화가 아닌 여러 개의 이력(hist_cnt개)을 시계열로 학습합니다.
    
    입력: 사용자ID + 이전 N개의 영화ID + 평점 + 시청시간
    출력: 사용자 선호 벡터
    """
    def __init__(self, user_ids, user_emb_size, movie_model, output_size, hidden_units = [], l2=0, rnn = {'type': 'lstm', 'unit': 32}, hist_cnt=8):
        """
        Args:
            user_ids: 사용자 ID 목록
            user_emb_size: 사용자 임베딩 크기
            movie_model: 영화 모델
            output_size: 출력 벡터 크기
            hidden_units: 히든 레이어 크기들
            l2: L2 정규화 계수
            rnn: RNN 설정 {'type': 'lstm'|'gru', 'unit': 크기} 또는 None (평균 사용)
            hist_cnt: 사용할 이력 개수 (기본 8개)
        """
        super().__init__(user_ids, user_emb_size, movie_model, output_size, hidden_units, l2)
        self.rnn_ = rnn
        self.hist_cnt = hist_cnt
        if rnn is None:
            self.rnn = None
        elif rnn['type'] == "lstm":
            self.rnn = tf.keras.layers.LSTM(rnn['unit'])
        elif rnn['type'] == "gru":
            self.rnn = tf.keras.layers.GRU(rnn['unit'])
        else:
            self.rnn = None
        # 각 이력 항목에 평점을 결합시킬 레이어
        self.cc2 = tf.keras.layers.Concatenate(axis=-1)

    def build(self):
        """모델 초기화"""
        self.user_model.build()
        user_model_shape = (None, self.user_model.output_size)
        if self.rnn is None:
            # RNN 없이 평균 사용 시
            hist_model_shape = (None, self.movie_model.output_size + 1)
        else:
            # RNN으로 시계열 처리
            hist_model_shape = self.rnn.compute_output_shape((None, self.hist_cnt, self.movie_model.output_size))
            self.rnn.build((None, self.hist_cnt, self.movie_model.output_size + 1))
        shape_ = self.cc.compute_output_shape([user_model_shape, hist_model_shape])
        for i in self.hidden_layers:
            i.build(shape_)
            shape_ = i.compute_output_shape(shape_)
        if self.o is not None:
            self.o.build(shape_)
        else:
            self.output_size = shape_[-1]
        
    def call(self, x, prev_movieIds, prev_ratings, prev_ts, training=False):
        """
        사용자 선호 벡터 생성 (RNN 기반)
        
        Args:
            x: 사용자 ID
            prev_movieIds: 이전 N개 영화 ID들 (N, hist_cnt) 형태
            prev_ratings: 이전 N개 평점들 (N, hist_cnt, 1) 형태
            prev_ts: 이전 N개 시청 시간들 (N, hist_cnt) 형태
            training: 학습 모드 여부
            
        Returns:
            사용자 선호 벡터
        """
        # 영화 벡터 + 평점 결합
        hist_vec = self.cc2([
            self.movie_model(prev_movieIds, prev_ts, training=training),
            prev_ratings
        ])
        if self.rnn != None:
            # RNN으로 시계열 처리
            hist_vec = self.rnn(hist_vec) # N×32
        else:
            # rnn을 사용하지 않는 경우는 평균을 사용합니다. N×(rank + 1)
            hist_vec =  tf.reduce_mean(hist_vec, axis = -2) 
        x = self.cc([
            self.user_model(x, training=training), 
            hist_vec
        ])
        for i in self.hidden_layers:
            x = i(x)
        if self.o is None:
            return x
        return self.o(x)
