"""
Manage when Python looks for the objects to delete, which freezes the game for a short time.

By default, Python does it at any time, often in the middle of the creation of a menu. Here, the
objects which are never deleted are ignored, and the others are checked once a menu is displayed.
"""

###############
### Imports ###
###############

### Python imports ###

import gc

#################
### Constants ###
#################

# New objects before a quick check, and quick checks before the longer ones. The complete check is
# only launched automatically if the user never stays on a menu
THRESHOLDS = (20000, 10, 5)
# New objects needed to launch a complete check when a menu is displayed
MIN_NEW_OBJECTS = 200000
# Time in seconds between the display of a menu and the check
TIME_BEFORE_CHECK = 0.8

#################
### Functions ###
#################


def ignore_loaded_objects() -> None:
    """
    Never check again the current objects: the data, the screens and the rules of their widgets.
    """
    gc.collect()
    gc.freeze()
    gc.set_threshold(*THRESHOLDS)


def delete_old_objects(*_) -> None:
    """
    Delete the widgets of the previous menus, if there are enough of them.
    """
    new_objects, number_quick_checks, number_long_checks = gc.get_count()
    number_checks = number_quick_checks + THRESHOLDS[1] * number_long_checks
    if new_objects + THRESHOLDS[0] * number_checks >= MIN_NEW_OBJECTS:
        gc.collect()
