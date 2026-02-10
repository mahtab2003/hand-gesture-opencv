import math
import time
import numpy as np
import cv2
from collections import deque

class StellarAgent:
    def __init__(self, action_controller, config):
        self.actions = action_controller
        self.config = config
        self.state = "IDLE" 
        
        # Configuration
        gestures = config.get("gestures", {})
        self.pinch_threshold = gestures.get("pinch_threshold", 0.05)
        self.cooldown_duration = gestures.get("cooldown_duration", 0.5)
        
        # State Management
        self.state_history = deque(maxlen=5) 
        self.last_switch_time = 0
        
        # Tracking
        self.prev_index_pos = None
        self.prev_zoom_y = None
        
        # Visual FX
        self.trail_history = deque(maxlen=20)   # Stores (x, y) tuples
        self.click_animation_start = 0          # Time of last click for ripple effect
        self.click_pos = (0, 0)
        
        # Colors (BGR)
        self.COLOR_ACTIVE = (255, 255, 0)   # Cyan
        self.COLOR_INACTIVE = (100, 50, 0)  # Dark Blue
        self.COLOR_ALERT = (0, 0, 255)      # Red
        self.COLOR_HUD = (0, 255, 255)      # Yellow
        self.COLOR_TRAIL = (0, 255, 0)      # Green

    def get_finger_state(self, landmarks):
        """
        Returns a dict of fingers and their state (EXTENDED).
        """
        lm = landmarks.landmark
        # IDs: 8(Index), 12(Middle), 16(Ring), 20(Pinky)
        # PIPs: 6, 10, 14, 18
        
        # Simple heuristic: Tip y < PIP y (assuming hand is upright)
        fingers = {
            "Index": lm[8].y < lm[6].y,
            "Middle": lm[12].y < lm[10].y,
            "Ring": lm[16].y < lm[14].y,
            "Pinky": lm[20].y < lm[18].y
        }
        return fingers

    def process_gestures(self, landmarks, frame_shape):
        current_time = time.time()
        
        # 1. Analyze Core Finger States
        fingers = self.get_finger_state(landmarks)
        index_ext = fingers["Index"]
        middle_ext = fingers["Middle"]
        ring_ext = fingers["Ring"]
        pinky_ext = fingers["Pinky"]

        # Pinch Detection
        lm = landmarks.landmark
        dist_pinch = math.hypot(lm[8].x - lm[4].x, lm[8].y - lm[4].y)
        is_pinching = dist_pinch < self.pinch_threshold

        # 2. Determine Intent (State Transitions)
        new_state = self.state

        if self.state == "COOLDOWN":
            if current_time - self.last_switch_time > self.cooldown_duration:
                new_state = "IDLE"
            else:
                self.update_trail(landmarks, frame_shape) 
                return # Block actions, but allow trail update

        # Transition Logic
        if index_ext and middle_ext and not ring_ext and not pinky_ext:
            # 2 Fingers Extended -> POINTER MODE
            if self.state == "IDLE":
                new_state = "POINTER_ARMED"
            elif self.state == "POINTER_ARMED":
                new_state = "MOVING"
                self.prev_index_pos = (lm[8].x, lm[8].y)
            
        elif index_ext and middle_ext and ring_ext:
             new_state = "SCROLLING"
             
        elif index_ext and pinky_ext and not middle_ext and not ring_ext:
             # Rock Gesture (Index + Pinky) -> ZOOM or Volume
             new_state = "ZOOMING"
             
        else:
            new_state = "IDLE"
            self.prev_index_pos = None
            self.prev_zoom_y = None

        # Stability Buffer
        self.state_history.append(new_state)
        # Require 3 frames of consistency to switch state
        if len(self.state_history) >= 3 and all(s == new_state for s in list(self.state_history)[-3:]):
            self.state = new_state
        
        # 3. Execute Actions
        if self.state == "MOVING":
            mid_x = (lm[8].x + lm[12].x) / 2
            mid_y = (lm[8].y + lm[12].y) / 2
            
            if self.prev_index_pos:
                # Click Logic with Stability Check
                if is_pinching:
                    # Calculate movement delta to ensure stability
                    dx = mid_x - self.prev_index_pos[0]
                    dy = mid_y - self.prev_index_pos[1]
                    movement_speed = math.hypot(dx, dy)
                    
                    stability_threshold = self.config.get("gestures", {}).get("click_stability_threshold", 0.02)
                    
                    if movement_speed < stability_threshold:
                        self.actions.click()
                        self.state = "COOLDOWN"
                        self.last_switch_time = current_time
                        self.click_animation_start = current_time
                        self.click_pos = (int(mid_x * frame_shape[1]), int(mid_y * frame_shape[0]))
                    else:
                        # Optional: Visual indicator that click was blocked due to movement
                        pass
                
                self.actions.move_cursor_relative(mid_x - self.prev_index_pos[0], mid_y - self.prev_index_pos[1])
            
            self.prev_index_pos = (mid_x, mid_y)

        elif self.state == "SCROLLING":
             if self.prev_index_pos:
                 dy = lm[8].y - self.prev_index_pos[1]
                 if abs(dy) > 0.05:
                     self.actions.scroll(int(dy * -100))
             self.prev_index_pos = (lm[8].x, lm[8].y)
             
        elif self.state == "ZOOMING":
             # Use Index finger Vertical movement to zoom
             curr_y = lm[8].y
             if self.prev_zoom_y is not None:
                 dy = curr_y - self.prev_zoom_y
                 if abs(dy) > 0.02:
                     # Scaling factor
                     amount = int(dy * -200) # Negative because up is Zoom In (usually)
                     self.actions.zoom(amount)
             self.prev_zoom_y = curr_y
             
        # Update Visual Trail
        self.update_trail(landmarks, frame_shape)
    
    def update_trail(self, landmarks, frame_shape):
        h, w = frame_shape
        lm = landmarks.landmark
        # Track Index Finger Tip
        cx, cy = int(lm[8].x * w), int(lm[8].y * h)
        self.trail_history.append((cx, cy))

    def draw_skeleton(self, img, landmarks):
        """Custom Sci-Fi Skeleton Drawing"""
        h, w, c = img.shape
        lm = landmarks.landmark
        
        # Connections definition (mediapipe style)
        connections = [
            (0,1), (1,2), (2,3), (3,4),         # Thumb
            (0,5), (5,6), (6,7), (7,8),         # Index
            (0,9), (9,10), (10,11), (11,12),    # Middle
            (0,13), (13,14), (14,15), (15,16),  # Ring
            (0,17), (17,18), (18,19), (19,20),  # Pinky
            (5,9), (9,13), (13,17), (0, 17)     # Palm
        ]
        
        # Logic to determine color per finger
        fingers = self.get_finger_state(landmarks)
        
        for p1_idx, p2_idx in connections:
            p1 = (int(lm[p1_idx].x * w), int(lm[p1_idx].y * h))
            p2 = (int(lm[p2_idx].x * w), int(lm[p2_idx].y * h))
            
            # Default inactive
            color = self.COLOR_INACTIVE
            
            # Check if this bone belongs to an active finger
            # Index (5-8), Middle (9-12)
            if (5 <= p1_idx <= 8) or (5 <= p2_idx <= 8):
                if fingers["Index"]: color = self.COLOR_ACTIVE
            elif (9 <= p1_idx <= 12) or (9 <= p2_idx <= 12):
                if fingers["Middle"]: color = self.COLOR_ACTIVE
            elif (13 <= p1_idx <= 16) or (13 <= p2_idx <= 16):
                if fingers["Ring"]: color = self.COLOR_ACTIVE
            
            cv2.line(img, p1, p2, color, 2)
            
        # Draw Joints
        for i in range(21):
            cx, cy = int(lm[i].x * w), int(lm[i].y * h)
            cv2.circle(img, (cx, cy), 3, (255, 255, 255), -1)

    def draw_tech_corners(self, img, x1, y1, x2, y2, length=30):
        color = self.COLOR_HUD
        thick = 2
        # Top-Left
        cv2.line(img, (x1, y1), (x1 + length, y1), color, thick)
        cv2.line(img, (x1, y1), (x1, y1 + length), color, thick)
        # Top-Right
        cv2.line(img, (x2, y1), (x2 - length, y1), color, thick)
        cv2.line(img, (x2, y1), (x2, y1 + length), color, thick)
        # Bottom-Left
        cv2.line(img, (x1, y2), (x1 + length, y2), color, thick)
        cv2.line(img, (x1, y2), (x1, y2 - length), color, thick)
        # Bottom-Right
        cv2.line(img, (x2, y2), (x2 - length, y2), color, thick)
        cv2.line(img, (x2, y2), (x2, y2 - length), color, thick)

    def draw_debug(self, img):
        h, w, c = img.shape
        
        # 1. Draw Active Region (Tech Corners)
        margin = self.actions.frame_margin
        x1, y1 = int(w * margin), int(h * margin)
        x2, y2 = int(w * (1 - margin)), int(h * (1 - margin))
        
        # Dim the outside region to focus attention? Optionally.
        # For now just draw the tech brackets
        self.draw_tech_corners(img, x1, y1, x2, y2)
        
        # 2. Draw Trails (Fading)
        for i in range(1, len(self.trail_history)):
            thickness = int(np.sqrt(i/len(self.trail_history)) * 5)
            cv2.line(img, self.trail_history[i-1], self.trail_history[i], self.COLOR_TRAIL, thickness)
            
        # 3. Draw Click Ripple
        if time.time() - self.click_animation_start < 0.3:
            radius = int((time.time() - self.click_animation_start) * 300)
            cv2.circle(img, self.click_pos, radius, self.COLOR_HUD, 2)
            
        # 4. State Label (Futuristic Pill)
        label = f" {self.state} "
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
        cv2.rectangle(img, (10, 20), (10 + tw + 10, 20 + th + 10), (50, 50, 50), -1) # BG
        
        state_color = self.COLOR_ACTIVE if self.state == "MOVING" else self.COLOR_ALERT
        if self.state == "IDLE": state_color = (200, 200, 200)
            
        cv2.putText(img, label, (15, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.7, state_color, 2)
        
        # 5. Hand Skeleton (Must attach to vision main loop to pass landmarks)
        # This function is called from main.py, need landmarks passed in?
        # Ideally main.py calls agent.draw_debug(img, landmarks)
        # Note: current main.py signature is strictly agent.draw_debug(img).
        # We need to change signature in main.py or caching landmarks in agent.
        
    def draw_debug_managed(self, img, landmarks=None):
        """
        New method to handle drawing including skeleton if landmarks provided.
        """
        if landmarks:
            self.draw_skeleton(img, landmarks)
            
        self.draw_debug(img)
