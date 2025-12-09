import cv2
import mediapipe as mp
import pyautogui
import numpy as np
import time
import json
import os
from typing import Tuple, Optional, Dict, List
from collections import deque
from datetime import datetime
import threading
import queue

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.01


class AdvancedGestureController:
    def __init__(self, config_file: str = "gesture_config.json"):
        self.config_file = config_file
        self.config = self.load_config()
        
        self.mp_hands = mp.solutions.hands
        self.mp_pose = mp.solutions.pose
        self.mp_face_mesh = mp.solutions.face_mesh
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=self.config.get('hand_detection_confidence', 0.8),
            min_tracking_confidence=self.config.get('hand_tracking_confidence', 0.8)
        )
        
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            min_detection_confidence=self.config.get('pose_detection_confidence', 0.7),
            min_tracking_confidence=self.config.get('pose_tracking_confidence', 0.7)
        )
        
        self.screen_width, self.screen_height = pyautogui.size()
        
        self.mouse_smoothing = self.config.get('mouse_smoothing', 0.1)
        self.mouse_sensitivity = self.config.get('mouse_sensitivity', 1.0)
        self.previous_mouse_pos = None
        self.mouse_positions = deque(maxlen=self.config.get('smoothing_buffer', 3))
        
        self.click_threshold = self.config.get('click_threshold', 0.03)
        self.click_cooldown = self.config.get('click_cooldown', 0.3)
        self.last_click_time = 0
        
        self.swipe_threshold = self.config.get('swipe_threshold', 0.1)
        self.swipe_cooldown = self.config.get('swipe_cooldown', 0.8)
        self.last_swipe_time = 0
        self.palm_positions = deque(maxlen=10)
        
        self.stats = {
            'clicks': 0,
            'swipes': 0,
            'app_switches': 0,
            'session_start': datetime.now(),
            'total_movement': 0
        }
        
        self.gesture_history = deque(maxlen=50)
        self.last_gesture_time = {}
        
        self.active_hands = {}
        
        self.sound_enabled = self.config.get('sound_enabled', False)
        
        self.auto_pause_enabled = self.config.get('auto_pause_enabled', False)
        self.auto_pause_time = self.config.get('auto_pause_time', 300)
        self.last_activity_time = time.time()
        
        self.is_running = False
        self.is_paused = False
        
    def load_config(self) -> Dict:
        default_config = {
            'mouse_smoothing': 0.1,
            'mouse_sensitivity': 1.0,
            'click_threshold': 0.03,
            'click_cooldown': 0.3,
            'swipe_threshold': 0.1,
            'swipe_cooldown': 0.8,
            'hand_detection_confidence': 0.8,
            'hand_tracking_confidence': 0.8,
            'pose_detection_confidence': 0.7,
            'pose_tracking_confidence': 0.7,
            'smoothing_buffer': 3,
            'sound_enabled': False,
            'auto_pause_enabled': False,
            'auto_pause_time': 300,
            'gesture_shortcuts': {
                'fist': 'click',
                'peace': 'right_click',
                'ok': 'double_click',
                'three': 'scroll_mode',
                'open': 'scroll_up'
            }
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    user_config = json.load(f)
                    default_config.update(user_config)
            except:
                pass
        
        return default_config
    
    def save_config(self):
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=4)
        except Exception as e:
            print(f"Failed to save settings: {e}")
    
    def calculate_distance(self, point1: Tuple[float, float], 
                          point2: Tuple[float, float]) -> float:
        return np.sqrt((point1[0] - point2[0])**2 + (point1[1] - point2[1])**2)
    
    def get_index_finger_position(self, landmarks) -> Optional[Tuple[float, float]]:
        try:
            index_tip = landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
            return (index_tip.x, index_tip.y)
        except:
            return None
    
    def get_palm_position(self, landmarks) -> Optional[Tuple[float, float]]:
        try:
            wrist = landmarks.landmark[self.mp_hands.HandLandmark.WRIST]
            return (wrist.x, wrist.y)
        except:
            return None
    
    def detect_hand_gesture(self, landmarks) -> Optional[str]:
        if not landmarks:
            return None
        
        thumb_tip = landmarks.landmark[self.mp_hands.HandLandmark.THUMB_TIP]
        index_tip = landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
        middle_tip = landmarks.landmark[self.mp_hands.HandLandmark.MIDDLE_FINGER_TIP]
        ring_tip = landmarks.landmark[self.mp_hands.HandLandmark.RING_FINGER_TIP]
        pinky_tip = landmarks.landmark[self.mp_hands.HandLandmark.PINKY_TIP]
        
        thumb_ip = landmarks.landmark[self.mp_hands.HandLandmark.THUMB_IP]
        index_pip = landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_PIP]
        middle_pip = landmarks.landmark[self.mp_hands.HandLandmark.MIDDLE_FINGER_PIP]
        ring_pip = landmarks.landmark[self.mp_hands.HandLandmark.RING_FINGER_PIP]
        pinky_pip = landmarks.landmark[self.mp_hands.HandLandmark.PINKY_PIP]
        
        fingers_up = []
        
        if thumb_tip.x > thumb_ip.x:
            fingers_up.append(1)
        else:
            fingers_up.append(0)
        
        for tip, pip in [(index_tip, index_pip), (middle_tip, middle_pip), 
                         (ring_tip, ring_pip), (pinky_tip, pinky_pip)]:
            if tip.y < pip.y:
                fingers_up.append(1)
            else:
                fingers_up.append(0)
        
        total_fingers = sum(fingers_up)
        
        if total_fingers == 0:
            return "fist"
        elif total_fingers == 1 and fingers_up[1] == 1:
            return "point"
        elif total_fingers == 2 and fingers_up[1] == 1 and fingers_up[2] == 1:
            return "peace"
        elif total_fingers == 3:
            return "three"
        elif total_fingers == 4:
            return "four"
        elif total_fingers == 5:
            return "open"
        elif fingers_up[0] == 1 and fingers_up[1] == 1 and total_fingers == 2:
            return "ok"
        
        return None
    
    def is_click_gesture(self, landmarks) -> bool:
        try:
            thumb_tip = landmarks.landmark[self.mp_hands.HandLandmark.THUMB_TIP]
            index_tip = landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
            
            thumb_pos = (thumb_tip.x, thumb_tip.y)
            index_pos = (index_tip.x, index_tip.y)
            
            distance = self.calculate_distance(thumb_pos, index_pos)
            return distance < self.click_threshold
        except:
            return False
    
    def detect_palm_swipe(self, landmarks) -> Optional[str]:
        palm_pos = self.get_palm_position(landmarks)
        if not palm_pos:
            return None
        
        self.palm_positions.append(palm_pos)
        
        if len(self.palm_positions) < 5:
            return None
        
        recent_positions = list(self.palm_positions)[-5:]
        x_coords = [p[0] for p in recent_positions]
        x_movement = x_coords[-1] - x_coords[0]
        
        current_time = time.time()
        if current_time - self.last_swipe_time < self.swipe_cooldown:
            return None
        
        if x_movement < -self.swipe_threshold:
            self.last_swipe_time = current_time
            return "left"
        elif x_movement > self.swipe_threshold:
            self.last_swipe_time = current_time
            return "right"
        
        return None
    
    def map_to_screen(self, finger_x: float, finger_y: float, 
                     frame_width: int, frame_height: int) -> Tuple[int, int]:
        """İşaret parmağı pozisyonunu ekran koordinatlarına map et"""
        screen_x = int(finger_x * self.screen_width * self.mouse_sensitivity)
        screen_y = int(finger_y * self.screen_height * self.mouse_sensitivity)
        
        screen_x = max(0, min(self.screen_width - 1, screen_x))
        screen_y = max(0, min(self.screen_height - 1, screen_y))
        
        return screen_x, screen_y
    
    def smooth_mouse_movement(self, target_x: int, target_y: int) -> Tuple[int, int]:
        if self.previous_mouse_pos:
            prev_x, prev_y = self.previous_mouse_pos
            smooth_x = int(self.mouse_smoothing * prev_x + (1 - self.mouse_smoothing) * target_x)
            smooth_y = int(self.mouse_smoothing * prev_y + (1 - self.mouse_smoothing) * target_y)
        else:
            smooth_x, smooth_y = target_x, target_y
        
        self.previous_mouse_pos = (smooth_x, smooth_y)
        
        if self.previous_mouse_pos:
            movement = self.calculate_distance(
                (smooth_x, smooth_y),
                self.previous_mouse_pos
            )
            self.stats['total_movement'] += movement
        
        return smooth_x, smooth_y
    
    def execute_gesture(self, gesture: str, hand_side: str = "right"):
        current_time = time.time()
        
        if gesture in self.last_gesture_time:
            if current_time - self.last_gesture_time[gesture] < 0.5:
                return
        
        self.last_gesture_time[gesture] = current_time
        self.gesture_history.append({
            'gesture': gesture,
            'hand': hand_side,
            'time': datetime.now().isoformat()
        })
        
        shortcut = self.config.get('gesture_shortcuts', {}).get(gesture)
        
        if gesture == "fist" or shortcut == 'click':
            pyautogui.click()
            self.stats['clicks'] += 1
            print("👊 Click")
            
        elif gesture == "peace" or shortcut == 'right_click':
            pyautogui.rightClick()
            self.stats['clicks'] += 1
            print("✌️ Right click")
            
        elif gesture == "ok" or shortcut == 'double_click':
            pyautogui.doubleClick()
            self.stats['clicks'] += 1
            print("👌 Double click")
    
    def control_mouse(self, landmarks, frame_width: int, frame_height: int):
        if self.is_paused:
            return
        
        finger_pos = self.get_index_finger_position(landmarks)
        if not finger_pos:
            return
        
        finger_x, finger_y = finger_pos
        screen_x, screen_y = self.map_to_screen(finger_x, finger_y, frame_width, frame_height)
        smooth_x, smooth_y = self.smooth_mouse_movement(screen_x, screen_y)
        
        try:
            pyautogui.moveTo(smooth_x, smooth_y, duration=0.0)
            self.last_activity_time = time.time()
        except Exception as e:
            print(f"Mouse movement error: {e}")
        
        current_time = time.time()
        if self.is_click_gesture(landmarks):
            if current_time - self.last_click_time > self.click_cooldown:
                try:
                    pyautogui.click()
                    self.last_click_time = current_time
                    self.stats['clicks'] += 1
                    print("👆 Click")
                except Exception as e:
                    print(f"Click error: {e}")
    
    def process_frame(self, frame):
        if not self.is_running:
            return frame
        
        frame_height, frame_width = frame.shape[:2]
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb_frame.flags.writeable = False
        
        hand_results = self.hands.process(rgb_frame)
        pose_results = self.pose.process(rgb_frame)
        
        rgb_frame.flags.writeable = True
        
        if self.auto_pause_enabled:
            if time.time() - self.last_activity_time > self.auto_pause_time:
                self.is_paused = True
        
        if hand_results.multi_hand_landmarks:
            for idx, hand_landmarks in enumerate(hand_results.multi_hand_landmarks):
                hand_side = hand_results.multi_handedness[idx].classification[0].label.lower()
                
                swipe_direction = self.detect_palm_swipe(hand_landmarks)
                if swipe_direction:
                    if swipe_direction == "left":
                        pyautogui.hotkey('cmd', 'shift', 'tab')
                        self.stats['app_switches'] += 1
                        self.stats['swipes'] += 1
                        print("⬅️ Previous app")
                    elif swipe_direction == "right":
                        pyautogui.hotkey('cmd', 'tab')
                        self.stats['app_switches'] += 1
                        self.stats['swipes'] += 1
                        print("➡️ Next app")
                
                self.control_mouse(hand_landmarks, frame_width, frame_height)
                
                gesture = self.detect_hand_gesture(hand_landmarks)
                if gesture:
                    self.execute_gesture(gesture, hand_side)
                
                self.mp_drawing.draw_landmarks(
                    frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS,
                    self.mp_drawing_styles.get_default_hand_landmarks_style(),
                    self.mp_drawing_styles.get_default_hand_connections_style()
                )
                
                index_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
                index_x = int(index_tip.x * frame_width)
                index_y = int(index_tip.y * frame_height)
                cv2.circle(frame, (index_x, index_y), 10, (0, 255, 0), -1)
                cv2.circle(frame, (index_x, index_y), 15, (0, 255, 0), 2)
                
                thumb_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.THUMB_TIP]
                thumb_x = int(thumb_tip.x * frame_width)
                thumb_y = int(thumb_tip.y * frame_height)
                
                if self.is_click_gesture(hand_landmarks):
                    cv2.circle(frame, (thumb_x, thumb_y), 8, (0, 0, 255), -1)
                    cv2.putText(frame, "CLICK!", (index_x + 20, index_y),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                else:
                    cv2.circle(frame, (thumb_x, thumb_y), 8, (255, 255, 0), -1)
                
                wrist = hand_landmarks.landmark[self.mp_hands.HandLandmark.WRIST]
                wrist_x = int(wrist.x * frame_width)
                wrist_y = int(wrist.y * frame_height)
                cv2.circle(frame, (wrist_x, wrist_y), 6, (255, 0, 255), -1)
        
        status_color = (0, 255, 0) if not self.is_paused else (0, 0, 255)
        status_text = "Active" if not self.is_paused else "Paused"
        cv2.putText(frame, f"Status: {status_text}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
        
        cv2.putText(frame, f"Clicks: {self.stats['clicks']}", (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(frame, f"Swipes: {self.stats['swipes']}", (10, 80),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        return frame
    
    def get_stats(self) -> Dict:
        session_duration = (datetime.now() - self.stats['session_start']).total_seconds()
        return {
            **self.stats,
            'session_duration': session_duration,
            'clicks_per_minute': (self.stats['clicks'] / session_duration * 60) if session_duration > 0 else 0
        }
    
    def reset_stats(self):
        self.stats = {
            'clicks': 0,
            'swipes': 0,
            'app_switches': 0,
            'session_start': datetime.now(),
            'total_movement': 0
        }
    
    def run(self):
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        if not cap.isOpened():
            print("Error: Camera could not be opened!")
            return
        
        self.is_running = True
        
        print("=" * 60)
        print("GestureTahsin")
        print("=" * 60)
        print("\nUsage:")
        print("  👆 Index finger: Mouse control")
        print("  👍 Thumb + Index: Click")
        print("  👊 Fist: Click")
        print("  ✌️ Peace: Right click")
        print("  👌 OK: Double click")
        print("  ✋ Palm swipe left: Previous app")
        print("  ✋ Palm swipe right: Next app")
        print("  ⌨️  'q': Exit")
        print("  ⌨️  'p': Pause/Resume")
        print("  ⌨️  'r': Reset statistics")
        print("=" * 60)
        
        frame_count = 0
        fps_start_time = time.time()
        
        while self.is_running:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame = cv2.flip(frame, 1)
            processed_frame = self.process_frame(frame)
            
            # FPS
            frame_count += 1
            if frame_count % 30 == 0:
                fps = 30 / (time.time() - fps_start_time)
                fps_start_time = time.time()
                cv2.putText(processed_frame, f"FPS: {fps:.1f}",
                           (10, processed_frame.shape[0] - 20),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            cv2.imshow('GestureTahsin', processed_frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('p'):
                self.is_paused = not self.is_paused
                print(f"Status: {'Paused' if self.is_paused else 'Resumed'}")
            elif key == ord('r'):
                self.reset_stats()
                print("Statistics reset")
            elif key == ord('s'):
                stats = self.get_stats()
                print("\n=== STATISTICS ===")
                print(f"Clicks: {stats['clicks']}")
                print(f"Swipes: {stats['swipes']}")
                print(f"App Switches: {stats['app_switches']}")
                print(f"Session Duration: {stats['session_duration']:.1f} seconds")
                print(f"Clicks Per Minute: {stats['clicks_per_minute']:.1f}")
                print("=" * 20)
        
        cap.release()
        cv2.destroyAllWindows()
        self.hands.close()
        self.pose.close()
        self.save_config()
        print("\nCamera closed. Goodbye!")


if __name__ == "__main__":
    controller = AdvancedGestureController()
    controller.run()

