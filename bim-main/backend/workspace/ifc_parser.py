"""Strict IFC parsing with source identity; never publish partial parser results."""
from __future__ import annotations

import hashlib
from pathlib import Path


def open_ifc(source_path: str | Path):
    """Return (model, provenance), or fail without changing source bytes."""
    import ifcopenshell

    source = Path(source_path)
    with source.open("rb") as stream:
        source_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    provenance = {"sourceSha256": source_hash, "parsedSha256": source_hash,
                  "parser": f"ifcopenshell-{ifcopenshell.__version__}", "repairs": []}
    try:
        model = ifcopenshell.open(str(source))
    except Exception as exc:
        # NUL is invalid in STEP text. Removing it could erase unknown geometry.
        # Report corruption rather than accepting from_string's partial model.
        first_offset = None
        null_count = 0
        offset = 0
        with source.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                if b"\0" in block:
                    if first_offset is None:
                        first_offset = offset + block.index(b"\0")
                    null_count += block.count(b"\0")
                offset += len(block)
        if null_count:
            raise ValueError(
                f"IFC-filen är skadad: {null_count} NUL-byte, första byteoffset {first_offset}. "
                "Saknat innehåll kan inte gissas; använd ett verifierat oförstört original."
            ) from exc
        raise
    return model, provenance
