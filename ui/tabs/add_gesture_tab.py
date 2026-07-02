from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QComboBox, QPushButton, QFrame, 
                             QFileDialog, QMessageBox, QFormLayout)
from PySide6.QtCore import Qt, Signal
from database.database import DatabaseManager
from database.models import ActionType
from ui.components.drawing_canvas import DrawingCanvas
from core.recognizer import GestureRecognizer

class AddGestureTab(QWidget):
    gesture_added = Signal()

    def __init__(self, db_manager: DatabaseManager, recognizer: GestureRecognizer, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.recognizer = recognizer
        
        # Track raw drawings for overlay preview, and normalized points for database save
        self.raw_templates = []
        self.normalized_templates = []
        
        self._init_ui()

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)

        # Left Column: Configuration Form (Card)
        form_card = QFrame(self)
        form_card.setObjectName("card")
        form_card.setFixedWidth(340)
        
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(15, 15, 15, 15)
        form_layout.setSpacing(15)

        form_title = QLabel("Add New Gesture", self)
        form_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #ffffff;")
        form_layout.addWidget(form_title)

        # Form fields
        self.fields_layout = QFormLayout()
        self.fields_layout.setSpacing(12)
        self.fields_layout.setLabelAlignment(Qt.AlignLeft)

        # Name
        self.name_input = QLineEdit(self)
        self.name_input.setPlaceholderText("e.g. Lightning Bolt")
        self.fields_layout.addRow(QLabel("Gesture Name:"), self.name_input)

        # Action Type Dropdown
        self.type_combo = QComboBox(self)
        for act in ActionType:
            self.type_combo.addItem(act.value, act)
        self.type_combo.currentIndexChanged.connect(self.on_action_type_changed)
        self.fields_layout.addRow(QLabel("Action Type:"), self.type_combo)

        form_layout.addLayout(self.fields_layout)

        # Dynamic Action Parameter Container
        self.param_widget = QWidget(self)
        self.param_layout = QVBoxLayout(self.param_widget)
        self.param_layout.setContentsMargins(0, 0, 0, 0)
        self.param_layout.setSpacing(8)
        
        self.param_label = QLabel("Action Value:", self)
        self.param_layout.addWidget(self.param_label)
        
        # We will dynamically update the input control based on Action Type
        self.action_input_container = QWidget(self)
        self.action_input_layout = QHBoxLayout(self.action_input_container)
        self.action_input_layout.setContentsMargins(0, 0, 0, 0)
        self.action_input_layout.setSpacing(6)
        
        self.text_param_input = QLineEdit(self)
        self.text_param_input.setPlaceholderText("Enter URL here...")
        self.action_input_layout.addWidget(self.text_param_input)
        
        self.browse_btn = QPushButton("Browse...", self)
        self.browse_btn.setObjectName("secondary-btn")
        self.browse_btn.clicked.connect(self.browse_files)
        self.browse_btn.setVisible(False)
        self.action_input_layout.addWidget(self.browse_btn)

        # Create dropdowns for media and brightness selections to avoid raw text errors
        self.media_combo = QComboBox(self)
        self.media_combo.addItems(["Mute/Unmute", "Volume Up", "Volume Down", "Play / Pause", "Next Track", "Previous Track"])
        self.media_combo.setVisible(False)
        
        self.brightness_combo = QComboBox(self)
        self.brightness_combo.addItems(["Increase Brightness (+10%)", "Decrease Brightness (-10%)", "50% Brightness", "100% Brightness"])
        self.brightness_combo.setVisible(False)
        
        self.param_layout.addWidget(self.action_input_container)
        self.param_layout.addWidget(self.media_combo)
        self.param_layout.addWidget(self.brightness_combo)

        form_layout.addWidget(self.param_widget)

        # Status Tracker
        self.status_card = QFrame(self)
        self.status_card.setStyleSheet("background-color: #22222a; border-radius: 8px;")
        status_layout = QVBoxLayout(self.status_card)
        status_layout.setContentsMargins(12, 12, 12, 12)
        
        self.status_title = QLabel("Training Progress:", self)
        self.status_title.setStyleSheet("font-weight: bold; color: #a855f7;")
        self.status_info = QLabel("Draw shape on the canvas 3 times to train template matcher.\nDraws recorded: 0 / 3", self)
        self.status_info.setWordWrap(True)
        self.status_info.setStyleSheet("color: #9ca3af; font-size: 12px; line-height: 1.4;")
        
        status_layout.addWidget(self.status_title)
        status_layout.addWidget(self.status_info)
        form_layout.addWidget(self.status_card)
        
        # Save & Reset buttons
        btn_layout = QHBoxLayout()
        self.reset_btn = QPushButton("Reset Traces", self)
        self.reset_btn.setObjectName("secondary-btn")
        self.reset_btn.clicked.connect(self.reset_training)
        
        self.save_btn = QPushButton("Save Gesture", self)
        self.save_btn.setObjectName("primary-btn")
        self.save_btn.clicked.connect(self.save_gesture)
        
        btn_layout.addWidget(self.reset_btn)
        btn_layout.addWidget(self.save_btn)
        form_layout.addLayout(btn_layout)
        
        layout.addWidget(form_card)

        # Right Column: Drawing Canvas (Card)
        canvas_card = QFrame(self)
        canvas_card.setObjectName("card")
        canvas_layout = QVBoxLayout(canvas_card)
        canvas_layout.setContentsMargins(10, 10, 10, 10)
        
        canvas_header = QHBoxLayout()
        canvas_title = QLabel("Drawing Training Canvas", self)
        canvas_title.setStyleSheet("font-weight: bold; font-size: 14px; color: #06b6d4;")
        canvas_header.addWidget(canvas_title)
        
        clear_canvas_btn = QPushButton("Clear Current", self)
        clear_canvas_btn.setObjectName("secondary-btn")
        clear_canvas_btn.clicked.connect(self.clear_current_stroke)
        canvas_header.addWidget(clear_canvas_btn)
        canvas_layout.addLayout(canvas_header)

        self.canvas = DrawingCanvas(self)
        self.canvas.stroke_completed.connect(self.on_stroke_completed)
        canvas_layout.addWidget(self.canvas)
        
        layout.addWidget(canvas_card)

        # Init state
        self.on_action_type_changed(0)

    def on_action_type_changed(self, index):
        """Update form input options depending on Action Type selected."""
        action_type = self.type_combo.currentData()
        action_type_str = action_type.value if hasattr(action_type, 'value') else action_type
        
        # Hide all inputs initially
        self.text_param_input.setVisible(False)
        self.browse_btn.setVisible(False)
        self.media_combo.setVisible(False)
        self.brightness_combo.setVisible(False)
        
        if action_type_str == ActionType.OPEN_APP.value:
            self.text_param_input.setVisible(True)
            self.text_param_input.setPlaceholderText("Paste program path or select file...")
            self.browse_btn.setVisible(True)
            self.param_label.setText("Select Application or File:")
            
        elif action_type_str == ActionType.OPEN_URL.value:
            self.text_param_input.setVisible(True)
            self.text_param_input.setPlaceholderText("e.g. google.com or https://spotify.com")
            self.param_label.setText("Enter URL Path:")
            
        elif action_type_str == ActionType.KEYBOARD_SHORTCUT.value:
            self.text_param_input.setVisible(True)
            self.text_param_input.setPlaceholderText("e.g. ctrl+alt+t or win+d")
            self.param_label.setText("Enter Global Key Shortcut:")
            
        elif action_type_str == ActionType.RUN_COMMAND.value:
            self.text_param_input.setVisible(True)
            self.text_param_input.setPlaceholderText("e.g. shutdown /s or echo hello")
            self.param_label.setText("Enter Terminal Script Command:")
            
        elif action_type_str == ActionType.MEDIA_CONTROL.value:
            self.media_combo.setVisible(True)
            self.param_label.setText("Select Audio/Media Operation:")
            
        elif action_type_str == ActionType.BRIGHTNESS_CONTROL.value:
            self.brightness_combo.setVisible(True)
            self.param_label.setText("Select Monitor Brightness Step:")

    def browse_files(self):
        """File dialog picker for launching applications."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            "Select Executable or File", 
            "C:\\Program Files", 
            "Applications (*.exe);;All Files (*.*)"
        )
        if file_path:
            self.text_param_input.setText(file_path)

    def on_stroke_completed(self, points):
        """Receive drawn points from canvas, normalize, and count."""
        # 1. Normalize points using recognizer scaling
        normalized = self.recognizer.normalize_path(points)
        if not normalized:
            return
            
        self.raw_templates.append(points)
        self.normalized_templates.append(normalized)
        
        # Add to canvas background overlays so user can see their trace
        self.canvas.add_template_preview(points)
        self.canvas.clear_current()
        
        # Update progress counter
        count = len(self.raw_templates)
        self.status_info.setText(
            f"Draw shape on the canvas 3 times to train template matcher.\nDraws recorded: {count} / 3"
        )
        
        if count >= 3:
            self.status_info.setStyleSheet("color: #22c55e; font-size: 12px; line-height: 1.4;") # green success highlight
        else:
            self.status_info.setStyleSheet("color: #9ca3af; font-size: 12px; line-height: 1.4;")

    def clear_current_stroke(self):
        self.canvas.clear_current()

    def reset_training(self):
        """Wipe traces and reset training progress."""
        self.raw_templates = []
        self.normalized_templates = []
        self.canvas.clear_canvas()
        self.status_info.setText(
            "Draw shape on the canvas 3 times to train template matcher.\nDraws recorded: 0 / 3"
        )
        self.status_info.setStyleSheet("color: #9ca3af; font-size: 12px; line-height: 1.4;")

    def save_gesture(self):
        """Validate, store gesture/action mappings and templates to local DB."""
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Validation Error", "Please provide a name for this gesture.")
            return
            
        if not self.normalized_templates:
            QMessageBox.warning(self, "Validation Error", "Please draw the gesture shape on the canvas at least once.")
            return

        action_type = self.type_combo.currentData()
        action_type_str = action_type.value if hasattr(action_type, 'value') else action_type
        action_value = ""

        # Retrieve mapped parameter value depending on action type
        if action_type_str in [ActionType.OPEN_APP.value, ActionType.OPEN_URL.value, ActionType.KEYBOARD_SHORTCUT.value, ActionType.RUN_COMMAND.value]:
            action_value = self.text_param_input.text().strip()
            if not action_value:
                QMessageBox.warning(self, "Validation Error", "Please fill in the action parameter details.")
                return
        elif action_type_str == ActionType.MEDIA_CONTROL.value:
            action_value = self.media_combo.currentText()
        elif action_type_str == ActionType.BRIGHTNESS_CONTROL.value:
            action_value = self.brightness_combo.currentText()

        try:
            # Save gesture definition in database
            g_id = self.db_manager.add_gesture(name, action_type_str, action_value)
            
            # Save normalized templates
            for temp in self.normalized_templates:
                self.db_manager.add_template(g_id, temp)
                
            QMessageBox.information(self, "Success", f"Gesture '{name}' registered successfully!")
            
            # Reset UI form
            self.name_input.clear()
            self.text_param_input.clear()
            self.reset_training()
            
            # Emit notification to update dashboard table
            self.gesture_added.emit()
            
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to save gesture: {e}")
