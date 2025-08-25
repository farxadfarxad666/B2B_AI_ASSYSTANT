import hashlib
import secrets
from typing import Optional
import structlog

logger = structlog.get_logger()


class Password:
    """Password value object with SHA-512 hashing and salt."""
    
    def __init__(self, hashed_password: str, salt: str):
        self._hashed_password = hashed_password
        self._salt = salt
    
    @property
    def hashed_password(self) -> str:
        return self._hashed_password
    
    @property
    def salt(self) -> str:
        return self._salt
    
    def verify(self, plain_password: str, secret_word: str) -> bool:
        """Verify a plain password against the stored hash."""
        if "$" in self._hashed_password:
            # New format: hash$salt
            hashed_password, salt = self._hashed_password.split("$", 1)
            combined = plain_password + secret_word + salt
            hashed = hashlib.sha512(combined.encode()).hexdigest()
            result = hashed == hashed_password
            logger.info("Password verification (new format)", 
                       stored_hash_prefix=self._hashed_password[:20],
                       has_salt=True,
                       salt_prefix=salt[:10],
                       computed_hash_prefix=hashed[:20],
                       expected_hash_prefix=hashed_password[:20],
                       result=result)
            return result
        else:
            # Legacy format: just hash, no salt
            combined = plain_password + secret_word + self._salt
            hashed = hashlib.sha512(combined.encode()).hexdigest()
            result = hashed == self._hashed_password
            logger.info("Password verification (legacy format)", 
                       stored_hash_prefix=self._hashed_password[:20],
                       has_salt=False,
                       result=result)
            return result
    
    @classmethod
    def create_from_plain(cls, plain_password: str, secret_word: str) -> 'Password':
        """Create a Password object from a plain password."""
        salt = secrets.token_hex(32)  # 64 character hex string
        combined = plain_password + secret_word + salt
        hashed_password = hashlib.sha512(combined.encode()).hexdigest()
        # Store as hash$salt format
        stored_hash = f"{hashed_password}${salt}"
        return cls(stored_hash, salt)
    
    @classmethod
    def create_from_hash(cls, stored_hash: str, _salt: str = "") -> 'Password':
        """Create a Password object from stored hash (can include salt)."""
        if "$" in stored_hash:
            # New format: hash$salt
            hashed_password, salt = stored_hash.split("$", 1)
            return cls(stored_hash, salt)
        else:
            # Legacy format: just hash, use empty salt
            return cls(stored_hash, "")
    
    def __eq__(self, other):
        if not isinstance(other, Password):
            return False
        return self._hashed_password == other._hashed_password and self._salt == other._salt
    
    def __str__(self):
        return f"Password(hash={self._hashed_password[:10]}..., salt={self._salt[:10]}...)"