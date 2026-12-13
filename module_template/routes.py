"""Copy with this folder; relative import continues to work after moving.

Pages are rendered with render_module_template(), which reads this module's own
templates/ folder, so many copies of this template can all keep templates/index.html.
The registry blocks this route (HTTP 409) when the selected dataset's source system
is not in the manifest's supported_sources, so run() is never called on it.
"""

from flask import Blueprint, current_app, session

from core.data_access import get_audit_context
from core.module_registry import render_module_template

from .audit_logic import run


blueprint = Blueprint("template_check", __name__)


@blueprint.get("/")
def index():
    manager = current_app.extensions["cats_dataset_manager"]
    dataset_id = session.get("dataset_id")
    dataset = manager.get(dataset_id) if dataset_id else None
    result = run(get_audit_context(manager, dataset_id)) if dataset else None
    return render_module_template("index.html", dataset=dataset, result=result)
