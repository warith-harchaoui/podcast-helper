"""
Unit tests for ``podcast_helper.streaming``.

The Spotify / Apple Podcasts guards and URL classification primitives
run offline (pure URL parsing). End-to-end streaming against a real
audio source is covered by the ``integration`` marker (slow + network +
requires ffmpeg on PATH).

Author
------
Project maintainers.
"""

from __future__ import annotations

import asyncio
import sys
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest

from podcast_helper.streaming import (
    _DIRECT_AUDIO_EXTS,
    _apple_podcasts_guard,
    _is_local_file,
    _looks_like_feed_url,
    _spotify_guard,
    _strip_file_scheme,
    _url_extension,
    extract_audio_stream,
)

# ---------------------------------------------------------------------------
# URL classification — pure functions
# ---------------------------------------------------------------------------


def test_is_local_file_returns_true_for_real_paths(tmp_path: Path) -> None:
    """An existing on-disk path is classified as a local file."""
    f = tmp_path / "x.mp3"
    f.write_bytes(b"x")
    assert _is_local_file(str(f)) is True


def test_is_local_file_returns_false_for_http() -> None:
    """A remote ``http(s)`` URL is never mistaken for a local file."""
    assert _is_local_file("https://example.com/x.mp3") is False


def test_is_local_file_returns_true_for_file_scheme() -> None:
    """The ``file://`` scheme is always treated as a local file."""
    assert _is_local_file("file:///etc/hosts") is True


def test_strip_file_scheme() -> None:
    """``file://`` is stripped to a bare path; bare paths pass through."""
    assert _strip_file_scheme("file:///path/to/x.mp3") == "/path/to/x.mp3"
    assert _strip_file_scheme("/path/to/x.mp3") == "/path/to/x.mp3"


def test_url_extension() -> None:
    """The extension is read from the path, ignoring query strings, empty when absent."""
    assert _url_extension("https://feeds.example.com/podcast.xml") == "xml"
    assert _url_extension("https://cdn.example.com/episode.mp3?foo=bar") == "mp3"
    assert _url_extension("https://example.com/") == ""
    assert _url_extension("https://example.com/no-extension") == ""


def test_known_direct_audio_extensions() -> None:
    """Every audio container the README promises is in the direct-audio set."""
    # Sanity: the set must cover what we promise in the README.
    for ext in ("mp3", "m4a", "opus", "ogg", "wav", "flac", "m3u8"):
        assert ext in _DIRECT_AUDIO_EXTS


def test_looks_like_feed_url() -> None:
    """Feed extensions (.xml/.rss/.atom) match; a direct audio URL does not."""
    assert _looks_like_feed_url("https://feeds.example.com/podcast.xml") is True
    assert _looks_like_feed_url("https://feeds.example.com/podcast.rss") is True
    assert _looks_like_feed_url("https://feeds.example.com/podcast.atom") is True
    assert _looks_like_feed_url("https://cdn.example.com/episode.mp3") is False


# ---------------------------------------------------------------------------
# Guards — fail-fast on known-DRM / known-catalog hosts
# ---------------------------------------------------------------------------


def test_spotify_guard_raises_for_known_hosts() -> None:
    """A Spotify host trips the DRM guard with a descriptive error."""
    with pytest.raises(NotImplementedError, match="DRM-gated"):
        _spotify_guard("https://open.spotify.com/episode/abc123")


def test_spotify_guard_pass_for_other_hosts() -> None:
    """Non-Spotify hosts pass the guard silently (no exception)."""
    # Should not raise.
    _spotify_guard("https://www.youtube.com/watch?v=abc")
    _spotify_guard("https://example.com/episode.mp3")


def test_apple_podcasts_guard_raises_for_known_hosts() -> None:
    """An ``podcasts.apple.com`` catalog URL trips the Apple guard."""
    with pytest.raises(NotImplementedError, match="Apple"):
        _apple_podcasts_guard("https://podcasts.apple.com/us/podcast/abc/id123")


def test_apple_podcasts_guard_pass_for_other_hosts() -> None:
    """Non-Apple hosts pass the guard silently (no exception)."""
    _apple_podcasts_guard("https://www.youtube.com/watch?v=abc")


# ---------------------------------------------------------------------------
# Validation — bad inputs raise cleanly
# ---------------------------------------------------------------------------


def _consume(coro_gen: AsyncIterator[Any]) -> list[Any]:
    """Drive an async generator to completion (returns the list of frames).

    Parameters
    ----------
    coro_gen : AsyncIterator[Any]
        The async generator returned by ``extract_audio_stream`` (or any
        compatible async iterator of frames).

    Returns
    -------
    list[Any]
        Every item the generator yielded, in order. Used here mainly to
        force eager evaluation so validation errors surface synchronously.
    """

    async def _run() -> list[Any]:
        # Collect the whole stream — the validation tests below rely on
        # the error being raised while the generator is driven, not lazily.
        return [x async for x in coro_gen]

    return asyncio.run(_run())


def test_invalid_target_sample_rate() -> None:
    """A non-positive ``target_sample_rate`` is rejected before ffmpeg spawns."""
    with pytest.raises(ValueError, match="target_sample_rate"):
        _consume(extract_audio_stream("dummy.mp3", target_sample_rate=0))


def test_invalid_frame_ms() -> None:
    """A non-positive ``frame_ms`` is rejected before ffmpeg spawns."""
    with pytest.raises(ValueError, match="frame_ms"):
        _consume(extract_audio_stream("dummy.mp3", frame_ms=0))


def test_invalid_resample_quality() -> None:
    """An out-of-vocabulary ``resample_quality`` raises a clear ``ValueError``."""
    with pytest.raises(ValueError, match="resample_quality"):
        _consume(extract_audio_stream("dummy.mp3", resample_quality="bogus"))


def test_spotify_url_raises_early() -> None:
    """A Spotify URL fails fast through the public entry point too."""
    with pytest.raises(NotImplementedError, match="Spotify"):
        _consume(extract_audio_stream("https://open.spotify.com/episode/abc123"))


def test_apple_podcasts_url_raises_early() -> None:
    """An Apple Podcasts URL fails fast through the public entry point too."""
    with pytest.raises(NotImplementedError, match="Apple"):
        _consume(extract_audio_stream("https://podcasts.apple.com/us/podcast/abc/id123"))


# ---------------------------------------------------------------------------
# Integration — real local file decode (requires ffmpeg)
# ---------------------------------------------------------------------------


@pytest.mark.integration
def test_extract_audio_stream_from_local_file_yields_frames(tmp_path: Path) -> None:
    """Generate a 1s silent WAV with ffmpeg, decode it back to PCM frames."""
    import shutil
    import subprocess

    if shutil.which("ffmpeg") is None:
        pytest.skip("ffmpeg not on PATH")

    src = tmp_path / "silence.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=44100:cl=mono",
            "-t",
            "1.0",
            str(src),
        ],
        check=True,
    )

    async def collect() -> list[Any]:
        """Drain the async stream into a list so we can assert on it."""
        out: list[Any] = []
        async for frame in extract_audio_stream(
            str(src),
            target_sample_rate=16000,
            to_mono=True,
            realtime=False,  # decode as fast as possible
            frame_ms=20,
        ):
            out.append(frame)
        return out

    frames = asyncio.run(collect())
    # ~1s at 50 frames/s (20ms each) = ~50 frames
    assert 40 <= len(frames) <= 60
    # Mono → shape (n_samples,) with 320 samples for 20ms @ 16kHz
    for f in frames[:5]:
        assert f["pcm"].shape == (320,)
        assert f["pcm"].dtype.name == "float32"
    # Monotonic times
    times = [f["t_abs_s"] for f in frames]
    assert times == sorted(times)


@pytest.mark.integration
def test_extract_audio_stream_does_not_deadlock_on_flooded_stderr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A subprocess that floods stderr before writing stdout must not hang the stream.

    ffmpeg can write enough to stderr (warnings, reconnects — this module
    targets live/HLS sources) to fill the OS pipe buffer. If stderr is only
    read after the stdout loop exits, the child blocks on its stderr write
    and the whole stream deadlocks. Replaces the real ffmpeg command with a
    throwaway script that writes >1 MB to stderr *before* any stdout, then a
    handful of silent PCM frames — this reliably reproduces the deadlock
    against the old (buggy) implementation and must complete quickly here.
    """
    import podcast_helper.streaming as streaming_module

    src = tmp_path / "fake.wav"
    src.write_bytes(b"")  # never actually decoded — _build_ffmpeg_cmd is replaced below

    # 25 frames of 20ms @ 16kHz mono float32 = 0.5s of silence.
    frame_bytes = 320 * 4
    n_frames = 25
    script = (
        "import sys\n"
        "sys.stderr.write('x' * 2_000_000)\n"
        "sys.stderr.flush()\n"
        f"sys.stdout.buffer.write(b'\\x00' * {frame_bytes * n_frames})\n"
        "sys.stdout.flush()\n"
    )

    def fake_build_cmd(*_args: object, **_kwargs: object) -> list[str]:
        return [sys.executable, "-c", script]

    monkeypatch.setattr(streaming_module, "_build_ffmpeg_cmd", fake_build_cmd)

    async def collect() -> list[Any]:
        out: list[Any] = []
        async for frame in extract_audio_stream(
            str(src),
            target_sample_rate=16000,
            to_mono=True,
            realtime=False,
            frame_ms=20,
        ):
            out.append(frame)
        return out

    frames = asyncio.run(asyncio.wait_for(collect(), timeout=10.0))
    assert len(frames) == n_frames
    for f in frames:
        assert f["pcm"].shape == (320,)


@pytest.mark.integration
def test_to_mono_false_mono_source_still_yields_2d_frames(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``to_mono=False`` must always yield 2-D frames, even for a mono source.

    Regression test: the reshape used to key off ``n_channels > 1``, so a
    mono source (``n_channels == 1``) consumed with ``to_mono=False`` came
    back as a flat ``(n_samples,)`` array, indistinguishable from the
    ``to_mono=True`` case. A downstream consumer branching on ``pcm.ndim``
    to tell "downmixed" apart from "native channels preserved" (vocal-helper
    does exactly this) would silently mis-handle it. The reshape now keys
    off ``to_mono`` itself, so a mono source with ``to_mono=False`` comes
    back as shape ``(n_samples, 1)``.
    """
    import podcast_helper.streaming as streaming_module

    src = tmp_path / "fake.wav"
    src.write_bytes(b"")  # never actually decoded: internals are replaced below

    # 10 frames of 20ms @ 16kHz, 1 channel, float32 = 0.2s of silence.
    frame_bytes = 320 * 1 * 4
    n_frames = 10
    script = (
        "import sys\n"
        f"sys.stdout.buffer.write(b'\\x00' * {frame_bytes * n_frames})\n"
        "sys.stdout.flush()\n"
    )

    def fake_build_cmd(*_args: object, **_kwargs: object) -> list[str]:
        return [sys.executable, "-c", script]

    # The source is genuinely mono: ffprobe (real one, not stubbed) would
    # report 1 channel; stub it directly so the test doesn't need ffprobe
    # on PATH or a real audio file.
    def fake_probe_channel_count(*_args: object, **_kwargs: object) -> int:
        return 1

    monkeypatch.setattr(streaming_module, "_build_ffmpeg_cmd", fake_build_cmd)
    monkeypatch.setattr(streaming_module, "_probe_channel_count", fake_probe_channel_count)

    async def collect() -> list[Any]:
        out: list[Any] = []
        async for frame in extract_audio_stream(
            str(src),
            target_sample_rate=16000,
            to_mono=False,  # native channel count requested, even though it's 1
            realtime=False,
            frame_ms=20,
        ):
            out.append(frame)
        return out

    frames = asyncio.run(asyncio.wait_for(collect(), timeout=10.0))
    assert len(frames) == n_frames
    for f in frames:
        # Must stay 2-D — (n_samples, 1), never flattened to (n_samples,).
        assert f["pcm"].shape == (320, 1)


# ---------------------------------------------------------------------------
# A failing ffmpeg must not pass for the end of the episode
# ---------------------------------------------------------------------------


def _fake_child(monkeypatch: pytest.MonkeyPatch, script: str) -> None:
    """Swap the ffmpeg command for ``python -c script`` (no ffmpeg needed)."""
    import podcast_helper.streaming as streaming_module

    def fake_build_cmd(*_args: object, **_kwargs: object) -> list[str]:
        return [sys.executable, "-c", script]

    monkeypatch.setattr(streaming_module, "_build_ffmpeg_cmd", fake_build_cmd)


def test_ffmpeg_failure_raises_after_the_frames_it_did_deliver(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A non-zero ffmpeg exit raises instead of ending the stream quietly.

    A missing file, an HTTP error or a fired ``-rw_timeout`` all close
    ffmpeg's stdout exactly like the end of the episode does. Before 1.6.2 the
    iterator stopped there with a log line, so a caller got a truncated (or
    empty) stream and no way to tell it from a complete one.
    """
    src = tmp_path / "fake.wav"
    src.write_bytes(b"")
    _fake_child(
        monkeypatch,
        "import sys\n"
        f"sys.stdout.buffer.write(b'\\x00' * {320 * 4 * 3})\n"
        "sys.stdout.flush()\n"
        "sys.stderr.write('Connection timed out')\n"
        "sys.exit(1)\n",
    )

    frames: list[Any] = []

    async def collect() -> None:
        async for frame in extract_audio_stream(str(src), realtime=False):
            frames.append(frame)

    with pytest.raises(RuntimeError, match=r"code 1 after 0\.06s.*Connection timed out"):
        asyncio.run(asyncio.wait_for(collect(), timeout=10.0))
    assert len(frames) == 3


def test_consumer_break_never_raises(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Leaving the loop early terminates ffmpeg; that kill is not a failure."""
    src = tmp_path / "fake.wav"
    src.write_bytes(b"")
    _fake_child(
        monkeypatch,
        "import sys, time\n"
        "while True:\n"
        f"    sys.stdout.buffer.write(b'\\x00' * {320 * 4})\n"
        "    sys.stdout.flush()\n"
        "    time.sleep(0.01)\n",
    )

    async def take_two() -> int:
        n = 0
        async for _ in extract_audio_stream(str(src), realtime=False):
            n += 1
            if n == 2:
                break
        return n

    assert asyncio.run(asyncio.wait_for(take_two(), timeout=10.0)) == 2


# ---------------------------------------------------------------------------
# Extension-less feed URLs — Content-Type sniff before yt-dlp
# ---------------------------------------------------------------------------


def test_extensionless_feed_url_resolves_via_content_type_sniff(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A feed URL with no .xml/.rss/.atom extension (e.g. Megaphone-style)
    doesn't match ``_looks_like_feed_url``. A ``Content-Type`` sniff must
    recognize it as a feed and recurse onto the latest episode's enclosure,
    exactly like an .xml-suffixed feed would, without asking yt-dlp at all:
    youtube-helper's retry chain would query the feed host once per rung.
    """
    import sys

    import youtube_helper

    import podcast_helper.streaming as streaming_module

    asked: list[str] = []

    def fake_resolve(url: str, **kwargs: object) -> dict:
        asked.append(url)
        raise RuntimeError(f"yt-dlp could not extract info for URL: {url!r}")

    def fake_head(url: str, **kwargs: object) -> Any:
        class _Resp:
            headers = {"Content-Type": "application/rss+xml; charset=utf-8"}

        return _Resp()

    def fake_latest_episode(url: str) -> dict:
        return {"enclosure_url": "https://cdn.example.com/ep1.mp3"}

    monkeypatch.setattr(youtube_helper, "resolve_direct_url", fake_resolve)
    monkeypatch.setattr(streaming_module.requests, "head", fake_head)
    # The lazy `from .feed import latest_episode` inside _resolve_source looks
    # this up on the actual submodule object at call time. `podcast_helper`'s
    # own __init__.py does `from .feed import feed, ...`, which rebinds the
    # *package's* `feed` attribute to the `feed()` function it re-exports,
    # shadowing the submodule reference there -- `import podcast_helper.feed`
    # would silently hand back that function instead. Go through
    # sys.modules['podcast_helper.feed'], which always holds the true
    # submodule object regardless of that shadowing.
    monkeypatch.setattr(sys.modules["podcast_helper.feed"], "latest_episode", fake_latest_episode)

    resolved = streaming_module._resolve_source(
        "https://feeds.megaphone.fm/SOMESHOW",
        user_headers=None,
        cookies_from_browser=None,
    )
    assert resolved["direct_url"] == "https://cdn.example.com/ep1.mp3"
    assert resolved["source_kind"] == "direct_audio"
    assert asked == []


def test_non_feed_resolution_failure_still_raises_the_original_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When youtube-helper fails on a URL that genuinely isn't a feed either
    (the Content-Type probe doesn't match, e.g. an unresolvable YouTube
    video), its error must propagate unchanged.
    """
    import youtube_helper

    import podcast_helper.streaming as streaming_module

    def fake_resolve(url: str, **kwargs: object) -> dict:
        raise RuntimeError("yt-dlp could not extract info for URL: private video")

    def fake_head(url: str, **kwargs: object) -> Any:
        class _Resp:
            headers = {"Content-Type": "text/html; charset=utf-8"}

        return _Resp()

    monkeypatch.setattr(youtube_helper, "resolve_direct_url", fake_resolve)
    monkeypatch.setattr(streaming_module.requests, "head", fake_head)

    with pytest.raises(RuntimeError, match="private video"):
        streaming_module._resolve_source(
            "https://www.youtube.com/watch?v=unavailable",
            user_headers=None,
            cookies_from_browser=None,
        )


def _html_head(url: str, **kwargs: object) -> Any:
    class _Resp:
        headers = {"Content-Type": "text/html; charset=utf-8"}

    return _Resp()


def test_a_site_url_resolves_through_youtube_helper(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """podcast-helper owns no yt-dlp client: a site URL goes to
    ``youtube_helper.resolve_direct_url``, whose retry chain carries the socket
    timeout and the paced fallbacks. The cookies choice travels with it, and
    the caller's headers win over the site's.
    """
    import youtube_helper

    import podcast_helper.streaming as streaming_module

    calls: list[tuple[str, dict]] = []

    def fake_resolve(
        url: str,
        *,
        prefer: str = "audio",
        live: str = "auto",
        cookies_from_browser: str | None = None,
    ) -> dict:
        calls.append((url, {"prefer": prefer, "cookies_from_browser": cookies_from_browser}))
        return {
            "url": "https://rr1.googlevideo.example/audio",
            "container": "webm",
            "is_live": False,
            "headers": {"User-Agent": "site-UA", "Referer": "https://www.youtube.com/"},
            "has_audio": True,
            "extractor": "youtube",
        }

    monkeypatch.setattr(youtube_helper, "resolve_direct_url", fake_resolve)
    monkeypatch.setattr(streaming_module.requests, "head", _html_head)

    resolved = streaming_module._resolve_source(
        "https://www.youtube.com/watch?v=abc",
        user_headers={"User-Agent": "mine"},
        cookies_from_browser="firefox",
    )

    assert calls == [
        (
            "https://www.youtube.com/watch?v=abc",
            {"prefer": "audio", "cookies_from_browser": "firefox"},
        )
    ]
    assert resolved == {
        "direct_url": "https://rr1.googlevideo.example/audio",
        "headers": {"User-Agent": "mine", "Referer": "https://www.youtube.com/"},
        "is_live": False,
        "source_kind": "ytdlp:youtube",
    }


def test_the_generic_extractor_reads_as_direct_audio(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import youtube_helper

    import podcast_helper.streaming as streaming_module

    def fake_resolve(url: str, **kwargs: object) -> dict:
        return {
            "url": url,
            "container": "mp3",
            "is_live": False,
            "headers": {},
            "has_audio": True,
            "extractor": "generic",
        }

    monkeypatch.setattr(youtube_helper, "resolve_direct_url", fake_resolve)
    monkeypatch.setattr(streaming_module.requests, "head", _html_head)

    resolved = streaming_module._resolve_source(
        "https://cdn.example.com/listen?id=42", user_headers=None, cookies_from_browser=None
    )
    assert resolved["source_kind"] == "direct_audio"


def test_an_older_youtube_helper_without_the_new_keyword_still_resolves(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """youtube-helper 2.8.0, the PyPI release, takes no cookies_from_browser
    and returns no extractor name. The call must still succeed, with a
    warning that names the environment variable doing the same job.
    """
    import youtube_helper

    import podcast_helper.streaming as streaming_module

    def old_resolve(url: str, *, prefer: str = "audio", live: str = "auto") -> dict:
        return {
            "url": "https://media.example.com/a.m4a",
            "container": "m4a",
            "is_live": True,
            "headers": {"User-Agent": "site-UA"},
            "has_audio": True,
        }

    monkeypatch.setattr(youtube_helper, "resolve_direct_url", old_resolve)
    monkeypatch.setattr(streaming_module.requests, "head", _html_head)

    with caplog.at_level("WARNING", logger="podcast_helper.streaming"):
        resolved = streaming_module._resolve_source(
            "https://soundcloud.com/a/b", user_headers=None, cookies_from_browser="chrome"
        )

    assert resolved["direct_url"] == "https://media.example.com/a.m4a"
    assert resolved["is_live"] is True
    assert resolved["source_kind"] == "ytdlp:unknown"
    assert "YOUTUBE_HELPER_COOKIES_FROM_BROWSER" in caplog.text


def test_direct_media_urls_never_reach_the_resolver(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An RSS enclosure (.mp3, .m4a, .m3u8 …) goes straight to ffmpeg: no
    HEAD request and no yt-dlp."""
    import youtube_helper

    import podcast_helper.streaming as streaming_module

    def boom(*args: object, **kwargs: object) -> Any:
        raise AssertionError("a direct media URL must not be resolved")

    monkeypatch.setattr(youtube_helper, "resolve_direct_url", boom)
    monkeypatch.setattr(streaming_module.requests, "head", boom)

    for url in (
        "https://cdn.example.com/ep1.mp3",
        "https://cdn.example.com/ep1.m4a?token=x",
        "https://live.example.com/radio.m3u8",
    ):
        resolved = streaming_module._resolve_source(
            url, user_headers={"X": "1"}, cookies_from_browser="firefox"
        )
        assert resolved["direct_url"] == url
        assert resolved["source_kind"] == "direct_audio"
        assert resolved["headers"] == {"X": "1"}


def test_content_type_probe_never_raises_on_network_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A HEAD request that errors out (timeout, DNS failure, ...) must make
    the probe return False, not propagate — the caller's original yt-dlp
    error is always what the user sees when the probe itself can't confirm
    anything either way."""
    import podcast_helper.streaming as streaming_module

    def fake_head(url: str, **kwargs: object) -> Any:
        raise streaming_module.requests.exceptions.ConnectionError("no route to host")

    monkeypatch.setattr(streaming_module.requests, "head", fake_head)
    assert streaming_module._content_type_looks_like_feed("https://example.com/feed") is False


def test_early_close_does_not_hang_on_a_full_stdout_pipe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Closing the stream while ffmpeg is far ahead of the consumer must return.

    With ``realtime=False`` ffmpeg fills the stdout pipe at once; asyncio then
    pauses that pipe, never sees its EOF, and ``proc.wait()`` blocked forever
    even after the kill. Measured on a ten-minute WAV before 1.6.2: a ``break``
    after the first frame wedged the process at interpreter shutdown.
    """
    src = tmp_path / "fake.wav"
    src.write_bytes(b"")
    _fake_child(
        monkeypatch,
        # ffmpeg traps SIGTERM to flush its outputs, so only the kill stops it.
        "import signal, sys, time\n"
        "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
        "sys.stdout.buffer.write(b'\\x00' * 4_000_000)\n"
        "sys.stdout.flush()\n"
        "time.sleep(60)\n",
    )

    async def first_frame_then_close() -> None:
        agen = extract_audio_stream(str(src), realtime=False)
        await agen.__anext__()
        await asyncio.wait_for(agen.aclose(), timeout=10.0)

    asyncio.run(first_frame_then_close())


def test_apple_podcasts_guard_names_no_stale_version() -> None:
    """The hint must not promise the resolver for a version long shipped."""
    with pytest.raises(NotImplementedError) as info:
        _apple_podcasts_guard("https://podcasts.apple.com/us/podcast/x/id1")
    assert "v0.3.0" not in str(info.value)
    assert "not built yet" in str(info.value)
