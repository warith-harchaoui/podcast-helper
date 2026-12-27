# Podcast Helper

[🇫🇷](https://github.com/warith-harchaoui/podcast-helper/blob/main/LISEZMOI.md) · [🇬🇧](https://github.com/warith-harchaoui/podcast-helper/blob/main/README.md)

[![CI](https://github.com/warith-harchaoui/podcast-helper/actions/workflows/ci.yml/badge.svg)](https://github.com/warith-harchaoui/podcast-helper/actions/workflows/ci.yml) [![License: BSD-3-Clause](https://img.shields.io/badge/License-BSD%203--Clause-blue.svg)](https://github.com/warith-harchaoui/podcast-helper/blob/main/LICENSE) [![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](#) [![Local-first](https://img.shields.io/badge/privacy-local--first-2f6f5e.svg)](#la-promesse)

`Podcast Helper` fait partie d'une collection de bibliothèques appelée `AI Helpers`, développée pour bâtir des applications d'intelligence artificielle.

## La promesse

**Local d'abord, par conception.** podcast-helper s'exécute entièrement sur votre machine : il ne récupère que les épisodes et les flux que vous demandez et les traite localement. Vos données ne partent jamais vers un service tiers, il n'y a aucune télémétrie, aucun compte, aucun verrouillage propriétaire dans le cloud. Fait partie de la suite [AI Helpers](https://github.com/warith-harchaoui/ai-helpers) : la souveraineté sur vos données grâce à l'open source local d'abord.

Consommateur universel de flux audio, pour les podcasts puis toute URL porteuse d'audio : **URL en entrée, PCM en sortie**.

Laissez une [⭐️](https://github.com/warith-harchaoui/podcast-helper) sur GitHub si mon aide le mérite.

Le PCM — modulation par impulsions codées — est le flux brut d'échantillons audio non compressés qu'attendent les modèles de reconnaissance vocale puis d'analyse audio, à la différence d'un fichier compressé comme un MP3.

Quatre familles de sources entrent :

| Source | Exemples |
|---|---|
| **Fichier local** | un chemin sur le disque |
| **URL audio directe** | enclosure RSS MP3, M4A, Opus, WAV, HLS m3u8 |
| **Flux RSS ou Atom** | le dernier épisode est sélectionné automatiquement |
| **Tout ce que `yt-dlp` sait lire** | YouTube, Vimeo, SoundCloud, Twitch VOD ainsi que live, parmi beaucoup d'autres |

Deux sont refusées d'emblée, avec une indication claire plutôt qu'un échec obscur : Spotify (verrouillé par DRM) puis Apple Podcasts (une page de catalogue). Le contournement, dans les deux cas, est le flux RSS de l'émission.

[🌍 AI Helpers](https://deraison.ai/ai-helpers)

[![logo](https://raw.githubusercontent.com/warith-harchaoui/podcast-helper/main/assets/logo.png)](https://deraison.ai/ai-helpers)

## Documentation

[💻 Documentation](https://deraison.ai/ai-helpers/docs/podcast-helper-doc/)

[🗺️ Paysage](https://github.com/warith-harchaoui/podcast-helper/blob/main/PAYSAGE.md)

[📋 Exemples](https://github.com/warith-harchaoui/podcast-helper/blob/main/EXEMPLES.md)

## Éprouvé en production

`podcast-helper` est publié sur [PyPI](https://pypi.org/project/podcast-helper/) avec des tags versionnés selon le versionnage sémantique (actuellement v1.7.0), ce qui fait qu'une plage figée comme `podcast-helper>=1.6.0,<2` reste stable dans le temps. L'intégration continue est au vert sur `main` : `pytest` puis `ruff check` doivent tous deux passer avant qu'une contribution soit intégrée.

Deux sœurs de la même suite AI Helpers sont des dépendances déclarées :

- [os-helper](https://github.com/warith-harchaoui/os-helper) — appelée directement pour la journalisation puis les vérifications de fichiers ;
- [youtube-helper](https://github.com/warith-harchaoui/youtube-helper) — ce qui amène la chaîne `yt-dlp` + ffmpeg dans l'environnement. À noter : le code de résolution d'URL importe `yt_dlp` lui-même plutôt que de passer par l'API de youtube-helper.

Dans l'autre sens, [vocal-helper](https://github.com/warith-harchaoui/vocal-helper) (transcription avec étiquetage des locuteurs) dépend de podcast-helper via son extra `[stream]`, où `sources.from_url` enveloppe `extract_audio_stream` pour chaque URL qu'il ingère.

## Pourquoi cette bibliothèque

Les pipelines audio de podcasts commencent souvent par la même demande, quelle que soit l'étape suivante :

> *« donne-moi un flux de frames PCM depuis cette URL, que ce soit un lien `.mp3`, un flux RSS, une vidéo YouTube ou un podcast hébergé sur un CDN inconnu »*

Cette étape suivante est généralement l'une de celles-ci :

- la **reconnaissance vocale automatique** (_Automatic Speech Recognition_, ASR) — mettre la parole en texte ;
- la **diarisation** — étiqueter qui parle puis quand ;
- la **détection d'activité vocale** (_Voice Activity Detection_, VAD) — repérer les passages où il y a effectivement de la parole, avant de lancer dessus les modèles plus lourds ;
- le **résumé** ou l'**indexation** pour la recherche.

Cette bibliothèque, c'est cette demande-là, satisfaite : `extract_audio_stream`, plus les petits utilitaires autour (`feed`, `latest_episode`) qui rendent les sources RSS agréables à manipuler.

## Comment ça marche

![Comment podcast-helper fonctionne : n'importe quelle source audio en entrée, un seul flux PCM en sortie](https://raw.githubusercontent.com/warith-harchaoui/podcast-helper/main/assets/diagrams/comment-ca-marche.png)

## Installation

**Prérequis :** **Python 3.10 ou plus récent**, **git** et **ffmpeg**, multiplateforme :

- 🍎 **macOS** ([Homebrew](https://brew.sh)) : `brew install python git ffmpeg`
- 🐧 **Ubuntu/Debian** : `sudo apt update && sudo apt install -y python3 python3-pip git ffmpeg`
- 🪟 **Windows** (PowerShell) : `winget install Python.Python.3.12 Git.Git Gyan.FFmpeg`

On recommande de travailler dans un environnement Python. Si vous ne savez pas en créer un, voir [🥸 Conseils techniques](https://deraison.ai/4ml/#install).

### Depuis PyPI (recommandé)

```bash
# Bibliothèque de base
pip install podcast-helper

# Surfaces optionnelles (la ligne de commande vient avec la base)
pip install "podcast-helper[api]"
pip install "podcast-helper[mcp]"
```

Ceci tire [youtube-helper](https://github.com/warith-harchaoui/youtube-helper) (et transitivement `yt-dlp`, [os-helper](https://github.com/warith-harchaoui/os-helper), [audio-helper](https://github.com/warith-harchaoui/audio-helper), [video-helper](https://github.com/warith-harchaoui/video-helper)), ainsi que [feedparser](https://feedparser.readthedocs.io/) et [podcastparser](https://podcastparser.readthedocs.io/) pour le RSS.

### Depuis les sources (sans PyPI)

```bash
git clone https://github.com/warith-harchaoui/podcast-helper.git
cd podcast-helper
pip install -e .

# Surfaces optionnelles (la ligne de commande vient avec la base)
pip install -e ".[api]"
pip install -e ".[mcp]"
```

## Prise en main rapide

```python
import asyncio

import numpy as np
import podcast_helper as ph


async def main():
    # Passez *n'importe quelle* URL : fichier, mp3 direct, flux RSS, YouTube, SoundCloud, Twitch VOD.
    async for frame in ph.extract_audio_stream(
        "https://feeds.npr.org/510289/podcast.xml",  # ← RSS, sélectionne le dernier épisode
        target_sample_rate=16000,
        to_mono=True,
        frame_ms=20,
    ):
        # frame["pcm"] : np.float32 (320,) pour 20ms @ 16kHz
        # frame["t_abs_s"] : 0.0, 0.02, 0.04, ...
        level = float(np.sqrt(np.mean(frame["pcm"] ** 2)))
        if round(frame["t_abs_s"] * 1000) % 1000 == 0:  # une ligne par seconde, pas 50
            print(f"{frame['t_abs_s']:6.2f}s  rms={level:.3f}")
        if frame["t_abs_s"] >= 10:  # le décodage suit le temps réel : arrêt après 10 s
            break


asyncio.run(main())
```

Remplacez le `print` par un appel vers votre propre étage de reconnaissance
vocale, de détection d'activité vocale ou de diarisation : rien d'autre ne
change dans la boucle.

Pour le catalogue complet d'exemples (RSS, sources yt-dlp, flux live, stéréo / multicanal, anti-repliement, pipelines ASR / VAD / résumé en aval), voir [📋 EXEMPLES.md](https://github.com/warith-harchaoui/podcast-helper/blob/main/EXEMPLES.md).

## URLs acceptées

| Source | Détection | Ce qui se passe |
|---|---|---|
| **Fichier local** / `file://` | chemin existant sur disque OU schéma `file://` | ffmpeg l'ouvre directement. |
| **URL audio directe** (`.mp3`, `.m4a`, `.opus`, `.wav`, `.m3u8`, …) | l'extension de l'URL est un conteneur audio connu | ffmpeg l'ouvre directement avec vos éventuels `headers=`. |
| **Flux RSS / Atom** (`.xml`, `.rss`, `.atom`) | l'extension de l'URL est un conteneur de flux connu ; une URL sans extension que yt-dlp ne sait pas résoudre est reconnue à son `Content-Type` RSS / Atom / XML | `podcastparser` (repli : `feedparser`) le parse ; l'enclosure du dernier épisode est récupérée. |
| **YouTube / Vimeo / SoundCloud / Twitch VOD / Twitch live / …** | l'extracteur yt-dlp l'identifie | yt-dlp choisit `bestaudio*`, passe l'URL directe + les headers à ffmpeg. |
| **URL web générique** (tout le reste) | extracteur `generic` de yt-dlp | URL utilisée telle quelle. |
| **Spotify** (open.spotify.com) | match par hostname | `NotImplementedError` : l'audio Spotify est verrouillé par DRM. Utilisez le flux RSS de l'émission s'il existe. |
| **Apple Podcasts** (podcasts.apple.com) | match par hostname | `NotImplementedError` : les URL Apple pointent vers le catalogue, pas vers l'audio. Utilisez le flux RSS de l'émission (lié sur son site ou via `getrssfeed.com` / Podcast Index). |

## Correction du traitement du signal

Quand `target_sample_rate` diffère du taux source, la conversion est effectuée par `libswresample` (par défaut) ou `libsoxr` (`resample_quality="high"`).

Les deux appliquent un **filtre passe-bas anti-repliement à la nouvelle fréquence de Nyquist** avant décimation. Cette fréquence vaut `target_sample_rate / 2` : le plafond que le théorème d'échantillonnage fixe pour la fréquence la plus haute qu'un taux donné peut représenter.

Pourquoi le filtre doit venir d'abord : tout contenu au-dessus de ce plafond est retiré *avant* que le taux ne baisse, car sinon il se replierait vers le bas dans la plage audible sous forme de bruit parasite. Cet artefact porte un nom, le repliement.

Le sous-échantillonnage naïf — écarter des échantillons sans ce filtre — saute cette étape puis laisse passer le repliement. Il n'est jamais utilisé ici.

La gestion des canaux a exactement deux modes, sans upmix synthétique :

| `to_mono` | Forme de sortie | Ce que fait ffmpeg |
|---|---|---|
| `True` (défaut) | `(n_samples,)` | Downmix standard (stéréo → L+R à -3 dB, 5.1 → mix ITU) |
| `False` | `(n_samples, n_channels)` entrelacé | Préserve le nombre natif de canaux de la source |

## Travailler explicitement avec les flux RSS

Si vous voulez inspecter ou choisir les épisodes vous-même :

```python
import podcast_helper as ph

# Liste complète des épisodes, du plus récent au plus ancien
episodes = ph.feed("https://feeds.npr.org/510289/podcast.xml", max_episodes=20)
for ep in episodes:
    print(ep["published_at"], "|", ep["title"], "|", ep["duration_seconds"], "s")

# Ou juste le dernier
ep = ph.latest_episode("https://feeds.npr.org/510289/podcast.xml")
print(ep["title"], "→", ep["enclosure_url"])

# Puis streamer son audio
import asyncio


async def main():
    async for frame in ph.extract_audio_stream(ep["enclosure_url"]):
        ...


asyncio.run(main())
```

Chaque dictionnaire `Episode` a un schéma normalisé indépendamment de la variante du flux :

```
{guid, title, description, link, published_at (ISO UTC),
 duration_seconds, enclosure_url, enclosure_type, enclosure_size_bytes,
 image_url}
```

## Exposition multi-surface

`podcast-helper` expose les mêmes fonctions publiques via cinq
surfaces interchangeables ; choisissez celle qui convient à l'appelant.

| Surface | Point d'entrée | Extra | Idéal pour |
|---|---|---|---|
| Bibliothèque (itérateur async) | `import podcast_helper as ph` | aucun | code Python, notebooks, ASR / VAD / résumé en aval |
| CLI | `podcast-helper` | aucun | scripts shell, CI, pipelines ffmpeg ; auto-complétion bash / zsh, aide colorée |
| API FastAPI | `uvicorn podcast_helper.api:app` | `[api]` | microservices HTTP, appelants multi-langages |
| GUI navigateur | `GET /gui` (servi par l'API) | `[api]` | explorateur d'épisodes glisser-une-URL : lister · prévisualiser · archiver, sans terminal |
| MCP | `podcast-helper-mcp` | `[mcp]` | tout hôte agentique compatible MCP (appelle les mêmes points d'accès comme outils) |

Installez la combinaison d'extras qui vous convient :

```bash
pip install podcast-helper                 # bibliothèque + CLI
pip install 'podcast-helper[api]'          # + la surface HTTP FastAPI
pip install 'podcast-helper[mcp]'          # + les outils MCP (inclut [api] automatiquement)
pip install 'podcast-helper[api,mcp]'      # tout
```

La CLI, l'API HTTP et le MCP publient les mêmes verbes, `feed`, `latest`,
`stream`, `record`, `probe`, avec des noms d'arguments concordants : une
recette passe de l'une à l'autre par copier-coller. Deux graphies
diffèrent en HTTP : `stereo=true` tient lieu du `--stereo` de la CLI ;
`POST /record` prend un `output_format` puis renvoie le fichier au lieu
d'écrire vers un chemin `--output`. `podcast-helper-mcp` sert les routes
HTTP avec le point d'accès `/mcp` dans un seul processus, sur
`127.0.0.1:8005` sauf si `PODCAST_HELPER_HOST` / `PODCAST_HELPER_PORT`
en décident autrement. Le
Dockerfile de ce dépôt embarque la surface FastAPI sur le
port 8000 par défaut (`docker build -t podcast-helper . && docker run
--rm -p 8000:8000 podcast-helper`).

### GUI navigateur : l'explorateur d'épisodes (`GET /gui`)

Avec l'extra `[api]`, l'application FastAPI sert un **explorateur
d'épisodes** en une seule page, autonome (Tailwind via CDN + JS
vanilla, sans étape de build) qui pilote exactement les mêmes points
de terminaison :

```bash
pip install 'podcast-helper[api]'
uvicorn podcast_helper.api:app --port 8000
# ouvrez http://localhost:8000/gui  (ou simplement http://localhost:8000/)
```

Collez une URL de flux / RSS / audio / yt-dlp → **Lister les épisodes**
(appelle `/feed`) → cliquez sur un épisode pour voir ses métadonnées et
écouter l'enclosure en ligne → **Enregistrer dans un fichier** (appelle
`/record`) pour télécharger une archive compressée. **Probe** classe
n'importe quelle URL. Rien n'est téléversé : la lecture diffuse
l'enclosure directement dans votre navigateur ; l'archivage exécute
ffmpeg sur votre propre machine.

La page parle **français et anglais**. `GET /gui?lang=fr|en` choisit la langue,
un drapeau dans l'en-tête bascule de l'une à l'autre ; un code que le fichier
de locales ne porte pas retombe sur la langue par défaut au lieu d'échouer.
Toutes les chaînes vivent dans
[`podcast_helper/locales/fr/LC_MESSAGES/podcast_helper.po`](https://github.com/warith-harchaoui/podcast-helper/blob/main/podcast_helper/locales/fr/LC_MESSAGES/podcast_helper.po),
un catalogue `gettext` standard lu par `os_helper.Catalog` — le chargeur
partagé par la suite — si bien que
traduire la page n'oblige jamais à ouvrir un fichier Python.

Pour le catalogue exhaustif des déclencheurs, formulations, URLs
acceptées et des cas où *ne pas* utiliser podcast-helper, voir
[`TRIGGERS.md`](https://github.com/warith-harchaoui/podcast-helper/blob/main/TRIGGERS.md).

Pour un produit visuel ambitieux au-dessus, voir [`GUI.md`](https://github.com/warith-harchaoui/podcast-helper/blob/main/GUI.md).

### En tant que skill d'agent

`skills/podcast-helper/` empaquette podcast-helper comme **skill Claude** *et* skill
**OpenCode**, pour qu'un agent puisse s'en saisir à votre place. Voir
[`skills/README.md`](https://github.com/warith-harchaoui/podcast-helper/blob/main/skills/README.md) pour l'installer (liens
symboliques vers `~/.claude/skills/` et `~/.opencode/skills/`) et
[`TRIGGERS.md`](https://github.com/warith-harchaoui/podcast-helper/blob/main/TRIGGERS.md) pour le catalogue exhaustif des
déclencheurs — `scripts/check_triggers.py` maintient la description du skill
alignée dessus ; la suite de tests échoue si une capacité cesse d'être
nommée.

## Flux en direct

Pour les URLs live YouTube / Twitch, l'URL directe résolue est typiquement un manifeste HLS (_HTTP Live Streaming_, un protocole qui livre l'audio ou la vidéo sous forme d'une suite de petits fichiers segments listés dans une playlist `.m3u8`). `extract_audio_stream` le détecte (`is_live=True`) et désactive automatiquement le pacing temps réel `-re` (la source impose son propre tempo). L'itérateur asynchrone tourne indéfiniment jusqu'à la fin du live ; à l'appelant de `break` quand il a fini.

`speed != 1.0` sur un flux live lève `ValueError` : impossible d'aller plus vite que le bord du direct. Utilisez `speed=...` uniquement en VOD.

## Quand un flux se bloque

ffmpeg n'applique aucun délai d'E/S sans qu'on le lui demande : une connexion
que le serveur a à moitié fermée est donc attendue indéfiniment — ffmpeg reste
à 0 % de CPU sur une socket qui ne livrera plus un octet tandis que le
consommateur attend un tube qui ne se fermera jamais. Les sources réseau sont
donc lues avec `-rw_timeout` (60 s par défaut), pour qu'une connexion morte
lève une erreur au lieu de bloquer :

```bash
export PODCAST_HELPER_RW_TIMEOUT=120   # secondes ; 0 désactive la borne
```

Les fichiers locaux n'en reçoivent jamais : un chemin sur disque ne peut pas se
bloquer sur une socket.

**Cela borne la lecture, cela ne rend pas le blocage impossible.** Une exécution
a été observée bloquée plus de quatre heures sur une URL `googlevideo.com` avec
`-rw_timeout 60000000` sur sa ligne de commande : l'option ne couvre pas toutes
les façons qu'a un CDN de se taire. Si votre traitement *doit* aboutir, donnez-lui
une borne qui lui appartient — un superviseur, un chien de garde — plutôt que de
vous reposer sur celle-ci.

## Pas encore construit

- `start_instant` / `end_instant` pour le seek VOD.
- `apple_podcasts_to_rss(url)`, qui résoudrait une URL de catalogue Apple Podcasts vers son flux RSS via l'API iTunes Search.
- Intégration à l'API Podcast Index.
- Chapitres (ID3 CTOC/CHAP, Podcasting 2.0 `<podcast:chapters>`) et transcriptions.
- Import et export OPML.

Voir [CHANGELOG.md](https://github.com/warith-harchaoui/podcast-helper/blob/main/CHANGELOG.md) pour ce qui a déjà été livré.

## Version Rust

Un crate compagnon, [`podcast-helper-rs`](https://github.com/warith-harchaoui/podcast-helper-rs), réécrit la même promesse « une URL en entrée, du PCM en sortie » en Rust : fichiers locaux, URLs audio directes, flux RSS/Atom décodés via `ffmpeg`, avec YouTube/Vimeo/SoundCloud/Twitch délégués à `youtube-helper-rs`.

L'intérêt est un binaire statique unique, sans interpréteur Python à installer — utile quand l'ingestion de podcasts doit s'intégrer à un pipeline Rust plus large, par exemple pour alimenter un service Rust de reconnaissance vocale, plutôt qu'à un pipeline Python.

C'est une surface plus restreinte, pas un remplacement complet : pas encore d'itérateur asynchrone par trame (une source est décodée en un seul bloc d'échantillons), pas de repli générique sur yt-dlp pour les hôtes qu'il ne reconnaît pas. Son README donne les différences volontaires exactes.

## Auteur

 - [Warith HARCHAOUI](https://linkedin.com/in/warith-harchaoui)

## Remerciements

Remerciements chaleureux à [Mohamed Chelali](https://mchelali.github.io) et [Bachir Zerroug](https://www.linkedin.com/in/bachirzerroug) pour nos échanges fructueux.

## Licence

Ce projet est sous licence BSD-3-Clause. Voir le fichier [LICENSE](https://github.com/warith-harchaoui/podcast-helper/blob/main/LICENSE) pour les détails.
