#this launches the streamlit app 
import subprocess, sys
from pathlib import Path 
AppFile = Path(__file__).with_name("gui.py")
def main():
    try:
        import sys
        print("EXE:", sys.executable)
        print("PATH0:", sys.path[0])
        import streamlit 
    except ImportError:
        print("ImportError:", repr(err))
        return 1
    cmd = [sys.executable, "-m", "streamlit", "run", str(AppFile)]
    try:
        return subprocess.run(cmd).returncode
    except KeyboardInterrupt:
        return 0

if __name__ == "__main__":
    sys.exit(main())
