import hashlib
import typing
from datetime import timedelta
from functools import cached_property

from strawberry import BasePermission
from strawberry.extensions import FieldExtension
from strawberry.fastapi import BaseContext
from strawberry.types.info import RootValueType, Info
from strawberry.types import Info as _Info

from src.helpers.models import UserInfoModel
from src.helpers.response import Response, ResponseCode
from src.helpers.strawberry_types import LoginError
from src.setup import redis
from src.setup.jwt_auth import extraxt_user_data
from src.setup.setting import settings


class IsAuthenticated(BasePermission):
    message = "Unauthorized"

    def has_permission(self, source: typing.Any, info: Info, **kwargs) -> bool | int:
        user = info.context.user
        if user:
            if isinstance(user, int) and not isinstance(user, bool):
                return user
            return True
        return False


class LoginRequiredExtension(FieldExtension):
    def resolve_async(self, next, root, info, **kwargs):
        is_authenticated = IsAuthenticated()
        if is_authenticated and not is_authenticated.has_permission(info=info, source=typing.Any):
            return Response(
                status=False,
                code=ResponseCode.FORBIDDEN,
                message='Unauthorized',
                data=None)
        else:
            is_auth = is_authenticated.has_permission(info=info, source=typing.Any)
            if isinstance(is_auth, int) and not isinstance(is_auth, bool):
                return Response(
                    status=False,
                    code=is_auth,
                    message='Unauthorized',
                    data=None)
            ip_address = info.context.get_client_ip
            if not ip_address:
                return Response(
                    status=False,
                    code=ResponseCode.BAD_REQUEST,
                    message="Unknown Request, Please refresh your page",
                    data=None
                )
            return next(root, info, **kwargs)


class UserAuthExtension(FieldExtension):
    def __init__(self, required_permissions):
        self.required_permissions = required_permissions

    def resolve_async(self, next, root, info, **kwargs):
        user = info.context.user
        ip_address = info.context.get_client_ip
        if not ip_address:
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message="Unknown Request, Please refresh your page",
                data=None
            )
        if user:
            if isinstance(user, int) and not isinstance(user, bool):
                return Response(
                    status=False,
                    code=user,
                    message='Unauthorized',
                    data=None)

            has_permission = any(perm in info.context.user.authorities for perm in self.required_permissions)
            if has_permission:
                return next(root, info, **kwargs)
            else:
                return Response(
                    status=False,
                    code=ResponseCode.UNAUTHORIZED,
                    message='Restricted Access',
                    data=None)
        return Response(
            status=False,
            code=ResponseCode.FORBIDDEN,
            message='Unauthorized',
            data=None)


class AuthContext(BaseContext):
    @cached_property
    def user(self) -> UserInfoModel | None | Response | int:
        if not self.request:
            return None
        authorization = self.request.headers.get("Authorization", None)
        if authorization:
            user_data = extraxt_user_data(authorization.split(" ")[1])
            if isinstance(user_data, int) and not isinstance(user_data, bool):
                return user_data
            return UserInfoModel(**user_data)
        return None

    @cached_property
    def get_client_ip(self):
        return self.request.headers.get("session")


Info = _Info[AuthContext, RootValueType]


async def get_auth_context() -> AuthContext:
    return AuthContext()


def _redis_url() -> str:
    if settings.DEBUG_MODE:
        return f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}"
    return f"redis://{settings.REDIS_USERNAME}:{settings.REDIS_PASSWORD}@{settings.REDIS_HOST}:{settings.REDIS_PORT}"


class RateLimiterExtension(FieldExtension):
    def __init__(self, times: int, seconds: int, endpoint: str = None, max_violations: int = 5):
        self.times = times
        self.period = timedelta(seconds=seconds)
        self.endpoint = endpoint
        self.max_violations = max_violations
        self.redis = redis.from_url(_redis_url())

    async def resolve_async(self, next_, root, info, **kwargs):
        user = info.context.user
        ip_address = info.context.get_client_ip
        if not ip_address:
            if self.endpoint:
                return LoginError(
                    code=ResponseCode.BAD_REQUEST,
                    status=False,
                    message="Unknown Request, Please refresh your page"
                )
            return Response(
                status=False,
                code=ResponseCode.BAD_REQUEST,
                message="Unknown Request, Please refresh your page",
                data=None
            )
        if user:
            user_id = user.get("guid")
        else:
            user_id = hashlib.md5(ip_address.encode('utf-8')).hexdigest()

        field_name = info.field_name
        rate_limit_key = f"rate_limit:{user_id}:{field_name}"
        violation_key = f"violations:{user_id}"

        is_blocked = await self.redis.get(violation_key)
        if is_blocked and int(is_blocked) >= self.max_violations:
            if self.endpoint:
                return LoginError(
                    code=ResponseCode.PERMANENTLY_BLOCKED,
                    status=False,
                    message="You have been permanently blocked due to repeated violations."
                )
            return Response(
                status=False,
                code=ResponseCode.PERMANENTLY_BLOCKED,
                message="You have been permanently blocked due to repeated violations.",
                data=None
            )

        current_time = int(self.period.total_seconds())
        async with self.redis.pipeline() as pipe:
            pipe.incr(rate_limit_key)
            pipe.expire(rate_limit_key, current_time)
            results = await pipe.execute()

        count = results[0]
        if count > self.times:
            async with self.redis.pipeline() as pipe:
                pipe.incr(violation_key)
                pipe.expire(violation_key, current_time * self.max_violations)
                violation_results = await pipe.execute()

            violation_count = violation_results[0]
            if violation_count >= self.max_violations:
                if self.endpoint:
                    return LoginError(
                        code=ResponseCode.PERMANENTLY_BLOCKED,
                        status=False,
                        message="You have been permanently blocked due to repeated violations."
                    )
                return Response(
                    status=False,
                    code=ResponseCode.PERMANENTLY_BLOCKED,
                    message="You have been permanently blocked due to repeated violations.",
                    data=None
                )

            ttl = await self.redis.ttl(rate_limit_key)
            wait_time = ttl if ttl > 0 else 0

            if self.endpoint:
                return LoginError(
                    code=ResponseCode.RATE_LIMIT_EXCEEDED,
                    status=False,
                    message=f"Rate limit exceeded. Please wait {wait_time} seconds before trying again. "
                            f"Further violations may result in permanent blocking."
                )
            return Response(
                status=False,
                code=ResponseCode.RATE_LIMIT_EXCEEDED,
                message=f"Rate limit exceeded. Please wait {wait_time} seconds before trying again. "
                        f"Further violations may result in permanent blocking.",
                data=None
            )

        return await next_(root, info, **kwargs)
