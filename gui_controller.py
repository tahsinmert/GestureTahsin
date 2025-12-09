import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import queue
import json
from advanced_gesture_controller import AdvancedGestureController
import cv2
from PIL import Image, ImageTk
import numpy as np
import webbrowser


class GestureControlGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("GestureTahsin")
        self.root.geometry("1200x800")
        self.root.configure(bg='#1e1e1e')
        
        
        self.controller = None
        self.is_running = False
        self.video_thread = None
        self.frame_queue = queue.Queue(maxsize=2)
        
        self.create_widgets()
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        left_panel = ttk.LabelFrame(main_frame, text="Camera View", padding="10")
        left_panel.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        video_container = tk.Frame(left_panel, bg='black')
        video_container.pack(padx=5, pady=5)
        video_container.pack_propagate(False)
        
        self.video_label = tk.Label(video_container, bg='black', text="Click 'Start' to view camera feed", 
                                   fg='white', font=('Arial', 12))
        self.video_label.pack()
        
        video_container.config(width=660, height=500)
        
        control_frame = ttk.Frame(left_panel)
        control_frame.pack(pady=10)
        
        self.start_btn = ttk.Button(control_frame, text="▶ Start", command=self.start_controller, width=15)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(control_frame, text="⏹ Stop", command=self.stop_controller, width=15, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        self.pause_btn = ttk.Button(control_frame, text="⏸ Pause", command=self.pause_controller, width=15, state=tk.DISABLED)
        self.pause_btn.pack(side=tk.LEFT, padx=5)
        
        right_panel = ttk.Frame(main_frame)
        right_panel.grid(row=0, column=2, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5)
        
        notebook = ttk.Notebook(right_panel)
        notebook.pack(fill=tk.BOTH, expand=True)
        
        settings_frame = ttk.Frame(notebook, padding="10")
        notebook.add(settings_frame, text="⚙️ Settings")
        self.create_settings_tab(settings_frame)
        
        stats_frame = ttk.Frame(notebook, padding="10")
        notebook.add(stats_frame, text="📊 Statistics")
        self.create_stats_tab(stats_frame)
        
        gestures_frame = ttk.Frame(notebook, padding="10")
        notebook.add(gestures_frame, text="👋 Gestures")
        self.create_gestures_tab(gestures_frame)
        
        log_frame = ttk.Frame(notebook, padding="10")
        notebook.add(log_frame, text="📝 Log")
        self.create_log_tab(log_frame)
        
        about_frame = ttk.Frame(notebook, padding="10")
        notebook.add(about_frame, text="ℹ️ About")
        self.create_about_tab(about_frame)
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=2)
        main_frame.columnconfigure(2, weight=1)
        main_frame.rowconfigure(0, weight=1)
    
    def create_settings_tab(self, parent):
        mouse_frame = ttk.LabelFrame(parent, text="Mouse Settings", padding="10")
        mouse_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(mouse_frame, text="Smoothing:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.smoothing_var = tk.DoubleVar(value=0.1)
        smoothing_scale = ttk.Scale(mouse_frame, from_=0.0, to=1.0, variable=self.smoothing_var, orient=tk.HORIZONTAL)
        smoothing_scale.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        self.smoothing_label = ttk.Label(mouse_frame, text="0.1")
        self.smoothing_label.grid(row=0, column=2)
        smoothing_scale.configure(command=lambda v: self.smoothing_label.config(text=f"{float(v):.2f}"))
        
        ttk.Label(mouse_frame, text="Sensitivity:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.sensitivity_var = tk.DoubleVar(value=1.0)
        sensitivity_scale = ttk.Scale(mouse_frame, from_=0.5, to=2.0, variable=self.sensitivity_var, orient=tk.HORIZONTAL)
        sensitivity_scale.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=5)
        self.sensitivity_label = ttk.Label(mouse_frame, text="1.0")
        self.sensitivity_label.grid(row=1, column=2)
        sensitivity_scale.configure(command=lambda v: self.sensitivity_label.config(text=f"{float(v):.2f}"))
        
        mouse_frame.columnconfigure(1, weight=1)
        
        click_frame = ttk.LabelFrame(parent, text="Click Settings", padding="10")
        click_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(click_frame, text="Click Threshold:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.click_threshold_var = tk.DoubleVar(value=0.03)
        click_scale = ttk.Scale(click_frame, from_=0.01, to=0.1, variable=self.click_threshold_var, orient=tk.HORIZONTAL)
        click_scale.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        self.click_threshold_label = ttk.Label(click_frame, text="0.03")
        self.click_threshold_label.grid(row=0, column=2)
        click_scale.configure(command=lambda v: self.click_threshold_label.config(text=f"{float(v):.3f}"))
        
        ttk.Label(click_frame, text="Cooldown (s):").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.click_cooldown_var = tk.DoubleVar(value=0.3)
        cooldown_scale = ttk.Scale(click_frame, from_=0.1, to=1.0, variable=self.click_cooldown_var, orient=tk.HORIZONTAL)
        cooldown_scale.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=5)
        self.cooldown_label = ttk.Label(click_frame, text="0.3")
        self.cooldown_label.grid(row=1, column=2)
        cooldown_scale.configure(command=lambda v: self.cooldown_label.config(text=f"{float(v):.2f}"))
        
        click_frame.columnconfigure(1, weight=1)
        
        ttk.Button(parent, text="💾 Save Settings", command=self.save_settings).pack(pady=10)
    
    def create_stats_tab(self, parent):
        stats_frame = ttk.Frame(parent)
        stats_frame.pack(fill=tk.BOTH, expand=True)
        
        self.stats_text = scrolledtext.ScrolledText(stats_frame, height=20, width=40, state=tk.DISABLED)
        self.stats_text.pack(fill=tk.BOTH, expand=True)
        
        ttk.Button(stats_frame, text="🔄 Refresh", command=self.update_stats).pack(pady=5)
        ttk.Button(stats_frame, text="🗑️ Reset", command=self.reset_stats).pack(pady=5)
        
        self.update_stats()
    
    def create_gestures_tab(self, parent):
        gestures_frame = ttk.Frame(parent)
        gestures_frame.pack(fill=tk.BOTH, expand=True)
        
        info_text = """
GESTURE COMMANDS:

👆 Index Finger
   → Mouse control

👍 Thumb + Index
   → Click

👊 Fist
   → Click

✌️ Peace Sign
   → Right click

👌 OK Sign
   → Double click

✋ Three Fingers
   → Scroll mode

🖐️ Open Hand
   → Scroll up

✋ Palm Swipe Left
   → Previous app

✋ Palm Swipe Right
   → Next app

KEYBOARD SHORTCUTS:

'q' → Exit
'p' → Pause/Resume
'r' → Reset statistics
's' → Show statistics
        """
        
        info_label = tk.Label(gestures_frame, text=info_text, justify=tk.LEFT, font=('Arial', 10))
        info_label.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def create_log_tab(self, parent):
        log_frame = ttk.Frame(parent)
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=20, width=40, state=tk.DISABLED)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        ttk.Button(log_frame, text="🗑️ Clear", command=self.clear_log).pack(pady=5)
    
    def log(self, message):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, f"[{self.get_timestamp()}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def get_timestamp(self):
        from datetime import datetime
        return datetime.now().strftime("%H:%M:%S")
    
    def start_controller(self):
        if self.is_running:
            return
        
        try:
            self.log("Starting controller...")
            
            self.video_label.config(text="", bg='black', image='')
            if hasattr(self, '_waiting_shown'):
                delattr(self, '_waiting_shown')
            
            self.controller = AdvancedGestureController()
            self.controller.is_running = True
            self.is_running = True
            
            self.apply_settings()
            
            self.start_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)
            self.pause_btn.config(state=tk.NORMAL)
            
            self.update_video()
            
            self.video_thread = threading.Thread(target=self.video_loop, daemon=True)
            self.video_thread.start()
            
            import time
            time.sleep(0.1)
            
            self.update_stats_periodically()
            
            self.log("Controller started - Opening camera...")
            self.root.after(500, lambda: messagebox.showinfo("Success", "Controller started!\nLoading camera feed..."))
        except Exception as e:
            import traceback
            error_msg = f"{e}\n{traceback.format_exc()}"
            self.log(f"Error: {error_msg}")
            self.is_running = False
            self.video_label.config(text=f"Error: {e}", fg='red')
            messagebox.showerror("Error", f"Failed to start controller: {e}")
    
    def stop_controller(self):
        if not self.is_running:
            return
        
        self.is_running = False
        if self.controller:
            self.controller.is_running = False
        
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.pause_btn.config(state=tk.DISABLED)
        
        self.log("Controller stopped")
    
    def pause_controller(self):
        if not self.controller:
            return
        
        self.controller.is_paused = not self.controller.is_paused
        status = "paused" if self.controller.is_paused else "resumed"
        self.log(f"Controller {status}")
    
    def video_loop(self):
        cap = None
        try:
            self.log("Opening camera...")
            cap = cv2.VideoCapture(0)
            
            if not cap.isOpened():
                error_msg = "Camera could not be opened! Check permissions."
                self.log(error_msg)
                self.root.after(0, lambda: self.video_label.config(text=error_msg, fg='red'))
                self.root.after(0, lambda: messagebox.showerror("Error", error_msg))
                self.is_running = False
                return
            
            self.log("Camera opened!")
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_FPS, 30)
            
            frame_count = 0
            
            while self.is_running:
                ret, frame = cap.read()
                if not ret:
                    self.log("Camera read error - frame not received")
                    break
                
                frame = cv2.flip(frame, 1)
                
                if self.controller and self.controller.is_running:
                    try:
                        frame = self.controller.process_frame(frame)
                    except Exception as e:
                        self.log(f"Frame processing error: {e}")
                
                try:
                    self.frame_queue.put_nowait(frame)
                except queue.Full:
                    try:
                        self.frame_queue.get_nowait()
                        self.frame_queue.put_nowait(frame)
                    except queue.Empty:
                        pass
                
                frame_count += 1
                if frame_count % 30 == 0:
                    self.root.after(0, self.update_stats)
                
                import time
                time.sleep(0.03)
            
            if cap:
                cap.release()
            self.log("Video loop ended")
        except Exception as e:
            import traceback
            error_msg = f"{e}\n{traceback.format_exc()}"
            self.log(f"Video loop error: {error_msg}")
            self.root.after(0, lambda: self.video_label.config(text=f"Video error: {e}", fg='red'))
            self.root.after(0, lambda: messagebox.showerror("Error", f"Video error: {e}"))
            if cap:
                cap.release()
            self.is_running = False
    
    def update_video(self):
        try:
            frame = self.frame_queue.get_nowait()
            
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            label_width = 640
            label_height = 480
            
            frame_height, frame_width = frame_rgb.shape[:2]
            
            scale = min(label_width / frame_width, label_height / frame_height)
            new_width = int(frame_width * scale)
            new_height = int(frame_height * scale)
            
            if new_width > 0 and new_height > 0:
                frame_resized = cv2.resize(frame_rgb, (new_width, new_height))
            else:
                frame_resized = frame_rgb
                new_width = frame_width
                new_height = frame_height
            
            frame_pil = Image.fromarray(frame_resized)
            frame_tk = ImageTk.PhotoImage(image=frame_pil)
            
            self.video_label.configure(image=frame_tk, text="")
            self.video_label.image = frame_tk
            
        except queue.Empty:
            if self.is_running:
                if not hasattr(self, '_waiting_shown'):
                    self.video_label.config(text="Loading camera...", fg='yellow', image='')
                    self._waiting_shown = True
        except Exception as e:
            self.log(f"Video update error: {e}")
            if self.is_running:
                self.video_label.config(text=f"Update error: {e}", fg='red', image='')
        
        self.root.after(33, self.update_video)
    
    def apply_settings(self):
        if not self.controller:
            return
        
        self.controller.mouse_smoothing = self.smoothing_var.get()
        self.controller.mouse_sensitivity = self.sensitivity_var.get()
        self.controller.click_threshold = self.click_threshold_var.get()
        self.controller.click_cooldown = self.click_cooldown_var.get()
        
        self.controller.config['mouse_smoothing'] = self.smoothing_var.get()
        self.controller.config['mouse_sensitivity'] = self.sensitivity_var.get()
        self.controller.config['click_threshold'] = self.click_threshold_var.get()
        self.controller.config['click_cooldown'] = self.click_cooldown_var.get()
    
    def save_settings(self):
        self.apply_settings()
        if self.controller:
            self.controller.save_config()
        self.log("Settings saved")
        messagebox.showinfo("Success", "Settings saved!")
    
    def update_stats(self):
        if not self.controller:
            stats_text = "Controller not running."
        else:
            stats = self.controller.get_stats()
            stats_text = f"""
=== STATISTICS ===

Clicks: {stats['clicks']}
Swipes: {stats['swipes']}
App Switches: {stats['app_switches']}
Total Movement: {stats['total_movement']:.2f} px

Session Duration: {stats['session_duration']:.1f} seconds
Clicks Per Minute: {stats['clicks_per_minute']:.1f}

Start Time: {stats['session_start'].strftime('%Y-%m-%d %H:%M:%S')}
            """
        
        self.stats_text.config(state=tk.NORMAL)
        self.stats_text.delete(1.0, tk.END)
        self.stats_text.insert(1.0, stats_text)
        self.stats_text.config(state=tk.DISABLED)
    
    def update_stats_periodically(self):
        if self.is_running:
            self.update_stats()
            self.root.after(2000, self.update_stats_periodically)
    
    def reset_stats(self):
        if self.controller:
            self.controller.reset_stats()
            self.log("Statistics reset")
            self.update_stats()
            messagebox.showinfo("Success", "Statistics reset!")
    
    def clear_log(self):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def create_about_tab(self, parent):
        about_frame = ttk.Frame(parent)
        about_frame.pack(fill=tk.BOTH, expand=True)
        
        title_label = ttk.Label(about_frame, text="GestureTahsin", 
                               font=('Arial', 16, 'bold'))
        title_label.pack(pady=10)
        
        description = """
A modern gesture control system for macOS that uses your webcam 
to control your computer through hand gestures.

Built with OpenCV and MediaPipe.
        """
        desc_label = ttk.Label(about_frame, text=description, justify=tk.CENTER)
        desc_label.pack(pady=10)
        
        author_frame = ttk.LabelFrame(about_frame, text="Author", padding="10")
        author_frame.pack(pady=20, padx=20, fill=tk.X)
        
        author_label = ttk.Label(author_frame, text="Tahsin Mert Mutlu", 
                                 font=('Arial', 12, 'bold'))
        author_label.pack(pady=5)
        
        links_frame = ttk.Frame(author_frame)
        links_frame.pack(pady=10)
        
        linkedin_btn = ttk.Button(links_frame, text="🔗 LinkedIn", 
                                 command=lambda: webbrowser.open("https://www.linkedin.com/in/tahsinmertmutlu"))
        linkedin_btn.pack(side=tk.LEFT, padx=10)
        
        instagram_btn = ttk.Button(links_frame, text="📷 Instagram", 
                                   command=lambda: webbrowser.open("https://www.instagram.com/tahsin_mert_official/"))
        instagram_btn.pack(side=tk.LEFT, padx=10)
        
        license_label = ttk.Label(about_frame, text="This project is for educational purposes.", 
                                  font=('Arial', 9))
        license_label.pack(pady=20)
    
    def on_closing(self):
        self.stop_controller()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = GestureControlGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()

