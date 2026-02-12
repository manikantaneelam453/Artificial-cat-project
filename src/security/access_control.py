"""
Access Control Module
Role-Based Access Control (RBAC)
"""

from enum import Enum
from typing import List, Dict, Set
from dataclasses import dataclass
from loguru import logger

class Permission(Enum):
    """System permissions"""
    # Cat interaction
    PET_CAT = "pet_cat"
    FEED_CAT = "feed_cat"
    PLAY_WITH_CAT = "play_with_cat"
    
    # System access
    VIEW_CAMERA = "view_camera"
    ACCESS_SETTINGS = "access_settings"
    MANAGE_USERS = "manage_users"
    
    # Administrative
    VIEW_LOGS = "view_logs"
    EXPORT_DATA = "export_data"
    SYSTEM_CONTROL = "system_control"

@dataclass
class Role:
    """Role definition with permissions"""
    name: str
    description: str
    permissions: Set[Permission]
    inherits_from: List[str] = None

class AccessControlSystem:
    """Role-Based Access Control System"""
    
    def __init__(self):
        self.roles = self.define_roles()
        self.user_roles = {}  # user_id -> role_name
        logger.info("Access Control System initialized")
    
    def define_roles(self) -> Dict[str, Role]:
        """Define system roles and permissions"""
        roles = {
            "guest": Role(
                name="guest",
                description="Limited access for guests",
                permissions={
                    Permission.PET_CAT,
                    Permission.VIEW_CAMERA
                }
            ),
            
            "user": Role(
                name="user",
                description="Regular user with full cat interaction",
                permissions={
                    Permission.PET_CAT,
                    Permission.FEED_CAT,
                    Permission.PLAY_WITH_CAT,
                    Permission.VIEW_CAMERA,
                    Permission.ACCESS_SETTINGS
                }
            ),
            
            "admin": Role(
                name="admin",
                description="Administrator with full access",
                permissions={
                    Permission.PET_CAT,
                    Permission.FEED_CAT,
                    Permission.PLAY_WITH_CAT,
                    Permission.VIEW_CAMERA,
                    Permission.ACCESS_SETTINGS,
                    Permission.MANAGE_USERS,
                    Permission.VIEW_LOGS,
                    Permission.EXPORT_DATA,
                    Permission.SYSTEM_CONTROL
                }
            ),
            
            "developer": Role(
                name="developer",
                description="Developer access for debugging",
                permissions={
                    Permission.PET_CAT,
                    Permission.FEED_CAT,
                    Permission.PLAY_WITH_CAT,
                    Permission.VIEW_CAMERA,
                    Permission.ACCESS_SETTINGS,
                    Permission.VIEW_LOGS,
                    Permission.EXPORT_DATA,
                    Permission.SYSTEM_CONTROL
                }
            )
        }
        
        return roles
    
    def assign_role(self, user_id: str, role_name: str) -> bool:
        """Assign role to user"""
        if role_name not in self.roles:
            logger.warning(f"Unknown role: {role_name}")
            return False
        
        self.user_roles[user_id] = role_name
        logger.info(f"Assigned role '{role_name}' to user {user_id}")
        return True
    
    def get_user_role(self, user_id: str) -> Optional[Role]:
        """Get user's role"""
        role_name = self.user_roles.get(user_id)
        if role_name:
            return self.roles.get(role_name)
        return None
    
    def check_permission(self, user_id: str, permission: Permission) -> bool:
        """Check if user has specific permission"""
        role = self.get_user_role(user_id)
        if not role:
            # Default to guest permissions
            role = self.roles["guest"]
        
        return permission in role.permissions
    
    def get_user_permissions(self, user_id: str) -> Set[Permission]:
        """Get all permissions for user"""
        role = self.get_user_role(user_id)
        if role:
            return role.permissions
        
        # Default to guest permissions
        return self.roles["guest"].permissions
    
    def create_custom_role(self, name: str, description: str, 
                          permissions: List[Permission], 
                          inherits_from: List[str] = None) -> bool:
        """Create custom role"""
        if name in self.roles:
            logger.warning(f"Role '{name}' already exists")
            return False
        
        # Combine permissions from inherited roles
        all_permissions = set(permissions)
        
        if inherits_from:
            for parent_role in inherits_from:
                if parent_role in self.roles:
                    all_permissions.update(self.roles[parent_role].permissions)
        
        # Create new role
        self.roles[name] = Role(
            name=name,
            description=description,
            permissions=all_permissions,
            inherits_from=inherits_from
        )
        
        logger.info(f"Created custom role '{name}' with {len(all_permissions)} permissions")
        return True
    
    def delete_role(self, role_name: str) -> bool:
        """Delete role"""
        if role_name in ["guest", "user", "admin"]:
            logger.warning(f"Cannot delete system role: {role_name}")
            return False
        
        if role_name in self.roles:
            del self.roles[role_name]
            
            # Update users with deleted role
            for user_id, assigned_role in list(self.user_roles.items()):
                if assigned_role == role_name:
                    self.user_roles[user_id] = "user"  # Default to user
            
            logger.info(f"Deleted role '{role_name}'")
            return True
        
        return False
    
    def export_permissions_matrix(self) -> Dict:
        """Export permissions matrix for all roles"""
        matrix = {}
        
        for role_name, role in self.roles.items():
            matrix[role_name] = {
                'description': role.description,
                'permissions': [p.value for p in role.permissions]
            }
        
        return matrix