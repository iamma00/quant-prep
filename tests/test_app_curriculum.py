"""Regression tests for the curriculum bundle and its app wiring.

These tests do not re-run the generators. They verify the generated artefacts
that ship in the repository: the curriculum JSON, the embedded seed, the
project documents and the settings/view contract shared by JS and Rust.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from _paths import ROOT

SEED = ROOT / "src-tauri" / "resources" / "seed.json"
CURRICULUM = ROOT / "curriculum" / "curriculum.json"
PROJECTS = ROOT / "curriculum" / "projects"
APP_JS = ROOT / "ui" / "js" / "app.js"
APP_CSS = ROOT / "ui" / "css" / "app.css"
SETTINGS_RS = ROOT / "src-tauri" / "src" / "settings.rs"

RUNBOOK_SECTIONS = (
    "setup",
    "test",
    "benchmark",
    "profile",
    "clean",
    "reproduce",
    "analyze",
    "present",
    "post-mortem",
)

# Each highest-value addition must be explicit somewhere in the curriculum.
# Terms are matched case-insensitively against topics, invariants and prose.
ADDITION_TERMS = {
    1: ("multiple testing", "false discovery"),
    2: ("purged", "embargo"),
    3: ("yield-curve", "bootstrapping curves"),
    4: ("basis",),
    5: ("credit", "counterparty"),
    6: ("protocol",),
    7: ("price-time", "matching-engine", "order lifecycle"),
    8: ("capacity", "transaction-cost"),
    9: ("numerical", "monte carlo"),
    10: ("causal",),
    11: ("failure log", "post-mortem"),
    12: ("alternative-data governance",),
    13: ("clock", "replay", "packet-loss"),
    14: ("p&l attribution",),
    15: ("pre-mortem", "post-mortem"),
    16: ("interview",),
    17: ("regulat", "compliance"),
    18: ("failover",),
    19: ("benchmark",),
    20: ("reproduc", "lineage"),
}


def slugify(value: str) -> str:
    """Mirror the app's Markdown heading ids."""
    slug = str(value).lower().replace("&", " and ")
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")[:80]
    return slug or "section"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def quoted_list(source: str, pattern: str) -> list[str]:
    match = re.search(pattern, source, flags=re.S)
    if not match:
        raise AssertionError(f"could not find list matching {pattern!r}")
    return re.findall(r'"([^"]+)"', match.group(1))


class CurriculumBundleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_seed = SEED.read_bytes()
        cls.seed = json.loads(cls.raw_seed)
        cls.curriculum = cls.seed["curriculum"]
        cls.modules = cls.curriculum["modules"]
        cls.projects = cls.curriculum["projects"]
        cls.gate = cls.curriculum["gate"]
        cls.deep_dives = cls.curriculum["deep_dives"]
        cls.module_ids = {module["id"] for module in cls.modules}
        cls.project_ids = {project["id"] for project in cls.projects}
        cls.dive_slugs = {dive["slug"] for dive in cls.deep_dives}

    def test_seed_is_lf_only(self) -> None:
        self.assertNotIn(b"\r", self.raw_seed, "published seed must contain no CR bytes")

    def test_counts_match_the_bundle(self) -> None:
        topics = sum(
            len(group.get("items", []))
            for module in self.modules
            for group in module.get("topics", [])
        ) + sum(len(group.get("items", [])) for group in self.gate.get("topics", []))
        invariants = sum(len(module.get("invariants", [])) for module in self.modules) + len(
            self.gate.get("invariants", [])
        )
        counts = self.curriculum["counts"]
        self.assertEqual(counts["modules"], len(self.modules))
        self.assertEqual(counts["topics"], topics)
        self.assertEqual(counts["invariants"], invariants)
        self.assertEqual(counts["projects"], len(self.projects))
        self.assertEqual(self.seed["stats"]["modules"], len(self.modules))
        self.assertEqual(self.seed["stats"]["topics"], topics)
        self.assertEqual(self.seed["stats"]["projects"], len(self.projects))
        self.assertGreaterEqual(topics, 850)
        self.assertGreaterEqual(invariants, 90)

    def test_modules_are_complete_and_ordered(self) -> None:
        self.assertEqual(len(self.modules), 18)
        self.assertEqual(sorted(module["number"] for module in self.modules), list(range(1, 19)))
        self.assertEqual(len(self.module_ids), 18)
        for module in self.modules:
            with self.subTest(module=module["id"]):
                self.assertTrue(module["title"].strip())
                self.assertTrue(module["why"].strip())
                self.assertTrue(module["build"].strip())
                self.assertTrue(module["finance"].strip())
                self.assertEqual(module["href"], f"#/curriculum/{module['id']}")
                self.assertEqual(module["topic_count"], sum(len(group["items"]) for group in module["topics"]))
                self.assertEqual(module["invariant_count"], len(module["invariants"]))
                self.assertGreaterEqual(len(module["topics"]), 2)
                self.assertGreaterEqual(len(module["invariants"]), 3)
                if module.get("project"):
                    self.assertIn(module["project"], self.project_ids)
                for prerequisite in module.get("prerequisites", []):
                    self.assertIn(prerequisite, self.module_ids | {"gate-validation"})

    def test_projects_have_embedded_docs_and_full_runbooks(self) -> None:
        self.assertEqual(len(self.projects), 11)
        for project in self.projects:
            with self.subTest(project=project["id"]):
                self.assertIn(project["status"], {"implemented", "planned"})
                self.assertTrue(project["has_readme"])
                self.assertTrue(project["has_runbook"])
                directory = ROOT / project["path"]
                self.assertTrue(directory.is_dir(), f"missing project directory {directory}")
                readme = (directory / "README.md").read_text(encoding="utf-8")
                runbook = (directory / "RUNBOOK.md").read_text(encoding="utf-8")
                self.assertEqual(project["readme"], readme)
                self.assertEqual(project["runbook"], runbook)
                self.assertGreaterEqual(len(readme), 200)
                self.assertGreaterEqual(len(runbook), 200)
                lowered = runbook.lower()
                for section in RUNBOOK_SECTIONS:
                    self.assertIn(section, lowered, f"{project['id']} runbook lacks {section!r}")
                for module_id in project.get("modules", []):
                    self.assertIn(module_id, self.module_ids | {self.gate["id"]})

    def test_implemented_and_planned_split_is_explicit(self) -> None:
        status = {project["id"]: project["status"] for project in self.projects}
        for project_id in ("P01", "P02", "P03", "P04", "P05", "P11"):
            self.assertEqual(status[project_id], "implemented")
        for project_id in ("P06", "P07", "P08", "P09", "P10"):
            self.assertEqual(status[project_id], "planned")

    def test_deep_dives_are_embedded(self) -> None:
        self.assertGreaterEqual(len(self.deep_dives), 2)
        for dive in self.deep_dives:
            with self.subTest(dive=dive["slug"]):
                path = ROOT / dive["path"]
                self.assertTrue(path.is_file())
                self.assertEqual(dive["markdown"], path.read_text(encoding="utf-8"))
                self.assertTrue(dive["title"].strip())
                self.assertIn("\n## ", dive["markdown"])
                self.assertGreaterEqual(len(dive["markdown"]), 500)

    def test_curriculum_search_entries_resolve(self) -> None:
        blocks = [block for block in self.seed.get("search", []) if block.get("kind")]
        self.assertGreaterEqual(len(blocks), 80)
        kinds = {block["kind"] for block in blocks}
        self.assertEqual(
            kinds,
            {
                "module",
                "module-group",
                "project",
                "project-doc",
                "gate",
                "deep-dive",
                "deep-dive-section",
            },
        )

        group_anchors = {
            module["id"]: {slugify(group["group"]) for group in module["topics"]}
            for module in self.modules
        }
        dive_anchors = {
            dive["slug"]: {
                slugify(line[3:].strip())
                for line in dive["markdown"].splitlines()
                if line.startswith("## ")
            }
            for dive in self.deep_dives
        }

        seen_modules: set[str] = set()
        seen_projects: set[str] = set()
        seen_dives: set[str] = set()
        for block in blocks:
            with self.subTest(kind=block["kind"], id=block.get("id")):
                href = block["href"]
                self.assertTrue(href.startswith("#/"), href)
                kind = block["kind"]
                if kind == "module":
                    self.assertIn(block["id"], self.module_ids)
                    self.assertEqual(href, f"#/curriculum/{block['id']}")
                    seen_modules.add(block["id"])
                elif kind == "module-group":
                    self.assertIn(block["id"], self.module_ids)
                    prefix = f"#/curriculum/{block['id']}#"
                    self.assertTrue(href.startswith(prefix), href)
                    self.assertIn(href[len(prefix):], group_anchors[block["id"]])
                    seen_modules.add(block["id"])
                elif kind == "gate":
                    self.assertEqual(href, "#/curriculum/gate")
                elif kind == "project":
                    self.assertIn(block["id"], self.project_ids)
                    self.assertEqual(href, f"#/curriculum/project/{block['id']}")
                    seen_projects.add(block["id"])
                elif kind == "project-doc":
                    self.assertIn(block["id"], self.project_ids)
                    self.assertIn(href, {
                        f"#/curriculum/project/{block['id']}?doc=readme",
                        f"#/curriculum/project/{block['id']}?doc=runbook",
                    })
                    seen_projects.add(block["id"])
                elif kind == "deep-dive":
                    self.assertIn(block["id"], self.dive_slugs)
                    self.assertEqual(href, f"#/curriculum/deep-dive/{block['id']}")
                    seen_dives.add(block["id"])
                elif kind == "deep-dive-section":
                    self.assertIn(block["id"], self.dive_slugs)
                    prefix = f"#/curriculum/deep-dive/{block['id']}#"
                    self.assertTrue(href.startswith(prefix), href)
                    self.assertIn(href[len(prefix):], dive_anchors[block["id"]])
                    seen_dives.add(block["id"])

        self.assertEqual(seen_modules, self.module_ids)
        self.assertEqual(seen_projects, self.project_ids)
        self.assertEqual(seen_dives, self.dive_slugs)

    def test_highest_value_additions_are_explicit(self) -> None:
        haystack = " ".join(
            [
                module.get("why", "")
                + " "
                + module.get("build", "")
                + " "
                + module.get("finance", "")
                + " "
                + " ".join(
                    group["group"] + " " + " ".join(group["items"])
                    for group in module.get("topics", [])
                )
                + " "
                + " ".join(module.get("invariants", []))
                for module in self.modules
            ]
            + [
                " ".join(
                    group["group"] + " " + " ".join(group["items"])
                    for group in self.gate.get("topics", [])
                ),
                " ".join(self.gate.get("invariants", [])),
            ]
        ).lower()
        additions = {item["rank"]: item["topic"] for item in self.curriculum["highest_value"]}
        self.assertEqual(set(additions), set(range(1, 21)))
        for rank, terms in ADDITION_TERMS.items():
            with self.subTest(rank=rank, topic=additions[rank]):
                for term in terms:
                    self.assertIn(term, haystack, f"addition {rank} lacks {term!r}")

    def test_js_and_rust_share_the_view_contract(self) -> None:
        js = APP_JS.read_text(encoding="utf-8")
        rs = SETTINGS_RS.read_text(encoding="utf-8")
        css = APP_CSS.read_text(encoding="utf-8")

        js_views = quoted_list(js, r"const VIEWS = \[(.*?)\];")
        rs_views = quoted_list(rs, r"pub const VIEWS: \[&str; \d+\] = \[(.*?)\];")
        self.assertEqual(js_views, rs_views)
        self.assertIn("curriculum", js_views)
        self.assertIn("home", js_views)

        self.assertIn("schema_version: 2", js)
        self.assertIn("schema_version: 2", rs)
        self.assertIn("function migrateSettings", js)
        self.assertIn("STORE.curriculum", js)
        self.assertIn("viewCurriculum", js)
        self.assertIn("toggle-curriculum", js)
        self.assertIn("curriculum_goal", js)
        self.assertIn("curriculum_hide_completed", js)
        self.assertIn("CURRICULUM_GOALS", rs)
        self.assertIn(".curriculum-grid", css)
        self.assertIn(".module-card", css)

    def test_diagnostics_expose_curriculum_and_search(self) -> None:
        js = APP_JS.read_text(encoding="utf-8")
        self.assertIn("projects_with_docs", js)
        self.assertIn("curriculum_blocks", js)
        self.assertIn("deep_dives", js)
        self.assertIn("indexed", js)


if __name__ == "__main__":
    unittest.main()
