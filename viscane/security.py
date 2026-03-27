from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db

PASSWORD_HASH_METHOD = "pbkdf2:sha256"


def hash_password(password):
    return generate_password_hash(password, method=PASSWORD_HASH_METHOD)


def verify_password(password_hash, raw_password):
    try:
        return check_password_hash(password_hash, raw_password)
    except AttributeError:
        # Some Python/OpenSSL builds do not expose hashlib.scrypt, so any
        # scrypt-based hashes cannot be verified in this environment.
        return False


def verify_and_upgrade_password(user, raw_password):
    if verify_password(user.password, raw_password):
        return True
    if user.password == raw_password:
        user.password = hash_password(raw_password)
        db.session.commit()
        return True
    return False
