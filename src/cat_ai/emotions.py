import random
import time
from dataclasses import dataclass
from typing import Dict, Tuple, List
from enum import Enum
from loguru import logger

class Emotion(Enum):
    """Emotion states for the artificial cat"""
    HAPPY = "happy"
    SAD = "sad"
    ANGRY = "angry"
    SCARED = "scared"
    CURIOUS = "curious"
    SLEEPY = "sleepy"
    HUNGRY = "hungry"
    PLAYFUL = "playful"
    NEUTRAL = "neutral"
    AFFECTIONATE = "affectionate"

@dataclass
class EmotionProperties:
    """Properties associated with each emotion"""
    color: Tuple[int, int, int]  # RGB color for display
    sound_profile: List[str]     # Types of sounds to make
    movement_style: str          # How the cat moves
    base_intensity: float        # Base intensity level
    decay_rate: float            # How quickly emotion fades

class EmotionSystem:
    """Manages the emotional state of the artificial cat"""
    
    # Emotion properties mapping
    EMOTION_PROPERTIES = {
        Emotion.HAPPY: EmotionProperties(
            color=(255, 255, 0),      # Yellow
            sound_profile=["purr", "happy_meow"],
            movement_style="bouncy",
            base_intensity=0.7,
            decay_rate=0.05
        ),
        Emotion.SAD: EmotionProperties(
            color=(100, 100, 255),    # Blue
            sound_profile=["sad_meow", "whimper"],
            movement_style="slow",
            base_intensity=0.6,
            decay_rate=0.03
        ),
        Emotion.ANGRY: EmotionProperties(
            color=(255, 50, 50),      # Red
            sound_profile=["hiss", "growl"],
            movement_style="jerky",
            base_intensity=0.9,
            decay_rate=0.1
        ),
        Emotion.SCARED: EmotionProperties(
            color=(150, 150, 255),    # Light blue
            sound_profile=["scared_meow", "yelp"],
            movement_style="skittish",
            base_intensity=0.8,
            decay_rate=0.08
        ),
        Emotion.CURIOUS: EmotionProperties(
            color=(0, 255, 0),        # Green
            sound_profile=["curious_meow", "chirp"],
            movement_style="stealthy",
            base_intensity=0.5,
            decay_rate=0.06
        ),
        Emotion.SLEEPY: EmotionProperties(
            color=(150, 200, 255),    # Light blue
            sound_profile=["snore", "sleepy_meow"],
            movement_style="drowsy",
            base_intensity=0.4,
            decay_rate=0.02
        ),
        Emotion.HUNGRY: EmotionProperties(
            color=(255, 165, 0),      # Orange
            sound_profile=["hungry_meow", "begging"],
            movement_style="restless",
            base_intensity=0.8,
            decay_rate=0.04
        ),
        Emotion.PLAYFUL: EmotionProperties(
            color=(255, 105, 180),    # Pink
            sound_profile=["playful_meow", "chatter"],
            movement_style="energetic",
            base_intensity=0.7,
            decay_rate=0.07
        ),
        Emotion.NEUTRAL: EmotionProperties(
            color=(200, 200, 200),    # Gray
            sound_profile=["normal_meow"],
            movement_style="calm",
            base_intensity=0.3,
            decay_rate=0.01
        ),
        Emotion.AFFECTIONATE: EmotionProperties(
            color=(255, 192, 203),    # Light pink
            sound_profile=["purr", "love_meow"],
            movement_style="rubbing",
            base_intensity=0.6,
            decay_rate=0.05
        )
    }
    
    def __init__(self, config):
        self.config = config
        self.current_emotion = Emotion.NEUTRAL
        self.emotion_intensity = 0.3
        self.emotion_history = []
        self.last_update_time = time.time()
        self.emotion_triggers = self._create_emotion_triggers()
        
        logger.info("Emotion system initialized")
    
    def _create_emotion_triggers(self) -> Dict:
        """Create triggers for emotion changes"""
        return {
            # State-based triggers
            'low_energy': {
                'condition': lambda s: s['energy'] < 20,
                'emotion': Emotion.SLEEPY,
                'intensity': 0.9
            },
            'high_hunger': {
                'condition': lambda s: s['hunger'] > 80,
                'emotion': Emotion.HUNGRY,
                'intensity': 0.8
            },
            'low_happiness': {
                'condition': lambda s: s['happiness'] < 30,
                'emotion': Emotion.SAD,
                'intensity': 0.7
            },
            'high_happiness': {
                'condition': lambda s: s['happiness'] > 80,
                'emotion': Emotion.HAPPY,
                'intensity': 0.8
            },
            'high_curiosity': {
                'condition': lambda s: s['curiosity'] > 70,
                'emotion': Emotion.CURIOUS,
                'intensity': 0.6
            },
            
            # Input-based triggers
            'loud_sound': {
                'condition': lambda i: i.get('audio_level', 0) > 80,
                'emotion': Emotion.SCARED,
                'intensity': 0.9
            },
            'sudden_movement': {
                'condition': lambda i: i.get('motion_level', 0) > 90,
                'emotion': Emotion.SCARED,
                'intensity': 0.7
            },
            'hand_detected': {
                'condition': lambda i: i.get('hand_detected', False),
                'emotion': Emotion.CURIOUS,
                'intensity': 0.5
            },
            'petting_detected': {
                'condition': lambda i: i.get('petting', False),
                'emotion': Emotion.AFFECTIONATE,
                'intensity': 0.8
            },
            'long_idle': {
                'condition': lambda i: i.get('idle_time', 0) > 300,
                'emotion': Emotion.SAD,
                'intensity': 0.6
            }
        }
    
    def update(self, state: Dict, inputs: Dict):
        """Update emotion based on current state and inputs"""
        current_time = time.time()
        time_delta = current_time - self.last_update_time
        
        # Check triggers
        new_emotion = None
        max_intensity = 0
        
        # Check state-based triggers
        for trigger_name, trigger in self.emotion_triggers.items():
            if 'condition' in trigger:
                try:
                    if 'state' in trigger_name or trigger_name in ['low_energy', 'high_hunger', 'low_happiness', 'high_happiness', 'high_curiosity']:
                        if trigger['condition'](state):
                            if trigger['intensity'] > max_intensity:
                                new_emotion = trigger['emotion']
                                max_intensity = trigger['intensity']
                    
                    elif trigger['condition'](inputs):
                        if trigger['intensity'] > max_intensity:
                            new_emotion = trigger['emotion']
                            max_intensity = trigger['intensity']
                
                except Exception as e:
                    logger.warning(f"Error evaluating trigger {trigger_name}: {e}")
        
        # Apply emotion change if triggered
        if new_emotion and max_intensity > self.emotion_intensity:
            self.current_emotion = new_emotion
            self.emotion_intensity = max_intensity
            
            # Log emotion change
            logger.info(f"Emotion changed to {new_emotion.value} (intensity: {max_intensity:.2f})")
        
        else:
            # Gradually decay current emotion
            properties = self.EMOTION_PROPERTIES[self.current_emotion]
            decay_amount = properties.decay_rate * time_delta
            
            if self.current_emotion != Emotion.NEUTRAL:
                self.emotion_intensity = max(0.1, self.emotion_intensity - decay_amount)
                
                # If intensity gets too low, revert to neutral
                if self.emotion_intensity < 0.2:
                    self.current_emotion = Emotion.NEUTRAL
                    self.emotion_intensity = 0.3
        
        # Store in history
        self.emotion_history.append({
            'emotion': self.current_emotion.value,
            'intensity': self.emotion_intensity,
            'timestamp': current_time
        })
        
        # Keep only recent history
        if len(self.emotion_history) > 1000:
            self.emotion_history = self.emotion_history[-1000:]
        
        self.last_update_time = current_time
    
    def get_emotion_color(self) -> Tuple[int, int, int]:
        """Get color representing current emotion"""
        properties = self.EMOTION_PROPERTIES[self.current_emotion]
        base_color = properties.color
        
        # Adjust color based on intensity
        intensity_factor = self.emotion_intensity
        adjusted_color = (
            int(base_color[0] * intensity_factor),
            int(base_color[1] * intensity_factor),
            int(base_color[2] * intensity_factor)
        )
        
        return adjusted_color
    
    def get_sound_type(self) -> str:
        """Get appropriate sound type for current emotion"""
        properties = self.EMOTION_PROPERTIES[self.current_emotion]
        
        if properties.sound_profile:
            # Weighted random choice based on intensity
            if random.random() < self.emotion_intensity:
                return random.choice(properties.sound_profile)
        
        return "normal_meow"
    
    def get_movement_style(self) -> str:
        """Get movement style for current emotion"""
        properties = self.EMOTION_PROPERTIES[self.current_emotion]
        return properties.movement_style
    
    def get_emotion_display_text(self) -> str:
        """Get text representation of current emotion"""
        emotion_text = self.current_emotion.value.title()
        
        # Add intensity descriptor
        if self.emotion_intensity > 0.8:
            intensity_desc = "Very "
        elif self.emotion_intensity > 0.6:
            intensity_desc = ""
        elif self.emotion_intensity > 0.4:
            intensity_desc = "Slightly "
        else:
            intensity_desc = "Mildly "
        
        return f"{intensity_desc}{emotion_text}"
    
    def trigger_emotion(self, emotion: Emotion, intensity: float = 0.7, duration: float = 10.0):
        """Manually trigger an emotion"""
        self.current_emotion = emotion
        self.emotion_intensity = min(1.0, max(0.1, intensity))
        
        logger.info(f"Emotion manually triggered: {emotion.value} (intensity: {intensity})")
        
        # Schedule return to normal
        if duration > 0:
            # This would require a callback system
            pass
    
    def get_emotional_state(self) -> Dict:
        """Get complete emotional state"""
        return {
            'emotion': self.current_emotion.value,
            'intensity': self.emotion_intensity,
            'color': self.get_emotion_color(),
            'sound_type': self.get_sound_type(),
            'movement_style': self.get_movement_style(),
            'display_text': self.get_emotion_display_text()
        }
    
    def get_emotion_history_stats(self, time_window: float = 3600) -> Dict:
        """Get statistics about emotion history within time window"""
        current_time = time.time()
        cutoff_time = current_time - time_window
        
        recent_emotions = [
            entry for entry in self.emotion_history
            if entry['timestamp'] > cutoff_time
        ]
        
        if not recent_emotions:
            return {}
        
        # Count emotions
        emotion_counts = {}
        total_intensity = 0
        
        for entry in recent_emotions:
            emotion = entry['emotion']
            if emotion not in emotion_counts:
                emotion_counts[emotion] = 0
            emotion_counts[emotion] += 1
            total_intensity += entry['intensity']
        
        # Calculate percentages
        total_entries = len(recent_emotions)
        emotion_percentages = {
            emotion: (count / total_entries) * 100
            for emotion, count in emotion_counts.items()
        }
        
        avg_intensity = total_intensity / total_entries
        
        return {
            'time_window': time_window,
            'total_entries': total_entries,
            'emotion_distribution': emotion_percentages,
            'average_intensity': avg_intensity,
            'dominant_emotion': max(emotion_counts, key=emotion_counts.get)
        }