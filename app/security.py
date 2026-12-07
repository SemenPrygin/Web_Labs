import hashlib
import hmac
import secrets


ITERATIONS = 600_000


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_bytes(16)  # для нового пароля берем случайную соль
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"{salt.hex()}:{digest.hex()}"


def check_password(password, saved):
    # при входе соль уже есть в записи, берем её оттуда
    salt = bytes.fromhex(saved.split(":")[0])
    return hmac.compare_digest(hash_password(password, salt), saved)


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()
