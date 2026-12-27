# Claude + Blender: write one sentence, get a 3D shot

A free folder with a Claude skill and finished scenes: you write one sentence, Claude writes the Blender code, looks at its own still pictures and fixes what is wrong.

**[Download the folder (63 MB)](https://github.com/grawwww-studio/grawwww-scenes-in-code/releases/latest/download/grawwww-scenes-in-code.zip)**

[Download the two big scenes (156 MB)](https://github.com/grawwww-studio/grawwww-scenes-in-code/releases/latest/download/grawwww-scenes-in-code-big-scenes.zip), if you want them: the jellyfish and the lanterns as Blender files. They are extra.

Video: https://youtu.be/iTVArJn01fo

![A giant clockwork owl with open wings on a snowy roof at night](images/owl.jpg)

## Five steps
1. Install Blender. It's free: https://www.blender.org/download/
2. Get Claude's app: https://claude.com/download. You need a plan: twenty dollars a month (Claude Pro, before tax, on 24 December 2026).
3. Download the free folder, and unzip it.
4. In the app, click Code, and open that folder. Open `short-film-kit`, not `finished-scenes`.
5. Paste our sentence, or your own idea, and press Enter.

Our sentence:

    Write a Blender shot as one Python script. Shot: a clockwork owl the size of a house wakes up on the snowy roofs of a mountain village at night.

Your own idea:

    Write a Blender shot as one Python script. Shot: [your subject, the place, what moves].

More detail, and the same steps with a terminal: [START-HERE.txt](short-film-kit/START-HERE.txt).

You will get your own owl, not ours. Claude writes new code every time.

## No paid plan?
- Open `owl.blend` (in the download, folder `finished-scenes`) in free Blender. No Claude needed.
- Or use Claude's free plan to write the code: [FREE-CHAT.txt](short-film-kit/FREE-CHAT.txt) has the text and the steps. We tested it with the free plan's model in Claude Code with tools off, not in the free chat on claude.ai.

## Limits
- **Windows is not tested.** Claude and Blender run there. We have not tried this folder there.
- **Claude does not see motion.** It looks at still pictures. Watch your clip yourself.
- We made the shots with Claude Code on Linux. We drew some of our scenes on a Mac.
- We have not run the Claude app ourselves. The app steps come from [Anthropic's guide](https://code.claude.com/docs/en/desktop-quickstart).
- We have not tried: the free chat on claude.ai, the official Blender connector, vertical video, or a local model.
- We don't know how many shots fit into the smallest paid plan. We used a bigger one.
- The clips Blender makes have no sound.

## What is in this repository
Only the files you can read. The Blender files, the textures and the other scripts are in the download.

| Folder | What |
|---|---|
| [short-film-kit/](short-film-kit/) | The folder you open with Claude: [the skill](short-film-kit/.claude/skills/scene-in-code/SKILL.md), START-HERE, the free-chat text, [more requests to paste](short-film-kit/REQUESTS.txt) |
| [finished-scenes/](finished-scenes/) | [The owl's whole chat](finished-scenes/chat.md), [its script](finished-scenes/owl_scene.py), the sentences behind the other scenes, [the shoelaces messages](finished-scenes/shoelaces/README.md) |
| [images/](images/) | Three frames |

The same owl at sunrise, and changed into a fox:

![The owl at sunrise](images/dawn.jpg)
![A clockwork fox on the same roof](images/fox.jpg)

## Licence
Our files are MIT, paid work included: keep the licence notice. The textures are CC0 and not ours. Blender and Claude are not included. See [NOTICE.md](NOTICE.md).
