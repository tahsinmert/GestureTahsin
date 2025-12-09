# GestureTahsin

A modern gesture control system for macOS that uses your webcam to control your computer through hand gestures. Built with OpenCV and MediaPipe.

## Features

- **Index Finger Mouse Control**: Control your mouse cursor with your index finger
- **Thumb + Index Click**: Click by bringing your thumb and index finger together
- **Hand Gestures**: Multiple gesture commands for various actions
- **Palm Swipe**: Switch between applications with palm swipes
- **Real-time Tracking**: High FPS smooth control with MediaPipe Hands

## Installation

### 1. Activate Conda Environment

This project requires Python 3.11 (MediaPipe doesn't support Python 3.13 yet). The conda environment is already set up:

```bash
conda activate gesture_control
```

If the environment doesn't exist, create it:

```bash
conda create -n gesture_control python=3.11 -y
conda activate gesture_control
```

### 2. Install Required Packages

```bash
pip install -r requirements.txt
```

### 3. macOS Permissions

On macOS, you need to grant the following permissions:

1. **Camera Permission**: System Preferences > Security & Privacy > Camera
2. **Screen Recording Permission**: System Preferences > Security & Privacy > Screen Recording
3. **Accessibility Permission**: System Preferences > Security & Privacy > Accessibility

When you run the application in Terminal, macOS will automatically request these permissions. You can also grant them manually from System Preferences.

## Usage

### Quick Start

```bash
# Activate conda environment
conda activate gesture_control

# Start with GUI (RECOMMENDED)
python gui_controller.py
```

### GUI Mode (Recommended)

```bash
python gui_controller.py
```

The GUI provides:
- Professional interface
- Live camera preview
- Settings panel
- Statistics and logs

### Command Line Mode

```bash
python advanced_gesture_controller.py
```

Keyboard shortcuts:
- `q`: Exit
- `p`: Pause/Resume
- `r`: Reset statistics
- `s`: Show statistics

## Gesture Commands

### Index Finger Mouse Control

- **Index Finger Movement**: Move your index finger to control the mouse cursor
- **Thumb + Index Together**: Click
- **Automatic Calibration**: Learns your movement area in the first 2 seconds
- **Smooth Movement**: Mouse movements are automatically smoothed
- **High Precision**: Real-time tracking with MediaPipe Hands

### Hand Gestures

- **👊 Fist**: Click
- **👉 Index Finger**: Toggle mouse control (when active, move your index finger to control the mouse)
- **✌️ Peace Sign**: Right click
- **👌 OK Sign**: Double click
- **✋ Three Fingers**: Toggle scroll mode
- **🖐️ Open Hand**: Scroll up (when scroll mode is active)

### Palm Swipes

- **✋ Palm Swipe Left**: Switch to previous application
- **✋ Palm Swipe Right**: Switch to next application

## Tips

### For Index Finger Mouse Control:

1. Use good lighting
2. Point your index finger toward the camera
3. Move in different directions during the first 2 seconds for calibration
4. Bring your thumb close to your index finger to click
5. Keep your hand 30-60 cm away from the camera (ideal distance)
6. Show your index finger clearly

### For Hand Gestures:

1. Use under good lighting
2. Face the camera directly
3. Make gestures clearly and slowly
4. Press 'q' to exit

## Troubleshooting

### Camera won't open
- Make sure Terminal has camera permission
- Another application might be using the camera

### Mouse doesn't move
- Make sure accessibility permission is granted
- Activate mouse control with index finger gesture

### Commands don't work
- Make sure macOS shortcuts are enabled in System Preferences
- Try making gestures more clearly

### Index finger not tracked
- Move your hand closer to the camera
- Use better lighting
- Show your index finger clearly
- Move in different directions during calibration
- Another hand detection application might be running

## Technical Details

- **OpenCV**: Camera access and image processing
- **MediaPipe Hands**: Hand position detection
- **MediaPipe Pose**: Body position detection
- **PyAutoGUI**: Computer control (mouse and keyboard)

## License

This project is for educational purposes.

## Author

**Tahsin Mert Mutlu**

- LinkedIn: [tahsinmertmutlu](https://www.linkedin.com/in/tahsinmertmutlu)
- Instagram: [@tahsin_mert_official](https://www.instagram.com/tahsin_mert_official/)
