import cv2
import numpy as np
import mediapipe as mp
from typing import Dict, Tuple, Optional, List
from loguru import logger

class VisionSystem:
    """Computer vision system for the artificial cat"""
    
    def __init__(self, config):
        self.config = config
        
        # Initialize camera
        self.camera_index = config.sensor_config.camera_index
        self.cap = None
        self.frame_width = 640
        self.frame_height = 480
        
        # Motion detection
        self.previous_frame = None
        self.motion_threshold = config.sensor_config.motion_threshold
        self.motion_history = []
        
        # Hand detection
        self.hands = None
        self.mp_hands = None
        
        # Object tracking
        self.tracked_objects = []
        self.tracking_history = []
        
        # Initialize systems
        self.initialize_camera()
        self.initialize_hand_detection()
        
        logger.info("Vision system initialized")
    
    def initialize_camera(self):
        """Initialize the camera"""
        if not self.config.sensor_config.enable_vision:
            logger.warning("Vision system disabled in config")
            return
        
        try:
            self.cap = cv2.VideoCapture(self.camera_index)
            if not self.cap.isOpened():
                logger.error(f"Could not open camera at index {self.camera_index}")
                self.cap = None
                return
            
            # Set camera properties
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.frame_width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.frame_height)
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            
            # Get first frame for initialization
            ret, frame = self.cap.read()
            if ret:
                self.previous_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                self.previous_frame = cv2.GaussianBlur(self.previous_frame, (21, 21), 0)
            
            logger.info(f"Camera initialized at {self.frame_width}x{self.frame_height}")
            
        except Exception as e:
            logger.error(f"Error initializing camera: {e}")
            self.cap = None
    
    def initialize_hand_detection(self):
        """Initialize hand detection system"""
        if not self.config.sensor_config.enable_vision:
            return
        
        try:
            self.mp_hands = mp.solutions.hands
            self.hands = self.mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=2,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            
            logger.info("Hand detection initialized")
            
        except Exception as e:
            logger.error(f"Error initializing hand detection: {e}")
            self.hands = None
    
    def capture(self) -> Dict:
        """Capture and process visual input"""
        if not self.cap:
            return self._get_dummy_data()
        
        try:
            # Read frame
            ret, frame = self.cap.read()
            if not ret:
                logger.warning("Failed to read frame from camera")
                return self._get_dummy_data()
            
            # Flip frame horizontally for mirror effect
            frame = cv2.flip(frame, 1)
            
            # Process frame
            motion_data = self.detect_motion(frame)
            hand_data = self.detect_hands(frame)
            object_data = self.detect_objects(frame)
            
            # Update previous frame
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.GaussianBlur(gray, (21, 21), 0)
            self.previous_frame = gray
            
            # Combine results
            result = {
                'frame_available': True,
                'motion_level': motion_data['motion_level'],
                'motion_detected': motion_data['motion_detected'],
                'hand_detected': hand_data['hand_detected'],
                'hand_count': hand_data['hand_count'],
                'hand_positions': hand_data['hand_positions'],
                'object_count': object_data['object_count'],
                'objects': object_data['objects'],
                'frame': frame,
                'frame_shape': frame.shape
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error capturing vision data: {e}")
            return self._get_dummy_data()
    
    def detect_motion(self, frame) -> Dict:
        """Detect motion in the frame"""
        if self.previous_frame is None:
            return {'motion_level': 0, 'motion_detected': False}
        
        try:
            # Convert to grayscale and blur
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.GaussianBlur(gray, (21, 21), 0)
            
            # Calculate absolute difference
            frame_diff = cv2.absdiff(self.previous_frame, gray)
            
            # Apply threshold
            thresh = cv2.threshold(frame_diff, 25, 255, cv2.THRESH_BINARY)[1]
            
            # Dilate to fill in holes
            thresh = cv2.dilate(thresh, None, iterations=2)
            
            # Find contours
            contours, _ = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Calculate motion level
            motion_pixels = cv2.countNonZero(thresh)
            motion_level = (motion_pixels / (self.frame_width * self.frame_height)) * 100
            
            # Determine if motion is detected
            motion_detected = motion_pixels > self.motion_threshold
            
            # Store in history
            self.motion_history.append({
                'motion_level': motion_level,
                'motion_detected': motion_detected,
                'contour_count': len(contours),
                'timestamp': cv2.getTickCount() / cv2.getTickFrequency()
            })
            
            # Keep only recent history
            if len(self.motion_history) > 100:
                self.motion_history.pop(0)
            
            return {
                'motion_level': motion_level,
                'motion_detected': motion_detected,
                'contour_count': len(contours),
                'motion_pixels': motion_pixels
            }
            
        except Exception as e:
            logger.error(f"Error detecting motion: {e}")
            return {'motion_level': 0, 'motion_detected': False}
    
    def detect_hands(self, frame) -> Dict:
        """Detect hands in the frame"""
        if not self.hands:
            return {'hand_detected': False, 'hand_count': 0, 'hand_positions': []}
        
        try:
            # Convert BGR to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Process the frame for hand detection
            results = self.hands.process(rgb_frame)
            
            hand_positions = []
            hand_detected = results.multi_hand_landmarks is not None
            
            if hand_detected:
                for hand_landmarks in results.multi_hand_landmarks:
                    # Get hand center
                    x_coords = [landmark.x for landmark in hand_landmarks.landmark]
                    y_coords = [landmark.y for landmark in hand_landmarks.landmark]
                    
                    center_x = int(np.mean(x_coords) * frame.shape[1])
                    center_y = int(np.mean(y_coords) * frame.shape[0])
                    
                    hand_positions.append({
                        'center': (center_x, center_y),
                        'x': center_x,
                        'y': center_y,
                        'width': (max(x_coords) - min(x_coords)) * frame.shape[1],
                        'height': (max(y_coords) - min(y_coords)) * frame.shape[0]
                    })
            
            return {
                'hand_detected': hand_detected,
                'hand_count': len(hand_positions) if hand_positions else 0,
                'hand_positions': hand_positions
            }
            
        except Exception as e:
            logger.error(f"Error detecting hands: {e}")
            return {'hand_detected': False, 'hand_count': 0, 'hand_positions': []}
    
    def detect_objects(self, frame) -> Dict:
        """Detect objects in the frame"""
        try:
            # Convert to HSV color space
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            
            # Define color ranges for common objects
            color_ranges = {
                'red': [(0, 120, 70), (10, 255, 255)],
                'blue': [(110, 50, 50), (130, 255, 255)],
                'green': [(50, 100, 100), (70, 255, 255)],
                'yellow': [(20, 100, 100), (30, 255, 255)]
            }
            
            detected_objects = []
            
            for color_name, (lower, upper) in color_ranges.items():
                # Create mask for color
                lower_array = np.array(lower, dtype=np.uint8)
                upper_array = np.array(upper, dtype=np.uint8)
                mask = cv2.inRange(hsv, lower_array, upper_array)
                
                # Find contours
                contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
                
                for contour in contours:
                    area = cv2.contourArea(contour)
                    if area > 500:  # Minimum area threshold
                        x, y, w, h = cv2.boundingRect(contour)
                        
                        detected_objects.append({
                            'color': color_name,
                            'position': (x + w//2, y + h//2),
                            'size': area,
                            'bounding_box': (x, y, w, h)
                        })
            
            return {
                'object_count': len(detected_objects),
                'objects': detected_objects
            }
            
        except Exception as e:
            logger.error(f"Error detecting objects: {e}")
            return {'object_count': 0, 'objects': []}
    
    def get_visual_debug_frame(self, vision_data: Dict) -> np.ndarray:
        """Get a debug frame with visualizations"""
        if not vision_data.get('frame_available', False):
            # Create a blank frame
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(frame, "No Camera", (200, 240), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            return frame
        
        frame = vision_data['frame'].copy()
        
        # Draw motion information
        motion_level = vision_data.get('motion_level', 0)
        cv2.putText(frame, f"Motion: {motion_level:.1f}%", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Draw hand information
        if vision_data.get('hand_detected', False):
            hand_count = vision_data.get('hand_count', 0)
            cv2.putText(frame, f"Hands: {hand_count}", 
                       (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
            
            # Draw hand positions
            for hand in vision_data.get('hand_positions', []):
                center = hand['center']
                cv2.circle(frame, center, 20, (255, 0, 0), 2)
                cv2.putText(frame, "Hand", (center[0] - 20, center[1] - 25),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
        
        # Draw object information
        object_count = vision_data.get('object_count', 0)
        cv2.putText(frame, f"Objects: {object_count}", 
                   (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        return frame
    
    def _get_dummy_data(self) -> Dict:
        """Get dummy data when camera is not available"""
        return {
            'frame_available': False,
            'motion_level': 0,
            'motion_detected': False,
            'hand_detected': False,
            'hand_count': 0,
            'hand_positions': [],
            'object_count': 0,
            'objects': [],
            'frame': None,
            'frame_shape': (480, 640, 3)
        }
    
    def get_statistics(self) -> Dict:
        """Get vision system statistics"""
        return {
            'camera_available': self.cap is not None,
            'frame_size': f"{self.frame_width}x{self.frame_height}",
            'motion_history_size': len(self.motion_history),
            'hand_detection_enabled': self.hands is not None,
            'average_motion_level': np.mean([h['motion_level'] for h in self.motion_history]) if self.motion_history else 0
        }
    
    def cleanup(self):
        """Clean up resources"""
        logger.info("Cleaning up vision system")
        
        if self.cap:
            self.cap.release()
        
        if self.hands:
            self.hands.close()
        
        cv2.destroyAllWindows()