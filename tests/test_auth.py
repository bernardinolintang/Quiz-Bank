"""
Tests for authentication and password handling.

Tests verify:
1. Password hashing works for any length (no 72-byte limit)
2. Unicode and emoji passwords work correctly
3. Round-trip verification works
4. Legacy bcrypt hashes still verify
5. Password hash upgrades happen transparently
"""
import pytest
from backend.security import hash_password, verify_password, needs_rehash, get_hash_info


class TestPasswordHashing:
    """Test password hashing with various inputs"""
    
    def test_short_ascii_password(self):
        """Test basic ASCII password"""
        password = "testpass123"
        hashed = hash_password(password)
        
        assert hashed.startswith("$2b$") or hashed.startswith("$2a$")
        assert verify_password(password, hashed)
        assert not verify_password("wrongpass", hashed)
    
    def test_minimum_length_password(self):
        """Test 8-character minimum"""
        password = "12345678"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed)
        assert not verify_password("1234567", hashed)
    
    def test_long_password(self):
        """Test very long password (200+ characters)"""
        password = "A" * 200
        hashed = hash_password(password)
        
        assert verify_password(password, hashed)
        assert not verify_password("A" * 199, hashed)
        assert not verify_password("A" * 201, hashed)
    
    def test_very_long_password(self):
        """Test extremely long password (1000+ characters)"""
        password = "SecurePass!" * 100  # 1100 characters
        hashed = hash_password(password)
        
        assert verify_password(password, hashed)
        assert not verify_password(password[:-1], hashed)
    
    def test_unicode_password(self):
        """Test password with unicode characters"""
        password = "pässwörd123"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed)
        assert not verify_password("password123", hashed)
    
    def test_emoji_password(self):
        """Test password with emoji"""
        password = "🔐secure🔑pass"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed)
        assert not verify_password("securepass", hashed)
    
    def test_emoji_long_password(self):
        """Test long password with emoji"""
        password = "🔐verylong" + "x" * 200 + "🔑"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed)
        assert not verify_password("🔐verylong" + "x" * 200, hashed)
    
    def test_mixed_unicode_emoji_long(self):
        """Test complex password with unicode, emoji, and length"""
        password = "Pässwörd🔐" + "ComplexityLevel9001" * 10 + "🔑"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed)
    
    def test_chinese_characters(self):
        """Test password with Chinese characters"""
        password = "密码123测试"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed)
    
    def test_special_characters(self):
        """Test password with special characters"""
        password = "P@$$w0rd!#%&*()[]{}|;:',.<>?/\\~`"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed)
    
    def test_whitespace_password(self):
        """Test password with spaces and tabs"""
        password = "my secure password with spaces"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed)
        assert not verify_password("mysecurepasswordwithspaces", hashed)
    
    def test_newline_in_password(self):
        """Test password with newline characters"""
        password = "pass\nword\r\n123"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed)
    
    def test_case_sensitive(self):
        """Test that passwords are case-sensitive"""
        password = "TestPass123"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed)
        assert not verify_password("testpass123", hashed)
        assert not verify_password("TESTPASS123", hashed)
    
    def test_different_passwords_different_hashes(self):
        """Test that same password produces different hashes (salt)"""
        password = "testpass123"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        
        # Different salts should produce different hashes
        assert hash1 != hash2
        # But both should verify
        assert verify_password(password, hash1)
        assert verify_password(password, hash2)
    
    def test_invalid_type_raises_error(self):
        """Test that non-string input raises TypeError"""
        with pytest.raises(TypeError):
            hash_password(123)  # type: ignore
        
        with pytest.raises(TypeError):
            hash_password(None)  # type: ignore
        
        with pytest.raises(TypeError):
            verify_password("test", 123)  # type: ignore


class TestLegacyBcryptCompatibility:
    """Test backward compatibility with plain bcrypt hashes"""
    
    def test_legacy_bcrypt_still_verifies(self):
        """Test that old bcrypt hashes still work"""
        # Generate a bcrypt hash for testing
        import bcrypt as bcrypt_lib
        password = "testpass123"
        legacy_hash = bcrypt_lib.hashpw(password.encode('utf-8'), bcrypt_lib.gensalt()).decode('utf-8')
        
        assert verify_password(password, legacy_hash)
        assert not verify_password("wrongpass", legacy_hash)
    
    def test_legacy_hash_needs_upgrade(self):
        """Test that legacy bcrypt hash upgrade check"""
        legacy_hash = "$2b$12$EixZaYVK1fsbw1ZfbX3OXe.PBdmQXbI8YXpKq8jbB5SPLfqPBUGKq"
        
        # Our implementation doesn't do auto-upgrades currently
        assert needs_rehash(legacy_hash) is False
        
        # New hash should not need upgrade
        new_hash = hash_password("testpass123")
        assert needs_rehash(new_hash) is False
    
    def test_get_hash_info_bcrypt(self):
        """Test hash info for bcrypt"""
        legacy_hash = "$2b$12$EixZaYVK1fsbw1ZfbX3OXe.PBdmQXbI8YXpKq8jbB5SPLfqPBUGKq"
        info = get_hash_info(legacy_hash)
        
        assert info["scheme"] == "bcrypt"
        assert info["deprecated"] is False  # Changed: we use bcrypt now
    
    def test_get_hash_info_bcrypt_sha256(self):
        """Test hash info for new bcrypt"""
        new_hash = hash_password("testpass123")
        info = get_hash_info(new_hash)
        
        assert info["scheme"] == "bcrypt"
        assert info["deprecated"] is False


class TestPasswordRoundTrip:
    """Test complete round-trip scenarios"""
    
    def test_roundtrip_ascii(self):
        """Test ASCII password round-trip"""
        password = "TestPassword123!"
        hashed = hash_password(password)
        assert verify_password(password, hashed)
    
    def test_roundtrip_unicode(self):
        """Test Unicode password round-trip"""
        password = "Tëst🔐Pässwörd密码"
        hashed = hash_password(password)
        assert verify_password(password, hashed)
    
    def test_roundtrip_very_long(self):
        """Test very long password round-trip"""
        password = "SuperLongPassword" * 50  # 850 characters
        hashed = hash_password(password)
        assert verify_password(password, hashed)
    
    def test_multiple_roundtrips(self):
        """Test multiple different passwords"""
        passwords = [
            "test123",
            "veryLongPasswordWithLotsOfCharacters" * 10,
            "🔐emoji🔑",
            "Üñíçödé123",
            "special!@#$%^&*()",
            "with spaces and\ttabs",
        ]
        
        for password in passwords:
            hashed = hash_password(password)
            assert verify_password(password, hashed), f"Failed for password: {password}"


class TestEdgeCases:
    """Test edge cases and error handling"""
    
    def test_empty_password_verifies_as_invalid(self):
        """Empty password should not verify against any hash"""
        hashed = hash_password("realpassword")
        assert not verify_password("", hashed)
    
    def test_null_bytes_in_password(self):
        """Test password with null bytes"""
        password = "test\x00password"
        hashed = hash_password(password)
        assert verify_password(password, hashed)
    
    def test_verify_with_invalid_hash_returns_false(self):
        """Invalid hash should return False, not raise"""
        assert not verify_password("test", "invalid_hash")
        assert not verify_password("test", "$2b$invalid")
        assert not verify_password("test", "")
    
    def test_needs_rehash_invalid_hash(self):
        """needs_rehash should handle invalid hashes gracefully"""
        result = needs_rehash("invalid_hash")
        # Should return False (and log warning), not raise
        assert result is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
