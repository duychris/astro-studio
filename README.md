<!-- The Vietnamese version is README.vi.md. Change one, change the other. -->
# SkyRadar Astro Studio

[Tiếng Việt](README.vi.md)

A free, open-source app that stacks and finishes night sky photos, for Windows, Mac and Linux.

Shoot the Milky Way above a landscape and it stacks the sky on the stars and the land on its own, so both stay sharp.
If you know Sequator, that part will feel familiar, and this one runs on a Mac too. It also does nebulae and galaxies, star trails,
panoramas and timelapse, and you edit the result in the same app.

<p align="center">
  <img src="docs/screens/milky-way-tree.jpg" width="480" alt="The Milky Way above a bare tree and a lit tent on a hill"><br>
  <sub>58 × 30 s from a phone, an OPPO Find X9 Ultra on a tripod with no tracker. Stacked and edited in the app.</sub>
</p>

![The Finish page with a star trails project open: the image in the middle, sliders on the right](docs/screens/finish-en.jpg)

## Download

Get it from **[studio.skyradar.vn/en](https://studio.skyradar.vn/en/#install)**, or from [Releases](https://github.com/duychris/astro-studio/releases) here on GitHub.

| | You need | File |
|---|---|---|
| **Windows** | Windows 10 (1809) or later, 64-bit | `.exe` installer, or a `.zip` you just unpack |
| **Mac** | macOS 15 or later, Apple Silicon or Intel (separate files) | `.dmg`, signed and notarized by Apple |
| **Linux** | x86-64, Ubuntu 22.04 or later, or something similar | `.AppImage` |

The Windows files are not signed yet, so SmartScreen will warn you: click "More info", then "Run anyway". The SHA-256 of every file is in the release notes.

This is a test release and it changes almost every day. Expect bugs, and keep a copy of your originals.

## What it does

- Reads RAW from cameras and phones (NEF, ARW, CR2, CR3, RAF, DNG), FITS and TIFF; timelapse also takes JPG
- Sorts a folder into lights, darks, flats and bias. Lights alone are enough to start
- Works out which part of the sky you shot from the stars themselves. Nebula and galaxy colors are calibrated on the Gaia star catalog
- Doesn't brighten or darken a Milky Way, star trail, panorama or timelapse project on its own. With every slider at 0 you are looking at the stack
- Splits the picture into Milky Way, hydrogen red, sky, stars and land, each with its own sliders
- Makes star trails in six styles, which you can switch after stacking
- Exports timelapse to MP4 up to 4K, with deflicker and day-to-night leveling

| Milky Way | Star trails | Orion |
|---|---|---|
| ![Milky Way core with dark dust lanes](docs/screens/milky-way.jpg) | ![Star trails over a valley filled with fog](docs/screens/star-trails.jpg) | ![Horsehead, Flame and M42 in one frame](docs/screens/orion.jpg) |
| Nikon D600 (modified), 20 mm, 11 × 3 min on a tracker, cropped | Nikon D4, 105 × 20 s | Sony A7, 200 mm, 43 × 30 s, opened as a stacked FITS |

There are step-by-step guides for [the Milky Way](https://studio.skyradar.vn/en/milky-way-stacking/), [star trails](https://studio.skyradar.vn/en/star-trail-software/),
[nebulae and galaxies](https://studio.skyradar.vn/en/deep-sky-stacking/), [panoramas](https://studio.skyradar.vn/en/milky-way-panorama/),
[timelapse](https://studio.skyradar.vn/en/astrophotography-timelapse/) and [coming from Sequator](https://studio.skyradar.vn/en/sequator-for-mac/).

## Tested so far, and not

Tested on real photos from the Nikon D4, D600 and Z6 II, on panoramas from the D810 and Z 8, on DNG files from an OPPO Find X9 Ultra phone, on X-Trans RAF files from a Fujifilm X-T5, and on Dwarf 3 frames.

Not tested on real files yet: RAW from Canon and Sony cameras, Seestar, and deep-sky mosaics of several panels. The app accepts all of them, I just can't promise the result.
The Mac and Linux versions pass their tests on GitHub's machines, but few people have used them on their own computers.

If you have any of those, please [open an issue](https://github.com/duychris/astro-studio/issues) and tell me how it went, also when it worked. For a bug, include your system, your camera and the step where it stopped.

## Your photos stay on your computer

Everything is processed locally. The app goes online for three things:

- the Gaia star catalog (1.2 GB, once, after asking you)
- the AI model that paints land masks, if you want it (117 MB)
- a check for a new version at startup, which sends nothing about you and can be turned off in the Help menu

## Where AI is used

The code is written with AI coding assistants, mostly Claude, and the commits say which one. I decide what the app does and judge the results on my own photos.

Your pictures are processed without it. Denoising, sharpening and star removal are computed from your own frames, and no detail is generated.
The only AI model is the optional one above. It runs on your computer and only draws masks, around the land or around an object you click.

## Running from source

You need Python 3.12, and FFmpeg with x264 for timelapse export. On Windows:

```powershell
git clone https://github.com/duychris/astro-studio.git
cd astro-studio
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r setup/requirements.txt
.venv\Scripts\python -m astrostudio gui
```

LibRaw for Windows is in the repo. For Mac and Linux it is built by [setup/native.sh](setup/native.sh); the workflows in
[.github/workflows](.github/workflows) show the whole build.

There is a command line too. If a step fails, fix the cause and run it again, it continues from there:

```powershell
.venv\Scripts\python -m astrostudio new D:\astro\M42 --camera D:\raw\M42\lights --darks D:\raw\M42\darks --target M42
.venv\Scripts\python -m astrostudio run D:\astro\M42
```

The developer notes are in Vietnamese: [AGENTS.md](AGENTS.md) for the architecture and the rules, [docs/HANDOFF.md](docs/HANDOFF.md) for what is in progress.

## License

The code is free software under [GPL-3.0-or-later](LICENSE), without warranty. Copyright © 2026 duychris.
Other people's software and data in the app, and where to get their source: [THIRD_PARTY.md](THIRD_PARTY.md).

The license covers the code, not the names "SkyRadar" and "SkyRadar Astro Studio" or the logo. If you publish a modified version, please give it another name and logo,
and replace the donation details in `astrostudio/gui/donate.py`.
