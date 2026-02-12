"""
Authentication UI Components
"""

import pygame
import cv2
import numpy as np
from typing import Optional, List
from loguru import logger

class AuthenticationUI:
    """UI components for authentication"""
    
    def __init__(self, config):
        self.config = config
        self.screen_width = config.display_width
        self.screen_height = config.display_height
        
        # Colors
        self.colors = {
            'background': (30, 30, 40),
            'primary': (41, 128, 185),
            'success': (46, 204, 113),
            'warning': (241, 196, 15),
            'danger': (231, 76, 60),
            'text': (236, 240, 241),
            'input_bg': (52, 73, 94)
        }
        
        # Fonts
        pygame.font.init()
        self.title_font = pygame.font.SysFont('Arial', 36, bold=True)
        self.header_font = pygame.font.SysFont('Arial', 24, bold=True)
        self.normal_font = pygame.font.SysFont('Arial', 18)
        self.small_font = pygame.font.SysFont('Arial', 14)
        
        logger.info("Authentication UI initialized")
    
    def show_registration_instructions(self):
        """Show face registration instructions"""
        instructions = [
            "FACE REGISTRATION",
            "",
            "Instructions:",
            "1. Position your face in the center of the frame",
            "2. Ensure good lighting",
            "3. Remove glasses if possible",
            "4. Look directly at the camera",
            "5. Stay still while samples are captured",
            "",
            "Press SPACE to begin, ESC to cancel"
        ]
        
        # Create a surface for instructions
        surface = pygame.Surface((600, 400))
        surface.fill(self.colors['background'])
        
        # Draw border
        pygame.draw.rect(surface, self.colors['primary'], (0, 0, 600, 400), 3)
        
        # Draw instructions
        y_offset = 30
        for line in instructions:
            if line.startswith("FACE REGISTRATION"):
                text = self.title_font.render(line, True, self.colors['primary'])
                text_rect = text.get_rect(center=(300, y_offset))
            elif line.startswith("Instructions:"):
                text = self.header_font.render(line, True, self.colors['text'])
                text_rect = text.get_rect(center=(300, y_offset))
            else:
                text = self.normal_font.render(line, True, self.colors['text'])
                text_rect = text.get_rect(center=(300, y_offset))
            
            surface.blit(text, text_rect)
            y_offset += 40 if line.startswith("FACE REGISTRATION") else 30
        
        # Display
        screen = pygame.display.get_surface()
        if screen:
            screen_rect = screen.get_rect()
            surface_rect = surface.get_rect(center=screen_rect.center)
            screen.blit(surface, surface_rect)
            pygame.display.flip()
        
        # Wait for key press
        waiting = True
        while waiting:
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        return True
                    elif event.key == pygame.K_ESCAPE:
                        return False
        
        return False
    
    def show_pin_entry(self) -> Optional[str]:
        """Show PIN entry dialog"""
        pin = ""
        showing = True
        
        while showing:
            # Clear screen
            screen = pygame.display.get_surface()
            if not screen:
                return None
            
            screen.fill(self.colors['background'])
            
            # Draw title
            title = self.title_font.render("ENTER PIN", True, self.colors['primary'])
            title_rect = title.get_rect(center=(self.screen_width // 2, 100))
            screen.blit(title, title_rect)
            
            # Draw PIN display
            pin_display = "•" * len(pin)
            pin_text = self.header_font.render(pin_display, True, self.colors['text'])
            pin_rect = pin_text.get_rect(center=(self.screen_width // 2, 200))
            
            # Draw input box
            input_box = pygame.Rect(0, 0, 300, 50)
            input_box.center = (self.screen_width // 2, 200)
            pygame.draw.rect(screen, self.colors['input_bg'], input_box, border_radius=10)
            pygame.draw.rect(screen, self.colors['primary'], input_box, 3, border_radius=10)
            
            screen.blit(pin_text, pin_rect)
            
            # Draw keypad
            keypad = self.draw_keypad()
            keypad_rect = keypad.get_rect(center=(self.screen_width // 2, 350))
            screen.blit(keypad, keypad_rect)
            
            # Draw instructions
            instructions = self.small_font.render("Press ENTER to submit, ESC to cancel", 
                                                True, self.colors['text'])
            instructions_rect = instructions.get_rect(center=(self.screen_width // 2, 450))
            screen.blit(instructions, instructions_rect)
            
            pygame.display.flip()
            
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        showing = False
                    elif event.key == pygame.K_ESCAPE:
                        return None
                    elif event.key == pygame.K_BACKSPACE:
                        pin = pin[:-1]
                    elif event.unicode.isdigit():
                        if len(pin) < 6:
                            pin += event.unicode
        
        return pin if len(pin) == 6 else None
    
    def draw_keypad(self) -> pygame.Surface:
        """Draw numeric keypad"""
        surface = pygame.Surface((300, 200))
        surface.fill(self.colors['background'])
        
        keys = [
            ['1', '2', '3'],
            ['4', '5', '6'],
            ['7', '8', '9'],
            ['C', '0', '⌫']
        ]
        
        key_size = 60
        spacing = 10
        
        for row_idx, row in enumerate(keys):
            for col_idx, key in enumerate(row):
                x = col_idx * (key_size + spacing) + spacing
                y = row_idx * (key_size + spacing) + spacing
                
                key_rect = pygame.Rect(x, y, key_size, key_size)
                
                # Draw key
                color = self.colors['primary'] if key not in ['C', '⌫'] else self.colors['warning']
                pygame.draw.rect(surface, color, key_rect, border_radius=5)
                pygame.draw.rect(surface, self.colors['text'], key_rect, 2, border_radius=5)
                
                # Draw key text
                key_text = self.normal_font.render(key, True, self.colors['text'])
                text_rect = key_text.get_rect(center=key_rect.center)
                surface.blit(key_text, text_rect)
        
        return surface
    
    def show_authentication_result(self, success: bool, message: str, user_info: dict = None):
        """Show authentication result"""
        # Create result surface
        surface = pygame.Surface((500, 300))
        surface.fill(self.colors['background'])
        
        # Draw border
        border_color = self.colors['success'] if success else self.colors['danger']
        pygame.draw.rect(surface, border_color, (0, 0, 500, 300), 3)
        
        # Draw icon
        icon_text = "✓" if success else "✗"
        icon_color = self.colors['success'] if success else self.colors['danger']
        icon = self.title_font.render(icon_text, True, icon_color)
        icon_rect = icon.get_rect(center=(250, 80))
        surface.blit(icon, icon_rect)
        
        # Draw message
        message_text = self.header_font.render(message, True, self.colors['text'])
        message_rect = message_text.get_rect(center=(250, 150))
        surface.blit(message_text, message_rect)
        
        # Draw user info if available
        if user_info:
            info_text = f"User: {user_info.get('username', 'Unknown')}"
            info_surface = self.normal_font.render(info_text, True, self.colors['primary'])
            info_rect = info_surface.get_rect(center=(250, 200))
            surface.blit(info_surface, info_rect)
        
        # Draw continue prompt
        continue_text = self.small_font.render("Press any key to continue...", 
                                             True, self.colors['text'])
        continue_rect = continue_text.get_rect(center=(250, 250))
        surface.blit(continue_text, continue_rect)
        
        # Display
        screen = pygame.display.get_surface()
        if screen:
            screen_rect = screen.get_rect()
            surface_rect = surface.get_rect(center=screen_rect.center)
            screen.blit(surface, surface_rect)
            pygame.display.flip()
            
            # Wait for key press
            waiting = True
            while waiting:
                for event in pygame.event.get():
                    if event.type == pygame.KEYDOWN:
                        waiting = False
    
    def show_liveness_check(self, instructions: List[str]):
        """Show liveness check instructions"""
        surface = pygame.Surface((600, 400))
        surface.fill(self.colors['background'])
        
        # Draw title
        title = self.title_font.render("LIVENESS CHECK", True, self.colors['warning'])
        title_rect = title.get_rect(center=(300, 50))
        surface.blit(title, title_rect)
        
        # Draw instructions
        y_offset = 120
        for instruction in instructions:
            text = self.normal_font.render(instruction, True, self.colors['text'])
            text_rect = text.get_rect(center=(300, y_offset))
            surface.blit(text, text_rect)
            y_offset += 40
        
        # Draw animation area
        animation_rect = pygame.Rect(200, 280, 200, 80)
        pygame.draw.rect(surface, self.colors['input_bg'], animation_rect, border_radius=10)
        pygame.draw.rect(surface, self.colors['primary'], animation_rect, 2, border_radius=10)
        
        # Draw animated face
        face_radius = 30
        face_center = (300, 320)
        
        # Draw face
        pygame.draw.circle(surface, self.colors['primary'], face_center, face_radius)
        
        # Draw eyes (blinking animation)
        eye_y = 310 if int(pygame.time.get_ticks() / 500) % 2 else 315
        pygame.draw.circle(surface, self.colors['text'], (280, eye_y), 8)
        pygame.draw.circle(surface, self.colors['text'], (320, eye_y), 8)
        
        # Draw mouth (smiling)
        mouth_rect = pygame.Rect(280, 330, 40, 20)
        pygame.draw.arc(surface, self.colors['text'], mouth_rect, 3.14, 6.28, 3)
        
        # Display
        screen = pygame.display.get_surface()
        if screen:
            screen_rect = screen.get_rect()
            surface_rect = surface.get_rect(center=screen_rect.center)
            screen.blit(surface, surface_rect)
            pygame.display.flip()
        
        return surface