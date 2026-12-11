from sqlalchemy import bindparam, text


def _text(sql, params):
    """리스트 값 파라미터는 IN (:x) 확장 바인딩으로 처리"""
    t = text(sql)
    expanding = [bindparam(k, expanding=True) for k, v in params.items() if isinstance(v, list)]
    return t.bindparams(*expanding) if expanding else t


def get_rows(engine, sql, params=None):
    """
    데이터베이스에서 여러 행을 조회하여 딕셔너리 리스트로 반환

    Args:
        engine: SQLAlchemy 데이터베이스 엔진
        sql (str): 실행할 SQL 쿼리문
        params (dict): SQL 쿼리 바인딩 파라미터

    Returns:
        list: 조회된 행들을 딕셔너리 형태로 담은 리스트
    """
    params = params or {}
    with engine.connect() as conn:
        result = conn.execute(_text(sql, params), params)
        return [dict(row._mapping) for row in result]


def get_row(engine, sql, params=None):
    """
    데이터베이스에서 단일 행을 조회하여 딕셔너리로 반환

    원본 대비 수정: bindparam(expand=True) 오타(→ expanding), 결과가 없을 때 오류 대신 {} 반환

    Returns:
        dict: 조회된 단일 행의 딕셔너리 (없으면 {})
    """
    params = params or {}
    with engine.connect() as conn:
        row = conn.execute(_text(sql, params), params).fetchone()
        return dict(row._mapping) if row else {}


def get_page_qry(offset, fetch):
    """
    페이징 쿼리 문자열과 파라미터 생성 (Oracle OFFSET/FETCH → PostgreSQL LIMIT/OFFSET)

    Returns:
        tuple: (페이징 쿼리 문자열, 파라미터 딕셔너리)
    """
    qry = ""
    d = {}
    if fetch > 0:
        qry = " LIMIT :fetch"
        d['fetch'] = fetch
    if offset > 0:
        qry += " OFFSET :offset"
        d['offset'] = offset
    return qry, d


def get_where_qry(q_dic):
    """
    WHERE 조건절 쿼리 문자열과 파라미터 생성 (재귀적으로 AND/OR 처리)

    Args:
        q_dic (dict): WHERE 조건 딕셔너리
                     키가 'and'/'or'인 경우 중첩된 조건으로 처리
                     키가 튜플인 경우 (파라미터명, 연산자) 형태로 처리

    Returns:
        tuple: (WHERE 조건 문자열 리스트, 파라미터 딕셔너리)
    """
    qry_list = list()
    v_dic = dict()
    for k, v in q_dic.items():
        if type(k) == str and k.lower() in ['and', 'or']:
            q, v = get_where_qry(v)
            qry_list.append((' ' + k.upper() + ' ').join(q))
            v_dic = {**v_dic, **v}
        else:
            if k[1].find(':') < 0:
                qry_list.append(k[1] + ':' + k[0])
                v_dic[k[0]] = v
            else:
                qry_list.append(k[1])
                v_dic[k[0]] = v
    return qry_list, v_dic
