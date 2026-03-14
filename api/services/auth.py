"""Authentication service with custom JWT implementation."""

from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
import jwt
import secrets
import hashlib
import bcrypt

from api.core.config import settings
from api.core.exceptions import AuthenticationException
from api.models.user import User
from api.models.api_key import APIKey
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select


def get_password_hash(password: str) -> str:
    """Hash a password using bcrypt."""
    # Generate salt and hash
    salt = bcrypt.gensalt(rounds=10)
    pwd_bytes = password.encode('utf-8')[:72]  # bcrypt limit
    hashed = bcrypt.hashpw(pwd_bytes, salt)
    return hashed.decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash."""
    try:
        pwd_bytes = plain_password.encode('utf-8')[:72]
        hashed_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(pwd_bytes, hashed_bytes)
    except Exception:
        return False


def create_access_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    # Add unique token ID (jti) for blacklist support
    jti = secrets.token_urlsafe(16)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "jti": jti,
        "type": "access",
    })
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    
    return encoded_jwt


def create_refresh_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT refresh token."""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    
    # Add unique token ID (jti) for blacklist support
    jti = secrets.token_urlsafe(16)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "jti": jti,
        "type": "refresh",
    })
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    
    return encoded_jwt


def decode_token(token: str, token_type: str = "access") -> Dict[str, Any]:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        
        # Verify token type
        if payload.get("type") != token_type:
            raise AuthenticationException(
                message=f"Invalid token type. Expected {token_type}",
                status_code=401,
            )
        
        # Check expiration
        exp = payload.get("exp")
        if exp is None or datetime.fromtimestamp(exp, tz=timezone.utc) < datetime.now(timezone.utc):
            raise AuthenticationException(
                message="Token has expired",
                status_code=401,
            )
        
        return payload
        
    except jwt.ExpiredSignatureError:
        raise AuthenticationException(
            message="Token has expired",
            status_code=401,
        )
    except jwt.InvalidTokenError as e:
        raise AuthenticationException(
            message=f"Invalid token: {str(e)}",
            status_code=401,
        )


async def get_current_user_from_token(
    token: str,
    db: AsyncSession,
) -> User:
    """Get current user from JWT token."""
    payload = decode_token(token, token_type="access")
    
    user_id = payload.get("sub")
    if user_id is None:
        raise AuthenticationException(
            message="Invalid token: missing user ID",
            status_code=401,
        )
    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if user is None:
        raise AuthenticationException(
            message="User not found",
            status_code=401,
        )
    
    if not user.is_active:
        raise AuthenticationException(
            message="User is inactive",
            status_code=401,
        )
    
    return user


def generate_api_key() -> tuple[str, str]:
    """Generate a new API key.
    
    Returns:
        Tuple of (raw_key, key_prefix)
    """
    raw_key = f"sk-{secrets.token_urlsafe(32)}"
    key_prefix = raw_key[:8]  # First 8 chars for identification
    return raw_key, key_prefix


def hash_api_key(api_key: str) -> str:
    """Hash an API key for storage."""
    return hashlib.sha256(api_key.encode()).hexdigest()


def verify_api_key(raw_key: str, hashed_key: str) -> bool:
    """Verify an API key against its hash."""
    return secrets.compare_digest(hash_api_key(raw_key), hashed_key)


async def get_api_key_from_db(
    db: AsyncSession,
    key_hash: str,
) -> Optional[APIKey]:
    """Get API key from database by hash."""
    result = await db.execute(select(APIKey).where(APIKey.key_hash == key_hash))
    return result.scalar_one_or_none()
