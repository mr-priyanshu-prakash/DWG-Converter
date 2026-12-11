"""Step 1: validate an uploaded file and convert DWG -> DXF (LibreDWG)."""
from .libredwg_setup import ensure_libredwg
import hashlib, logging, shutil, subprocess
from pathlib import Path


log = logging.getLogger(__name__)
MAX_MB = 50
TIMEOUT_S = 120
# DWG magic bytes -> AutoCAD release name
DWG_VERSIONS = {"AC1009": "R12", "AC1012": "R13", "AC1014": "R14", "AC1015": "2000",
                "AC1018": "2004", "AC1021": "2007", "AC1024": "2010",
                "AC1027": "2013", "AC1032": "2018"}


class IngestError(Exception):
    """Readable error that can be shown directly to the user."""


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def validate(path: Path) -> dict:
    """Check extension, size and real file signature. Returns file info."""
    path = Path(path)
    if not path.is_file():
        raise IngestError("File not found.")
    ext = path.suffix.lower()
    if ext not in (".dwg", ".dxf"):
        raise IngestError("Only .dwg or .dxf files are supported.")
    size_mb = path.stat().st_size / 1e6
    if size_mb > MAX_MB:
        raise IngestError(f"File is {size_mb:.1f} MB; limit is {MAX_MB} MB.")
    info = {"name": path.name, "ext": ext, "size_mb": round(size_mb, 2),
            "sha256": file_hash(path), "dwg_version": None}
    if ext == ".dwg":
        with open(path, "rb") as f:
            magic = f.read(6).decode("ascii", "ignore")
        if magic not in DWG_VERSIONS:
            raise IngestError("File is not a valid DWG (unknown header). "
                              "It may be corrupt or renamed.")
        info["dwg_version"] = f"{magic} ({DWG_VERSIONS[magic]})"
    return info

'''
def dwg_to_dxf(dwg: Path, out_dir: Path) -> Path:
    """Run LibreDWG's dwg2dxf in a subprocess with a timeout."""
    exe = shutil.which("dwg2dxf")
    if not exe:
        raise IngestError("DWG converter (dwg2dxf) is not installed on this server.")
    out_dir.mkdir(parents=True, exist_ok=True)
    dxf = out_dir / (Path(dwg).stem + ".dxf")
    dxf.unlink(missing_ok=True)
    try:
        r = subprocess.run([exe, "-y", "-o", str(dxf), str(dwg)],
                           capture_output=True, text=True, timeout=TIMEOUT_S)
    except subprocess.TimeoutExpired:
        raise IngestError(f"Conversion timed out after {TIMEOUT_S}s.")
    # dwg2dxf may return non-zero on minor warnings yet still write a usable file
    if not dxf.exists() or dxf.stat().st_size == 0:
        log.error("dwg2dxf failed rc=%s stderr=%s", r.returncode, r.stderr[-500:])
        raise IngestError("DWG could not be converted. Try exporting it as DXF from AutoCAD.")
    if r.returncode != 0:
        log.warning("dwg2dxf finished with warnings rc=%s", r.returncode)
    return dxf
'''
'''
def dwg_to_dxf(dwg: Path, out_dir: Path) -> Path:
    """Convert DWG to DXF using LibreDWG."""

    exe = shutil.which("dwg2dxf")
    env = None

    if not exe:
        try:
            exe, env = ensure_libredwg()
        except Exception as exc:
            log.exception("LibreDWG installation failed")
            raise IngestError(
                f"DWG converter installation failed: {exc}"
            ) from exc

    out_dir.mkdir(parents=True, exist_ok=True)

    dxf = out_dir / (Path(dwg).stem + ".dxf")
    dxf.unlink(missing_ok=True)

    try:
        r = subprocess.run(
            [exe, "-y", "-o", str(dxf), str(dwg)],
            capture_output=True,
            text=True,
            timeout=TIMEOUT_S,
            env=env
        )

    except subprocess.TimeoutExpired:
        raise IngestError(
            f"Conversion timed out after {TIMEOUT_S}s."
        )

    if not dxf.exists() or dxf.stat().st_size == 0:
        log.error(
            "dwg2dxf failed rc=%s stderr=%s",
            r.returncode,
            r.stderr[-1000:]
        )

        raise IngestError(
            "DWG conversion failed. "
            "Check the DWG version and LibreDWG compatibility."
        )

    if r.returncode != 0:
        log.warning(
            "dwg2dxf returned warnings: %s",
            r.stderr[-1000:]
        )

    return dxf
'''

def dwg_to_dxf(dwg: Path, out_dir: Path) -> Path:
    """Convert DWG to DXF using LibreDWG with diagnostic logging."""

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
                f"LibreDWG setup failed: {exc}"
            ) from exc

    out_dir.mkdir(parents=True, exist_ok=True)

    dxf = out_dir / (Path(dwg).stem + ".dxf")
    dxf.unlink(missing_ok=True)

    log.info("DWG_TO_DXF_STARTED | file=%s", dwg.name)

    try:
        r = subprocess.run(
            [exe, "-y", "-o", str(dxf), str(dwg)],
            capture_output=True,
            text=True,
            timeout=TIMEOUT_S,
            env=env
        )

    except subprocess.TimeoutExpired:
        log.exception("DWG_TO_DXF_TIMEOUT")
        raise IngestError(
            f"DWG conversion exceeded {TIMEOUT_S} seconds."
        )

    if not dxf.exists() or dxf.stat().st_size == 0:
        log.error(
            "DWG_TO_DXF_FAILED | return_code=%s | stderr=%s",
            r.returncode,
            r.stderr[-2000:]
        )
        raise IngestError(
            "DWG conversion failed. "
            "Try exporting the drawing as DXF from AutoCAD."
        )

    log.info(
        "DWG_TO_DXF_COMPLETE | output_size=%s | return_code=%s",
        dxf.stat().st_size,
        r.returncode
    )

    return dxf


def to_dxf(path: Path, work_dir: Path) -> tuple[Path, dict]:
    """Validate, then return a DXF path (converting if needed) plus file info."""
    info = validate(path)
    if info["ext"] == ".dxf":
        return Path(path), info
    return dwg_to_dxf(Path(path), Path(work_dir)), info
