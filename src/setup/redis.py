import json
from datetime import datetime
from typing import Set, Any, Dict, List

from redis.asyncio import Redis as RedisConnection, from_url

from src.setup.setting import settings

REDIS_HOST = settings.REDIS_HOST
REDIS_PORT = settings.REDIS_PORT
REDIS_PASSWORD = settings.REDIS_PASSWORD
REDIS_USERNAME = settings.REDIS_USERNAME


class RedisBackend:
    redis_connection: RedisConnection

    @staticmethod
    async def init(url: str) -> "RedisBackend":
        redis = RedisBackend()
        redis.redis_connection = from_url(url)
        return redis

    async def get(self, key: str):
        """Get Value from Key"""
        return await self.redis_connection.get(key)

    async def set(self, key: str, value, expire: int = 0, pexpire: int = 0, exists=None):
        """Set Key to Value"""
        return await self.redis_connection.set(key, value, ex=expire, px=pexpire, nx=exists)

    async def pttl(self, key: str) -> int:
        """Get PTTL from a Key"""
        return int(await self.redis_connection.pttl(key))

    async def ttl(self, key: str) -> int:
        """Get TTL from a Key"""
        return int(await self.redis_connection.ttl(key))

    async def pexpire(self, key: str, pexpire: int) -> bool:
        """Sets and PTTL for a Key"""
        return bool(await self.redis_connection.pexpire(key, pexpire))

    async def expire(self, key: str, expire: int) -> bool:
        """Sets and TTL for a Key"""
        return bool(await self.redis_connection.expire(key, expire))

    async def incr(self, key: str) -> int:
        """Increases an Int Key"""
        return int(await self.redis_connection.incr(key))

    async def decr(self, key: str) -> int:
        """Decreases an Int Key"""
        return int(await self.redis_connection.decr(key))

    async def delete(self, key: str):
        """Delete value of a Key"""
        return await self.redis_connection.delete(key)

    async def smembers(self, key: str) -> Set:
        """Gets Set Members"""
        return set(await self.redis_connection.smembers(key))

    async def sadd(self, key: str, value: Any) -> bool:
        """Adds a Member to a Dict"""
        return bool(await self.redis_connection.sadd(key, value))

    async def sadd_multiple(self, key: str, values: Set[str]) -> bool:
        """Adds multiple members to a Redis set."""
        try:
            if isinstance(values, set):
                values = list(values)
            await self.redis_connection.sadd(key, *values)
            return True
        except Exception as e:
            print(f"Error occurred: {e}")
            return False

    async def srem(self, key: str, member: Any) -> bool:
        """Removes a Member from a Set"""
        return bool(await self.redis_connection.srem(key, member))

    async def exists(self, key: str) -> bool:
        """Checks if a Key exists"""
        return bool(await self.redis_connection.exists(key))

    async def hget(self, key: str, field: str):
        """Fetches a value from a hash by key and field"""
        return await self.redis_connection.hget(key, field)

    async def hincrby(self, key: str, field: str, increment: int):
        """Increments the value of a field in a hash"""
        return await self.redis_connection.hincrby(key, field, increment)

    async def hset(self, key: str, field: str, value: str):
        """Sets a field in a hash"""
        return await self.redis_connection.hset(key, field, value)

    async def hgetall(self, key: str) -> dict:
        """Fetches all fields and values from a hash in Redis."""
        result = await self.redis_connection.hgetall(key)
        return {k.decode('utf-8'): v.decode('utf-8') for k, v in result.items()}

    async def set_hash_field(self, redis_key: str, field: str, value: str):
        """Set a field in a hash using pipelining"""
        async with self.redis_connection.pipeline() as pipe:
            await pipe.hset(redis_key, field, value)
            await pipe.execute()

    async def set_hash_field_with_expire(self, redis_key: str, field: str, value: str, expire_seconds: int = None):
        """Set a field in a hash with optional expiration using pipelining."""
        async with self.redis_connection.pipeline() as pipe:
            await pipe.hset(redis_key, field, value)
            if expire_seconds is not None:
                await pipe.expire(redis_key, expire_seconds)
            await pipe.execute()

    # --- User authority / permission cache (identity/HR domain) ---

    async def save_user_roles_and_permissions(self, user_guid: str, roles_permissions: dict) -> bool:
        redis_key = f"user:{user_guid}:authorities"
        try:
            async with self.redis_connection.pipeline() as pipe:
                for role_guid, permissions in roles_permissions.items():
                    permissions_json = json.dumps(permissions)
                    pipe.hset(redis_key, role_guid, permissions_json)
                await pipe.execute()
            return True
        except Exception as e:
            print(f"Error saving roles and permissions for user {user_guid} in Redis: {e}")
            return False

    async def remove_user_authority(
            self, user_guid: str, role_guid: str, permission_to_remove: str = None
    ) -> bool:
        """
        Remove a specific permission from a user's role, or remove the role entirely if no permission is specified.
        """
        redis_key = f"user:{user_guid}:authorities"

        try:
            roles_permissions = await self.redis_connection.hgetall(redis_key)
            roles_permissions = {
                role.decode('utf-8'): json.loads(permissions.decode('utf-8'))
                for role, permissions in roles_permissions.items()
            }

            if role_guid not in roles_permissions:
                print(f"Role {role_guid} does not exist in user's authorities.")
                return False

            if permission_to_remove is None:
                await self.redis_connection.hdel(redis_key, role_guid)
                return True

            permissions = roles_permissions[role_guid]

            if permission_to_remove in permissions:
                permissions.remove(permission_to_remove)

                if not permissions:
                    await self.redis_connection.hdel(redis_key, role_guid)
                    print(f"Role {role_guid} has no permissions left. Removed from user's authorities.")
                else:
                    updated_permissions_json = json.dumps(permissions)
                    await self.redis_connection.hset(redis_key, role_guid, updated_permissions_json)

                return True
            else:
                print(f"Permission {permission_to_remove} not found in role {role_guid}.")
                return False

        except Exception as e:
            print(f"Error in removing permission from role for user {user_guid}: {e}")
            return False

    async def get_all_user_authorities(self, user_guid: str) -> list:
        redis_key = f"user:{user_guid}:authorities"
        all_permissions = set()

        try:
            roles_permissions = await self.redis_connection.hgetall(redis_key)
            for role_guid, permissions_json in roles_permissions.items():
                permissions = json.loads(permissions_json.decode('utf-8'))
                all_permissions.update(permissions)
            return list(all_permissions)
        except Exception as e:
            print(f"Error fetching all permissions for user {user_guid}: {e}")
            return []

    async def get_user_authorities_and_permissions(self, user_guid: str) -> Dict[str, List[str]]:
        redis_key = f"user:{user_guid}:authorities"
        try:
            roles_permissions = await self.redis_connection.hgetall(redis_key)
            authorities_with_permissions = {}
            for role_guid, permissions_json in roles_permissions.items():
                role_guid_str = role_guid.decode('utf-8')
                permissions = json.loads(permissions_json.decode('utf-8'))
                authorities_with_permissions[role_guid_str] = permissions
            return authorities_with_permissions
        except Exception as e:
            print(f"Error fetching user authorities and permissions: {e}")
            return {}


class RedisDependency:
    """FastAPI Dependency for Redis Connections"""

    redis = None

    async def __call__(self):
        if self.redis is None:
            await self.init()
        return self.redis

    async def init(self):
        """Initialises the Redis Dependency"""
        if settings.DEBUG_MODE:
            self.redis = await RedisBackend.init(f"redis://{REDIS_HOST}:{REDIS_PORT}")
        else:
            self.redis = await RedisBackend.init(f"redis://{REDIS_USERNAME}:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}")


redis_dependency: RedisDependency = RedisDependency()


async def get_redis() -> RedisBackend:
    """Returns a NEW Redis connection"""
    if settings.DEBUG_MODE:
        return await RedisBackend.init(f"redis://{REDIS_HOST}:{REDIS_PORT}")
    return await RedisBackend.init(f"redis://{REDIS_USERNAME}:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}")


async def create_redis_data(redis_key, data) -> bool:
    redis = await get_redis()
    try:
        await redis.sadd_multiple(redis_key, data)
        return True
    except Exception as e:
        print(f"Error occurred: {e}")
        return False


async def save_data_to_redis(prefix: str, data: dict) -> bool:
    """
    Save or update data in Redis using a unique `guid` key.
    """
    if "guid" not in data:
        print("Error: 'guid' key is required in the data.")
        return False

    redis = await get_redis()
    try:
        redis_key = f"{prefix}:{data['guid']}"
        exists = await redis.exists(redis_key)

        if exists:
            existing_data = await redis.hgetall(redis_key)
            updated_data = {**existing_data, **data}
        else:
            updated_data = data

        async with redis.redis_connection.pipeline() as pipe:
            for field, value in updated_data.items():
                pipe.hset(redis_key, field, value)
            await pipe.execute()

        return True
    except Exception as e:
        print(f"Error occurred while saving or updating data: {e}")
        return False


async def get_redis_data(redis_prefix: str, guid: str = None) -> Dict[str, Any] | List[Dict[str, Any]]:
    """
    Fetch data from Redis based on the prefix and optionally a specific GUID.
    """
    redis = await get_redis()
    try:
        if guid:
            redis_key = f"{redis_prefix}:{guid}"
            data = await redis.hgetall(redis_key)
            return data if data else {}
        else:
            all_data = []
            redis_set_key = f"{redis_prefix}:keys"
            guids = await redis.smembers(redis_set_key)

            for guid in guids:
                redis_key = f"{redis_prefix}:{guid}"
                data = await redis.hgetall(redis_key)
                if data:
                    all_data.append(data)

            return all_data
    except Exception as e:
        print(f"Error fetching data for prefix {redis_prefix}: {e}")
        return {} if guid else []


# Async function to store the token in Redis with expiration (5 minutes)
async def store_reset_token(user_guid, token, expire: int = None):
    """Store the password reset token in Redis with a 5-minute expiration."""
    redis = await get_redis()

    token_key = f"password_reset:{user_guid}"
    check_token = await get_redis_data("password_reset", user_guid)
    if not check_token:
        await redis.set_hash_field_with_expire(token_key, 'token', token, 300 if expire is None else expire)
        return True
    return False


# --- Sequential number generators (hospital-ops domain) ---

async def generate_serial_number(key: str) -> str:
    valid_keys = ["store_distribution", "order", "invoice", "receipt", "receipt-recon", "adjustment"]
    if key not in valid_keys:
        raise ValueError("Invalid number generation key.")

    redis = await get_redis()

    today = datetime.now().strftime('%d%m%y')
    prefix_map = {
        "store_distribution": "SR",
        "order": "ORD",
        "invoice": "INV",
        "receipt": "REC",
        "receipt-recon": "RRN",
        "adjustment": "ADJ",
    }
    prefix = prefix_map[key]
    redis_key = f"serial-numbers:{prefix}"

    try:
        async with redis.redis_connection.pipeline() as pipe:
            current_value = await redis.hget(redis_key, today)
            if current_value is None:
                await pipe.hset(redis_key, today, 1)
                await pipe.expire(redis_key, 86400)
                current_value = 1
            else:
                current_value = int(current_value)

            new_value = current_value + 1
            await pipe.hset(redis_key, today, new_value)
            await pipe.execute()

        formatted_number = f"{prefix}{today}{current_value:04d}"
        return formatted_number

    except Exception as e:
        print(f"Error occurred: {e}")
        return None


async def generate_card_number() -> str:
    redis = await get_redis()
    redis_key = "serial-numbers:CDN"
    try:
        async with redis.redis_connection.pipeline() as pipe:
            current_value = await redis.hget(redis_key, "CARD")
            if current_value is None:
                await pipe.hset(redis_key, "CARD", 1)
                current_value = 1
            else:
                current_value = int(current_value)

            new_value = current_value + 1
            await pipe.hset(redis_key, "CARD", new_value)
            await pipe.execute()

        number_str = f"{current_value:06d}"
        formatted_number = f"{number_str[:2]}-{number_str[2:4]}-{number_str[4:]}"
        return formatted_number

    except Exception as e:
        print(f"Error occurred: {e}")
        return None
