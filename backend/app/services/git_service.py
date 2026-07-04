"""
Git history metrics extraction using PyDriller.
Extracts per-file process metrics from git log.
"""
import os
import re
import shutil
import logging
from datetime import datetime, timezone
from collections import defaultdict

import git
from pydriller import Repository

logger = logging.getLogger(__name__)


_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")


def _looks_like_commit_sha(ref: str | None) -> bool:
    return bool(ref and _SHA_RE.fullmatch(ref.strip()))


def clone_repo(
    url: str,
    dest_dir: str,
    branch: str = "main",
    *,
    shallow: bool = True,
    depth: int = 1,
) -> dict:
    """Clone a GitHub repository and check out a branch, tag, or commit.

    Parameters
    ----------
    branch :
        Branch, tag, or commit-like ref to analyze. Kept as ``branch`` for API
        compatibility with the original implementation.
    shallow :
        When True, pass ``--depth`` to git. Drops the entire git history,
        which leaves PyDriller-derived git-history metrics empty but saves a
        large amount of time and disk space on big repos. Defaults to True.
    depth :
        How many commits to fetch when ``shallow`` is True. ``1`` is the
        cheapest option; bump this if you need a small slice of history for
        partial git metrics.
    """
    repo_name = url.rstrip("/").split("/")[-1].replace(".git", "")
    clone_path = os.path.join(dest_dir, repo_name)

    # Clean up any leftover checkout from a previous run.
    if os.path.exists(clone_path):
        shutil.rmtree(clone_path)

    requested_ref = (branch or "main").strip()
    exact_commit = _looks_like_commit_sha(requested_ref)

    clone_kwargs: dict = {}
    if requested_ref and not exact_commit:
        clone_kwargs["branch"] = requested_ref

    # Git cannot reliably clone an arbitrary SHA directly with --depth 1. For
    # exact commits, keep history available so checkout either succeeds or
    # fails honestly with a clear Git error.
    effective_shallow = shallow and not exact_commit
    if effective_shallow:
        clone_kwargs["depth"] = max(1, int(depth))
        # Don't pull other branches' history either.
        clone_kwargs["single_branch"] = True

    logger.info(
        "Cloning %s (ref=%s, shallow=%s, depth=%s) to %s",
        url, requested_ref, effective_shallow, clone_kwargs.get("depth"), clone_path,
    )

    try:
        repo = git.Repo.clone_from(url, clone_path, **clone_kwargs)
    except git.exc.GitCommandError:
        # Ref may be unknown as a branch/tag (main vs master, or an exact SHA).
        # Retry on the repository default branch, then checkout the requested
        # ref below if Git can resolve it locally.
        logger.info("Ref '%s' not found as branch/tag, cloning default branch instead.", requested_ref)
        clone_kwargs.pop("branch", None)
        repo = git.Repo.clone_from(url, clone_path, **clone_kwargs)

    if exact_commit:
        repo.git.checkout(requested_ref)

    commit_hash = repo.head.commit.hexsha
    actual_branch = repo.active_branch.name if not repo.head.is_detached else requested_ref

    return {
        "path": clone_path,
        "commit_hash": commit_hash,
        "branch": actual_branch,
        "repo_name": repo_name,
        "shallow": effective_shallow,
    }


def get_repo_size_mb(repo_path: str) -> float:
    """Get total size of repo in MB."""
    total = 0
    for dirpath, dirnames, filenames in os.walk(repo_path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            if os.path.isfile(fp):
                total += os.path.getsize(fp)
    return total / (1024 * 1024)


def discover_python_files(
    repo_path: str,
    skip_tests: bool = True,
    max_files: int = 5000,
    test_patterns: list[str] = None,
) -> list[str]:
    """
    Discover all Python files in the repository.
    Returns list of absolute file paths.
    """
    if test_patterns is None:
        test_patterns = ["tests/", "test/", "test_", "_test.py", "conftest.py"]

    py_files = []
    for root, dirs, files in os.walk(repo_path):
        # Skip hidden directories and __pycache__
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]

        for f in files:
            if not f.endswith(".py"):
                continue

            filepath = os.path.join(root, f)
            rel_path = os.path.relpath(filepath, repo_path)

            # Skip test files if configured
            if skip_tests:
                skip = False
                for pattern in test_patterns:
                    if pattern.endswith("/"):
                        if pattern.rstrip("/") in rel_path.replace("\\", "/").split("/"):
                            skip = True
                            break
                    elif pattern.startswith("*"):
                        if rel_path.endswith(pattern.lstrip("*")):
                            skip = True
                            break
                    elif f.startswith(pattern) or f == pattern:
                        skip = True
                        break
                if skip:
                    continue

            py_files.append(filepath)

            if len(py_files) >= max_files:
                logger.warning(f"File limit reached ({max_files}). Truncating.")
                return py_files

    return py_files


def is_shallow(repo_path: str) -> bool:
    """Return True when the repository was cloned with ``--depth``."""
    return os.path.exists(os.path.join(repo_path, ".git", "shallow"))


def extract_git_metrics(repo_path: str, py_files: list[str]) -> dict[str, dict]:
    """
    Extract git history metrics for each Python file using PyDriller.
    Returns dict mapping relative_path -> metrics dict. Returns an empty dict
    when the repository was cloned shallowly (history is unavailable).
    """
    if is_shallow(repo_path):
        logger.info("Skipping git metrics: %s is a shallow clone.", repo_path)
        return {}

    logger.info(f"Extracting git metrics from {repo_path}")

    # Build per-file stats
    file_stats = defaultdict(lambda: {
        "first_commit_date": None,
        "last_commit_date": None,
        "revisions": 0,
        "authors": set(),
        "total_added": 0,
        "total_deleted": 0,
        "change_count": 0,
    })

    # Get set of relative paths we care about
    rel_paths = set()
    for fp in py_files:
        rel = os.path.relpath(fp, repo_path).replace("\\", "/")
        rel_paths.add(rel)

    try:
        for commit in Repository(repo_path).traverse_commits():
            commit_date = commit.committer_date

            for mod_file in commit.modified_files:
                # PyDriller uses new_path or old_path
                fpath = mod_file.new_path or mod_file.old_path
                if not fpath or fpath not in rel_paths:
                    continue

                stats = file_stats[fpath]
                stats["revisions"] += 1
                stats["authors"].add(commit.author.name)
                stats["total_added"] += mod_file.added_lines or 0
                stats["total_deleted"] += mod_file.deleted_lines or 0
                stats["change_count"] += 1



                if stats["first_commit_date"] is None or commit_date < stats["first_commit_date"]:
                    stats["first_commit_date"] = commit_date
                if stats["last_commit_date"] is None or commit_date > stats["last_commit_date"]:
                    stats["last_commit_date"] = commit_date

    except Exception as e:
        logger.error(f"Git metrics extraction error: {e}")

    # Convert to final metrics dict
    now = datetime.now(timezone.utc)
    result = {}

    for rel_path, stats in file_stats.items():
        age_days = 0
        if stats["first_commit_date"]:
            first = stats["first_commit_date"]
            if first.tzinfo is None:
                first = first.replace(tzinfo=timezone.utc)
            age_days = (now - first).days

        revisions = stats["revisions"]
        avg_added = stats["total_added"] / revisions if revisions > 0 else 0
        avg_deleted = stats["total_deleted"] / revisions if revisions > 0 else 0

        result[rel_path] = {
            "age_days": age_days,
            "revisions": revisions,
            "authors": len(stats["authors"]),
            "avg_loc_added": round(avg_added, 2),
            "avg_loc_deleted": round(avg_deleted, 2),
        }

    return result


def cleanup_repo(repo_path: str):
    """Remove cloned repository directory."""
    try:
        if os.path.exists(repo_path):
            shutil.rmtree(repo_path, ignore_errors=True)
            logger.info(f"Cleaned up: {repo_path}")
    except Exception as e:
        logger.warning(f"Cleanup failed: {e}")
