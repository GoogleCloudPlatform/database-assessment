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
"""Stage verified DMA collector release assets and OSS Exit Gate manifests."""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

BASE_URL = "https://dl.google.com/database-migration-accelerator/releases"
ENGINES: tuple[str, ...] = (
    "databricks",
    "db2",
    "mongodb",
    "mssql",
    "mysql",
    "oracle",
    "postgres",
    "sybase",
)
PLATFORMS: tuple[str, ...] = ("linux", "windows")
COLLECTOR_ARCHIVES: tuple[str, ...] = tuple(
    f"dma-collector-{engine}-{platform}.zip" for engine in ENGINES for platform in PLATFORMS
)
NOTICE_FILES: tuple[str, ...] = ("LICENSE", "NOTICE")
ALLOWED_ASSETS: tuple[str, ...] = COLLECTOR_ARCHIVES + NOTICE_FILES
CHECKSUM_FILE = "SHA256SUMS"
CHANGELOG_FILE = "EXIT_GATE_CHANGELOG"
STAGED_FILES: tuple[str, ...] = (*ALLOWED_ASSETS, CHECKSUM_FILE, CHANGELOG_FILE)
FORBIDDEN_PATTERNS: tuple[str, ...] = (
    "dma-*.whl",
    "dma-x86_64-linux-gnu",
    "dma-aarch64-linux-gnu",
    "dma-image-*.tar.gz",
    "dma-deploy-kit-*.zip",
    "dma-third-party-source-*.tar.gz",
    "sbom.spdx.json",
    "THIRD_PARTY_NOTICES.txt",
    "CHANGELOG.md",
)
ALLOWED_LINK_HOSTS: tuple[str, ...] = (
    "dl.google.com",
    "github.com",
    "googlecloudplatform.github.io",
    "cloud.google.com",
)
PACKAGE_NAME = "database-assessment"
RELEASE_MODES: tuple[str, ...] = ("latest", "draft")
VERSION_PATTERN = re.compile(r"\d+\.\d+\.\d+")
COMMIT_PATTERN = re.compile(r"[0-9a-f]{40}")
CHECKSUM_LINE_PATTERN = re.compile(r"([0-9a-fA-F]{64})[ \t]+\*?(\S.*)")
LINK_PATTERN = re.compile(r"https?://[^\s<>()\[\]\"'`]+")
FETCH_TIMEOUT_SECONDS = 60.0
RELEASE_NOTES_TEMPLATE = """# DMA Collectors v{version}

Standalone DMA collector archives for Databricks, IBM Db2, MongoDB, SQL Server, MySQL, Oracle, PostgreSQL, and SAP ASE. Each engine has one archive for Linux and one for Windows.

## Download

Pick the archive for your database engine and operating system from the files below. The same files are served from https://dl.google.com/database-migration-accelerator/releases/{version}/

## Verify

Download `SHA256SUMS` into the same folder as the archives, then run:

```
sha256sum --check --ignore-missing SHA256SUMS
```

## Checksums

```
{checksums}
```
"""


class PublishError(Exception):
    """A release check failed."""


@dataclass(frozen=True)
class ReleaseRequest:
    """Inputs for one staged release."""

    version: str
    commit: str
    staged_dir: Path
    manifest_path: Path
    release_mode: str = "latest"
    source_dir: Path | None = None
    dry_run: bool = False


def asset_url(version: str, name: str) -> str:
    """Return the download address for one release file."""
    return f"{BASE_URL}/{version}/{name}"


def fetch_bytes(url: str, timeout: float = FETCH_TIMEOUT_SECONDS) -> bytes:
    """Download one https address and return its bytes."""
    scheme = urllib.parse.urlsplit(url).scheme
    if scheme != "https":
        msg = f"unsupported address scheme: {scheme}"
        raise PublishError(msg)
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            final_scheme = urllib.parse.urlsplit(response.geturl()).scheme
            if final_scheme != "https":
                msg = f"unsupported address scheme: {final_scheme}"
                raise PublishError(msg)
            return bytes(response.read())
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        msg = f"download failed: {url}: {exc}"
        raise PublishError(msg) from exc


def read_asset(request: ReleaseRequest, name: str) -> bytes:
    """Return one upstream file from the source directory or the download host."""
    if request.source_dir is not None:
        try:
            return (request.source_dir / name).read_bytes()
        except OSError as exc:
            msg = f"cannot read source file: {name}"
            raise PublishError(msg) from exc
    return fetch_bytes(asset_url(request.version, name))


def sha256_hex(data: bytes) -> str:
    """Return the lowercase SHA-256 hex digest."""
    return hashlib.sha256(data).hexdigest()


def parse_checksums(text: str) -> dict[str, str]:
    """Parse sha256sum output into a name-to-digest mapping."""
    parsed: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = CHECKSUM_LINE_PATTERN.fullmatch(line)
        if match is None:
            msg = f"malformed checksum line: {line}"
            raise PublishError(msg)
        digest = match.group(1).lower()
        name = match.group(2).removeprefix("./").strip()
        if not name:
            msg = f"malformed checksum line: {line}"
            raise PublishError(msg)
        if name in parsed and parsed[name] != digest:
            msg = f"conflicting checksums for {name}"
            raise PublishError(msg)
        parsed[name] = digest
    return parsed


def filter_checksums(upstream: dict[str, str]) -> dict[str, str]:
    """Keep only the allowlisted names, in allowlist order."""
    missing = [name for name in ALLOWED_ASSETS if name not in upstream]
    if missing:
        msg = f"missing from upstream SHA256SUMS: {', '.join(missing)}"
        raise PublishError(msg)
    return {name: upstream[name] for name in ALLOWED_ASSETS}


def format_checksums(checksums: dict[str, str]) -> str:
    """Render a name-to-digest mapping as sha256sum text."""
    return "".join(f"{digest}  {name}\n" for name, digest in checksums.items())


def check_archive(path: Path, version: str) -> None:
    """Confirm one collector ZIP is readable and labelled with the version."""
    try:
        version_text = _read_archive_version(path)
    except zipfile.BadZipFile as exc:
        msg = f"not a readable ZIP: {path.name}"
        raise PublishError(msg) from exc

    expected_line = f"version={version}"
    if not any(line.strip() == expected_line for line in version_text.splitlines()):
        msg = f"VERSION.txt in {path.name} does not carry {expected_line}"
        raise PublishError(msg)


def find_forbidden(names: Iterable[str]) -> list[str]:
    """Return the names that match a forbidden server-artifact pattern."""
    return [name for name in names if any(fnmatch.fnmatchcase(name, pattern) for pattern in FORBIDDEN_PATTERNS)]


def check_staged_directory(staged_dir: Path, expected: Iterable[str]) -> None:
    """Confirm the directory holds exactly the expected, permitted names."""
    if not staged_dir.exists():
        msg = f"staged directory does not exist: {staged_dir}"
        raise PublishError(msg)
    expected_tuple = tuple(expected)
    entries = sorted(staged_dir.iterdir(), key=lambda entry: entry.name)
    names = [entry.name for entry in entries]
    forbidden = find_forbidden(names)
    if forbidden:
        msg = f"forbidden files: {', '.join(forbidden)}"
        raise PublishError(msg)
    expected_set = set(expected_tuple)
    unexpected = sorted(name for name in names if name not in expected_set)
    if unexpected:
        msg = f"unexpected files in staged directory: {', '.join(unexpected)}"
        raise PublishError(msg)
    present_set = set(names)
    missing = [name for name in expected_tuple if name not in present_set]
    if missing:
        msg = f"missing from staged directory: {', '.join(missing)}"
        raise PublishError(msg)
    for entry in entries:
        if entry.is_symlink() or not entry.is_file():
            msg = f"not a regular file: {entry.name}"
            raise PublishError(msg)


def stage_assets(request: ReleaseRequest) -> dict[str, str]:
    """Read, check, and write the 18 release files and SHA256SUMS."""
    raw_checksums = read_asset(request, CHECKSUM_FILE)
    try:
        checksum_text = raw_checksums.decode("utf-8")
    except UnicodeDecodeError as exc:
        msg = "upstream SHA256SUMS is not UTF-8"
        raise PublishError(msg) from exc
    filtered = filter_checksums(parse_checksums(checksum_text))
    request.staged_dir.mkdir(parents=True, exist_ok=True)
    for name in ALLOWED_ASSETS:
        payload = read_asset(request, name)
        actual = sha256_hex(payload)
        expected = filtered[name]
        if actual != expected:
            msg = f"checksum mismatch for {name}: expected {expected}, got {actual}"
            raise PublishError(msg)
        target = request.staged_dir / name
        target.write_bytes(payload)
        if name.endswith(".zip"):
            try:
                check_archive(target, request.version)
            except PublishError:
                target.unlink(missing_ok=True)
                raise
    (request.staged_dir / CHECKSUM_FILE).write_text(format_checksums(filtered), encoding="utf-8", newline="\n")
    return filtered


def render_release_notes(version: str, checksums: dict[str, str]) -> str:
    """Render the release body from the fixed template."""
    return RELEASE_NOTES_TEMPLATE.format(version=version, checksums=format_checksums(checksums).rstrip("\n"))


def check_release_notes(text: str) -> None:
    """Fail when the release body links to a host outside the public allowlist."""
    for match in LINK_PATTERN.finditer(text):
        url = match.group(0)
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != "https":
            msg = f"insecure link in release notes: {url}"
            raise PublishError(msg)
        host = (parsed.hostname or "").lower()
        if host not in ALLOWED_LINK_HOSTS:
            msg = f"link host not allowed in release notes: {host}"
            raise PublishError(msg)


def build_manifest(version: str, commit: str, release_mode: str) -> dict[str, object]:
    """Return the publishing manifest for one release."""
    if release_mode not in RELEASE_MODES:
        msg = f"invalid release mode: {release_mode}"
        raise PublishError(msg)
    return {
        "publish_all": False,
        "publishing_groups": [
            {
                "packages": [
                    {
                        "name": PACKAGE_NAME,
                        "version": version,
                    }
                ]
            }
        ],
        "registry_config": {
            "github_releases": {
                "name": f"DMA Collectors v{version}",
                "tag": f"v{version}",
                "commit": commit,
                "is_latest": release_mode == "latest",
                "is_draft": release_mode == "draft",
                "is_prerelease": False,
            }
        },
    }


def publish(request: ReleaseRequest) -> dict[str, object]:
    """Stage a complete release, write the manifest unless dry_run, and return it."""
    if VERSION_PATTERN.fullmatch(request.version) is None:
        msg = f"invalid version: {request.version}"
        raise PublishError(msg)
    if COMMIT_PATTERN.fullmatch(request.commit) is None:
        msg = f"invalid commit: {request.commit}"
        raise PublishError(msg)
    if request.release_mode not in RELEASE_MODES:
        msg = f"invalid release mode: {request.release_mode}"
        raise PublishError(msg)

    if request.staged_dir.exists():
        if not request.staged_dir.is_dir():
            msg = f"staged directory is not a directory: {request.staged_dir}"
            raise PublishError(msg)
        if any(request.staged_dir.iterdir()):
            msg = f"staged directory is not empty: {request.staged_dir}"
            raise PublishError(msg)
    if request.manifest_path.exists():
        msg = f"manifest path already exists: {request.manifest_path}"
        raise PublishError(msg)
    staged_resolved = request.staged_dir.resolve()
    manifest_resolved = request.manifest_path.resolve()
    if manifest_resolved == staged_resolved or staged_resolved in manifest_resolved.parents:
        msg = f"manifest path must be outside the staged directory: {request.manifest_path}"
        raise PublishError(msg)
    if request.source_dir is not None:
        if not request.source_dir.is_dir():
            msg = f"source directory does not exist: {request.source_dir}"
            raise PublishError(msg)
        if request.source_dir.resolve() == staged_resolved:
            msg = "source directory must differ from the staged directory"
            raise PublishError(msg)

    try:
        manifest = _write_staged_release(request)
    except PublishError:
        shutil.rmtree(request.staged_dir, ignore_errors=True)
        request.manifest_path.unlink(missing_ok=True)
        raise
    except OSError as exc:
        shutil.rmtree(request.staged_dir, ignore_errors=True)
        request.manifest_path.unlink(missing_ok=True)
        msg = f"staging failed: {exc}"
        raise PublishError(msg) from exc
    return manifest


def build_parser() -> argparse.ArgumentParser:
    """Return the command-line parser."""
    parser = argparse.ArgumentParser(
        prog="publish_dma_collectors",
        description="Stage verified DMA collector archives and generate an OSS Exit Gate publishing manifest.",
    )
    parser.add_argument("--version", required=True, type=str, help="DMA version to stage, for example 2.0.0.")
    parser.add_argument("--commit", required=True, type=str, help="40-character lowercase commit SHA to tag.")
    parser.add_argument("--staged-dir", required=True, type=Path, help="Empty or non-existent staging directory.")
    parser.add_argument(
        "--manifest-path",
        required=True,
        type=Path,
        help="Output path for the publishing manifest, outside the staged directory.",
    )
    parser.add_argument(
        "--release-mode",
        default="latest",
        choices=RELEASE_MODES,
        help="Release mode: latest or draft.",
    )
    parser.add_argument(
        "--source-dir",
        default=None,
        type=Path,
        help="Local directory with upstream SHA256SUMS and release assets.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Stage and verify files, print the manifest, and skip writing the manifest file.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the publisher from the command line and return the exit code."""
    args = build_parser().parse_args(argv)
    request = ReleaseRequest(
        version=args.version,
        commit=args.commit,
        staged_dir=args.staged_dir,
        manifest_path=args.manifest_path,
        release_mode=args.release_mode,
        source_dir=args.source_dir,
        dry_run=args.dry_run,
    )
    try:
        manifest = publish(request)
    except PublishError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(manifest, indent=2))
    return 0


def _read_archive_version(path: Path) -> str:
    """Validate archive members and return decoded VERSION.txt content."""
    with zipfile.ZipFile(path) as archive:
        corrupt_member = archive.testzip()
        if corrupt_member is not None:
            msg = f"corrupt member in {path.name}: {corrupt_member}"
            raise PublishError(msg)
        members = set(archive.namelist())
        if "VERSION.txt" not in members:
            msg = f"VERSION.txt missing from {path.name}"
            raise PublishError(msg)
        if "LICENSE" not in members:
            msg = f"LICENSE missing from {path.name}"
            raise PublishError(msg)
        raw_version = archive.read("VERSION.txt")
    try:
        return raw_version.decode("utf-8")
    except UnicodeDecodeError as exc:
        msg = f"VERSION.txt in {path.name} is not UTF-8"
        raise PublishError(msg) from exc


def _write_staged_release(request: ReleaseRequest) -> dict[str, object]:
    """Stage assets, release notes, directory checks, and optional manifest."""
    checksums = stage_assets(request)
    notes = render_release_notes(request.version, checksums)
    check_release_notes(notes)
    (request.staged_dir / CHANGELOG_FILE).write_text(notes, encoding="utf-8", newline="\n")
    check_staged_directory(request.staged_dir, STAGED_FILES)
    manifest = build_manifest(request.version, request.commit, request.release_mode)
    if not request.dry_run:
        request.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        request.manifest_path.write_text(
            f"{json.dumps(manifest, indent=2)}\n",
            encoding="utf-8",
            newline="\n",
        )
    return manifest


if __name__ == "__main__":
    sys.exit(main())
