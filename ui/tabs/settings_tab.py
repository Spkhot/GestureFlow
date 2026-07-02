import json
import os
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QComboBox, QSpinBox, QCheckBox, QPushButton, 
                             QFrame, QFormLayout, QMessageBox)
from PySide6.QtCore import Signal, Qt
from core.hotkey_manager import HotkeyManager
from core import startup_manager

CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "activation_mode": "double_ctrl",
    "hotkey": "f8",
    "threshold": 78,
    "rotation_tolerance": 20,
    "play_sound": True,
    "show_toast": True,
    "start_minimized": False
}

def load_config() -> dict:
    """Load configuration from local json file, falling back to defaults."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                data = json.load(f)
                # Ensure all default keys exist
                config = DEFAULT_CONFIG.copy()
                config.update(data)
                return config
        except Exception as e:
            print(f"Error loading config: {e}")
    return DEFAULT_CONFIG.copy()

def save_config(config: dict):
    """Write configuration dictionary to local json file."""
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(config, f, indent=4)
    except Exception as e:
        print(f"Error saving config: {e}")

class SettingsTab(QWidget):
    config_changed = Signal(dict)

    def __init__(self, hotkey_manager: HotkeyManager, parent=None):
        super().__init__(parent)
        self.hotkey_manager = hotkey_manager
        self.config = load_config()
        
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)

        # Header Title
        header_layout = QVBoxLayout()
        title = QLabel("Application Settings", self)
        title.setObjectName("title-label")
        subtitle = QLabel("Configure drawing hotkeys, matching sensitivities, and tray preferences.", self)
        subtitle.setObjectName("subtitle-label")
        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)
        layout.addLayout(header_layout)

        # Settings Card Container
        settings_card = QFrame(self)
        settings_card.setObjectName("card")
        
        form_layout = QFormLayout(settings_card)
        form_layout.setContentsMargins(20, 20, 20, 20)
        form_layout.setSpacing(15)
        form_layout.setLabelAlignment(Qt.AlignLeft)

        # 0. Activation Mode Selector
        self.mode_combo = QComboBox(self)
        self.mode_combo.addItem("Double-Tap Ctrl", "double_ctrl")
        self.mode_combo.addItem("Double-Tap Shift", "double_shift")
        self.mode_combo.addItem("Double-Tap Alt", "double_alt")
        self.mode_combo.addItem("Triple-Tap Selected Hotkey", "triple_hotkey")
        self.mode_combo.addItem("Hold Selected Hotkey", "hold_hotkey")
        
        current_mode = self.config.get("activation_mode", "double_ctrl")
        idx_mode = self.mode_combo.findData(current_mode)
        if idx_mode >= 0:
            self.mode_combo.setCurrentIndex(idx_mode)
        else:
            self.mode_combo.setCurrentIndex(0)
            
        self.mode_combo.currentIndexChanged.connect(self.on_mode_changed)
        form_layout.addRow(QLabel("Activation Method:"), self.mode_combo)

        # 1. Global Hotkey Selector
        self.hotkey_combo = QComboBox(self)
        self.hotkey_combo.addItems([
            "F8", "F7", "F9", "F10", "F11", "F12",
            "Scroll Lock", "Caps Lock", "Insert", "Pause", "Home"
        ])
        # Find and select current configured hotkey (case-insensitive)
        current_hotkey = self.config.get("hotkey", "f8").title()
        idx = self.hotkey_combo.findText(current_hotkey)
        if idx >= 0:
            self.hotkey_combo.setCurrentIndex(idx)
        else:
            self.hotkey_combo.addItem(current_hotkey)
            self.hotkey_combo.setCurrentIndex(self.hotkey_combo.count() - 1)
        
        form_layout.addRow(QLabel("Trigger Hotkey:"), self.hotkey_combo)
        self.on_mode_changed(self.mode_combo.currentIndex())

        # 2. Recognition Confidence Threshold
        self.threshold_spin = QSpinBox(self)
        self.threshold_spin.setRange(50, 100)
        self.threshold_spin.setSuffix("%")
        self.threshold_spin.setValue(self.config.get("threshold", 78))
        form_layout.addRow(QLabel("Recognition Threshold:"), self.threshold_spin)

        # 3. Rotation Tilt Tolerance
        self.rotation_spin = QSpinBox(self)
        self.rotation_spin.setRange(0, 45)
        self.rotation_spin.setSuffix("° degrees")
        self.rotation_spin.setValue(self.config.get("rotation_tolerance", 20))
        form_layout.addRow(QLabel("Rotation Tilt Tolerance:"), self.rotation_spin)

        # 4. Success Sound Checkbox
        self.sound_check = QCheckBox("Play subtle sound confirmation when gesture matches", self)
        self.sound_check.setChecked(self.config.get("play_sound", True))
        form_layout.addRow(QLabel("Feedback Sound:"), self.sound_check)

        # 5. Show HUD Notification
        self.toast_check = QCheckBox("Display overlay toast message when matching completes", self)
        self.toast_check.setChecked(self.config.get("show_toast", True))
        form_layout.addRow(QLabel("HUD Notifications:"), self.toast_check)

        # 6. Startup preferences
        self.minimize_check = QCheckBox("Minimize main dashboard to system tray on app startup", self)
        self.minimize_check.setChecked(self.config.get("start_minimized", False))
        
        self.startup_check = QCheckBox("Launch GestureFlow automatically on Windows startup", self)
        self.startup_check.setChecked(startup_manager.is_autostart_enabled())
        
        # Container to align startup check-boxes vertically
        startup_widget = QWidget(self)
        startup_layout = QVBoxLayout(startup_widget)
        startup_layout.setContentsMargins(0, 0, 0, 0)
        startup_layout.setSpacing(6)
        startup_layout.addWidget(self.minimize_check)
        startup_layout.addWidget(self.startup_check)
        
        form_layout.addRow(QLabel("Startup Preferences:"), startup_widget)

        layout.addWidget(settings_card)

        # Save Actions
        save_layout = QHBoxLayout()
        self.save_btn = QPushButton("Save Settings", self)
        self.save_btn.setObjectName("primary-btn")
        self.save_btn.clicked.connect(self.save_settings)
        save_layout.addWidget(self.save_btn)
        save_layout.addStretch()
        
        layout.addLayout(save_layout)
        layout.addStretch()

    def on_mode_changed(self, index):
        """Enable/Disable hotkey drop-down depending on activation mode."""
        mode = self.mode_combo.currentData()
        self.hotkey_combo.setEnabled(mode in ["triple_hotkey", "hold_hotkey"])

    def save_settings(self):
        """Extract inputs, save to config.json, update HotkeyManager, notify other tabs."""
        mode = self.mode_combo.currentData()
        hotkey = self.hotkey_combo.currentText().lower().strip()
        threshold = self.threshold_spin.value()
        rotation_tolerance = self.rotation_spin.value()
        play_sound = self.sound_check.isChecked()
        show_toast = self.toast_check.isChecked()
        start_minimized = self.minimize_check.isChecked()

        self.config = {
            "activation_mode": mode,
            "hotkey": hotkey,
            "threshold": threshold,
            "rotation_tolerance": rotation_tolerance,
            "play_sound": play_sound,
            "show_toast": show_toast,
            "start_minimized": start_minimized
        }

        try:
            # Write to disk
            save_config(self.config)
            
            # Apply Startup registry changes (enables/disables launch on boot)
            startup_manager.set_autostart(self.startup_check.isChecked())
            
            # Hot-reload global hotkey hooks with both mode and hotkey parameters
            self.hotkey_manager.update_hotkey_config(mode, hotkey)
            
            # Notify main window container
            self.config_changed.emit(self.config)
            
            QMessageBox.information(self, "Success", "Configuration settings applied successfully!")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save configurations: {e}")
