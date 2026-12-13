"""Manifest-driven registration of trusted local audit modules.

Besides registering each enabled module's blueprint, the registry:
- records the state of every manifest it finds (loaded / disabled / error) for the
  module status page;
- groups modules by business category for the navigation menu;
- blocks module routes centrally when the selected dataset's source system is not in
  the module's ``supported_sources`` (HTTP 409), so a module never runs on it;
- renders module pages from the module's own template folder
  (``render_module_template``), so ten teams copying the same template folder do
  not overwrite each other's pages in Flask's shared template namespace.
"""

from __future__ import annotations

import importlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from flask import Blueprint, Flask, current_app, render_template, request, session
from jinja2 import ChoiceLoader, Environment, FileSystemLoader


ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]{1,63}$")
CATEGORY_PATTERN = re.compile(r"^[a-z][a-z0-9-]{1,31}$")
ROUTE_PATTERN = re.compile(r"^/audit/[a-z0-9/-]+$")

# Business categories in the order of the Development Brief; labels follow the brief's wording.
# Any other valid category is still shown, after these, under its own ID.
CATEGORY_LABELS = {
    "member": "สมาชิก",
    "share": "หุ้น",
    "loan": "เงินให้กู้",
    "guarantee": "ค้ำประกัน",
    "procurement": "จัดหาสินค้ามาจำหน่าย",
    "collection": "รวบรวม",
    "processing": "แปรรูป",
    "saving": "เงินรับฝาก",
    "service": "บริการ",
    "sample": "ตัวอย่างทางเทคนิค",
}

LOADED = "loaded"
DISABLED = "disabled"
ERROR = "error"


@dataclass(frozen=True)
class ModuleSpec:
    id: str
    name: str
    category: str
    description: str
    version: str
    route: str
    supported_sources: tuple[str, ...]
    # Added fields have defaults so existing constructors keep working.
    blueprint_name: str = ""
    template_dir: Path | None = None

    def supports(self, source_system: str) -> bool:
        return source_system in self.supported_sources

    @property
    def category_label(self) -> str:
        return category_label(self.category)


@dataclass(frozen=True)
class ModuleStatus:
    """What the registry found for one manifest (for the status page)."""

    manifest: str                      # path relative to the modules root
    state: str                         # loaded / disabled / error
    id: str | None = None
    name: str | None = None
    category: str | None = None
    version: str | None = None
    route: str | None = None
    supported_sources: tuple[str, ...] = ()
    message: str | None = None

    @property
    def category_label(self) -> str:
        return category_label(self.category) if self.category else "-"


@dataclass
class ModuleGroup:
    category: str
    label: str
    modules: list[ModuleSpec] = field(default_factory=list)


def category_label(category: str) -> str:
    return CATEGORY_LABELS.get(category, category)


def _category_sort_key(category: str) -> tuple[int, str]:
    order = list(CATEGORY_LABELS)
    return (order.index(category), "") if category in CATEGORY_LABELS else (len(order), category)


class ModuleRegistry:
    def __init__(self, root: Path, package: str = "audit_modules"):
        self.root = Path(root)
        self.package = package
        self.modules: list[ModuleSpec] = []
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.statuses: list[ModuleStatus] = []
        self._by_blueprint: dict[str, ModuleSpec] = {}
        self._environments: dict[str, Environment] = {}

    # --- loading ---------------------------------------------------------------

    def load(self, app: Flask) -> None:
        self.modules.clear()
        self.errors.clear()
        self.warnings.clear()
        self.statuses.clear()
        self._by_blueprint.clear()
        self._environments.clear()
        seen_ids: set[str] = set()
        seen_routes: set[str] = set()
        for manifest_path in sorted(self.root.rglob("manifest.json")):
            relative = str(manifest_path.relative_to(self.root))
            raw: dict = {}
            try:
                raw = self._read(manifest_path)
                spec = self._parse(manifest_path, raw)
                if spec is None:
                    self.statuses.append(self._status(relative, DISABLED, raw, "enabled=false"))
                    continue
                if spec.id in seen_ids or spec.route in seen_routes:
                    raise ValueError(f"Duplicate module ID or route: {spec.id} / {spec.route}")
                # A manifest may refer only to its own Python package, never an arbitrary path.
                package_parts = manifest_path.parent.relative_to(self.root).parts
                if not all(part.isidentifier() for part in package_parts):
                    raise ValueError("Module folders must be valid Python identifiers")
                module = importlib.import_module(".".join((self.package, *package_parts, "routes")))
                blueprint = getattr(module, "blueprint", None)
                if not isinstance(blueprint, Blueprint):
                    raise ValueError("entrypoint routes:blueprint must be a Flask Blueprint")
                blueprint_name = spec.id.replace("-", "_")
                template_dir = manifest_path.parent / "templates"
                spec = ModuleSpec(
                    id=spec.id, name=spec.name, category=spec.category, description=spec.description,
                    version=spec.version, route=spec.route, supported_sources=spec.supported_sources,
                    blueprint_name=blueprint_name,
                    template_dir=template_dir if template_dir.is_dir() else None,
                )
                app.register_blueprint(blueprint, url_prefix=spec.route, name=blueprint_name)
                self.modules.append(spec)
                self._by_blueprint[blueprint_name] = spec
                seen_ids.add(spec.id)
                seen_routes.add(spec.route)
                self.statuses.append(self._status(relative, LOADED, raw))
            except Exception as exc:  # A broken optional module must not stop the shell.
                self.errors.append(f"{relative}: {exc}")
                self.statuses.append(self._status(relative, ERROR, raw, str(exc)))
        self._check_shared_template_names(app)
        self._install_source_guard(app)

    @staticmethod
    def _read(manifest_path: Path) -> dict:
        raw = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("Manifest must be a JSON object")
        return raw

    @staticmethod
    def _status(relative: str, state: str, raw: dict, message: str | None = None) -> ModuleStatus:
        def text(key):
            value = raw.get(key)
            return value if isinstance(value, str) else None

        sources = raw.get("supported_sources")
        return ModuleStatus(
            manifest=relative, state=state, id=text("id"), name=text("name"), category=text("category"),
            version=text("version"), route=text("route"),
            supported_sources=tuple(s for s in sources if isinstance(s, str)) if isinstance(sources, list) else (),
            message=message,
        )

    @staticmethod
    def _parse(manifest_path: Path, raw: dict | None = None) -> ModuleSpec | None:
        if raw is None:
            raw = ModuleRegistry._read(manifest_path)
        required = ("id", "name", "category", "description", "version", "route", "entrypoint", "supported_sources", "enabled")
        if any(key not in raw for key in required):
            raise ValueError("Manifest missing required fields")
        if not isinstance(raw["enabled"], bool):
            raise ValueError("enabled must be boolean")
        if not raw["enabled"]:
            return None
        for key in ("id", "name", "category", "description", "version", "route", "entrypoint"):
            if not isinstance(raw[key], str):
                raise ValueError(f"{key} must be text")
        if not ID_PATTERN.fullmatch(raw["id"]):
            raise ValueError("Invalid module ID")
        if not CATEGORY_PATTERN.fullmatch(raw["category"]):
            raise ValueError("Invalid category")
        if not ROUTE_PATTERN.fullmatch(raw["route"]) or raw["route"].endswith("/"):
            raise ValueError("Invalid route")
        if raw["entrypoint"] != "routes:blueprint":
            raise ValueError("Only routes:blueprint is supported")
        sources = raw["supported_sources"]
        if not isinstance(sources, list) or not sources or any(not isinstance(source, str) or not source for source in sources):
            raise ValueError("supported_sources must be a nonempty list of strings")
        return ModuleSpec(
            id=raw["id"], name=raw["name"], category=raw["category"],
            description=raw["description"], version=raw["version"], route=raw["route"],
            supported_sources=tuple(sources),
        )

    # --- shared template namespace --------------------------------------------

    def _check_shared_template_names(self, app: Flask) -> None:
        """Warn when two modules put the same template path into Flask's shared namespace."""
        owners: dict[str, str] = {}
        for spec in self.modules:
            blueprint = app.blueprints.get(spec.blueprint_name)
            folder = getattr(blueprint, "template_folder", None)
            if not blueprint or not folder:
                continue
            base = Path(blueprint.root_path) / folder
            if not base.is_dir():
                continue
            for path in sorted(p for p in base.rglob("*") if p.is_file()):
                name = path.relative_to(base).as_posix()
                if name in owners and owners[name] != spec.id:
                    self.warnings.append(
                        f"{spec.id}: template '{name}' ซ้ำกับโมดูล {owners[name]} ใน namespace กลาง; "
                        "render_template() จะได้หน้าของโมดูลแรก ให้ใช้ render_module_template()"
                    )
                else:
                    owners.setdefault(name, spec.id)

    def spec_for_blueprint(self, blueprint_name: str | None) -> ModuleSpec | None:
        return self._by_blueprint.get(blueprint_name or "")

    def module_environment(self, app: Flask, spec: ModuleSpec) -> Environment:
        env = self._environments.get(spec.id)
        if env is None:
            if spec.template_dir is None:
                raise RuntimeError(f"module {spec.id} has no templates folder")
            # Module folder first, then the shared app templates (base.html, components).
            env = app.jinja_env.overlay(
                loader=ChoiceLoader([FileSystemLoader(str(spec.template_dir)), app.jinja_env.loader])
            )
            self._environments[spec.id] = env
        return env

    # --- dataset/source guard -------------------------------------------------

    def _install_source_guard(self, app: Flask) -> None:
        if app.extensions.get("cats_module_source_guard"):
            return
        app.extensions["cats_module_source_guard"] = True

        @app.before_request
        def _block_unsupported_dataset():
            registry = current_app.extensions.get("cats_module_registry")
            spec = registry.spec_for_blueprint(request.blueprint) if registry else None
            if spec is None:
                return None
            manager = current_app.extensions.get("cats_dataset_manager")
            dataset_id = session.get("dataset_id")
            dataset = manager.get(dataset_id) if manager and dataset_id else None
            if dataset is not None and not spec.supports(dataset.source_system):
                return render_template("module_unavailable.html", module=spec, dataset=dataset), 409
            return None

    # --- navigation -----------------------------------------------------------

    def grouped(self) -> list[ModuleGroup]:
        groups: dict[str, ModuleGroup] = {}
        for spec in self.modules:
            groups.setdefault(spec.category, ModuleGroup(spec.category, category_label(spec.category))).modules.append(spec)
        for group in groups.values():
            group.modules.sort(key=lambda s: (s.name, s.id))
        return [groups[key] for key in sorted(groups, key=_category_sort_key)]


def render_module_template(template_name: str, **context):
    """Render a template from the calling module's own ``templates/`` folder.

    Use this instead of ``render_template`` in module routes: every copy of the
    module template can keep ``templates/index.html`` without colliding. The
    manifest's ``ModuleSpec`` is available in the template as ``module``.
    """
    registry: ModuleRegistry = current_app.extensions["cats_module_registry"]
    spec = registry.spec_for_blueprint(request.blueprint)
    if spec is None:
        raise RuntimeError("render_module_template() must be called from a registered module route")
    template = registry.module_environment(current_app, spec).get_template(template_name)
    context.setdefault("module", spec)
    current_app.update_template_context(context)
    return template.render(context)
