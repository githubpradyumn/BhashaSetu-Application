
"""Build a clean, checksum-verified BhashaSetu application release."""

import hashlib
import json
import os
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from dotenv import dotenv_values


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "artifacts"

ARCHIVE = OUTPUT / "BhashaSetu_Application.zip"
STAGING = OUTPUT / "BhashaSetu_Application.zip.tmp"

DIRECTORIES = [
    "backend/src",
    "backend/tests",
    "backend/scripts",
    "backend/eval",
    "backend/samples",
    "frontend/src",
    "frontend/dist",
    "docs",
]

REQUIRED_FILES = [
    "README.md",
    ".gitignore",
    "setup.bat",
    "start.bat",
    "backend/README.md",
    "backend/.gitignore",
    "backend/.env.example",
    "backend/requirements.txt",
    "backend/requirements-lite.txt",
    "backend/requirements-dev.txt",
    "backend/start_full.bat",
    "backend/start_offline.bat",
    "backend/src/api.py",
    "backend/src/config.py",
    "backend/eval/metrics.py",
    "backend/eval/validate_dataset.py",
    "frontend/package.json",
    "frontend/package-lock.json",
    "frontend/index.html",
    "frontend/vite.config.ts",
    "frontend/tsconfig.json",
    "frontend/tsconfig.node.json",
    "frontend/postcss.config.js",
    "frontend/tailwind.config.js",
    "frontend/dist/index.html",
]

OPTIONAL_FILES = [
    ".vscode/tasks.json",
    "frontend/.env.example",
    "frontend/.gitignore",
    "frontend/README.md",
]

EXCLUDED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
}

EXCLUDED_SUFFIXES = {
    ".pyc",
    ".pyo",
    ".log",
    ".tmp",
    ".temp",
    ".zip",
    ".key",
    ".pem",
    ".tsbuildinfo",
}


def sha256(content):
    return hashlib.sha256(content).hexdigest()


def allowed(path):
    relative = path.relative_to(ROOT)

    if any(part in EXCLUDED_DIRECTORIES for part in relative.parts):
        return False

    if path.suffix.lower() in EXCLUDED_SUFFIXES:
        return False

    if path.name.startswith(".env"):
        return path.name == ".env.example"

    if path.is_symlink():
        return False

    return path.is_file()


def collect_files():
    files = set()

    for name in REQUIRED_FILES:
        path = ROOT / name

        if not path.is_file():
            raise FileNotFoundError(f"Required file missing: {name}")

        if not allowed(path):
            raise RuntimeError(f"Required file excluded: {name}")

        files.add(path)

    for name in OPTIONAL_FILES:
        path = ROOT / name

        if allowed(path):
            files.add(path)

    for name in DIRECTORIES:
        directory = ROOT / name

        if not directory.is_dir():
            raise FileNotFoundError(f"Required directory missing: {name}")

        for path in directory.rglob("*"):
            if allowed(path):
                files.add(path)

    return sorted(files)


def collect_secrets():
    secrets = set()

    sources = [dict(os.environ)]

    for directory in [ROOT, ROOT / "backend", ROOT / "frontend"]:
        for path in directory.glob(".env*"):
            if path.is_file() and not path.name.endswith(".example"):
                sources.append(dotenv_values(path))

    for source in sources:
        for key, value in source.items():
            if not value or len(value) <= 12:
                continue

            if any(
                word in key.upper()
                for word in ["KEY", "TOKEN", "SECRET", "PASSWORD"]
            ):
                secrets.add(value.encode("utf-8"))

    return secrets


def verify_archive(path):
    with zipfile.ZipFile(path) as bundle:
        if bundle.testzip() is not None:
            raise RuntimeError("ZIP integrity verification failed")

        names = bundle.namelist()

        if len(names) != len(set(names)):
            raise RuntimeError("Duplicate archive entries detected")

        manifest = json.loads(
            bundle.read("BhashaSetu/RELEASE_MANIFEST.json")
        )

        expected_names = {
            "BhashaSetu/" + item["path"]
            for item in manifest["files"]
        }

        expected_names.add("BhashaSetu/RELEASE_MANIFEST.json")

        if set(names) != expected_names:
            raise RuntimeError("Archive manifest mismatch")

        for item in manifest["files"]:
            content = bundle.read("BhashaSetu/" + item["path"])

            if len(content) != item["bytes"]:
                raise RuntimeError(f"Size mismatch: {item['path']}")

            if sha256(content) != item["sha256"]:
                raise RuntimeError(f"Checksum mismatch: {item['path']}")

        for name in names:
            parts = Path(name).parts

            if any(part in EXCLUDED_DIRECTORIES for part in parts):
                raise RuntimeError(f"Excluded directory: {name}")

            if any(
                part.startswith(".env") and part != ".env.example"
                for part in parts
            ):
                raise RuntimeError(f"Environment file detected: {name}")

    return manifest


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)

    files = collect_files()
    secrets = collect_secrets()

    manifest = {
        "project": "BhashaSetu",
        "release_type": "application",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "file_count": len(files),
        "files": [],
    }

    try:
        with zipfile.ZipFile(
            STAGING,
            "w",
            zipfile.ZIP_DEFLATED,
            compresslevel=8,
        ) as bundle:

            for path in files:
                relative = path.relative_to(ROOT).as_posix()
                content = path.read_bytes()

                if any(secret in content for secret in secrets):
                    raise RuntimeError(
                        f"Release blocked: secret detected in {relative}"
                    )

                bundle.writestr("BhashaSetu/" + relative, content)

                manifest["files"].append({
                    "path": relative,
                    "bytes": len(content),
                    "sha256": sha256(content),
                })

            bundle.writestr(
                "BhashaSetu/RELEASE_MANIFEST.json",
                json.dumps(manifest, indent=2),
            )

        verify_archive(STAGING)

        STAGING.replace(ARCHIVE)

        digest = sha256(ARCHIVE.read_bytes())

        (OUTPUT / "BhashaSetu_Application.sha256").write_text(
            f"{digest}  {ARCHIVE.name}\n",
            encoding="ascii",
        )

        print("APPLICATION PACKAGING: PASSED")
        print("Packaged files:", len(files))
        print("Archive size:", ARCHIVE.stat().st_size, "bytes")
        print("ZIP integrity: PASSED")
        print("Manifest verification: PASSED")
        print("Known-secret scan: PASSED")
        print("SHA256:", digest)
        print("Archive:", ARCHIVE)

    finally:
        if STAGING.exists():
            STAGING.unlink()


if __name__ == "__main__":
    main()
