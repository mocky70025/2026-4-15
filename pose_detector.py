import os
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    PoseLandmarker, PoseLandmarkerOptions, RunningMode,
)
from config import (
    PUNCH_DX_THRESHOLD, PUNCH_DY_THRESHOLD, JUMP_DY_THRESHOLD,
    KICK_DY_THRESHOLD, KICK_COOLDOWN_FRAMES,
    VISIBILITY_THRESHOLD, COOLDOWN_FRAMES,
)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(SCRIPT_DIR, "pose_landmarker_lite.task")


class ActionDetector:
    def __init__(self):
        self.cooldowns = {
            "jump": 0, "punch_left": 0, "punch_right": 0,
            "kick_left": 0, "kick_right": 0,
        }

    def try_action(self, action):
        if self.cooldowns[action] > 0:
            return False
        if "kick" in action:
            self.cooldowns[action] = KICK_COOLDOWN_FRAMES
        else:
            self.cooldowns[action] = COOLDOWN_FRAMES
        return True

    def tick(self):
        for k in self.cooldowns:
            if self.cooldowns[k] > 0:
                self.cooldowns[k] -= 1


class PoseDetector:
    def __init__(self):
        self.cap = cv2.VideoCapture(0)
        options = PoseLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=MODEL_PATH),
            running_mode=RunningMode.VIDEO,
            min_pose_detection_confidence=0.5,
            min_tracking_confidence=0.5,
            num_poses=1,
        )
        self.landmarker = PoseLandmarker.create_from_options(options)
        self.action_detector = ActionDetector()
        self.frame_ts = 0

    def _detect_action(self, landmarks):
        lm = landmarks

        left_shoulder = lm[11]
        right_shoulder = lm[12]
        left_wrist = lm[15]
        right_wrist = lm[16]

        required = [left_shoulder, right_shoulder, left_wrist, right_wrist]
        if not all(p.visibility > VISIBILITY_THRESHOLD for p in required):
            return None

        # Jump: both wrists above shoulders
        if (left_wrist.y < left_shoulder.y - JUMP_DY_THRESHOLD and
                right_wrist.y < right_shoulder.y - JUMP_DY_THRESHOLD):
            if self.action_detector.try_action("jump"):
                return "jump"

        # Right punch: right wrist extends far to the right of right shoulder
        dx_r = right_wrist.x - right_shoulder.x
        dy_r = abs(right_wrist.y - right_shoulder.y)
        if dx_r > PUNCH_DX_THRESHOLD and dy_r < PUNCH_DY_THRESHOLD:
            if self.action_detector.try_action("punch_right"):
                return "punch_right"

        # Left punch: left wrist extends far to the left of left shoulder
        dx_l = left_shoulder.x - left_wrist.x
        dy_l = abs(left_wrist.y - left_shoulder.y)
        if dx_l > PUNCH_DX_THRESHOLD and dy_l < PUNCH_DY_THRESHOLD:
            if self.action_detector.try_action("punch_left"):
                return "punch_left"

        # Kick detection using ankle/knee landmarks
        # Right foot kick → attacks LEFT, Left foot kick → attacks RIGHT
        left_knee = lm[25]
        right_knee = lm[26]
        left_ankle = lm[27]
        right_ankle = lm[28]

        # Right foot kick: right ankle rises above right knee
        if (right_ankle.visibility > VISIBILITY_THRESHOLD and
                right_knee.visibility > VISIBILITY_THRESHOLD):
            if right_knee.y - right_ankle.y > KICK_DY_THRESHOLD:
                if self.action_detector.try_action("kick_left"):
                    return "kick_left"  # right foot → attack left

        # Left foot kick: left ankle rises above left knee
        if (left_ankle.visibility > VISIBILITY_THRESHOLD and
                left_knee.visibility > VISIBILITY_THRESHOLD):
            if left_knee.y - left_ankle.y > KICK_DY_THRESHOLD:
                if self.action_detector.try_action("kick_right"):
                    return "kick_right"  # left foot → attack right

        return None

    def get_action_and_frame(self):
        self.action_detector.tick()
        ret, frame = self.cap.read()
        if not ret:
            return None, None
        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        self.frame_ts += 33
        result = self.landmarker.detect_for_video(mp_image, self.frame_ts)
        action = None
        has_pose = False
        landmarks = None
        if result.pose_landmarks and len(result.pose_landmarks) > 0:
            has_pose = True
            landmarks = result.pose_landmarks[0]
            action = self._detect_action(landmarks)
        return action, rgb, has_pose, landmarks

    def release(self):
        self.cap.release()
        self.landmarker.close()


if __name__ == "__main__":
    detector = PoseDetector()
    print("Pose detector running. Press Ctrl+C to quit.")
    try:
        while True:
            action, frame, has_pose, lm = detector.get_action_and_frame()
            if action:
                print(f"Action: {action}")
    except KeyboardInterrupt:
        pass
    finally:
        detector.release()
        print("Released.")
