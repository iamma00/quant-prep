"""Validate the generated Quant Systems Curriculum.

Checks structure, source/generated consistency, topic coverage in the printable
pages, project links and LF-only output. Exits non-zero on any error.

    python tools/verify_curriculum.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for extra in (ROOT / "tools", ROOT / "curriculum"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

import build_curriculum as builder  # noqa: E402

CURRICULUM = ROOT / "curriculum"
ERRORS: list[str] = []
WARNINGS: list[str] = []


def error(message: str) -> None:
    ERRORS.append(message)


def warn(message: str) -> None:
    WARNINGS.append(message)


def read_lf(path: Path) -> str:
    raw = path.read_bytes()
    if b"\r" in raw:
        error(f"{path.relative_to(ROOT)} contains CR characters; regenerate with tools/build_curriculum.py")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        error(f"{path.relative_to(ROOT)} is not valid UTF-8: {exc}")
        return ""


def check_generated(data: dict) -> None:
    manifest = CURRICULUM / "curriculum.json"
    if not manifest.exists():
        error("missing curriculum/curriculum.json; run python tools/build_curriculum.py")
        return
    on_disk = json.loads(read_lf(manifest) or "{}")
    if on_disk != data:
        error("curriculum.json is stale; run python tools/build_curriculum.py")
    if "E:\\" in json.dumps(on_disk, ensure_ascii=False) or "/home/" in json.dumps(on_disk, ensure_ascii=False):
        error("curriculum.json contains an absolute path")

    readme = read_lf(CURRICULUM / "README.md")
    if "Quant Systems Curriculum" not in readme:
        error("curriculum/README.md is missing the title")
    if "## Validation gate" not in readme:
        error("curriculum/README.md does not describe the validation gate")
    if "## Twenty highest-value additions" not in readme:
        error("curriculum/README.md does not list the twenty highest-value additions")

    for module in data["modules"]:
        if module["href"] != f"#/curriculum/{module['id']}":
            error(f"{module['id']}: bad app href {module['href']!r}")
        if f"modules/{module['slug']}.md" not in readme:
            error(f"README does not link module page {module['slug']}.md")
        if module["project"] not in {project["id"] for project in data["projects"]}:
            error(f"{module['id']}: missing project {module['project']}")


def check_modules(data: dict) -> None:
    for module in data["modules"]:
        path = CURRICULUM / "modules" / f"{module['slug']}.md"
        if not path.exists():
            error(f"missing module page {path.relative_to(ROOT)}")
            continue
        text = read_lf(path)
        for group in module["topics"]:
            for topic in group["items"]:
                if topic not in text:
                    error(f"{path.name}: topic not rendered: {topic!r}")
        for invariant in module["invariants"]:
            if invariant not in text:
                error(f"{path.name}: invariant not rendered: {invariant[:60]!r}")

    gate = data["gate"]
    gate_path = CURRICULUM / "modules" / f"{gate['slug']}.md"
    if not gate_path.exists():
        error(f"missing validation gate page {gate_path.relative_to(ROOT)}")
    else:
        text = read_lf(gate_path)
        for group in gate["topics"]:
            for topic in group["items"]:
                if topic not in text:
                    error(f"{gate_path.name}: gate topic not rendered: {topic!r}")

    coverage = read_lf(CURRICULUM / "COVERAGE.md")
    for module in data["modules"]:
        if module["title"] not in coverage:
            error(f"COVERAGE.md does not mention {module['id']}")


def check_projects(data: dict) -> None:
    for project in data["projects"]:
        directory = ROOT / project["path"]
        if not directory.exists():
            error(f"{project['id']}: missing project directory {project['path']}")
            continue
        readme = directory / "README.md"
        if not readme.exists():
            error(f"{project['id']}: missing {readme.relative_to(ROOT)}")
            continue
        text = read_lf(readme)
        if project["title"].split()[0].lower() not in text.lower():
            warn(f"{project['id']}: README may not describe the project")
        if project["status"] in {"implemented", "started"} and not (directory / "RUNBOOK.md").exists():
            error(f"{project['id']}: implemented project has no RUNBOOK.md")

    for module in data["modules"]:
        deep_dive = module.get("deep_dive")
        if deep_dive and not (ROOT / deep_dive).exists():
            error(f"{module['id']}: missing deep dive {deep_dive}")


def check_counts(data: dict) -> None:
    counts = data["counts"]
    topics = sum(module["topic_count"] for module in data["modules"]) + data["gate"]["topic_count"]
    invariants = sum(module["invariant_count"] for module in data["modules"]) + data["gate"]["invariant_count"]
    if counts["topics"] != topics:
        error(f"topic count is {counts['topics']}, expected {topics}")
    if counts["invariants"] != invariants:
        error(f"invariant count is {counts['invariants']}, expected {invariants}")
    if counts["modules"] != 17:
        error(f"expected 17 modules, found {counts['modules']}")
    if counts["projects"] != len(data["projects"]):
        error("project count mismatch")
    if len(data["highest_value"]) != 20:
        error("expected 20 highest-value additions")
    if len(data["priorities"]) != 7:
        error("expected 7 implementation priorities")


def main() -> int:
    data = builder.build_bundle()
    check_generated(data)
    check_modules(data)
    check_projects(data)
    check_counts(data)

    for message in WARNINGS:
        print(f"WARN  {message}")
    for message in ERRORS:
        print(f"ERROR {message}")
    if ERRORS:
        print(f"\n{len(ERRORS)} error(s), {len(WARNINGS)} warning(s)")
        return 1
    print(
        "OK: curriculum passes "
        f"({data['counts']['modules']} modules, {data['counts']['topics']} topics, "
        f"{data['counts']['invariants']} invariants, {data['counts']['projects']} projects, "
        f"{len(WARNINGS)} warning(s))"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
