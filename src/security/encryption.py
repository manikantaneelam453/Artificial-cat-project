"""
Encryption Module for securing sensitive data
"""

import hashlib
import hmac
import base64
import json
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from loguru import logger

class EncryptionManager:
    """Manage encryption and decryption of sensitive data"""
    
    def __init__(self, master_key_path="assets/security/master.key"):
        self.master_key_path = master_key_path
        self.master_key = self.load_or_generate_master_key()
        self.fernet = Fernet(self.master_key)
        
        logger.info("Encryption Manager initialized")
    
    def load_or_generate_master_key(self):
        """Load existing master key or generate new one"""
        try:
            with open(self.master_key_path, 'rb') as f:
                master_key = f.read()
            
            logger.info("Loaded existing master key")
            return master_key
        
        except FileNotFoundError:
            # Generate new master key
            master_key = Fernet.generate_key()
            
            # Save to file
            with open(self.master_key_path, 'wb') as f:
                f.write(master_key)
            
            # Set restrictive permissions (Unix-like systems)
            import os
            os.chmod(self.master_key_path, 0o600)
            
            logger.info("Generated new master key")
            return master_key
    
    def encrypt_data(self, data: str) -> str:
        """Encrypt string data"""
        encrypted = self.fernet.encrypt(data.encode())
        return base64.urlsafe_b64encode(encrypted).decode()
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """Decrypt string data"""
        encrypted = base64.urlsafe_b64decode(encrypted_data.encode())
        decrypted = self.fernet.decrypt(encrypted)
        return decrypted.decode()
    
    def encrypt_file(self, input_path: str, output_path: str = None):
        """Encrypt file"""
        if output_path is None:
            output_path = input_path + '.enc'
        
        with open(input_path, 'rb') as f:
            data = f.read()
        
        encrypted = self.fernet.encrypt(data)
        
        with open(output_path, 'wb') as f:
            f.write(encrypted)
        
        logger.debug(f"Encrypted file: {input_path} -> {output_path}")
    
    def decrypt_file(self, input_path: str, output_path: str = None):
        """Decrypt file"""
        if output_path is None:
            output_path = input_path.replace('.enc', '')
        
        with open(input_path, 'rb') as f:
            encrypted = f.read()
        
        decrypted = self.fernet.decrypt(encrypted)
        
        with open(output_path, 'wb') as f:
            f.write(decrypted)
        
        logger.debug(f"Decrypted file: {input_path} -> {output_path}")
    
    def hash_password(self, password: str, salt: bytes = None) -> dict:
        """Hash password with salt"""
        if salt is None:
            salt = os.urandom(32)
        
        # Use PBKDF2 for key derivation
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        
        return {
            'hash': key.decode(),
            'salt': base64.urlsafe_b64encode(salt).decode()
        }
    
    def verify_password(self, password: str, stored_hash: str, stored_salt: str) -> bool:
        """Verify password against stored hash"""
        salt = base64.urlsafe_b64decode(stored_salt.encode())
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        
        try:
            new_hash = base64.urlsafe_b64encode(kdf.derive(password.encode())).decode()
            return hmac.compare_digest(new_hash, stored_hash)
        except:
            return False
    
    def generate_api_key(self, user_id: str) -> str:
        """Generate API key for user"""
        import secrets
        api_key = secrets.token_urlsafe(32)
        
        # Hash the API key for storage
        hashed_key = hashlib.sha256(api_key.encode()).hexdigest()
        
        # Store hashed key (in real implementation, store in database)
        api_keys_file = "assets/security/api_keys.json"
        try:
            with open(api_keys_file, 'r') as f:
                api_keys = json.load(f)
        except:
            api_keys = {}
        
        api_keys[user_id] = hashed_key
        
        with open(api_keys_file, 'w') as f:
            json.dump(api_keys, f, indent=2)
        
        # Return the plain API key to user
        return api_key
    
    def verify_api_key(self, api_key: str, user_id: str) -> bool:
        """Verify API key"""
        hashed_input = hashlib.sha256(api_key.encode()).hexdigest()
        
        api_keys_file = "assets/security/api_keys.json"
        try:
            with open(api_keys_file, 'r') as f:
                api_keys = json.load(f)
            
            stored_hash = api_keys.get(user_id)
            return stored_hash and hmac.compare_digest(hashed_input, stored_hash)
        
        except:
            return False