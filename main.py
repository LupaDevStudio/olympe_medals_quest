"""
Main module of Olympe's Medals Quest.
"""

###############
### Imports ###
###############

### Kivy imports ###

# Disable back arrow
from kivy.config import Config
Config.set('kivy', 'exit_on_escape', '0')

from kivy.app import App
from kivy.uix.screenmanager import (
    ScreenManager,
    NoTransition,
    Screen
)
from kivy.uix.widget import Widget
from kivy.core.window import Window
from kivy.clock import Clock, mainthread

### Local imports ###

from tools.path import (
    PATH_IMAGES,
    ANDROID_MODE
)
from tools.constants import (
    FPS,
    MSAA_LEVEL,
    USER_DATA,
    SHARED_DATA
)
from tools.graphics import (
    COLORS
)
import screens.opening
from lupa_libraries import (
    LoadingPopup
)
from lupa_libraries.custom_widgets.achievement_notification import AchievementNotifier
from lupa_libraries.guide import GuideManager
from screens.achievements import CATEGORIES_ACHIEVEMENTS

#################
### Constants ###
#################

SCREENS_WITHOUT_GAME = [
    "temp", "opening", "home", "settings", "save",
    "credits", "achievements", "tutorial"]

# Code of the back button of the phone, and of the escape key of a computer
KEY_BACK = 27

###############
### General ###
###############


class WindowManager(ScreenManager):
    """
    Screen manager, which allows the navigation between the different menus.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.transition = NoTransition()
        self.list_previous_screens = []
        current_screen = Screen(name="temp")
        self.add_widget(current_screen)
        self.current = "temp"

        # Constant used for multiple games
        self.id_game = 1

    def go_to_previous_screen(self):
        if len(self.list_previous_screens) != 0:
            previous_screen = self.list_previous_screens.pop()
            screen_name = previous_screen[0]
            self.get_screen(screen_name).reload_kwargs(previous_screen[1])
            self.current = screen_name

    def go_to_next_screen(self, next_screen_name, current_dict_kwargs={}, next_dict_kwargs={}):
        current_screen_name = self.current
        self.list_previous_screens.append(
            (current_screen_name, current_dict_kwargs))
        self.get_screen(next_screen_name).reload_kwargs(next_dict_kwargs)
        self.current = next_screen_name


class MainApp(App, Widget):
    """
    Main class of the application.
    """

    def build_config(self, config):
        """
        Build the config file for the application.

        It sets the FPS number and the antialiasing level.
        """
        config.setdefaults('graphics', {
            'maxfps': str(FPS),
            'multisamples': str(MSAA_LEVEL)
        })

    def build(self):
        """
        Build the application.
        """

        Window.clearcolor = COLORS.dark_blue
        self.icon = PATH_IMAGES + "logo.png"

    @mainthread
    def on_resume(self):
        # A popup can be displayed above the screen manager
        screen = next(
            (widget.current_screen for widget in self.root_window.children
             if isinstance(widget, WindowManager)), None)
        if not hasattr(screen, "primary_color"):
            return super().on_resume()
        loading_popup = LoadingPopup(
            font_ratio=screen.font_ratio,
            primary_color=screen.primary_color,
            secondary_color=screen.secondary_color,
        )
        loading_popup.open()
        Clock.schedule_once(loading_popup.dismiss, 2)
        return super().on_resume()

    def on_start(self):
        if ANDROID_MODE:
            Window.update_viewport()

        # Open the opening screen
        opening_screen = screens.opening.OpeningScreen(name="opening")
        self.root_window.children[0].add_widget(opening_screen)
        self.root_window.children[0].current = "opening"

        Clock.schedule_once(
            self.root_window.children[0].get_screen("opening").launch_thread)

        # Show the user what to do during the first trimesters
        self.guide_manager = GuideManager()
        self.guide_manager.start()

        # Notify the user of the achievements unlocked
        self.achievement_notifier = AchievementNotifier(dict_icons={
            achievement_id: icon for icons in CATEGORIES_ACHIEVEMENTS.values()
            for achievement_id, icon in icons.items()})
        self.achievement_notifier.start()

        # Handle the back button of the phone
        Window.bind(on_keyboard=self.press_key)

        return super().on_start()

    def press_key(self, _window, key: int, *_args) -> bool:
        """
        Go to the previous screen or close the popup with the back button.

        Parameters
        ----------
        _window : Window
            Window of the application.
        key : int
            Code of the key, equal to 27 for the back button and for the escape key.

        Returns
        -------
        bool
            True if the key has been handled, False to let the application close.
        """
        if key != KEY_BACK:
            return False

        # A popup is always the first child of the window
        widget = self.root_window.children[0]
        if not isinstance(widget, WindowManager):
            if hasattr(widget, "press_back"):
                widget.press_back()
            return True

        screen = widget.current_screen
        return screen.press_back() if hasattr(screen, "press_back") else True

    def on_stop(self):
        super().on_stop()
        # A popup can be displayed above the screen manager
        id_game = None
        for widget in self.root_window.children:
            if isinstance(widget, WindowManager) and widget.current not in SCREENS_WITHOUT_GAME:
                id_game = SHARED_DATA.id_game
        USER_DATA.stop_game(id_game=id_game)
        USER_DATA.save_changes()


# Run the application
if __name__ == "__main__":
    if not ANDROID_MODE:
        Window.size = (405, 720)
        # Window.size = (550, 850)
        # Window.size = (720, 1080)
        # Window.size = (200, 400)
        # Window.size = (1080, 2340)
    MainApp().run()
