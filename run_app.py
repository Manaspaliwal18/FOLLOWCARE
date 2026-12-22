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

    # Anchor both services at the project root. The backend database and backups
    # are also project-root-relative, so this avoids a second database under backend/.
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [backend_dir, env.get("PYTHONPATH", "")]))

    print("\n[1/2] Launching FastAPI Backend on http://127.0.0.1:8000 ...")
    backend_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--app-dir", backend_dir, "--host", "127.0.0.1", "--port", "8000"],
        cwd=base_dir,
        env=env
    )

    print("[2/2] Launching React Vite Frontend on http://localhost:5173 ...")
    npm_cmd = r"C:\Program Files\nodejs\npm.cmd" if os.path.exists(r"C:\Program Files\nodejs\npm.cmd") else "npm"
    frontend_proc = subprocess.Popen(
        [npm_cmd, "run", "dev"],
        cwd=frontend_dir,
        shell=(os.name == "nt")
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
        backend_proc.wait(timeout=10)
        frontend_proc.wait(timeout=10)
        print("Done.")

if __name__ == "__main__":
    main()
