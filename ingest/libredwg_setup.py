
import os
import shutil
import subprocess
import tempfile
import threading
import time
import selectors
from pathlib import Path


# --------------------------------------------------
# LIBREDWG CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(tempfile.gettempdir()) / "libredwg"

SOURCE_DIR = BASE_DIR / "source"
INSTALL_DIR = BASE_DIR / "install"

DWG2DXF = INSTALL_DIR / "bin" / "dwg2dxf"

BUILD_LOCK = threading.Lock()


# --------------------------------------------------
# COMMAND EXECUTION WITH LIVE LOGGING
# --------------------------------------------------

def run_command(command, cwd=None, timeout=900):

    command = [str(x) for x in command]

    print(
        f"\n[LIBREDWG] COMMAND START: {' '.join(command)}",
        flush=True
    )

    started = time.monotonic()
    output_tail = ""

    process = subprocess.Popen(
        command,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        bufsize=0
    )

    selector = selectors.DefaultSelector()
    selector.register(process.stdout, selectors.EVENT_READ)

    try:
        while True:

            elapsed = time.monotonic() - started

            if elapsed > timeout:
                process.kill()
                process.wait()

                raise TimeoutError(
                    f"Command timed out after {timeout} seconds: "
                    f"{' '.join(command)}"
                )

            events = selector.select(timeout=1)

            for key, _ in events:

                chunk = os.read(key.fd, 4096)

                if not chunk:
                    selector.unregister(key.fileobj)
                    continue

                text = chunk.decode("utf-8", errors="replace")

                print(text, end="", flush=True)

                output_tail = (output_tail + text)[-5000:]

            if process.poll() is not None and not selector.get_map():
                break

        return_code = process.wait()

    finally:
        selector.close()

        if process.poll() is None:
            process.kill()
            process.wait()

        process.stdout.close()

    if return_code != 0:
        raise RuntimeError(
            f"\nCommand failed with exit code {return_code}: "
            f"{' '.join(command)}\n"
            f"Last output:\n{output_tail}"
        )

    print(
        f"\n[LIBREDWG] COMMAND COMPLETED "
        f"in {time.monotonic() - started:.1f}s",
        flush=True
    )


# --------------------------------------------------
# LIBREDWG INSTALLATION
# --------------------------------------------------

def ensure_libredwg():

    with BUILD_LOCK:

        # Reuse an existing successful installation.
        if DWG2DXF.is_file() and os.access(DWG2DXF, os.X_OK):

            print(
                "[LIBREDWG] Existing installation found.",
                flush=True
            )

            return str(DWG2DXF), get_runtime_environment()

        print(
            "[LIBREDWG] Starting installation.",
            flush=True
        )

        BASE_DIR.mkdir(parents=True, exist_ok=True)

        # Remove incomplete previous attempts.
        if SOURCE_DIR.exists():
            shutil.rmtree(SOURCE_DIR)

        if INSTALL_DIR.exists():
            shutil.rmtree(INSTALL_DIR)

        # STEP 1: DOWNLOAD SOURCE
        print(
            "[LIBREDWG STEP 1] Downloading source...",
            flush=True
        )

        run_command(
            [
                "git",
                "clone",
                "--depth",
                "1",
                "https://github.com/LibreDWG/libredwg.git",
                str(SOURCE_DIR)
            ],
            timeout=240
        )

        print(
            "[LIBREDWG STEP 1] Completed.",
            flush=True
        )

        # STEP 2: GENERATE BUILD CONFIGURATION
        print(
            "[LIBREDWG STEP 2] Running autogen...",
            flush=True
        )

        run_command(
            ["sh", "./autogen.sh"],
            cwd=SOURCE_DIR,
            timeout=300
        )

        print(
            "[LIBREDWG STEP 2] Completed.",
            flush=True
        )

        # STEP 3: CONFIGURE
        print(
            "[LIBREDWG STEP 3] Configuring LibreDWG...",
            flush=True
        )

        run_command(
            [
                "./configure",
                f"--prefix={INSTALL_DIR}",
                "--enable-release",
                "--disable-docs",
                "--disable-bindings",
                "--disable-shared"
            ],
            cwd=SOURCE_DIR,
            timeout=300
        )

        print(
            "[LIBREDWG STEP 3] Completed.",
            flush=True
        )

        # STEP 4: COMPILE
        print(
            "[LIBREDWG STEP 4] Compiling LibreDWG...",
            flush=True
        )

        run_command(
            ["make", "-j2"],
            cwd=SOURCE_DIR,
            timeout=900
        )

        print(
            "[LIBREDWG STEP 4] Completed.",
            flush=True
        )

        # STEP 5: INSTALL
        print(
            "[LIBREDWG STEP 5] Installing LibreDWG...",
            flush=True
        )

        run_command(
            ["make", "install"],
            cwd=SOURCE_DIR,
            timeout=180
        )

        print(
            "[LIBREDWG STEP 5] Completed.",
            flush=True
        )

        # STEP 6: VERIFY EXECUTABLE
        if not DWG2DXF.is_file():

            raise RuntimeError(
                f"dwg2dxf executable not found at {DWG2DXF}"
            )

        DWG2DXF.chmod(0o755)

        print(
            "[LIBREDWG STEP 6] Verifying dwg2dxf...",
            flush=True
        )

        run_command(
            [str(DWG2DXF), "--help"],
            timeout=30
        )

        print(
            "[LIBREDWG] INSTALLATION SUCCESSFUL.",
            flush=True
        )

        return str(DWG2DXF), get_runtime_environment()


# --------------------------------------------------
# RUNTIME ENVIRONMENT
# --------------------------------------------------

def get_runtime_environment():

    env = os.environ.copy()

    env["PATH"] = (
        str(INSTALL_DIR / "bin")
        + os.pathsep
        + env.get("PATH", "")
    )

    return env
