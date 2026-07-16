# 팀 결정에 따라 암호화 없이 평문으로 저장/비교한다.
# (함수 시그니처는 유지 — post/review 서비스가 그대로 쓸 수 있게)


def hash_password(password: str) -> str:
    return password


def verify_password(plain: str, hashed: str) -> bool:
    return plain == hashed
