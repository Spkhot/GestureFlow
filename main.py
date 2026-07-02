import sys
import os

# Ensure the root directory is on the path so modules are easily imported
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import Qt
from ui.main_window import MainWindow

def main():
    # Set high DPI scaling attributes for modern screens
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
    
    app = QApplication(sys.argv)
    app.setApplicationName("GestureFlow")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("GestureFlow")
    
    # Avoid terminating application when window is closed (since we run in tray)
    app.setQuitOnLastWindowClosed(False)

    try:
        window = MainWindow()
        sys.exit(app.exec())
    except Exception as e:
        print(f"Critical error on startup: {e}")
        # Show standard warning GUI dialog in case of failure
        error_app = QApplication.instance() or QApplication(sys.argv)
        QMessageBox.critical(
            None,
            "GestureFlow Startup Error",
            f"A critical error occurred while launching GestureFlow:\n\n{e}\n\n"
            "Please ensure you are running on Windows and that keyboard hooks are allowed."
        )
        sys.exit(1)

if __name__ == "__main__":
    main()
