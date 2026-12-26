# Olympe's Medals Quest

Mobile management game made with Python and Kivy by LupaDevStudio.

You are Phil, a coach recruited by Olympe, the president of the island of Elysia. Train your athletes, promote the most absurd sports and win medals at the FIGHT, the great international competition organised every four years!

## Gameplay

- Every quarter, choose three activities for each athlete: trainings, jobs, rest, interviews, competitions...
- Every four years, register your athletes to the FIGHT, study the rivals and choose the tactics of each round.
- Fulfil the missions of Olympe and the contracts of the sponsors, and take difficult decisions.
- Recruit athletes, lobby for new sports and expand your sports complex.
- Follow the story until one of the two endings, then continue as long as you want or begin a new game with a heritage.

The game is available in French and in English, with three levels of difficulty.

## Launch the game

```bash
pip install -r requirements.txt
python main.py
```

The game must be launched from the root folder. The save is stored in `data.json` and the portraits in `athletes/`.

## Launch the tests

```bash
python -m unittest discover -s test -t .
```

The tests use a temporary folder and never modify your save.

## Content

| File | Content |
| --- | --- |
| `resources/events.json` | Conditions and effects of the dialogs |
| `resources/languages/dialogs_*.json` | Texts of the dialogs |
| `resources/languages/french.json`, `english.json` | Texts of the interface |
| `resources/activities.json`, `rooms.json`, `sports_complex.json`, `sports.json` | Balancing |
| `tools/data_structures.py` | Rules of the game and constants of balancing |
| `resources/dilemmas.json`, `sponsors.json`, `traits.json` | Choices of the decisions (their dialogs are named `dilemma_...`), sponsors and traits of the athletes |
| `tools/fight.py`, `competitions.py`, `goals.py`, `dilemmas.py`, `plannings.py` | Rounds of the FIGHT, favourites and chances in the competitions, missions and contracts, decisions, planning templates |
| `tools/navigation.py` | Menus unlocked and things to do displayed on the main screen |
| `tools/graphics.py` | Colors and sizes of the interface |
| `design/face_generator/build_assets.py` | Drawings of the parts of the faces |
| `design/title_screen/generate_title.py` | Layers of the title screen, assembled from the portraits |
| `tools/olympe.py` | Story, generation of the athletes |

To have access to all the menus and to skip the dialogs while developing, set `dev_mode` to `True` in `tools/constants.py`.

## Portraits of the athletes

The portraits are made of layers colored and stacked by `lupa_libraries/face_generator`. A portrait only depends on the id, the gender and the age of the athlete, and changes when the athlete is exhausted or hurt.

The layers are generated from vector shapes. To add a haircut for example, add its shape in `design/face_generator/build_assets.py`, its name in `face_generator.py`, and launch:

```bash
pip install resvg-py
python design/face_generator/build_assets.py
```

## Images

All the images can be generated again with ComfyUI. The models, the workflows, the prompts and the script are in [design/image_generation](design/image_generation/README.md).

## Compilation

See [Compilation.md](Compilation.md).

- Maybe enable AndroidX
- For now, data have been included with the installer, to remove
