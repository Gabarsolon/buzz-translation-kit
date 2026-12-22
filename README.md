# Buzz! Translation Kit 🇷🇴

Romanian fan translations of **Buzz!** PS2 quiz games, an ISO patcher, and a guide
to translating these games with AI coding agents.

## Translated games

| Game | Serial | Translated | Status |
|---|---|---|---|
| Buzz! The Schools Quiz | SCES-54941 | UI and all question rounds (about 4,900 question records) | UI confirmed in game. Questions not fully play-tested. |
| Buzz! The Mega Quiz (En,Fr,Nl) | SCES-54505 | English slot only: UI and 4,671 question records | **Beta. Not yet booted or play-tested.** French and Dutch are untouched. |

The host's voice stays in English. Text baked into images is not translated.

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
| The Mega Quiz | `5b5f4306de4e1fa6eac1c807d4c075618b6094d1dd27c332e9d4c46e009bdb42` |

You need about as much free space as the ISO itself (3 to 5 GB).

## Translate a game yourself

- [Guide: translating with AI coding agents](docs/agent-guide.md)
- [File formats](docs/file-formats.md)
- [Translator brief template](docs/translator-brief.md)
- [Testing](docs/testing.md)
- Per game notes: [Schools Quiz](docs/games/schools-quiz.md), [Mega Quiz](docs/games/mega-quiz.md)
- Agents working in this repository: [AGENTS.md](AGENTS.md)

## Layout

```
patcher/    patcher.py (GUI + CLI), make_patch.py, patches/ (release assets)
toolkit/    string codec, ISO helper, font patching modules, string dumper
docs/       guide and notes
```

## Legal

Unofficial fan project, not affiliated with or endorsed by Sony Interactive
Entertainment or Relentless Software. Buzz! and the games' content belong to their
owners. The patches only work on a copy of a game you already have.
