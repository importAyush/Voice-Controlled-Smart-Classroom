"""
Desktop Application Launcher for Voice-Controlled Smart Classroom.
Handles frozen Python snippet execution (--run-script), Waitress WSGI server,
and PyWebView native desktop window with browser fallback.
"""

import os
import sys
import runpy
import socket
import time
import threading
import webbrowser
import multiprocessing


def _find_available_port(preferred_port: int = 5000) -> int:
    """Return preferred_port if free on 127.0.0.1, otherwise an OS-assigned free port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred_port)) != 0:
            return preferred_port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_for_server(host: str, port: int, timeout: float = 20.0) -> bool:
    """Wait until the local HTTP server accepts TCP connections."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            if s.connect_ex((host, port)) == 0:
                return True
        time.sleep(0.15)
    return False


def _prewarm_models():
    """Pre-warm ML Intent Classifier, Vosk ASR, and SpeechBrain Biometrics."""
    print("\n[INFO] Pre-warming ML & Speech Components...")
    try:
        from ml.predict import load_intent_model
        load_intent_model()
        print("  -> [ML Intent Classifier] Loaded into memory.")
    except Exception as e:
        print(f"  -> [ML Intent Classifier Warning] {e}")

    try:
        from backend.speech_command import init_vosk_model
        init_vosk_model()
        print("  -> [Vosk ASR Engine] Loaded into memory.")
    except Exception as e:
        print(f"  -> [Vosk ASR Warning] {e}")

    try:
        from backend.speech_auth import _init_speechbrain
        _init_speechbrain()
        print("  -> [SpeechBrain Biometrics] Loaded into memory.")
    except Exception as e:
        print(f"  -> [SpeechBrain Warning] {e}")


def _ensure_stdio():
    """In windowed mode (console=False / pythonw), sys.stdout and sys.stderr are None."""
    if sys.stdout is None or sys.stderr is None:
        log_dir = os.path.join(
            os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
            "SmartClassroom",
            "logs",
        )
        try:
            os.makedirs(log_dir, exist_ok=True)
            log_file = open(os.path.join(log_dir, "desktop.log"), "a", encoding="utf-8", buffering=1)
        except OSError:
            log_file = open(os.devnull, "w", encoding="utf-8")
        if sys.stdout is None:
            sys.stdout = log_file
        if sys.stderr is None:
            sys.stderr = log_file


def main():
    from waitress import serve
    from backend.database import create_tables
    from app import create_app

    print("=" * 70)
    print("  VOICE-CONTROLLED SMART CLASSROOM DESKTOP")
    print("  Initializing Database & Application System...")
    print("=" * 70)

    create_tables()
    _prewarm_models()

    flask_app = create_app()
    preferred_port = int(os.environ.get("PORT", 5000))
    port = _find_available_port(preferred_port)
    host = "127.0.0.1"
    url = f"http://{host}:{port}"

    server_thread = threading.Thread(
        target=serve,
        args=(flask_app,),
        kwargs={"host": host, "port": port, "threads": 4},
        daemon=True,
    )
    server_thread.start()

    if not _wait_for_server(host, port, timeout=20.0):
        print(f"[ERROR] Server failed to start on {url} within timeout.")
        sys.exit(1)

    print(f"\n[SUCCESS] Server listening on {url}")

    try:
        import webview
        print("[INFO] Launching native desktop window via PyWebView...")
        webview.create_window("Voice-Controlled Smart Classroom", url, width=1366, height=820)
        webview.start()
    except Exception as e:
        print(f"[WARNING] PyWebView unavailable ({e}). Opening in default web browser...")
        webbrowser.open(url)
        try:
            while server_thread.is_alive():
                time.sleep(1.0)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    multiprocessing.freeze_support()

    # Restricted worker mode for frozen compiler.py Python execution
    if len(sys.argv) >= 3 and sys.argv[1] == "--run-script":
        script_path = sys.argv[2]
        sys.argv = [script_path] + sys.argv[3:]
        try:
            runpy.run_path(script_path, run_name="__main__")
            sys.exit(0)
        except SystemExit as exc:
            sys.exit(exc.code if isinstance(exc.code, int) else 0)

    _ensure_stdio()
    main()
