# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- **Quant systems curriculum** (`curriculum/`): 18 modules in dependency order,
  957 topics, 106 invariants, a validation gate, three deep dives and eleven
  projects. The curriculum is generated into `curriculum/curriculum.json` and
  embedded in the offline content bundle as content edition 1.2.0.
- **Runnable projects**: P01 order book (Python and C++23 with byte-identical
  replay), P02 validation (purged walk-forward, multiple testing, deflated
  Sharpe, costs and capacity), P03 fixed income (curve bootstrap, DV01, key-rate
  and butterfly risk), P04 FX/commodities (CIP, basis, carry, triangular
  arbitrage, roll yield), P05 execution (TWAP/VWAP/POV/Almgren-Chriss cost and
  capacity) and P11 data engineering (deterministic Python and C++23 ingestion,
  quarantine, bars and lineage manifests). P06-P10 ship executable
  specifications and acceptance contracts with README and RUNBOOK files.
- **Data engineering module** (`M18`): ingestion and transport, data contracts,
  duplicate and idempotency policy, event time and watermarks, storage and table
  layouts, orchestration, quality and lineage, and point-in-time bar/feature
  construction. Includes the `data-pipeline-contracts` deep dive and P11's
  shared golden cases, Python/C++ tests and generated report.
- **Curriculum app view**: module and project pages, README/RUNBOOK tabs,
  validation gate, deep dives, goal focus, completion progress, reset and
  search across modules, topic groups, projects, docs and deep-dive sections.
- **Settings schema v2**: `curriculum_goal` and `curriculum_hide_completed`,
  with a v1-to-v2 migration and sanitisation in both JavaScript and Rust.
- **Regression suite** (`tests/`): 126 Python tests across P01-P05, P11 and the
  app/curriculum contract, plus curriculum and content verifiers.
- **Curriculum QA**: `tools/build_curriculum.py`, `tools/verify_curriculum.py`
  and expanded `tools/verify_content.py` checks for counts, links, LF-only
  bundles, project docs and search routes.

### Changed

- Content edition is now 1.2.0; `updates/manifest.json` and the embedded seed
  are rebuilt together.
- The portable Windows package excludes the crate's mobile/FFI cdylib, keeping
  the download near 2.7 MB.

## [0.1.0] - 2026-11-24

### Added

- **Framework document** (`quant-org-career-framework.md`): 51 sections across
  ten parts plus eight appendices, covering firm anatomy, the preserved core
  domains and ranks, a unified L0–L9 ladder, nine career tracks, C-suite
  design, governance, promotion and compensation architecture, hiring loops,
  org charts, scaling playbooks, edge cases and a decision record.
- **Excel leveling matrix** (`quant-org-leveling-matrix.xlsx`): twelve
  formula-driven sheets for levels, tracks, compensation bands, a comp builder,
  calibration, org planning, promotions, KPIs, title translation and glossary.
- **Career map** (`career-map.html`, `quant-org-career-map.pdf`,
  `quant-org-career-map.png`): a printable one-page view of the ladder, tracks
  and decision points.
- **Calibration guide** (`docs/CALIBRATION.md`): anchors, ratios, a 60-minute
  calibration agenda, a worked example, common errors and a decision record.
- **Desktop and mobile app** (Tauri 2 + Rust + vanilla HTML/CSS/JS):
  - 61 reading units: 51 numbered sections, 8 appendices, a start-here chapter
    and a closing chapter, all available offline.
  - Level explorer, track explorer with journeys, compensation builder with
    relative multipliers, six theme-aware SVG org charts with pan/zoom/
    fullscreen/export, checklists with saved progress, searchable glossary and
    full-text search palette.
  - Light, dark and sepia themes; adjustable type scale and density; reduced
    motion; remembered reading position and last view.
  - Offline-first content store with atomic updates, SHA-256 verification,
    host allowlist, size caps, rollback and reset-to-bundled.
  - Diagnostics export, update progress events, friendly boot/error states and
    a browser preview mode for reviewing the UI without a build.
- **Content pipeline** (`tools/`): Markdown parser, seed builder, diagram
  generator, Excel generator, career-map generator, manifest publisher and
  content verifier.
- **Automation**: CI for content and Rust tests, plus release workflows for
  Windows (installers and a portable zip), macOS and Android and a GitHub Pages
  web preview.

### Fixed

- The content bundle is written LF-only on every platform, so the SHA-256 and
  size in `updates/manifest.json` match the exact bytes published by GitHub.
  The verifier and manifest generator now reject CR bytes to prevent drift.

### Known limitations

- Android release signing requires your own keystore; CI produces an
  installable debug APK by default.
- The default update URL points at `iamma00/quant-prep`. Change it in
  Settings after forking.
- The framework is a design tool, not legal, tax or investment advice.
