"""Replace with normal, exception, boundary and insufficient-data cases."""

from types import SimpleNamespace

import json
from pathlib import Path

from ..audit_logic import run


def test_unconfigured_template_discloses_insufficient_data():
    context = SimpleNamespace(dataset=SimpleNamespace(dataset_id="synthetic", snapshot_id="test"))
    assert run(context).status == "insufficient_data"


def test_result_identity_comes_from_this_folders_manifest():
    manifest = json.loads((Path(__file__).resolve().parent.parent / "manifest.json").read_text(encoding="utf-8"))
    context = SimpleNamespace(dataset=SimpleNamespace(dataset_id="synthetic", snapshot_id="test"))
    result = run(context)
    assert (result.module_id, result.module_version) == (manifest["id"], manifest["version"])
