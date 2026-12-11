class TodayState:
    """
    변경 가능한 today 값을 감싸는 얇은 홀더

    서비스가 애플리케이션 ctx 전체를 참조하지 않고 today 값만 필요로 하는 경우를 위한 객체.
    """

    def __init__(self, value: str | None = None):
        self.value = value
