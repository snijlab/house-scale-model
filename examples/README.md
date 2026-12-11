# Examples

| File | What |
|---|---|
| `build_model_example.py` | A complete generator for a plain two-storey house with a gable roof (7.2 × 9.6 m inside, 1:25): four façades and three interior walls on the base plate, a loose first-floor plate with a stair hole, gables and eave walls glued to its edge, four interior walls upstairs, and a two-plate roof. 19 parts. Copy it to your project's `tools/build_model.py` and replace the HOUSE DATA section. |
| `photo_fit_example.json` | Synthetic input for `scripts/photo_fit.py`: points of the example house as seen by a known camera. The fit recovers the heights to the millimetre. |
| `example-house.png` | Renders of the example built in SolidCraft: complete, and with the roof off. |
| `example-sheet-9mm.png` | One nested 9 mm sheet of the example, with part codes and grain arrows. |

## Build the example

In an empty folder (headless, nothing opens):

```
python3 <skill>/examples/build_model_example.py
```

This writes the command batches and check files to `build/`. Then follow the rebuild steps in
`references/solidcraft.md`: with the SolidCraft app open you watch the house appear; headless you get a saved
`.sc` file to render, check, export and nest, exactly as for a real house.

```
python3 <skill>/scripts/photo_fit.py <skill>/examples/photo_fit_example.json
```

shows the camera fit on clean data, so you know what a good fit looks like before you try a real photo.
