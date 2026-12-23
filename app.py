"""SmartLiva Web Application Entrypoint.

Starts the FastAPI server serving both API endpoints and React SPA frontend.
"""

import argparse
import sys
from pathlib import Path

# The API package lives in backend/src
ROOT_DIR = Path(__file__).resolve().parent / "backend"
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import uvicorn


def main() -> None:
    """Parse CLI arguments and launch the uvicorn web server."""
    parser = argparse.ArgumentParser(description="Start the SmartLiva Web Application & API Server.")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Host IP to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind (default: 8000)")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload on code changes")
    args = parser.parse_args()

    print(f"SmartLiva: http://localhost:{args.port}")

    uvicorn.run("src.api.server:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    main()
