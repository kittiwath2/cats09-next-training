"""Receiving a training Dataset package: SHA-256 first, only expected files, no overwrite, relationship recount.

Every Dataset here is synthetic (scripts.create_synthetic_dataset) and only *labelled* as an approved
training Dataset so the package rules can be exercised; no real record is involved.
"""

import hashlib
import json
from pathlib import Path
import zipfile

import pytest

from app import create_app
from importers.foxpro.verify import verify_dataset
from scripts import create_synthetic_dataset as syn
from scripts import dataset_package as pkg


RELATIONSHIPS = [
    {"child": {"table": "SYN_LOAN", "field": "SYN_MEMID"}, "parent": {"table": "SYN_MEMBER", "field": "SYN_MEMID"}},
    {"child": {"table": "SYN_PAYMNT", "field": "SYN_LOANID"}, "parent": {"table": "SYN_LOAN", "field": "SYN_LOANID"}},
]


@pytest.fixture(autouse=True)
def data_root(tmp_path, monkeypatch):
    root = tmp_path / "local_data"
    monkeypatch.setattr(syn.config, "DATA_ROOT", root)
    monkeypatch.setattr(syn.config, "DATASETS_ROOT", root / "datasets")
    return root


def _stand_in(source_root: Path, dataset_id: str = "release_demo", classification: str = pkg.APPROVED_CLASSIFICATION) -> Path:
    """A synthetic Dataset whose metadata carries the approved-training labels (stand-in only)."""
    folder, report = syn.create_synthetic_dataset(source_root, dataset_id, members=40, seed=5)
    assert report["technical_status"] == "passed"
    path = folder / "metadata.json"
    metadata = json.loads(path.read_text(encoding="utf-8"))
    metadata.update(data_classification=classification, privacy_use_limit=pkg.USE_LIMIT,
                    privacy_policy_sha256="a" * 64)
    path.write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf-8")
    return folder


def _make_package(folder: Path, target: Path, *, extra: dict | None = None, manifest_update: dict | None = None,
                  replace: dict | None = None) -> str:
    """Write a package the way the data holder's tool does; return its SHA-256."""
    dataset_id = folder.name
    metadata = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    relationships = (manifest_update or {}).get("relationships") or [
        {**rel, "expected": pkg.relationship_counts(folder.parent, dataset_id, rel["child"], rel["parent"])}
        for rel in RELATIONSHIPS]
    manifest = {
        "package_format": pkg.PACKAGE_FORMAT, "dataset_id": dataset_id, "snapshot_id": metadata["snapshot_id"],
        "data_classification": metadata["data_classification"], "privacy_use_limit": pkg.USE_LIMIT,
        "files": [{"name": n, "size": (folder / n).stat().st_size, "sha256": pkg.sha256_file(folder / n)}
                  for n in pkg.PACKAGED_FILES],
        "relationships": relationships,
    }
    manifest.update(manifest_update or {})
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in pkg.PACKAGED_FILES:
            data = (replace or {}).get(name, (folder / name).read_bytes())
            archive.writestr(f"{dataset_id}/{name}", data)
        archive.writestr(f"{dataset_id}/{pkg.MANIFEST_NAME}", json.dumps(manifest))
        for name, data in (extra or {}).items():
            archive.writestr(name, data)
    return hashlib.sha256(target.read_bytes()).hexdigest()


@pytest.fixture
def received(tmp_path, data_root):
    """(package path, announced SHA-256, datasets root of the receiving machine)."""
    folder = _stand_in(data_root / "holder")
    package = tmp_path / "release_demo.zip"
    return package, _make_package(folder, package), data_root / "datasets"


def _leftovers(root: Path) -> list[str]:
    return sorted(p.name for p in root.iterdir()) if root.exists() else []


def test_install_places_dataset_that_verifies_and_opens_in_the_app(received):
    package, digest, root = received
    summary = pkg.install_package(package, digest)
    assert summary["dataset_id"] == "release_demo" and summary["table_count"] == 3 and summary["relationship_count"] == 2
    assert _leftovers(root) == ["release_demo"]
    assert sorted(p.name for p in (root / "release_demo").iterdir()) == sorted(
        (*pkg.PACKAGED_FILES, pkg.MANIFEST_NAME, "verification.json"))      # verified before publishing
    assert verify_dataset("release_demo", root)["technical_status"] == "passed"
    results = pkg.check_relationships("release_demo")
    assert [r["status"] for r in results] == ["passed", "passed"]
    assert results[0]["actual"]["unmatched"] == 0 and results[0]["actual"]["child_keys"] > 0
    app = create_app({"TESTING": True, "DATASETS_ROOT": root})
    client = app.test_client()
    assert "release_demo" in client.get("/datasets").get_data(as_text=True)


def test_sha256_is_checked_before_anything_is_written(received):
    package, digest, root = received
    wrong = ("0" if digest[0] != "0" else "1") + digest[1:]
    with pytest.raises(pkg.PackageError, match="does not match"):
        pkg.install_package(package, wrong)
    assert _leftovers(root) == []


def test_sha256_accepts_certutil_and_powershell_spelling(received):
    package, digest, _ = received
    spaced = " ".join(digest[i:i + 2] for i in range(0, 64, 2)).upper()
    assert pkg.install_package(package, spaced)["dataset_id"] == "release_demo"
    with pytest.raises(pkg.PackageError, match="64 hexadecimal"):
        pkg.normalise_sha256("abc")


@pytest.mark.parametrize("extra", [
    {"release_demo/source.DBF": b"x"},
    {"release_demo/../escape.txt": b"x"},
    {"other_id/metadata.json": b"{}"},
])
def test_unexpected_members_are_refused_and_nothing_is_left(tmp_path, data_root, extra):
    folder = _stand_in(data_root / "holder")
    package = tmp_path / "p.zip"
    digest = _make_package(folder, package, extra=extra)
    with pytest.raises(pkg.PackageError):
        pkg.install_package(package, digest)
    assert _leftovers(data_root / "datasets") == []


def test_file_that_differs_from_manifest_is_refused(tmp_path, data_root):
    folder = _stand_in(data_root / "holder")
    package = tmp_path / "p.zip"
    digest = _make_package(folder, package, replace={"import_log.json": b"{}"})
    with pytest.raises(pkg.PackageError, match="manifest"):
        pkg.install_package(package, digest)
    assert _leftovers(data_root / "datasets") == []


@pytest.mark.parametrize("update", [
    {"data_classification": "pseudonymized_trial_not_approved"},
    {"data_classification": "synthetic"},
    {"relationships": []},
    {"package_format": "other/1"},
])
def test_trial_synthetic_or_incomplete_packages_are_refused(tmp_path, data_root, update):
    folder = _stand_in(data_root / "holder")
    package = tmp_path / "p.zip"
    digest = _make_package(folder, package, manifest_update=update)
    with pytest.raises(pkg.PackageError):
        pkg.install_package(package, digest)
    assert _leftovers(data_root / "datasets") == []


def test_existing_dataset_is_never_overwritten(received):
    package, digest, root = received
    pkg.install_package(package, digest)
    marker = root / "release_demo" / "metadata.json"
    before = marker.read_bytes()
    with pytest.raises(pkg.PackageError, match="already exists"):
        pkg.install_package(package, digest)
    assert marker.read_bytes() == before and _leftovers(root) == ["release_demo"]


def test_output_outside_local_data_is_refused(received, tmp_path):
    package, digest, _ = received
    with pytest.raises(pkg.OutputOutsideDataRoot):
        pkg.install_package(package, digest, tmp_path / "elsewhere")
    assert not (tmp_path / "elsewhere").exists()


def test_relationship_recount_fails_when_counts_differ(received):
    package, digest, root = received
    pkg.install_package(package, digest)
    path = root / "release_demo" / pkg.MANIFEST_NAME
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["relationships"][1]["expected"]["matched"] += 1
    path.write_text(json.dumps(manifest), encoding="utf-8")
    assert [r["status"] for r in pkg.check_relationships("release_demo")] == ["passed", "failed"]
    assert pkg.main(["check-relationships", "--dataset-id", "release_demo"]) == 1


def test_relationship_check_needs_an_installed_package(data_root):
    _stand_in(data_root / "datasets", "made_locally")
    with pytest.raises(pkg.PackageError, match="not installed from a package"):
        pkg.check_relationships("made_locally")


def test_cli_prints_counts_and_names_only(received, capsys):
    package, digest, _ = received
    assert pkg.main(["install", "--package", str(package), "--sha256", digest]) == 0
    assert pkg.main(["check-relationships", "--dataset-id", "release_demo"]) == 0
    out = capsys.readouterr().out
    assert "ความสัมพันธ์ผ่าน 2/2" in out and "SYN_LOAN.SYN_MEMID → SYN_MEMBER.SYN_MEMID" in out
    assert "สมาชิกสังเคราะห์" not in out and "SM0" not in out
    assert pkg.main(["install", "--package", str(package), "--sha256", "0" * 64]) == 1


# --- Review round 1: verify before publishing; malformed manifests are PackageError, never TypeError ---

def _nothing_selectable(root: Path) -> bool:
    from core.dataset_manager import DatasetManager
    return DatasetManager(root).list_ready() == [] and _leftovers(root) == []


@pytest.mark.parametrize("damage", ["append", "garbage"])
def test_package_that_fails_the_verifier_is_never_published(tmp_path, data_root, damage):
    """SHA-256 and manifest match the damaged SQLite, so only the verifier can catch it."""
    folder = _stand_in(data_root / "holder")
    sqlite_path = folder / "audit.sqlite"
    counted = [{**rel, "expected": pkg.relationship_counts(folder.parent, folder.name, rel["child"], rel["parent"])}
               for rel in RELATIONSHIPS]                 # counts recorded before the damage
    if damage == "append":
        with sqlite_path.open("ab") as stream:
            stream.write(b"\0" * 16)          # file still opens; snapshot hash no longer matches
    else:
        sqlite_path.write_bytes(b"not a sqlite database" * 64)
    package = tmp_path / "p.zip"
    digest = _make_package(folder, package, manifest_update={"relationships": counted})
    with pytest.raises(pkg.PackageError, match="technical verifier did not pass"):
        pkg.install_package(package, digest)
    assert _nothing_selectable(data_root / "datasets")
    assert pkg.main(["install", "--package", str(package), "--sha256", digest]) == 1


def test_package_whose_relationships_differ_is_never_published(tmp_path, data_root):
    folder = _stand_in(data_root / "holder")
    package = tmp_path / "p.zip"
    original = _make_package(folder, package)
    with zipfile.ZipFile(package) as archive:
        manifest = json.loads(archive.read(f"release_demo/{pkg.MANIFEST_NAME}"))
    manifest["relationships"][0]["expected"]["matched"] += 1
    digest = _make_package(folder, package, manifest_update={"relationships": manifest["relationships"]})
    assert digest != original
    with pytest.raises(pkg.PackageError, match="relationship counts differ"):
        pkg.install_package(package, digest)
    assert _nothing_selectable(data_root / "datasets")


def test_successful_install_reports_verifier_and_relationships(received):
    package, digest, root = received
    summary = pkg.install_package(package, digest)
    assert summary["technical_status"] == "passed"
    assert [r["status"] for r in summary["relationships"]] == ["passed", "passed"]
    assert json.loads((root / "release_demo" / "verification.json").read_text(encoding="utf-8"))["technical_status"] == "passed"


def _good_manifest() -> dict:
    return {
        "package_format": pkg.PACKAGE_FORMAT, "dataset_id": "release_demo", "snapshot_id": "a" * 64,
        "data_classification": pkg.APPROVED_CLASSIFICATION, "privacy_use_limit": pkg.USE_LIMIT,
        "files": [{"name": n, "size": 1, "sha256": "b" * 64} for n in pkg.PACKAGED_FILES],
        "relationships": [{**RELATIONSHIPS[0], "expected": {k: 0 for k in pkg.COUNT_KEYS}}],
    }


@pytest.mark.parametrize("field, value", [
    ("files", None), ("files", "audit.sqlite"), ("files", {"name": "audit.sqlite"}),
    ("files", [1, 2, 3]), ("files", [None, None, None]), ("files", [[], [], []]),
    ("files", [{"name": 1}, {"name": "metadata.json"}, {"name": "import_log.json"}]),
    ("files", [{"name": None}, {"name": "metadata.json"}, {"name": "import_log.json"}]),
    ("files", [{"name": "audit.sqlite"}, "metadata.json", {"name": "import_log.json"}]),
    ("files", [{"name": n, "size": "1", "sha256": "b" * 64} for n in pkg.PACKAGED_FILES]),
    ("files", [{"name": n, "size": 1, "sha256": None} for n in pkg.PACKAGED_FILES]),
    ("files", [{"name": n, "size": 1, "sha256": 5} for n in pkg.PACKAGED_FILES]),
    ("relationships", [1]), ("relationships", [{"child": "x", "parent": "y"}]),
    ("relationships", [{**RELATIONSHIPS[0], "expected": [1, 2]}]),
    ("relationships", [{**RELATIONSHIPS[0], "expected": {"child_rows": "1"}}]),
    ("relationships", "SYN_LOAN"),
    ("snapshot_id", 5), ("dataset_id", ["x"]), ("package_format", None),
])
def test_malformed_manifest_is_package_error_not_type_error(field, value):
    manifest = _good_manifest()
    pkg.validate_manifest(manifest)                           # the baseline is valid
    manifest[field] = value
    with pytest.raises(pkg.PackageError):
        pkg.validate_manifest(manifest)


@pytest.mark.parametrize("manifest_text", [b"[1, 2]", b"null", b"\xff\xfe", b"{bad json"])
def test_malformed_manifest_in_package_gives_clean_cli_refusal(tmp_path, data_root, capsys, manifest_text):
    folder = _stand_in(data_root / "holder")
    package = tmp_path / "p.zip"
    with zipfile.ZipFile(package, "w") as archive:
        for name in pkg.PACKAGED_FILES:
            archive.writestr(f"release_demo/{name}", (folder / name).read_bytes())
        archive.writestr(f"release_demo/{pkg.MANIFEST_NAME}", manifest_text)
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    assert pkg.main(["install", "--package", str(package), "--sha256", digest]) == 1
    err = capsys.readouterr().err
    assert err.startswith("ไม่ติดตั้ง: ") and "Traceback" not in err
    assert _nothing_selectable(data_root / "datasets")


def test_bad_files_entries_inside_a_real_package_are_refused_cleanly(tmp_path, data_root, capsys):
    folder = _stand_in(data_root / "holder")
    package = tmp_path / "p.zip"
    digest = _make_package(folder, package, manifest_update={"files": [1, {"name": None}, "x"]})
    assert pkg.main(["install", "--package", str(package), "--sha256", digest]) == 1
    err = capsys.readouterr().err
    assert "must list exactly" in err and "Traceback" not in err
    assert _nothing_selectable(data_root / "datasets")


def test_damaged_manifest_after_install_gives_clean_relationship_refusal(received, capsys):
    package, digest, root = received
    pkg.install_package(package, digest)
    (root / "release_demo" / pkg.MANIFEST_NAME).write_text(json.dumps({**_good_manifest(), "files": [1, 2, 3]}),
                                                           encoding="utf-8")
    assert pkg.main(["check-relationships", "--dataset-id", "release_demo"]) == 2
    assert "Traceback" not in capsys.readouterr().err
