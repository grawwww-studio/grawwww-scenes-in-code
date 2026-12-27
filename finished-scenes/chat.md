# The whole conversation that made the owl

Claude Code, model Claude Opus 5.6, 24 December 2026, in the unzipped kit. Our three messages are all we typed. Claude's answers are as written; the only thing we changed is that long file paths are replaced by short names.
Between its messages Claude also ran Blender, looked at the pictures and edited the script; those steps are not copied here. It ran on the processor of a busy shared computer.

## We

Write a Blender shot as one Python script. Shot: a clockwork owl the size of a house wakes up on the snowy roofs of a mountain village at night.

## Claude

The slow part was waiting for memory on this shared machine, not Blender. I'll put several stills in each launch so there's only one wait and one scene build.

Chained shell commands aren't allowed here, so I'll make the same changes with the edit tool.

The shot is written as one script, `scene.py`: 10 seconds, 240 frames at 24 fps, everything built from code with no downloaded files. So far I've only looked at stills. I haven't rendered the full clip or watched it move, so the timing is untested.

**What happens in the shot**

| Time | Action |
|---|---|
| 0–1 s | The owl sleeps on a roof ridge, head bowed, snow on its head and plates. |
| 1–4 s | The chest gears tick, then run. The furnace lights up and the wind-up key turns. |
| 3–4.5 s | The slatted eyelids crack open, pause, then open fully on amber eyes with gear-shaped pupils. |
| 4–5.5 s | The head ratchets up and shakes off its snow. |
| 5.5–7.5 s | The head looks left, then right. The lights come on in the house underneath. |
| 6.5–10 s | The wings unfold feather by feather, throwing snow. The camera pulls back over the village and the owl tilts its head. |

**What I fixed after looking at the stills**
- **Background:** the hillside filled the frame, so I lowered it and the camera. The owl now stands against stars and mountains.
- **Light:** it looked like dusk and the owl was orange all over. Moonlight is now the main light, with small warm lights in the village.
- **Sleeping owl:** the copper eyelids looked like open eyes, so they are now dark steel slats.
- **Eyes:** they burned out to white, and the pupils stayed brown. The eye beams were pointing backwards into the owl's own eyes; the pupils are now black.

**Still to watch for**
- The thrown snow looks a bit like cotton balls in places.
- Some thrown lumps may pass through the owl, because they only collide with the roof and ground.
- The large roof on the right is rather plain.

**To render the whole clip**

```
blender -b --factory-startup --python-exit-code 1 --python scene.py -- --size 960x540 --samples 16 --out frames
```

At this size a frame takes about 30 seconds on the processor (Blender found no usable graphics card), so the clip takes **about 2 hours**. It could take longer, because this machine is shared and some of my test renders waited in a queue. If it stops, run the same command again and it skips the finished frames. Without the size and samples settings it renders at 1280x720 with 64 samples, which will be much slower.

The latest stills are in `stills_v7/`; the older `stills_v1` to `stills_v6` folders can be deleted. Do you want me to start the full render, make the MP4 and check the motion?

## We

yes

## Claude

Starting the full render in the background. It can be resumed if it hits the 2-hour limit for one job.

The full clip is now rendering in the background: 240 frames at 960x540, saved to `frames/`. I expect about 2 hours, plus any time it waits in this machine's memory queue.

One background job can run for 2 hours at most, so it may stop just short of the end. If it does, I'll run it again and it will pick up from the last finished frame.

When the frames are done, I'll:
1. Make `clip.mp4` with Blender.
2. Check frames through the whole clip for the head and wing timing, snow passing through the owl, flicker and brightness changes.
3. Send you a list of faults with timestamps, and fix the worst ones.

Please don't edit `scene.py` or delete `frames/` while it runs. If the render has to restart, an edited script would make the later frames look different from the earlier ones.

*We stopped this full render after a few minutes: it was going to take hours on the processor.*

## We

Too slow for this computer. Make a small clip first.

## Claude

The full render stopped when the last session ended. I'll check what it left behind and what the video tool accepts, then set up a much smaller clip.

The file is longer than I expected, so I'll check for changes I didn't make while timing two frames.

The script is as I left it.

All the frames are done. I'll make the MP4 and a contact sheet at the same time, so I can check the motion and brightness across the whole clip.

Brightness is steady, with no flicker. Now the motion.

Both halves finished in 20 minutes, against 41 last time. Making the video and checking the action part closely.

The small clip is ready: **`preview_v2.mp4`**. It shows the whole 10 seconds at 480x270 and 12 frames per second, and was made in Blender from code. I checked it as still frames laid out in order, not by playing it, so please watch it once at normal speed.

**Faults I found in the first small clip and fixed**

| Time | Fault | Now |
|---|---|---|
| 5.2–6.5 s | Head snow fell across the eyes and through the chest | It falls off the sides and back, and bounces off the body |
| 6.7–7.8 s | Wing snow appeared in mid-air before the wings got there | It comes off the feathers as they move |
| 5–9 s | Snow lumps looked like cotton balls | They are a bit smaller, though still slightly clumpy |

The rest works in order: the gears light up, the eyes open, the head lifts and turns, the wings unfold, and the owl blinks and tilts its head. Brightness stays steady, with no flicker.

**What you may still notice**
- **0–1.2 s:** almost nothing moves except the falling snow. It works as "asleep", but it's a slow start.
- **Movement looks a little choppy.** This preview uses half the frames and no motion blur, to save time.
- **The picture is slightly soft,** because of the small size and low quality setting.

**Next step:** the first full render stopped after 6 frames. Those are in `frames/` and are now out of date, so use a new folder for the next one. These are rough times for this computer, and they grow when it's busy:

| Version | Time |
|---|---|
| Same small size, all 240 frames (smooth motion) | about 40 minutes |
| 960x540, all frames, with motion blur | 2 hours or more |

I'd do the 40-minute version next, to judge the movement properly before the bigger one. Shall I start it, or do you want to change something first, such as a quicker opening?
