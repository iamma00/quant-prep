"""Build the Quant Systems Curriculum from ``curriculum/curriculum_data.py``.

Generated artefacts:

* ``curriculum/curriculum.json``  - the structured bundle embedded in the app
* ``curriculum/README.md``        - the printable curriculum and roadmap
* ``curriculum/COVERAGE.md``      - module/topic/invariant/project coverage
* ``curriculum/modules/*.md``     - one page per module plus the validation gate

The build is deterministic: no timestamps or absolute paths are written, so the
same source produces byte-identical output and the published content hash stays
stable. All files are written LF-only.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "curriculum") not in sys.path:
    sys.path.insert(0, str(ROOT / "curriculum"))

import curriculum_data as cd  # noqa: E402  (path is prepared above)

CURRICULUM = ROOT / "curriculum"
MODULE_DIR = CURRICULUM / "modules"

STAGE_ORDER = {stage["id"]: stage["order"] for stage in cd.STAGES}


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text.rstrip() + "\n")


def slug(value: str) -> str:
    value = value.lower().replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "-", value).strip("-")


def project_map() -> dict[str, dict[str, Any]]:
    return {project["id"]: project for project in cd.PROJECTS}


def stage_map() -> dict[str, dict[str, Any]]:
    return {stage["id"]: stage for stage in cd.STAGES}


def resolve_module_id(value: str, modules: dict[str, dict[str, Any]]) -> str:
    """Resolve a full or abbreviated module id ("m01") to the canonical id."""
    if value == cd.GATE["id"] or value in modules:
        return value
    match = next(
        (module["id"] for module in modules.values() if module["id"].startswith(value + "-")),
        None,
    )
    return match or value


def prerequisite_titles(module: dict[str, Any], modules: dict[str, dict[str, Any]]) -> list[str]:
    titles = []
    for prereq in module.get("prerequisites", []):
        if prereq == cd.GATE["id"]:
            titles.append(cd.GATE["title"])
        else:
            match = next((item for item in modules.values() if item["id"] == prereq), None)
            if match:
                titles.append(f"M{match['number']:02d} · {match['title']}")
            else:
                # Allow abbreviated prerequisite ids such as "m01".
                match = next((item for item in modules.values() if item["id"].startswith(prereq + "-")), None)
                titles.append(f"M{match['number']:02d} · {match['title']}" if match else prereq)
    return titles


def topic_count(module: dict[str, Any]) -> int:
    return sum(len(group["items"]) for group in module["topics"])


def enrich() -> dict[str, Any]:
    modules_by_id = {module["id"]: module for module in cd.MODULES}
    projects = project_map()
    stages = stage_map()

    modules = []
    for module in cd.MODULES:
        item = dict(module)
        item["slug"] = f"m{module['number']:02d}-{slug(module['title'])[:60].strip('-')}"
        item["stage_title"] = stages[module["stage"]]["title"]
        item["stage_order"] = stages[module["stage"]]["order"]
        item["prerequisites"] = [
            resolve_module_id(value, modules_by_id) for value in module.get("prerequisites", [])
        ]
        item["prerequisite_titles"] = prerequisite_titles(module, modules_by_id)
        project = projects.get(module.get("project", ""))
        item["project_title"] = project["title"] if project else ""
        item["project_path"] = project["path"] if project else ""
        item["topic_count"] = topic_count(module)
        item["invariant_count"] = len(module["invariants"])
        item["href"] = f"#/curriculum/{module['id']}"
        modules.append(item)

    gate = dict(cd.GATE)
    gate["slug"] = "validation-gate"
    gate["stage_title"] = stages[gate["stage"]]["title"]
    gate["topic_count"] = topic_count(gate)
    gate["invariant_count"] = len(gate["invariants"])
    gate["project_title"] = projects[gate["project"]]["title"]
    gate["project_path"] = projects[gate["project"]]["path"]
    gate["href"] = f"#/curriculum/{gate['id']}"

    # Enrich projects with resolved module titles for the app.
    projects_out = []
    for project in cd.PROJECTS:
        item = dict(project)
        item["module_titles"] = []
        for module_id in project["modules"]:
            if module_id == gate["id"]:
                item["module_titles"].append(gate["title"])
                continue
            match = next((module for module in modules if module["id"] == module_id), None)
            if match:
                item["module_titles"].append(f"M{match['number']:02d} · {match['title']}")
        projects_out.append(item)

    phases_out = []
    for phase in cd.PHASES:
        item = dict(phase)
        item["module_titles"] = []
        for module_id in phase["modules"]:
            if module_id == gate["id"]:
                item["module_titles"].append(gate["title"])
                continue
            match = next((module for module in modules if module["id"] == module_id), None)
            if match:
                item["module_titles"].append(f"M{match['number']:02d} · {match['title']}")
        phases_out.append(item)

    topics = sum(module["topic_count"] for module in modules) + gate["topic_count"]
    invariants = sum(module["invariant_count"] for module in modules) + gate["invariant_count"]
    counts = {
        "modules": len(modules),
        "stages": len(cd.STAGES),
        "topics": topics,
        "invariants": invariants,
        "projects": len(projects_out),
        "phases": len(phases_out),
        "priorities": len(cd.PRIORITIES),
        "highest_value": len(cd.HIGHEST_VALUE),
    }
    return {
        "schema_version": 1,
        "version": cd.VERSION,
        "title": "Quant Systems Curriculum",
        "subtitle": "From discrete mathematics and stochastic calculus to production trading systems",
        "counts": counts,
        "stages": cd.STAGES,
        "modules": modules,
        "gate": gate,
        "projects": projects_out,
        "priorities": cd.PRIORITIES,
        "highest_value": cd.HIGHEST_VALUE,
        "phases": phases_out,
        "principles": cd.PRINCIPLES,
    }


def validate(data: dict[str, Any]) -> None:
    errors: list[str] = []
    modules = data["modules"]
    ids = [module["id"] for module in modules]
    if len(modules) != 18:
        errors.append(f"expected 18 modules, found {len(modules)}")
    if sorted(module["number"] for module in modules) != list(range(1, 19)):
        errors.append("module numbers must be exactly 1..18")
    if len(ids) != len(set(ids)):
        errors.append("module ids are not unique")

    project_ids = {project["id"] for project in data["projects"]}
    stage_ids = {stage["id"] for stage in data["stages"]}
    module_ids = set(ids) | {data["gate"]["id"]}

    for module in modules:
        label = module["id"]
        if module["stage"] not in stage_ids:
            errors.append(f"{label}: unknown stage {module['stage']!r}")
        if not module.get("why"):
            errors.append(f"{label}: missing rationale")
        if not module.get("topics"):
            errors.append(f"{label}: no topics")
        if len(module.get("invariants", [])) < 3:
            errors.append(f"{label}: needs at least three invariants")
        if not module.get("build"):
            errors.append(f"{label}: missing build exercise")
        if not module.get("finance"):
            errors.append(f"{label}: missing financial interpretation")
        if module.get("project") not in project_ids:
            errors.append(f"{label}: unknown project {module.get('project')!r}")
        seen: set[str] = set()
        for group in module["topics"]:
            if not group.get("items"):
                errors.append(f"{label}: topic group {group.get('group')!r} is empty")
            for topic in group["items"]:
                key = topic.strip().lower()
                if not key:
                    errors.append(f"{label}: blank topic")
                if key in seen:
                    errors.append(f"{label}: duplicate topic {topic!r}")
                seen.add(key)

    for project in data["projects"]:
        for module_id in project["modules"]:
            if module_id not in module_ids:
                errors.append(f"{project['id']}: unknown module {module_id!r}")

    for phase in data["phases"]:
        for module_id in phase["modules"]:
            if module_id not in module_ids:
                errors.append(f"{phase['phase']}: unknown module {module_id!r}")

    if [priority["rank"] for priority in data["priorities"]] != list(range(1, 8)):
        errors.append("priorities must be ranked 1..7")
    if [item["rank"] for item in data["highest_value"]] != list(range(1, 21)):
        errors.append("highest-value additions must be ranked 1..20")
    if len(data["gate"]["invariants"]) < 3:
        errors.append("validation gate needs at least three invariants")

    if errors:
        raise SystemExit("curriculum validation failed:\n- " + "\n- ".join(errors))


def render_module(module: dict[str, Any], data: dict[str, Any]) -> str:
    project = next((item for item in data["projects"] if item["id"] == module.get("project")), None)
    stages = {stage["id"]: stage for stage in data["stages"]}
    lines = [
        f"# M{module['number']:02d} · {module['title']}",
        "",
        f"**Stage:** {stages[module['stage']]['title']}  ",
        f"**Project:** {module['project']} · {module['project_title']}  ",
        f"**Prerequisites:** {', '.join(module['prerequisite_titles']) or 'None'}  ",
        f"**Topics:** {module['topic_count']} · **Invariants:** {module['invariant_count']}",
        "",
        "## Why this module exists",
        "",
        module["why"],
        "",
    ]

    if module.get("four_pass"):
        lines += ["## The four passes", "", "Every topic is taught in this order:", ""]
        lines += [f"{index}. {step}" for index, step in enumerate(module["four_pass"], 1)]
        lines += [""]

    lines += ["## Topics", ""]
    for group in module["topics"]:
        lines += [f"### {group['group']}", ""]
        lines += [f"- {item}" for item in group["items"]]
        lines += [""]

    lines += ["## Invariants you must be able to state", ""]
    lines += [f"{index}. {item}" for index, item in enumerate(module["invariants"], 1)]
    lines += [""]

    lines += [
        "## Build",
        "",
        module["build"],
        "",
        "## Financial interpretation",
        "",
        module["finance"],
        "",
        "## Evidence",
        "",
    ]
    if project:
        project_rel = Path(project["path"]).relative_to("curriculum").as_posix()
        lines += [
            f"- Project: [{project['id']} · {project['title']}](../{project_rel}/README.md)",
            f"- Stack: {', '.join(project['stack'])}",
            f"- Definition of done:",
        ]
        lines += [f"  - {item}" for item in project["definition_of_done"]]
    if module.get("deep_dive"):
        lines += [f"- Deep dive: [{Path(module['deep_dive']).name}](../deep-dives/{Path(module['deep_dive']).name})"]
    lines += ["", "## Next step", ""]
    module_index = next(index for index, item in enumerate(data["modules"]) if item["id"] == module["id"])
    if module_index + 1 < len(data["modules"]):
        following = data["modules"][module_index + 1]
        lines += [f"Continue with [M{following['number']:02d} · {following['title']}]({following['slug']}.md)."]
    else:
        lines += ["Return to the [curriculum map](../README.md) and start the validation gate."]
    lines += [""]
    return "\n".join(lines)


def render_gate(data: dict[str, Any]) -> str:
    gate = data["gate"]
    lines = [
        "# Validation gate · before any model or machine learning",
        "",
        f"**Stage:** {gate['stage_title']}  ",
        f"**Prerequisites:** {', '.join(gate['prerequisites'])}  ",
        f"**Topics:** {gate['topic_count']} · **Invariants:** {gate['invariant_count']}",
        "",
        "## Why the gate exists",
        "",
        gate["why"],
        "",
        "## Topics",
        "",
    ]
    for group in gate["topics"]:
        lines += [f"### {group['group']}", ""]
        lines += [f"- {item}" for item in group["items"]]
        lines += [""]
    lines += ["## Invariants", ""]
    lines += [f"{index}. {item}" for index, item in enumerate(gate["invariants"], 1)]
    lines += ["", "## Build", "", gate["build"], "", "## Financial interpretation", "", gate["finance"], ""]
    lines += [
        "## Evidence",
        "",
        f"- Project: {gate['project']} · {gate['project_title']}",
        "- The gate is passed only when a validation report contains every required artefact and an owner has signed it.",
        "",
    ]
    return "\n".join(lines)


def render_readme(data: dict[str, Any]) -> str:
    stages = {stage["id"]: stage for stage in data["stages"]}
    lines = [
        "# Quant Systems Curriculum",
        "",
        "A reproducible path from discrete mathematics and stochastic calculus to production trading systems. "
        "The curriculum is project-first: a module is not complete until something runs, fails, is fixed and is explained.",
        "",
        f"**{data['counts']['modules']} modules · {data['counts']['topics']} topics · "
        f"{data['counts']['invariants']} invariants · {data['counts']['projects']} projects · "
        f"{data['counts']['phases']} phases**",
        "",
        "The published app embeds the same structured bundle (`curriculum.json`), so the printable pages, the "
        "project index and the offline app cannot drift apart.",
        "",
        "## How to use it",
        "",
        "1. Read the module page and write down the invariants before touching code.",
        "2. Run the linked project in Python first; then read or build the C++23 implementation.",
        "3. Produce evidence: tests, a benchmark, a cost model and a short memo.",
        "4. Pass the validation gate before any machine-learning project or live allocation.",
        "5. Record failures in the evidence log. A negative result is an asset.",
        "",
        "## Principles",
        "",
    ]
    lines += [f"- {principle}" for principle in data["principles"]]
    lines += ["", "## Stages and modules", ""]
    for stage in data["stages"]:
        stage_modules = [module for module in data["modules"] if module["stage"] == stage["id"]]
        lines += [f"### {stage['title']}", "", stage["note"], ""]
        lines += ["| # | Module | Topics | Invariants | Project |", "|---|---|---:|---:|---|"]
        for module in stage_modules:
            lines.append(
                f"| M{module['number']:02d} | [{module['title']}](modules/{module['slug']}.md) | "
                f"{module['topic_count']} | {module['invariant_count']} | {module['project']} |"
            )
        lines += [""]
    gate = data["gate"]
    lines += [
        "## Validation gate",
        "",
        f"[{gate['title']}](modules/{gate['slug']}.md) is a mandatory checkpoint, not a module you skim. "
        "It requires a trial count, purged and embargoed folds, a deflated Sharpe ratio, cost and capacity "
        "sensitivity, and a retained negative result. No ML project or live allocation passes without it.",
        "",
        "## Projects",
        "",
        "| Project | Title | Status | Stack | Modules |",
        "|---|---|---|---|---|",
    ]
    for project in data["projects"]:
        modules = ", ".join(project["modules"])
        project_rel = Path(project["path"]).relative_to("curriculum").as_posix()
        lines.append(
            f"| {project['id']} | [{project['title']}]({project_rel}/README.md) | "
            f"{project['status']} | {', '.join(project['stack'])} | {modules} |"
        )
    lines += [
        "",
        "Each project owns a runbook with the same shape: setup, test, benchmark, profile, clean, reproduce, "
        "analyze, present and post-mortem.",
        "",
        "## Phases",
        "",
        "| Phase | Weeks | Modules | Project | Outcome |",
        "|---|---|---|---|---|",
    ]
    for phase in data["phases"]:
        lines.append(
            f"| {phase['phase']} | {phase['weeks']} | {', '.join(phase['modules'])} | "
            f"{phase['project']} | {phase['outcome']} |"
        )
    lines += ["", "## Implementation priorities", "", "| # | Priority | Status | Detail |", "|---|---|---|---|"]
    for priority in data["priorities"]:
        lines.append(f"| {priority['rank']} | {priority['title']} | {priority['status']} | {priority['detail']} |")
    lines += ["", "## Twenty highest-value additions", "", "| # | Topic | Where | Status |", "|---|---|---|---|"]
    for item in data["highest_value"]:
        lines.append(f"| {item['rank']} | {item['topic']} | {item['where']} | {item['status']} |")
    lines += [
        "",
        "## Repository commands",
        "",
        "```bash",
        "python tools/build_curriculum.py        # regenerate this page, curriculum.json and module pages",
        "python tools/verify_curriculum.py       # structural, coverage and LF checks",
        "python -m unittest discover -s tests     # Python project and app-pipeline tests",
        "node --test tests/js                     # state-migration tests",
        "```",
        "",
        "C++23 build and test commands live in each project runbook. The canonical P01 command is:",
        "",
        "```bash",
        "cmake -S curriculum/projects/P01-order-book/cpp -B build/p01 -DCMAKE_BUILD_TYPE=Release",
        "cmake --build build/p01 --parallel",
        "ctest --test-dir build/p01 --output-on-failure",
        "```",
        "",
        "## Coverage",
        "",
        f"See [COVERAGE.md](COVERAGE.md) for the module-by-module topic and invariant counts, and the "
        "mapping from the original seventeen knowledge domains to this build.",
        "",
    ]
    return "\n".join(lines)


def render_coverage(data: dict[str, Any]) -> str:
    lines = [
        "# Curriculum coverage",
        "",
        "This file is generated. It proves that every domain from the source brief has a module, a project, "
        "at least three invariants and a financial interpretation.",
        "",
        "| # | Module | Stage | Topic groups | Topics | Invariants | Project |",
        "|---|---|---|---:|---:|---:|---|",
    ]
    for module in data["modules"]:
        lines.append(
            f"| M{module['number']:02d} | {module['title']} | {module['stage_title']} | "
            f"{len(module['topics'])} | {module['topic_count']} | {module['invariant_count']} | {module['project']} |"
        )
    gate = data["gate"]
    lines.append(
        f"| Gate | {gate['title']} | {gate['stage_title']} | {len(gate['topics'])} | "
        f"{gate['topic_count']} | {gate['invariant_count']} | {gate['project']} |"
    )
    lines += [
        "",
        f"**Total:** {data['counts']['modules']} modules, {data['counts']['topics']} topics, "
        f"{data['counts']['invariants']} invariants, {data['counts']['projects']} projects.",
        "",
        "## Source-domain mapping",
        "",
        "| Source domain | Module |",
        "|---|---|",
        "| 1. Discrete mathematics and algorithms | M01 |",
        "| 2. Mathematical finance and stochastic calculus | M02 |",
        "| 3. Fixed income | M03 |",
        "| 4. FX and commodities | M04 |",
        "| 5. Credit and counterparty risk | M05 |",
        "| 6. Derivative pricing and implementation | M06 |",
        "| 7. Advanced machine learning | M07 (after the gate) |",
        "| 8. Economic and market knowledge | M08 |",
        "| 9. Legal, ethics and regulatory knowledge | M09 |",
        "| 10. Exchange and protocol knowledge | M10 |",
        "| 11. Advanced order execution | M11 |",
        "| 12. Researcher-specific computing | M12 |",
        "| 13. Core developer knowledge | M13 |",
        "| 14. Rust-specific knowledge | M14 |",
        "| 15. Paper-reading and scientific literacy | M15 |",
        "| 16. Oral and written quant communication | M16 |",
        "| 17. Trading psychology and decision quality | M17 |",
        "",
        "The validation gate sits between the foundational modules and M07. It is deliberately not optional.",
        "",
    ]
    return "\n".join(lines)


def build_bundle() -> dict[str, Any]:
    data = enrich()
    validate(data)
    return data


def main() -> None:
    data = build_bundle()
    write_lf(CURRICULUM / "curriculum.json", json.dumps(data, ensure_ascii=False, indent=1))
    write_lf(CURRICULUM / "README.md", render_readme(data))
    write_lf(CURRICULUM / "COVERAGE.md", render_coverage(data))
    for module in data["modules"]:
        write_lf(MODULE_DIR / f"{module['slug']}.md", render_module(module, data))
    write_lf(MODULE_DIR / f"{data['gate']['slug']}.md", render_gate(data))
    print(
        "wrote curriculum bundle:",
        f"{data['counts']['modules']} modules,",
        f"{data['counts']['topics']} topics,",
        f"{data['counts']['invariants']} invariants,",
        f"{data['counts']['projects']} projects",
    )


if __name__ == "__main__":
    main()
