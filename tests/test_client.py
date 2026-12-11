from unittest.mock import MagicMock, patch

import anthropic
import pytest

from decision_simulator.client import ClaudeClient


def make_client() -> ClaudeClient:
    with patch("decision_simulator.client.anthropic.Anthropic") as factory:
        client = ClaudeClient(api_key="test", model="test-model", max_retries=0)
        client._client = MagicMock()
        return client


def response_with_text(text: str):
    block = MagicMock()
    block.type = "text"
    block.text = text
    response = MagicMock()
    response.content = [block]
    return response


def test_generate_joins_text_blocks():
    client = make_client()
    client._client.messages.create.return_value = response_with_text("hello")
    assert client.generate("system", "user") == "hello"


def test_generate_rejects_invalid_max_tokens():
    client = make_client()
    with pytest.raises(ValueError):
        client.generate("system", "user", max_tokens=0)


def test_generate_rejects_empty_response():
    client = make_client()
    block = MagicMock()
    block.type = "image"
    response = MagicMock(content=[block])
    client._client.messages.create.return_value = response
    with pytest.raises(RuntimeError, match="no text"):
        client.generate("system", "user")


def test_connection_errors_are_retried():
    client = make_client()
    client.max_retries = 2
    client.backoff_seconds = 0
    client._client.messages.create.side_effect = [
        anthropic.APIConnectionError(request=MagicMock()),
        response_with_text("recovered"),
    ]
    assert client.generate("system", "user") == "recovered"
    assert client._client.messages.create.call_count == 2


def test_generate_drops_blank_text_blocks():
    client = make_client()
    blocks = []
    for text in ["  ", " first ", "", "second"]:
        block = MagicMock(); block.type = "text"; block.text = text; blocks.append(block)
    client._client.messages.create.return_value = MagicMock(content=blocks)
    assert client.generate("system", "user") == "first\nsecond"


def test_generate_rejects_all_blank_text_blocks():
    client = make_client()
    block = MagicMock(); block.type = "text"; block.text = "   "
    client._client.messages.create.return_value = MagicMock(content=[block])
    with pytest.raises(RuntimeError, match="no text"):
        client.generate("system", "user")


def test_retries_exhausted_reraises_connection_error():
    client = make_client()
    client.max_retries = 1
    client.backoff_seconds = 0
    client._client.messages.create.side_effect = anthropic.APIConnectionError(request=MagicMock())
    with pytest.raises(anthropic.APIConnectionError):
        client.generate("system", "user")
    assert client._client.messages.create.call_count == 2


def test_client_rejects_invalid_settings():
    with patch("decision_simulator.client.anthropic.Anthropic"):
        with pytest.raises(ValueError, match="timeout"):
            ClaudeClient(api_key="test-key", timeout=0)
        with pytest.raises(ValueError, match="max_retries"):
            ClaudeClient(api_key="test-key", max_retries=-1)
        with pytest.raises(ValueError, match="backoff"):
            ClaudeClient(api_key="test-key", backoff_seconds=-1)


def test_client_requires_an_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ValueError, match="No Anthropic API key"):
        ClaudeClient()
