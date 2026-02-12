#!/usr/bin/env python3
"""
Basic tests for Artificial Cat Project
"""

import pytest
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from cat_ai.brain import CatBrain, BehaviorRule
from cat_ai.emotions import EmotionSystem, Emotion
from utils.config import ConfigManager

class TestBehaviorRule:
    """Test BehaviorRule class"""
    
    def test_rule_creation(self):
        """Test creating a behavior rule"""
        rule = BehaviorRule("energy < 20", "sleep", priority=10)
        assert rule.condition == "energy < 20"
        assert rule.action == "sleep"
        assert rule.priority == 10
        assert rule.usage_count == 0
    
    def test_rule_evaluation(self):
        """Test rule evaluation"""
        rule = BehaviorRule("energy < 20", "sleep")
        
        # Test with matching condition
        inputs = {}
        state = {'energy': 15}
        assert rule.evaluate(inputs, state) == True
        
        # Test with non-matching condition
        state = {'energy': 50}
        assert rule.evaluate(inputs, state) == False

class TestEmotionSystem:
    """Test EmotionSystem class"""
    
    def setup_method(self):
        """Setup test environment"""
        self.config = ConfigManager()
        self.emotion_system = EmotionSystem(self.config)
    
    def test_emotion_initialization(self):
        """Test emotion system initialization"""
        assert self.emotion_system.current_emotion == Emotion.NEUTRAL
        assert 0.1 <= self.emotion_system.emotion_intensity <= 0.5
    
    def test_emotion_update(self):
        """Test emotion update"""
        state = {'energy': 10, 'hunger': 90, 'happiness': 20}
        inputs = {}
        
        self.emotion_system.update(state, inputs)
        
        # Should be sleepy due to low energy
        assert self.emotion_system.current_emotion in [Emotion.SLEEPY, Emotion.HUNGRY]
    
    def test_emotion_color(self):
        """Test emotion color retrieval"""
        color = self.emotion_system.get_emotion_color()
        assert len(color) == 3  # RGB tuple
        assert all(0 <= c <= 255 for c in color)

class TestCatBrain:
    """Test CatBrain class"""
    
    def setup_method(self):
        """Setup test environment"""
        self.config = ConfigManager()
        self.brain = CatBrain(self.config)
    
    def test_brain_initialization(self):
        """Test brain initialization"""
        assert len(self.brain.behavior_rules) > 0
        assert len(self.brain.memory) == 0
        assert self.brain.decision_history == []
    
    def test_decision_making(self):
        """Test decision making"""
        inputs = {
            'audio_level': 80,
            'motion_level': 50,
            'time': 1000
        }
        state = {
            'energy': 100,
            'hunger': 50,
            'happiness': 70,
            'last_interaction': 950
        }
        
        decision = self.brain.process(inputs, state)
        
        assert decision is not None
        assert hasattr(decision, 'action')
        assert hasattr(decision, 'intensity')
    
    def test_memory_storage(self):
        """Test memory storage"""
        inputs = {'test': 1}
        state = {'test': 2}
        
        initial_memory_size = len(self.brain.memory)
        self.brain.process(inputs, state)
        
        assert len(self.brain.memory) == initial_memory_size + 1

def test_config_loading():
    """Test configuration loading"""
    config = ConfigManager()
    
    # Test basic properties
    assert config.cat_name == "Whiskers"
    assert config.display_width == 800
    assert config.display_height == 600
    assert config.fps == 30
    
    # Test get method
    assert config.get('cat.name') == "Whiskers"
    assert config.get('nonexistent.key', 'default') == 'default'

if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])