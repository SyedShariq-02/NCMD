import subprocess
import sys
import webbrowser
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"


def start_backend():
    subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--reload", "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(BACKEND),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )


def open_frontend():
    time.sleep(2)
    webbrowser.open("file://" + str(FRONTEND / "index.html"))


if __name__ == "__main__":
    start_backend()
    threading.Thread(target=open_frontend, daemon=True).start()
    print("AI Vision Studio starter is running.")
    print("Backend: http://127.0.0.1:8000/health")
    print("Frontend: file://" + str(FRONTEND / "index.html"))
