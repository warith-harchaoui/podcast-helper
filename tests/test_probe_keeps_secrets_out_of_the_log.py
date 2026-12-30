"""
The ffprobe channel probe keeps its command line out of the log.

``_probe_channel_count`` passes the signed direct URL and the resolved yt-dlp
headers (cookies included) to ffprobe. ``osh.system`` would log that whole
command at INFO unless told ``log=False``; the test holds whichever runner the
probe uses to the same rule.

Author
------
Warith Harchaoui, Ph.D. — https://linkedin.com/in/warith-harchaoui/
"""

from __future__ import annotations

import logging
import os
import stat

import pytest

from podcast_helper import streaming


@pytest.mark.skipif(os.name == "nt", reason="the fake ffprobe is a POSIX shell script")
def test_probe_reads_the_count_and_logs_no_secret(tmp_path, monkeypatch, caplog) -> None:
    """A mono source reads as 1; neither the token nor the cookie reaches the log."""
    fake = tmp_path / "ffprobe"
    fake.write_text("#!/bin/sh\necho 1\n")
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ.get('PATH', '')}")
    caplog.set_level(logging.DEBUG)
    count = streaming._probe_channel_count(
        "https://cdn.example/a.mp3?token=SECRET-TOKEN", headers={"Cookie": "SESSION=COOKIE-VALUE"}
    )
    assert count == 1
    assert "SECRET-TOKEN" not in caplog.text
    assert "COOKIE-VALUE" not in caplog.text
