"""Password encryption utilities."""

import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import os


class PasswordEncryption:
    """Simple password encryption using Fernet."""
    
    def __init__(self):
        # In production, this should come from environment variables or secure key management
        self._key = self._get_or_create_key()
        self._cipher = Fernet(self._key)
    
    def _get_or_create_key(self) -> bytes:
        """Get encryption key from environment or generate one."""
        # Try to get from environment first
        key_str = os.getenv('ENCRYPTION_KEY')
        if key_str:
            return key_str.encode()
        
        # Generate a key from a password (this should be configurable in production)
        password = os.getenv('ENCRYPTION_PASSWORD', 'default-password-change-in-production').encode()
        salt = os.getenv('ENCRYPTION_SALT', 'default-salt-change-in-production').encode()
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password))
        return key
    
    def encrypt(self, plaintext: str) -> str:
        """Encrypt a plaintext string."""
        if not plaintext:
            return ""
        encrypted = self._cipher.encrypt(plaintext.encode())
        return base64.b64encode(encrypted).decode()
    
    def decrypt(self, encrypted_text: str) -> str:
        """Decrypt an encrypted string."""
        if not encrypted_text:
            return ""
        try:
            encrypted_bytes = base64.b64decode(encrypted_text.encode())
            decrypted = self._cipher.decrypt(encrypted_bytes)
            return decrypted.decode()
        except Exception:
            # Return empty string if decryption fails
            return ""


# Global instance
password_encryptor = PasswordEncryption()