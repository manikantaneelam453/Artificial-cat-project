import random
import time
from dataclasses import dataclass
from typing import Dict, List, Any, Optional
from loguru import logger

@dataclass
class Decision:
    """Data class for AI decisions"""
    action: str
    target: Optional[Any] = None
    intensity: float = 1.0
    duration: float = 0.0
    emotion: str = "neutral"

class BehaviorRule:
    """Represents a behavior rule"""
    
    def __init__(self, condition: str, action: str, priority: int = 1):
        self.condition = condition
        self.action = action
        self.priority = priority
        self.last_used = 0
        self.usage_count = 0
    
    def evaluate(self, inputs: Dict, state: Dict) -> bool:
        """Evaluate if this rule should trigger"""
        try:
            # Simple condition evaluation
            # In a real implementation, use a proper condition parser
            conditions = self.condition.lower().split(' and ')
            
            for condition in conditions:
                if not self._eval_single_condition(condition.strip(), inputs, state):
                    return False
            
            return True
            
        except Exception as e:
            logger.warning(f"Error evaluating condition {self.condition}: {e}")
            return False
    
    def _eval_single_condition(self, condition: str, inputs: Dict, state: Dict) -> bool:
        """Evaluate a single condition"""
        # Parse condition
        if '>' in condition:
            var, value = condition.split('>')
            var = var.strip()
            value = float(value.strip())
            
            if var in state:
                return state[var] > value
            elif var in inputs:
                return float(inputs[var]) > value
        
        elif '<' in condition:
            var, value = condition.split('<')
            var = var.strip()
            value = float(value.strip())
            
            if var in state:
                return state[var] < value
            elif var in inputs:
                return float(inputs[var]) < value
        
        elif '==' in condition:
            var, value = condition.split('==')
            var = var.strip()
            value = value.strip().strip("'\"")
            
            if var in state:
                return str(state[var]) == value
            elif var in inputs:
                return str(inputs[var]) == value
        
        elif '!=' in condition:
            var, value = condition.split('!=')
            var = var.strip()
            value = value.strip().strip("'\"")
            
            if var in state:
                return str(state[var]) != value
            elif var in inputs:
                return str(inputs[var]) != value
        
        elif ' in ' in condition:
            var, value = condition.split(' in ')
            var = var.strip()
            value = value.strip()
            
            if var in inputs:
                return value in str(inputs[var])
        
        # Boolean conditions
        elif condition in ['true', 'false']:
            return condition == 'true'
        
        # Direct state access
        elif condition in state:
            return bool(state[condition])
        elif condition in inputs:
            return bool(inputs[condition])
        
        return False

class CatBrain:
    """Main AI brain for the artificial cat"""
    
    def __init__(self, config):
        self.config = config
        self.memory = []
        self.behavior_rules = self._create_default_rules()
        self.decision_history = []
        self.last_decision_time = 0
        self.learning_module = LearningModule(config) if config.ai_config.learning_enabled else None
        
        logger.info("AI Brain initialized")
    
    def _create_default_rules(self) -> List[BehaviorRule]:
        """Create default behavior rules"""
        rules = [
            # High priority rules
            BehaviorRule("energy < 20", "sleep", priority=10),
            BehaviorRule("hunger > 80", "beg", priority=10),
            BehaviorRule("loud_sound and curiosity > 50", "investigate", priority=9),
            BehaviorRule("hand_detected and social > 40", "approach", priority=8),
            
            # Medium priority rules
            BehaviorRule("motion_detected and energy > 30", "chase", priority=7),
            BehaviorRule("idle_time > 300", "meow", priority=6),
            BehaviorRule("happiness > 80", "play", priority=6),
            BehaviorRule("happiness < 30", "hide", priority=6),
            
            # Low priority rules
            BehaviorRule("time_since_last_meal > 3600", "beg", priority=5),
            BehaviorRule("boredom > 70", "explore", priority=4),
            BehaviorRule("default", "idle", priority=1)
        ]
        
        return rules
    
    def process(self, inputs: Dict, state: Dict) -> Decision:
        """Process inputs and state to make a decision"""
        current_time = time.time()
        
        # Check if it's time to make a new decision
        if current_time - self.last_decision_time < self.config.ai_config.decision_interval:
            # Return previous decision
            if self.decision_history:
                return self.decision_history[-1]
        
        # Update inputs with derived values
        inputs = self._augment_inputs(inputs, state)
        
        # Get matching rules
        matching_rules = []
        for rule in self.behavior_rules:
            if rule.evaluate(inputs, state):
                matching_rules.append(rule)
        
        # Select best rule
        if matching_rules:
            # Sort by priority (highest first)
            matching_rules.sort(key=lambda r: r.priority, reverse=True)
            
            # Filter rules with same highest priority
            highest_priority = matching_rules[0].priority
            candidate_rules = [r for r in matching_rules if r.priority == highest_priority]
            
            # Apply exploration (sometimes choose random from candidates)
            if random.random() < self.config.ai_config.exploration_rate and len(candidate_rules) > 1:
                selected_rule = random.choice(candidate_rules)
            else:
                selected_rule = candidate_rules[0]
            
            # Update rule usage
            selected_rule.last_used = current_time
            selected_rule.usage_count += 1
            
            # Create decision
            decision = self._create_decision(selected_rule.action, inputs, state)
            
        else:
            # Default decision
            decision = Decision(action="idle", intensity=0.5)
        
        # Store in history
        self.decision_history.append(decision)
        if len(self.decision_history) > 100:
            self.decision_history.pop(0)
        
        # Store in memory
        memory_entry = {
            'timestamp': current_time,
            'inputs': inputs.copy(),
            'state': state.copy(),
            'decision': decision.action,
            'intensity': decision.intensity
        }
        self.memory.append(memory_entry)
        if len(self.memory) > self.config.ai_config.memory_size:
            self.memory.pop(0)
        
        # Update learning module
        if self.learning_module:
            self.learning_module.record_experience(inputs, state, decision)
        
        self.last_decision_time = current_time
        
        logger.debug(f"Decision made: {decision.action} (intensity: {decision.intensity})")
        
        return decision
    
    def _augment_inputs(self, inputs: Dict, state: Dict) -> Dict:
        """Augment inputs with derived values"""
        augmented = inputs.copy()
        
        # Calculate derived values
        current_time = time.time()
        
        # Idle time
        if 'last_interaction' in state:
            augmented['idle_time'] = current_time - state['last_interaction']
        else:
            augmented['idle_time'] = current_time
        
        # Time since last meal
        if 'last_meal_time' in state:
            augmented['time_since_last_meal'] = current_time - state['last_meal_time']
        else:
            augmented['time_since_last_meal'] = 3600  # Default 1 hour
        
        # Boredom score
        augmented['boredom'] = min(100, augmented['idle_time'] / 10)
        
        # Loud sound detection
        if 'audio_level' in inputs:
            augmented['loud_sound'] = inputs['audio_level'] > self.config.sensor_config.sound_threshold
        
        # Motion detection
        if 'motion_level' in inputs:
            augmented['motion_detected'] = inputs['motion_level'] > self.config.sensor_config.motion_threshold
        
        return augmented
    
    def _create_decision(self, action: str, inputs: Dict, state: Dict) -> Decision:
        """Create a decision object with appropriate parameters"""
        
        decision_map = {
            'sleep': Decision(action='sleep', intensity=0.8, duration=30.0, emotion='sleepy'),
            'beg': Decision(action='meow', intensity=0.9, duration=5.0, emotion='hungry'),
            'investigate': Decision(action='approach', intensity=0.7, duration=10.0, emotion='curious'),
            'approach': Decision(action='approach', intensity=0.6, duration=8.0, emotion='friendly'),
            'chase': Decision(action='chase', intensity=0.9, duration=15.0, emotion='playful'),
            'meow': Decision(action='meow', intensity=0.5, duration=2.0, emotion='neutral'),
            'play': Decision(action='play', intensity=0.8, duration=20.0, emotion='happy'),
            'hide': Decision(action='hide', intensity=0.3, duration=60.0, emotion='scared'),
            'explore': Decision(action='wander', intensity=0.4, duration=30.0, emotion='curious'),
            'idle': Decision(action='idle', intensity=0.1, duration=5.0, emotion='neutral')
        }
        
        if action in decision_map:
            decision = decision_map[action]
            
            # Adjust intensity based on state
            if action == 'sleep' and state['energy'] < 10:
                decision.intensity = 1.0
            elif action == 'beg' and state['hunger'] > 90:
                decision.intensity = 1.0
            elif action == 'play' and state['happiness'] > 90:
                decision.intensity = 1.0
            
            return decision
        else:
            return Decision(action=action, intensity=0.5)
    
    def add_rule(self, condition: str, action: str, priority: int = 5):
        """Add a new behavior rule"""
        new_rule = BehaviorRule(condition, action, priority)
        self.behavior_rules.append(new_rule)
        
        # Sort rules by priority
        self.behavior_rules.sort(key=lambda r: r.priority, reverse=True)
        
        logger.info(f"Added new rule: {condition} -> {action} (priority: {priority})")
    
    def get_statistics(self) -> Dict:
        """Get brain statistics"""
        return {
            'total_decisions': len(self.memory),
            'rule_usage': {rule.action: rule.usage_count for rule in self.behavior_rules},
            'memory_size': len(self.memory),
            'learning_enabled': self.learning_module is not None
        }

class LearningModule:
    """Simple learning module for behavior adaptation"""
    
    def __init__(self, config):
        self.config = config
        self.experiences = []
        self.reward_history = []
        
        logger.info("Learning module initialized")
    
    def record_experience(self, inputs: Dict, state: Dict, decision: Decision):
        """Record an experience for learning"""
        experience = {
            'inputs': inputs.copy(),
            'state': state.copy(),
            'decision': decision.action,
            'timestamp': time.time()
        }
        self.experiences.append(experience)
        
        # Keep only recent experiences
        if len(self.experiences) > 1000:
            self.experiences = self.experiences[-1000:]
    
    def calculate_reward(self, old_state: Dict, new_state: Dict) -> float:
        """Calculate reward for state transition"""
        reward = 0
        
        # Positive rewards
        if new_state['happiness'] > old_state['happiness']:
            reward += 1
        if new_state['energy'] > old_state['energy']:
            reward += 0.5
        if new_state['hunger'] < old_state['hunger']:
            reward += 0.5
        
        # Negative rewards
        if new_state['happiness'] < old_state['happiness']:
            reward -= 1
        if new_state['energy'] < old_state['energy']:
            reward -= 0.3
        
        return reward
    
    def update_policy(self):
        """Update behavior based on learned experiences"""
        if len(self.experiences) < 100:
            return
        
        # Simple learning: adjust rule priorities based on success
        # This is a placeholder for more sophisticated learning
        logger.debug("Learning module updating policy (placeholder)")