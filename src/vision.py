import cv2
import mediapipe as mp
import numpy as np

class VisionEngine:
    def __init__(self, max_num_hands=1, min_detection_confidence=0.7, min_tracking_confidence=0.5):
        """
        Initialize the VisionEngine with MediaPipe Hands.
        """
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=max_num_hands,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.cap = cv2.VideoCapture(0)
        
        if not self.cap.isOpened():
            raise RuntimeError("Could not access webcam.")

    def get_frame_info(self):
        """
        Captures a frame from the webcam and processes it for hand landmarks.
        Returns:
            frame: The processed image (with drawings if applicable).
            results: The MediaPipe hands results object.
            frame_shape: (height, width) of the frame.
        """
        success, img = self.cap.read()
        if not success:
            return None, None, None

        # Flip the image horizontally for a later selfie-view display
        img = cv2.flip(img, 1)
        
        # Convert the BGR image to RGB
        imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Process the image and find hands
        results = self.hands.process(imgRGB)
        
        h, w, c = img.shape
        
        if results.multi_hand_landmarks:
            # Drawing handled in Agent for Sci-Fi HUD
            pass
            # for hand_landmarks in results.multi_hand_landmarks:
            #     self.mp_draw.draw_landmarks(img, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
        
        return img, results, (h, w)

    def release(self):
        """
        Release the webcam resource.
        """
        self.cap.release()

if __name__ == "__main__":
    # Simple test
    vision = VisionEngine()
    try:
        while True:
            img, results, shape = vision.get_frame_info()
            if img is None:
                break
            
            cv2.imshow("Vision Engine Test", img)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    finally:
        vision.release()
        cv2.destroyAllWindows()
