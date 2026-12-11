
import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path


# Store compiled LibreDWG outside the GitHub project.
BASE_DIR = Path(tempfile.gettempdir()) / "libredwg"

SOURCE_DIR = BASE_DIR / "source"
INSTALL_DIR = BASE_DIR / "install"

DWG2DXF = INSTALL_DIR / "bin" / "dwg2dxf"

BUILD_LOCK = threading.Lock()


def run_command(command, cwd=None, timeout=900):
    """Execute a Linux command and raise a readable error."""

    result = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(map(str, command))}\n"
            f"Output:\n{result.stdout[-3000:]}\n"
            f"Error:\n{result.stderr[-3000:]}"
        )

    return result


def ensure_libredwg():
    """
    Build LibreDWG if dwg2dxf is not already installed.

    Returns:
        tuple: (executable_path, runtime_environment)
    """

    with BUILD_LOCK:

        # Reuse an existing successful installation.
        if DWG2DXF.is_file() and os.access(DWG2DXF, os.X_OK):
            return str(DWG2DXF), get_runtime_environment()

        BASE_DIR.mkdir(parents=True, exist_ok=True)

        # Remove incomplete installations from previous attempts.
        if SOURCE_DIR.exists():
            shutil.rmtree(SOURCE_DIR)

        if INSTALL_DIR.exists():
            shutil.rmtree(INSTALL_DIR)

        print("Step 1: Downloading LibreDWG source...")

        run_command([
            "git",
            "clone",
            "--depth", "1",
            "https://github.com/LibreDWG/libredwg.git",
            str(SOURCE_DIR)
        ], timeout=240)

        print("Step 2: Generating build configuration...")

        run_command(
            ["sh", "./autogen.sh"],
            cwd=SOURCE_DIR,
            timeout=300
        )

        print("Step 3: Configuring LibreDWG...")

        run_command([
            "./configure",
            f"--prefix={INSTALL_DIR}",
            "--enable-release",
            "--enable-release",
            "--disable-docs",
            "--disable-bindings",
            "--disable-shared"
        ], cwd=SOURCE_DIR, timeout=300)

        print("Step 4: Compiling LibreDWG...")

        run_command(
            ["make", "-j2"],
            cwd=SOURCE_DIR,
            timeout=900
        )

        print("Step 5: Installing LibreDWG...")

        run_command(
            ["make", "install"],
            cwd=SOURCE_DIR,
            timeout=180
        )

        if not DWG2DXF.is_file():
            raise RuntimeError(
                f"dwg2dxf executable not found at {DWG2DXF}"
            )

        DWG2DXF.chmod(0o755)

        # Verify that the executable can actually start.
        run_command(
            [str(DWG2DXF), "--help"],
            timeout=30
        )

        print("LibreDWG installation successful!")

        return str(DWG2DXF), get_runtime_environment()


def get_runtime_environment():
    """Prepare environment variables for the converter."""

    env = os.environ.copy()

    env["PATH"] = (
        str(INSTALL_DIR / "bin")
        + os.pathsep
        + env.get("PATH", "")
    )

    return env
