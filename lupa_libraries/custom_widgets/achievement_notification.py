"""
Module of the notifications displayed when an achievement is unlocked.
"""

###############
### Imports ###
###############

### Kivy imports ###

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.properties import (
    NumericProperty,
    StringProperty
)
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.screenmanager import ScreenManager

### Local imports ###

from tools.constants import (
    SHARED_DATA,
    TEXT,
    USER_DATA
)
from tools.olympe import get_events_dict
from tools.path import PATH_ICONS
from tools.sounds import play_effect

#################
### Constants ###
#################

# The user is reading a dialog or watching the FIGHT during these screens
SCREENS_WITHOUT_NOTIFICATION = [
    "temp", "opening", "dialog", "competition_event", "competition_results"]
# Beyond this number, there is only one notification for all the achievements
MAX_NOTIFICATIONS = 3
ICON_SEVERAL = "achievements"

# Durations in seconds
SLIDE_DURATION = 0.35
DISPLAY_DURATION = 2.6
UPDATE_DURATION = 0.25

###############
### Classes ###
###############


class AchievementNotification(RelativeLayout):
    """
    Banner sliding from the top of the window, which lets the touches go through.
    """

    font_ratio = NumericProperty(1)
    title = StringProperty()
    text = StringProperty()
    icon_source = StringProperty()
    # Visible part of the banner, between 0 and 1
    visible_ratio = NumericProperty(0)


class AchievementNotifier:
    """
    Class to display one after the other the achievements which have just been unlocked.
    """

    def __init__(self, dict_icons: dict[str, str]) -> None:
        """
        Parameters
        ----------
        dict_icons : dict[str, str]
            Name of the icon of each achievement.
        """
        self.dict_icons = dict_icons
        self.notification: AchievementNotification | None = None

    def start(self) -> None:
        Clock.schedule_interval(self.update, UPDATE_DURATION)

    def update(self, *_) -> None:
        if self.notification is not None or USER_DATA.new_achievements == []:
            return
        screen = self.get_available_screen()
        if screen is None:
            return
        # The achievements of the previous versions do not have any text
        list_ids = [
            achievement_id for achievement_id in USER_DATA.new_achievements
            if achievement_id in TEXT.achievements]
        if list_ids == []:
            USER_DATA.new_achievements.clear()
            return

        menu_text = TEXT.achievements_menu
        if len(list_ids) > MAX_NOTIFICATIONS:
            USER_DATA.new_achievements.clear()
            self.show(
                title=menu_text["notification_several"].replace("@", str(len(list_ids))),
                text=menu_text["notification_help"], icon=ICON_SEVERAL,
                font_ratio=screen.font_ratio)
        else:
            USER_DATA.new_achievements.remove(list_ids[0])
            self.show(
                title=menu_text["notification"], text=TEXT.achievements[list_ids[0]]["name"],
                icon=self.dict_icons[list_ids[0]], font_ratio=screen.font_ratio)
        USER_DATA.save_changes()

    def get_available_screen(self):
        """
        Get the current screen, or None if the notification has to wait to not spoil anything.
        """
        manager = next(
            (widget for widget in Window.children if isinstance(widget, ScreenManager)), None)
        if manager is None or manager.current in SCREENS_WITHOUT_NOTIFICATION:
            return None
        # The animations are in full screen, contrary to the popups
        if any(getattr(widget, "is_animation", False) for widget in Window.children):
            return None
        GAME = SHARED_DATA.GAME
        if GAME is not None and (GAME.competition_results != [] or any(
                get_events_dict(dialog_code=dialog_id).get("before_report", False)
                for dialog_id in GAME.notifications_list)):
            return None
        return manager.current_screen

    def show(self, title: str, text: str, icon: str, font_ratio: float) -> None:
        self.notification = AchievementNotification(
            font_ratio=font_ratio, title=title, text=text,
            icon_source=PATH_ICONS + icon + ".png")
        # Only the drawing is added to the window: the first child must stay the last popup
        Window.canvas.after.add(self.notification.canvas)
        play_effect("achievement")
        animation = Animation(
            visible_ratio=1, duration=SLIDE_DURATION, transition="out_back") + Animation(
                duration=DISPLAY_DURATION) + Animation(
                    visible_ratio=0, duration=SLIDE_DURATION, transition="in_quad")
        animation.bind(on_complete=self.hide)
        animation.start(self.notification)

    def hide(self, *_) -> None:
        Window.canvas.after.remove(self.notification.canvas)
        self.notification = None
