"""Sphinx configuration for DMA Collectors documentation."""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sphinx.application import Sphinx

_pyproject_text = (Path(__file__).resolve().parent.parent / "pyproject.toml").read_text(encoding="utf-8")
_version_match = re.search(r'^version\s*=\s*"([^"]+)"', _pyproject_text, re.MULTILINE)
__version__ = _version_match.group(1) if _version_match else "0.0.0"

project = "DMA Collectors"
copyright = "2026, Google LLC"
author = "Google LLC"
version = __version__
release = __version__

extensions = [
    "myst_parser",
    "sphinx_design",
    "sphinx_copybutton",
]

html_theme = "shibuya"
html_title = "DMA Collectors"
html_favicon = "_static/favicon.svg"
html_static_path = ["_static"]
html_css_files = ["google-cloud.css"]
html_show_sphinx = False
templates_path = ["_templates"]

suppress_warnings = ["ref.param"]

myst_enable_extensions = [
    "colon_fence",
    "attrs_block",
    "deflist",
]
myst_heading_anchors = 3

copybutton_prompt_text = r">>> |\.\.\. |\$ "
copybutton_prompt_is_regexp = True
copybutton_line_continuation_character = "\\"

html_theme_options = {
    "accent_color": "blue",
    "light_logo": "_static/dma-logo.svg",
    "dark_logo": "_static/dma-logo-dark.svg",
    "github_url": "https://github.com/GoogleCloudPlatform/database-assessment",
    "globaltoc_expand_depth": 1,
    "show_ai_links": False,
    "nav_links_align": "left",
    "nav_links": [
        {"title": "Collectors", "url": "index"},
        {"title": "Telemetry", "url": "telemetry/cloud_metrics"},
        {
            "title": "DMA Classic",
            "url": "dma_classic",
            "children": [
                {"title": "Microsoft SQL Server", "url": "dma_classic/sqlserver"},
                {"title": "MySQL", "url": "dma_classic/mysql"},
                {"title": "PostgreSQL", "url": "dma_classic/postgres"},
            ],
        },
        {
            "title": "Releases",
            "url": "https://github.com/GoogleCloudPlatform/database-assessment/releases/latest",
            "external": True,
        },
    ],
}

_CANONICAL_BASE = "https://googlecloudplatform.github.io/database-assessment/"

_LEGACY_REDIRECTS: dict[str, tuple[str, str]] = {
    "user_guide/index.html": ("../index.html", "index.html"),
    "user_guide/collectors.html": ("../index.html", "index.html"),
    "user_guide/dma_classic.html": ("../dma_classic.html", "dma_classic.html"),
    "user_guide/collectors/oracle.html": ("../../collectors/oracle.html", "collectors/oracle.html"),
    "user_guide/collectors/postgres.html": ("../../collectors/postgres.html", "collectors/postgres.html"),
    "user_guide/collectors/mssql.html": ("../../collectors/mssql.html", "collectors/mssql.html"),
    "user_guide/collectors/mysql.html": ("../../collectors/mysql.html", "collectors/mysql.html"),
    "user_guide/collectors/db2.html": ("../../collectors/db2.html", "collectors/db2.html"),
    "user_guide/collectors/mongodb.html": ("../../collectors/mongodb.html", "collectors/mongodb.html"),
    "user_guide/collectors/sybase.html": ("../../collectors/sybase.html", "collectors/sybase.html"),
    "user_guide/collectors/databricks.html": ("../../collectors/databricks.html", "collectors/databricks.html"),
    "user_guide/collectors/cloud_metrics.html": ("../../telemetry/cloud_metrics.html", "telemetry/cloud_metrics.html"),
    "user_guide/collectors/host_perf_metrics_csv.html": (
        "../../telemetry/host_perf_metrics_csv.html",
        "telemetry/host_perf_metrics_csv.html",
    ),
}

_REDIRECT_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Redirecting to {target}</title>
  <meta http-equiv="refresh" content="0; url={relative_target}">
  <link rel="canonical" href="{canonical_target}">
  <script>
    window.location.replace({js_target} + window.location.hash);
  </script>
</head>
<body>
  <p>This page has moved to <a href="{relative_target}">{target}</a>.</p>
</body>
</html>
"""


def _write_redirect_stubs(app: Sphinx, exception: Exception | None) -> None:
    """Write static HTML redirect stubs for moved documentation routes."""
    if exception is not None or app.builder.format != "html":
        return

    outdir = Path(app.outdir)
    for source_path, (relative_target, canonical_suffix) in _LEGACY_REDIRECTS.items():
        destination = outdir / source_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        canonical_url = f"{_CANONICAL_BASE}{canonical_suffix}"
        escaped_rel = html.escape(relative_target, quote=True)
        escaped_canonical = html.escape(canonical_url, quote=True)
        escaped_label = html.escape(canonical_suffix, quote=True)
        destination.write_text(
            _REDIRECT_TEMPLATE.format(
                target=escaped_label,
                relative_target=escaped_rel,
                canonical_target=escaped_canonical,
                js_target=f'"{relative_target}"',
            ),
            encoding="utf-8",
        )


def setup(app: Sphinx) -> dict[str, object]:
    """Register Sphinx build hooks for legacy URL redirects."""
    app.connect("build-finished", _write_redirect_stubs)
    return {"version": __version__, "parallel_read_safe": True, "parallel_write_safe": True}
