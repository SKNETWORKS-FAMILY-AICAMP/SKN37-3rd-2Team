"""오늘의 코디 Streamlit 실행기."""
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parent


def main():
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", 8501))
        except OSError:
            sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen([
        sys.executable, "-m", "streamlit", "run", str(ROOT / "app.py"),
        "--server.address", "127.0.0.1", "--server.port", str(port),
        "--server.headless", "true",
    ], cwd=ROOT)
    try:
        http = build_opener(ProxyHandler({}))
        for _ in range(60):
            if server.poll() is not None:
                raise RuntimeError("Streamlit stopped during startup.")
            try:
                with http.open(url + "/_stcore/health", timeout=1) as response:
                    if response.read().strip() == b"ok":
                        break
            except OSError:
                pass
            time.sleep(0.5)
        else:
            raise RuntimeError("Streamlit did not become ready.")
        if "--check" in sys.argv:
            print("Streamlit health OK")
            return
        try:
            import webview
            webview.create_window("오늘의 코디", url, width=520, height=820)
            webview.start()
        except Exception:
            print(f"Open {url} in your browser. Press Ctrl+C here to stop.", flush=True)
            webbrowser.open(url)
            server.wait()
    except KeyboardInterrupt:
        pass
    finally:
        if server.poll() is None:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    main()