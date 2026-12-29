"""
Module to store all the paths used for the app files and folders
"""

###############
### Imports ###
###############

### Python imports ###

import os

### Kivy imports ###

from kivy.utils import platform
from kivy.app import App

#################
### Constants ###
#################

ANDROID_MODE = platform == "android"
IOS_MODE = platform == "ios"

if ANDROID_MODE:
    from android.storage import app_storage_path  # pylint: disable=import-error # type: ignore
    PATH_APP_FOLDER = app_storage_path() + "/"
elif IOS_MODE:
    my_app = App()
    PATH_APP_FOLDER = my_app.user_data_dir
else:
    PATH_APP_FOLDER = "./"

# Path for the folders
PATH_RESOURCES = "resources/"

# Path for the user data
PATH_USER_DATA = PATH_APP_FOLDER + "data.json"
# Copy of the last readable data
PATH_USER_DATA_BACKUP = PATH_APP_FOLDER + "data_backup.json"
PATH_ATHLETES_IMAGES = PATH_APP_FOLDER + "athletes/"
# Create the directory if it does not exist
if not os.path.exists(PATH_ATHLETES_IMAGES):
    os.mkdir(PATH_ATHLETES_IMAGES)

# Path for the screen
PATH_SCREENS = "screens/"

# Path for the resources
PATH_IMAGES = PATH_RESOURCES + "images/"
PATH_ICONS = PATH_IMAGES + "icons/"
PATH_SPORTS_ICONS = PATH_ICONS + "sports/"
PATH_ACTIVITIES_ICONS = PATH_ICONS + "activities/"
PATH_CATEGORIES_ICONS = PATH_ICONS + "categories/"
PATH_CHARACTERS_IMAGES = PATH_IMAGES + "characters/"
PATH_BACKGROUNDS = PATH_IMAGES + "backgrounds/"
# Small images of the rooms, much faster to load than their backgrounds
PATH_THUMBNAILS = PATH_IMAGES + "thumbnails/"
PATH_TITLE_IMAGES = PATH_IMAGES + "title/"
PATH_TITLE_ILLUSTRATION = PATH_TITLE_IMAGES + "illustration.jpg"
PATH_MEDALS_IMAGES = PATH_IMAGES + "medals/"
# Building where the teams are welcomed, displayed in the menus during the FIGHT
BACKGROUND_FIGHT = "fight_reception"
# Images used while those of some places do not exist
CLOSEST_BACKGROUNDS = {
    "fight_harbour": "stadium",
    "fight_reception": "stadium",
    "fight_desk": "stadium",
    "fight_podium": "stadium",
    "fight_banquet": "stadium",
    "fight_night": "stadium",
    "canteen_dark": "canteen",
    "canteen_birthday": "canteen",
    "canteen_candles": "canteen",
    "pottery_studio": "job_room",
    "gala_dinner": "conference_room",
    "roundabout": "office",
    "elysia_island": "office",
    "olympe_ending": "medals",
    "sports_3_room": "stadium"
}
# Musics used while those of some scenes do not exist, the current one continues for the others
CLOSEST_MUSICS = {
    "olympe_ending": "olympe",
    "ariane_ending": "ariane"
}
PATH_FLAGS_IMAGES = PATH_IMAGES + "flags/"

PATH_FONTS = PATH_RESOURCES + "fonts/"
PATH_SOUNDS = PATH_RESOURCES + "sounds/"
PATH_SOUND_EFFECTS = PATH_SOUNDS + "effects/"
PATH_MUSICS = PATH_RESOURCES + "musics/"
PATH_COUNTRIES = PATH_RESOURCES + "countries.json"
PATH_SPORTS_COMPLEX_DICT = PATH_RESOURCES + "sports_complex.json"
PATH_TALKING_SPEED_DICT = PATH_RESOURCES + "talking_speed.json"
PATH_ROOMS_DICT = PATH_RESOURCES + "rooms.json"
PATH_SPORTS = PATH_RESOURCES + "sports.json"
PATH_ACTIVITIES = PATH_RESOURCES + "activities.json"
PATH_EVENTS = PATH_RESOURCES + "events.json"
PATH_TRAITS = PATH_RESOURCES + "traits.json"
PATH_DILEMMAS = PATH_RESOURCES + "dilemmas.json"
PATH_SPONSORS = PATH_RESOURCES + "sponsors.json"

# Path for the languages
PATH_LANGUAGE = PATH_RESOURCES + "languages/"

# Path for the fonts
PATH_TEXT_FONT = PATH_FONTS + "ElysiaSans-Bold.ttf"
PATH_TITLE_FONT = PATH_FONTS + "ElysiaSans-ExtraBold.ttf"

# Path for the credits
PATH_LICENSES_FOLDER = "licenses/"
PATH_CREDITS = PATH_LICENSES_FOLDER + "credits.json"

#################
### Functions ###
#################


def get_background_path(background: str) -> str:
    """
    Get the path of the image of a place, or of the closest one if it does not exist.

    Parameters
    ----------
    background : str
        Name of the image, without extension.

    Returns
    -------
    str
        Path of the image.
    """
    for name in (background, CLOSEST_BACKGROUNDS.get(background, "stadium")):
        for extension in (".jpg", ".png"):
            path = PATH_BACKGROUNDS + name + extension
            if os.path.exists(path):
                return path
    return PATH_BACKGROUNDS + "stadium.jpg"
