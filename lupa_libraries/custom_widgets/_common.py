"""
Module containing common functions for custom widgets. 
"""

###############
### Imports ###
###############

# Python imports #

from functools import lru_cache

# Kivy imports #

from kivy.core.text import Label as CoreLabel
from kivy.uix.widget import Widget

#################
### Constants ###
#################

# Sizes tried one after the other to display a whole text
FONT_RATIOS = (1, 0.92, 0.85, 0.78, 0.72)
LINE_HEIGHT = 1.2
ELLIPSIS = "..."

#################
### Functions ###
#################


@lru_cache(maxsize=2048)
def fit_text(
        text: str, font_name: str, font_size: float, width: float,
        height: float) -> tuple[float, bool]:
    """
    Find the largest size with which a text is entirely visible, without cutting any word.

    Parameters
    ----------
    text : str
        Text to display.
    font_name : str
        Path of the font.
    font_size : float
        Highest size of the font, in pixels.
    width : float
        Width available.
    height : float
        Height available.

    Returns
    -------
    tuple[float, bool]
        Size of the font, and whether the text is still too long.
    """
    if text == "" or width <= 0 or height <= 0:
        return font_size, False
    label = CoreLabel(font_name=font_name, font_size=font_size)
    words = [label.get_extents(word)[0] for word in text.replace("\n", " ").split(" ")]
    space = label.get_extents(" ")[0]
    for ratio in FONT_RATIOS:
        limit = width / ratio
        if max(words) > limit:
            continue
        number_lines, current_width = 1, 0
        for word in words:
            if current_width > 0 and current_width + space + word > limit:
                number_lines += 1
                current_width = word
            else:
                current_width += word + (space if current_width > 0 else 0)
        if number_lines == 1 or number_lines * LINE_HEIGHT * font_size * ratio <= height:
            return font_size * ratio, False
    return font_size * FONT_RATIOS[-1], True


@lru_cache(maxsize=2048)
def wrap_text(
        text: str, font_name: str, font_size: float, width: float,
        height: float, max_lines: int = 2) -> tuple[float, str]:
    """
    Cut a text into lines with the largest possible size, ending with an ellipsis if it is too long.

    Parameters
    ----------
    text : str
        Text to display.
    font_name : str
        Path of the font.
    font_size : float
        Highest size of the font, in pixels.
    width : float
        Width available.
    height : float
        Height available.
    max_lines : int, optional (default is 2)
        Maximum number of lines.

    Returns
    -------
    tuple[float, str]
        Size of the font, and text with its line breaks.
    """
    if text == "" or width <= 0 or height <= 0:
        return font_size, text
    label = CoreLabel(font_name=font_name, font_size=font_size)

    def get_width(line: str) -> float:
        return label.get_extents(line)[0]

    def get_lines(limit: float) -> list[str]:
        list_lines = []
        for paragraph in text.split("\n"):
            line = ""
            for word in paragraph.split(" "):
                longer_line = f"{line} {word}" if line != "" else word
                if line != "" and get_width(longer_line) > limit:
                    list_lines.append(line)
                    line = word
                else:
                    line = longer_line
            list_lines.append(line)
        return list_lines

    for ratio in FONT_RATIOS:
        limit = width / ratio
        lines = get_lines(limit=limit)
        # There is always a line, even in a very thin label
        number_lines = max(1, min(max_lines, int(height / (LINE_HEIGHT * font_size * ratio))))
        if len(lines) <= number_lines and max(map(get_width, lines)) <= limit:
            return font_size * ratio, "\n".join(lines)

    # The end of the text is hidden, even with the smallest size
    is_cut = len(lines) > number_lines
    # Display as many letters as possible on the last line
    lines = lines[:number_lines - 1] + [" ".join(lines[number_lines - 1:])]
    for index, line in enumerate(lines):
        if (is_cut and index == number_lines - 1) or get_width(line) > limit:
            while line != "" and get_width(line + ELLIPSIS) > limit:
                line = line[:-1]
            lines[index] = line.rstrip(" -") + ELLIPSIS
    return font_size * ratio, "\n".join(lines)


def hide_widget(widget: Widget, do_hide=True):
    """
    Hide or unhide a widget.

    Parameters
    ----------
    widget : Widget
        Widget to change.
    do_hide : bool, optional (default is True)
        Indicates whether to hide or unhide.
    """

    if hasattr(widget, "saved_attributes"):
        if not do_hide:
            widget.height, widget.size_hint_y, widget.opacity, widget.disabled = widget.saved_attributes
            del widget.saved_attributes
    elif do_hide:
        widget.saved_attributes = widget.height, widget.size_hint_y, widget.opacity, widget.disabled
        widget.height, widget.size_hint_y, widget.opacity, widget.disabled = 0, None, 0, True
