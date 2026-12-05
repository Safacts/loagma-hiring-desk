"""Set up and run the native SQLite demonstration.

The script intentionally performs only project-local work. It does not install
system tools or modify unrelated user directories.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"


def executable(name: str, *, optional: bool = False) -> list[str] | None:
    found = shutil.which(name)
    if found:
        return [found]
    if name == "bun":
        candidates = [
            Path.home() / ".bun" / "bin" / "bun.exe",
            Path.home() / ".bun" / "bin" / "bun",
        ]
        for candidate in candidates:
            if candidate.is_file():
                return [str(candidate)]
    if name == "uv":
        try:
            import importlib.util

            if importlib.util.find_spec("uv") is not None:
                return [sys.executable, "-m", "uv"]
        except ModuleNotFoundError:
            pass
        # `uv run bootstrap.py` has already synchronized the current virtual
        # environment, but uv itself may not be on PATH inside that process.
        if optional and ".venv" in Path(sys.executable).parts:
            return None
    raise RuntimeError(
        f"Required tool '{name}' was not found. Install it from the official distribution and retry."
    )


def run(command: list[str], *, cwd: Path = ROOT, env: dict[str, str] | None = None) -> None:
    print(f"+ {' '.join(command)}", flush=True)
    subprocess.run(command, cwd=cwd, env=env, check=True)


def main() -> int:
    try:
        uv = executable("uv", optional=True)
        bun = executable("bun")
        for directory in (ROOT / "data", ROOT / "media" / "resumes", ROOT / "staticfiles"):
            directory.mkdir(parents=True, exist_ok=True)

        env = os.environ.copy()
        env.setdefault("SQLITE_PATH", str(ROOT / "data" / "db.sqlite3"))
        env.setdefault("MEDIA_ROOT", str(ROOT / "media"))
        env.setdefault("STATIC_ROOT", str(ROOT / "staticfiles"))
        env.setdefault("DJANGO_DEBUG", "1")

        if uv:
            run(uv + ["sync", "--locked"], env=env)
            python_runner = uv + ["run", "python"]
        else:
            print("uv is not on PATH; using the already synchronized uv environment.", flush=True)
            python_runner = [sys.executable]
        run(bun + ["install", "--frozen-lockfile"], cwd=FRONTEND, env=env)
        run(bun + ["run", "build"], cwd=FRONTEND, env=env)
        run(python_runner + ["backend/manage.py", "migrate", "--noinput"], env=env)
        run(python_runner + ["backend/manage.py", "collectstatic", "--noinput"], cwd=ROOT, env=env)
        run(python_runner + ["backend/manage.py", "seed_demo"], env=env)

        host = env.get("LOAGMA_HOST", "127.0.0.1")
        port = env.get("LOAGMA_PORT", "8000")
        print(f"Starting native mode at http://{host}:{port} (Ctrl+C to stop).", flush=True)
        completed = subprocess.run(
            python_runner + ["backend/manage.py", "runserver", f"{host}:{port}", "--noreload"],
            cwd=ROOT,
            env=env,
            check=False,
        )
        return completed.returncode
    except FileNotFoundError as exc:
        print(f"Missing prerequisite: {exc}", file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as exc:
        print(f"Command failed with exit code {exc.returncode}.", file=sys.stderr)
        return exc.returncode or 1
    except KeyboardInterrupt:
        print("Native server stopped.", flush=True)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
