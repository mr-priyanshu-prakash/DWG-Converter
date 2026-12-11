"""Validate uploaded CAD files and convert DWG to DXF."""

import hashlib
import logging
import shutil
import subprocess

from pathlib import Path

from .libredwg_setup import ensure_libredwg


log = logging.getLogger(__name__)

MAX_MB = 50
TIMEOUT_S = 120

DWG_VERSIONS = {
    "AC1009": "R12",
    "AC1012": "R13",
    "AC1014": "R14",
    "AC1015": "2000",
    "AC1018": "2004",
    "AC1021": "2007",
    "AC1024": "2010",
    "AC1027": "2013",
    "AC1032": "2018",
}


class IngestError(Exception):
    """Readable ingestion error."""


def file_hash(path: Path) -> str:
    h = hashlib.sha256()

    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)

    return h.hexdigest()


def validate(path: Path) -> dict:
    """Validate extension, size and DWG signature."""

    path = Path(path)

    if not path.is_file():
        raise IngestError("File not found.")

    ext = path.suffix.lower()

    if ext not in (".dwg", ".dxf"):
        raise IngestError("Only .dwg or .dxf files are supported.")

    size_mb = path.stat().st_size / 1e6

    if size_mb > MAX_MB:
        raise IngestError(
            f"File is {size_mb:.1f} MB; limit is {MAX_MB} MB."
        )

    info = {
        "name": path.name,
        "ext": ext,
        "size_mb": round(size_mb, 2),
        "sha256": file_hash(path),
        "dwg_version": None,
    }

    if ext == ".dwg":

        with open(path, "rb") as f:
            magic = f.read(6).decode("ascii", "ignore")

        if magic not in DWG_VERSIONS:
            raise IngestError(
                "File is not a valid DWG or has an unsupported header."
            )

        info["dwg_version"] = (
            f"{magic} ({DWG_VERSIONS[magic]})"
        )

    return info


def dwg_to_dxf(dwg: Path, out_dir: Path) -> Path:
    """Convert DWG to DXF using LibreDWG."""

    log.info("DWG_CONVERSION_START | file=%s", dwg.name)

    exe = shutil.which("dwg2dxf")
    env = None

    if exe:
        log.info("DWG_CONVERTER_FOUND | path=%s", exe)

    else:
        log.warning(
            "DWG_CONVERTER_NOT_FOUND | starting LibreDWG setup"
        )

        try:
            log.info("LIBREDWG_SETUP_START")

            exe, env = ensure_libredwg()

            log.info(
                "LIBREDWG_SETUP_COMPLETE | executable=%s", exe
            )

        except Exception as exc:
            log.exception("LIBREDWG_SETUP_FAILED")

            raise IngestError(
                f"DWG converter installation failed: {exc}"
            ) from exc

    out_dir.mkdir(parents=True, exist_ok=True)

    dxf = out_dir / (Path(dwg).stem + ".dxf")
    dxf.unlink(missing_ok=True)

    log.info("DWG_TO_DXF_STARTED | file=%s", dwg.name)

    try:
        result = subprocess.run(
            [exe, "-y", "-o", str(dxf), str(dwg)],
            capture_output=True,
            text=True,
            timeout=TIMEOUT_S,
            env=env,
        )

    except subprocess.TimeoutExpired as exc:
        log.exception("DWG_TO_DXF_TIMEOUT")

        raise IngestError(
            f"DWG conversion exceeded {TIMEOUT_S} seconds."
        ) from exc

    if not dxf.exists() or dxf.stat().st_size == 0:

        log.error(
            "DWG_TO_DXF_FAILED | return_code=%s | stderr=%s",
            result.returncode,
            (result.stderr or "")[-2000:],
        )

        raise IngestError(
            "DWG conversion failed. Check the DWG version "
            "and LibreDWG compatibility."
        )

    if result.returncode != 0:
        log.warning(
            "DWG_TO_DXF_WARNING | return_code=%s | stderr=%s",
            result.returncode,
            (result.stderr or "")[-2000:],
        )

    log.info(
        "DWG_TO_DXF_COMPLETE | output_size=%s",
        dxf.stat().st_size,
    )

    return dxf


def to_dxf(path: Path, work_dir: Path) -> tuple[Path, dict]:
    """Validate and convert if the uploaded file is DWG."""

    info = validate(path)

    if info["ext"] == ".dxf":
        return Path(path), info

    return dwg_to_dxf(Path(path), Path(work_dir)), info
