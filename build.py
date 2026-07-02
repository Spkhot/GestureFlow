import subprocess
import sys
import os

def run_build():
    print("==================================================")
    print("         GestureFlow Standalone Builder           ")
    print("==================================================")
    
    # 1. Install PyInstaller in the active virtual environment
    print("\n[1/3] Ensuring PyInstaller is installed...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error installing PyInstaller: {e}")
        sys.exit(1)

    # 2. Configure PyInstaller command arguments
    # --onefile: Bundles everything into a single .exe
    # --noconsole: Prevents command prompt from opening behind the GUI
    # --add-data: Ensures our custom styles.css is packaged inside the binary
    print("\n[2/3] Building standalone executable file (this may take a minute)...")
    build_cmd = [
        "pyinstaller",
        "--noconfirm",
        "--onefile",
        "--noconsole",
        "--name=GestureFlow",
        "--add-data=ui/styles.css;ui",
        "main.py"
    ]

    try:
        # Run PyInstaller
        subprocess.run(build_cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"\nPackaging failed: {e}")
        print("Tip: Make sure no other process is holding locks on the 'dist' folder.")
        sys.exit(1)

    # 3. Verify Output
    exe_path = os.path.join("dist", "GestureFlow.exe")
    if os.path.exists(exe_path):
        print("\n==================================================")
        print("                  BUILD SUCCESS!                  ")
        print("==================================================")
        print(f"Standalone executable: {os.path.abspath(exe_path)}")
        print("\nYou can now share this 'GestureFlow.exe' file directly.")
        print("When users double-click it, it runs instantly.")
    else:
        print("\nBuild completed but executable was not found.")

if __name__ == "__main__":
    run_build()
