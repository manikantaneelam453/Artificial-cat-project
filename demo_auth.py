#!/usr/bin/env python3
"""
Authentication System Demo
"""

import cv2
import pygame
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from utils.config import ConfigManager
from auth import AuthenticationSystem
from auth.user_management import UserRole

def demo_face_registration():
    """Demo face registration process"""
    print("\n" + "="*50)
    print("👤 FACE REGISTRATION DEMO")
    print("="*50)
    
    config = ConfigManager()
    auth_system = AuthenticationSystem(config)
    
    # Register a new user
    print("\n1. Registering new user...")
    username = input("Enter username: ")
    email = input("Enter email: ")
    
    success, message = auth_system.register_new_user(username, email, UserRole.USER)
    
    if success:
        print(f"✅ {message}")
    else:
        print(f"❌ {message}")
    
    return auth_system

def demo_face_recognition(auth_system):
    """Demo face recognition"""
    print("\n" + "="*50)
    print("🔍 FACE RECOGNITION DEMO")
    print("="*50)
    
    cap = cv2.VideoCapture(0)
    
    print("\nLooking for faces... (Press 'q' to quit)")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Recognize faces
        recognized_faces = auth_system.face_recognition.recognize_face(frame)
        
        # Draw annotations
        for face in recognized_faces:
            top, right, bottom, left = face['location']
            
            color = (0, 255, 0) if face['name'] != 'Unknown' else (0, 0, 255)
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            
            label = f"{face['name']} ({face['confidence']:.2f})"
            cv2.putText(frame, label, (left, top - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        # Display
        cv2.imshow("Face Recognition Demo", frame)
        
        # Check for quit
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()

def demo_authentication(auth_system):
    """Demo complete authentication process"""
    print("\n" + "="*50)
    print("🔐 AUTHENTICATION DEMO")
    print("="*50)
    
    cap = cv2.VideoCapture(0)
    
    print("\nAuthenticating... (Press 'q' to quit)")
    print("Look at the camera to authenticate")
    
    authenticated = False
    
    while not authenticated:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Try to authenticate
        result = auth_system.authenticate(frame)
        
        # Draw status
        if result['success']:
            status = f"✅ Authenticated as {result['user'].username}"
            color = (0, 255, 0)
            authenticated = True
        else:
            status = f"❌ {result['message']}"
            color = (0, 0, 255)
        
        cv2.putText(frame, status, (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        # Display
        cv2.imshow("Authentication Demo", frame)
        
        # Check for quit
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    if authenticated:
        print(f"\n✅ Authentication successful!")
        print(f"   User: {result['user'].username}")
        print(f"   Role: {result['user'].role.value}")
        print(f"   Confidence: {result['confidence']:.2f}")
        
        # Show user permissions
        print("\nUser Permissions:")
        for permission in auth_system.access_control.get_user_permissions(result['user'].user_id):
            print(f"  - {permission.value}")
    
    cap.release()
    cv2.destroyAllWindows()

def demo_admin_features(auth_system):
    """Demo admin features"""
    print("\n" + "="*50)
    print("⚙️ ADMIN FEATURES DEMO")
    print("="*50)
    
    # Show statistics
    stats = auth_system.get_performance_stats()
    
    print("\n📊 System Statistics:")
    print(f"Registered Users: {stats['face_recognition']['registered_users']}")
    print(f"Successful Logins: {stats['face_recognition']['successful_logins']}")
    print(f"Failed Logins: {stats['face_recognition']['failed_logins']}")
    print(f"Avg Recognition Time: {stats['face_recognition']['avg_recognition_time_ms']:.2f}ms")
    
    print("\n👥 User Management:")
    for user_id, user in auth_system.user_manager.users.items():
        print(f"  - {user.username} ({user.role.value})")
    
    print("\n🔐 Access Control Matrix:")
    matrix = auth_system.access_control.export_permissions_matrix()
    for role_name, role_info in matrix.items():
        print(f"\n  {role_name.upper()}: {role_info['description']}")
        print(f"    Permissions: {', '.join(role_info['permissions'][:3])}...")

def main():
    """Main demo function"""
    print("="*60)
    print("🔐 ARTIFICIAL CAT - AUTHENTICATION SYSTEM DEMO")
    print("="*60)
    
    # Initialize
    config = ConfigManager()
    auth_system = AuthenticationSystem(config)
    
    # Demo menu
    while True:
        print("\n" + "="*50)
        print("MAIN MENU")
        print("="*50)
        print("1. Register New User")
        print("2. Face Recognition Demo")
        print("3. Authentication Demo")
        print("4. Admin Features Demo")
        print("5. Exit")
        
        choice = input("\nSelect option (1-5): ")
        
        if choice == "1":
            demo_face_registration()
        
        elif choice == "2":
            demo_face_recognition(auth_system)
        
        elif choice == "3":
            demo_authentication(auth_system)
        
        elif choice == "4":
            demo_admin_features(auth_system)
        
        elif choice == "5":
            print("\n👋 Goodbye!")
            break
        
        else:
            print("❌ Invalid choice")

if __name__ == "__main__":
    main()