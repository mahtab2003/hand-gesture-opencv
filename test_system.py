import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

# Mock libraries that perform hardware/OS operations
sys.modules['cv2'] = MagicMock()
sys.modules['mediapipe'] = MagicMock()
sys.modules['pyautogui'] = MagicMock()

from src.agent import StellarAgent
from src.actions import ActionController

class TestStellarSystem(unittest.TestCase):
    def setUp(self):
        self.mock_actions = MagicMock(spec=ActionController)
        self.mock_config = {"gestures": {}}
        self.agent = StellarAgent(self.mock_actions, self.mock_config)
    
    def create_mock_landmarks(self, gestures):
        """
        Helper to create a full set of 21 landmarks based on intended gesture.
        gestures: dict of {finger: 'extended'|'folded'}
        """
        lm = {}
        # Default all to folded (Tip > PIP)
        # Y coordinates: 0 is top, 1 is bottom.
        # Folded: Tip (0.8) > PIP (0.6)
        # Extended: Tip (0.2) < PIP (0.6)
        
        # Base positions for PIPs (Knuckles)
        lm[6] = MagicMock(y=0.6, x=0.5) # Index PIP
        lm[10] = MagicMock(y=0.6, x=0.6) # Middle PIP
        lm[14] = MagicMock(y=0.6, x=0.7) # Ring PIP
        lm[18] = MagicMock(y=0.6, x=0.8) # Pinky PIP
        
        # Thumb Base
        lm[4] = MagicMock(y=0.6, x=0.2)
        
        # Set Tips based on state
        lm[8] = MagicMock(y= 0.2 if gestures.get('Index') == 'ext' else 0.8, x=0.5)
        lm[12] = MagicMock(y= 0.2 if gestures.get('Middle') == 'ext' else 0.8, x=0.6)
        lm[16] = MagicMock(y= 0.2 if gestures.get('Ring') == 'ext' else 0.8, x=0.7)
        lm[20] = MagicMock(y= 0.2 if gestures.get('Pinky') == 'ext' else 0.8, x=0.8)
        
        mock_landmarks = MagicMock()
        mock_landmarks.landmark = lm
        return mock_landmarks
        
    def test_navigation_state(self):
        """Test that index+middle finger gesture triggers movement."""
        # Index + Middle Extended, others folded
        mock_landmarks = self.create_mock_landmarks({'Index': 'ext', 'Middle': 'ext'})
        
        # Need multiple frames to pass stability check
        # IDLE -> POINTER_ARMED -> MOVING
        for _ in range(10):
             self.agent.process_gestures(mock_landmarks, (1080, 1920))
        
        # Should be in MOVING state
        self.assertEqual(self.agent.state, "MOVING")
        # Should call move_cursor_relative (since we moved to relative logic)
        self.mock_actions.move_cursor_relative.assert_called()

    def test_click_gesture(self):
        """Test that pinch gesture triggers click."""
        # Index + Middle Extended (Moving State)
        mock_landmarks = self.create_mock_landmarks({'Index': 'ext', 'Middle': 'ext'})
        
        # Force Pinch: Thumb close to Index
        mock_landmarks.landmark[4].x = mock_landmarks.landmark[8].x
        mock_landmarks.landmark[4].y = mock_landmarks.landmark[8].y
        
        # Stabilize state first
        for _ in range(10):
             self.agent.process_gestures(mock_landmarks, (1080, 1920))
        
        # Check click call
        self.mock_actions.click.assert_called()

if __name__ == '__main__':
    unittest.main()
