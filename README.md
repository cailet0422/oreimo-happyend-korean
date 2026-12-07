<div align="center">

[![English](https://img.shields.io/badge/README-English-blue?style=for-the-badge)](README.md)
[![한국어](https://img.shields.io/badge/README-한국어-lightgrey?style=for-the-badge)](README.ko.md)

# Ore no Imouto ga Konnani Kawaii Wake ga Nai. Happy End — Korean Patch

**내 여동생이 이렇게 귀여울 리가 없어. 해피엔드 한국어 패치** · PS3 · BLJS10238

[![Release](https://img.shields.io/github/v/release/cailet0422/oreimo-happyend-korean?style=flat-square&label=release)](https://github.com/cailet0422/oreimo-happyend-korean/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-green?style=flat-square)](LICENSE)
![Platform](https://img.shields.io/badge/runs%20on-RPCS3%20%7C%20PS3%20(CFW%2FHEN)-e62387?style=flat-square)
[![Star on GitHub](https://img.shields.io/github/stars/cailet0422/oreimo-happyend-korean?style=social&label=Star)](https://github.com/cailet0422/oreimo-happyend-korean)

**💗 Download page: https://cailet0422.github.io/oreimo-happyend-korean/**

<img src="docs/images/title.jpg" width="45%"> <img src="docs/images/sns.jpg" width="45%">

⭐ If you like the patch, please give it a **Star**!

</div>

A Korean translation of the Japan-only PS3 game **Ore no Imouto ga Konnani Kawaii Wake ga Nai. Happy End**
(俺の妹がこんなに可愛いわけがない ハッピーエンド, Bandai Namco, 2013).
All story dialogue, menus and system text, tweets, monthly comments, the title logo and the lettering textures are in Korean.
Names and terms follow the Korean fan patch of the PSP games (*Ore no Imouto ga Konnani Kawaii Wake ga Nai Portable ga Tsuzuku Wake ga Nai*, Disc 1 & 2).

> [!IMPORTANT]
> This repository does **not** contain the game. You need your own dump of the Japanese disc (BLJS10238) —
> an ISO or a game folder — without any game update applied.

> [!NOTE]
> **Not tested on a real PS3 yet** (tested on RPCS3 only). If you try it on a console, please report the result,
> good or bad, in [Issues](https://github.com/cailet0422/oreimo-happyend-korean/issues).

---

## Contents

- [Screenshots](#screenshots)
- [What is translated](#what-is-translated)
- [Download](#download)
- [Before you start: the original game](#before-you-start-the-original-game)
- [Step 1 — Apply the patch](#step-1--apply-the-patch)
- [Step 2 — Play](#step-2--play)
- [Save data](#save-data)
- [Troubleshooting / FAQ](#troubleshooting--faq)
- [Repository layout](#repository-layout)
- [Credits](#credits)
- [License](#license)
- [Disclaimer](#disclaimer)

---

## Screenshots

| | |
|:-:|:-:|
| <img src="docs/images/title_menu.jpg" width="420"> | <img src="docs/images/sns.jpg" width="420"> |
| Title menu | SNS screen and tutorial |
| <img src="docs/images/photo.jpg" width="420"> | <img src="docs/images/levelup.jpg" width="420"> |
| Photo shoot | Level up |
| <img src="docs/images/album.jpg" width="420"> | <img src="docs/images/option.jpg" width="420"> |
| Saving to the album | Options |

## What is translated

- All story dialogue (about 27,000 script lines), choices, system messages, tutorials
- Menus and screens, tweets (SNS), monthly comments, scene list tips, photo costumes and locations, speaker name plates
- The title logo (newly hand-lettered), menu and button images, NOW LOADING, notice screens and other lettering textures
- The XMB icon and title (also shown in RPCS3's game list)
- Dates (e.g. 8월 26일)

**Not translated:** text drawn inside the opening/ending movies (e.g. the logo in the opening) and the trophies.

## Download

Get them from the [**latest release**](https://github.com/cailet0422/oreimo-happyend-korean/releases/latest).

| File | For | Notes |
|---|---|---|
| `OreImoKoPatcher.exe` | Windows 7+ | GUI patcher, patch data built in |
| `OreImoKoPatcher.apk` | Android 5.0+ | patch on your phone |
| `oreimo_happyend_ko_xdelta.zip` | macOS · Linux | per-file xdelta3 patches + apply script |

All three produce exactly the same game folder. You need **only one**.

## Before you start: the original game

Any dump of the Japanese disc **BLJS10238** in one of these forms:

| Form | Windows | Android | xdelta |
|---|:-:|:-:|:-:|
| Decrypted ISO | ✅ | ✅ | extract it first |
| Encrypted Redump ISO + disc key (`.dkey`) | ✅ | ✅ | ❌ |
| Game folder (the folder holding `PS3_GAME`, e.g. from PS3 Disc Dumper) | ✅ | ✅ | ✅ |

- It must be the **original, without a game update**. The disc's `PS3_UPDATE` (system update) is not needed.
- The patchers check the SHA-1 of the 39 files they change; other versions or damaged dumps are refused.
- The disc key of an encrypted ISO is the `.dkey` file (32 hex digits) made when the disc was dumped.
  The Windows patcher picks up a `.dkey` next to the ISO by itself.

The result is the game folder **`BLJS10238_KO`** (`PS3_DISC.SFB` + `PS3_GAME`, about 6.3 GB). The original is left unchanged.

## Step 1 — Apply the patch

About **6.5 GB** of free space is needed for the result.

**Windows** — run `OreImoKoPatcher.exe` (on a *“Windows protected your PC”* warning: **More info → Run anyway**; the exe is not code-signed),
pick the ISO or the game folder (or drop it on the window) and press **[패치]** (Patch).
The original is checked, the other files copied, the changed files rebuilt and verified; `BLJS10238_KO` appears next to the original.
Needs .NET Framework 4 (built into Windows 8 and later).

**Android** — install `OreImoKoPatcher.apk` (allow installs from unknown sources), pick the ISO
(**[원본 ISO 선택]**) or the game folder (**[원본 게임 폴더 선택]**), press **[패치]** and choose where to create `BLJS10238_KO`
(Android does not allow the storage root or the `Download` folder itself; choose e.g. `Documents`).
For an encrypted ISO the app asks for the disc key (a `.dkey` file or 32 hex digits). Keep the app open until it says **완료!** (done).

**macOS / Linux** — `oreimo_happyend_ko_xdelta.zip` holds xdelta3 patches for the 39 changed files and a script:

```bash
# macOS: brew install xdelta      Debian/Ubuntu: sudo apt install xdelta3
unzip oreimo_happyend_ko_xdelta.zip -d oreimo_ko
sh oreimo_ko/apply_xdelta.sh "original game folder"     # → BLJS10238_KO next to it
```

Extract an ISO first (e.g. `7z x game.iso -ogame`). Encrypted ISOs cannot be extracted this way: use the Windows/Android patcher
or a decrypted dump. `README.txt` in the zip shows how to apply the patches by hand.

## Step 2 — Play

**RPCS3 (Windows / macOS / Linux)** — install [RPCS3](https://rpcs3.net/download) and the PS3 firmware, then
**File → Add Games** and select `BLJS10238_KO` (or **File → Boot Game** with `PS3_GAME/USRDIR/EBOOT.BIN`).
It shows up with the Korean title and icon. Developed and tested on RPCS3 v0.0.24 with default settings.

**PS3 console (CFW / HEN)** — *untested.* Copy `BLJS10238_KO` to **`/dev_hdd0/GAMES/`** (by FTP, or from a FAT32 USB stick —
the largest file is about 2.2 GB) and mount it with **webMAN MOD** or **multiMAN**. Please report how it goes.

**Android PS3 emulators** — if yours loads game folders, use `BLJS10238_KO` as is. Not tested.

## Save data

**Starting a new game is recommended.** Saves store some text as-is, so saves made with the Japanese version
may show garbled characters in a few places (such as the load screen).

## Troubleshooting / FAQ

- **“원본 게임 파일과 내용이 다릅니다”** (the original files differ) — not the required Japanese original:
  a folder with an update copied over it, another version, or a damaged dump. Dump the disc again.
- **“이미 한국어 패치가 적용된 게임입니다”** (already patched) — you picked a patched `BLJS10238_KO`; pick the Japanese original.
- **Asked for a disc key** — the ISO is encrypted (Redump). Give its `.dkey` file or the 32 hex digits, or use a decrypted ISO / game folder.
- **Some Japanese is left** — movie text and trophies are not translated. Anything else: please open an issue with a screenshot.
- **A Japanese game update is installed in RPCS3** — if the update replaces disc files, the Korean text may not show.
  Try without the update (`dev_hdd0/game/BLJS10238`).

## Repository layout

The tools and the Korean translation used to build the patch, published for reference. Building needs the original game;
nothing with game content (original text dumps, extracted files, ISO) is included.

| Path | Contents |
|---|---|
| `translation/` | Korean translation (`ko/` scripts, `csv_ko/` tables, `env_ko/` screen text) and the [glossary](translation/GLOSSARY.md) |
| `tools/` | Python build pipeline: GPDA archives, script insertion, line wrapping, font and charmap, PhyreEngine textures, PARAM.SFO, patch making |
| `tables/` | the locked Hangul↔kanji code table (kept stable between builds so that saves stay readable) |
| `assets/` | Korean font (OFL), hand-lettered title and name plates, brush textures |
| `patcher/` | Windows GUI patcher (C#, .NET Framework 4), Android patcher (Java), xdelta apply script |
| `docs/` | the download page (GitHub Pages) |

Entry points: `tools/build_patch.py` (build the Korean game folder), `tools/mkpatch.py` (patch data), `tools/release.py` (EXE, APK, xdelta).

## Credits

- Korean font: [NanumSquareRound](https://hangeul.naver.com/font) by Naver, SIL Open Font License 1.1 (`assets/fonts/OFL.txt`)
- Title lettering: newly drawn with Codex image generation
- Names and terms: thanks to the makers of the Korean patch for the PSP games

## License

The tools, patcher sources and the Korean translation in this repository are released under the [MIT License](LICENSE) (the font under the OFL).
*Ore no Imouto ga Konnani Kawaii Wake ga Nai* and all content of the original game belong to their respective owners and are **not** covered by this license.

## Disclaimer

An unofficial fan translation made for fun. Not affiliated with or endorsed by the original authors, Bandai Namco or any other rights holder.
No game data is distributed — please own the original game. Use at your own risk.
