"""One command from a fresh checkout to the running globe. Skips finished stages.

    python scripts/demo.py [--port 8000] [--rebuild]
"""
import argparse
import shutil
import subprocess
import sys
import threading
import webbrowser

from graphcast_engine import paths

FRONTEND = paths.ROOT / "frontend"


def run(*cmd, cwd=paths.ROOT):
    print("\n>", *cmd, flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--rebuild", action="store_true", help="re-run the forecast and rebuild the frontend")
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()

    if not (paths.ERA5.exists() and paths.PARAMS.exists()):
        run(sys.executable, "scripts/download_assets.py")
    if args.rebuild or not paths.FORECAST_META.exists():
        run(sys.executable, "scripts/run_forecast.py")
        run(sys.executable, "scripts/evaluate_forecast.py")
    elif not (paths.METRICS / "wind_metrics.json").exists():
        run(sys.executable, "scripts/evaluate_forecast.py")
    if args.rebuild or not (FRONTEND / "dist/index.html").exists():
        npm = shutil.which("npm")
        if not npm:
            raise SystemExit("Node.js is needed once, to build the frontend: https://nodejs.org")
        if not (FRONTEND / "node_modules").exists():
            run(npm, "ci", cwd=FRONTEND)
        run(npm, "run", "build", cwd=FRONTEND)

    url = f"http://127.0.0.1:{args.port}"
    print(f"\nGlobe: {url}  (Ctrl+C to stop)")
    if not args.no_browser:
        threading.Timer(3, webbrowser.open, [url]).start()
    import uvicorn
    uvicorn.run("api.main:app", port=args.port)


if __name__ == "__main__":
    main()
