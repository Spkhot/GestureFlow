from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QTableWidget, QTableWidgetItem, 
                             QPushButton, QHeaderView, QAbstractItemView, QFrame)
from PySide6.QtGui import QPixmap, QPainter, QPen, QColor, QPainterPath
from PySide6.QtCore import Qt, Signal
from database.database import DatabaseManager

class DashboardTab(QWidget):
    gesture_deleted = Signal()

    def __init__(self, db_manager: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.gestures_data = {}
        
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        # Header Title
        header_layout = QVBoxLayout()
        title = QLabel("Gesture Dashboard", self)
        title.setObjectName("title-label")
        subtitle = QLabel("Manage your registered gestures and mapped automation actions.", self)
        subtitle.setObjectName("subtitle-label")
        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)
        layout.addLayout(header_layout)

        # Search Bar and Action Layout
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit(self)
        self.search_input.setPlaceholderText("Search gestures by name...")
        self.search_input.textChanged.connect(self.filter_gestures)
        search_layout.addWidget(self.search_input)
        
        self.refresh_btn = QPushButton("Refresh", self)
        self.refresh_btn.setObjectName("secondary-btn")
        self.refresh_btn.clicked.connect(self.load_data)
        search_layout.addWidget(self.refresh_btn)
        layout.addLayout(search_layout)

        # Gestures Table Card Container
        self.table_card = QFrame(self)
        self.table_card.setObjectName("card")
        
        card_layout = QVBoxLayout(self.table_card)
        card_layout.setContentsMargins(5, 5, 5, 5)

        self.table = QTableWidget(self)
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Gesture", "Name", "Action Type", "Triggered Action", "Actions"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        
        # Adjust headers
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents) # Thumbnail
        header.setSectionResizeMode(1, QHeaderView.Interactive)      # Name
        header.setSectionResizeMode(2, QHeaderView.Interactive)      # Type
        header.setSectionResizeMode(3, QHeaderView.Stretch)          # Value
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents) # Delete button

        card_layout.addWidget(self.table)
        layout.addWidget(self.table_card)

        # Load database values
        self.load_data()

    def load_data(self):
        """Fetch gestures from database and populate the table."""
        self.table.setRowCount(0)
        self.gestures_data = self.db_manager.get_all_gestures_with_templates()
        
        for g_id, g_info in self.gestures_data.items():
            row_idx = self.table.rowCount()
            self.table.insertRow(row_idx)

            # 1. Gesture Thumbnail
            thumbnail_label = QLabel(self)
            thumbnail_label.setAlignment(Qt.AlignCenter)
            
            # Generate thumbnail from first template stroke
            templates = g_info.get('templates', [])
            first_stroke = templates[0] if templates else []
            pixmap = self.generate_thumbnail(first_stroke)
            thumbnail_label.setPixmap(pixmap)
            
            # 2. Name Cell
            name_item = QTableWidgetItem(g_info['name'])
            name_item.setData(Qt.UserRole, g_id)
            name_item.setForeground(QColor("#ffffff"))
            name_item.setFont(self.table.font())
            
            # 3. Action Type Cell
            type_item = QTableWidgetItem(g_info['action_type'])
            type_item.setForeground(QColor("#9ca3af"))
            
            # 4. Triggered Action Cell
            val_item = QTableWidgetItem(g_info['action_value'])
            val_item.setForeground(QColor("#c084fc"))

            # 5. Delete Action Button
            delete_btn = QPushButton("Delete", self)
            delete_btn.setObjectName("danger-btn")
            delete_btn.setCursor(Qt.PointingHandCursor)
            delete_btn.clicked.connect(lambda checked=False, id=g_id: self.delete_gesture(id))

            # Add widgets to cells
            self.table.setCellWidget(row_idx, 0, thumbnail_label)
            self.table.setItem(row_idx, 1, name_item)
            self.table.setItem(row_idx, 2, type_item)
            self.table.setItem(row_idx, 3, val_item)
            
            # Center the delete button in cell
            container = QWidget()
            btn_layout = QHBoxLayout(container)
            btn_layout.setContentsMargins(6, 4, 6, 4)
            btn_layout.addWidget(delete_btn)
            container.setLayout(btn_layout)
            self.table.setCellWidget(row_idx, 4, container)

            # Set row height
            self.table.setRowHeight(row_idx, 60)

    def delete_gesture(self, gesture_id: int):
        """Remove a gesture from the database and refresh table UI."""
        self.db_manager.delete_gesture(gesture_id)
        self.load_data()
        self.gesture_deleted.emit()

    def filter_gestures(self):
        """Filter table rows based on search input query."""
        query = self.search_input.text().lower()
        for row in range(self.table.rowCount()):
            name_item = self.table.item(row, 1)
            if name_item:
                name_text = name_item.text().lower()
                is_visible = query in name_text
                self.table.setRowHidden(row, not is_visible)

    def generate_thumbnail(self, points, width=54, height=54) -> QPixmap:
        """Create a visual representation of the gesture path for table rows."""
        pixmap = QPixmap(width, height)
        pixmap.fill(QColor(22, 22, 28))
        
        if not points:
            # Return empty black frame with placeholder text
            painter = QPainter(pixmap)
            painter.setPen(QColor(75, 75, 95))
            painter.drawRect(0, 0, width - 1, height - 1)
            painter.drawText(pixmap.rect(), Qt.AlignCenter, "No Img")
            painter.end()
            return pixmap
            
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Soft card border
        painter.setPen(QPen(QColor(45, 45, 57), 1))
        painter.drawRect(0, 0, width - 1, height - 1)
        
        # Rescale the points to fit the thumbnail size (e.g. 54x54)
        # Stored templates are translated to center (0,0) and scaled to 250 bounding box.
        # Bounding box is [-125, 125].
        # We need it to fit inside [4, width - 4], which has range of width - 8.
        scale = (width - 8) / 250.0
        
        path = QPainterPath()
        start_x = int(width / 2 + points[0][0] * scale)
        start_y = int(height / 2 + points[0][1] * scale)
        path.moveTo(start_x, start_y)
        for pt in points[1:]:
            px = int(width / 2 + pt[0] * scale)
            py = int(height / 2 + pt[1] * scale)
            path.lineTo(px, py)
            
        # Draw path using a sleek neon cyan pen
        pen = QPen(QColor(6, 182, 212), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        painter.setPen(pen)
        painter.drawPath(path)
        
        # Highlight start point in neon purple
        painter.setBrush(QColor(168, 85, 247))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(start_x - 2, start_y - 2, 4, 4)
        
        painter.end()
        return pixmap
