import os
import sys
import subprocess
import time

def main():
    print("==================================================")
    print("   Starting FollowCare Hospital SaaS Platform     ")
    print("==================================================")

    base_dir = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.join(base_dir, "backend")
    frontend_dir = os.path.join(base_dir, "frontend")

    # Ensure backend is on PYTHONPATH
    env = os.environ.copy()
    env["PYTHONPATH"] = backend_dir

    print("\n[1/2] Launching FastAPI Backend on http://127.0.0.1:8000 ...")
    backend_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=backend_dir,
        env=env
    )

    print("[2/2] Launching React Vite Frontend on http://localhost:5173 ...")
    npm_cmd = r"C:\Program Files\nodejs\npm.cmd" if os.path.exists(r"C:\Program Files\nodejs\npm.cmd") else "npm"
    frontend_proc = subprocess.Popen(
        [npm_cmd, "run", "dev"],
        cwd=frontend_dir,
        shell=True
    )

    print("\nFollowCare is running!")
    print("  - Backend API:    http://127.0.0.1:8000/docs")
    print("  - Web Dashboard:  http://localhost:5173")
    print("\nPress Ctrl+C to terminate both servers.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down FollowCare...")
        backend_proc.terminate()
        frontend_proc.terminate()
        print("Done.")

if __name__ == "__main__":
    main()
