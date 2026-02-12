"""
Face Recognition Module for Artificial Cat
Uses OpenCV, dlib, and face_recognition library
"""

import cv2
import numpy as np
import pickle
import os
import time
from pathlib import Path
from datetime import datetime
import face_recognition
import dlib
from loguru import logger

class FaceRecognitionSystem:
    """Complete face recognition and authentication system"""
    
    def __init__(self, config):
        self.config = config
        self.known_face_encodings = []
        self.known_face_names = []
        self.known_face_ids = []
        self.face_database_path = Path("assets/data/faces")
        self.face_database_path.mkdir(exist_ok=True, parents=True)
        
        # Face detection models
        self.face_detector = dlib.get_frontal_face_detector()
        self.face_predictor = dlib.shape_predictor(
            str(self.face_database_path / "shape_predictor_68_face_landmarks.dat")
        )
        
        # Load existing face database
        self.load_face_database()
        
        # Authentication state
        self.current_user = None
        self.authentication_history = []
        self.failed_attempts = 0
        self.max_failed_attempts = 5
        
        # Performance tracking
        self.recognition_times = []
        self.recognition_threshold = 0.6  # Distance threshold for recognition
        
        logger.info("Face Recognition System initialized")
    
    def load_face_database(self):
        """Load saved face encodings from database"""
        database_file = self.face_database_path / "face_database.pkl"
        
        if database_file.exists():
            try:
                with open(database_file, 'rb') as f:
                    data = pickle.load(f)
                    self.known_face_encodings = data.get('encodings', [])
                    self.known_face_names = data.get('names', [])
                    self.known_face_ids = data.get('ids', [])
                
                logger.info(f"Loaded {len(self.known_face_names)} faces from database")
                
            except Exception as e:
                logger.error(f"Error loading face database: {e}")
                self.known_face_encodings = []
                self.known_face_names = []
                self.known_face_ids = []
        else:
            logger.info("No face database found, starting fresh")
    
    def save_face_database(self):
        """Save face encodings to database"""
        database_file = self.face_database_path / "face_database.pkl"
        
        try:
            data = {
                'encodings': self.known_face_encodings,
                'names': self.known_face_names,
                'ids': self.known_face_ids,
                'timestamp': datetime.now().isoformat()
            }
            
            with open(database_file, 'wb') as f:
                pickle.dump(data, f)
            
            # Create backup
            backup_file = self.face_database_path / f"face_database_backup_{int(time.time())}.pkl"
            with open(backup_file, 'wb') as f:
                pickle.dump(data, f)
            
            logger.info(f"Saved {len(self.known_face_names)} faces to database")
            
        except Exception as e:
            logger.error(f"Error saving face database: {e}")
    
    def download_face_models(self):
        """Download required face models"""
        models = {
            "shape_predictor_68_face_landmarks.dat": "https://github.com/italojs/facial-landmarks-recognition/raw/master/shape_predictor_68_face_landmarks.dat",
            "dlib_face_recognition_resnet_model_v1.dat": "http://dlib.net/files/dlib_face_recognition_resnet_model_v1.dat"
        }
        
        for model_name, url in models.items():
            model_path = self.face_database_path / model_name
            if not model_path.exists():
                logger.info(f"Downloading {model_name}...")
                try:
                    import urllib.request
                    urllib.request.urlretrieve(url, str(model_path))
                    logger.info(f"Downloaded {model_name}")
                except Exception as e:
                    logger.error(f"Error downloading {model_name}: {e}")
    
    def capture_face_samples(self, user_id: str, user_name: str, num_samples: int = 10):
        """Capture multiple face samples for training"""
        logger.info(f"Capturing {num_samples} face samples for {user_name}")
        
        cap = cv2.VideoCapture(self.config.sensor_config.camera_index)
        if not cap.isOpened():
            logger.error("Cannot open camera for face capture")
            return False
        
        samples = []
        sample_count = 0
        
        cv2.namedWindow("Face Registration", cv2.WINDOW_NORMAL)
        
        while sample_count < num_samples:
            ret, frame = cap.read()
            if not ret:
                continue
            
            # Flip for mirror effect
            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Detect faces
            face_locations = face_recognition.face_locations(rgb_frame)
            
            if len(face_locations) == 1:
                # Get face encoding
                face_encoding = face_recognition.face_encodings(rgb_frame, face_locations)[0]
                samples.append(face_encoding)
                
                # Draw rectangle around face
                top, right, bottom, left = face_locations[0]
                cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                
                sample_count += 1
                text = f"Sample {sample_count}/{num_samples} - Keep face centered"
                cv2.putText(frame, text, (10, 30), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                # Show countdown
                cv2.putText(frame, f"Captured: {sample_count}", (10, 60),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
                
                # Wait a bit between samples
                time.sleep(0.5)
            
            elif len(face_locations) > 1:
                cv2.putText(frame, "Multiple faces detected!", (10, 30),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                cv2.putText(frame, "Please ensure only one person is in frame", (10, 60),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            else:
                cv2.putText(frame, "No face detected", (10, 30),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                cv2.putText(frame, "Position face in center", (10, 60),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            
            # Show frame
            cv2.imshow("Face Registration", frame)
            
            # Break on 'q' press
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        
        if samples:
            # Calculate average encoding
            avg_encoding = np.mean(samples, axis=0)
            
            # Add to database
            self.known_face_encodings.append(avg_encoding)
            self.known_face_names.append(user_name)
            self.known_face_ids.append(user_id)
            
            # Save database
            self.save_face_database()
            
            # Save sample images
            self.save_face_samples(user_id, samples)
            
            logger.info(f"Successfully registered {user_name} with {len(samples)} samples")
            return True
        
        logger.warning(f"Failed to capture face samples for {user_name}")
        return False
    
    def save_face_samples(self, user_id: str, encodings):
        """Save individual face samples for verification"""
        user_dir = self.face_database_path / user_id
        user_dir.mkdir(exist_ok=True)
        
        for i, encoding in enumerate(encodings):
            sample_file = user_dir / f"sample_{i}.npy"
            np.save(str(sample_file), encoding)
    
    def recognize_face(self, frame):
        """Recognize faces in the given frame"""
        start_time = time.time()
        
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Find all face locations and encodings in the current frame
        face_locations = face_recognition.face_locations(rgb_frame)
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
        
        recognized_faces = []
        
        for face_encoding, face_location in zip(face_encodings, face_locations):
            # Compare with known faces
            if self.known_face_encodings:
                face_distances = face_recognition.face_distance(
                    self.known_face_encodings, face_encoding
                )
                
                # Find best match
                best_match_index = np.argmin(face_distances)
                best_distance = face_distances[best_match_index]
                
                if best_distance < self.recognition_threshold:
                    # Face recognized
                    name = self.known_face_names[best_match_index]
                    user_id = self.known_face_ids[best_match_index]
                    confidence = 1 - best_distance
                    
                    recognized_faces.append({
                        'name': name,
                        'user_id': user_id,
                        'confidence': confidence,
                        'distance': best_distance,
                        'location': face_location,
                        'timestamp': datetime.now().isoformat()
                    })
                else:
                    # Unknown face
                    recognized_faces.append({
                        'name': 'Unknown',
                        'user_id': None,
                        'confidence': 0,
                        'distance': best_distance,
                        'location': face_location,
                        'timestamp': datetime.now().isoformat()
                    })
            else:
                # No known faces in database
                recognized_faces.append({
                    'name': 'Unknown',
                    'user_id': None,
                    'confidence': 0,
                    'distance': 1.0,
                    'location': face_location,
                    'timestamp': datetime.now().isoformat()
                })
        
        # Calculate processing time
        processing_time = time.time() - start_time
        self.recognition_times.append(processing_time)
        
        # Keep only last 100 timings
        if len(self.recognition_times) > 100:
            self.recognition_times.pop(0)
        
        return recognized_faces
    
    def authenticate_user(self, frame, required_confidence: float = 0.7):
        """Authenticate user from camera frame"""
        recognized_faces = self.recognize_face(frame)
        
        if not recognized_faces:
            self.log_authentication_attempt(None, False, "No face detected")
            return None
        
        # Check all detected faces
        for face_info in recognized_faces:
            if face_info['name'] != 'Unknown' and face_info['confidence'] >= required_confidence:
                # Successful authentication
                self.current_user = {
                    'name': face_info['name'],
                    'user_id': face_info['user_id'],
                    'confidence': face_info['confidence'],
                    'authenticated_at': datetime.now().isoformat()
                }
                
                self.log_authentication_attempt(
                    face_info['user_id'], 
                    True, 
                    f"Authenticated with confidence {face_info['confidence']:.2f}"
                )
                
                # Reset failed attempts
                self.failed_attempts = 0
                
                return self.current_user
        
        # Authentication failed
        self.failed_attempts += 1
        self.log_authentication_attempt(
            None, 
            False, 
            f"Failed authentication (attempt {self.failed_attempts})"
        )
        
        # Check if too many failed attempts
        if self.failed_attempts >= self.max_failed_attempts:
            logger.warning(f"Too many failed authentication attempts: {self.failed_attempts}")
            self.lock_system()
        
        return None
    
    def log_authentication_attempt(self, user_id, success, reason):
        """Log authentication attempts"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'user_id': user_id,
            'success': success,
            'reason': reason,
            'failed_attempts': self.failed_attempts,
            'ip_address': self.get_ip_address()
        }
        
        self.authentication_history.append(log_entry)
        
        # Keep only last 1000 entries
        if len(self.authentication_history) > 1000:
            self.authentication_history.pop(0)
        
        # Save to file periodically
        if len(self.authentication_history) % 10 == 0:
            self.save_authentication_logs()
        
        # Log to console
        status = "✅ SUCCESS" if success else "❌ FAILED"
        logger.info(f"Authentication {status}: {reason}")
    
    def save_authentication_logs(self):
        """Save authentication logs to file"""
        log_file = self.face_database_path / "authentication_logs.json"
        
        try:
            import json
            with open(log_file, 'w') as f:
                json.dump(self.authentication_history, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving authentication logs: {e}")
    
    def get_ip_address(self):
        """Get IP address of the system"""
        try:
            import socket
            hostname = socket.gethostname()
            ip_address = socket.gethostbyname(hostname)
            return ip_address
        except:
            return "Unknown"
    
    def lock_system(self):
        """Lock the system due to too many failed attempts"""
        logger.warning("System locked due to too many failed authentication attempts")
        
        # Implement system lock (e.g., disable certain features)
        # You can add a cooldown period here
        lock_duration = 300  # 5 minutes
        
        # Schedule unlock
        self.locked_until = time.time() + lock_duration
        logger.info(f"System locked until {datetime.fromtimestamp(self.locked_until)}")
    
    def is_system_locked(self):
        """Check if system is locked"""
        if hasattr(self, 'locked_until'):
            if time.time() < self.locked_until:
                return True
            else:
                # Lock expired
                delattr(self, 'locked_until')
                self.failed_attempts = 0
                logger.info("System lock expired")
        
        return False
    
    def draw_face_annotations(self, frame, recognized_faces):
        """Draw face annotations on frame"""
        for face_info in recognized_faces:
            top, right, bottom, left = face_info['location']
            
            # Draw rectangle around face
            color = (0, 255, 0) if face_info['name'] != 'Unknown' else (0, 0, 255)
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            
            # Draw label with name and confidence
            label = f"{face_info['name']} ({face_info['confidence']:.2f})"
            cv2.putText(frame, label, (left, top - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            
            # Draw facial landmarks (optional)
            if self.config.get('auth.draw_landmarks', False):
                self.draw_facial_landmarks(frame, face_info['location'])
        
        # Display authentication status
        if self.current_user:
            status_text = f"Authenticated: {self.current_user['name']}"
            cv2.putText(frame, status_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        else:
            cv2.putText(frame, "Not Authenticated", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Display failed attempts
        if self.failed_attempts > 0:
            attempts_text = f"Failed attempts: {self.failed_attempts}/{self.max_failed_attempts}"
            cv2.putText(frame, attempts_text, (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
        
        return frame
    
    def draw_facial_landmarks(self, frame, face_location):
        """Draw facial landmarks on face"""
        top, right, bottom, left = face_location
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Get facial landmarks
        rect = dlib.rectangle(left, top, right, bottom)
        landmarks = self.face_predictor(gray, rect)
        
        # Draw landmarks
        for n in range(0, 68):
            x = landmarks.part(n).x
            y = landmarks.part(n).y
            cv2.circle(frame, (x, y), 1, (255, 0, 0), -1)
    
    def get_performance_stats(self):
        """Get performance statistics"""
        if self.recognition_times:
            avg_time = np.mean(self.recognition_times)
            max_time = np.max(self.recognition_times)
            min_time = np.min(self.recognition_times)
        else:
            avg_time = max_time = min_time = 0
        
        return {
            'registered_users': len(self.known_face_names),
            'authentication_history_count': len(self.authentication_history),
            'successful_logins': sum(1 for log in self.authentication_history if log['success']),
            'failed_logins': sum(1 for log in self.authentication_history if not log['success']),
            'current_user': self.current_user,
            'failed_attempts': self.failed_attempts,
            'avg_recognition_time_ms': avg_time * 1000,
            'recognition_threshold': self.recognition_threshold,
            'system_locked': self.is_system_locked()
        }
    
    def delete_user(self, user_id):
        """Delete user from database"""
        if user_id in self.known_face_ids:
            index = self.known_face_ids.index(user_id)
            
            # Remove from lists
            self.known_face_encodings.pop(index)
            self.known_face_names.pop(index)
            self.known_face_ids.pop(index)
            
            # Delete user directory
            user_dir = self.face_database_path / user_id
            if user_dir.exists():
                import shutil
                shutil.rmtree(user_dir)
            
            # Save updated database
            self.save_face_database()
            
            logger.info(f"Deleted user {user_id} from database")
            return True
        
        return False
    
    def cleanup(self):
        """Cleanup resources"""
        logger.info("Cleaning up Face Recognition System")
        self.save_face_database()
        self.save_authentication_logs()