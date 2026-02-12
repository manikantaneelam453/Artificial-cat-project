"""
User Management System
Manage user profiles, permissions, and access control
"""

import json
import hashlib
import secrets
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum
from loguru import logger

class UserRole(Enum):
    """User roles for access control"""
    GUEST = "guest"        # Limited access
    USER = "user"         # Regular user
    ADMIN = "admin"       # Full access
    DEVELOPER = "dev"     # Technical access

@dataclass
class UserProfile:
    """User profile data class"""
    user_id: str
    username: str
    email: str
    role: UserRole
    created_at: str
    last_login: Optional[str]
    preferences: Dict
    face_encoding_count: int = 0
    is_active: bool = True
    failed_login_attempts: int = 0
    
    def to_dict(self):
        """Convert to dictionary"""
        data = asdict(self)
        data['role'] = self.role.value
        return data
    
    @classmethod
    def from_dict(cls, data):
        """Create from dictionary"""
        data['role'] = UserRole(data['role'])
        return cls(**data)

class UserManagementSystem:
    """Complete user management system"""
    
    def __init__(self, config):
        self.config = config
        self.users_file = Path("assets/data/users.json")
        self.users_file.parent.mkdir(exist_ok=True, parents=True)
        
        # Load users
        self.users = self.load_users()
        
        # Current session
        self.current_session = None
        self.sessions = {}
        
        # Security
        self.password_hashes = {}
        self.api_keys = {}
        
        logger.info("User Management System initialized")
    
    def load_users(self) -> Dict[str, UserProfile]:
        """Load users from file"""
        if self.users_file.exists():
            try:
                with open(self.users_file, 'r') as f:
                    data = json.load(f)
                
                users = {}
                for user_id, user_data in data.items():
                    users[user_id] = UserProfile.from_dict(user_data)
                
                logger.info(f"Loaded {len(users)} users from database")
                return users
            
            except Exception as e:
                logger.error(f"Error loading users: {e}")
        
        return {}
    
    def save_users(self):
        """Save users to file"""
        try:
            data = {user_id: user.to_dict() for user_id, user in self.users.items()}
            
            with open(self.users_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            # Create backup
            backup_file = Path(f"assets/data/users_backup_{int(datetime.now().timestamp())}.json")
            with open(backup_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.debug(f"Saved {len(self.users)} users to database")
            
        except Exception as e:
            logger.error(f"Error saving users: {e}")
    
    def create_user(self, username: str, email: str, role: UserRole = UserRole.USER) -> Optional[str]:
        """Create a new user"""
        # Generate unique user ID
        user_id = self.generate_user_id(username, email)
        
        if user_id in self.users:
            logger.warning(f"User {username} already exists")
            return None
        
        # Create user profile
        user_profile = UserProfile(
            user_id=user_id,
            username=username,
            email=email,
            role=role,
            created_at=datetime.now().isoformat(),
            last_login=None,
            preferences={
                'theme': 'default',
                'language': 'en',
                'notifications': True,
                'auto_login': False
            }
        )
        
        # Add to database
        self.users[user_id] = user_profile
        self.save_users()
        
        logger.info(f"Created new user: {username} ({role.value})")
        return user_id
    
    def generate_user_id(self, username: str, email: str) -> str:
        """Generate unique user ID"""
        # Combine username and email hash
        combined = f"{username}:{email}:{datetime.now().timestamp()}"
        return hashlib.sha256(combined.encode()).hexdigest()[:16]
    
    def get_user(self, user_id: str) -> Optional[UserProfile]:
        """Get user by ID"""
        return self.users.get(user_id)
    
    def get_user_by_username(self, username: str) -> Optional[UserProfile]:
        """Get user by username"""
        for user in self.users.values():
            if user.username == username:
                return user
        return None
    
    def update_user(self, user_id: str, updates: Dict) -> bool:
        """Update user profile"""
        if user_id not in self.users:
            logger.warning(f"User {user_id} not found")
            return False
        
        user = self.users[user_id]
        
        # Update allowed fields
        allowed_fields = ['email', 'preferences', 'is_active']
        for field, value in updates.items():
            if field in allowed_fields and hasattr(user, field):
                setattr(user, field, value)
        
        self.save_users()
        logger.info(f"Updated user {user.username}")
        return True
    
    def delete_user(self, user_id: str) -> bool:
        """Delete user from system"""
        if user_id not in self.users:
            logger.warning(f"User {user_id} not found")
            return False
        
        username = self.users[user_id].username
        del self.users[user_id]
        self.save_users()
        
        logger.info(f"Deleted user: {username}")
        return True
    
    def authenticate_user(self, user_id: str, method: str = "face") -> bool:
        """Authenticate user"""
        if user_id not in self.users:
            return False
        
        user = self.users[user_id]
        
        # Check if user is active
        if not user.is_active:
            logger.warning(f"User {user.username} is inactive")
            return False
        
        # Check failed attempts
        if user.failed_login_attempts >= 5:
            logger.warning(f"User {user.username} has too many failed attempts")
            # Optionally lock account temporarily
            return False
        
        # Update last login
        user.last_login = datetime.now().isoformat()
        user.failed_login_attempts = 0
        self.save_users()
        
        # Create session
        self.create_session(user_id)
        
        logger.info(f"User {user.username} authenticated via {method}")
        return True
    
    def create_session(self, user_id: str) -> str:
        """Create user session"""
        session_id = secrets.token_urlsafe(32)
        
        session = {
            'session_id': session_id,
            'user_id': user_id,
            'created_at': datetime.now().isoformat(),
            'expires_at': (datetime.now() + timedelta(hours=24)).isoformat(),
            'ip_address': self.get_client_ip(),
            'user_agent': self.get_user_agent()
        }
        
        self.sessions[session_id] = session
        self.current_session = session
        
        logger.debug(f"Created session {session_id} for user {user_id}")
        return session_id
    
    def validate_session(self, session_id: str) -> bool:
        """Validate user session"""
        if session_id not in self.sessions:
            return False
        
        session = self.sessions[session_id]
        
        # Check expiration
        expires_at = datetime.fromisoformat(session['expires_at'])
        if datetime.now() > expires_at:
            # Session expired
            del self.sessions[session_id]
            return False
        
        # Update session expiration (sliding window)
        session['expires_at'] = (datetime.now() + timedelta(hours=1)).isoformat()
        
        # Set as current session
        self.current_session = session
        
        return True
    
    def get_current_user(self) -> Optional[UserProfile]:
        """Get current logged-in user"""
        if self.current_session:
            return self.get_user(self.current_session['user_id'])
        return None
    
    def logout(self, session_id: str = None):
        """Logout user"""
        if session_id:
            if session_id in self.sessions:
                del self.sessions[session_id]
                logger.debug(f"Logged out session {session_id}")
        
        elif self.current_session:
            session_id = self.current_session['session_id']
            if session_id in self.sessions:
                del self.sessions[session_id]
            
            logger.info("User logged out")
        
        self.current_session = None
    
    def set_user_preference(self, user_id: str, key: str, value) -> bool:
        """Set user preference"""
        if user_id not in self.users:
            return False
        
        user = self.users[user_id]
        user.preferences[key] = value
        self.save_users()
        
        logger.debug(f"Set preference {key}={value} for user {user.username}")
        return True
    
    def get_user_preference(self, user_id: str, key: str, default=None):
        """Get user preference"""
        if user_id not in self.users:
            return default
        
        user = self.users[user_id]
        return user.preferences.get(key, default)
    
    def increment_face_encoding_count(self, user_id: str):
        """Increment face encoding count for user"""
        if user_id in self.users:
            self.users[user_id].face_encoding_count += 1
            self.save_users()
    
    def record_failed_login(self, user_id: str):
        """Record failed login attempt"""
        if user_id in self.users:
            self.users[user_id].failed_login_attempts += 1
            self.save_users()
            
            logger.warning(f"Failed login attempt for user {self.users[user_id].username}")
    
    def get_client_ip(self) -> str:
        """Get client IP address"""
        try:
            import socket
            hostname = socket.gethostname()
            return socket.gethostbyname(hostname)
        except:
            return "unknown"
    
    def get_user_agent(self) -> str:
        """Get user agent string"""
        # In a web app, this would come from request headers
        # For desktop app, return app identifier
        return "ArtificialCat/1.0.0"
    
    def get_statistics(self) -> Dict:
        """Get user management statistics"""
        total_users = len(self.users)
        active_users = sum(1 for user in self.users.values() if user.is_active)
        admin_users = sum(1 for user in self.users.values() if user.role == UserRole.ADMIN)
        
        return {
            'total_users': total_users,
            'active_users': active_users,
            'admin_users': admin_users,
            'active_sessions': len(self.sessions),
            'current_user': self.current_session['user_id'] if self.current_session else None
        }