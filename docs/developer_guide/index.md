# Developer guide

Local environment setup, `make` commands, CI workflows, and collector release publishing.

::::{grid} 1 1 2 2
:gutter: 3

:::{grid-item-card} Developer setup
:link: developer_setup
:link-type: doc

Install `uv`, create `.venv/`, and verify tests and linting locally.
:::

:::{grid-item-card} Development commands
:link: commands
:link-type: doc

`make` targets, `pytest` invocations, publisher flags, and dependency groups.
:::

:::{grid-item-card} GitHub Actions workflows
:link: workflows
:link-type: doc

CI checks, documentation deployment, and collector release workflows.
:::

:::{grid-item-card} Releases
:link: releases
:link-type: doc

Stage, verify, and hand off DMA collector releases to OSS Exit Gate.
:::
::::

```{toctree}
:hidden:
:maxdepth: 2

developer_setup
commands
workflows
releases
```
