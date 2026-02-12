#!/usr/bin/env python3
"""
Hardware Controller for Robotic Cat
Raspberry Pi Version
"""

import RPi.GPIO as GPIO
import time
import threading
import json
from dataclasses import dataclass
from typing import Dict, List, Optional
import smbus
import numpy as np

# PCA9685 Servo Controller
from adafruit_servokit import ServoKit

# I2C Display
import Adafruit_SSD1306
from PIL import Image, ImageDraw, ImageFont

@dataclass
class HardwareConfig:
    """Hardware configuration"""
    # GPIO Pins (BCM numbering)
    ULTRASONIC_TRIG = 23
    ULTRASONIC_ECHO = 24
    PIR_SENSOR = 17
    BUTTON_PLAY = 27
    BUTTON_FEED = 22
    BUTTON_SLEEP = 10
    BUZZER = 18
    LED_STATUS = 25
    
    # Servo Channels (PCA9685)
    SERVO_HEAD_X = 0
    SERVO_HEAD_Y = 1
    SERVO_TAIL = 2
    SERVO_LEG_FRONT = 3
    SERVO_LEG_BACK = 4
    
    # Servo Angles (degrees)
    SERVO_MIN = 0
    SERVO_MAX = 180
    SERVO_HOME = 90
    
    # I2C Addresses
    PCA9685_ADDR = 0x40
    OLED_ADDR = 0x3C

class RoboticCatController:
    """Main controller for robotic cat hardware"""
    
    def __init__(self, config_path="hardware_config.json"):
        self.config = HardwareConfig()
        self.running = False
        self.current_behavior = "idle"
        
        # Sensor readings
        self.distance_cm = 100
        self.motion_detected = False
        self.button_states = {}
        
        # Servo positions
        self.servo_positions = {
            'head_x': 90,
            'head_y': 90,
            'tail': 90,
            'leg_front': 90,
            'leg_back': 90
        }
        
        # Initialize hardware
        self.setup_gpio()
        self.setup_servos()
        self.setup_display()
        
        # Start sensor threads
        self.sensor_thread = threading.Thread(target=self.sensor_loop, daemon=True)
        self.update_thread = threading.Thread(target=self.update_loop, daemon=True)
        
        print("🤖 Robotic Cat Controller Initialized")
    
    def setup_gpio(self):
        """Setup GPIO pins"""
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        
        # Ultrasonic sensor
        GPIO.setup(self.config.ULTRASONIC_TRIG, GPIO.OUT)
        GPIO.setup(self.config.ULTRASONIC_ECHO, GPIO.IN)
        
        # PIR sensor
        GPIO.setup(self.config.PIR_SENSOR, GPIO.IN)
        
        # Buttons
        GPIO.setup(self.config.BUTTON_PLAY, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.setup(self.config.BUTTON_FEED, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.setup(self.config.BUTTON_SLEEP, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        
        # Outputs
        GPIO.setup(self.config.BUZZER, GPIO.OUT)
        GPIO.setup(self.config.LED_STATUS, GPIO.OUT)
        
        # Setup PWM for buzzer
        self.buzzer_pwm = GPIO.PWM(self.config.BUZZER, 1000)  # 1kHz frequency
        self.buzzer_pwm.start(0)  # Start with 0% duty cycle (off)
        
        print("✅ GPIO Setup Complete")
    
    def setup_servos(self):
        """Setup servo controller"""
        try:
            self.servo_kit = ServoKit(channels=16)
            
            # Configure servos
            for channel in range(5):
                self.servo_kit.servo[channel].set_pulse_width_range(500, 2500)
                self.servo_kit.servo[channel].angle = self.config.SERVO_HOME
            
            print("✅ Servo Controller Initialized")
            
        except Exception as e:
            print(f"❌ Error initializing servos: {e}")
            self.servo_kit = None
    
    def setup_display(self):
        """Setup OLED display"""
        try:
            # 128x32 display with I2C
            self.disp = Adafruit_SSD1306.SSD1306_128_32(rst=None)
            self.disp.begin()
            self.disp.clear()
            self.disp.display()
            
            # Create blank image
            self.width = self.disp.width
            self.height = self.disp.height
            self.image = Image.new('1', (self.width, self.height))
            self.draw = ImageDraw.Draw(self.image)
            
            # Load font
            try:
                self.font = ImageFont.load_default()
            except:
                self.font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 10)
            
            self.display_message("RoboCat Ready")
            print("✅ OLED Display Initialized")
            
        except Exception as e:
            print(f"❌ Error initializing display: {e}")
            self.disp = None
    
    def display_message(self, message: str):
        """Display message on OLED"""
        if not self.disp:
            return
        
        # Clear display
        self.draw.rectangle((0, 0, self.width, self.height), outline=0, fill=0)
        
        # Draw text
        lines = self.wrap_text(message, self.font, self.width - 4)
        y = 2
        for line in lines:
            self.draw.text((2, y), line, font=self.font, fill=255)
            y += 12
        
        # Display
        self.disp.image(self.image)
        self.disp.display()
    
    def wrap_text(self, text: str, font: ImageFont.ImageFont, max_width: int) -> List[str]:
        """Wrap text to fit display width"""
        words = text.split(' ')
        lines = []
        current_line = []
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            bbox = self.draw.textbbox((0, 0), test_line, font=font)
            width = bbox[2] - bbox[0]
            
            if width <= max_width:
                current_line.append(word)
            else:
                lines.append(' '.join(current_line))
                current_line = [word]
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return lines
    
    def read_distance(self) -> float:
        """Read distance from ultrasonic sensor"""
        # Send trigger pulse
        GPIO.output(self.config.ULTRASONIC_TRIG, True)
        time.sleep(0.00001)
        GPIO.output(self.config.ULTRASONIC_TRIG, False)
        
        # Wait for echo
        pulse_start = time.time()
        timeout = pulse_start + 0.1  # 100ms timeout
        
        while GPIO.input(self.config.ULTRASONIC_ECHO) == 0 and time.time() < timeout:
            pulse_start = time.time()
        
        pulse_end = time.time()
        while GPIO.input(self.config.ULTRASONIC_ECHO) == 1 and time.time() < timeout:
            pulse_end = time.time()
        
        # Calculate distance
        pulse_duration = pulse_end - pulse_start
        distance = pulse_duration * 17150  # Speed of sound in cm/s divided by 2
        
        # Filter out unrealistic values
        if distance < 2 or distance > 400:
            return self.distance_cm  # Return previous value
        
        # Apply smoothing
        self.distance_cm = 0.7 * self.distance_cm + 0.3 * distance
        return self.distance_cm
    
    def read_motion(self) -> bool:
        """Read motion from PIR sensor"""
        motion = GPIO.input(self.config.PIR_SENSOR) == 1
        self.motion_detected = motion
        return motion
    
    def read_buttons(self) -> Dict[str, bool]:
        """Read button states"""
        buttons = {
            'play': GPIO.input(self.config.BUTTON_PLAY) == 0,
            'feed': GPIO.input(self.config.BUTTON_FEED) == 0,
            'sleep': GPIO.input(self.config.BUTTON_SLEEP) == 0
        }
        self.button_states = buttons
        return buttons
    
    def play_sound(self, frequency: int, duration: float):
        """Play sound through buzzer"""
        if frequency > 0:
            self.buzzer_pwm.ChangeFrequency(frequency)
            self.buzzer_pwm.ChangeDutyCycle(50)  # 50% volume
            time.sleep(duration)
            self.buzzer_pwm.ChangeDutyCycle(0)  # Turn off
    
    def meow(self):
        """Play meow sound"""
        # Simple meow sound using PWM
        frequencies = [800, 700, 600, 500, 400]
        for freq in frequencies:
            self.play_sound(freq, 0.05)
        time.sleep(0.1)
    
    def purr(self):
        """Play purr sound"""
        # Purr is a low frequency vibration
        for _ in range(5):
            self.play_sound(100, 0.1)
            time.sleep(0.1)
    
    def move_servo(self, channel: int, angle: float, speed: float = 1.0):
        """Move servo to position with smooth movement"""
        if not self.servo_kit:
            return
        
        current_angle = self.servo_kit.servo[channel].angle or 90
        target_angle = max(self.config.SERVO_MIN, min(self.config.SERVO_MAX, angle))
        
        # Calculate step
        step = 1.0 if target_angle > current_angle else -1.0
        step *= speed
        
        # Move gradually
        while abs(current_angle - target_angle) > abs(step):
            current_angle += step
            self.servo_kit.servo[channel].angle = current_angle
            time.sleep(0.01)
        
        self.servo_kit.servo[channel].angle = target_angle
        
        # Update position tracking
        servo_names = ['head_x', 'head_y', 'tail', 'leg_front', 'leg_back']
        if channel < len(servo_names):
            self.servo_positions[servo_names[channel]] = target_angle
    
    def behavior_idle(self):
        """Idle behavior - gentle movements"""
        if not self.servo_kit:
            return
        
        # Gentle tail wag
        tail_angle = 90 + 10 * np.sin(time.time() * 0.5)
        self.move_servo(self.config.SERVO_TAIL, tail_angle, 0.5)
        
        # Slow head movement
        head_angle = 90 + 5 * np.sin(time.time() * 0.3)
        self.move_servo(self.config.SERVO_HEAD_X, head_angle, 0.3)
    
    def behavior_play(self):
        """Play behavior - active movements"""
        # Head movements
        for angle in [70, 110, 90, 60, 120, 90]:
            self.move_servo(self.config.SERVO_HEAD_X, angle, 1.0)
            time.sleep(0.2)
        
        # Tail wag
        for _ in range(5):
            self.move_servo(self.config.SERVO_TAIL, 60, 1.0)
            time.sleep(0.1)
            self.move_servo(self.config.SERVO_TAIL, 120, 1.0)
            time.sleep(0.1)
        
        self.meow()
    
    def behavior_sleep(self):
        """Sleep behavior - minimal movement"""
        # Lower head
        self.move_servo(self.config.SERVO_HEAD_Y, 70, 0.5)
        
        # Still tail
        self.move_servo(self.config.SERVO_TAIL, 90, 0.5)
        
        # Gentle breathing simulation
        for _ in range(3):
            self.move_servo(self.config.SERVO_LEG_FRONT, 85, 0.2)
            time.sleep(1)
            self.move_servo(self.config.SERVO_LEG_FRONT, 95, 0.2)
            time.sleep(1)
    
    def behavior_chase(self):
        """Chase behavior - quick movements"""
        # Rapid head movements
        for _ in range(3):
            self.move_servo(self.config.SERVO_HEAD_X, 60, 2.0)
            self.move_servo(self.config.SERVO_HEAD_Y, 110, 2.0)
            time.sleep(0.1)
            self.move_servo(self.config.SERVO_HEAD_X, 120, 2.0)
            self.move_servo(self.config.SERVO_HEAD_Y, 70, 2.0)
            time.sleep(0.1)
        
        # Excited tail
        self.move_servo(self.config.SERVO_TAIL, 45, 2.0)
        time.sleep(0.2)
        self.move_servo(self.config.SERVO_TAIL, 135, 2.0)
    
    def sensor_loop(self):
        """Continuous sensor reading loop"""
        while self.running:
            try:
                # Read sensors
                distance = self.read_distance()
                motion = self.read_motion()
                buttons = self.read_buttons()
                
                # Update display
                display_text = f"Dist: {distance:.1f}cm\nMotion: {motion}\n"
                if any(buttons.values()):
                    display_text += "Button Pressed"
                
                self.display_message(display_text)
                
                # Check for button presses
                if buttons['play']:
                    self.current_behavior = "play"
                elif buttons['feed']:
                    self.meow()
                elif buttons['sleep']:
                    self.current_behavior = "sleep"
                
                # Check distance for chase behavior
                if distance < 30 and motion:
                    self.current_behavior = "chase"
                
                time.sleep(0.1)
                
            except Exception as e:
                print(f"Sensor error: {e}")
                time.sleep(1)
    
    def update_loop(self):
        """Main behavior update loop"""
        while self.running:
            try:
                if self.current_behavior == "play":
                    self.behavior_play()
                elif self.current_behavior == "sleep":
                    self.behavior_sleep()
                elif self.current_behavior == "chase":
                    self.behavior_chase()
                else:
                    self.behavior_idle()
                
                # Return to idle after behavior
                if self.current_behavior != "idle":
                    time.sleep(2)
                    self.current_behavior = "idle"
                
                time.sleep(0.1)
                
            except Exception as e:
                print(f"Update error: {e}")
                time.sleep(1)
    
    def start(self):
        """Start the controller"""
        self.running = True
        self.sensor_thread.start()
        self.update_thread.start()
        print("🚀 Robotic Cat Started!")
        
        # Status LED
        GPIO.output(self.config.LED_STATUS, True)
    
    def stop(self):
        """Stop the controller"""
        self.running = False
        
        # Wait for threads
        self.sensor_thread.join(timeout=2)
        self.update_thread.join(timeout=2)
        
        # Reset servos to home
        if self.servo_kit:
            for channel in range(5):
                self.servo_kit.servo[channel].angle = self.config.SERVO_HOME
        
        # Cleanup
        self.buzzer_pwm.stop()
        GPIO.output(self.config.LED_STATUS, False)
        GPIO.cleanup()
        
        print("🛑 Robotic Cat Stopped")
    
    def run_interactive(self):
        """Run in interactive mode"""
        print("\n" + "="*50)
        print("🤖 ROBOTIC CAT INTERACTIVE MODE")
        print("="*50)
        print("Commands:")
        print("  m - Meow")
        print("  p - Purr")
        print("  s - Sleep")
        print("  c - Chase")
        print("  i - Idle")
        print("  q - Quit")
        print("="*50)
        
        self.start()
        
        try:
            while True:
                cmd = input("\nCommand: ").lower().strip()
                
                if cmd == 'q':
                    break
                elif cmd == 'm':
                    self.meow()
                elif cmd == 'p':
                    self.purr()
                elif cmd == 's':
                    self.current_behavior = "sleep"
                elif cmd == 'c':
                    self.current_behavior = "chase"
                elif cmd == 'i':
                    self.current_behavior = "idle"
                else:
                    print("Unknown command")
        
        except KeyboardInterrupt:
            print("\nInterrupted by user")
        
        finally:
            self.stop()

if __name__ == "__main__":
    cat = RoboticCatController()
    cat.run_interactive()