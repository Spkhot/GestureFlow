from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QPainter, QPen, QColor, QPainterPath, QGuiApplication
from PySide6.QtCore import Qt, Signal, QPoint, QRect

class OverlayCanvas(QWidget):
    drawing_completed = Signal(list)  # Emits list of (x, y) coordinates

    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Make the window completely borderless, translucent, and stay on top
        self.setWindowFlags(
            Qt.WindowStaysOnTopHint |
            Qt.FramelessWindowHint |
            Qt.Tool |
            Qt.SubWindow
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_DeleteOnClose, False)
        
        self.points = []
        self.is_drawing = False
        
        # Set cursor to cross to indicate drawing state
        self.setCursor(Qt.CrossCursor)

    def show_overlay(self, close_on_mouse_release=True):
        """Prepare and display the overlay across all connected monitors."""
        self.points = []
        self.is_drawing = False
        self.close_on_mouse_release = close_on_mouse_release
        
        # Calculate bounding geometry of all connected screens
        geom = QRect()
        for screen in QGuiApplication.screens():
            geom = geom.united(screen.geometry())
        
        self.setGeometry(geom)
        self.show()
        self.raise_()
        self.activateWindow()
        self.setFocus()
        
        # Force mouse and keyboard grab to intercept clicks and cancel events
        self.grabMouse()
        self.grabKeyboard()
        self.is_drawing = False

    def hide_overlay(self):
        """Hide overlay and release mouse/keyboard captures."""
        self.releaseMouse()
        self.releaseKeyboard()
        self.hide()

    def finalize_drawing(self):
        """Finalize drawn stroke, trigger recognition and hide overlay."""
        self.hide_overlay()
        if len(self.points) > 5:
            # Emit raw captured coordinate pairs
            self.drawing_completed.emit(self.points)
        self.points = []
        self.is_drawing = False

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_drawing = True
            pos = event.globalPosition()
            self.points = [(pos.x(), pos.y())]
            self.update()

    def mouseMoveEvent(self, event):
        if self.is_drawing:
            pos = event.globalPosition()
            self.points.append((pos.x(), pos.y()))
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.is_drawing:
            self.is_drawing = False
            if getattr(self, 'close_on_mouse_release', True):
                self.finalize_drawing()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.hide_overlay()
            event.accept()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Draw a beautiful dark glass-like overlay across the screen (35% opacity black)
        overlay_color = QColor(10, 10, 15, 90)
        painter.fillRect(self.rect(), overlay_color)

        if len(self.points) < 2:
            # Draw a subtle instruction in the center of the mouse screen
            painter.setPen(QPen(QColor(243, 244, 246, 120)))
            painter.drawText(
                self.rect(),
                Qt.AlignCenter,
                "Draw gesture with Left Mouse Button... Press ESC to cancel."
            )
            return

        # 1. Draw glowing neon path behind the cursor
        # We use a double-draw technique: a thick, semi-transparent purple stroke for glow,
        # and a thinner, solid cyan/purple stroke on top.
        path = QPainterPath()
        # Translate global coordinate points to local window coordinates
        origin_offset = self.geometry().topLeft()
        
        start_pt = QPoint(int(self.points[0][0] - origin_offset.x()), int(self.points[0][1] - origin_offset.y()))
        path.moveTo(start_pt)
        for pt in self.points[1:]:
            local_x = int(pt[0] - origin_offset.x())
            local_y = int(pt[1] - origin_offset.y())
            path.lineTo(QPoint(local_x, local_y))

        # A. Outer Glow (Thick purple)
        glow_pen = QPen(QColor(168, 85, 247, 45), 14, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        painter.setPen(glow_pen)
        painter.drawPath(path)

        # B. Mid Glow (Medium cyan)
        mid_pen = QPen(QColor(6, 182, 212, 100), 8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        painter.setPen(mid_pen)
        painter.drawPath(path)

        # C. Core Line (Thin neon purple)
        core_pen = QPen(QColor(168, 85, 247, 255), 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        painter.setPen(core_pen)
        painter.drawPath(path)

        # D. Start dot indicator
        painter.setBrush(QColor(6, 182, 212))
        painter.setPen(QPen(QColor(255, 255, 255), 1.5))
        painter.drawEllipse(start_pt, 6, 6)
        
        # E. Current cursor dot indicator
        current_pt = QPoint(int(self.points[-1][0] - origin_offset.x()), int(self.points[-1][1] - origin_offset.y()))
        painter.setBrush(QColor(168, 85, 247))
        painter.drawEllipse(current_pt, 4, 4)
