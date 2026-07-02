import time
import keyboard
from PySide6.QtCore import QObject, Signal

class HotkeyManager(QObject):
    hotkey_pressed = Signal()
    hotkey_released = Signal()
    error_occurred = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.activation_mode = "double_ctrl"
        self.hotkey_name = "f8"
        self.is_pressed = False
        self.is_active = False
        self._hook_callback = None
        self._press_timestamps = []

    def start(self, activation_mode: str, hotkey_name: str = None):
        """
        Start listening to the hotkey triggers.
        
        :param activation_mode: The configuration mode (e.g. double_ctrl, triple_hotkey, hold_hotkey)
        :param hotkey_name: The custom hotkey if using custom hotkey modes
        """
        self.stop()
        
        if hotkey_name is None:
            # Fallback if old code calls start("f8") with one argument
            self.hotkey_name = activation_mode.lower().strip()
            self.activation_mode = "hold_hotkey"
        else:
            self.activation_mode = activation_mode.lower().strip()
            self.hotkey_name = hotkey_name.lower().strip()
            
        self._press_timestamps = []
        
        # Resolve target key to monitor
        if self.activation_mode == "double_ctrl":
            target_key = "ctrl"
        elif self.activation_mode == "double_shift":
            target_key = "shift"
        elif self.activation_mode == "double_alt":
            target_key = "alt"
        else:
            target_key = self.hotkey_name

        try:
            def callback(event):
                event_name = event.name.lower() if event.name else ""
                
                # Check target matching, including left/right keys for modifiers
                is_match = False
                if target_key in ["ctrl", "shift", "alt"]:
                    is_match = (target_key in event_name)
                else:
                    is_match = (event_name == target_key)
                    
                if is_match:
                    if event.event_type == keyboard.KEY_DOWN:
                        if not self.is_pressed:
                            self.is_pressed = True
                            current_time = time.time()
                            
                            if self.activation_mode == "hold_hotkey":
                                self.hotkey_pressed.emit()
                                
                            elif self.activation_mode == "triple_hotkey":
                                self._press_timestamps.append(current_time)
                                self._press_timestamps = self._press_timestamps[-3:]
                                if len(self._press_timestamps) == 3:
                                    if (self._press_timestamps[2] - self._press_timestamps[0]) <= 1.0:
                                        self.hotkey_pressed.emit()
                                        self._press_timestamps = []
                                        
                            elif self.activation_mode in ["double_ctrl", "double_shift", "double_alt"]:
                                self._press_timestamps.append(current_time)
                                self._press_timestamps = self._press_timestamps[-2:]
                                if len(self._press_timestamps) == 2:
                                    if (self._press_timestamps[1] - self._press_timestamps[0]) <= 0.6:
                                        self.hotkey_pressed.emit()
                                        self._press_timestamps = []
                    elif event.event_type == keyboard.KEY_UP:
                        if self.is_pressed:
                            self.is_pressed = False
                            if self.activation_mode == "hold_hotkey":
                                self.hotkey_released.emit()

            self._hook_callback = keyboard.hook(callback)
            self.is_active = True
            print(f"HotkeyManager: Mode '{self.activation_mode}' listening for '{target_key}'...")
        except Exception as e:
            error_msg = f"Failed to register hotkey hook: {e}"
            print(f"HotkeyManager: {error_msg}")
            self.error_occurred.emit(error_msg)
            self.is_active = False

    def stop(self):
        """Unregister the global keyboard hook."""
        self.is_pressed = False
        if self.is_active and self._hook_callback is not None:
            try:
                keyboard.unhook(self._hook_callback)
            except Exception:
                pass
            self._hook_callback = None
            self.is_active = False
            print("HotkeyManager: Stopped listening.")
            
    def update_hotkey_config(self, new_mode: str, new_hotkey: str):
        """Change trigger hotkey and mode configurations dynamically."""
        if self.is_active:
            self.start(new_mode, new_hotkey)
        else:
            self.activation_mode = new_mode.lower().strip()
            self.hotkey_name = new_hotkey.lower().strip()
