"""
Module containing basis functions to deal with json files.

Functions
---------
load_json_file
    Load a json file, according the specified path.

save_json_file
    Save the content of the given dictionnary inside the specified json file.

restore_json_file
    Check a json file, to replace it by its backup if it cannot be read.
"""


###############
### Imports ###
###############


### Python imports ###
import json
import os


#################
### Functions ###
#################


def load_json_file(file_path: str) -> dict:
    """
    Load a json file, according the specified path.

    Parameters
    ----------
    file_path : str
        Path of the json file

    Returns
    -------
    dict
        Content of the json file
    """
    with open(file_path, "r", encoding="utf-8") as file:
        res = json.load(file)
    return res


def save_json_file(file_path: str, dict_to_save: dict) -> None:
    """
    Save the content of the given dictionnary inside the specified json file.

    Parameters
    ----------
    file_path : str
        Path of the json file

    dict_to_save : dict
        Dictionary to save

    Returns
    -------
    None
    """
    # The previous content stays complete if the application is closed while writing
    temporary_path = file_path + ".tmp"
    with open(temporary_path, "w", encoding="utf-8") as file:
        json.dump(dict_to_save, file, indent=4)
        file.flush()
        os.fsync(file.fileno())
    os.replace(temporary_path, file_path)


def restore_json_file(file_path: str, backup_path: str) -> bool:
    """
    Check a json file, to replace it by its backup if it cannot be read.

    Parameters
    ----------
    file_path : str
        Path of the json file.
    backup_path : str
        Path of the backup, updated if the file is valid.

    Returns
    -------
    bool
        Whether the file can be read now.
    """
    for path in (file_path, backup_path):
        try:
            content = load_json_file(path)
        except (OSError, ValueError):
            continue
        other_path = backup_path if path == file_path else file_path
        save_json_file(other_path, content)
        return True
    return False
