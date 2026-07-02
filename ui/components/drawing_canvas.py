from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QPainter, QPen, QColor, QPainterPath, QFont
from PySide6.QtCore import Qt, Signal, QPoint

class DrawingCanvas(QWidget):
    stroke_completed = Signal(list)  # Emits list of (x, y) coordinates

    def __init__(self, parent=None):
        super().__init__(parent)
        self.points = []          # List of (x, y) tuples for the current stroke
        self.templates = []       # List of lists of (x, y) tuples for reference overlays
        self.setCursor(Qt.CrossCursor)
        self.setObjectName("drawing-canvas")
        # Set background and border style via styling if needed, otherwise paintEvent handles it.

    def clear_canvas(self):
        """Reset current drawing and templates."""
        self.points = []
        self.templates = []
        self.update()

    def clear_current(self):
        """Reset only the current active stroke."""
        self.points = []
        self.update()

    def add_template_preview(self, template_points):
        """Add a saved template to render as a background reference trace."""
        self.templates.append(list(template_points))
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.points = [(event.position().x(), event.position().y())]
            self.update()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            self.points.append((event.position().x(), event.position().y()))
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and len(self.points) > 1:
            self.stroke_completed.emit(self.points)
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Draw dark canvas background
        painter.fillRect(self.rect(), QColor(22, 22, 28))
        
        # Draw border
        border_pen = QPen(QColor(45, 45, 57), 2)
        painter.setPen(border_pen)
        painter.drawRect(self.rect().adjusted(1, 1, -1, -1))

        # 1. Draw Saved Reference Templates (Overlay)
        # We draw them in semi-transparent Cyan to indicate they are reference paths
        template_pen = QPen(QColor(6, 182, 212, 70), 2, Qt.DashLine)
        for temp_pts in self.templates:
            if len(temp_pts) < 2:
                continue
            path = QPainterPath()
            path.moveTo(QPoint(int(temp_pts[0][0]), int(temp_pts[0][1])))
            for pt in temp_pts[1:]:
                path.lineTo(QPoint(int(pt[0]), int(pt[1])))
            painter.setPen(template_pen)
            painter.drawPath(path)

        # 2. Draw Current Active Stroke
        # Drawn in Solid Purple with a thicker line
        if len(self.points) >= 2:
            current_pen = QPen(QColor(168, 85, 247), 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            path = QPainterPath()
            path.moveTo(QPoint(int(self.points[0][0]), int(self.points[0][1])))
            for pt in self.points[1:]:
                path.lineTo(QPoint(int(pt[0]), int(pt[1])))
            painter.setPen(current_pen)
            painter.drawPath(path)

        # 3. Draw Helper Instructions in case the canvas is empty
        if not self.points and not self.templates:
            painter.setPen(QPen(QColor(110, 110, 130)))
            font = QFont("Segoe UI", 11)
            painter.setFont(font)
            painter.drawText(
                self.rect(),
                Qt.AlignCenter,
                "Press & drag left mouse button\nto draw custom gesture here"
            )
        elif not self.points and self.templates:
            # Show trace count
            painter.setPen(QPen(QColor(6, 182, 212, 180)))
            font = QFont("Segoe UI", 9)
            painter.setFont(font)
            painter.drawText(
                self.rect().adjusted(10, 10, -10, -10),
                Qt.AlignBottom | Qt.AlignLeft,
                f"Templates recorded: {len(self.templates)}"
            )
