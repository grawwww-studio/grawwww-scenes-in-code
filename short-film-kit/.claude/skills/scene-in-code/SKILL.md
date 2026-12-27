---
name: scene-in-code
description: Build a cinematic Blender scene or short animated shot as one Python script, from a plain-English idea, and improve it by rendering stills and looking at them. Use when asked to make, model, animate or render a 3D scene in Blender with code.
---

# A Blender shot written as code

Needs Claude Code (paid plan or API credit) and Blender, free (4.5 LTS; the kit's example scenes also ran on 5.2 and 5.3).

One Python file builds the shapes, light, camera and motion from an empty scene (image textures are loaded from files), so every change is repeatable.

## Step 1, always: find Blender and check its version
Your very first command is the finder next to this file, alone: no `ls`, `which`, `free` or `nvidia-smi` before it or joined to it. Run it from the folder you are in, as one plain command:

`sh .claude/skills/scene-in-code/find-program.sh`

If the user gave a path to Blender, put it in quotes after the command. It runs `blender --version` for you. It prints `FOUND:` (how to call Blender), `VERSION:` and `FROM:`.
Tell the user which Blender and version you found, and repeat any `WARNING:`. If it prints `NOT FOUND:`, give the user that sentence as it is and stop.
On Windows without a Unix shell, run `powershell -ExecutionPolicy Bypass -File .claude\skills\scene-in-code\find-program.ps1` instead (not tested).

Do not probe the computer in other ways, do not list folders outside this one, and do not write `sleep` or `for` loops: each of those makes the user answer another permission question, or gets refused.
Write your own scene: do not look for finished ones outside this folder.

## Write for the version that is installed
Read `VERSION:` BEFORE writing any code, and write for that version. Much of what you remember is for 4.x. Changes that broke our own 4.5 scripts:

| What | 4.5 | 5.0 and newer |
|---|---|---|
| Name of Eevee | `BLENDER_EEVEE_NEXT` | `BLENDER_EEVEE` |
| MP4 output | `image_settings.file_format = "FFMPEG"` | first `image_settings.media_type = "VIDEO"`, then the same |
| Sky Texture | `NISHITA`, `dust_density` | `MULTIPLE_SCATTERING`, `aerosol_density` |
| Compositor tree | `scene.node_tree` | `scene.compositing_node_group = bpy.data.node_groups.new("Comp", "CompositorNodeTree")` |
| Compositor output | `CompositorNodeComposite` | `NodeGroupOutput`, after `tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")` |
| Glare settings | `glare.glare_type = "FOG_GLOW"`, `glare.quality = "HIGH"` | `glare.inputs["Type"].default_value = "Fog Glow"`, `glare.inputs["Quality"].default_value = "High"` |
| F-curves of an action | `action.fcurves` | gone; this works on both: `[c for l in action.layers for s in l.strips for b in s.channelbags for c in b.fcurves]` |

A script meant for both branches on `bpy.app.version >= (5, 0, 0)`. If something else fails, ask this Blender what exists (`dir()`, `bl_rna.properties`, a node's `inputs`) instead of guessing.

## Step 2: a first picture, then one honest fix
Call Blender with the printed path, in quotes, one plain command at a time (no `cd ... &&`, no variables in front):

`"<path>" -b --factory-startup --python-exit-code 1 --python scene.py -- [settings]`

1. Render ONE small frame first (480x270, 16 samples). Run it in the foreground with a long timeout and wait for it.
2. Open the picture and look at it. Write down what is wrong with it.
3. Fix at least the worst fault, render the same frame again, look again, and tell the user what changed.
Never report a scene as working before you have looked at a rendered picture.

## "Now render the whole clip"
Render every frame as PNG into a folder (`frames/`), skipping frames already on disk. Then make the MP4 with Blender itself, never with an FFmpeg program:

`"<path>" -b --factory-startup --python-exit-code 1 --python .claude/skills/scene-in-code/make_video.py -- --frames frames --out film.mp4`
The finished clip is always `film.mp4` in the top folder of the project, whatever its size. Say so when you finish. Small test clips may have other names. A shot that will be joined with others is saved as `shot1.mp4`, `shot2.mp4`, and the joined film is `film.mp4`.

**Every script picks the graphics card itself** (a fresh Blender renders Cycles on the processor until someone picks the card). Try `OPTIX`, `CUDA`, `HIP`, `METAL`, `ONEAPI` in the Cycles preferences, call `get_devices()`, enable that kind and set `scene.cycles.device = 'GPU'`; if none works, stay on the processor. Always print one line that says what draws, for example `Rendering on: NVIDIA GeForce RTX 3060 (OPTIX)` or `Rendering on: processor`.

Final pictures on a graphics card: also set `scene.cycles.denoising_use_gpu = True`. Without it Blender cleans the grain on the processor; one of our scenes took 19 seconds a picture instead of 3.

**When a clip is done, also save the finished scene as a Blender file next to it, with the same name** (clip `film.mp4`, scene `film.blend`; clip `small.mp4`, scene `small.blend`). Nobody has to ask. In the script, after the scene is built: `bpy.ops.file.pack_all()`, then `bpy.ops.wm.save_as_mainfile(filepath=..., compress=True)`. The file must play in Blender without the script, so keyframe everything that moves (no frame handlers, nothing set only inside the render loop), with the camera and clear object names. Tell the user both file names.

Say how long the full render will take (from the time of one frame) before you start it.

## "Join these shots and put this sound under them"
`"<path>" -b --factory-startup --python-exit-code 1 --python .claude/skills/scene-in-code/make_video.py -- --clips one.mp4 two.mp4 --sound music.wav --out film.mp4`

## The five lines, as taught
Send them one at a time, and look at the pictures between them. Fill in what is in [brackets].

1. Write a Blender shot as one Python script. Shot: [your subject, the place, what moves].
2. Render stills of the first, middle and last frame, small and fast. Look at them and tell me what's wrong.
3. Fix the light first: one main light, shadows in the opposite colour, then haze.
4. Now the subject: outline, then movement, then surface.
5. Keep [what you like]. List every other fault with its timestamp, then fix them.

## Script shape
- When you run Blender yourself, start with `read_factory_settings(use_empty=True)`. When the user pastes the script into an open Blender window, never call it, because it deletes the script. Empty the open file instead: `for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)`, then `bpy.data.orphans_purge(do_recursive=True)`. Fix the random seed.
- Take frame range, size, samples, exposure and output folder from the arguments after `--`, so a test and the final use the same file and the command is the same on every system.
- Small helpers first: mesh from vertices and faces, linked instance, curve, material, light.
- Order of the file: helpers, materials, architecture, ground and water, plants and props, hero subject, secondary life, air and particles, lights, sky, camera, render settings.
- Repeated things (fish, rocks, leaves) are instances or one joined mesh.
- Print the device in use, the face count and the seconds of every frame. Skip frames already on disk, so a render can resume.
- Downloaded textures only if their licence allows giving them away (check at the source page and write it down). Everything else is geometry and noise.

## Order of work
1. Write the shot as one sentence: subject, place, what moves, how long, where the camera is.
2. Block it: big shapes, camera, one sun. Render stills at the first, middle and last frame, half size, few samples (seconds each). Look at them.
3. Light: one main light, shadows in the opposite colour, then haze. Name the time of day and what gives the light (sun, moon, lamp, the subject itself). Fix the light before adding detail.
4. Hero subject: silhouette, then movement, then skin.
5. Secondary life and air (a shoal, ivy in wind, mist, dust).
6. Test stills, then a full render. Then look at pictures from the whole clip, in order, and list every fault with its time.
7. Fix the list without restyling what was liked. Keep a copy of each version (`scene_v1.py`, `scene_v2.py`).

## After every still, look and answer
- Are there at least two colours of light, or one flat wash?
- Is anything burnt out or crushed? Check the brightest surface of the hero too (a pale belly burns first).
- Does anything look like something else? (a boat and figure that read as a candle; column drums that read as logs)
- Can you tell what the subject is from its outline alone, on the FIRST frame too?
- Does anything repeat visibly, look like a flat polygon, or show stair-step edges?
- Does anything nearly touch or cross anything else along the path?
- Are particles near the camera appearing as big blobs?

## After the full clip, also check
- Brightness over time: the camera or subject moving toward a bright area made exposure climb about half over one shot. Animate the exposure against it.
- Skin or texture sliding on a deforming body.
- The body's movement: a tail that does not bend as a travelling wave looks stiff.
- The last frame: is the subject cut by the edge? The first frame: does it read?
- Flicker and noise in haze and light shafts.

## Mistakes this way of working already made, and the fix
| Mistake | Fix |
|---|---|
| Rubble made of boxes, a stump made as a simple lathe | Subdivide, then push vertices with fractal and Voronoi noise, chop one side; columns get flutes, joints and a broken top |
| Broken tops turned into spikes | Lower noise frequency and amplitude at the top |
| Monochrome blue haze | Warmer, stronger sun; thinner, less tinted volume |
| The correction overshot and burnt the image | Change exposure, sun, haze and glare threshold, then render the same stills again |
| "Warm sun" asked for in a night scene: Claude turned the night into day | Say one main light and its opposite colour in the shadows, and say what must stay (night, dusk) |
| Holes cut by deleting grid cells: stair-step edges | Clip each cell against the noise field so the hole edge is smooth |
| Flat arched windows | Add mullions and tracery as curves |
| Belly pleats like corduroy | Fewer, shallower, irregular with noise; store depth per vertex and darken only there |
| One flat skin tone | Blotches and speckle from noise; lighter belly |
| Texture swimming while the body bends | Paint from each vertex's rest position, saved as a mesh attribute, not from object coordinates |
| Blade fins, triangular flukes, stiff tail | Thickness and chord profiles along the fin; flukes pitch against the beat; wave grows toward the tail |
| Bead eyes | Smaller, placed by looking at the real animal's proportions |
| Subject reads as a blob at the start | Turn it so the side shows early in the shot |
| Fish like confetti | A few clumps with a shared direction, dark back and light side, tail wiggle |
| Hexagon leaves, frozen | A lobed leaf outline and a wind (wave) modifier |
| A prop nobody can read | Give it the parts that make it readable (arms, cloak, a pole, the lantern on a post) and turn it to show its side |

## Honesty
Say "made in Blender from code" only for pictures Blender rendered. Do not promise that the same words give the same result.
