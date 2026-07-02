import os
import winsound
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, 
                             QStackedWidget, QPushButton, QLabel, QSystemTrayIcon, 
                             QMenu, QMessageBox, QFrame, QApplication)
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QPainterPath, QPen
from PySide6.QtCore import Qt, QSize

from database.database import DatabaseManager
from core.recognizer import GestureRecognizer
from core.hotkey_manager import HotkeyManager
from core.action_executor import ActionExecutor

from ui.tabs.dashboard_tab import DashboardTab
from ui.tabs.add_gesture_tab import AddGestureTab
from ui.tabs.settings_tab import SettingsTab
from ui.overlay_canvas import OverlayCanvas
from ui.components.toast import GestureToast
from ui.tabs.settings_tab import load_config

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # Load local settings config
        self.config = load_config()
        self.is_exiting = False
        
        # Setup Core Managers
        self.db_manager = DatabaseManager()
        self.recognizer = GestureRecognizer(
            size=250.0, 
            num_points=64, 
            threshold=self.config.get("threshold", 78) / 100.0
        )
        self.hotkey_manager = HotkeyManager()
        
        # Windows System Tray
        self.app_icon = self.create_app_icon()
        self.setWindowIcon(self.app_icon)
        self.setWindowTitle("GestureFlow")
        self.resize(1100, 680)
        
        # Load QSS stylesheet
        self.load_styles()
        
        # Initialise UI and Overlay
        self._init_ui()
        self._init_overlay()
        self._init_tray()

        # Connect global keyboard events to overlay
        self.hotkey_manager.hotkey_pressed.connect(self.on_hotkey_pressed)
        self.hotkey_manager.hotkey_released.connect(self.on_hotkey_released)
        
        # Start listening for drawing triggers
        mode = self.config.get("activation_mode", "double_ctrl")
        hotkey = self.config.get("hotkey", "f8")
        self.hotkey_manager.start(mode, hotkey)

        # Minimize on startup if preference set
        if self.config.get("start_minimized", False):
            self.hide()
            # Show a tray alert warning the user the app is ready in tray
            self.tray_icon.showMessage(
                "GestureFlow Running",
                f"GestureFlow is active in the tray. Hold {self.config.get('hotkey', 'f8').upper()} to draw!",
                QSystemTrayIcon.Information,
                2500
            )
        else:
            self.show()

    def load_styles(self):
        """Read and apply custom CSS styles."""
        styles_path = os.path.join(os.path.dirname(__file__), "styles.css")
        if os.path.exists(styles_path):
            with open(styles_path, "r") as f:
                self.setStyleSheet(f.read())

    def _init_ui(self):
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Sidebar Panel Layout
        self.sidebar = QFrame(self)
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(220)
        
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(0, 20, 0, 20)
        sidebar_layout.setSpacing(5)

        # Title/Logo Area
        logo_label = QLabel("GestureFlow", self.sidebar)
        logo_label.setObjectName("sidebar-title")
        logo_label.setAlignment(Qt.AlignCenter)
        sidebar_layout.addWidget(logo_label)

        # Navigation Buttons
        self.dashboard_btn = QPushButton("  Dashboard", self.sidebar)
        self.dashboard_btn.setIcon(self.create_icon_dot("#06b6d4"))
        self.dashboard_btn.setCheckable(True)
        self.dashboard_btn.setChecked(True)
        
        self.add_gesture_btn = QPushButton("  Add Gesture", self.sidebar)
        self.add_gesture_btn.setIcon(self.create_icon_dot("#a855f7"))
        self.add_gesture_btn.setCheckable(True)
        
        self.settings_btn = QPushButton("  Settings", self.sidebar)
        self.settings_btn.setIcon(self.create_icon_dot("#e5e7eb"))
        self.settings_btn.setCheckable(True)

        # Group button clicks to update checked status
        self.nav_buttons = [self.dashboard_btn, self.add_gesture_btn, self.settings_btn]
        for btn in self.nav_buttons:
            btn.clicked.connect(self.on_nav_clicked)
            sidebar_layout.addWidget(btn)

        sidebar_layout.addStretch()
        
        # Subtle version footer
        version_label = QLabel("v1.0.0 (Offline Mode)", self.sidebar)
        version_label.setStyleSheet("color: #4b5563; font-size: 11px;")
        version_label.setAlignment(Qt.AlignCenter)
        sidebar_layout.addWidget(version_label)
        
        main_layout.addWidget(self.sidebar)

        # 2. Main stack panels area
        self.stacked_widget = QStackedWidget(self)
        
        self.dashboard_tab = DashboardTab(self.db_manager, self)
        self.add_gesture_tab = AddGestureTab(self.db_manager, self.recognizer, self)
        self.settings_tab = SettingsTab(self.hotkey_manager, self)

        self.stacked_widget.addWidget(self.dashboard_tab)
        self.stacked_widget.addWidget(self.add_gesture_tab)
        self.stacked_widget.addWidget(self.settings_tab)

        main_layout.addWidget(self.stacked_widget)

        # Cross-tab event connections
        self.add_gesture_tab.gesture_added.connect(self.dashboard_tab.load_data)
        self.settings_tab.config_changed.connect(self.on_config_changed)

    def _init_overlay(self):
        """Create transparent overlay canvas for full desktop drawings."""
        self.overlay = OverlayCanvas()
        self.overlay.drawing_completed.connect(self.on_drawing_completed)

    def _init_tray(self):
        """Create Windows system tray icon and context menu."""
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(self.app_icon)
        self.tray_icon.setToolTip("GestureFlow")

        tray_menu = QMenu()
        show_action = tray_menu.addAction("Show Dashboard")
        show_action.triggered.connect(self.show_normal)
        
        add_action = tray_menu.addAction("Add Gesture")
        add_action.triggered.connect(lambda: self.switch_to_tab(1))
        
        settings_action = tray_menu.addAction("Settings")
        settings_action.triggered.connect(lambda: self.switch_to_tab(2))
        
        tray_menu.addSeparator()
        
        exit_action = tray_menu.addAction("Exit")
        exit_action.triggered.connect(self.exit_app)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()
        
        # Restores app window on double click
        self.tray_icon.activated.connect(self.on_tray_activated)

    def on_nav_clicked(self):
        sender = self.sender()
        for idx, btn in enumerate(self.nav_buttons):
            if btn == sender:
                btn.setChecked(True)
                self.stacked_widget.setCurrentIndex(idx)
                # Refresh data when going to dashboard
                if idx == 0:
                    self.dashboard_tab.load_data()
            else:
                btn.setChecked(False)

    def switch_to_tab(self, index):
        self.show_normal()
        self.stacked_widget.setCurrentIndex(index)
        for idx, btn in enumerate(self.nav_buttons):
            btn.setChecked(idx == index)

    def show_normal(self):
        self.show()
        self.raise_()
        self.activateWindow()

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick or reason == QSystemTrayIcon.Trigger:
            self.show_normal()

    def on_config_changed(self, new_config):
        """Dynamically reload threshold values from configurations."""
        self.config = new_config
        self.recognizer.threshold = new_config.get("threshold", 78) / 100.0

    def on_hotkey_pressed(self):
        """Triggered from background thread hook when key hold/press starts."""
        if not self.overlay.isVisible():
            mode = self.config.get("activation_mode", "double_ctrl")
            close_on_mouse_release = (mode != "hold_hotkey")
            self.overlay.show_overlay(close_on_mouse_release)

    def on_hotkey_released(self):
        """Triggered from background thread hook when key release is detected (only for hold mode)."""
        if self.overlay.isVisible():
            self.overlay.finalize_drawing()

    def on_drawing_completed(self, raw_points):
        """Receive drawn points from overlay, identify gesture match and execute command."""
        # Get active templates from DB
        templates = self.db_manager.get_all_gestures_with_templates()
        if not templates:
            if self.config.get("show_toast", True):
                GestureToast.show_toast(
                    "No Gestures Found", 
                    "Open the dashboard and create a gesture first."
                )
            return

        tolerance = self.config.get("rotation_tolerance", 20)
        match, score = self.recognizer.recognize(raw_points, templates, rotation_tolerance=tolerance)

        if match:
            # Play offline system sound confirmation
            if self.config.get("play_sound", True):
                winsound.PlaySound("SystemAsterisk", winsound.SND_ALIAS | winsound.SND_ASYNC)

            try:
                # Trigger mapped action command execution
                status_msg = ActionExecutor.execute(match['action_type'], match['action_value'])
                
                # Show overlay feedback HUD card
                if self.config.get("show_toast", True):
                    score_pct = int(score * 100)
                    GestureToast.show_toast(
                        f"Gesture Recognized ({score_pct}%)", 
                        f"Match: '{match['name']}'\nAction: {status_msg}"
                    )
            except Exception as e:
                if self.config.get("show_toast", True):
                    GestureToast.show_toast(
                        "Action Trigger Failed", 
                        f"Error: {e}"
                    )
        else:
            if self.config.get("show_toast", True):
                score_pct = int(score * 100) if score > 0 else 0
                msg = f"Match score: {score_pct}%. Threshold: {self.config.get('threshold', 78)}%."
                GestureToast.show_toast(
                    "Gesture Unrecognized", 
                    f"Please try again. {msg}"
                )

    def closeEvent(self, event):
        """Intercept main window close to run in system tray."""
        if self.is_exiting:
            event.accept()
        else:
            self.hide()
            self.tray_icon.showMessage(
                "GestureFlow Active",
                "App minimized to system tray. Draw gestures by holding the trigger hotkey anytime!",
                QSystemTrayIcon.Information,
                2000
            )
            event.ignore()

    def exit_app(self):
        """Bypass close minimize checks and close application."""
        self.is_exiting = True
        self.tray_icon.hide()
        self.overlay.close()
        QApplication.quit()

    def create_app_icon(self) -> QIcon:
        """Draw a custom vector-style application icon containing a lightning bolt symbol."""
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.transparent)
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Glowing purple circle background
        painter.setBrush(QColor(168, 85, 247))
        painter.setPen(QPen(QColor(6, 182, 212), 2))
        painter.drawEllipse(4, 4, 24, 24)
        
        # White lightning bolt symbol
        painter.setPen(QPen(Qt.white, 2.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        path = QPainterPath()
        path.moveTo(16, 7)
        path.lineTo(11, 16)
        path.lineTo(15, 16)
        path.lineTo(14, 25)
        path.lineTo(21, 14)
        path.lineTo(16, 14)
        path.lineTo(17, 7)
        painter.drawPath(path)
        
        painter.end()
        return QIcon(pixmap)

    def create_icon_dot(self, color_hex: str) -> QIcon:
        """Create a simple color dot Icon for navigation items."""
        pixmap = QPixmap(12, 12)
        pixmap.fill(Qt.transparent)
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QColor(color_hex))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(2, 2, 8, 8)
        painter.end()
        return QIcon(pixmap)
