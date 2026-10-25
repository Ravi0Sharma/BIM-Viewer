"""Strict parsing must not accept a valid prefix of a corrupted IFC."""
import hashlib

import ifcopenshell
import pytest

from workspace.models.parser import open_ifc


def test_source_identity_and_original_bytes_are_preserved(tmp_path):
    path = tmp_path / "source.ifc"
    model = ifcopenshell.file(schema="IFC4")
    point = model.createIfcCartesianPoint((1.0, 2.0, 3.0))
    model.write(str(path))
    original = path.read_bytes()

    parsed, provenance = open_ifc(path)

    assert parsed.by_id(point.id()).Coordinates == (1.0, 2.0, 3.0)
    assert provenance == {
        "sourceSha256": hashlib.sha256(original).hexdigest(),
        "parsedSha256": hashlib.sha256(original).hexdigest(),
        "parser": f"ifcopenshell-{ifcopenshell.__version__}", "repairs": [],
    }
    assert path.read_bytes() == original


def test_nul_corruption_is_explicit_and_never_silently_removed(tmp_path):
    path = tmp_path / "source.ifc"
    model = ifcopenshell.file(schema="IFC4")
    model.createIfcCartesianPoint((1.0, 2.0, 3.0))
    model.createIfcCartesianPoint((4.0, 5.0, 6.0))
    original = model.to_string().encode().replace(b"4.,5.,6.", b"4.,5.\0\0\0")
    assert original.count(b"\0") == 3
    path.write_bytes(original)

    with pytest.raises(ValueError, match=r"3 NUL-byte, första byteoffset \d+"):
        open_ifc(path)

    assert path.read_bytes() == original


def test_unknown_invalid_source_still_fails(tmp_path):
    path = tmp_path / "unknown.ifc"
    path.write_text("This is not an IFC file.")
    with pytest.raises(ifcopenshell.Error):
        open_ifc(path)


def test_missing_source_still_fails(tmp_path):
    with pytest.raises(FileNotFoundError):
        open_ifc(tmp_path / "missing.ifc")
