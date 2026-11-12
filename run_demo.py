"""One-command local launch: mock FastAPI in a thread + Gradio on another port."""

from __future__ import annotations

import os
import threading
import time

import httpx
import uvicorn

from lms_insight.config import load_environment
from lms_insight.mock_api import app


def start_mock_api(port: int = 8001) -> None:
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", access_log=False)
    )
    thread = threading.Thread(target=server.run, name="lms-mock-api", daemon=True)
    thread.start()
    for _ in range(60):
        try:
            r = httpx.get(f"http://127.0.0.1:{port}/health", timeout=0.3)
            if r.is_success and r.json().get("service") == "lms-insight-mock-api":
                return
            raise RuntimeError("Port is occupied by a different service")
        except httpx.RequestError:
            time.sleep(0.1)
    raise RuntimeError("Mock API failed to start on port 8001")


def main() -> None:
    load_environment()
    os.environ.setdefault("LMS_API_URL", "http://127.0.0.1:8001")
    start_mock_api()
    from lms_insight.ui import build_ui

    print("Mock API: http://127.0.0.1:8001/docs")
    print("Gradio UI: http://127.0.0.1:7860")
    build_ui().launch(server_name="127.0.0.1", server_port=7860, share=False, show_error=False)


if __name__ == "__main__":
    main()
