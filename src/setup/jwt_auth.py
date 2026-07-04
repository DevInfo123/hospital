from datetime import datetime, timedelta
from typing import Dict

import jwt
from fastapi import Depends
from fastapi.security import HTTPBearer
from passlib.context import CryptContext

from src.helpers.response import ResponseCode
from src.setup.redis import RedisBackend
from src.setup.setting import settings

Redis = RedisBackend

SECRET_KEY = settings.JWT_SECRET_KEY

ALGORITHM = settings.JWT_ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
REFRESH_TOKEN_EXPIRE_MINUTES = settings.JWT_REFRESH_TOKEN_EXPIRE_MINUTES

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

bearer_scheme = HTTPBearer()


async def get_token(token=Depends(bearer_scheme)) -> str:
    """Fastapi Dependency to get the JWT/Bearer Token"""
    return str(token.credentials)


async def create_jwt_token(data: dict, expires_delta: timedelta) -> str:
    """Creates an JWT Token with `data` and `expire_delta`"""
    data = data.copy()
    expire = datetime.utcnow() + expires_delta
    data.update({"exp": expire})
    encoded_jwt = jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def create_non_exp_token(data: dict):
    """
    Generate JWT without expiration
    """
    token = jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)
    return token


def extraxt_user_data(token: str) -> Dict | None:
    """Fastapi Dependency to get JWT Data from the User"""
    try:
        data = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.exceptions.InvalidTokenError as e:
        if isinstance(e, jwt.exceptions.ExpiredSignatureError):
            return ResponseCode.TOKEN_EXPIRED
        else:
            print("Token is invalid")
            return ResponseCode.FORBIDDEN
    return data


async def create_access_token(data: Dict) -> str:
    """Creates an JWT Access Token with `data` and expires after `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`"""
    return await create_jwt_token(data, timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))


async def create_refresh_token(data: Dict, redis: Redis) -> str:
    """Creates an Refresh Token with the `user_uid` and needs `redis`"""
    refresh_token: str = await create_jwt_token(data, timedelta(minutes=REFRESH_TOKEN_EXPIRE_MINUTES))
    await redis.sadd("refresh_tokens", refresh_token)
    return refresh_token


async def invalidate_refresh_token(refresh_token: str, redis: Redis) -> None:
    """Invalidates a Refresh Token"""
    await redis.srem("refresh_tokens", refresh_token)


async def check_refresh_token(refresh_token: str, redis: Redis) -> Dict | None:
    """Checks if a Refresh Token is valid (in Redis Cache)"""
    refresh_tokens = [refresh_token.decode("utf-8") for refresh_token in await redis.smembers("refresh_tokens")]
    if refresh_token in refresh_tokens:
        data = extraxt_user_data(refresh_token)
        return data
    return None


async def generate_tokens(data: Dict, redis: Redis) -> Dict:
    """Generates Access and Refresh Token with `data`, `user_uid` and needs redis"""
    access_token: str = await create_access_token(data)
    refresh_token: str = await create_refresh_token(data, redis)
    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}
