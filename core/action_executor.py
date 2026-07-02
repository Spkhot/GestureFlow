import os
import subprocess
import webbrowser
import ctypes
from typing import Optional
from database.models import ActionType

# Windows Virtual Key Codes for media controls
VK_VOLUME_MUTE = 0xAD      # 173
VK_VOLUME_DOWN = 0xAE      # 174
VK_VOLUME_UP = 0xAF        # 175
VK_MEDIA_NEXT_TRACK = 0xB0  # 176
VK_MEDIA_PREV_TRACK = 0xB1  # 177
VK_MEDIA_PLAY_PAUSE = 0xB3   # 179

def send_virtual_key(vk_code: int):
    """Simulate a global virtual key press on Windows using ctypes."""
    ctypes.windll.user32.keybd_event(vk_code, 0, 0, 0)      # Key down
    ctypes.windll.user32.keybd_event(vk_code, 0, 2, 0)      # Key up (2 is KEYEVENTF_KEYUP)

def get_current_brightness() -> int:
    """Get the current screen brightness percentage using PowerShell WMI query."""
    try:
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE
        
        cmd = 'powershell -Command "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness).CurrentBrightness"'
        res = subprocess.check_output(cmd, startupinfo=startupinfo, shell=True).strip()
        return int(res)
    except Exception as e:
        print(f"Error querying brightness: {e}")
        return 50  # Default fallback

def set_brightness(percent: int):
    """Set screen brightness using PowerShell WMI methods."""
    percent = max(0, min(100, percent))
    try:
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE
        
        cmd = f'powershell -Command "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1, {percent})"'
        subprocess.Popen(cmd, startupinfo=startupinfo, shell=True)
    except Exception as e:
        print(f"Error setting brightness: {e}")

class ActionExecutor:
    @staticmethod
    def execute(action_type: str, action_value: str) -> Optional[str]:
        """
        Execute the specified action.
        
        :param action_type: The type of action (corresponds to ActionType Enum values)
        :param action_value: The value/parameter for the action
        :return: A status message if successful, or raise exception on error.
        """
        # Clean up input values
        val = action_value.strip() if action_value else ""
        
        if action_type == ActionType.OPEN_APP:
            if not val:
                raise ValueError("Application path cannot be empty.")
            # os.startfile opens applications, documents, files, folders using default handler on Windows
            if os.path.exists(val) or val.endswith(".exe") or ":" in val:
                os.startfile(val)
            else:
                # Fallback to subprocess if startfile fails or it is a executable in path
                subprocess.Popen(val, shell=True)
            return f"Opened application/file: {val}"
            
        elif action_type == ActionType.OPEN_URL:
            if not val:
                raise ValueError("URL cannot be empty.")
            if not (val.startswith("http://") or val.startswith("https://")):
                val = "https://" + val
            webbrowser.open(val)
            return f"Opened website: {val}"
            
        elif action_type == ActionType.KEYBOARD_SHORTCUT:
            if not val:
                raise ValueError("Keyboard shortcut cannot be empty.")
            import keyboard
            keyboard.send(val)
            return f"Simulated shortcut: {val}"
            
        elif action_type == ActionType.RUN_COMMAND:
            if not val:
                raise ValueError("Custom command cannot be empty.")
            subprocess.Popen(val, shell=True)
            return f"Executed command: {val}"
            
        elif action_type == ActionType.MEDIA_CONTROL:
            cmd = val.lower()
            if "mute" in cmd:
                send_virtual_key(VK_VOLUME_MUTE)
                return "Muted/Unmuted system audio"
            elif "up" in cmd:
                # Press volume up 5 times to make visible difference
                for _ in range(5):
                    send_virtual_key(VK_VOLUME_UP)
                return "Increased volume"
            elif "down" in cmd:
                # Press volume down 5 times
                for _ in range(5):
                    send_virtual_key(VK_VOLUME_DOWN)
                return "Decreased volume"
            elif "play" in cmd or "pause" in cmd:
                send_virtual_key(VK_MEDIA_PLAY_PAUSE)
                return "Toggled play/pause"
            elif "next" in cmd:
                send_virtual_key(VK_MEDIA_NEXT_TRACK)
                return "Skipped to next track"
            elif "prev" in cmd:
                send_virtual_key(VK_MEDIA_PREV_TRACK)
                return "Skipped to previous track"
            else:
                raise ValueError(f"Unknown media command: {val}")
                
        elif action_type == ActionType.BRIGHTNESS_CONTROL:
            cmd = val.lower()
            current = get_current_brightness()
            if "up" in cmd or "increase" in cmd:
                target = current + 10
                set_brightness(target)
                return f"Increased brightness to {target}%"
            elif "down" in cmd or "decrease" in cmd:
                target = current - 10
                set_brightness(target)
                return f"Decreased brightness to {target}%"
            else:
                # Direct brightness value setting
                try:
                    target = int(val)
                    set_brightness(target)
                    return f"Set brightness to {target}%"
                except ValueError:
                    raise ValueError(f"Invalid brightness action command: {val}")
        else:
            raise ValueError(f"Unsupported action type: {action_type}")
