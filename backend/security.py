"""
Security utilities for password hashing and verification.

Uses bcrypt library directly (pyca/bcrypt) to handle passwords safely.
Bcrypt has a 72-byte limit, but we handle this transparently by hashing
long passwords with SHA256 first (similar to bcrypt_sha256 scheme).
"""
import logging
import hashlib
import bcrypt

logger = logging.getLogger(__name__)


def hash_password(plain: str) -> str:
    """
    Hash a password using bcrypt with SHA256 pre-hashing for long passwords.
    
    Args:
        plain: The plaintext password (unicode string)
        
    Returns:
        The hashed password as a string
        
    Note:
        - Accepts passwords of ANY length
        - Long passwords (>72 bytes) are SHA256-hashed first
        - Uses bcrypt for strong, slow hashing
    """
    if not isinstance(plain, str):
        raise TypeError(f"Password must be str, got {type(plain)}")
    
    # Debug logging to verify input
    logger.debug(
        "Hashing password (len chars=%s, len bytes=%s)",
        len(plain),
        len(plain.encode('utf-8'))
    )
    
    # For passwords >72 bytes, hash with SHA256 first to avoid bcrypt limit
    password_bytes = plain.encode('utf-8')
    if len(password_bytes) > 72:
        # Pre-hash with SHA256 for long passwords
        password_bytes = hashlib.sha256(password_bytes).digest()
    
    # Generate salt and hash
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    
    # Return as string for database storage
    return hashed.decode('utf-8')


def verify_password(plain: str, hashed: str) -> bool:
    """
    Verify a plaintext password against a stored hash.
    
    Args:
        plain: The plaintext password to verify
        hashed: The stored password hash
        
    Returns:
        True if password matches, False otherwise
        
    Note:
        - Handles both regular and SHA256-prehashed passwords automatically
        - bcrypt.checkpw handles the comparison securely
    """
    if not isinstance(plain, str):
        raise TypeError(f"Password must be str, got {type(plain)}")
    if not isinstance(hashed, str):
        raise TypeError(f"Hash must be str, got {type(hashed)}")
    
    try:
        # Prepare password same way as hashing
        password_bytes = plain.encode('utf-8')
        if len(password_bytes) > 72:
            password_bytes = hashlib.sha256(password_bytes).digest()
        
        hash_bytes = hashed.encode('utf-8')
        return bcrypt.checkpw(password_bytes, hash_bytes)
    except Exception as e:
        logger.error("Password verification failed: %s", e, exc_info=True)
        return False


def needs_rehash(hashed: str) -> bool:
    """
    Check if a stored hash should be upgraded.
    
    Args:
        hashed: The stored password hash
        
    Returns:
        False - our hashing is current (for now, no upgrades needed)
        
    Note:
        This could be enhanced to check bcrypt rounds and upgrade if too low
    """
    # For now, we don't auto-upgrade hashes
    # Could add logic to check rounds: bcrypt.gensalt(rounds=12) vs rounds=10
    return False


def get_hash_info(hashed: str) -> dict:
    """
    Get information about a password hash (for debugging).
    
    Args:
        hashed: The password hash
        
    Returns:
        Dict with scheme, deprecated status
    """
    try:
        if hashed.startswith("$2b$") or hashed.startswith("$2a$") or hashed.startswith("$2y$"):
            return {
                "scheme": "bcrypt",
                "deprecated": False,
            }
        else:
            return {
                "scheme": "unknown",
                "deprecated": None,
            }
    except Exception as e:
        logger.warning("Could not analyze hash: %s", e)
        return {"scheme": "error", "deprecated": None}
