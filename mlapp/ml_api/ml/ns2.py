import tensorflow as tf
import pickle
import numpy as np
from . import common

class UserHistModelNS(common.UserHistModel):
    def __init__(self, user_ids, user_emb_size, movie_model, output_size, hidden_units = [], l2=0, rnn = {'type': 'lstm', 'unit': 32}, hist_cnt=8):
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

    def build(self):
        self.user_model.build()
        user_model_shape = (None, self.user_model.output_size)
        if self.rnn is None:
            hist_model_shape = (None, self.movie_model.output_size)
        else:
            hist_model_shape = self.rnn.compute_output_shape((None, self.hist_cnt, self.movie_model.output_size))
            self.rnn.build((None, self.hist_cnt, self.movie_model.output_size))
        shape_ = self.cc.compute_output_shape([user_model_shape, hist_model_shape])
        for i in self.hidden_layers:
            i.build(shape_)
            shape_ = i.compute_output_shape(shape_)
        self.o.build(shape_)
    
    def call(self, x, prev_movieIds, prev_ts, training=False):
        hist_vec = self.movie_model(prev_movieIds, prev_ts, training=training)
        if self.rnn != None:
            hist_vec = self.rnn(hist_vec) # N×32
        else:
            # rnn을 사용하지 않는 다면 평균을 사용합니다. N×(rank + 1)
            hist_vec =  tf.reduce_mean(hist_vec, axis = -2) 
        x = self.cc([
            self.user_model(x, training=training), 
            hist_vec
        ])
        for i in self.hidden_layers:
            x = i(x)
        return self.o(x)

class NSMeanModel(tf.keras.Model):
    def __init__(self, movie_ids, l2=0):
        """
        Parameters:
            movie_ids: 임베딩을 부여할 영화 id의 list
            l2: L2 정규화 계수
        """
        super().__init__()

        self.movie_ids = movie_ids
        self.movie_mean_model = common.EmbModel(movie_ids, 1, l2=l2)

    def call(self, x, training = False):
        I = tf.expand_dims(tf.ones_like(x['userId'], dtype = tf.float32), axis = -1)
        W_prime = self.movie_mean_model(x['movieId'], training = training)
        Logit = tf.matmul(I, W_prime, transpose_b = True)
        return Logit

    def build(self):
        self.movie_mean_model.build()

    def get_model_data(self):
        return {
            'movie_ids': self.movie_ids,
            'movie_mean_model': self.movie_mean_model.get_weights()
        }

    def from_model_data(model_data):
        model = NSMeanModel(
            model_data['movie_ids']
        )
        model.build()
        model.movie_mean_model.set_weights(model_data['movie_mean_model'])
        return model
    
    def get_user_vec(self, user_id, **argv):
        return tf.constant([1.0])

    def get_item_vecs(self, item_ids, **argv):
        return self.movie_mean_model(
            tf.constant(item_ids)
        )

class NSModel2(tf.keras.Model):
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
            hist_cnt: 사용할 이력 개수
            movieinfo: 영화 메타데이터
            movie_ids: 영화 ID 목록
            movie_emb_config: 영화 임베딩 설정
            movie_hidden_units: 영화 모델 히든 레이어 크기들
            rank: 최종 벡터 차원
            l2_user: 사용자 모델 L2 정규화 계수
            l2_movie: 영화 모델 L2 정규화 계수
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
        self.user_model = UserHistModelNS(user_ids, user_emb_size, self.movie_model, rank, user_hidden_units, rnn=rnn, hist_cnt=hist_cnt, l2=l2_user)

    def build(self):
        """모델 초기화 (중복 방지)"""
        if self.is_built:
            return
        self.user_model.build()
        self.movie_model.build()
        self.is_built = True

    def call(self, x, training=False):
        """
        Logit 계산 (RNN 기반 이력 활용)
        
        Args:
            x (dict):
                - userId: 사용자 ID
                - prev_movieIds: 이전 N개 영화 ID들
                - prev_ts: 이전 N개 시청 시간들
            training: 학습 모드 여부
            
        Returns:
            예측 평점 = user_vector(RNN) · movie_vector
        """
        I = self.user_model(
            x['userId'], 
            x['prev_movieIds'], 
            x['prev_ts'],
            training=training
        )
        W_prime = self.movie_model(x['movieId'], x['ts'], training=training)
        Logit = tf.matmul(I, W_prime, transpose_b=True) # transpose_b=True, W_prime를 Transpose를 하여 행렬곱을 합니다.
        return Logit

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

    def predict_by_userid(self, x):
        """
        한 사용자에 대한 여러 영화 평점 예측
        
        call()에서는 배치별 (사용자1, 아이템1), (사용자2, 아이템2), ... 로 쌍별 계산입니다.
        그런 상황 사용자 아이디 텐서는 아이템갯수에 대한 반복을 하게 됩니다.
        이러한 상황이 비효율 경우 최적화를 해야하며,
        하나의 사용자에게 대한 여러 아이템들의 평점을 계산합니다.
        
        Args:
            x (dict):
                - userId: 사용자 ID
                - prev_movieIds: 이전 N개 영화 ID들
                - prev_ratings: 이전 N개 평점들
                - prev_ts: 이전 N개 시청 시간들
                - movieIds: [영화 ID 리스트]
                - ts: 현재 시간
        """
        
        x_user = self.user_model(
            x['userId'],
            x['prev_movieIds'], 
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
                tf.constant([user_id], tf.int64), tf.constant([argv['prev_movieIds']], tf.int64), tf.constant([argv['prev_ts']], tf.int64)
            )
        )

    def get_item_vecs(self, item_ids, **argv):
        """여러 영화의 임베딩 벡터들 반환"""
        return self.movie_model(tf.constant(item_ids, tf.int64), tf.constant(argv['ts'], tf.int64))
    
    def from_model_data(model_data):
        """저장된 모델 데이터로부터 모델 복원"""
        model = NSModel2(
            model_data['user_ids'],  model_data['user_emb_size'], model_data['user_hidden_units'], model_data.get('rnn', None), model_data['hist_cnt'],
            model_data['movieinfo'], model_data['movie_ids'], model_data['movie_emb_config'], model_data['movie_hidden_units'],
            model_data['rank']
        )
        model.build()
        model.user_model.set_weights(model_data['user_model'])
        model.movie_model.set_weights(model_data['movie_model'])
        return model
    
    def get_movieIds(self, ts):
        return self.movie_model.get_movieIds(ts)

class MF_ns2():
    def __init__(self):
        self.ts = 0
    def load_model(self, filename):
        with open(filename, 'rb') as f:
            ns2 = pickle.load(f)
        self.movie_ids = None
        self.hist_cnt = ns2['ns_model2']['hist_cnt']
        self.ns_model = NSModel2.from_model_data(ns2['ns_model2'])
        self.model =  common.AdditiveModel([
            NSMeanModel.from_model_data(ns2['ns_mean_model']), 
            self.ns_model
        ])
    
    def get_user_vec(self, user_id, **argv):
        prev_movieIds = argv['view_movie_ids'][:self.hist_cnt]
        if len(prev_movieIds) == 0:
            prev_movieIds = [0]
        prev_movieIds = np.pad(prev_movieIds, (0, self.hist_cnt - len(prev_movieIds)), constant_values=np.int64(0))
        prev_ts = argv['view_timestamps'][:self.hist_cnt]
        if len(prev_ts) == 0:
            prev_ts = [self.ts]
        prev_ts = np.pad(prev_ts, (0, self.hist_cnt - len(prev_ts)), constant_values=np.max(prev_ts) + 1)
        ts_sort = np.argsort(prev_ts)
        return tf.squeeze(
            self.model.get_user_vec(
                user_id, prev_movieIds = prev_movieIds[ts_sort], prev_ts = prev_ts[ts_sort]
            )
        ).numpy()
    
    def get_item_vecs(self, batch_size = 1024, **argv):
        self.ts = argv['ts']
        self.movie_ids = self.ns_model.get_movieIds(self.ts)
        return self.movie_ids, np.vstack([
            self.model.get_item_vecs(self.movie_ids[i: i + batch_size], ts = self.ts).numpy()
            for i in range(0, len(self.movie_ids), batch_size)
        ])
    
    def get_item_vecs_by_id(self, movie_ids, batch_size = 1024, **argv):
        return np.vstack([
            self.model.get_item_vecs(movie_ids[i: i + batch_size], ts = self.ts).numpy()
            for i in range(0, len(movie_ids), batch_size)
        ])
    