import cv2
import sys
from src.vision import VisionEngine
from src.actions import ActionController
from src.agent import StellarAgent

import json
import os

import re

def load_config():
    config_path = os.path.join(os.path.dirname(__file__), 'config.json')
    try:
        with open(config_path, 'r') as f:
            content = f.read()
            # Remove comments starting with //
            content_no_comments = re.sub(r'//.*', '', content)
            return json.loads(content_no_comments)
    except Exception as e:
        print(f"Error loading config: {e}. Using defaults.")
        return {}

def main():
    print("Initializing Stellar Gesture Control System...")
    config = load_config()
    
    # Initialize implementation layers
    try:
        vision = VisionEngine()
        actions = ActionController(config)
        agent = StellarAgent(actions, config)
    except Exception as e:
        print(f"Error initializing components: {e}")
        return

    window_name = config.get("camera", {}).get("window_name", "Stellar Control")
    pinned_pos = config.get("camera", {}).get("pinned_position", [0, 0])
    
    cv2.namedWindow(window_name)
    cv2.moveWindow(window_name, pinned_pos[0], pinned_pos[1])

    print("System active. Press 'q' to exit.")
    print("Move index finger to control cursor. Pinch index and thumb to click.")

    try:
        while True:
            # 1. Vision Layer: Get Frame & Landmarks
            img, results, shape = vision.get_frame_info()
            
            if img is None:
                print("Failed to capture image.")
                break

            # 2. Agent Layer: Process Intent
            if results.multi_hand_landmarks:
                # Assume single hand for v1
                landmarks = results.multi_hand_landmarks[0]
                agent.process_gestures(landmarks, shape)
            
            # 3. Debug Display
            if results.multi_hand_landmarks:
                 agent.draw_debug_managed(img, results.multi_hand_landmarks[0])
            else:
                 agent.draw_debug_managed(img, None)
            
            cv2.imshow(window_name, img)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
                
    except KeyboardInterrupt:
        print("Stopping...")
    finally:
        vision.release()
        cv2.destroyAllWindows()
        print("System shutdown.")

if __name__ == "__main__":
    main()
