"""
Git snapshot cloning.

Default analysis clones only the requested snapshot (`--depth 1`). Commit SHAs
are fetched with a depth-1 fetch so Raspberry Pi runs do not download history.
"""

from __future__ import annotations

import fnmatch
import json
import logging
import os
import re
import shutil
import urllib.error
import urllib.request
from urllib.parse import urlparse

import git

logger = logging.getLogger(__name__)

_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _looks_like_commit_sha(ref: str | None) -> bool:
    return bool(ref and _SHA_RE.fullmatch(ref.strip()))


def parse_github_owner_repo(url: str) -> tuple[str, str]:
    """Return ``(owner, repo)`` from a public GitHub URL."""
    parsed = urlparse(url.strip())
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        raise ValueError(f"Cannot parse GitHub owner/repo from URL: {url}")
    owner = parts[0]
    repo = parts[1]
    if repo.endswith(".git"):
        repo = repo[:-4]
    return owner, repo


def clone_directory_name(url: str, analysis_id: int | None = None) -> str:
    """Build an isolated clone directory name: ``owner__repo__a{id}``."""
    owner, repo = parse_github_owner_repo(url)
    owner_slug = _SAFE_NAME_RE.sub("-", owner).strip("-") or "owner"
    repo_slug = _SAFE_NAME_RE.sub("-", repo).strip("-") or "repo"
    if analysis_id is None:
        return f"{owner_slug}__{repo_slug}"
    return f"{owner_slug}__{repo_slug}__a{int(analysis_id)}"


def _reset_clone_path(clone_path: str) -> None:
    if os.path.exists(clone_path):
        shutil.rmtree(clone_path)


def _fetch_commit_snapshot(url: str, clone_path: str, sha: str, depth: int) -> git.Repo:
    """Fetch a single commit without downloading repository history."""
    os.makedirs(clone_path, exist_ok=True)
    repo = git.Repo.init(clone_path)
    repo.git.remote("add", "origin", url)
    repo.git.fetch("--depth", str(max(1, int(depth))), "origin", sha)
    repo.git.checkout("--detach", "FETCH_HEAD")
    return repo


def clone_repo(
    url: str,
    dest_dir: str,
    branch: str = "main",
    *,
    shallow: bool = True,
    depth: int = 1,
    analysis_id: int | None = None,
    clone_name: str | None = None,
) -> dict:
    """Clone a GitHub repository snapshot and check out a branch, tag, or commit.

    Parameters
    ----------
    branch :
        Branch, tag, or commit-like ref to analyze. Kept as ``branch`` for API
        compatibility with the original implementation.
    shallow :
        When True, fetch only the requested snapshot. Git-history metrics stay
        empty, but clone time and disk use drop sharply.
    depth :
        Depth passed to shallow clone/fetch. ``1`` is the snapshot default.
    analysis_id :
        When set, the destination directory includes the analysis id so two
        workers never share a checkout.
    clone_name :
        Optional explicit destination directory name.
    """
    repo_name = parse_github_owner_repo(url)[1]
    dest_name = clone_name or clone_directory_name(url, analysis_id)
    clone_path = os.path.join(dest_dir, dest_name)
    _reset_clone_path(clone_path)

    requested_ref = (branch or "main").strip()
    exact_commit = _looks_like_commit_sha(requested_ref)
    effective_shallow = bool(shallow)
    clone_kwargs: dict = {}

    logger.info(
        "Cloning %s (ref=%s, shallow=%s, depth=%s) to %s",
        url,
        requested_ref,
        effective_shallow,
        depth if effective_shallow else None,
        clone_path,
    )

    try:
        if exact_commit and effective_shallow:
            repo = _fetch_commit_snapshot(url, clone_path, requested_ref, depth)
        else:
            if requested_ref and not exact_commit:
                clone_kwargs["branch"] = requested_ref
            if effective_shallow:
                clone_kwargs["depth"] = max(1, int(depth))
                clone_kwargs["single_branch"] = True
            elif requested_ref and not exact_commit:
                clone_kwargs["single_branch"] = True
            try:
                repo = git.Repo.clone_from(url, clone_path, **clone_kwargs)
            except git.exc.GitCommandError:
                logger.info(
                    "Ref '%s' not found as branch/tag, cloning default branch instead.",
                    requested_ref,
                )
                _reset_clone_path(clone_path)
                clone_kwargs.pop("branch", None)
                repo = git.Repo.clone_from(url, clone_path, **clone_kwargs)
                if requested_ref and not exact_commit:
                    try:
                        repo.git.checkout(requested_ref)
                    except git.exc.GitCommandError:
                        logger.info(
                            "Requested ref '%s' is still unavailable; analyzing default branch.",
                            requested_ref,
                        )
            if exact_commit:
                repo.git.checkout(requested_ref)
    except Exception:
        _reset_clone_path(clone_path)
        raise

    commit_hash = repo.head.commit.hexsha
    actual_branch = repo.active_branch.name if not repo.head.is_detached else requested_ref

    return {
        "path": clone_path,
        "commit_hash": commit_hash,
        "branch": actual_branch,
        "repo_name": repo_name,
        "shallow": effective_shallow,
    }


def fetch_github_repo_size_mb(url: str, timeout: int = 15) -> float | None:
    """Return GitHub's reported repository size in MB, or ``None`` on failure.

    GitHub reports ``size`` in kilobytes. This is a pre-clone guard; the
    post-clone working-tree check still runs afterwards.
    """
    try:
        owner, repo = parse_github_owner_repo(url)
    except ValueError:
        return None

    request = urllib.request.Request(
        f"https://api.github.com/repos/{owner}/{repo}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "py-metrics",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310  # nosec B310
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        logger.info("GitHub size lookup failed for %s: %s", url, exc)
        return None

    size_kb = payload.get("size")
    if not isinstance(size_kb, int | float):
        return None
    return float(size_kb) / 1024.0


def get_repo_size_mb(repo_path: str) -> float:
    """Get total size of repo in MB."""
    total = 0
    for dirpath, _dirnames, filenames in os.walk(repo_path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            if os.path.isfile(fp):
                total += os.path.getsize(fp)
    return total / (1024 * 1024)


def _matches_test_pattern(rel_path: str, filename: str, pattern: str) -> bool:
    """Return True when a discovered file matches a skip pattern."""
    rel = rel_path.replace("\\", "/")
    parts = rel.split("/")
    if pattern.endswith("/"):
        return pattern.rstrip("/") in parts
    if pattern.startswith("**/") and pattern.endswith("/**"):
        return pattern[3:-3] in parts
    if any(ch in pattern for ch in "*?[]"):
        return fnmatch.fnmatch(filename, pattern) or fnmatch.fnmatch(rel, pattern)
    return filename == pattern or filename.startswith(pattern)


def discover_python_files(
    repo_path: str,
    skip_tests: bool = True,
    max_files: int = 5000,
    test_patterns: list[str] | None = None,
) -> list[str]:
    """
    Discover all Python files in the repository.
    Returns list of absolute file paths.
    """
    if test_patterns is None:
        test_patterns = ["tests/", "test/", "test_*.py", "*_test.py", "conftest.py"]

    py_files = []
    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]

        for f in files:
            if not f.endswith(".py"):
                continue

            filepath = os.path.join(root, f)
            rel_path = os.path.relpath(filepath, repo_path)

            if skip_tests and any(
                _matches_test_pattern(rel_path, f, pattern) for pattern in test_patterns
            ):
                continue

            py_files.append(filepath)

            if len(py_files) >= max_files:
                logger.warning("File limit reached (%s). Truncating.", max_files)
                return py_files

    return py_files


def is_shallow(repo_path: str) -> bool:
    """Return True when the repository was cloned with ``--depth``."""
    return os.path.exists(os.path.join(repo_path, ".git", "shallow"))


def cleanup_repo(repo_path: str):
    """Remove cloned repository directory."""
    try:
        if repo_path and os.path.exists(repo_path):
            shutil.rmtree(repo_path, ignore_errors=True)
            logger.info("Cleaned up: %s", repo_path)
    except Exception as e:
        logger.warning("Cleanup failed: %s", e)
