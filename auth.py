# auth.py
# This file handles password hashing and JWT tokens.
# Kept simple on purpose - good for learning, not bank-grade security.

import hashlib
import datetime
import jwt

# IMPORTANT: change this secret key before using this anywhere real.
SECRET_KEY = "change-this-secret-key-before-deploying"
ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 24


def hash_password(password):
    # Turns a plain password into a fixed-length scrambled string.
    hashed = hashlib.sha256(password.encode()).hexdigest()
    return hashed


def verify_password(password, hashed_password):
    # Checks if a plain password matches a stored hash.
    return hash_password(password) == hashed_password


def create_token(username):
    # Builds a JWT token that proves who the user is, valid for 24 hours.
    expire_time = datetime.datetime.utcnow() + datetime.timedelta(hours=TOKEN_EXPIRE_HOURS)
    payload = {"username": username, "exp": expire_time}
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return token


def decode_token(token):
    # Reads a JWT token and returns the username inside it.
    # Returns None if the token is invalid or expired.
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("username")
        return username
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
