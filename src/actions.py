import pyautogui
import numpy as np
import time

class ActionController:
    def __init__(self, config):
        """
        Initialize the ActionController.
        Args:
            config (dict): Configuration dictionary.
        """
        self.config = config
        self.screen_w, self.screen_h = pyautogui.size()
            
        # State mapping
        self.prev_x, self.prev_y = pyautogui.position()
        self.curr_x, self.curr_y = self.prev_x, self.prev_y
        
        # Configuration from Config Object
        physics = config.get("physics", {})
        self.frame_margin = physics.get("frame_margin", 0.2)
        self.smoothing_alpha = physics.get("smoothing_alpha", 0.1)
        self.sensitivity_exponent = physics.get("sensitivity_exponent", 1.5)
        self.speed_gain = physics.get("speed_gain", 15.0)
        self.min_move_threshold = physics.get("min_move_threshold", 2.0)

        pyautogui.FAILSAFE = False # We handle edge failsafe in Agent

    def calculate_target(self, x_norm, y_norm):
        """
        Convert normalized camera coords to absolute screen movement targets.
        Uses non-linear scaling for precision.
        """
        # 1. Clamp to Active Region
        x_clamped = np.clip(x_norm, self.frame_margin, 1 - self.frame_margin)
        y_clamped = np.clip(y_norm, self.frame_margin, 1 - self.frame_margin)
        
        # 2. Map to 0..1 in active region
        x_mapped = (x_clamped - self.frame_margin) / (1 - 2 * self.frame_margin)
        y_mapped = (y_clamped - self.frame_margin) / (1 - 2 * self.frame_margin)
        
        # 3. Calculate Target Screen Position (Linear Baseline)
        target_screen_x = np.interp(x_mapped, (0, 1), (0, self.screen_w))
        target_screen_y = np.interp(y_mapped, (0, 1), (0, self.screen_h))
        
        return target_screen_x, target_screen_y

    def move_cursor_relative(self, dx_norm, dy_norm):
        """
        Move cursor based on relative changes (deltas) which is often better for precision.
        This function applies the non-linear scaling to the delta.
        """
        # Apply Power Curve: small dx becomes tiny, large dx becomes huge
        move_x = np.sign(dx_norm) * (abs(dx_norm) ** self.sensitivity_exponent) * self.screen_w * self.speed_gain
        move_y = np.sign(dy_norm) * (abs(dy_norm) ** self.sensitivity_exponent) * self.screen_h * self.speed_gain
        
        # Thresholding
        if abs(move_x) < self.min_move_threshold and abs(move_y) < self.min_move_threshold:
            return

        # Current Position
        cur_x, cur_y = self.curr_x, self.curr_y
        
        target_x = cur_x + move_x
        target_y = cur_y + move_y
        
        # Clamp to screen
        target_x = np.clip(target_x, 0, self.screen_w)
        target_y = np.clip(target_y, 0, self.screen_h)

        # Smoothing
        self.curr_x = (self.smoothing_alpha * target_x) + ((1 - self.smoothing_alpha) * self.curr_x)
        self.curr_y = (self.smoothing_alpha * target_y) + ((1 - self.smoothing_alpha) * self.curr_y)
        
        pyautogui.moveTo(self.curr_x, self.curr_y)

    def click(self, button='left'):
        pyautogui.click(button=button)

    def scroll(self, clicks):
        pyautogui.scroll(clicks)

    def zoom(self, amount):
        """
        Hold Ctrl and Scroll to Zoom.
        """
        pyautogui.keyDown('ctrl')
        pyautogui.scroll(amount)
        pyautogui.keyUp('ctrl')
