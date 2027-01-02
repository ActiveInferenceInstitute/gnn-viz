"""Pin retained fixture provenance and keep schemas aligned with the parsers."""

import hashlib
import json
import re
import tomllib
import unittest
from copy import deepcopy
from importlib.resources import files
from pathlib import Path

from gnn_viz import __version__
from gnn_viz.beliefs import belief_table, trajectory_tables

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ("belief-series.schema.json", "coordinated-belief-series.schema.json")
NATIVE_DIGEST = "f59a329c098e72d626d3b95408b77fc4e0abd2ee89ce668349ebbb23e0ea9e8d"
HISTORICAL_CORE = "574a43ed25670d52e1e6c0a8418ab25cb2f47041"
CURRENT_CORE = "fe5f9cc0d717e71e3855e0029843da4cc98ef3d4"


def schema_valid(instance, schema, root=None):
    """Validate the local JSON-Schema subset used by the two packaged schemas."""
    if root is None:
        root = schema
    if "$ref" in schema:
        target = root
        for part in schema["$ref"].removeprefix("#/").split("/"):
            target = target[part]
        return schema_valid(instance, target, root)
    if "const" in schema and instance != schema["const"]:
        return False
    kind = schema.get("type")
    checks = {
        "object": lambda value: isinstance(value, dict),
        "array": lambda value: isinstance(value, list),
        "string": lambda value: isinstance(value, str),
        "integer": lambda value: type(value) is int,
        "number": lambda value: type(value) in (int, float),
        "boolean": lambda value: type(value) is bool,
    }
    if kind is not None and not checks[kind](instance):
        return False
    if isinstance(instance, dict):
        if any(key not in instance for key in schema.get("required", ())):
            return False
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            if any(key not in properties for key in instance):
                return False
        for key, value in instance.items():
            if key in properties and not schema_valid(value, properties[key], root):
                return False
    if isinstance(instance, list):
        if len(instance) < schema.get("minItems", 0):
            return False
        if schema.get("uniqueItems"):
            seen = set()
            for item in instance:
                key = json.dumps(item, sort_keys=True, separators=(",", ":"))
                if key in seen:
                    return False
                seen.add(key)
        if "items" in schema:
            if not all(schema_valid(item, schema["items"], root) for item in instance):
                return False
    if isinstance(instance, str):
        if len(instance) < schema.get("minLength", 0):
            return False
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            return False
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            return False
    if type(instance) in (int, float):
        if "minimum" in schema and instance < schema["minimum"]:
            return False
        if "maximum" in schema and instance > schema["maximum"]:
            return False
    return True


def load_schema(name):
    return json.loads((ROOT / "src/gnn_viz/schemas" / name).read_bytes())


class ProjectMetadata(unittest.TestCase):
    def test_native_fixture_digest_is_pinned(self):
        fixture = ROOT / "examples/native-pymdp.json"
        digest = hashlib.sha256(fixture.read_bytes()).hexdigest()
        self.assertEqual(digest, NATIVE_DIGEST)
        self.assertIn(digest, (ROOT / "examples/README.md").read_text())

    def test_upstream_provenance_mapping_matches_fixture(self):
        doc = json.loads(
            (ROOT / "examples/native-controlled-action-1.json").read_bytes()
        )
        self.assertEqual(doc["core_revision"], HISTORICAL_CORE)
        guide = (ROOT / ".github/GNN.md").read_text()
        self.assertIn(HISTORICAL_CORE, guide)
        self.assertIn(CURRENT_CORE, guide)
        self.assertIn(f"tree/{CURRENT_CORE}", guide)
        self.assertIn("(../examples/native-controlled-action-1.json)", guide)
        self.assertTrue((ROOT / "examples/native-controlled-action-1.json").is_file())

    def test_release_version_is_consistent_across_metadata(self):
        pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text())
        lock = tomllib.loads((ROOT / "uv.lock").read_text())
        lock_versions = [
            package["version"]
            for package in lock["package"]
            if package.get("name") == "gnn-viz"
        ]
        self.assertEqual(len(lock_versions), 1)
        citation = (ROOT / "CITATION.cff").read_text()
        citation_version = next(
            line.split(":", 1)[1].strip().strip("\"'")
            for line in citation.splitlines()
            if line.startswith("version:")
        )
        calendar = json.loads((ROOT / ".github/calendar-release.json").read_text())
        calendar_version = ".".join(
            str(int(p)) for p in calendar["tag"].removeprefix("v").split(".")
        )
        versions = {
            "pyproject": pyproject["project"]["version"],
            "module": __version__,
            "citation": citation_version,
            "calendar": calendar_version,
            "uv_lock": lock_versions[0],
        }
        self.assertEqual(set(versions.values()), {"2027.1.1"}, versions)

    def test_root_readme_links_the_preprint(self):
        readme = (ROOT / "README.md").read_text()
        self.assertIn(
            "**Preprint** · [DOI 10.5281/zenodo.25662399](https://doi.org/10.5281/zenodo.25662399) · [Methods manuscript](docs/manuscript/README.md)",
            readme,
        )


class SchemaParity(unittest.TestCase):
    def test_schemas_are_packaged_resources(self):
        root = files("gnn_viz").joinpath("schemas")
        for name in SCHEMAS:
            with self.subTest(schema=name):
                self.assertTrue((ROOT / "src/gnn_viz/schemas" / name).is_file())
                data = json.loads((root / name).read_bytes())
                self.assertEqual(
                    data["$schema"], "https://json-schema.org/draft/2020-12/schema"
                )

    def test_retained_fixtures_validate_and_parse(self):
        v1 = json.loads((ROOT / "examples/beacon-beliefs.json").read_bytes())
        v1_schema = load_schema(SCHEMAS[0])
        self.assertTrue(schema_valid(v1, v1_schema))
        belief_table(v1)
        v2 = json.loads((ROOT / "examples/beacon-selected-beliefs.json").read_bytes())
        v2_schema = load_schema(SCHEMAS[1])
        self.assertTrue(schema_valid(v2, v2_schema))
        trajectory_tables(v2)

    def test_schema_and_parser_agree_on_rejected_series(self):
        v1 = json.loads((ROOT / "examples/beacon-beliefs.json").read_bytes())
        v1_schema = load_schema(SCHEMAS[0])
        v1_cases = (
            ("missing labels", lambda doc: doc.pop("labels")),
            ("wrong schema", lambda doc: doc.__setitem__("schema", "other")),
            ("missing samples", lambda doc: doc.pop("samples")),
            ("empty samples", lambda doc: doc.__setitem__("samples", [])),
            (
                "invalid source",
                lambda doc: doc["samples"][0].__setitem__("source", "beacon"),
            ),
            (
                "negative tick",
                lambda doc: doc["samples"][0].__setitem__("tick", -1),
            ),
            (
                "duplicate labels",
                lambda doc: doc["samples"][0].__setitem__(
                    "labels", ["quiet", "quiet"]
                ),
            ),
            (
                "probability range",
                lambda doc: doc["samples"][0].__setitem__(
                    "probabilities", [1.2, -0.2]
                ),
            ),
            (
                "invalid digest",
                lambda doc: doc["samples"][0].__setitem__(
                    "source_sha256", "sha256:xyz"
                ),
            ),
            (
                "empty run id",
                lambda doc: doc["provenance"].__setitem__("run_id", ""),
            ),
        )
        for label, mutate in v1_cases:
            doc = deepcopy(v1)
            mutate(doc)
            with (
                self.subTest(schema="v1", case=label),
                self.assertRaises(ValueError),
            ):
                self.assertFalse(schema_valid(doc, v1_schema))
                belief_table(doc)

        v2 = json.loads((ROOT / "examples/beacon-selected-beliefs.json").read_bytes())
        v2_schema = load_schema(SCHEMAS[1])
        v2_cases = (
            ("missing ports", lambda doc: doc.pop("ports")),
            ("extra field", lambda doc: doc.__setitem__("extra", True)),
            ("empty samples", lambda doc: doc.__setitem__("samples", [])),
            (
                "extra sample field",
                lambda doc: doc["samples"][0].__setitem__("payload", "raw"),
            ),
            (
                "missing provenance field",
                lambda doc: doc["provenance"].pop("run_id"),
            ),
            (
                "invalid endpoint",
                lambda doc: doc["samples"][0].__setitem__("source", "bad"),
            ),
            (
                "negative observation",
                lambda doc: doc["samples"][0].__setitem__("observation", -1),
            ),
            (
                "boolean observation",
                lambda doc: doc["samples"][0].__setitem__("observation", False),
            ),
            (
                "string action",
                lambda doc: doc["samples"][0].__setitem__("action", "0"),
            ),
            (
                "duplicate labels",
                lambda doc: doc["samples"][0].__setitem__(
                    "labels", ["quiet", "quiet"]
                ),
            ),
            (
                "probability range",
                lambda doc: doc["samples"][0].__setitem__(
                    "probabilities", [0.5, 1.5]
                ),
            ),
            (
                "negative tick",
                lambda doc: doc["samples"][0].__setitem__("tick", -1),
            ),
            (
                "invalid digest",
                lambda doc: doc["samples"][0].__setitem__(
                    "source_sha256", "sha256:xyz"
                ),
            ),
            (
                "duplicate ports",
                lambda doc: doc.__setitem__("ports", ["beacon.belief"] * 2),
            ),
        )
        for label, mutate in v2_cases:
            doc = deepcopy(v2)
            mutate(doc)
            with (
                self.subTest(schema="v2", case=label),
                self.assertRaises(ValueError),
            ):
                self.assertFalse(schema_valid(doc, v2_schema))
                trajectory_tables(doc)
