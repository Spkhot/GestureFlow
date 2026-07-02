import sys
import os
import winreg

REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "GestureFlow"

def set_autostart(enabled: bool = True) -> bool:
    """
    Register or unregister the application to run automatically on Windows startup.
    """
    if getattr(sys, 'frozen', False):
        # Bundled by PyInstaller: sys.executable points to GestureFlow.exe
        exe_path = f'"{os.path.abspath(sys.executable)}"'
    else:
        # Running as python script: execute via python.exe passing main.py
        exe_path = f'"{sys.executable}" "{os.path.abspath(sys.argv[0])}"'
        
    try:
        # Open registry key with set value access
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            REG_KEY,
            0,
            winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE
        )
        
        if enabled:
            # Write key pointing to current execution path
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, exe_path)
            print(f"StartupManager: Auto-start registered for {exe_path}")
        else:
            # Remove key if present
            try:
                winreg.DeleteValue(key, APP_NAME)
                print("StartupManager: Auto-start unregistered")
            except FileNotFoundError:
                pass  # Key wasn't set, do nothing
                
        winreg.CloseKey(key)
        return True
    except Exception as e:
        print(f"StartupManager: Registry adjustment failed: {e}")
        return False

def is_autostart_enabled() -> bool:
    """
    Check if the application is currently registered to start with Windows.
    """
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            REG_KEY,
            0,
            winreg.KEY_READ
        )
        try:
            # Query if value exists
            winreg.QueryValueEx(key, APP_NAME)
            winreg.CloseKey(key)
            return True
        except FileNotFoundError:
            winreg.CloseKey(key)
            return False
    except Exception:
        return False
