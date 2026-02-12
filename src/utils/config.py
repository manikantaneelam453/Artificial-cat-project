import yaml
import os
from dataclasses import dataclass
from pathlib import Path
from loguru import logger

@dataclass
class CatConfig:
    """Cat configuration data class"""
    name: str = "Whiskers"
    breed: str = "Virtual Tabby"
    age: int = 2
    playfulness: float = 0.7
    curiosity: float = 0.8
    laziness: float = 0.3
    social: float = 0.6

@dataclass
class DisplayConfig:
    """Display configuration data class"""
    width: int = 800
    height: int = 600
    fps: int = 30
    fullscreen: bool = False

@dataclass  
class SensorConfig:
    """Sensor configuration data class"""
    camera_index: int = 0
    motion_threshold: int = 1000
    sound_threshold: int = 70
    enable_vision: bool = True
    enable_audio: bool = True

@dataclass
class AIConfig:
    """AI configuration data class"""
    decision_interval: float = 0.5  # seconds
    learning_enabled: bool = True
    memory_size: int = 1000
    exploration_rate: float = 0.3

class ConfigManager:
    """Configuration manager for the entire project"""
    
    def __init__(self, config_path="config.yaml"):
        self.config_path = Path(config_path)
        self.default_config = self._get_default_config()
        self.config = self._load_config()
        
        # Initialize dataclasses
        self.cat_config = CatConfig(**self.config.get('cat', {}))
        self.display_config = DisplayConfig(**self.config.get('display', {}))
        self.sensor_config = SensorConfig(**self.config.get('sensors', {}))
        self.ai_config = AIConfig(**self.config.get('ai', {}))
        
        logger.info(f"Configuration loaded from {config_path}")
    
    def _get_default_config(self):
        """Get default configuration"""
        return {
            'cat': {
                'name': 'Whiskers',
                'breed': 'Virtual Tabby',
                'age': 2,
                'playfulness': 0.7,
                'curiosity': 0.8,
                'laziness': 0.3,
                'social': 0.6
            },
            'display': {
                'width': 800,
                'height': 600,
                'fps': 30,
                'fullscreen': False
            },
            'sensors': {
                'camera_index': 0,
                'motion_threshold': 1000,
                'sound_threshold': 70,
                'enable_vision': True,
                'enable_audio': True
            },
            'ai': {
                'decision_interval': 0.5,
                'learning_enabled': True,
                'memory_size': 1000,
                'exploration_rate': 0.3
            },
            'audio': {
                'volume': 0.7,
                'enabled': True
            },
            'learning': {
                'enabled': True,
                'save_interval': 10
            }
        }
    
    def _load_config(self):
        """Load configuration from file or create default"""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    loaded_config = yaml.safe_load(f)
                
                # Merge with defaults
                config = self._merge_configs(self.default_config, loaded_config)
                logger.info(f"Configuration loaded from {self.config_path}")
                
            except Exception as e:
                logger.warning(f"Error loading config: {e}, using defaults")
                config = self.default_config
        else:
            logger.info("No config file found, creating default")
            config = self.default_config
            self._save_config(config)
        
        return config
    
    def _merge_configs(self, default, user):
        """Merge default and user configurations"""
        if not user:
            return default
        
        merged = default.copy()
        
        for key, value in user.items():
            if key in merged and isinstance(value, dict) and isinstance(merged[key], dict):
                merged[key] = self._merge_configs(merged[key], value)
            else:
                merged[key] = value
        
        return merged
    
    def _save_config(self, config):
        """Save configuration to file"""
        try:
            with open(self.config_path, 'w') as f:
                yaml.dump(config, f, default_flow_style=False)
            logger.info(f"Configuration saved to {self.config_path}")
        except Exception as e:
            logger.error(f"Error saving config: {e}")
    
    def save(self):
        """Save current configuration"""
        config_dict = {
            'cat': self.cat_config.__dict__,
            'display': self.display_config.__dict__,
            'sensors': self.sensor_config.__dict__,
            'ai': self.ai_config.__dict__
        }
        self._save_config(config_dict)
    
    def get(self, key, default=None):
        """Get configuration value by key path"""
        keys = key.split('.')
        value = self.config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def set(self, key, value):
        """Set configuration value by key path"""
        keys = key.split('.')
        config = self.config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
        self._save_config(self.config)
    
    # Property accessors for convenience
    @property
    def cat_name(self):
        return self.cat_config.name
    
    @property
    def display_width(self):
        return self.display_config.width
    
    @property
    def display_height(self):
        return self.display_config.height
    
    @property
    def fps(self):
        return self.display_config.fps