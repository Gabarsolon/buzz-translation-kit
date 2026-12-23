# AGENTS.md

Instructions for AI coding agents working in this repository.

## What this is
Romanian translation patches for Buzz! PS2 games, plus reusable tooling and notes.
Start with `docs/agent-guide.md`; formats are in `docs/file-formats.md`.

## Hard rules
- Never commit game data: ISOs, PAK files, extracted assets, or dumps of the
  original English text. `.gitignore` covers the usual names; check `git status`.
- Never write to the user's original ISO. Work on a copy.
- Never rebuild an image from a file tree. Patch at fixed sectors and keep the
  retail sector map, or the game boots to a black screen.
- A codec or format change must first reproduce the retail bytes (or strings)
  exactly on untouched files.
- Do not claim something works in game unless it was seen in an emulator or on
  hardware. Update the status table in `README.md` accordingly.

## Commands
```sh
pip install -r toolkit/requirements.txt        # only for the font modules
cd toolkit && python dump_strings.py game.iso ../strings.json
python patcher/make_patch.py original.iso translated.iso patcher/patches/x.bzp --game "..." --serial SCES-00000
python patcher/patcher.py original.iso -o test.iso
cmp test.iso translated.iso                    # a patch is good only if this is silent
```

## Release
`pyinstaller --onefile --windowed --name BuzzRomanianPatcher --add-data "patcher/patches;patches" patcher/patcher.py`
(use `:` instead of `;` on Linux). Assets: the exe and a zip with the exe,
`patcher.py`, `patches/`, `README.md`, `LICENSE`. `*.bzp` files are tracked in git.

## Style
`patcher/` uses only the Python standard library.

The Linux binary is built by `.github/workflows/linux-build.yml` (run it with the release tag).

- `toolkit/patch_font.py` and `toolkit/vgp.py` handle fonts and speech.
- Never commit or release voice clips, voice models or translated audio: the voices belong to real people.
