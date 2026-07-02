# GestureFlow

**GestureFlow** is a modern, lightweight Windows desktop application built with Python and PySide6 that enables system-wide automation triggers using custom gestures drawn anywhere on your screen.

With GestureFlow, you can replace complex keyboard shortcuts with a natural gesture language—drawn dynamically using your mouse or trackpad.

---

## Features

- **Custom Gesture Engine**: Uses an offline, pure-Python implementation of the **$1 (Dollar) Gesture Recognizer** (highly robust, rotation-invariant or rotation-bounded, resampled to 64 points).
- **Translucent Screen Overlay**: Dim your screen with a gorgeous glassmorphic overlay and draw gestures with a glowing neon trail (purple and cyan).
- **Flexible Activation Methods**:
  - **Double-Tap Ctrl/Shift/Alt** (Highly recommended for laptops and touchpads!)
  - **Triple-Tap Trigger Hotkey**
  - **Hold Trigger Hotkey** (Draw while holding, release key to run)
- **Local SQLite Storage**: Saves your custom gestures, template traces, and actions completely offline.
- **Micro-Thumbnails**: Renders a dynamic, miniature visual path of each gesture directly in your dashboard list.
- **Silent Background execution**: Automatically minimizes to the system tray, running in the background without terminal console popups.
- **System Actions Mapped**:
  - Open Chrome / websites.
  - Launch applications or files (.exe, folders, documents).
  - Adjust system volume (Mute/Unmute, Vol Up, Vol Down).
  - Change monitor brightness (Increase, Decrease, set percentage).
  - Simulate key press shortcuts (e.g. `ctrl+shift+esc`, `win+d`).
  - Run custom Command Prompt or PowerShell scripts.

---

## Installation & Setup

### Prerequisites
- Python 3.10 or newer (tested on Python 3.13)
- Windows OS (uses Windows-native keyboard hooks and media key simulators)

### Setup Steps
1. **Clone the Repository:**
   ```bash
   git clone https://github.com/YOUR_USERNAME/gesture-flow.git
   cd gesture-flow
   ```

2. **Create a Virtual Environment & Install Dependencies:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\pip install -r requirements.txt
   ```

3. **Verify the Algorithm (Unit Tests):**
   ```powershell
   .venv\Scripts\python -m unittest test_recognizer.py
   ```

---

## How to Run

### Standard Mode (For configuration & testing)
Run the application with:
```powershell
.venv\Scripts\python main.py
```

### Silent Background Mode (Runs without terminal windows)
Use **`pythonw.exe`** to run the app completely invisibly in the background:
```powershell
.venv\Scripts\pythonw.exe main.py
```

---

## Always Run in Background (Auto-Start on Boot)

To configure GestureFlow to start automatically and silently when Windows boots:
1. Press `Win + R` to open the Run dialog.
2. Type `shell:startup` and press Enter. This opens the Windows Startup directory.
3. Right-click, select **New -> Shortcut**.
4. In the location path, copy and paste this command (including quotes):
   ```cmd
   "C:\path\to\gesture-flow\.venv\Scripts\pythonw.exe" "C:\path\to\gesture-flow\main.py"
   ```
   *(Note: Replace `C:\path\to\gesture-flow` with the actual folder path where you cloned the project).*
5. Click Next, name it `GestureFlow`, and save.

---

## Usage Guide

1. **Add a Gesture**: Click **Add Gesture** in the sidebar. Fill in the gesture name, select an action type (e.g., Open URL), enter the value, and draw the shape **3 times** on the canvas to train the templates. Click **Save**.
2. **Dashboard**: Verify the gesture is listed and check its thumbnail drawing.
3. **Background Mode**: Close the window `[X]`. The app runs in the system tray. To restore, double-click the purple lightning tray icon.
4. **Trigger Drawing**: Double-tap the `Ctrl` key (default) or press your configured hotkey. The screen overlay dims. Left-click and draw your gesture, then release the mouse. The action triggers immediately!

---

## Author
Developed by **Soham**.

## License
MIT License. Created offline. No paid APIs, cloud services, or external analytics dependencies.

