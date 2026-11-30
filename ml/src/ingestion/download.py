"""Resumable, verified downloads with provenance records."""

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

# identity: a gzip-encoded response reports the compressed Content-Length, which breaks the byte check and Range resume.
HEADERS = {"User-Agent": "tigaman-research-pipeline", "Accept-Encoding": "identity"}


def sha256(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def download(url: str, dest: Path, retries: int = 5, timeout: int = 120) -> dict:
    """Download url to dest through dest.part, resuming with HTTP Range. Raises if the byte count is short."""
    dest = Path(dest)
    part = dest.with_name(dest.name + ".part")
    for attempt in range(1, retries + 1):
        try:
            have = part.stat().st_size if part.exists() else 0
            headers = {**HEADERS, **({"Range": f"bytes={have}-"} if have else {})}
            with requests.get(url, headers=headers, stream=True, timeout=timeout) as r:
                if r.status_code == 416:  # stale .part larger than the file: start over
                    part.unlink()
                    raise IOError("range not satisfiable; restarting")
                r.raise_for_status()
                if r.status_code == 206:
                    total, mode = int(r.headers["Content-Range"].split("/")[-1]), "ab"
                else:
                    total, mode = int(r.headers.get("Content-Length") or 0) or None, "wb"
                last_modified = r.headers.get("Last-Modified")
                with open(part, mode) as f:
                    for block in r.iter_content(1 << 20):
                        f.write(block)
            size = part.stat().st_size
            if total is not None and size != total:
                raise IOError(f"incomplete download: {size} of {total} bytes")
            part.replace(dest)
            return {
                "url": url,
                "file": dest.name,
                "bytes": size,
                "sha256": sha256(dest),
                "last_modified": last_modified,
                "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
        except (requests.RequestException, IOError):
            if attempt == retries:
                raise
            time.sleep(2**attempt)
    raise RuntimeError("unreachable")


def append_provenance(log: Path, record: dict) -> None:
    """Keep one record per file name (latest wins) in a JSON list."""
    rows = json.loads(log.read_text(encoding="utf-8")) if log.exists() else []
    rows = [r for r in rows if r.get("file") != record.get("file")] + [record]
    log.write_text(json.dumps(rows, indent=2), encoding="utf-8")
