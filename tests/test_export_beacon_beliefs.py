"""Verify beacon belief exports and refuse unchecked or escaped sources."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.export_beacon_beliefs import derive


class BeaconExport(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.workflow_dir = self.root / "workflow"
        models = self.workflow_dir / "models"
        models.mkdir(parents=True)
        self.sources = {}
        for name in ("beacon", "relay"):
            data = f"{name} model".encode()
            (models / f"{name}.gnn").write_bytes(data)
            self.sources[name] = "sha256:" + hashlib.sha256(data).hexdigest()
        self.workflow = {
            "topology": {
                "participants": [
                    {
                        "id": name,
                        "ports": {
                            "belief": {
                                "axes": ["state"],
                                "labels": ["quiet", "ringing"],
                            }
                        },
                        "model": {
                            "source": f"models/{name}.gnn",
                            "sha256": self.sources[name],
                        },
                    }
                    for name in ("beacon", "relay")
                ]
            }
        }
        self.replay = {
            "id": "beacon-run",
            "integrity": "verified",
            "state": "completed",
            "workflow_sha256": "a" * 64,
            "journal_sha256": "b" * 64,
            "calls": [
                self.call(0, "beacon", [0.2, 0.8]),
                self.call(1, "relay", [0.5, 0.5]),
            ],
        }
        self.workflow_path = self.workflow_dir / "beacon-run.workflow.json"
        self.replay_path = self.root / "beacon-replay.json"
        self.write()

    def call(self, tick, participant, belief):
        return {
            "tick": tick,
            "participant": participant,
            "state": "done",
            "spec": {"model": {"source": {"sha256": self.sources[participant]}}},
            "outputs": {"belief": belief},
        }

    def write(self):
        self.workflow_path.write_text(json.dumps(self.workflow))
        self.replay_path.write_text(json.dumps(self.replay))

    def test_derive_sorts_calls_and_preserves_provenance(self):
        self.replay["calls"].reverse()
        self.write()
        result = derive(self.workflow_path, self.replay_path)
        self.assertEqual(
            result,
            {
                "schema": "gnn-belief-series/v1",
                "labels": ["quiet", "ringing"],
                "provenance": {
                    "run_id": "beacon-run",
                    "workflow_sha256": "sha256:" + "a" * 64,
                    "journal_sha256": "sha256:" + "b" * 64,
                },
                "samples": [
                    {
                        "tick": 0,
                        "source": "beacon.belief",
                        "source_sha256": self.sources["beacon"],
                        "labels": ["quiet", "ringing"],
                        "probabilities": [0.2, 0.8],
                    },
                    {
                        "tick": 1,
                        "source": "relay.belief",
                        "source_sha256": self.sources["relay"],
                        "labels": ["quiet", "ringing"],
                        "probabilities": [0.5, 0.5],
                    },
                ],
            },
        )

    def test_reject_model_path_outside_workflow_directory(self):
        outside = self.root / "outside.gnn"
        outside.write_bytes(b"outside model")
        digest = "sha256:" + hashlib.sha256(b"outside model").hexdigest()
        inside = str(self.workflow_dir / "models" / "beacon.gnn")
        for source in ("../outside.gnn", str(outside), inside):
            with self.subTest(source=source):
                model = self.workflow["topology"]["participants"][0]["model"]
                model["source"] = source
                model["sha256"] = digest
                self.write()
                with self.assertRaisesRegex(ValueError, "workflow directory"):
                    derive(self.workflow_path, self.replay_path)

    def test_reject_digest_mismatch(self):
        self.workflow["topology"]["participants"][0]["model"]["sha256"] = (
            "sha256:" + "0" * 64
        )
        self.write()
        with self.assertRaisesRegex(ValueError, "model or state axis differs"):
            derive(self.workflow_path, self.replay_path)

    def test_reject_call_model_binding_mismatch(self):
        self.replay["calls"][0]["spec"]["model"]["source"]["sha256"] = (
            "sha256:" + "0" * 64
        )
        self.write()
        with self.assertRaisesRegex(
            ValueError, "call model differs from workflow binding"
        ):
            derive(self.workflow_path, self.replay_path)

    def test_reject_unverified_or_incomplete_replay(self):
        for field, value in (("integrity", "failed"), ("state", "running")):
            with self.subTest(field=field):
                self.replay["integrity"] = "verified"
                self.replay["state"] = "completed"
                self.replay[field] = value
                self.write()
                with self.assertRaisesRegex(
                    ValueError, "verified, completed beacon replay"
                ):
                    derive(self.workflow_path, self.replay_path)
