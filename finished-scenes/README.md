# The finished scenes

- We ran Blender 4.5.14 and 5.3.1.
- The finished owl lies here, in `finished-scenes`. Claude does not see it while you work in `short-film-kit`.
- Everybody gets their own owl, not ours: Claude writes new code every time.
- Changes you make by hand in Blender are lost when Claude writes the scene again. Its code is the original; save your own file under another name.

- The shoelaces shot, with a skeleton in both hands that you can pose, is in [shoelaces/](shoelaces/README.md).
- The kettle of the video is `kettle.blend` and `kettle.py`.

## The owl and the kettle: one small test frame each
First do step 1 below (get Blender and unzip). Then start the command as in step 2 for your computer, but with the script's name
instead of `render.py`. On Linux, from the `finished-scenes` folder:

    ../blender-4.5.*-linux-x64/blender -b --factory-startup --python-exit-code 1 --python owl_scene.py -- --frames 200 --size 480x270 --samples 8 --out out/owl
    ../blender-4.5.*-linux-x64/blender -b --factory-startup --python-exit-code 1 --python kettle.py -- --frames 120 --size 480x270 --samples 8 --out out/kettle

The pictures are `out/owl/0200.png` and `out/kettle/0120.png`. A frame that is already there is skipped. For the whole clip of the owl see
[OWL.txt](OWL.txt).

# The drowned cathedral: a film made of code

The finished owl of the video is here: `owl.blend`, `owl_scene.py` and the whole chat in `chat.md`. It is kept out of `short-film-kit`, so that yours is really yours.

A humpback whale swims through a drowned cathedral. 8 seconds, 192 frames, 24 fps.
No video model drew these frames: Claude wrote the Python, Blender rendered it.
The whale was written by Claude Sonnet 5.6.
Shapes, light, camera, animals and motion are code, and so is the sky. The stone textures are CC0 images from Poly Haven,
named in [LICENCES.md](LICENCES.md).

## What you need
- **Blender**, free: 4.5 LTS, 5.2 LTS or 5.3. Sample scenes of this kit ran on all three; we made the film with 4.5.
- A graphics card helps a lot (NVIDIA, AMD, Apple Silicon or Intel). Without one it still renders on the processor, much more slowly.
- Nothing else. No add-ons, no Python install, no account, no AI subscription just to render.

Tested by us: Linux with an NVIDIA RTX 4090. On a Mac (Apple M2, Blender 4.5.18) we rendered one small frame of the whale and one of the
jellyfish: the whale used the graphics chip and took 50 seconds at 640x360 and 32 samples; the jellyfish used the processor. We also ran sample
scenes on the same Mac with 5.2 and 5.3. We ran Blender
straight from the download, so the steps for installing it and allowing it on a Mac are not tested. **Windows is not tested.**

## 1. Get Blender and this folder
On a Mac with an Intel chip, take 4.5 LTS: there is no newer Blender for those computers.
Download Blender 4.5 LTS from https://download.blender.org/release/Blender4.5/ and pick the highest 4.5 number:

| Your computer | File ending |
|---|---|
| Windows (Intel or AMD processor) | `windows-x64.msi` |
| Mac with an M chip | `macos-arm64.dmg` |
| Mac with an Intel chip | `macos-x64.dmg` |
| Linux | `linux-x64.tar.xz` |

Unzip `grawwww-scenes-in-code.zip`. You should see `render.py`, `scenes` and `assets` in the `finished-scenes` folder.

## 2. Render one small test frame first

### Windows
Open the `finished-scenes` folder, click the address bar, type `powershell` and press Enter. Then paste (change `4.5` if your folder name differs):

    & "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --factory-startup --python-exit-code 1 --python render.py -- --frame 96 --width 640 --samples 32

### Mac
Drag Blender into Applications. Open Terminal, type `cd ` (with a space), drag the `finished-scenes` folder onto the window, press Enter. Then:

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python render.py -- --frame 96 --width 640 --samples 32

If macOS says it cannot verify Blender, open Blender once from Applications and allow it, then run the command again.

### Linux
Put the Blender download and the `finished-scenes` folder side by side, then in a terminal:

    tar -xf blender-4.5.*-linux-x64.tar.xz
    cd finished-scenes
    ../blender-4.5.*-linux-x64/blender -b --factory-startup --python-exit-code 1 --python render.py -- --frame 96 --width 640 --samples 32

### What you should see
A line starting with `DEVICE` that names your graphics card (or `CPU`), then `FRAME 96` with the seconds it took, then `SAVED` and the folder.
Your picture is `out/v6_640x360_32/0096.png`.

The first run on a graphics card can sit for several minutes with no new lines while Blender prepares the card. Wait. It happens once.

## 3. Render the film
The commands below show only the part after `--`. Keep the start of your command the same.

    ... render.py --                       (all 192 frames at 1920x1080, 128 samples)
    ... render.py -- --width 1280 --samples 64
    ... render.py -- --start 1 --end 48    (a part)

If you stop it, run the same command again: frames already saved are skipped.
If you edit a scene file, delete its folder in `out/` first, or you will keep seeing the old pictures.

To join the frames into a video you need ffmpeg (https://ffmpeg.org/download.html). From the `finished-scenes` folder:

    ffmpeg -framerate 24 -i out/v6_1920x1080_128/%04d.png -c:v libx264 -crf 17 -pix_fmt yuv420p whale.mp4

The film has no sound.

## How long it takes
On our RTX 4090, at 1920x1080 and 128 samples: versions 3 and 4 took **7 to 9 seconds per frame**, so 25 to 30 minutes for the 192 frames.
A slower card takes longer. Time your own test frame before you start the whole thing.

## On a smaller card
Change these in this order, one at a time:
1. `--width 1280` (or `960`). Fewer pixels, the biggest saving in time.
2. `--samples 64` (or `32`). Faster, a bit softer or noisier in the fog.
3. If Blender stops with "out of memory", close other programs that use the card. If it still stops, add `--cpu`.

The scene is about 3.5 million faces, and lowering the resolution does not shrink that part of the memory.

## Watch it get better: four versions
Add `--version v1`, `v2`, `v3` or `v6` (v6, the newest, is the default).

| Version | What it looked like, and what changed next |
|---|---|
| v1 | One blue haze, box rubble, a toy stump, ivy you could not see |
| v2 | Warm sun, fish, mist, real rubble, broken columns, a bigger whale. But overexposed, white belly, fins almost touching the columns |
| v3 | The first full film: exposure, sun, haze, belly and path fixed |
| v6 | After a frame-by-frame fault list on v3 (whale skin, fins, tail, fish, ivy, windows, vault, boat, exposure, ending), a longer ending with the whale passing overhead, and six more fixes |

We did not keep separate copies of versions 4 and 5. The overhead pass is frames 193 to 305 of v6: add `--end 305` (we have not run that through this kit).

## The instructions Claude was given
Plain English, no code, written by another Claude session that was directing the work. For versions 1 to 3 there was one brief.
This is its step on the shot, word for word. It names no animal:

> Build one pipeline shot of 5 to 8 seconds, all geometry and light written as Python by you: a large natural or architectural space with volumetric light, a travelling camera and something moving through it. Physically based materials, motion blur, depth of field. Free assets are fine only with a licence that allows redistribution (CC0 preferred); list each one.

Claude (Sonnet 5.6) chose the whale and the cathedral.

Versions 2 and 3 did not come from new instructions: Claude rendered test pictures, looked at them, wrote down what was wrong and fixed it.

For the fault pass after version 3, word for word, two passages of the new order ("he" is the person who had just watched the clip):

> Do not restyle it: the ruined cathedral, the light and the whale are what he liked.

> Go through the clip at full size, first frame to last, and list every fault with its timestamp: whale anatomy and how its body bends, fins and tail, the shoal, ivy, light shafts, noise or flicker, the candle, the cut at the end. Fix them.

If you type the same words you will **not** get the same whale: Claude writes new code every time.
The scripts in `scenes/` differ from the ones we ran only in file paths, in how they pick your graphics card or processor, and in one line we added that cleans the grain on the card.
What gets you close is the way of working, which is in the next part.

<!-- more -->
## Two more scenes: jellyfish and lanterns
Claude Opus 5.6 wrote both, each in a new session with no notes. The `.txt` file next to each script holds the exact line that was sent, and `session.txt`
holds the standing note the session had. The scripts are as the session left them, written for Blender 4.5; we did not edit the files. On Blender 5, `render.py` changes the glow (compositor) lines in the copy it runs. They use no downloaded files.

| Scene | Versions in this kit |
|---|---|
| jellyfish | first, line1, line2, line3, line4 |
| lanterns | first, line1, line2, line3, line4 |

Start the command as in step 2, then:

    ... render.py -- --scene jellyfish --frame 120 --width 640 --samples 16      (one test frame)
    ... render.py -- --scene lanterns --frame 96 --width 640 --samples 16
    ... render.py -- --scene jellyfish --version line1                          (all frames of one version)

Without `--version` you get the latest one. The whole shot is 240 frames for the jellyfish (1280x720, 64 samples) and 192 for the
lanterns (960x540, 32 samples). Pictures go to `out/<scene>_<version>_<size>_<samples>/out/`. To make a video, from the `finished-scenes` folder
(put your version's folder name):

    ffmpeg -framerate 24 -i out/jellyfish_line4_1280x720_64/out/frame_%04d.png -c:v libx264 -crf 17 -pix_fmt yuv420p jellyfish.mp4
    ffmpeg -framerate 24 -i out/lanterns_line4_960x540_32/out/f_%04d.png -c:v libx264 -crf 17 -pix_fmt yuv420p lanterns.mp4

**Graphics cards:** these two use an NVIDIA card only. With an Apple, AMD or Intel card, or none, they run on the processor, which is much slower.

**Tested:** one very small frame of every version above through `render.py`, on Linux, on the processor.
**Not tested:** these two through `render.py` on an NVIDIA card, the full shots through this kit, Windows. (On a Mac we ran one jellyfish frame,
on the processor.)
(While they were being made, our sessions rendered them on an RTX 4090 with their own script.)
<!-- /more -->

<!-- film -->
## The film: the cathedral shots
These are the four shots of our short film that happen in the cathedral. **The city and canyon shots are not in this kit.** Neither is the sound,
the title or the edit. The pictures join into one video per shot with ffmpeg, as above.

Start the command as in step 2, then:

    ... render.py -- --film cathedral --shot s1      frames 1-132: boat and first fish, the camera lifts
    ... render.py -- --film cathedral --shot s2      frames 105-305: the whale passes overhead
    ... render.py -- --film cathedral --shot s3      frames 1-72: the empty nave
    ... render.py -- --film cathedral --shot s4      frames 1-180: the late fish (the film stops at frame 160)

Test one small frame of a shot first: add `--frame 66 --width 640 --samples 32` (for s2 use `--frame 200`).
The full shots default to 1920x1080 and 128 samples; we rendered them at 2560x1440 (`--width 2560`), which on our RTX 4090 took about
12 to 19 seconds per frame. Frames go to `out/film_cathedral_s1_...` and so on.

**Tested:** one very small frame of each of the four shots, on Linux, on the processor. **Not tested:** the full shots through this kit.
<!-- /film -->

## Teach your Claude to work this way
`../short-film-kit/.claude/skills/scene-in-code/SKILL.md` is a Claude Code skill. It is already in place: start Claude Code in the `short-film-kit` folder,
then ask for a scene in your own words. It needs a paid Claude plan or API credit; rendering the whale does not.

## Licences
See [LICENCES.md](LICENCES.md). Our scripts, skill, text files and Blender scenes are under the MIT licence, paid work included; the textures are CC0.

## If something goes wrong
- `'node_tree'` or `'fcurves'` error: the script was written for Blender 4 and you are on 5. Ask Claude to make it work on your version, or use 4.5 LTS.
- `DEVICE ... CPU` but you have a graphics card: update the graphics driver.
- `blender` is not recognised: the path to Blender is different on your computer. Find `blender.exe` (or `Blender.app`) and use that path.
- Nothing new after `DEVICE`: the first frame also builds the scene. Give it a few minutes.
