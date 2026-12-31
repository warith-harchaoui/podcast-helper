# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- **The channel probe runs ffprobe through `osh.system` with `log=False`.** Its command line holds the signed direct URL and the yt-dlp headers, cookies included, so it stays out of the log. os-helper 5.1.0 added that switch, so the package now requires it. It also requires youtube-helper 2.9.0, the first release that accepts os-helper 5.
- **Warnings reach stderr with the name of their module.** `podcast-helper` and `podcast-helper-mcp` call `osh.init_logging` at WARNING level on stderr, so standard output keeps the JSON alone. The HTTP API makes and removes its temporary folders through os-helper and logs a folder it fails to remove.

## [1.8.0] - 2026-12-29

### Changed (breaking)

- **The JSON commands print one envelope, `{"ok", "data", "error"}`.** `feed`, `probe` and `latest --json` move their result under `data`. A failure sets `ok` to false and puts the exception type and its message in `error`. Bare `latest` still prints the URL alone. Read `.data[0].title` where a script read `.[0].title`.

### Added

- **The URL is positional.** `podcast-helper feed https://…` works on `feed`, `latest`, `stream`, `record` and `probe`. `--url` is still accepted, though giving both is a usage error.

### Changed

- **Dependencies keep a floor only.** No requirement has an upper bound any more (`os-helper>=4.3.0` instead of `os-helper>=4.3.0,<5`). A cap published on PyPI stays frozen there, so each major of a sibling forced a release of this package before the two would install together.
- **The JSON envelope comes from os-helper.** The command line builds on `os_helper.envelope` from os-helper 4.4.0, which replaces this package's own copy. What it prints stays the same.
- **Site URLs resolve through youtube-helper.** podcast-helper ran its own yt-dlp client, with no read timeout and no fallback. A stalled connection froze the stream for good. A "Sign in to confirm you're not a bot" refusal ended the call outright. `youtube_helper.resolve_direct_url()` now does the work, with youtube-helper's read timeout and its retry chain (browser User-Agent, other YouTube clients, cookies, Tor). From the next youtube-helper release on, a random pause of 1.5 to 4 s also separates two attempts. Direct media URLs, RSS enclosures included, still go straight to ffmpeg.
- **A feed without an extension is recognized before yt-dlp runs.** The `Content-Type` check on a URL such as `https://feeds.megaphone.fm/SHOW` used to run after yt-dlp had failed. It now runs first, in one HEAD request, so the feed host no longer receives one yt-dlp request per rung of the retry chain. A YouTube or SoundCloud URL pays that HEAD request too.
- **`cookies_from_browser` joins the retry chain.** It used to apply from the first attempt. It now feeds the cookies rung, after the attempts that read no browser data. youtube-helper 2.8.0 lacks this keyword. On that version, podcast-helper logs a warning naming `YOUTUBE_HELPER_COOKIES_FROM_BROWSER`, an environment variable with the same effect. Its `probe` command reports `ytdlp:unknown` in place of the extractor name.
- **`podcast-helper stream` refuses to write raw PCM into a terminal.** Raw PCM, the bare audio samples, fills a terminal with garbage. Without `--output` on a terminal, the command exits with a usage error that names the pipe to plug in (`| ffplay -f f32le -ar RATE -ac CHANNELS -`).
- **`podcast-helper-mcp` listens on port 8005 by default, instead of 8000.** Nine bricks of the suite shared port 8000, so no two of them ran side by side. The suite's Code Mode gateway, one MCP endpoint in front of every running brick, found none of them to reach. `--port` and `PODCAST_HELPER_PORT` choose another port as before.
- **The Windows console fix comes from os-helper.** The cp1252 fix of the previous release now calls os-helper's `console_never_refuses_a_character()` in place of a local copy of that function. os-helper 4.3.0 is the new minimum.
- **os-helper's `Catalog.render_page` draws the GUI page.** `render_gui` delegates to it. The page is identical to the byte, in French, in English and in an unknown language.
- **The MCP (Model Context Protocol) surface runs on FastMCP.** Installing the `[mcp]` extra now pulls `fastmcp` in place of `fastapi-mcp` and its `mcp<2` cap, which clashed with every package needing version 2 of the `mcp` library. Python 3.11 and later get fastmcp 4, built on `mcp` 2.x, while Python 3.10 gets fastmcp 3, which stays on `mcp` 1.x. Every HTTP route is published as a tool at the same `/mcp` path, as before.

### Fixed

- **The quick start stops after 10 s.** Decoding follows real time, so the example scrolled for 24 min. It now prints one line per second and stops after 10 s, checked on the NPR feed.
- **`podcast-helper-mcp` without its extra prints one line.** A missing extra ended in a traceback that buried the install command. The command, `--help` included, now prints that command (`pip install "podcast-helper[mcp]"`) on one line and exits 1. A library import of the module raises `ImportError` as before.

## [1.7.0] - 2026-12-07

### Added

- Every command line ends its `--help` on one line, after a blank one: `⭐️ on GitHub: https://github.com/warith-harchaoui/podcast-helper`. A test checks it for each console script. README.md and LISEZMOI.md carry one invitation to star the repository, right after the paragraph that says what the tool does.

### Changed

- Every module that logs declares `logger = logging.getLogger(__name__)` at the top and logs through it instead of `osh.info(...)`, so each record carries the module's dotted name rather than `os_helper`, and a CLI that configures its own package logger now sees them. Logging is still configured only in the entry point.
- CODING.md and CONTRIBUTING.md state the logging rule (a module logger, configuration only in the entry point) and the modern typing syntax (`list[dict]`, `str | None`).

### Fixed

- **`--help` survives a redirected Windows console.** Redirected on Windows (`--help > help.txt`, a CI log), stdout takes the cp1252 code page, which has neither ⭐️ nor →, so the last line of the help killed the command with a `UnicodeEncodeError`. stdout and stderr now print `?` for a character the code page lacks; a test replays the `--help` of each console script on a cp1252 stream.

## [1.6.5] - 2026-11-15

### Changed

- **No upper bound on Python any more.** `requires-python` was capped at
  `>=3.10,<3.14` with no recorded reason, which refused every newer Python at install
  time; it is now `>=3.10`. Badges and prerequisites say "Python 3.10 or later".

## [1.6.4] - 2026-11-05

### Fixed

- **`podcast-helper-mcp --help` started the server instead of answering.** The entry
  point read its bind from `PODCAST_HELPER_HOST` / `PODCAST_HELPER_PORT` and ignored its
  arguments, so `--help` (or any flag) launched uvicorn and never returned. It
  is now a click command: `--help` prints the options and exits, `--host` /
  `--port` set the bind, and with no flag the same environment variables and
  the same `127.0.0.1:8000` default apply as before. A test runs every console
  script with `--help` under a timeout.
- **`TRIGGERS.md` and the skill's `references/triggers.md` had drifted
  apart.** They are one catalogue again, identical at both paths, and
  `scripts/check_triggers.py` (run by the test suite) fails when they differ.
  The catalogue now says how a feed is recognised (extension, or
  `Content-Type` for extension-less feed URLs; the host names were never
  matched), lists every direct-audio extension and the `aac` archive format,
  names the probe kinds the code returns (`file`, `direct_audio`,
  `ytdlp:<extractor>`) and no longer says `stream` writes WAV.

## [1.6.3] - 2026-11-05

### Fixed

- `podcast-helper record --output` help and the `POST /record`
  `output_format` description listed `mp3/m4a/opus/ogg/flac/wav` and left out
  `aac`, which the codec table accepts.
- The MCP tool description (and the `/probe` docstring, the GUI comment)
  announced probe kinds `direct`, `rss` and `yt-dlp-<extractor>`. `probe`
  returns `file`, `direct_audio` or `ytdlp:<extractor>`; a feed resolves to its
  latest enclosure and reports that enclosure's kind.
- The Apple Podcasts refusal promised a resolver "for podcast-helper v0.3.0",
  a version long past; it now says the resolver is not built yet.
- `docker-compose.yml` tagged the image `podcast-helperocal`; it is now
  `podcast-helper:local`.

## [1.6.2] - 2026-11-04

### Fixed

- **A failing ffmpeg ended the stream as if the episode were over.** A missing
  file, an HTTP error, a fired `-rw_timeout`, an undecodable input or a
  `resample_quality="high"` on an ffmpeg without libsoxr all close ffmpeg's
  stdout exactly like a normal end does, and `extract_audio_stream` stopped
  there with one log line: the caller got an empty or truncated stream and no
  way to tell it from a complete one. The README's "a dead connection raises
  instead of hanging" was therefore untrue. The iterator now raises
  `RuntimeError` (exit code, seconds delivered, ffmpeg's last stderr lines)
  after the frames it did deliver; `podcast-helper record` / `stream` exit 1
  with an `Error:` line, `POST /record` answers 502. Leaving the loop with
  `break` never raises.
- **Leaving the loop early could hang forever.** With `realtime=False` ffmpeg
  runs ahead of the consumer; the unread stdout pipe filled, asyncio paused it
  and never saw its EOF, so `proc.wait()` (which waits for the pipes as well as
  the exit) blocked even after the kill. Measured: a `break` after the first
  frame of a ten-minute WAV wedged the interpreter at shutdown. stdout is now
  drained while ffmpeg is stopped, and the kill is itself bounded.
  EXAMPLES / EXEMPLES documented both defects as known; those caveats are gone.

### Documentation

- The skill (`SKILL.md`, `references/cli-reference.md`,
  `references/surfaces.md`) described a CLI that does not exist: positional
  URLs, `--limit`, `--channels`, `-o`, `--json` on `feed` and `probe`. Every verb
  takes `--url`, `feed` always prints JSON, `record` takes `--output`. Its
  Python examples read `Episode` as an object (`ep.title`) and iterated the
  async generator with a plain `for`; both now run as written.

## [1.6.1] - 2026-11-01

### Fixed

- **The published metadata capped `os-helper<4`, so nobody installing from the
  index could reach 4.0.0.** The ceiling was raised in this repository on
  2026-10-31, but a wheel's `Requires-Dist` is frozen at upload: until this
  release a fresh resolve still pulled os-helper 3.1.0 and the raised ceiling
  reached no installer at all. This release is what carries the `<5` to the
  index. This package never calls `hashfile` or `hashfolder`, the two functions whose
  contract 4.0.0 tightened, so the ceiling was the only thing in the way.

### Documentation

Brought the three document pairs onto the suite spine (CODING.md 16-18) and
re-checked every claim in them against the code rather than preserving it.

- `LISEZMOI.md`: `## Démarrage rapide` renamed `## Prise en main rapide`, two
  writing-charter commas before a clause-joining `et` / `ou` removed, and the
  "catalogue complet d'exemples" link repointed at `EXEMPLES.md` instead of the
  English `EXAMPLES.md`.
- `LANDSCAPE.md` / `PAYSAGE.md`: added `## Sources and as-of date` /
  `## Sources et date de relevé`. It separates the rows read from versions
  actually installed here (yt-dlp, feedparser, podcastparser, ffmpeg-python,
  ffmpeg) from the rows scored only against their own published scope, and
  attributes no version or benchmark to the latter. `## When to pick what`
  gained the honest alternative it was missing: `ffmpeg-python`, or
  `requests` + `ffmpeg` by hand.
- `EXAMPLES.md` / `EXEMPLES.md`: rewritten onto the rule-18 spine — language
  switch, `## Table of Contents`, `## Setup`, `## 1.`-numbered scenarios,
  `## Command line`, `## Troubleshooting` — and every snippet made to run. The
  previous version leaned on an `asr` / `vad` / `whisper` object that was never
  defined, and pasted episode titles and durations as if they had been
  measured. Snippets needing only ffmpeg and a local file are now executed and
  carry their real output; the ones needing the network say so and carry none.
- Both READMEs: the PyPI version was still advertised as v1.1.5, and the
  dependency prose claimed youtube-helper performed the yt-dlp resolution step.
  It does not — `streaming.py` imports `yt_dlp` directly, and youtube-helper is
  what pulls that chain into the environment. The vocal-helper relationship is
  now stated as what it is: a dependency of vocal-helper's `[stream]` extra,
  consumed through `sources.from_url`. The quick-start snippet no longer calls
  into an undefined `asr` object.
- Three behaviours found while checking the examples are written up under
  `## Troubleshooting`, because a reader will hit them: a source ffmpeg cannot
  open yields zero frames without raising; `resample_quality="high"` needs an
  ffmpeg built with `--enable-libsoxr` and fails the same silent way without
  it; and leaving a `realtime=False` loop early can hang at generator close.

## [1.6.0] - 2026-10-25

### Changed

- **One command line, built with click.** `podcast-helper` now runs the click
  implementation; the argparse CLI and the `podcast-helper-click` twin are gone,
  along with the `[cli]` extra. `click` moves into the core `dependencies`: the
  CLI is no longer optional, so its dependency cannot be either.

  Parity was verified before the removal by introspecting the two objects rather
  than by diffing help text — the `ArgumentParser` from `cli_argparse` loaded
  out of git, against the live `click.Group`. Both doors carried the same five
  verbs (`feed`, `latest`, `stream`, `record`, `probe`) and the same 22 flags
  across them, with zero mismatch; the only difference was in click's favour
  (`-V`, which argparse did not offer).

- `cli_click.py` is now `cli.py`, and `cli_argparse.py` is deleted. The module
  no longer guards `import click` behind a try/except install hint, and its
  docstring no longer describes itself as a twin of something that is gone.
- `os-helper` cap widened to `<4` (os-helper 3.0.0 dropped its own CLI).

### Fixed

Three help-text defects, none of them visible by reading the source — they only
showed up by running the command:

- `--help` described the tool as the "click twin of the argparse CLI. Same
  subcommands.", an architecture that no longer exists. It now says what the
  tool does.
- `-V` had no short form, though the argparse door offered `--version`.
- The rewritten group docstring first used RST markup (` ``--url`` `), which
  click prints verbatim: the double backticks reached the terminal as
  characters. Caught by reading the rendered help, not the file.

### Tests

`tests/test_cli.py` was rewritten rather than patched. The argparse half was
pure duplication — every scenario on that side had a click mirror, so nothing
was lost by dropping it — but the file grew five guards for faults this flip
could have introduced silently, each proven by breaking the property and
watching the test go red:

- `stream` with no `--output` writes **exactly** the concatenated raw f32le
  bytes to stdout and nothing else; with `--output`, stdout stays empty and the
  archive path goes to stderr. A single `click.echo` on the wrong stream
  corrupts the audio of every shell pipeline, and only a byte-level assertion
  sees it. These two drive `main()` with a replaced `sys.argv` and read the
  stream back with `capsysbinary`: `CliRunner` captures stdout as *text* and
  would re-encode the PCM it is supposed to be checking.
- `-h` produces byte-identical output to `--help`, and `-V` to `--version`.
- No subcommand's help leaks a numpydoc `Parameters` block: click renders the
  whole docstring, so such a section reaches users as one reflowed paragraph.

### Migration

`podcast-helper-click <verb>` becomes `podcast-helper <verb>` — same verbs, same
flags, same output. `pip install "podcast-helper[cli]"` now fails on an unknown
extra; plain `pip install podcast-helper` carries the CLI.

## [1.5.0] - 2026-10-21

### Changed

- **The GUI's strings moved from `locales/i18n.yaml` to a `gettext`
  catalogue**, the suite-wide mechanism as of os-helper 2.6.0. The English is
  now the source, written in the markup itself as `{{_("…")}}`; the French
  lives in `podcast_helper/locales/fr/LC_MESSAGES/podcast_helper.po` and is
  read through `os_helper.Catalog`.

  A string the French catalogue has not caught up with renders as **readable
  English** instead of as a key. The cost is the mirror image — rewording the
  English orphans its French entry, and gettext would quietly serve the
  English — so `tests/test_gui_i18n.py` hands every source string to
  `Catalog.problems`, which names both halves of that fault.

  The feed URL placeholder is written in the markup directly: it is the same
  example in every language. The language toggle is computed rather than
  translated — its three parts all mean "the other language", which is data,
  not copy.

- `tests/test_api.py` read the page's name through the old loader; it now takes
  it from the rendered `<title>`, which arrives already escaped the way the
  page escapes it — the French title carries an apostrophe.

## [1.4.2] - 2026-10-21

### Changed

- **`POST /stream` and `POST /record` rename `mono` to `stereo`, and the old
  name is now a 400.** FastAPI **0.147.0** (2026-10-19) changed how omitted
  boolean form fields resolve: they are read as `False` "matching unchecked
  HTML checkboxes", explicitly "including required fields and fields with
  defaults of `True` or `None`" (PR #16523).

  `mono` was declared `bool = Form(True)` on both endpoints. Every client that
  left it out got `mono=False` instead, so the PCM came back with the source's
  native channel count: frames of shape `(n, channels)` where a downstream VAD
  or ASR frontend expects `(n,)`, and an archive at two channels where one was
  asked for. `/stream` even advertised the wrong answer in its own
  `X-Channels` header.

  Declaring the field `bool | None = Form(None)` does not escape it — the
  upstream note names that case too. An off-by-default flag is the only shape
  the new semantics cannot invert, so the wire field is now `stereo`, matching
  the CLI's existing `--mono/--stereo` pair. Omitting it still means mono, as
  documented.

  Sending the retired `mono` is a **400** naming the replacement, rather than
  being ignored: FastAPI drops unknown form fields, so a client asking for
  `mono=false` would otherwise have been silently downmixed.

  MINOR rather than MAJOR deliberately: `extract_audio_stream(..., to_mono=)`
  in the Python API is untouched and no default behaviour is reversed; the
  change restores the documented default upstream had inverted. Only HTTP
  callers that named the flag explicitly are affected, and loudly.

## [1.4.1] - 2026-10-21

### Fixed

- **The declared `os-helper` floor was a lie as of 1.4.0.** It read
  `>=2.0.0`, while the GUI released one commit earlier resolves every string
  through `os_helper.Locales` — which landed in os-helper **2.4.0**. A user
  installing against os-helper 2.0.x gets an `AttributeError` out of the
  `/gui` route.

  Nothing would have caught it: pip resolves the NEWEST os-helper, never the
  floor, so neither CI nor a developer machine ever installs the version the
  declaration permits. The build was green the whole time.

  `tests/test_gui_i18n.py` now asserts the floor against the feature that
  needs it, so the next member to adopt a new os-helper API cannot forget.
  Verified by lowering the line and watching the guard fire.

## [1.4.0] - 2026-10-21

### Added

- **The episode-browser GUI speaks French and English.** Every string it shows
  now comes from `podcast_helper/locales/i18n.yaml` through
  `os_helper.Locales`, the loader shared across the suite (CODING.md 21.3),
  instead of being written into the markup. `GET /gui?lang=fr|en` picks the
  language; anything the file does not carry — including a mistyped code and
  the empty default — falls back to the declared default locale, so a bad
  `?lang=` returns a page rather than a 500. A flag in the header toggles
  between the two.

  The template is tokenised (`{{TOKEN}}` in HTML, a `T` object for the
  script), so one piece of markup serves both languages and a translator never
  opens a Python file. The script's strings are injected as JSON rather than
  substituted as text: it is the encoding an apostrophe cannot break out of,
  and French copy is full of them. Six of them carry named fields (`{title}`,
  `{count}`, `{error}`, `{kind}`, `{live}`) rather than being concatenated, so
  a translator can reorder the sentence.

  `GUI_HTML` still resolves, via a module-level `__getattr__` that renders on
  access — importers that predate this keep working, and the locale file is
  not read by callers that never serve the GUI.

### Fixed

- **CI had been red since 2026-10-19 on a lint error no local check could
  see.** `pyproject.toml` excluded `tests` from ruff while the CI workflow
  lint step named `tests` explicitly — and an explicitly-passed path overrides
  the exclusion. So CI was strictly stricter than the `ruff check .` that the
  pre-push hook and every developer run: a `C408` in `tests/test_v02_features.py`
  failed every build while the working tree reported "All checks passed".

  Fixed in both directions, so there is one definition of clean: the `dict()`
  call became a literal, `tests` is no longer excluded (it costs exactly that
  one finding — measured, not assumed), and the workflow now runs `ruff check .`
  like everything else, reading its scope from `pyproject.toml` rather than
  from a hand-written file list that can drift away from it.

- **Two GUI tests asserted the default language rather than the page's
  identity.** They looked for the literal `"episode browser"`, which is no
  longer what a French default renders. They now ask the locale file what the
  page is called — escaped the way the page escapes it, since the French title
  carries an apostrophe.

### Notes

- `[tool.setuptools.package-data]` did not exist in this project; the locale
  file is the first non-`.py` file the package ships, and it is declared there
  now. Verified the way the sibling defect was found: the built wheel was
  opened and the file found inside it. best-engine-ai-helper published wheels
  containing none of its five data files until 1.6.1 because its patterns
  resolved against the repository root rather than against a package.

## [1.3.0] - 2026-10-19

### Fixed

- **A negative `max_episodes` silently inverted the cap.** `feed()` ended with
  `episodes[:max_episodes]`, and in Python `episodes[:-1]` is "everything but
  the last" — so a negative value was not a cap at all, it dropped the N
  *oldest* episodes and returned the rest. On a 5-episode feed, `-1` returned 4
  and `-3` returned 2: neither an error nor an empty list. Because `feed()`
  sorts newest-first the dropped episodes are the oldest, so the caller got
  *almost* everything, which is the hardest version of this to notice.

  Reachable from every surface: the HTTP query had no lower bound, both CLIs
  took a bare `type=int`, and MCP calls the same function. Now rejected at each
  of them — `ValueError` in `feed()`, `ge=0` on `GET /feed` (a 422 from the
  validation layer rather than a 502 from the broad handler, since the feed is
  not what is broken), `click.IntRange(min=0)` in the click CLI and an
  equivalent `type=` validator in the argparse twin, so both fail before the
  network call. `0` stays legal: "at most zero episodes" is coherent.

- **`_parse_duration` clamped negatives only for numeric input.** The numeric
  branch did `max(0, int(raw))`; the three string branches did not, so
  `"-100"` returned −100 and `"-1:30"` returned −30 while the integer `-5`
  returned 0. `<itunes:duration>` is author-supplied free text, which makes the
  string path the normal one — the function had decided a negative duration is
  nonsense and then applied that decision on the path least likely to be taken.
  All branches now clamp.

### Documentation

- **README / LISEZMOI gain a "When a stream stalls" section.**
  `PODCAST_HELPER_RW_TIMEOUT` shipped in 1.2.0 but was documented nowhere, so
  the one knob that helps with a stalled stream was undiscoverable. Includes the
  caveat that a four-hour stall was observed with the bound already set.

## [1.2.0] - 2026-10-18

### Fixed

- **A stalled network read could hang the stream forever.** ffmpeg applies no I/O
  timeout unless asked, so a connection the remote has half-closed is waited on
  indefinitely: ffmpeg sits at 0 % CPU holding an `ESTABLISHED` socket that will
  never deliver another byte, and the consumer waits on a pipe that will never
  close.

  Caught while auditing the suite. Two ffmpeg children stayed idle for six minutes
  inside a vocal-helper test that wrapped them in `asyncio.wait_for(90 s)` — a
  bound that could not fire, because cancelling a coroutine cannot interrupt a
  synchronously blocked read. An in-process timeout is not a substitute for
  bounding the read itself.

  `_build_ffmpeg_cmd` now passes `-rw_timeout` ahead of `-i` for network sources
  (60 s, `PODCAST_HELPER_RW_TIMEOUT` in seconds to change it, `0` to opt out).
  Local paths are left alone: a file on disk cannot stall on a socket. The same
  class of bug was fixed in the same sweep in `youtube-helper` and
  `youtube-helper-rs`, which drive yt-dlp over the same kind of connection.

  **This bounds the read; it does not make a stall impossible.** A later run
  stalled for over four hours on a `googlevideo.com` URL with
  `-rw_timeout 60000000` present on its ffmpeg command line, so the option does
  not cover every way that CDN can go quiet. Treat it as removing the common
  case, not as a guarantee: anything that *must* finish — a scheduled job, a
  push gate — still needs a bound it owns, outside the process.

## [1.1.6] - 2026-09-03

### Fixed

- **`POST /record` path traversal**: the endpoint built its archive
  filename from the client-supplied `output_format` field with no real
  validation, so a value like `"../../../../tmp/pwned.mp3"` could make
  ffmpeg write outside the request's own temp directory — an
  arbitrary-file-write reachable over HTTP (the API is documented to run
  bound to `0.0.0.0`, not just localhost). Now validates `output_format`
  against the exact codec table the endpoint already uses, so only a
  fixed, separator-free set of extensions (`mp3`, `m4a`, `aac`, `opus`,
  `ogg`, `flac`, `wav`) is ever accepted.

## [1.1.5] - 2026-08-25

### Fixed

- **`to_mono=False` on a mono source silently produced 1-D frames.** The
  reshape at the bottom of `extract_audio_stream` keyed off `n_channels > 1`
  instead of the `to_mono` flag itself, so a source that happened to be
  mono (`n_channels == 1`) consumed with `to_mono=False` came back as a
  flat `(n_samples,)` array, exactly the shape documented for
  `to_mono=True`. A downstream consumer branching on `pcm.ndim` to tell
  "downmixed" apart from "native channels preserved" (vocal-helper does
  this) would silently mis-handle that frame. The reshape now keys off
  `to_mono`, so `to_mono=False` always yields a 2-D array, `(n_samples, 1)`
  for a mono source, matching the `PcmFrame` docstring. Added a regression
  test (`test_to_mono_false_mono_source_still_yields_2d_frames`).

## [1.1.4] - 2026-08-17

### Fixed

- **Extension-less feed URLs now resolve correctly.** `_looks_like_feed_url`
  only matched `.xml`/`.rss`/`.atom` extensions, so real-world feeds served at
  extension-less paths (Megaphone, Libsyn, Anchor/Spotify-for-Podcasters,
  e.g. `feeds.megaphone.fm/SHOWNAME`) fell through to yt-dlp resolution,
  which can't parse raw RSS/Atom and failed with a confusing `RuntimeError`,
  despite `_FEED_CONTENT_TYPE_SUBSTRINGS` already existing in the source,
  unused, clearly meant for exactly this. Added a `Content-Type` HEAD-probe
  fallback that only fires when yt-dlp couldn't resolve the URL, so the
  common case (real yt-dlp media URLs) never pays the extra round-trip, and
  a probe failure never masks the original yt-dlp error.

### Docs

- Glossed PCM, ASR, VAD, and HLS at first appearance across README.md,
  LISEZMOI.md, EXAMPLES.md, EXEMPLES.md, GUI.md, and TRIGGERS.md; the
  signal-processing section now explains what aliasing actually is instead
  of only naming the theorem behind the anti-aliasing filter. Fixed a
  handful of punctuation-dash asides in LANDSCAPE.md/PAYSAGE.md.

## [1.1.3] - 2026-08-15

### Fixed

- **CLI**: a library exception now prints one clean `Error: ...` line to
  stderr and exits 1, instead of a raw Python traceback, on both CLI
  twins. `podcast-helper-click`'s console-script entry point now points at
  a new `cli_click.main()` wrapper (was the bare `cli` group).

## [1.1.2] - 2026-08-13

### Fixed

- **`extract_audio_stream` could deadlock on long/live sources**: stderr was
  only drained *after* the stdout read loop exited. If ffmpeg wrote enough
  to stderr (warnings, reconnects) to fill the OS pipe buffer, the child
  blocked on its stderr write and the whole stream hung forever. stderr is
  now drained concurrently in the background for the life of the stream.
  Added a regression test that reliably reproduces the deadlock against the
  old implementation (confirmed by manual reproduction) and must complete
  quickly against the fix.
- **A broken integration test** (`test_feed_returns_episodes_sorted_newest_first`)
  always raised `AttributeError`: `from podcast_helper import feed as
  feed_module` binds the `feed` *function* re-exported by `__init__.py`, not
  the `feed` submodule of the same name — `feed_module.feed(...)` doesn't
  exist. Call the function directly instead.

## [1.1.1] - 2026-08-09

### Fixed

- **`tests/test_streaming.py` used the deprecated
  `asyncio.get_event_loop().run_until_complete(...)`** (no current event
  loop on this Python, `DeprecationWarning` on every run). Switched to
  `asyncio.run(...)`.

## [1.1.0] - 2026-08-07

### Added

- **MCP surface** (`podcast_helper.mcp`, `[mcp]` extra, entry point
  `podcast-helper-mcp`): exposes the existing FastAPI app (`feed`, `latest`,
  `probe`, `stream`, `record`) as MCP tools via `fastapi-mcp`, so any
  MCP-aware agent host can call them directly. Mirrors the pattern already
  shipped in `standpoint` / `vocal-helper` / `md2star` / `os-helper`. Closes
  the CLI/API/MCP surface gap flagged in `ai-helpers/.private/do.md` §7.

## [1.0.0] - 2026-08-02

First stable release. The URL-in → PCM-out contract (`extract_audio_stream` and
friends) has been stable across the 0.x line; 1.0.0 commits to it on the 2.x
suite foundation.

### Changed

- **Adopts the 2.x suite majors:** `youtube-helper>=2.0.0,<3` (was `>=1.3.4`) and
  `os-helper>=2.0.0,<3` (was `>=1.5.0`), bringing the hardened logging / file /
  smart-download foundation and youtube-helper's 2.x source resolution.
- Development status promoted to Production/Stable.
- CI test matrix trimmed to a single Python (the full sweep runs locally before
  push); lint stays fully blocking (`ruff check` + `ruff format --check`).

### Fixed

- README / LISEZMOI / EXAMPLES install commands no longer self-pin to a git tag
  (`@v0.5.0`); they use `pip install podcast-helper`, which always resolves to
  the latest published release.

### Added

- `tests/test_readme_install_pin.py` guards against the stale git self-pin ever
  returning to any Markdown file.

## [0.5.1] - 2026-08-01

### Removed

- **Agent skill dropped from the public repo.** Without an MCP surface,
  the Claude/OpenCode skill (`skills/`) no longer earns its keep as public
  distribution — moved to the gitignored `.private/skills/` (kept locally
  as reference, never published). `TRIGGERS.md` stays public; its
  skill-specific framing and dead `skills/` links are removed.

## [0.5.0] - 2026-08-01

### Removed

- **MCP surface dropped.** `fastapi-mcp`'s latest release (0.4.0) is
  incompatible with the latest `mcp` SDK (`Server.__init__()` signature
  mismatch), breaking CI with no available version pairing to pin around.
  Removed `podcast_helper/mcp.py`, the `podcast-helper-mcp` entry point, the
  `mcp` extra, and every doc/skill mention. The library, both CLIs, the
  FastAPI HTTP surface, and the browser GUI are unaffected — podcast-helper
  now ships **four** surfaces instead of five.

## [0.4.0] - 2026-07-20

### Added

- **Browser GUI — episode browser** served at `GET /gui` by the FastAPI app
  (`[api]` extra). A self-contained single-page client (Tailwind via CDN +
  vanilla ES-module JS, no build step) defined in `podcast_helper/gui.py`:
  paste a feed / RSS / audio / yt-dlp URL → **List episodes** (calls `/feed`) →
  click an episode to see its metadata and play the enclosure inline in an
  `<audio>` element → **Record to file** (calls `/record`) to download a
  compressed archive; **Probe** classifies any URL (calls `/probe`). Adds zero
  server-side logic — it is a thin client over the existing endpoints. `GET /`
  now redirects to `/gui`.
- **Agent skill** (`skills/podcast-helper/`) packaging podcast-helper as an
  installable **Claude Skill** and **OpenCode skill**: `SKILL.md` (frontmatter
  with an exhaustive third-person TRIGGER + SKIP description) plus progressive-
  disclosure references (`cli-reference.md`, `surfaces.md`, `triggers.md`) and
  an install `skills/README.md` (symlink to `~/.claude/skills` and
  `~/.opencode/skills`).
- **`TRIGGERS.md`** at the repo root — the exhaustive, auditable catalogue of
  phrasings, commands, functions, accepted URLs and SKIP boundaries; referenced
  from both `README.md` and `LISEZMOI.md`.

### Changed

- The FastAPI app `version` is now read dynamically from
  `importlib.metadata.version("podcast-helper")` instead of a hard-coded string,
  so the OpenAPI version can never drift from `pyproject.toml` again (was stale
  at `0.3.3`).
- README / LISEZMOI: the surfaces table now lists **five** surfaces (adds the
  GUI row + a dedicated GUI section), the Local-first badge + Promise / La
  promesse sections were added, the duplicated roadmap row was removed, and
  source-install pins bumped to `v0.4.0`.

### Tests

- `tests/test_api.py`: GUI-route smoke tests (`GET /gui` returns 200 HTML wiring
  `/feed` + `/probe` + `/record`; `GET /` resolves to the browser).

## [0.3.6] - 2026-07-18

### Documentation

- Complete Numpy-style docstrings across the package per CODING.md (CLI
  handlers, feed/streaming/api private helpers).

## [0.3.5] - 2026-07-15

### Documentation

- Harmonize README/LISEZMOI to the AI Helpers common structure (single H1,
  source install pinned to v0.3.5, PyPI-coming-soon note); no code changes.

## [0.3.4] - 2026-07-14

### Changed
- Add `os-helper>=1.5.0` as a declared dependency and route library logging
  through the os-helper logging surface (`osh.info/warning/error`); flip the
  `youtube-helper` dependency from `git+https` to a PyPI version specifier so
  the package installs from PyPI.

### Maintenance
- Apply the project coding standards across the package and `tests/` (Numpy
  docstrings, full typing, comment density above the floor); make the CI ruff
  job blocking. Refresh the project logo asset.

## [0.3.3] - 2026-07-08

### Documentation

- Cross-platform Install prerequisites (macOS / Ubuntu / Windows).

## [0.3.2] - 2026-07-07

### Changed

- Bump youtube-helper pin to v1.3.2 (audio-helper v1.5.4: any-format decode).

## [0.3.1] - 2026-07-07

## [0.2.0] - 2026-06-29

### Added

- `extract_audio_stream(url, ..., speed=1.0)` — new `speed` parameter
  for VOD only. Implemented via ffmpeg's `atempo=` filter so the pitch
  is preserved (no chipmunk effect). `speed > 1.0` speeds up (e.g.
  `2.0` for 2× ASR throughput); `0 < speed < 1.0` slows down (e.g.
  `0.5` for proofreading). Outside `[0.5, 100]` the chain wraps
  multiple `atempo` filters whose product equals `speed`. Raises
  `ValueError` on live streams — you can't fast-forward past the live
  edge, and slowing down lets the consumer fall behind unboundedly.
  Implicitly disables `-re` realtime pacing when `speed != 1.0`.
- `extract_audio_stream(url, ..., record_to=<path>)` — new `record_to`
  parameter that writes a **parallel compressed archive** of the same
  audio to disk while the live PCM stream is consumed. Implemented via
  ffmpeg's native multi-output (one decode, two encoder paths, no
  extra subprocess). Codec is picked from the extension: `.mp3` (mp3,
  128 kbps), `.m4a` / `.aac` (aac, 128 kbps), `.opus` (opus, 96 kbps),
  `.ogg` (vorbis quality 5), `.flac` (lossless), `.wav` (pcm_s16le).
  The archive is `target_sample_rate` / `to_mono` / `speed`-coherent
  with the live PCM (same filter chain). Works for both VOD and live
  (live archives grow for the duration of the stream).

### Tests

- `tests/test_v02_features.py` — 22 unit tests covering `atempo`
  chaining edge cases at the `[0.5, 2.0]` boundaries, codec dispatch
  for every supported archive extension, the augmented
  `_build_ffmpeg_cmd` output shape, and the public
  `extract_audio_stream` validation paths (live-stream rejection,
  non-positive speed, unknown archive extension). Network-free.

## [0.1.4] - 2026-06-29

### Changed

- Bump `youtube-helper` pin from `v1.1.2` to `v1.2.0` — picks up the
  new `extract_frames_stream` wrapper (not used by podcast-helper
  directly, but the transitive `video-helper` v1.5.1 → v1.5.2 bump
  unblocks URL-aware frame extraction for downstream users mixing
  podcast-helper + video-helper in the same env).

## [0.1.3] - 2026-06-29 — superseded by 0.1.4

### Documentation

- Establish suite-wide Python coding-style mandate in `CONTRIBUTING.md`:
  numpy-style docstrings on every function and class, module-level
  docstring header (with usage example + author), full type annotations,
  generous explanatory comments.
- `EXAMPLES.md` cookbook present at the repo root and linked from
  README + LISEZMOI.
- `print(...)` in docs (EXAMPLES.md / README / LISEZMOI) is followed by
  a `#`-comment showing the expected output (doctest / REPL style);
  library `.py` code uses `osh.info` / `osh.warning` / `osh.error`
  instead of bare `print`.
- Every `brew install <pkg>` mention is paired with a brew.sh hint when
  not already obvious from context.
- `.gitignore` updated to drop accidental `*config.json` commits while
  keeping `*config.json.example` templates tracked.

### Changed

- Add GitHub Actions CI.

## [0.1.1] - 2026-06-29

### Changed

- Switch dep from `yt-helper @ v1.1.0` to `youtube-helper @ v1.1.0`
  (upstream rename). Python module name changes transitively:
  `import yt_helper` → `import youtube_helper`.
- Drop `setup.py` (sole source of truth is `pyproject.toml`).

## [0.1.0] - 2026-06-28

First release.

### Features at release

- `extract_audio_stream(url, ...)` — universal audio-stream
  consumer. URL-in → async PCM-out for:
    - local files
    - direct audio URLs (HTTP/HTTPS)
    - RSS / Atom feed URLs (auto-picks the latest episode)
    - any yt-dlp-supported source (YouTube, Vimeo, Twitch,
      SoundCloud, …)
- Backends: ffmpeg + libswresample + libsoxr for
  Shannon-correct resampling with anti-aliasing low-pass at the
  new Nyquist.
- Output: source-native channels OR canonical mono downmix.
- Feed-parsing: `feedparser` + `podcastparser` (so `extract` works
  on RSS URLs not only direct media).
