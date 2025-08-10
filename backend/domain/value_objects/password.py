import hashlib
import secrets
from typing import Optional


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
        combined = plain_password + secret_word + self._salt
        hashed = hashlib.sha512(combined.encode()).hexdigest()
        return hashed == self._hashed_password
    
    @classmethod
    def create_from_plain(cls, plain_password: str, secret_word: str) -> 'Password':
        """Create a Password object from a plain password."""
        salt = secrets.token_hex(32)  # 64 character hex string
        combined = plain_password + secret_word + salt
        hashed_password = hashlib.sha512(combined.encode()).hexdigest()
        return cls(hashed_password, salt)
    
    @classmethod
    def create_from_hash(cls, hashed_password: str, salt: str) -> 'Password':
        """Create a Password object from existing hash and salt."""
        return cls(hashed_password, salt)
    
    def __eq__(self, other):
        if not isinstance(other, Password):
            return False
        return self._hashed_password == other._hashed_password and self._salt == other._salt
    
    def __str__(self):
        return f"Password(hash={self._hashed_password[:10]}..., salt={self._salt[:10]}...)"