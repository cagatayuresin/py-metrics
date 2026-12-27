"""Tests for snapshot cloning helpers and test-file discovery."""

import os
from unittest.mock import MagicMock, patch

from app.services import git_service


def test_parse_github_owner_repo():
    owner, repo = git_service.parse_github_owner_repo("https://github.com/pallets/flask.git")
    assert owner == "pallets"
    assert repo == "flask"


def test_clone_directory_name_includes_owner_and_analysis_id():
    name = git_service.clone_directory_name("https://github.com/pallets/flask", 12)
    assert name == "pallets__flask__a12"


def test_clone_directory_name_without_analysis_id():
    name = git_service.clone_directory_name("https://github.com/psf/requests")
    assert name == "psf__requests"


def test_looks_like_commit_sha():
    assert git_service._looks_like_commit_sha("93bf5331a70cd2c77ac3ba43f85c918cae67c69f")
    assert git_service._looks_like_commit_sha("abc1234")
    assert not git_service._looks_like_commit_sha("main")
    assert not git_service._looks_like_commit_sha(None)


def test_discover_skips_test_star_pattern(tmp_path):
    (tmp_path / "app.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "test_app.py").write_text("def test_x():\n    assert True\n", encoding="utf-8")
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "helpers.py").write_text("y = 2\n", encoding="utf-8")

    found = git_service.discover_python_files(
        str(tmp_path),
        skip_tests=True,
        test_patterns=["tests/", "test_*.py", "*_test.py", "conftest.py", "**/tests/**"],
    )
    names = {os.path.basename(p) for p in found}
    assert names == {"app.py"}


def test_discover_keeps_tests_when_disabled(tmp_path):
    (tmp_path / "test_app.py").write_text("x = 1\n", encoding="utf-8")
    found = git_service.discover_python_files(str(tmp_path), skip_tests=False)
    assert len(found) == 1


def test_is_shallow_detects_marker(tmp_path):
    git_dir = tmp_path / ".git"
    git_dir.mkdir()
    assert git_service.is_shallow(str(tmp_path)) is False
    (git_dir / "shallow").write_text("abc\n", encoding="utf-8")
    assert git_service.is_shallow(str(tmp_path)) is True


def test_cleanup_repo_removes_directory(tmp_path):
    target = tmp_path / "clone"
    target.mkdir()
    (target / "file.py").write_text("x=1\n", encoding="utf-8")
    git_service.cleanup_repo(str(target))
    assert not target.exists()


def test_get_repo_size_mb(tmp_path):
    (tmp_path / "a.py").write_bytes(b"x" * 1024)
    size = git_service.get_repo_size_mb(str(tmp_path))
    assert size > 0


@patch("app.services.git_service.git.Repo.clone_from")
def test_clone_repo_uses_isolated_path(mock_clone, tmp_path):
    repo = MagicMock()
    repo.head.commit.hexsha = "a" * 40
    repo.head.is_detached = False
    repo.active_branch.name = "main"
    mock_clone.return_value = repo

    result = git_service.clone_repo(
        "https://github.com/pallets/flask",
        str(tmp_path),
        "main",
        analysis_id=7,
    )
    assert result["path"].endswith("pallets__flask__a7")
    mock_clone.assert_called_once()
    kwargs = mock_clone.call_args.kwargs
    assert kwargs["depth"] == 1
    assert kwargs["single_branch"] is True


@patch("app.services.git_service._fetch_commit_snapshot")
def test_clone_repo_sha_uses_snapshot_fetch(mock_fetch, tmp_path):
    repo = MagicMock()
    repo.head.commit.hexsha = "b" * 40
    repo.head.is_detached = True
    mock_fetch.return_value = repo

    sha = "93bf5331a70cd2c77ac3ba43f85c918cae67c69f"
    result = git_service.clone_repo(
        "https://github.com/pallets/flask",
        str(tmp_path),
        sha,
        shallow=True,
        analysis_id=3,
    )
    mock_fetch.assert_called_once()
    assert result["commit_hash"] == "b" * 40
    assert result["shallow"] is True


@patch("app.services.git_service.git.Repo.clone_from")
def test_clone_repo_retries_after_cleanup(mock_clone, tmp_path):
    repo = MagicMock()
    repo.head.commit.hexsha = "c" * 40
    repo.head.is_detached = False
    repo.active_branch.name = "master"
    mock_clone.side_effect = [git_service.git.exc.GitCommandError("clone", 1), repo]

    result = git_service.clone_repo(
        "https://github.com/pallets/flask",
        str(tmp_path),
        "main",
        analysis_id=1,
    )
    assert mock_clone.call_count == 2
    assert result["branch"] == "master"


def test_fetch_github_repo_size_mb_parses_payload():
    payload = b'{"size": 2048}'

    class _Resp:
        def read(self):
            return payload

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    with patch("app.services.git_service.urllib.request.urlopen", return_value=_Resp()):
        size = git_service.fetch_github_repo_size_mb("https://github.com/pallets/flask")
    assert size == 2.0


def test_fetch_github_repo_size_mb_returns_none_on_error():
    with patch("app.services.git_service.urllib.request.urlopen", side_effect=OSError("offline")):
        assert git_service.fetch_github_repo_size_mb("https://github.com/pallets/flask") is None
