# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Unit tests for the DMA collector release publisher and release workflow contract."""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
import yaml

from tools import publish_dma_collectors as publisher

if TYPE_CHECKING:
    from collections.abc import Callable

VERSION = "2.0.0"
COMMIT = "0123456789abcdef0123456789abcdef01234567"
EXTRA_UPSTREAM_NAMES = (
    "dma-2.0.0-py3-none-any.whl",
    "dma-x86_64-linux-gnu",
    "sbom.spdx.json",
    "CHANGELOG.md",
)
EXPECTED_NOTES_TITLE = "# DMA Collectors v2.0.0"
EXPECTED_STAGED_NAMES = frozenset({
    "dma-collector-databricks-linux.zip",
    "dma-collector-databricks-windows.zip",
    "dma-collector-db2-linux.zip",
    "dma-collector-db2-windows.zip",
    "dma-collector-mongodb-linux.zip",
    "dma-collector-mongodb-windows.zip",
    "dma-collector-mssql-linux.zip",
    "dma-collector-mssql-windows.zip",
    "dma-collector-mysql-linux.zip",
    "dma-collector-mysql-windows.zip",
    "dma-collector-oracle-linux.zip",
    "dma-collector-oracle-windows.zip",
    "dma-collector-postgres-linux.zip",
    "dma-collector-postgres-windows.zip",
    "dma-collector-sybase-linux.zip",
    "dma-collector-sybase-windows.zip",
    "LICENSE",
    "NOTICE",
    "SHA256SUMS",
    "EXIT_GATE_CHANGELOG",
})
EXPECTED_MANIFEST_TEXT: dict[str, str] = {
    "latest": """{
  "publish_all": false,
  "publishing_groups": [
    {
      "packages": [
        {
          "name": "database-assessment",
          "version": "2.0.0"
        }
      ]
    }
  ],
  "registry_config": {
    "github_releases": {
      "name": "DMA Collectors v2.0.0",
      "tag": "v2.0.0",
      "commit": "0123456789abcdef0123456789abcdef01234567",
      "is_latest": true,
      "is_draft": false,
      "is_prerelease": false
    }
  }
}
""",
    "draft": """{
  "publish_all": false,
  "publishing_groups": [
    {
      "packages": [
        {
          "name": "database-assessment",
          "version": "2.0.0"
        }
      ]
    }
  ],
  "registry_config": {
    "github_releases": {
      "name": "DMA Collectors v2.0.0",
      "tag": "v2.0.0",
      "commit": "0123456789abcdef0123456789abcdef01234567",
      "is_latest": false,
      "is_draft": true,
      "is_prerelease": false
    }
  }
}
""",
}
RELEASE_WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "release.yaml"


def build_collector_zip(
    path: Path,
    version: str = VERSION,
    *,
    with_license: bool = True,
    with_version: bool = True,
) -> None:
    """Write a stand-in collector archive with distinct content per filename."""
    with zipfile.ZipFile(path, "w") as archive:
        if with_version:
            archive.writestr("VERSION.txt", f"version={version}\ncommit={COMMIT}\n")
        if with_license:
            archive.writestr("LICENSE", f"Apache-2.0 {path.name}\n")
        archive.writestr("README.txt", f"Collector archive {path.name}\n")


def write_upstream_checksums(source_dir: Path) -> None:
    """Write a sorted upstream SHA256SUMS file for every regular file in source_dir."""
    lines: list[str] = []
    for entry in sorted(source_dir.iterdir(), key=lambda item: item.name):
        if entry.name == "SHA256SUMS" or not entry.is_file():
            continue
        digest = hashlib.sha256(entry.read_bytes()).hexdigest()
        lines.append(f"{digest}  {entry.name}\n")
    (source_dir / "SHA256SUMS").write_text("".join(lines), encoding="utf-8", newline="\n")


def build_source_dir(root: Path, version: str = VERSION) -> Path:
    """Create a stand-in upstream release directory with 18 public files and 4 extras."""
    source_dir = root / "source"
    source_dir.mkdir(parents=True, exist_ok=True)
    for archive_name in publisher.COLLECTOR_ARCHIVES:
        build_collector_zip(source_dir / archive_name, version=version)
    (source_dir / "LICENSE").write_text("Apache-2.0\n", encoding="utf-8", newline="\n")
    (source_dir / "NOTICE").write_text("Third-party notices\n", encoding="utf-8", newline="\n")
    for extra_name in EXTRA_UPSTREAM_NAMES:
        (source_dir / extra_name).write_bytes(b"")
    write_upstream_checksums(source_dir)
    return source_dir


def make_request(tmp_path: Path, source_dir: Path) -> publisher.ReleaseRequest:
    """Create a default ReleaseRequest pointing at tmp_path outputs and source_dir."""
    return publisher.ReleaseRequest(
        version=VERSION,
        commit=COMMIT,
        staged_dir=tmp_path / "staged",
        manifest_path=tmp_path / "manifest" / "release.json",
        source_dir=source_dir,
    )


def _write_not_a_zip(path: Path) -> None:
    path.write_bytes(b"not a zip archive")


def _write_no_version_zip(path: Path) -> None:
    build_collector_zip(path, with_version=False)


def _write_nested_version_only_zip(path: Path) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("docs/VERSION.txt", f"version={VERSION}\n")
        archive.writestr("LICENSE", "Apache-2.0\n")


def _write_wrong_version_zip(path: Path) -> None:
    build_collector_zip(path, version="2.0.1")


def _write_no_license_zip(path: Path) -> None:
    build_collector_zip(path, with_license=False)


def _setup_extra_staged_file(staged_dir: Path) -> None:
    (staged_dir / "notes.txt").write_text("extra\n", encoding="utf-8", newline="\n")


def _setup_forbidden_staged_file(staged_dir: Path) -> None:
    (staged_dir / "sbom.spdx.json").write_text("{}\n", encoding="utf-8", newline="\n")


def _setup_missing_notice(staged_dir: Path) -> None:
    (staged_dir / "NOTICE").unlink()


def _setup_directory_named_like_asset(staged_dir: Path) -> None:
    (staged_dir / "NOTICE").unlink()
    (staged_dir / "NOTICE").mkdir()


def _setup_missing_staged_dir(staged_dir: Path) -> None:
    for item in staged_dir.iterdir():
        item.unlink()
    staged_dir.rmdir()


def read_release_workflow() -> str:
    """Return the raw YAML text of the release workflow."""
    return RELEASE_WORKFLOW.read_text(encoding="utf-8")


def load_release_workflow() -> dict[object, object]:
    """Parse and return the release workflow YAML document."""
    loaded = yaml.safe_load(read_release_workflow())
    assert isinstance(loaded, dict)
    return loaded


def lookup(document: object, path: tuple[object, ...]) -> object:
    """Walk a nested YAML mapping along path and return the target value."""
    current: Any = document
    for key in path:
        assert isinstance(current, dict)
        current = current[key]
    return current


def test_allowlist_has_expected_names() -> None:
    assert len(publisher.COLLECTOR_ARCHIVES) == 16
    assert len(publisher.ALLOWED_ASSETS) == 18
    assert len(set(publisher.ALLOWED_ASSETS)) == 18
    assert publisher.ALLOWED_ASSETS[0] == "dma-collector-databricks-linux.zip"
    assert publisher.ALLOWED_ASSETS[-2:] == ("LICENSE", "NOTICE")


@pytest.mark.parametrize("name", ("NOTICE", "dma-collector-oracle-linux.zip"))
def test_asset_url_joins_parts(name: str) -> None:
    assert (
        publisher.asset_url(VERSION, name)
        == f"https://dl.google.com/database-migration-accelerator/releases/2.0.0/{name}"
    )


@pytest.mark.parametrize(
    ("text", "expected_name", "expected_digest"),
    [
        pytest.param(f"{'a' * 64}  NOTICE\n", "NOTICE", "a" * 64, id="text-mode"),
        pytest.param(f"{'b' * 64} *NOTICE\n", "NOTICE", "b" * 64, id="binary-mode"),
        pytest.param(f"{'c' * 64}  ./NOTICE\n", "NOTICE", "c" * 64, id="dot-slash-prefix"),
        pytest.param(f"{'D' * 64}  LICENSE\n", "LICENSE", "d" * 64, id="uppercase-digest"),
        pytest.param(f"{'e' * 64}  LICENSE\n\n", "LICENSE", "e" * 64, id="trailing-blank-line"),
        pytest.param(f"{'f' * 64}  NOTICE\r\n", "NOTICE", "f" * 64, id="crlf-line-ending"),
    ],
)
def test_parse_checksums_accepts_line_forms(text: str, expected_name: str, expected_digest: str) -> None:
    parsed = publisher.parse_checksums(text)
    assert parsed == {expected_name: expected_digest}
    assert all("\r" not in key for key in parsed)


@pytest.mark.parametrize(
    ("text", "error_pattern"),
    [
        pytest.param("abc123  NOTICE\n", "malformed checksum line", id="short-digest"),
        pytest.param(f"{'a' * 64}  \n", "malformed checksum line", id="missing-name"),
        pytest.param(
            f"{'a' * 64}  NOTICE\n{'b' * 64}  NOTICE\n",
            "conflicting checksums for NOTICE",
            id="conflicting-duplicate",
        ),
    ],
)
def test_parse_checksums_rejects(text: str, error_pattern: str) -> None:
    with pytest.raises(publisher.PublishError, match=error_pattern):
        publisher.parse_checksums(text)


def test_filter_checksums_drops_extra_names() -> None:
    upstream = {name: f"{index:064x}" for index, name in enumerate(publisher.ALLOWED_ASSETS)}
    upstream["dma-2.0.0-py3-none-any.whl"] = "f" * 64
    upstream["sbom.spdx.json"] = "e" * 64
    filtered = publisher.filter_checksums(upstream)
    assert list(filtered.keys()) == list(publisher.ALLOWED_ASSETS)


@pytest.mark.parametrize(
    "missing_names",
    [
        pytest.param(("dma-collector-oracle-linux.zip",), id="one-missing-zip"),
        pytest.param(("NOTICE",), id="missing-notice"),
        pytest.param(("dma-collector-db2-linux.zip", "LICENSE"), id="two-missing"),
    ],
)
def test_filter_checksums_reports_missing(missing_names: tuple[str, ...]) -> None:
    upstream = {
        name: f"{index:064x}" for index, name in enumerate(publisher.ALLOWED_ASSETS) if name not in missing_names
    }
    expected_fragment = ", ".join(missing_names)
    with pytest.raises(
        publisher.PublishError, match=re.escape(f"missing from upstream SHA256SUMS: {expected_fragment}")
    ):
        publisher.filter_checksums(upstream)


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/x",
        "ftp://example.com/x",
        "file://example.com/x",
    ],
)
def test_fetch_bytes_rejects_scheme(url: str) -> None:
    with pytest.raises(publisher.PublishError, match="unsupported address scheme"):
        publisher.fetch_bytes(url)


def test_read_asset_reports_missing_source_file(tmp_path: Path) -> None:
    empty_source = tmp_path / "empty"
    empty_source.mkdir()
    request = make_request(tmp_path, empty_source)
    with pytest.raises(publisher.PublishError, match="cannot read source file: NOTICE"):
        publisher.read_asset(request, "NOTICE")


def test_stage_assets_writes_release_files(tmp_path: Path) -> None:
    source_dir = build_source_dir(tmp_path)
    request = make_request(tmp_path, source_dir)
    checksums = publisher.stage_assets(request)
    staged_names = {entry.name for entry in request.staged_dir.iterdir()}
    assert staged_names == set(publisher.ALLOWED_ASSETS) | {publisher.CHECKSUM_FILE}
    assert all(extra not in staged_names for extra in EXTRA_UPSTREAM_NAMES)
    checksum_lines = (request.staged_dir / publisher.CHECKSUM_FILE).read_text(encoding="utf-8").splitlines()
    assert len(checksum_lines) == 18
    assert list(checksums.keys()) == list(publisher.ALLOWED_ASSETS)
    parsed_staged = publisher.parse_checksums("\n".join(checksum_lines))
    assert {
        name: hashlib.sha256((request.staged_dir / name).read_bytes()).hexdigest() for name in parsed_staged
    } == parsed_staged


@pytest.mark.parametrize("tampered_name", ("LICENSE", "dma-collector-oracle-linux.zip"))
def test_stage_assets_rejects_checksum_mismatch(tmp_path: Path, tampered_name: str) -> None:
    source_dir = build_source_dir(tmp_path)
    (source_dir / tampered_name).write_bytes(b"tampered payload")
    request = make_request(tmp_path, source_dir)
    with pytest.raises(publisher.PublishError, match=re.escape(f"checksum mismatch for {tampered_name}")):
        publisher.stage_assets(request)
    assert not (request.staged_dir / tampered_name).exists()


@pytest.mark.parametrize(
    "version_content",
    [
        pytest.param("version=2.0.0\n", id="lf"),
        pytest.param("version=2.0.0\r\n", id="crlf"),
        pytest.param("  version=2.0.0  \n", id="trailing-spaces"),
    ],
)
def test_check_archive_accepts_valid_zip(tmp_path: Path, version_content: str) -> None:
    archive_path = tmp_path / "dma-collector-postgres-linux.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("VERSION.txt", version_content)
        archive.writestr("LICENSE", "Apache-2.0\n")
    publisher.check_archive(archive_path, VERSION)


@pytest.mark.parametrize(
    ("builder", "error_pattern"),
    [
        pytest.param(_write_not_a_zip, "not a readable ZIP", id="not-a-zip"),
        pytest.param(_write_no_version_zip, "VERSION.txt missing", id="no-version"),
        pytest.param(_write_nested_version_only_zip, "VERSION.txt missing", id="nested-version-only"),
        pytest.param(_write_wrong_version_zip, "does not carry version=2.0.0", id="wrong-version"),
        pytest.param(_write_no_license_zip, "LICENSE missing", id="no-license"),
    ],
)
def test_check_archive_rejects(tmp_path: Path, builder: Callable[[Path], None], error_pattern: str) -> None:
    archive_path = tmp_path / "dma-collector-mysql-linux.zip"
    builder(archive_path)
    with pytest.raises(publisher.PublishError, match=error_pattern):
        publisher.check_archive(archive_path, VERSION)


@pytest.mark.parametrize(
    "name",
    [
        "dma-2.0.0-py3-none-any.whl",
        "dma-x86_64-linux-gnu",
        "dma-aarch64-linux-gnu",
        "dma-image-2.0.0.tar.gz",
        "dma-deploy-kit-2.0.0.zip",
        "dma-third-party-source-2.0.0.tar.gz",
        "sbom.spdx.json",
        "THIRD_PARTY_NOTICES.txt",
        "CHANGELOG.md",
    ],
)
def test_find_forbidden_matches_server_artifacts(name: str) -> None:
    assert publisher.find_forbidden([name]) == [name]


@pytest.mark.parametrize("name", (*publisher.ALLOWED_ASSETS, publisher.CHECKSUM_FILE))
def test_find_forbidden_allows_release_files(name: str) -> None:
    assert publisher.find_forbidden([name]) == []


def test_check_staged_directory_accepts_staged_assets(tmp_path: Path) -> None:
    source_dir = build_source_dir(tmp_path)
    request = make_request(tmp_path, source_dir)
    publisher.stage_assets(request)
    publisher.check_staged_directory(request.staged_dir, (*publisher.ALLOWED_ASSETS, publisher.CHECKSUM_FILE))


@pytest.mark.parametrize(
    ("mutator", "error_pattern"),
    [
        pytest.param(_setup_extra_staged_file, "unexpected files in staged directory: notes.txt", id="extra-file"),
        pytest.param(_setup_forbidden_staged_file, "forbidden files: sbom.spdx.json", id="forbidden-file"),
        pytest.param(_setup_missing_notice, "missing from staged directory: NOTICE", id="missing-notice"),
        pytest.param(_setup_directory_named_like_asset, "not a regular file: NOTICE", id="subdirectory"),
        pytest.param(_setup_missing_staged_dir, "staged directory does not exist", id="missing-dir"),
    ],
)
def test_check_staged_directory_rejects(
    tmp_path: Path,
    mutator: Callable[[Path], None],
    error_pattern: str,
) -> None:
    source_dir = build_source_dir(tmp_path)
    request = make_request(tmp_path, source_dir)
    publisher.stage_assets(request)
    mutator(request.staged_dir)
    with pytest.raises(publisher.PublishError, match=error_pattern):
        publisher.check_staged_directory(request.staged_dir, (*publisher.ALLOWED_ASSETS, publisher.CHECKSUM_FILE))


@pytest.mark.parametrize(
    ("archive_name", "builder"),
    [
        pytest.param("dma-collector-mysql-windows.zip", _write_wrong_version_zip, id="wrong-version"),
        pytest.param("dma-collector-db2-linux.zip", _write_no_license_zip, id="missing-license"),
    ],
)
def test_stage_assets_rejects_bad_archive(
    tmp_path: Path,
    archive_name: str,
    builder: Callable[[Path], None],
) -> None:
    source_dir = build_source_dir(tmp_path)
    builder(source_dir / archive_name)
    write_upstream_checksums(source_dir)
    request = make_request(tmp_path, source_dir)
    with pytest.raises(publisher.PublishError, match=re.escape(archive_name)):
        publisher.stage_assets(request)
    assert not (request.staged_dir / archive_name).exists()


def test_render_release_notes_from_template() -> None:
    literal_digest = "a" * 64
    checksums = dict.fromkeys(publisher.ALLOWED_ASSETS, literal_digest)
    notes = publisher.render_release_notes(VERSION, checksums)
    assert notes.splitlines()[0] == EXPECTED_NOTES_TITLE
    expected_lines = [f"{literal_digest}  {name}" for name in publisher.ALLOWED_ASSETS]
    assert all(line in notes for line in expected_lines)
    download_pos = notes.index("## Download")
    verify_pos = notes.index("## Verify")
    checksums_pos = notes.index("## Checksums")
    assert download_pos < verify_pos < checksums_pos
    assert "## Highlights" not in notes
    assert notes.endswith("\n")
    assert not notes.endswith("\n\n")


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("https://dl.google.com/database-migration-accelerator/releases/2.0.0/", id="dl-google"),
        pytest.param("https://github.com/GoogleCloudPlatform/database-assessment", id="github"),
        pytest.param("https://googlecloudplatform.github.io/database-assessment/", id="github-pages"),
        pytest.param("https://cloud.google.com/migration-center/docs", id="cloud-google"),
        pytest.param("Plain release text without links.", id="no-links"),
    ],
)
def test_check_release_notes_accepts_public_hosts(text: str) -> None:
    publisher.check_release_notes(text)


@pytest.mark.parametrize(
    ("text", "error_pattern"),
    [
        pytest.param("http://dl.google.com/x", "insecure link in release notes", id="http-scheme"),
        pytest.param("https://example.com/x", "link host not allowed in release notes: example.com", id="other-host"),
        pytest.param(
            "https://sub.dl.google.com/x",
            "link host not allowed in release notes: sub.dl.google.com",
            id="subdomain-rejected",
        ),
        pytest.param(
            "https://github.com.example.org/x",
            "link host not allowed in release notes: github.com.example.org",
            id="suffix-spoof-rejected",
        ),
    ],
)
def test_check_release_notes_rejects(text: str, error_pattern: str) -> None:
    with pytest.raises(publisher.PublishError, match=error_pattern):
        publisher.check_release_notes(text)


@pytest.mark.parametrize("mode", ("latest", "draft"))
def test_build_manifest_modes(mode: str) -> None:
    manifest = publisher.build_manifest(VERSION, COMMIT, mode)
    assert f"{json.dumps(manifest, indent=2)}\n" == EXPECTED_MANIFEST_TEXT[mode]


@pytest.mark.parametrize("mode", ("latest", "draft"))
def test_publish_writes_staged_directory_and_manifest(tmp_path: Path, mode: str) -> None:
    source_dir = build_source_dir(tmp_path)
    request = publisher.ReleaseRequest(
        version=VERSION,
        commit=COMMIT,
        staged_dir=tmp_path / "staged",
        manifest_path=tmp_path / "manifest" / "release.json",
        release_mode=mode,
        source_dir=source_dir,
    )
    publisher.publish(request)
    staged_names = {entry.name for entry in request.staged_dir.iterdir()}
    assert staged_names == EXPECTED_STAGED_NAMES
    assert request.manifest_path.read_text(encoding="utf-8") == EXPECTED_MANIFEST_TEXT[mode]
    changelog_text = (request.staged_dir / "EXIT_GATE_CHANGELOG").read_text(encoding="utf-8")
    assert changelog_text.splitlines()[0] == EXPECTED_NOTES_TITLE
    checksum_lines = (request.staged_dir / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    assert len(checksum_lines) == 18
    assert all(line in changelog_text for line in checksum_lines)
    assert request.staged_dir.resolve() not in request.manifest_path.resolve().parents


def test_publish_dry_run_writes_no_manifest(tmp_path: Path) -> None:
    source_dir = build_source_dir(tmp_path)
    request = publisher.ReleaseRequest(
        version=VERSION,
        commit=COMMIT,
        staged_dir=tmp_path / "staged",
        manifest_path=tmp_path / "manifest" / "release.json",
        source_dir=source_dir,
        dry_run=True,
    )
    manifest = publisher.publish(request)
    assert {entry.name for entry in request.staged_dir.iterdir()} == EXPECTED_STAGED_NAMES
    assert not request.manifest_path.exists()
    assert not request.manifest_path.parent.exists()
    registry_config = manifest["registry_config"]
    assert isinstance(registry_config, dict)
    github_releases = registry_config["github_releases"]
    assert isinstance(github_releases, dict)
    assert github_releases["tag"] == "v2.0.0"
    assert github_releases["commit"] == COMMIT


@pytest.mark.parametrize(
    ("version", "commit", "release_mode", "error_pattern"),
    [
        pytest.param("v2.0.0", COMMIT, "latest", "invalid version: v2.0.0", id="v-prefix"),
        pytest.param("2.0", COMMIT, "latest", "invalid version: 2.0", id="two-part-version"),
        pytest.param("2.0.0-rc1", COMMIT, "latest", "invalid version: 2.0.0-rc1", id="prerelease-version"),
        pytest.param("", COMMIT, "latest", "invalid version:", id="empty-version"),
        pytest.param(VERSION, "0123456789abcdef", "latest", "invalid commit", id="short-commit"),
        pytest.param(VERSION, COMMIT.upper(), "latest", "invalid commit", id="uppercase-commit"),
        pytest.param(VERSION, "main", "latest", "invalid commit: main", id="branch-commit"),
        pytest.param(VERSION, COMMIT, "prerelease", "invalid release mode: prerelease", id="prerelease-mode"),
    ],
)
def test_publish_rejects_request(
    tmp_path: Path,
    version: str,
    commit: str,
    release_mode: str,
    error_pattern: str,
) -> None:
    source_dir = build_source_dir(tmp_path)
    request = publisher.ReleaseRequest(
        version=version,
        commit=commit,
        staged_dir=tmp_path / "staged",
        manifest_path=tmp_path / "manifest" / "release.json",
        release_mode=release_mode,
        source_dir=source_dir,
    )
    with pytest.raises(publisher.PublishError, match=error_pattern):
        publisher.publish(request)
    assert not request.staged_dir.exists()


@pytest.mark.parametrize(
    ("case_name", "error_pattern"),
    [
        pytest.param("non-empty-staged", "staged directory is not empty", id="non-empty-staged"),
        pytest.param("staged-is-file", "staged directory is not a directory", id="staged-is-file"),
        pytest.param("existing-manifest", "manifest path already exists", id="existing-manifest"),
        pytest.param(
            "manifest-in-staged", "manifest path must be outside the staged directory", id="manifest-in-staged"
        ),
        pytest.param("missing-source", "source directory does not exist", id="missing-source"),
        pytest.param("source-equals-staged", "source directory must differ from the staged directory", id="same-dir"),
    ],
)
def test_publish_rejects_paths(tmp_path: Path, case_name: str, error_pattern: str) -> None:
    source_dir = build_source_dir(tmp_path)
    staged_dir = tmp_path / "staged"
    manifest_path = tmp_path / "manifest" / "release.json"
    sentinel: Path | None = None

    if case_name == "non-empty-staged":
        staged_dir.mkdir()
        sentinel = staged_dir / "keep.txt"
        sentinel.write_text("keep", encoding="utf-8")
    elif case_name == "staged-is-file":
        sentinel = staged_dir
        sentinel.write_text("keep", encoding="utf-8")
    elif case_name == "existing-manifest":
        manifest_path.parent.mkdir(parents=True)
        sentinel = manifest_path
        sentinel.write_text("keep", encoding="utf-8")
    elif case_name == "manifest-in-staged":
        manifest_path = staged_dir / "release.json"
    elif case_name == "missing-source":
        source_dir = tmp_path / "missing-source"
    elif case_name == "source-equals-staged":
        empty_dir = tmp_path / "shared"
        empty_dir.mkdir()
        source_dir = empty_dir
        staged_dir = empty_dir

    request = publisher.ReleaseRequest(
        version=VERSION,
        commit=COMMIT,
        staged_dir=staged_dir,
        manifest_path=manifest_path,
        source_dir=source_dir,
    )
    with pytest.raises(publisher.PublishError, match=error_pattern):
        publisher.publish(request)
    if sentinel is not None:
        assert sentinel.read_text(encoding="utf-8") == "keep"


@pytest.mark.parametrize("failure_mode", ("checksum-mismatch", "bad-archive"))
def test_publish_removes_outputs_on_failure(tmp_path: Path, failure_mode: str) -> None:
    source_dir = build_source_dir(tmp_path)
    if failure_mode == "checksum-mismatch":
        (source_dir / "NOTICE").write_bytes(b"corrupted")
    else:
        _write_wrong_version_zip(source_dir / "dma-collector-mysql-linux.zip")
        write_upstream_checksums(source_dir)
    request = make_request(tmp_path, source_dir)
    with pytest.raises(publisher.PublishError):
        publisher.publish(request)
    assert not request.staged_dir.exists()
    assert not request.manifest_path.exists()


@pytest.mark.parametrize(
    ("tamper", "expected_code"),
    [
        pytest.param(False, 0, id="success"),
        pytest.param(True, 1, id="failed-check"),
    ],
)
def test_main_exit_codes(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    tamper: bool,
    expected_code: int,
) -> None:
    source_dir = build_source_dir(tmp_path)
    if tamper:
        (source_dir / "LICENSE").write_bytes(b"tampered")
    staged_dir = tmp_path / "staged"
    manifest_path = tmp_path / "manifest" / "release.json"
    code = publisher.main([
        "--version",
        VERSION,
        "--commit",
        COMMIT,
        "--staged-dir",
        str(staged_dir),
        "--manifest-path",
        str(manifest_path),
        "--source-dir",
        str(source_dir),
    ])
    captured = capsys.readouterr()
    assert code == expected_code
    if expected_code == 0:
        parsed = json.loads(captured.out)
        assert parsed["registry_config"]["github_releases"]["tag"] == "v2.0.0"
    else:
        assert "error:" in captured.err


@pytest.mark.parametrize(
    ("extra_args", "expect_draft", "expect_manifest_file"),
    [
        pytest.param(["--release-mode", "draft"], True, True, id="draft-mode"),
        pytest.param(["--dry-run"], False, False, id="dry-run"),
    ],
)
def test_main_passes_flags(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    extra_args: list[str],
    expect_draft: bool,
    expect_manifest_file: bool,
) -> None:
    source_dir = build_source_dir(tmp_path)
    manifest_path = tmp_path / "manifest" / "release.json"
    code = publisher.main([
        "--version",
        VERSION,
        "--commit",
        COMMIT,
        "--staged-dir",
        str(tmp_path / "staged"),
        "--manifest-path",
        str(manifest_path),
        "--source-dir",
        str(source_dir),
        *extra_args,
    ])
    captured = capsys.readouterr()
    assert code == 0
    parsed = json.loads(captured.out)
    assert parsed["registry_config"]["github_releases"]["is_draft"] is expect_draft
    assert manifest_path.exists() is expect_manifest_file


@pytest.mark.parametrize(
    "omitted_or_invalid",
    [
        pytest.param(["--commit", COMMIT, "--staged-dir", "s", "--manifest-path", "m"], id="missing-version"),
        pytest.param(["--version", VERSION, "--staged-dir", "s", "--manifest-path", "m"], id="missing-commit"),
        pytest.param(["--version", VERSION, "--commit", COMMIT, "--manifest-path", "m"], id="missing-staged-dir"),
        pytest.param(["--version", VERSION, "--commit", COMMIT, "--staged-dir", "s"], id="missing-manifest-path"),
        pytest.param(
            [
                "--version",
                VERSION,
                "--commit",
                COMMIT,
                "--staged-dir",
                "s",
                "--manifest-path",
                "m",
                "--release-mode",
                "prerelease",
            ],
            id="invalid-release-mode",
        ),
    ],
)
def test_main_rejects_arguments(omitted_or_invalid: list[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        publisher.main(omitted_or_invalid)
    assert exc_info.value.code == 2


@pytest.mark.parametrize(
    "pattern",
    [
        r"tools/publish_dma_collectors\.py",
        r"--staged-dir",
        r"--manifest-path",
        r"--release-mode",
        r"--dry-run",
        r"gcloud artifacts versions delete",
        r"gcloud artifacts generic upload",
        r"gcloud storage cp",
        r"projects/305452601764/locations/global/workloadIdentityPools/builders/providers/github",
        r"AR_PROJECT: oss-exit-gate-prod$",
        r"AR_REPOSITORY: database-assessment--githubreleases$",
        r"AR_PACKAGE: database-assessment$",
        r"gs://oss-exit-gate-prod-projects-bucket/database-assessment/githubreleases/manifests$",
        r"release-\$\{DMA_VERSION\}-\$\{GITHUB_RUN_ID\}\.json",
        r"google-github-actions/auth@7c6bc770dae815cd3e89ee6cdf493a5fab2cc093",
        r"google-github-actions/setup-gcloud@aa5489c8933f4cc7a4f7d45035b3b1440c9c10db",
        r"inputs\.dry_run == false && github\.ref == 'refs/heads/main'",
        r"persist-credentials: false",
    ],
)
def test_release_workflow_requires(pattern: str) -> None:
    assert re.search(pattern, read_release_workflow(), re.MULTILINE) is not None


@pytest.mark.parametrize(
    "pattern",
    [
        r"contents:\s*write",
        r"^\s+release:\s*$",
        r"^\s+push:\s*$",
        r"^\s+pull_request",
        r"softprops",
        r"gh release",
        r"api\.github\.com",
        r"GITHUB_TOKEN",
        r"secrets\.",
        r"vars\.",
        r"service_account",
        r"^\s+environment:",
        r"--output-dir",
        r"--notes-file",
    ],
)
def test_release_workflow_forbids(pattern: str) -> None:
    assert re.search(pattern, read_release_workflow(), re.MULTILINE) is None


@pytest.mark.parametrize(
    ("path", "expected", "keys_only"),
    [
        pytest.param((True,), ["workflow_dispatch"], True, id="trigger-keys"),
        pytest.param(
            (True, "workflow_dispatch", "inputs"),
            ["dma_version", "release_mode", "dry_run"],
            True,
            id="input-keys",
        ),
        pytest.param((True, "workflow_dispatch", "inputs", "dma_version", "required"), True, False, id="version-req"),
        pytest.param(
            (True, "workflow_dispatch", "inputs", "release_mode", "options"),
            ["latest", "draft"],
            False,
            id="mode-options",
        ),
        pytest.param((True, "workflow_dispatch", "inputs", "release_mode", "default"), "latest", False, id="mode-def"),
        pytest.param((True, "workflow_dispatch", "inputs", "dry_run", "default"), True, False, id="dry-run-default"),
        pytest.param(("permissions",), {"contents": "read"}, False, id="top-permissions"),
        pytest.param(("jobs",), ["stage", "publish"], True, id="job-keys"),
        pytest.param(("jobs", "stage", "permissions"), {"contents": "read"}, False, id="stage-permissions"),
        pytest.param(
            ("jobs", "publish", "permissions"),
            {"contents": "read", "id-token": "write"},
            False,
            id="publish-permissions",
        ),
        pytest.param(("concurrency",), {"group": "release", "cancel-in-progress": False}, False, id="concurrency"),
    ],
)
def test_release_workflow_structure(path: tuple[object, ...], expected: object, keys_only: bool) -> None:
    value = lookup(load_release_workflow(), path)
    if keys_only:
        assert isinstance(value, dict)
        assert list(value.keys()) == expected
    else:
        assert value == expected
