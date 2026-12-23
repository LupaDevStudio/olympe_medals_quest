# Olympe's Medals Quest

Mobile management game made with Python and Kivy by LupaDevStudio.

You are Phil, a coach recruited by Olympe, the president of the island of Elysia. Train your athletes, promote the most absurd sports and win medals at the FIGHT, the great international competition organised every four years!

## Gameplay

- Every quarter, choose three activities for each athlete: trainings, jobs, rest, interviews, competitions...
- Every four years, register your athletes to the FIGHT and discover the results.
- Recruit athletes, lobby for new sports and expand your sports complex.
- Follow the story until one of the two endings.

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
| `tools/olympe.py` | Story, generation of the athletes and FIGHT |

To have access to all the menus and to skip the dialogs while developing, set `dev_mode` to `True` in `tools/constants.py`.

## Compilation

See [Compilation.md](Compilation.md).

- Maybe enable AndroidX
- For now, data have been included with the installer, to remove
