
"""Verify an isolated application release using existing dependencies."""

import hashlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import zipfile

from contextlib import ExitStack
from pathlib import Path, PurePosixPath
from urllib.parse import quote

import requests


ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "artifacts/BhashaSetu_Application.zip"
REPORT = ROOT / "backend/verification/release_smoke.json"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha256(content):
    return hashlib.sha256(content).hexdigest()


def extract_verified(destination):
    with zipfile.ZipFile(ARCHIVE) as bundle:
        require(bundle.testzip() is None, "ZIP integrity failed")

        names = bundle.namelist()

        require(
            len(names) == len(set(names)),
            "Duplicate ZIP entries",
        )

        manifest = json.loads(
            bundle.read("BhashaSetu/RELEASE_MANIFEST.json")
        )

        expected = {
            "BhashaSetu/" + item["path"]
            for item in manifest["files"]
        }

        expected.add("BhashaSetu/RELEASE_MANIFEST.json")

        require(set(names) == expected, "Manifest entry mismatch")

        for name in names:
            path = PurePosixPath(name)

            require(
                not path.is_absolute()
                and ".." not in path.parts
                and "\\" not in name
                and ":" not in name
                and path.parts[0] == "BhashaSetu",
                "Unsafe archive path",
            )

            require(
                not any(
                    part.startswith(".env")
                    and part != ".env.example"
                    for part in path.parts
                ),
                "Private environment file detected",
            )

        for item in manifest["files"]:
            content = bundle.read("BhashaSetu/" + item["path"])

            require(
                len(content) == item["bytes"],
                f"Size mismatch: {item['path']}",
            )

            require(
                sha256(content) == item["sha256"],
                f"Checksum mismatch: {item['path']}",
            )

        bundle.extractall(destination)


def available_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def isolated_environment(project, port):
    env = os.environ.copy()

    for name in list(env):
        if name.startswith((
            "GEMINI_",
            "BHASHASETU_",
            "QUERY_EXPANSION_",
            "OCR_",
        )):
            env.pop(name, None)

    env.pop("PYTHONPATH", None)

    env.update({
        "PORT": str(port),
        "PYTHONUTF8": "1",
        "BHASHASETU_MODE": "offline",
        "BHASHASETU_DATA_DIR": str(project / "runtime_data"),
        "QUERY_EXPANSION_CACHE_ONLY": "false",
        "QUERY_EXPANSION_CACHE_DIR": str(project / "runtime_cache"),
        "PDF_EXTRACTION_MODE": "hybrid",
    })

    return env


def wait_for_api(base, process):
    deadline = time.monotonic() + 60

    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("Extracted API exited during startup")

        try:
            response = requests.get(
                base + "/api/health",
                timeout=2,
            )

            response.raise_for_status()
            return response.json()

        except requests.RequestException:
            time.sleep(0.5)

    raise RuntimeError("Extracted API startup timed out")


def run_checks(project, base, health, result):
    require(
        not health["gemini_configured"],
        "Unexpected Gemini configuration",
    )

    require(
        "tts_configured" not in health,
        "Unexpected audio configuration",
    )

    result["checks"].append("Isolated offline API startup")

    schema_response = requests.get(
        base + "/openapi.json",
        timeout=10,
    )

    schema_response.raise_for_status()

    fields = schema_response.json()[
        "components"
    ]["schemas"]["QueryRequest"]["properties"]

    require(
        "voice" not in fields and "voice_lang" not in fields,
        "Unexpected voice fields",
    )

    require(
        requests.get(
            base + "/audio/removed.wav",
            timeout=10,
        ).status_code == 404,
        "Unexpected audio route",
    )

    require(
        not (project / "backend/src/tts.py").exists(),
        "Unexpected TTS module",
    )

    require(
        not (
            project / "frontend/src/components/AudioPlayer.tsx"
        ).exists(),
        "Unexpected audio component",
    )

    result["checks"].append("Text-only API and application")

    ui = requests.get(base, timeout=10)

    require(
        ui.status_code == 200 and "BhashaSetu" in ui.text,
        "React interface unavailable",
    )

    require(
        requests.get(base + "/demo", timeout=10).status_code == 200,
        "Backup interface unavailable",
    )

    result["checks"].append("React and backup UI available")

    samples = sorted(
        (project / "backend/samples").glob("*.pdf")
    )

    require(len(samples) == 2, "Expected two synthetic PDFs")

    with ExitStack() as stack:
        files = [
            (
                "files",
                (
                    path.name,
                    stack.enter_context(path.open("rb")),
                    "application/pdf",
                ),
            )
            for path in samples
        ]

        uploaded = requests.post(
            base + "/api/upload",
            files=files,
            timeout=120,
        )

    uploaded.raise_for_status()

    uploaded_files = uploaded.json()["files"]

    require(
        len(uploaded_files) == 2,
        "Sample upload failed",
    )

    result["checks"].append("Synthetic PDF upload")

    indexed = requests.post(
        base + "/api/index",
        params={"mode": "offline"},
        timeout=300,
    )

    indexed.raise_for_status()

    result["checks"].append("Offline document indexing")

    questions = [
        ("How many books may students borrow?", 1),
        ("अध्ययन कक्ष में कितनी सीटें हैं?", 4),
    ]

    for question, expected_page in questions:
        response = requests.post(
            base + "/api/query",
            json={
                "question": question,
                "mode": "offline",
            },
            timeout=60,
        )

        response.raise_for_status()

        answer = response.json()

        require(
            not answer["abstained"],
            "Unexpected query abstention",
        )

        require(
            bool(answer["sources"]),
            "Missing query evidence",
        )

        require(
            answer["sources"][0]["page"] == expected_page,
            "Unexpected retrieved page",
        )

        require(
            "audio_url" not in answer,
            "Unexpected audio response",
        )

    result["checks"].append(
        "English and Hindi offline retrieval"
    )

    document = uploaded_files[0]
    document_url = (
        base + "/api/documents/" + quote(document, safe="")
    )

    pdf = requests.get(document_url, timeout=10)

    require(
        pdf.status_code == 200
        and pdf.content.startswith(b"%PDF-"),
        "PDF download failed",
    )

    deleted = requests.delete(document_url, timeout=30)
    deleted.raise_for_status()

    documents = requests.get(
        base + "/api/documents",
        timeout=10,
    )

    documents.raise_for_status()

    require(
        document not in documents.json()["documents"],
        "Document deletion failed",
    )

    result["checks"].append("PDF download and deletion")


def main():
    REPORT.parent.mkdir(parents=True, exist_ok=True)

    result = {
        "scope": (
            "Isolated extracted application using existing "
            "dependencies; not a fresh installation or full RAG test"
        ),
        "status": "failed",
        "checks": [],
    }

    try:
        require(ARCHIVE.is_file(), "Application archive missing")

        result["archive_sha256"] = sha256(ARCHIVE.read_bytes())

        with tempfile.TemporaryDirectory(
            prefix="bhashasetu-release-"
        ) as folder:

            extract_verified(folder)

            result["checks"].append(
                "ZIP and manifest checksum verification"
            )

            project = Path(folder) / "BhashaSetu"
            port = available_port()
            base = f"http://127.0.0.1:{port}"

            log_path = Path(folder) / "api.log"

            with log_path.open("w", encoding="utf-8") as log:
                process = subprocess.Popen(
                    [
                        sys.executable,
                        str(project / "backend/src/api.py"),
                    ],
                    cwd=project,
                    env=isolated_environment(project, port),
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )

                try:
                    health = wait_for_api(base, process)

                    run_checks(project, base, health, result)

                    result["status"] = "passed"

                finally:
                    process.terminate()

                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)

    except Exception as exc:
        result["error_type"] = type(exc).__name__
        print("RELEASE VERIFICATION: FAILED")
        print("Error type:", type(exc).__name__)
        print("Completed checks:", result["checks"])

    finally:
        REPORT.write_text(
            json.dumps(result, indent=2),
            encoding="utf-8",
        )

    print(json.dumps(result, indent=2))
    print("Report:", REPORT)

    if result["status"] != "passed":
        raise SystemExit(1)

    print("RELEASE VERIFICATION: PASSED")


if __name__ == "__main__":
    main()
