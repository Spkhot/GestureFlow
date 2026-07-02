from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame, QGraphicsDropShadowEffect
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QPoint
from PySide6.QtGui import QGuiApplication, QColor

class GestureToast(QWidget):
    def __init__(self, title: str, message: str, duration_ms: int = 3000, parent=None):
        super().__init__(parent)
        
        # Configure borderless, transparent utility overlay window properties
        self.setWindowFlags(
            Qt.WindowStaysOnTopHint |
            Qt.FramelessWindowHint |
            Qt.Tool |
            Qt.SubWindow
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        
        # UI Setup
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Outer Card Styling
        self.card = QFrame(self)
        self.card.setObjectName("toast-window")
        self.card.setStyleSheet("""
            #toast-window {
                background-color: #161622;
                border: 2px solid #a855f7;
                border-radius: 12px;
            }
        """)
        
        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(15, 12, 15, 12)
        card_layout.setSpacing(4)
        
        self.title_label = QLabel(title, self.card)
        self.title_label.setObjectName("toast-title")
        self.title_label.setStyleSheet("color: #06b6d4; font-size: 13px; font-weight: bold;")
        
        self.msg_label = QLabel(message, self.card)
        self.msg_label.setObjectName("toast-msg")
        self.msg_label.setStyleSheet("color: #ffffff; font-size: 12px;")
        self.msg_label.setWordWrap(True)
        
        card_layout.addWidget(self.title_label)
        card_layout.addWidget(self.msg_label)
        
        # Soft shadow effect
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(15)
        shadow.setColor(QColor(0, 0, 0, 160))
        shadow.setOffset(0, 4)
        self.card.setGraphicsEffect(shadow)
        
        layout.addWidget(self.card)
        
        # Position toast at bottom right (above standard Windows taskbar)
        screen = QGuiApplication.primaryScreen().availableGeometry()
        width = 300
        height = 80
        x = screen.x() + screen.width() - width - 20
        y = screen.y() + screen.height() - height - 20
        self.setGeometry(x, y, width, height)
        
        # Slide/Fade-in transitions
        self.setWindowOpacity(0.0)
        self.anim = QPropertyAnimation(self, b"windowOpacity")
        self.anim.setDuration(250)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(0.96)
        self.anim.start()
        
        # Timer to close the toast automatically
        self.timer = QTimer(self)
        self.timer.setInterval(duration_ms)
        self.timer.timeout.connect(self.fade_out)
        self.timer.start()

    def fade_out(self):
        """Play fade-out animation and close the toast."""
        self.timer.stop()
        self.fade_anim = QPropertyAnimation(self, b"windowOpacity")
        self.fade_anim.setDuration(350)
        self.fade_anim.setStartValue(self.windowOpacity())
        self.fade_anim.setEndValue(0.0)
        self.fade_anim.finished.connect(self.close)
        self.fade_anim.start()

    @staticmethod
    def show_toast(title: str, message: str, duration_ms: int = 3000):
        """Helper static method to instantiate and show immediately."""
        toast = GestureToast(title, message, duration_ms)
        toast.show()
        # Keep reference to prevent garbage collection
        if not hasattr(QGuiApplication.instance(), '_toasts'):
            QGuiApplication.instance()._toasts = []
        QGuiApplication.instance()._toasts.append(toast)
        
        # Clear references of closed toasts
        toast.destroyed.connect(lambda: QGuiApplication.instance()._toasts.remove(toast) if toast in getattr(QGuiApplication.instance(), '_toasts', []) else None)
        return toast
