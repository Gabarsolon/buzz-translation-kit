# Buzz! Translation Kit 🇷🇴

Romanian fan translations of **Buzz!** PS2 quiz games, an ISO patcher, and a guide
to translating these games with AI coding agents.

## Translated games

| Game (Buzz! ...) | Serial | Translated | Status |
|---|---|---|---|
| The Schools Quiz | SCES-54941 | UI and all question rounds | Played: UI confirmed in game. Questions only partly play-tested. |
| The Mega Quiz (En,Fr,Nl), English slot | SCES-54505 | UI and questions | Played. Questions only partly play-tested. |
| The Mega Quiz (Europe) | SCES-54496 | UI and questions | Beta, not play-tested. |
| Brain of the World | SCES-55423 | UI and questions | Beta, not play-tested. |
| The Big Quiz (v2.00) | SCES-53879 | UI and questions | Beta, not play-tested. |
| The Pop Quiz | SCES-55093 | UI and questions | Beta, not play-tested. |
| The Music Quiz (UK) | SCES-53304 | UI and questions; song titles and artists stay in English | Beta, not play-tested. |

Text baked into images is not translated. Some word games are adapted or left in English.

**Voice:** the patches here translate text only; the hosts speak English. A Romanian voice-over was
tried privately with cloned voices and is not published, because the voices belong to real people.

## Patch your game

You need **your own** ISO dump of the disc. This repository ships no game files.

1. Download `BuzzRomanianPatcher.exe` from [Releases](../../releases).
2. Run it, pick your ISO, press **Patch to Romanian**.
3. A new file `<name> [RO].iso` appears next to the original. The original is not modified.
4. In the game, choose the English / UK language option.

**Linux:** download `BuzzRomanianPatcher-linux-x86_64` from the release, then:

```sh
chmod +x BuzzRomanianPatcher-linux-x86_64
./BuzzRomanianPatcher-linux-x86_64              # window
./BuzzRomanianPatcher-linux-x86_64 "Buzz.iso"   # command line
```

**Any system with Python 3.8+** (macOS included, no extra packages): run
`python3 patcher.py "Buzz.iso"` from the release zip.

The patcher checks the parts of your image that it changes or reuses, and refuses
an image that does not match. Dumps the patches were made from:

| Game | SHA-256 |
|---|---|
| The Schools Quiz | `1fe2ed4435320e1749140aaac61dae5cbdbd28c2b1d654c834cceb8a59fdbbb1` |
| The Mega Quiz (En,Fr,Nl), English slot | `5b5f4306de4e1fa6eac1c807d4c075618b6094d1dd27c332e9d4c46e009bdb42` |
| The Mega Quiz (Europe) | `41797f10727359389617d19b5519833131266812851dbf03194c497cc5cfb395` |
| Brain of the World | `91ff36207df4435186811cc339b5030e91443376a9b96204f6a97d66b1d67bca` |
| The Big Quiz (v2.00) | `80f5807f290ef988faa2e22ee816fb8ca81298710cae256d476bbce1f9627f98` |
| The Pop Quiz | `df3ecfa0c5300400353854dd06058846e3bffb0cffd85d107e8b262098238f6b` |
| The Music Quiz (UK) | `b834752c9d43297adc385829682ca3e17814c41b0d801d1431942428e7623bda` |

You need about as much free space as the ISO itself (1.5 to 5 GB).

## Translate a game yourself

- [Guide: translating with AI coding agents](docs/agent-guide.md)
- [File formats](docs/file-formats.md)
- [Translator brief template](docs/translator-brief.md)
- [Testing](docs/testing.md)
- Per game notes: [Schools Quiz](docs/games/schools-quiz.md), [Mega Quiz](docs/games/mega-quiz.md), [other games](docs/games/other-games.md)
- Agents working in this repository: [AGENTS.md](AGENTS.md)

## Layout

```
patcher/    patcher.py (GUI + CLI), make_patch.py, patches/ (release assets)
toolkit/    string codec, ISO helper, font patching, speech (.vgp) format, string dumper
docs/       guide and notes
```

## Legal

Unofficial fan project, not affiliated with or endorsed by Sony Interactive
Entertainment or Relentless Software. Buzz! and the games' content belong to their
owners. The patches only work on a copy of a game you already have.
