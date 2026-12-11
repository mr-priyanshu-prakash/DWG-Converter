"""Orchestrator: file in -> DrawingData dict out, cached by file hash."""
import json, logging, tempfile
from pathlib import Path
from .convert import IngestError, to_dxf
from .extract import EXTRACT_VERSION, extract

log = logging.getLogger(__name__)
CACHE = Path(tempfile.gettempdir()) / "takeoff_cache"


def ingest(path, use_cache=True) -> dict:
    path = Path(path)
    CACHE.mkdir(exist_ok=True)
    work = CACHE / "work"
    dxf, info = to_dxf(path, work)
    cached = CACHE / f"{info['sha256']}_v{EXTRACT_VERSION}.json"
    if use_cache and cached.exists():
        log.info("cache hit %s", info["name"])
        return json.loads(cached.read_text())
    try:
        data = extract(dxf)
    except IngestError:
        raise
    except Exception as ex:                      # never show a raw traceback to the user
        log.exception("extract failed for %s", info["name"])
        raise IngestError(f"The drawing could not be read ({type(ex).__name__}). "
                          "Try exporting it again as DXF from AutoCAD.")
    data["file"] = info
    cached.write_text(json.dumps(data))
    return data