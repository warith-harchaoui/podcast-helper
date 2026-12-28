"""
Every JSON the CLI prints is one envelope, ``{ok, data, error}``.

The suite settled the contract on 2026-12-28 (see
:mod:`podcast_helper.envelope`). ``feed`` and ``probe`` print JSON with no
option, ``latest`` with ``--json``: each prints the envelope. A feed that
cannot be read sets ``ok`` to false. Nothing here touches the network.
"""

from __future__ import annotations

import json

import pytest
from click.testing import CliRunner

import podcast_helper.cli as cli_module
from podcast_helper.cli import cli

URL = "https://example.org/feed.xml"


def test_feed_is_wrapped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli_module, "feed", lambda *_a, **_k: [{"title": "e1"}])
    result = CliRunner().invoke(cli, ["feed", URL])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {"ok": True, "data": [{"title": "e1"}], "error": None}


def test_latest_json_is_wrapped(monkeypatch: pytest.MonkeyPatch) -> None:
    episode = {"title": "e1", "enclosure_url": "https://example.org/e1.mp3"}
    monkeypatch.setattr(cli_module, "latest_episode", lambda *_a, **_k: episode)
    result = CliRunner().invoke(cli, ["latest", URL, "--json"])
    assert json.loads(result.stdout)["data"] == episode
    # Without --json the URL stays alone on stdout, for $(…).
    plain = CliRunner().invoke(cli, ["latest", URL])
    assert plain.stdout.strip() == episode["enclosure_url"]


def test_an_unreadable_feed_is_a_failed_envelope(monkeypatch: pytest.MonkeyPatch) -> None:
    def refused(*_a, **_k):
        raise OSError("HTTP 404")

    monkeypatch.setattr(cli_module, "feed", refused)
    result = CliRunner().invoke(cli, ["feed", URL])
    assert result.exit_code == 1
    assert json.loads(result.stdout) == {
        "ok": False,
        "data": None,
        "error": {"type": "OSError", "message": "HTTP 404"},
    }
