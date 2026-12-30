"""
Podcast Helper — FastAPI HTTP surface.

Exposes every public function in :mod:`podcast_helper` as an HTTP
endpoint so ``podcast-helper`` can be dropped behind any reverse proxy
and consumed by other services. Kept intentionally minimal:

- ``/feed`` and ``/latest``: JSON responses over an RSS / Atom URL.
- ``/probe``: JSON classification of any URL (file / direct_audio /
  ytdlp:<extractor>; a feed resolves to its latest enclosure) — invaluable for operators debugging podcast
  ingest.
- ``/stream``: chunked ``StreamingResponse`` of raw f32le PCM bytes
  for any audio-bearing URL. Downstream ASR services can pipe the
  response directly.
- ``/record``: server-side archive to a compressed file, returned via
  ``FileResponse``; the temp file is cleaned up by a ``BackgroundTask``
  once the response has been fully streamed to the client.
- ``/gui`` (and ``/`` which redirects to it): a self-contained single-page
  episode browser (Tailwind CDN + vanilla JS) that drives the very same
  ``/feed`` / ``/probe`` / ``/record`` endpoints — no extra server logic.

Install the extra to get the runtime dependencies::

    pip install 'podcast-helper[api]'

Then run the app with any ASGI server::

    uvicorn podcast_helper.api:app --host 0.0.0.0 --port 8000

Usage Example
-------------
>>> # Start the server:
>>> #   uvicorn podcast_helper.api:app --reload
>>> # List a feed's episodes:
>>> #   curl 'http://localhost:8000/feed?url=https://feeds.npr.org/510289/podcast.xml'
>>> # Get the latest episode:
>>> #   curl 'http://localhost:8000/latest?url=https://feeds.npr.org/510289/podcast.xml'
>>> # Archive a URL to disk (server-side ffmpeg):
>>> #   curl -o ep.mp3 -X POST -F 'url=…' -F 'output_format=mp3' \\
>>> #        http://localhost:8000/record
>>> # Full OpenAPI docs at http://localhost:8000/docs

Author
------
Warith Harchaoui, Ph.D. — https://linkedin.com/in/warith-harchaoui/
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _pkg_version
from pathlib import Path

import os_helper as osh

try:
    from fastapi import BackgroundTasks, FastAPI, Form, HTTPException, Query
    from fastapi.responses import (
        FileResponse,
        HTMLResponse,
        JSONResponse,
        RedirectResponse,
        StreamingResponse,
    )
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The FastAPI HTTP surface requires the [api] extra. "
        "Install with: pip install 'podcast-helper[api]'"
    ) from exc

from . import extract_audio_stream, feed, latest_episode

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# App factory + shared plumbing
# ---------------------------------------------------------------------------


def _package_version() -> str:
    """Resolve the installed package version, or a sentinel when unknown.

    Reading the version from :mod:`importlib.metadata` (rather than hard-coding
    it) keeps the OpenAPI ``version`` field in lock-step with ``pyproject.toml``
    across releases — it can never drift.

    Returns
    -------
    str
        The installed distribution version (e.g. ``"0.4.0"``), or
        ``"0+unknown"`` when the package metadata cannot be found (e.g. running
        straight from a source checkout that was never installed).
    """
    # importlib.metadata raises PackageNotFoundError when the dist is absent;
    # a served app should never crash over a cosmetic version string.
    try:
        return _pkg_version("podcast-helper")
    except PackageNotFoundError:  # pragma: no cover — only on bare checkouts
        return "0+unknown"


app = FastAPI(
    title="Podcast Helper API",
    description=(
        "HTTP surface for podcast-helper: RSS / Atom feed introspection, "
        "URL classification, and streaming PCM / archive output for any "
        "audio-bearing URL (files, direct enclosures, RSS feeds, yt-dlp sources). "
        "A minimal single-page episode browser is served at GET /gui."
    ),
    version=_package_version(),
    docs_url="/docs",
    redoc_url="/redoc",
)


def _cleanup(*paths: Path | str) -> None:
    """Best-effort cleanup — never let a tidy-up failure kill a response."""
    for p in paths:
        path = str(p)
        try:
            if osh.dir_exists(path):
                osh.remove_directory(path)
            else:
                osh.remove_files([path])
        except Exception as exc:  # noqa: BLE001 — a leftover temp dir must not replace the response
            logger.warning("Could not remove %s: %s", path, exc)


def _reject_retired_flag(old: str, new: str, sent: str | None) -> None:
    """
    Fail loudly when a client sends a form flag that checkbox semantics retired.

    FastAPI 0.147.0 made an omitted ``bool`` form field evaluate to ``False``
    ("matching unchecked HTML checkboxes", PR #16523) regardless of the
    declared default. An on-by-default flag such as the old ``mono=True``
    therefore inverted for every client that simply left it out, so the flag
    was renamed to its off-by-default form -- which matches both the new
    semantics and the CLI's own ``--mono/--stereo`` spelling.

    The rename on its own would be worse than the bug it fixes: FastAPI
    ignores unknown form fields, so a client still sending the old name would
    be silently switched to the opposite behaviour. This turns that silent
    flip into a 400 the caller cannot miss.

    Parameters
    ----------
    old : str
        The retired field name, spelled as a stale client would still send it.
    new : str
        The field name that replaced it.
    sent : str or None
        The raw value received for ``old``; ``None`` when absent, which is the
        expected case for an up-to-date client.

    Raises
    ------
    HTTPException
        With status 400 when ``sent`` is anything other than ``None``.
    """
    if sent is None:
        return
    raise HTTPException(
        status_code=400,
        detail=(
            f"The `{old}` form field was retired in favour of `{new}`. "
            "FastAPI 0.147 reads an omitted boolean form field as False "
            f"(unchecked-checkbox semantics), which silently inverted `{old}`, "
            f"so the flag is now expressed off-by-default: send `{new}=true` "
            f"for what used to be `{old}=false`, and omit it otherwise."
        ),
    )


def _new_tmpdir() -> Path:
    """Create a request-scoped temp directory under the system temp root."""
    return Path(osh.make_temporary_directory(prefix="podcast-helper-"))


# ---------------------------------------------------------------------------
# Meta
# ---------------------------------------------------------------------------


@app.get("/health", tags=["meta"])
def health() -> dict:
    """Simple liveness probe — no dependency check, just proves the app is up."""
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    """Redirect the bare root to the GUI so opening the server just works."""
    # A human hitting http://host:port/ almost always wants the episode
    # browser, not a 404. Machines use the documented endpoints directly,
    # so this convenience redirect is safe.
    return RedirectResponse(url="/gui")


@app.get("/gui", response_class=HTMLResponse, tags=["meta"])
def gui(lang: str = "") -> HTMLResponse:
    """Serve the self-contained single-page 'episode browser' GUI.

    The page (defined in :mod:`podcast_helper.gui`) is a build-step-free
    HTML + Tailwind-CDN + vanilla-JS client that calls the very same
    ``/feed`` / ``/probe`` / ``/record`` endpoints defined below. It adds
    no server-side logic — it is purely a friendlier front door to the API.

    Parameters
    ----------
    lang : str, optional
        Wanted page language, e.g. ``fr`` or ``en``. An unknown or absent
        value falls back to the locale file's default rather than failing, so
        a mistyped ``?lang=`` returns a page instead of a 500.

    Returns
    -------
    HTMLResponse
        The complete HTML document (status 200, ``text/html``).
    """
    # Import here so the (large) template and its locale file are only read
    # when the route is actually hit, keeping the API module import cheap.
    from .gui import render_gui

    return HTMLResponse(content=render_gui(lang))


# ---------------------------------------------------------------------------
# Reads (feed / latest / probe) — cheap, JSON
# ---------------------------------------------------------------------------


@app.get("/feed", tags=["reads"])
def get_feed(
    url: str = Query(..., description="RSS / Atom feed URL."),
    # ge=0 so a negative cap is a 422 from the validation layer, not a 502 from
    # the broad handler below. The feed is not what is broken in that case.
    max_episodes: int | None = Query(None, ge=0, description="Cap number of episodes returned."),
) -> JSONResponse:
    """Return the feed's episodes as JSON (most-recent first)."""
    try:
        episodes = feed(url, max_episodes=max_episodes)
    except Exception as exc:
        # Surface upstream errors (bad URL, unparseable feed) as 400/502
        # depending on cause. Broad catch keeps a single failure path.
        raise HTTPException(status_code=502, detail=f"feed error: {exc}") from exc
    return JSONResponse({"episodes": episodes})


@app.get("/latest", tags=["reads"])
def get_latest(url: str = Query(..., description="RSS / Atom feed URL.")) -> JSONResponse:
    """Return the latest episode (with a non-empty audio enclosure) as JSON."""
    try:
        ep = latest_episode(url)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"latest_episode error: {exc}") from exc
    return JSONResponse(ep)


@app.get("/probe", tags=["reads"])
def probe(
    url: str = Query(..., description="URL to classify."),
    show_url: bool = Query(False, description="Include the resolved direct URL in the response."),
) -> JSONResponse:
    """Report how podcast-helper classified a URL (source_kind, is_live, headers)."""
    from .streaming import _resolve_source

    try:
        resolved = _resolve_source(url, user_headers=None, cookies_from_browser=None)
    except NotImplementedError as exc:
        # Spotify / Apple Podcasts guards — return the hint verbatim.
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"probe error: {exc}") from exc

    payload = {
        "source_kind": resolved["source_kind"],
        "is_live": resolved["is_live"],
        "header_count": len(resolved["headers"]),
    }
    if show_url:
        payload["direct_url"] = resolved["direct_url"]
    return JSONResponse(payload)


# ---------------------------------------------------------------------------
# Streams — heavy, binary
# ---------------------------------------------------------------------------


async def _pcm_iterator(
    url: str,
    sample_rate: int,
    mono: bool,
    frame_ms: int,
    speed: float,
) -> AsyncIterator[bytes]:
    """Yield raw ``f32le`` PCM bytes from a URL for a streaming response.

    Parameters
    ----------
    url : str
        Audio-bearing URL to decode.
    sample_rate : int
        Target sample rate in Hz.
    mono : bool
        Downmix to a single channel when ``True``.
    frame_ms : int
        Frame duration in milliseconds.
    speed : float
        Playback rate (VOD only); ``1.0`` leaves timing unchanged.

    Yields
    ------
    bytes
        The little-endian ``float32`` bytes of one decoded frame.
    """
    # Bridge our async iterator of PcmFrame dicts to the byte-stream
    # protocol FastAPI expects for a StreamingResponse. Each yielded
    # chunk is the raw f32le bytes of one frame.
    async for frame in extract_audio_stream(
        url,
        target_sample_rate=sample_rate,
        to_mono=mono,
        realtime=False,  # streaming to HTTP is server-paced, no -re needed
        frame_ms=frame_ms,
        speed=speed,
    ):
        yield frame["pcm"].tobytes()


@app.post("/stream", tags=["actions"])
def stream(
    url: str = Form(..., description="Audio-bearing URL."),
    sample_rate: int = Form(16000),
    stereo: bool = Form(
        False,
        description=(
            "Preserve the source's native channel count instead of "
            "downmixing. Mirrors the CLI's --stereo; omit it to downmix to "
            "mono, which stays the default."
        ),
    ),
    # Declared, not hidden: `include_in_schema` is only honoured for query,
    # path and header parameters, so a Form field cannot be kept out of the
    # generated body model. Declaring it is also the only public way to see
    # that a stale client sent it -- hence `deprecated`, which is the signal
    # OpenAPI actually has for "present, but do not use".
    mono: str | None = Form(
        None,
        description="Retired -- send `stereo` instead.",
        deprecated=True,
    ),
    frame_ms: int = Form(20),
    speed: float = Form(1.0),
) -> StreamingResponse:
    """
    Stream raw f32le PCM for any audio-bearing URL.

    Clients: pipe the response body into ffplay / a VAD / an ASR
    frontend. The Content-Type is ``application/octet-stream``; sample
    rate / channels / format are conveyed via headers below.
    """
    _reject_retired_flag("mono", "stereo", mono)
    to_mono = not stereo
    headers = {
        "X-Sample-Rate": str(sample_rate),
        "X-Channels": "1" if to_mono else "auto",
        "X-Format": "f32le",
    }
    return StreamingResponse(
        _pcm_iterator(url, sample_rate, to_mono, frame_ms, speed),
        media_type="application/octet-stream",
        headers=headers,
    )


@app.post("/record", tags=["actions"])
async def record(
    background: BackgroundTasks,
    url: str = Form(..., description="Audio-bearing URL."),
    output_format: str = Form(
        "mp3", description="Archive container (mp3/m4a/aac/opus/ogg/flac/wav)."
    ),
    sample_rate: int = Form(16000),
    stereo: bool = Form(
        False,
        description=(
            "Preserve the source's native channel count instead of "
            "downmixing. Mirrors the CLI's --stereo; omit it to downmix to "
            "mono, which stays the default."
        ),
    ),
    # Declared, not hidden: `include_in_schema` is only honoured for query,
    # path and header parameters, so a Form field cannot be kept out of the
    # generated body model. Declaring it is also the only public way to see
    # that a stale client sent it -- hence `deprecated`, which is the signal
    # OpenAPI actually has for "present, but do not use".
    mono: str | None = Form(
        None,
        description="Retired -- send `stereo` instead.",
        deprecated=True,
    ),
    frame_ms: int = Form(20),
    speed: float = Form(1.0),
) -> FileResponse:
    """
    Archive any audio-bearing URL to a compressed file server-side, then
    return the file as the response body.
    """
    _reject_retired_flag("mono", "stereo", mono)
    to_mono = not stereo
    # ``output_format`` is a client-supplied string with no character
    # restriction. Without validating it against the codec table, a value
    # like "../../../../tmp/pwned.mp3" would make ``tmp / f"episode.{...}"``
    # resolve outside the request's own temp directory — an arbitrary-file-
    # write reachable over HTTP (this API is documented to run bound to
    # 0.0.0.0, not just localhost). Restricting to the exact extensions
    # ``_archive_codec_args`` actually knows how to encode closes that: none
    # of them can contain a path separator, so the join can never escape
    # ``tmp``, and it also turns an obscure downstream ffmpeg failure into a
    # clean 400 for an unsupported format.
    from .streaming import _ARCHIVE_CODECS

    fmt = output_format.lstrip(".").lower()
    if fmt not in _ARCHIVE_CODECS:
        raise HTTPException(
            status_code=400,
            detail=f"unsupported output_format {output_format!r}. Supported: {sorted(_ARCHIVE_CODECS)}",
        )

    tmp = _new_tmpdir()
    dst = tmp / f"episode.{fmt}"
    # Sink the PCM frames while ffmpeg writes the parallel archive on disk.
    try:
        async for _ in extract_audio_stream(
            url,
            target_sample_rate=sample_rate,
            to_mono=to_mono,
            realtime=False,
            frame_ms=frame_ms,
            speed=speed,
            record_to=str(dst),
        ):
            pass
    except Exception as exc:
        _cleanup(tmp)
        raise HTTPException(status_code=502, detail=f"record error: {exc}") from exc

    background.add_task(_cleanup, tmp)
    return FileResponse(str(dst), filename=dst.name, media_type="application/octet-stream")
