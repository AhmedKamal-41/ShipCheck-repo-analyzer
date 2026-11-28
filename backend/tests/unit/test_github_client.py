"""Unit tests for GitHub client URL parsing and error handling."""

import json
import logging
from unittest.mock import patch

import pytest
import requests

from app.services import github_client
from app.services.github_client import (
    InvalidRepoUrlError,
    RepoNotFoundError,
    GitHubRateLimitError,
    GitHubAPIError,
    _parse_repo_url,
    fetch_repo,
    parse_repo_url,
)


def test_parse_repo_url_valid():
    """Test valid GitHub URL parsing."""
    owner, name = _parse_repo_url("https://github.com/owner/repo")
    assert owner == "owner"
    assert name == "repo"


def test_parse_repo_url_with_git_suffix():
    """Test URL with .git suffix."""
    owner, name = _parse_repo_url("https://github.com/owner/repo.git")
    assert owner == "owner"
    assert name == "repo"


def test_parse_repo_url_with_trailing_slash():
    """Test URL with trailing slash."""
    owner, name = _parse_repo_url("https://github.com/owner/repo/")
    assert owner == "owner"
    assert name == "repo"


def test_parse_repo_url_empty():
    """Test empty URL raises error."""
    with pytest.raises(InvalidRepoUrlError, match="URL is required"):
        _parse_repo_url("")


def test_parse_repo_url_non_github():
    """Test non-GitHub URL raises error."""
    with pytest.raises(InvalidRepoUrlError, match="github.com"):
        _parse_repo_url("https://gitlab.com/owner/repo")


def test_parse_repo_url_no_scheme():
    """Test URL without http/https raises error."""
    with pytest.raises(InvalidRepoUrlError, match="http or https"):
        _parse_repo_url("github.com/owner/repo")


def test_parse_repo_url_incomplete():
    """Test URL without owner/repo raises error."""
    with pytest.raises(InvalidRepoUrlError):
        _parse_repo_url("https://github.com/owner")


def test_parse_repo_url_whitespace():
    """Test URL with whitespace is trimmed."""
    owner, name = _parse_repo_url("  https://github.com/owner/repo  ")
    assert owner == "owner"
    assert name == "repo"


def test_parse_repo_url_public_returns_dict():
    """Test public parse_repo_url returns dict with owner, repo, ref optional."""
    out = parse_repo_url("https://github.com/owner/repo")
    assert out["owner"] == "owner"
    assert out["repo"] == "repo"
    assert out.get("ref") is None


def test_parse_repo_url_with_tree_ref():
    """Test parse_repo_url extracts ref from .../tree/branch."""
    out = parse_repo_url("https://github.com/owner/repo/tree/main")
    assert out["owner"] == "owner"
    assert out["repo"] == "repo"
    assert out.get("ref") == "main"


def test_parse_repo_url_with_blob_ref():
    """Test parse_repo_url extracts ref from .../blob/branch/path."""
    out = parse_repo_url("https://github.com/owner/repo/blob/develop/src/foo.py")
    assert out["owner"] == "owner"
    assert out["repo"] == "repo"
    assert out.get("ref") == "develop"


@patch("app.services.github_client._fetch_repo_impl")
def test_fetch_repo_success(mock_fetch):
    """Test successful repo fetch."""
    mock_fetch.return_value = {
        "owner": "test",
        "name": "repo",
        "default_branch": "main",
        "key_files": [],
        "workflows": [],
        "test_folders_detected": [],
    }
    result = fetch_repo("https://github.com/test/repo")
    assert result["owner"] == "test"
    assert result["name"] == "repo"


@patch("app.services.github_client._parse_repo_url")
def test_fetch_repo_invalid_url(mock_parse):
    """Test invalid URL raises error."""
    mock_parse.side_effect = InvalidRepoUrlError("Invalid URL")
    with pytest.raises(InvalidRepoUrlError):
        fetch_repo("invalid-url")


@patch("app.services.github_client._fetch_repo_impl")
def test_fetch_repo_not_found(mock_fetch):
    """Test 404 raises RepoNotFoundError."""
    mock_fetch.side_effect = RepoNotFoundError("Repository not found")
    with pytest.raises(RepoNotFoundError):
        fetch_repo("https://github.com/nonexistent/repo")


@patch("app.services.github_client._fetch_repo_impl")
def test_fetch_repo_rate_limit(mock_fetch):
    """Test rate limit raises GitHubRateLimitError."""
    mock_fetch.side_effect = GitHubRateLimitError("Rate limit exceeded", retry_after=60)
    with pytest.raises(GitHubRateLimitError) as exc_info:
        fetch_repo("https://github.com/test/repo")
    assert exc_info.value.retry_after == 60


@patch("app.services.github_client._fetch_repo_impl")
def test_fetch_repo_api_error(mock_fetch):
    """Test API error raises GitHubAPIError."""
    mock_fetch.side_effect = GitHubAPIError("API unavailable")
    with pytest.raises(GitHubAPIError):
        fetch_repo("https://github.com/test/repo")


@pytest.fixture
def github_http(monkeypatch):
    """Capture the headers actually sent, including requests from new sessions."""
    monkeypatch.setattr(github_client, "_rejected_token", None)

    def setup(*responses):
        responses = iter(responses)
        calls = []

        def send(adapter, request, **kwargs):
            calls.append((request.path_url, request.headers.get("Authorization")))
            status, body, *headers = next(responses)
            response = requests.Response()
            response.status_code = status
            response.url = request.url
            response.request = request
            response._content = json.dumps(body).encode()
            if headers:
                response.headers.update(headers[0])
            return response

        monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", send)
        return calls

    return setup


def test_rejected_token_falls_back_for_repo_and_future_blobs(monkeypatch, github_http, caplog):
    monkeypatch.setattr(github_client, "GITHUB_TOKEN", "expired-test-token")
    calls = github_http(
        (401, {"message": "Bad credentials"}),
        (200, {"default_branch": "main"}),
        (200, {"tree": [{"type": "blob", "path": "README.md", "sha": "abc"}]}),
        (200, {"content": "aGk=", "size": 2}),
        (200, {"content": "aGk="}),
        (200, {"default_branch": "release"}),
    )

    repo = fetch_repo("https://github.com/test/repo")
    assert repo["key_files"][0]["snippet"] == "hi"
    assert github_client.get_blob_text("test", "repo", "abc") == "hi"
    monkeypatch.setattr(github_client, "GITHUB_TOKEN", "rotated-test-token")
    assert github_client.get_default_branch("test", "repo") == "release"

    path = "/repos/test/repo"
    assert calls == [
        (path, "Bearer expired-test-token"),
        (path, None),
        (f"{path}/git/trees/main?recursive=1", None),
        (f"{path}/contents/README.md?ref=main", None),
        (f"{path}/git/blobs/abc", None),
        (path, "Bearer rotated-test-token"),
    ]
    warnings = [record for record in caplog.records if record.levelno >= logging.WARNING]
    assert len(warnings) == 1
    assert "401" in warnings[0].getMessage()
    assert "expired-test-token" not in caplog.text
    assert "rotated-test-token" not in caplog.text


@pytest.mark.parametrize(
    ("status", "exception"),
    [(401, GitHubAPIError), (404, RepoNotFoundError), (429, GitHubRateLimitError)],
)
def test_anonymous_retry_preserves_github_errors(monkeypatch, github_http, status, exception):
    monkeypatch.setattr(github_client, "GITHUB_TOKEN", "rejected-test-token")
    calls = github_http((401, {}), (status, {}))
    with pytest.raises(exception):
        fetch_repo("https://github.com/test/repo")
    assert [auth for _, auth in calls] == ["Bearer rejected-test-token", None]


@pytest.mark.parametrize(
    ("token", "status", "exception"),
    [
        (None, 401, GitHubAPIError),
        ("", 401, GitHubAPIError),
        ("working-test-token", 403, GitHubAPIError),
        ("working-test-token", 404, RepoNotFoundError),
        ("working-test-token", 429, GitHubRateLimitError),
    ],
)
def test_only_authenticated_401_gets_anonymous_retry(monkeypatch, github_http, token, status, exception):
    monkeypatch.setattr(github_client, "GITHUB_TOKEN", token)
    calls = github_http((status, {}))
    with pytest.raises(exception):
        fetch_repo("https://github.com/test/repo")
    assert calls == [("/repos/test/repo", f"Bearer {token}" if token else None)]


def test_redirected_hosts_401_keeps_github_token(monkeypatch, github_http, caplog):
    monkeypatch.setattr(github_client, "GITHUB_TOKEN", "working-test-token")
    calls = github_http(
        (302, {}, {"Location": "https://example.invalid/elsewhere"}),
        (401, {}),
        (200, {"default_branch": "main"}),
    )
    with pytest.raises(GitHubAPIError):
        fetch_repo("https://github.com/test/repo")
    assert github_client.get_default_branch("test", "repo") == "main"
    assert calls == [
        ("/repos/test/repo", "Bearer working-test-token"),
        ("/elsewhere", None),
        ("/repos/test/repo", "Bearer working-test-token"),
    ]
    assert not caplog.records
