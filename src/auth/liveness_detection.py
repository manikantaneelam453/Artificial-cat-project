"""
Liveness Detection Module
Prevents spoofing with photo/video attacks
"""

import cv2
import numpy as np
import time
from loguru import logger

class LivenessDetector:
    """Detect if face is real or spoofed"""
    
    def __init__(self):
        self.eye_blink_counter = 0
        self.mouth_movement_counter = 0
        self.head_movement_counter = 0
        self.liveness_threshold = 0.7
        self.required_actions = ['blink', 'head_move', 'smile']
        
        # Load Haar cascades for facial features
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        self.eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_eye.xml'
        )
        
        # Motion detection
        self.prev_gray = None
        self.motion_history = []
        
        logger.info("Liveness Detector initialized")
    
    def detect_blink(self, frame, face_region):
        """Detect eye blinking"""
        x, y, w, h = face_region
        roi_gray = frame[y:y+h, x:x+w]
        
        # Detect eyes
        eyes = self.eye_cascade.detectMultiScale(roi_gray)
        
        if len(eyes) >= 2:
            # Check if eyes are open or closed
            eye_open = self.are_eyes_open(roi_gray, eyes)
            return not eye_open  # True if blinking (eyes closed)
        
        return False
    
    def are_eyes_open(self, roi_gray, eyes):
        """Check if eyes are open"""
        # Simple heuristic based on eye region intensity
        eye_intensities = []
        
        for (ex, ey, ew, eh) in eyes:
            eye_roi = roi_gray[ey:ey+eh, ex:ex+ew]
            intensity = np.mean(eye_roi)
            eye_intensities.append(intensity)
        
        avg_intensity = np.mean(eye_intensities)
        
        # Lower intensity might indicate closed eyes
        return avg_intensity > 50  # Threshold needs calibration
    
    def detect_head_movement(self, frame, face_region):
        """Detect head movement"""
        x, y, w, h = face_region
        face_center = (x + w//2, y + h//2)
        
        if hasattr(self, 'prev_face_center'):
            # Calculate movement distance
            movement = np.sqrt(
                (face_center[0] - self.prev_face_center[0])**2 +
                (face_center[1] - self.prev_face_center[1])**2
            )
            
            self.prev_face_center = face_center
            
            # Significant movement
            if movement > 5:
                self.head_movement_counter += 1
                return True
        
        else:
            self.prev_face_center = face_center
        
        return False
    
    def detect_smile(self, frame, face_region):
        """Detect smile/mouth movement"""
        x, y, w, h = face_region
        
        # Focus on lower half of face for mouth
        mouth_roi_y = y + int(h * 0.6)
        mouth_roi_h = int(h * 0.4)
        
        if mouth_roi_y + mouth_roi_h > frame.shape[0]:
            return False
        
        mouth_roi = frame[mouth_roi_y:mouth_roi_y+mouth_roi_h, x:x+w]
        
        # Convert to grayscale
        mouth_gray = cv2.cvtColor(mouth_roi, cv2.COLOR_BGR2GRAY)
        
        # Apply edge detection
        edges = cv2.Canny(mouth_gray, 50, 150)
        
        # Count edge pixels (more edges might indicate smile)
        edge_count = np.sum(edges > 0)
        
        # Normalize by area
        area = mouth_roi.shape[0] * mouth_roi.shape[1]
        edge_density = edge_count / area if area > 0 else 0
        
        # Smile detection (simple heuristic)
        return edge_density > 0.1
    
    def detect_motion(self, frame):
        """Detect general motion in frame"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        if self.prev_gray is not None:
            # Calculate optical flow or frame difference
            frame_diff = cv2.absdiff(self.prev_gray, gray)
            motion_level = np.mean(frame_diff)
            
            self.motion_history.append(motion_level)
            
            # Keep only recent history
            if len(self.motion_history) > 100:
                self.motion_history.pop(0)
            
            # Check for motion
            if motion_level > 10:  # Threshold
                return True
        
        self.prev_gray = gray
        return False
    
    def perform_liveness_check(self, frame, face_region, required_action=None):
        """Perform comprehensive liveness check"""
        results = {
            'blink': self.detect_blink(frame, face_region),
            'head_move': self.detect_head_movement(frame, face_region),
            'smile': self.detect_smile(frame, face_region),
            'motion': self.detect_motion(frame),
            'timestamp': time.time()
        }
        
        # Update counters
        if results['blink']:
            self.eye_blink_counter += 1
        
        if results['head_move']:
            self.head_movement_counter += 1
        
        if results['smile']:
            self.mouth_movement_counter += 1
        
        # Check specific action if required
        if required_action and required_action in results:
            return results[required_action]
        
        # Overall liveness score
        score = self.calculate_liveness_score(results)
        results['liveness_score'] = score
        results['is_live'] = score >= self.liveness_threshold
        
        return results
    
    def calculate_liveness_score(self, results):
        """Calculate overall liveness score"""
        score = 0
        weights = {
            'blink': 0.3,
            'head_move': 0.3,
            'smile': 0.2,
            'motion': 0.2
        }
        
        for action, weight in weights.items():
            if results.get(action, False):
                score += weight
        
        return score
    
    def get_liveness_instructions(self):
        """Get instructions for liveness check"""
        return [
            "Please perform the following actions:",
            "1. Blink your eyes 2-3 times",
            "2. Slowly move your head left and right",
            "3. Smile naturally",
            "4. Stay in well-lit area"
        ]
    
    def reset_counters(self):
        """Reset all counters"""
        self.eye_blink_counter = 0
        self.head_movement_counter = 0
        self.mouth_movement_counter = 0
        self.prev_gray = None
        self.motion_history = []
    
    def get_stats(self):
        """Get liveness detection statistics"""
        return {
            'eye_blinks': self.eye_blink_counter,
            'head_movements': self.head_movement_counter,
            'mouth_movements': self.mouth_movement_counter,
            'avg_motion': np.mean(self.motion_history) if self.motion_history else 0,
            'liveness_threshold': self.liveness_threshold
        }