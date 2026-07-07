"""Tests for You.com search backend integration in tool_search.py."""
import json
import os
import sys
from unittest.mock import patch, MagicMock

# Stub qwen_agent so we can import tool_search without the full dependency chain
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "inference"))

class _StubBaseTool:
    def __init__(self, cfg=None):
        self.cfg = cfg


_qwen_stub = MagicMock()
_qwen_stub.tools.base.BaseTool = _StubBaseTool
_qwen_stub.tools.base.register_tool = lambda name, **kw: lambda cls: cls
sys.modules.setdefault("qwen_agent", _qwen_stub)
sys.modules.setdefault("qwen_agent.tools", _qwen_stub.tools)
sys.modules.setdefault("qwen_agent.tools.base", _qwen_stub.tools.base)


def _make_search():
    """Build a Search instance without requiring qwen_agent full init."""
    from tool_search import Search
    return Search()


def test_youcom_search_formats_results_like_serper():
    """You.com results should be formatted the same way as Serper results."""
    search = _make_search()
    fake_api_response = {
        "results": [
            {"title": "Python Guide", "url": "https://example.com/python",
             "snippet": "Python is a programming language."},
            {"title": "Async IO", "url": "https://example.com/async",
             "snippet": "asyncio is a library."},
        ]
    }
    with patch("tool_search.requests.post") as mock_post:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = fake_api_response
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        result = search.youcom_search("python tutorial")

    assert "python tutorial" in result
    assert "Python Guide" in result
    assert "https://example.com/python" in result
    assert "Python is a programming language." in result
    assert "2 results" in result


def test_youcom_search_handles_empty_results():
    """Empty results should return a graceful message."""
    search = _make_search()
    with patch("tool_search.requests.post") as mock_post:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"results": []}
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        result = search.youcom_search("nonexistent query xyz123")

    assert "0 results" in result


def test_search_backend_env_selects_youcom():
    """When SEARCH_BACKEND=youcom, call() should use youcom_search."""
    search = _make_search()
    with patch.dict(os.environ, {"SEARCH_BACKEND": "youcom"}):
        with patch.object(search, "youcom_search", return_value="youcom result") as mock_you:
            with patch.object(search, "search_with_serp", return_value="serper result") as mock_serp:
                result = search.call({"query": "test"})
    assert result == "youcom result"
    mock_you.assert_called_once_with("test")
    mock_serp.assert_not_called()


def test_search_backend_defaults_to_serper():
    """Without SEARCH_BACKEND set, call() should use Serper (backward compat)."""
    search = _make_search()
    env = {k: v for k, v in os.environ.items() if k != "SEARCH_BACKEND"}
    with patch.dict(os.environ, env, clear=True):
        with patch.object(search, "youcom_search", return_value="youcom result") as mock_you:
            with patch.object(search, "search_with_serp", return_value=" " * 15) as mock_serp:
                result = search.call({"query": "test"})
    mock_serp.assert_called_once_with("test")
    mock_you.assert_not_called()


if __name__ == "__main__":
    test_youcom_search_formats_results_like_serper()
    test_youcom_search_handles_empty_results()
    test_search_backend_env_selects_youcom()
    test_search_backend_defaults_to_serper()
    print("All tests passed.")
