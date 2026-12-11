# Optional: flyover animation

Make this only when the user asks, or offer it once the design is confirmed and the cutting files are final: any
later model change means rendering it again.

## What it is

`scripts/flyover.py` renders a camera orbit around the model in three states, with cross-fades between them:

1. complete;
2. roof off;
3. roof and upper level off, the camera rising to look down into the ground-floor rooms.

It writes `media/model-flyover.mp4` (1080p) and `media/model-flyover.gif` (720 px wide, 15 fps), about 20 s.

## How it works

- **It only reads the saved `.sc`.** Every frame is a `solidcraft-cli snapshot` with a small script that hides the
  bodies of a state. It never touches the running app and never saves the design, so it can run in the background
  or in a separate session while work goes on.
- **States and camera from `build/scene.json`**, which the example generator writes: the base plate's centre and
  size, the model height, and `states`, the groups to hide per state (group names from `build/groups.json`).
  `--target x,y`, `--distance mm` and `--states '[[], ["Roof"], ["Roof", "First floor"]]'` override them.
- **Check first:** `--preview` makes a contact sheet of keyframes. Look at it before the full render.
- **Speed:** frames render in parallel (`--jobs`). `--frames DIR` keeps the frames, so a re-run skips the ones that
  exist.
- **Encoding:** ffmpeg if installed; otherwise on macOS `png2mp4.swift` (AVFoundation). The GIF is made with Pillow.

```
python3 tools/flyover.py --preview     # check the cameras
python3 tools/flyover.py               # full render: media/model-flyover.mp4 and .gif
```

Copy `png2mp4.swift` next to `flyover.py` if you copy the scripts into the project.
