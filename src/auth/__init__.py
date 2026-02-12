"""
Complete Authentication System for Artificial Cat
Integrates face recognition, liveness detection, and user management
"""

import cv2
import time
from typing import Dict, Optional, Tuple
from loguru import logger

from .face_recognition import FaceRecognitionSystem
from .liveness_detection import LivenessDetector
from .user_management import UserManagementSystem, UserRole
from .authentication_ui import AuthenticationUI

class AuthenticationSystem:
    """Complete authentication system for Artificial Cat"""
    
    def __init__(self, config):
        self.config = config
        
        # Initialize subsystems
        self.face_recognition = FaceRecognitionSystem(config)
        self.liveness_detector = LivenessDetector()
        self.user_manager = UserManagementSystem(config)
        self.auth_ui = AuthenticationUI(config)
        
        # Authentication state
        self.is_authenticated = False
        self.auth_mode = "face"  # face, pin, password, multi_factor
        self.require_liveness = config.get('auth.require_liveness', True)
        self.min_confidence = config.get('auth.min_confidence', 0.7)
        
        # Session management
        self.session_start_time = None
        self.session_timeout = config.get('auth.session_timeout', 3600)  # 1 hour
        
        logger.info("Authentication System initialized")
    
    def register_new_user(self, username: str, email: str, role: UserRole = UserRole.USER) -> Tuple[bool, str]:
        """Register a new user with face recognition"""
        logger.info(f"Starting registration for {username}")
        
        # Create user in database
        user_id = self.user_manager.create_user(username, email, role)
        if not user_id:
            return False, "Failed to create user profile"
        
        # Show registration instructions
        self.auth_ui.show_registration_instructions()
        
        # Capture face samples
        success = self.face_recognition.capture_face_samples(user_id, username)
        
        if success:
            # Update user profile
            self.user_manager.increment_face_encoding_count(user_id)
            
            logger.info(f"Successfully registered user {username}")
            return True, f"User {username} registered successfully"
        else:
            # Delete user if face registration failed
            self.user_manager.delete_user(user_id)
            return False, "Face registration failed"
    
    def authenticate(self, frame, method: str = "face") -> Dict:
        """Authenticate user using specified method"""
        if self.is_authenticated and self.check_session_valid():
            return {
                'success': True,
                'user': self.user_manager.get_current_user(),
                'method': 'session',
                'message': 'Already authenticated'
            }
        
        authentication_result = {
            'success': False,
            'user': None,
            'method': method,
            'message': '',
            'confidence': 0,
            'requires_liveness': False
        }
        
        if method == "face":
            result = self.authenticate_with_face(frame)
        
        elif method == "pin":
            result = self.authenticate_with_pin()
        
        elif method == "multi_factor":
            result = self.authenticate_with_multi_factor(frame)
        
        else:
            result = authentication_result
            result['message'] = f"Unknown authentication method: {method}"
        
        # Update authentication state
        if result['success']:
            self.is_authenticated = True
            self.session_start_time = time.time()
            
            # Log successful authentication
            logger.info(f"User {result['user'].username} authenticated via {method}")
        
        return result
    
    def authenticate_with_face(self, frame) -> Dict:
        """Authenticate using face recognition"""
        result = {
            'success': False,
            'user': None,
            'method': 'face',
            'message': '',
            'confidence': 0
        }
        
        # Step 1: Face recognition
        recognized_faces = self.face_recognition.recognize_face(frame)
        
        if not recognized_faces:
            result['message'] = "No face detected"
            return result
        
        # Get best match
        best_face = max(recognized_faces, key=lambda x: x['confidence'])
        
        if best_face['name'] == 'Unknown' or best_face['confidence'] < self.min_confidence:
            result['message'] = f"Face not recognized (confidence: {best_face['confidence']:.2f})"
            return result
        
        # Step 2: Liveness detection (if required)
        if self.require_liveness:
            face_region = best_face['location']
            liveness_result = self.liveness_detector.perform_liveness_check(frame, face_region)
            
            if not liveness_result.get('is_live', False):
                result['message'] = "Liveness check failed"
                result['requires_liveness'] = True
                return result
        
        # Step 3: User authentication
        user_id = best_face['user_id']
        if self.user_manager.authenticate_user(user_id, method="face"):
            user = self.user_manager.get_user(user_id)
            
            result['success'] = True
            result['user'] = user
            result['confidence'] = best_face['confidence']
            result['message'] = f"Authenticated as {user.username}"
        
        else:
            result['message'] = "User authentication failed"
        
        return result
    
    def authenticate_with_pin(self) -> Dict:
        """Authenticate using PIN"""
        result = {
            'success': False,
            'user': None,
            'method': 'pin',
            'message': ''
        }
        
        # Show PIN entry UI
        pin = self.auth_ui.show_pin_entry()
        
        if not pin:
            result['message'] = "PIN entry cancelled"
            return result
        
        # Validate PIN (in real implementation, use hashed PINs)
        # This is a simplified version
        valid_pins = self.config.get('auth.pins', {})
        
        for user_id, stored_pin in valid_pins.items():
            if pin == stored_pin:
                if self.user_manager.authenticate_user(user_id, method="pin"):
                    user = self.user_manager.get_user(user_id)
                    
                    result['success'] = True
                    result['user'] = user
                    result['message'] = f"Authenticated as {user.username}"
                    break
        
        if not result['success']:
            result['message'] = "Invalid PIN"
        
        return result
    
    def authenticate_with_multi_factor(self, frame) -> Dict:
        """Authenticate using multiple factors"""
        # Step 1: Face recognition
        face_result = self.authenticate_with_face(frame)
        
        if not face_result['success']:
            return face_result
        
        # Step 2: Additional factor (e.g., PIN)
        pin_result = self.authenticate_with_pin()
        
        if pin_result['success'] and pin_result['user'].user_id == face_result['user'].user_id:
            result = face_result
            result['method'] = 'multi_factor'
            result['message'] = "Multi-factor authentication successful"
            return result
        
        else:
            return {
                'success': False,
                'user': None,
                'method': 'multi_factor',
                'message': 'Multi-factor authentication failed'
            }
    
    def check_session_valid(self) -> bool:
        """Check if current session is valid"""
        if not self.is_authenticated or not self.session_start_time:
            return False
        
        # Check timeout
        elapsed = time.time() - self.session_start_time
        if elapsed > self.session_timeout:
            self.logout()
            return False
        
        return True
    
    def logout(self):
        """Logout current user"""
        if self.user_manager.current_session:
            self.user_manager.logout(self.user_manager.current_session['session_id'])
        
        self.is_authenticated = False
        self.session_start_time = None
        self.liveness_detector.reset_counters()
        
        logger.info("User logged out")
    
    def get_authentication_status(self) -> Dict:
        """Get current authentication status"""
        user = self.user_manager.get_current_user()
        
        return {
            'is_authenticated': self.is_authenticated,
            'current_user': user.to_dict() if user else None,
            'session_duration': time.time() - self.session_start_time if self.session_start_time else 0,
            'session_timeout': self.session_timeout,
            'auth_mode': self.auth_mode,
            'require_liveness': self.require_liveness
        }
    
    def update_config(self, updates: Dict):
        """Update authentication configuration"""
        if 'auth_mode' in updates:
            self.auth_mode = updates['auth_mode']
        
        if 'require_liveness' in updates:
            self.require_liveness = updates['require_liveness']
        
        if 'min_confidence' in updates:
            self.min_confidence = updates['min_confidence']
            self.face_recognition.recognition_threshold = 1 - updates['min_confidence']
        
        if 'session_timeout' in updates:
            self.session_timeout = updates['session_timeout']
        
        logger.info(f"Updated authentication config: {updates}")
    
    def get_performance_stats(self) -> Dict:
        """Get performance statistics from all subsystems"""
        face_stats = self.face_recognition.get_performance_stats()
        liveness_stats = self.liveness_detector.get_stats()
        user_stats = self.user_manager.get_statistics()
        
        return {
            'face_recognition': face_stats,
            'liveness_detection': liveness_stats,
            'user_management': user_stats,
            'authentication': self.get_authentication_status()
        }
    
    def draw_authentication_overlay(self, frame):
        """Draw authentication overlay on frame"""
        # Draw face recognition annotations
        recognized_faces = self.face_recognition.recognize_face(frame)
        frame = self.face_recognition.draw_face_annotations(frame, recognized_faces)
        
        # Draw authentication status
        status = self.get_authentication_status()
        
        if status['is_authenticated']:
            user = status['current_user']
            status_text = f"Authenticated: {user['username']} ({user['role']})"
            color = (0, 255, 0)
        else:
            status_text = "Not Authenticated"
            color = (0, 0, 255)
        
        cv2.putText(frame, status_text, (10, frame.shape[0] - 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        # Draw session timer if authenticated
        if status['is_authenticated']:
            elapsed = status['session_duration']
            minutes = int(elapsed // 60)
            seconds = int(elapsed % 60)
            timer_text = f"Session: {minutes:02d}:{seconds:02d}"
            
            cv2.putText(frame, timer_text, (10, frame.shape[0] - 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        return frame
    
    def cleanup(self):
        """Cleanup all authentication resources"""
        logger.info("Cleaning up Authentication System")
        
        self.face_recognition.cleanup()
        self.user_manager.save_users()