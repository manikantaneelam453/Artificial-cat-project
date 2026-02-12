import pygame
import sys
import yaml
import time
import cv2
from pathlib import Path
from loguru import logger

# Custom imports
from cat_ai.brain import CatBrain
from cat_ai.emotions import EmotionSystem
from sensors.vision import VisionSystem
from sensors.audio import AudioSystem
from output.graphics import GraphicsEngine
from output.sounds import SoundEngine
from utils.config import ConfigManager
from utils.logger import setup_logging
from auth import AuthenticationSystem
from security.access_control import AccessControlSystem, Permission

class ArtificialCatApp:
    def __init__(self, config_path="config.yaml"):
        """Initialize the Artificial Cat application"""
        # Setup logging
        setup_logging()
        logger.info("Initializing Artificial Cat Project")
        
        # Load configuration
        self.config = ConfigManager(config_path)
        
        # Initialize pygame
        pygame.init()
        pygame.display.set_caption(f"Artificial Cat - {self.config.cat_name}")
        
        # Set up display
        self.screen_width = self.config.display_width
        self.screen_height = self.config.display_height
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        self.clock = pygame.time.Clock()
        self.fps = self.config.fps
        
        # Initialize systems
        self.init_systems()
        
        # Cat state
        self.running = True
        self.paused = False
        self.debug_mode = False
        
        # Authentication state
        self.require_authentication = self.config.get('auth.enabled', True)
        self.notification = None
        
        logger.success("Application initialized successfully")
    
    def init_systems(self):
        """Initialize all subsystem components"""
        try:
            # Core AI systems
            self.brain = CatBrain(self.config)
            self.emotions = EmotionSystem(self.config)
            
            # Input systems
            self.vision = VisionSystem(self.config)
            self.audio = AudioSystem(self.config)
            
            # Output systems
            self.graphics = GraphicsEngine(self.screen, self.config)
            self.sounds = SoundEngine(self.config)
            
            # Authentication systems
            self.auth_system = AuthenticationSystem(self.config)
            self.access_control = AccessControlSystem()
            
            # Load user roles
            self.load_user_roles()
            
            # State tracking
            self.state = {
                'energy': 100,
                'hunger': 50,
                'happiness': 70,
                'curiosity': 60,
                'last_interaction': 0,
                'position': [self.screen_width // 2, self.screen_height // 2],
                'favorite_activities': []
            }
            
            # Auth UI placeholder
            self.auth_ui = type('AuthUI', (), {'show_authentication_prompt': lambda: None})()
            
            logger.info("All systems initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize systems: {e}")
            sys.exit(1)
    
    def load_user_roles(self):
        """Load user roles from configuration"""
        # Assign default roles based on user database
        for user_id in self.auth_system.user_manager.users:
            user = self.auth_system.user_manager.get_user(user_id)
            if user:
                self.access_control.assign_role(user_id, user.role.value)
    
    def handle_events(self):
        """Handle pygame events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            elif event.type == pygame.KEYDOWN:
                self.handle_keydown(event)
            
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self.handle_mouse_click(event)
            
            elif event.type == pygame.USEREVENT + 1:
                # Custom event for periodic updates
                self.update_state_periodic()
    
    def handle_keydown(self, event):
        """Handle keyboard input"""
        # Authentication shortcut
        if event.key == pygame.K_a and pygame.key.get_mods() & pygame.KMOD_CTRL:
            self.toggle_authentication()
        
        # Admin panel
        elif event.key == pygame.K_p and pygame.key.get_mods() & pygame.KMOD_CTRL:
            if self.check_permission(Permission.SYSTEM_CONTROL):
                self.show_admin_panel()
        
        # Other keys
        elif event.key == pygame.K_ESCAPE:
            self.running = False
        elif event.key == pygame.K_SPACE:
            self.paused = not self.paused
        elif event.key == pygame.K_d:
            self.debug_mode = not self.debug_mode
        elif event.key == pygame.K_f:
            if self.check_permission(Permission.FEED_CAT):
                self.state['hunger'] = min(100, self.state['hunger'] + 20)
        elif event.key == pygame.K_s:
            if self.check_permission(Permission.PLAY_SOUNDS):
                self.sounds.play_random_meow()
    
    def handle_mouse_click(self, event):
        """Handle mouse clicks"""
        # Check authentication before allowing interaction
        if self.require_authentication and not self.auth_system.is_authenticated:
            self.show_authentication_prompt()
            return
        
        mouse_pos = pygame.mouse.get_pos()
        
        # Check if clicked on cat
        cat_rect = self.graphics.get_cat_rect()
        if cat_rect.collidepoint(mouse_pos):
            # Check permission to pet cat
            if self.check_permission(Permission.PET_CAT):
                self.state['happiness'] = min(100, self.state['happiness'] + 15)
                self.sounds.play_purr()
                logger.info("Cat was petted!")
            else:
                logger.warning("User doesn't have permission to pet cat")
                self.show_notification("You don't have permission to pet the cat")
    
    def capture_inputs(self):
        """Capture data from all input systems"""
        inputs = {
            'vision': self.vision.capture(),
            'audio': self.audio.capture(),
            'mouse': pygame.mouse.get_pos(),
            'keyboard': pygame.key.get_pressed(),
            'time': time.time()
        }
        
        # Add authentication data if camera is available
        if inputs['vision'].get('frame_available', False):
            frame = inputs['vision']['frame']
            
            # Perform authentication if required
            if self.require_authentication and not self.auth_system.is_authenticated:
                auth_result = self.auth_system.authenticate(frame)
                
                if auth_result['success']:
                    self.on_authentication_success(auth_result)
                else:
                    self.on_authentication_failure(auth_result)
            
            # Add face recognition data to inputs
            recognized_faces = self.auth_system.face_recognition.recognize_face(frame)
            inputs['faces'] = recognized_faces
        
        return inputs
    
    def on_authentication_success(self, auth_result):
        """Handle successful authentication"""
        user = auth_result['user']
        logger.info(f"Authentication successful: {user.username}")
        
        # Update cat behavior based on user
        self.adjust_cat_behavior_for_user(user)
        
        # Show welcome message
        self.show_notification(f"Welcome, {user.username}!")
    
    def on_authentication_failure(self, auth_result):
        """Handle authentication failure"""
        logger.warning(f"Authentication failed: {auth_result['message']}")
        
        # Show error message
        self.show_notification(f"Authentication failed: {auth_result['message']}")
    
    def adjust_cat_behavior_for_user(self, user):
        """Adjust cat behavior based on user preferences"""
        preferences = user.preferences
        
        # Adjust personality based on user preferences
        if 'preferred_cat_personality' in preferences:
            personality = preferences['preferred_cat_personality']
            self.brain.personality = personality
        
        # Set favorite interactions
        if 'favorite_activities' in preferences:
            self.state['favorite_activities'] = preferences['favorite_activities']
    
    def check_permission(self, permission):
        """Check if current user has permission"""
        if not self.require_authentication:
            return True
        
        if not self.auth_system.is_authenticated:
            return False
        
        current_user = self.auth_system.user_manager.get_current_user()
        if not current_user:
            return False
        
        return self.access_control.check_permission(current_user.user_id, permission)
    
    def show_authentication_prompt(self):
        """Show authentication prompt"""
        self.show_notification("Authentication required. Please look at the camera.")
        
        # You could also show a dedicated authentication UI here
        self.auth_ui.show_authentication_prompt()
    
    def show_admin_panel(self):
        """Show admin panel"""
        if not self.check_permission(Permission.SYSTEM_CONTROL):
            self.show_notification("Access denied: Admin privileges required")
            return
        
        # Create admin panel surface
        admin_surface = pygame.Surface((800, 600))
        admin_surface.fill((40, 44, 52))
        
        # Draw admin panel title
        title_font = pygame.font.SysFont('Arial', 32, bold=True)
        title = title_font.render("ADMIN PANEL", True, (255, 255, 255))
        admin_surface.blit(title, (20, 20))
        
        # Get authentication stats
        stats = self.auth_system.get_performance_stats()
        
        # Display stats
        font = pygame.font.SysFont('Arial', 18)
        y_offset = 80
        
        for category, data in stats.items():
            category_text = font.render(f"{category.upper()}:", True, (100, 200, 255))
            admin_surface.blit(category_text, (20, y_offset))
            y_offset += 30
            
            for key, value in data.items():
                stat_text = font.render(f"  {key}: {value}", True, (200, 200, 200))
                admin_surface.blit(stat_text, (40, y_offset))
                y_offset += 25
            
            y_offset += 10
        
        # Display on screen
        self.screen.blit(admin_surface, (100, 50))
        pygame.display.flip()
        
        # Wait for escape key
        waiting = True
        while waiting:
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    waiting = False
    
    def show_notification(self, message, duration=3):
        """Show notification message"""
        self.notification = {
            'message': message,
            'start_time': time.time(),
            'duration': duration
        }
    
    def render_notification(self):
        """Render notification if present"""
        if self.notification:
            current_time = time.time()
            notification = self.notification
            
            if current_time - notification['start_time'] < notification['duration']:
                # Draw notification
                font = pygame.font.SysFont('Arial', 20)
                text = font.render(notification['message'], True, (255, 255, 255))
                
                # Draw background
                text_rect = text.get_rect()
                text_rect.centerx = self.screen_width // 2
                text_rect.y = 20
                
                # Draw rounded rectangle background
                bg_rect = text_rect.inflate(20, 10)
                
                # Create semi-transparent surface
                bg_surface = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
                pygame.draw.rect(bg_surface, (50, 50, 50, 200), bg_surface.get_rect(), border_radius=10)
                pygame.draw.rect(bg_surface, (100, 100, 255, 200), bg_surface.get_rect(), 2, border_radius=10)
                
                self.screen.blit(bg_surface, bg_rect)
                self.screen.blit(text, text_rect)
            else:
                # Notification expired
                self.notification = None
    
    def toggle_authentication(self):
        """Toggle authentication requirement"""
        self.require_authentication = not self.require_authentication
        
        status = "enabled" if self.require_authentication else "disabled"
        self.show_notification(f"Authentication {status}")
        
        logger.info(f"Authentication {status}")
    
    def update_state(self, inputs, decision):
        """Update the cat's internal state"""
        # Time-based decay
        current_time = inputs['time']
        time_since_last = current_time - self.state['last_interaction']
        
        if time_since_last > 10:  # 10 seconds
            self.state['energy'] = max(0, self.state['energy'] - 0.5)
            self.state['hunger'] = min(100, self.state['hunger'] + 0.3)
        
        # Update based on decision
        if decision['action'] in ['run', 'chase', 'play']:
            self.state['energy'] = max(0, self.state['energy'] - 2)
            self.state['hunger'] = min(100, self.state['hunger'] + 1)
        
        elif decision['action'] == 'sleep':
            self.state['energy'] = min(100, self.state['energy'] + 5)
        
        # Update emotion
        self.emotions.update(self.state, inputs)
        
        # Update last interaction time if there was interaction
        if decision['action'] != 'idle':
            self.state['last_interaction'] = current_time
    
    def execute_decision(self, decision):
        """Execute the AI decision"""
        action = decision['action']
        
        # Check permissions for certain actions
        if action == 'meow' and not self.check_permission(Permission.PLAY_SOUNDS):
            return
        elif action == 'eat' and not self.check_permission(Permission.FEED_CAT):
            return
        
        if action == 'meow':
            self.sounds.play_random_meow()
        
        elif action == 'purr':
            self.sounds.play_purr()
        
        elif action == 'sleep':
            self.graphics.set_animation('sleep')
        
        elif action == 'chase':
            # Chase mouse cursor
            mouse_pos = pygame.mouse.get_pos()
            self.graphics.move_towards(mouse_pos)
            self.graphics.set_animation('run')
        
        elif action == 'play':
            self.graphics.set_animation('play')
        
        elif action == 'eat':
            self.state['hunger'] = max(0, self.state['hunger'] - 30)
            self.sounds.play_eating()
        
        # Update graphics
        self.graphics.update(decision)
    
    def update_state_periodic(self):
        """Periodic state updates"""
        # Called by custom event every second
        pass
    
    def run(self):
        """Main application loop"""
        logger.info("Starting main loop")
        
        # Create periodic event
        pygame.time.set_timer(pygame.USEREVENT + 1, 1000)  # Every second
        
        try:
            while self.running:
                # Handle events
                self.handle_events()
                
                if not self.paused:
                    # 1. Capture inputs
                    inputs = self.capture_inputs()
                    
                    # 2. Process through AI brain
                    decision = self.brain.process(inputs, self.state)
                    
                    # 3. Update state
                    self.update_state(inputs, decision)
                    
                    # 4. Execute decision
                    self.execute_decision(decision)
                    
                    # 5. Render
                    self.render()
                
                # Control frame rate
                self.clock.tick(self.fps)
        
        except KeyboardInterrupt:
            logger.info("Application interrupted by user")
        
        except Exception as e:
            logger.error(f"Error in main loop: {e}")
        
        finally:
            self.cleanup()
    
    def render(self):
        """Render everything to screen"""
        # Clear screen
        self.screen.fill((240, 248, 255))  # Alice blue background
        
        # Render environment
        self.graphics.render_background()
        
        # Render cat
        self.graphics.render_cat(self.state, self.emotions.current_emotion)
        
        # Render authentication overlay if camera available
        if hasattr(self.vision, 'cap') and self.vision.cap and self.vision.cap.isOpened():
            vision_data = self.vision.capture()
            if vision_data.get('frame_available', False):
                frame = vision_data.get('frame', None)
                
                if frame is not None:
                    # Draw authentication overlay
                    if self.config.get('auth.show_overlay', True):
                        frame = self.auth_system.draw_authentication_overlay(frame)
                    
                    try:
                        # Convert OpenCV frame to PyGame surface
                        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        frame_surface = pygame.surfarray.make_surface(frame_rgb.swapaxes(0, 1))
                        
                        # Display camera feed in corner
                        scaled_surface = pygame.transform.scale(frame_surface, (320, 240))
                        self.screen.blit(scaled_surface, (self.screen_width - 330, 10))
                    except Exception as e:
                        logger.warning(f"Failed to display camera feed: {e}")
        
        # Render UI
        self.render_ui()
        
        # Render notification
        self.render_notification()
        
        # Render debug info if enabled
        if self.debug_mode:
            self.render_debug_info()
        
        # Update display
        pygame.display.flip()
    
    def render_ui(self):
        """Render user interface"""
        # Status bars
        self.render_status_bar(20, 20, self.state['energy'], "Energy", (76, 175, 80))
        self.render_status_bar(20, 50, self.state['hunger'], "Hunger", (244, 67, 54))
        self.render_status_bar(20, 80, self.state['happiness'], "Happiness", (255, 193, 7))
        
        # Emotion indicator
        emotion_text = f"Emotion: {self.emotions.current_emotion.title()}"
        emotion_color = self.emotions.get_emotion_color()
        
        font = pygame.font.SysFont('Arial', 20)
        text = font.render(emotion_text, True, emotion_color)
        self.screen.blit(text, (self.screen_width - 200, 20))
        
        # Add authentication status
        auth_status = "🔒 Auth: ON" if self.require_authentication else "🔓 Auth: OFF"
        if self.auth_system.is_authenticated:
            user = self.auth_system.user_manager.get_current_user()
            if user:
                auth_status += f" | 👤 {user.username}"
        
        auth_text = font.render(auth_status, True, (50, 50, 50))
        self.screen.blit(auth_text, (self.screen_width - 300, self.screen_height - 30))
        
        # Instructions
        instructions = [
            "SPACE: Pause/Resume",
            "F: Feed the cat",
            "CTRL+A: Toggle Authentication",
            "CTRL+P: Admin Panel",
            "D: Toggle Debug",
            "ESC: Quit"
        ]
        
        for i, instruction in enumerate(instructions):
            text = font.render(instruction, True, (100, 100, 100))
            self.screen.blit(text, (20, 120 + i * 25))
    
    def render_status_bar(self, x, y, value, label, color):
        """Render a status bar"""
        width = 200
        height = 20
        
        # Background
        pygame.draw.rect(self.screen, (200, 200, 200), (x, y, width, height))
        
        # Fill
        fill_width = int(width * (value / 100))
        pygame.draw.rect(self.screen, color, (x, y, fill_width, height))
        
        # Border
        pygame.draw.rect(self.screen, (50, 50, 50), (x, y, width, height), 2)
        
        # Label
        font = pygame.font.SysFont('Arial', 16)
        text = font.render(f"{label}: {int(value)}%", True, (0, 0, 0))
        self.screen.blit(text, (x + width + 10, y))
    
    def render_debug_info(self):
        """Render debug information"""
        font = pygame.font.SysFont('Courier', 14)
        
        auth_status = "Authenticated" if self.auth_system.is_authenticated else "Not authenticated"
        if self.auth_system.is_authenticated:
            user = self.auth_system.user_manager.get_current_user()
            if user:
                auth_status = f"User: {user.username} ({user.role.value})"
        
        debug_info = [
            f"FPS: {int(self.clock.get_fps())}",
            f"Position: {self.graphics.cat_position}",
            f"Animation: {self.graphics.current_animation}",
            f"Auth: {auth_status}",
            f"Require Auth: {self.require_authentication}"
        ]
        
        for i, info in enumerate(debug_info):
            text = font.render(info, True, (0, 0, 0))
            self.screen.blit(text, (10, self.screen_height - 100 + i * 20))
    
    def cleanup(self):
        """Clean up resources"""
        logger.info("Cleaning up resources")
        
        try:
            # Cleanup authentication system
            self.auth_system.cleanup()
            
            # Cleanup other systems
            self.vision.cleanup()
            self.audio.cleanup()
            self.sounds.cleanup()
            pygame.quit()
            
            logger.success("Cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
        
        sys.exit(0)