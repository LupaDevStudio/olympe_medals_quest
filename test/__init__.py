"""
Tests of the application.

The save files and the portraits are written in a temporary folder, so that the tests never
modify the data of the user. Launch them from the root folder with:
`python -m unittest discover -s test -t .`
"""

###############
### Imports ###
###############

### Python imports ###

import os
import sys
import tempfile

###############
### General ###
###############

# The paths of the save files are chosen when the package tools is imported
if "tools" in sys.modules:
    raise ImportError(
        "Launch the tests with `python -m unittest discover -s test -t .`")

PATH_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PATH_ROOT)
os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_LOG_MODE", "PYTHON")

TEMPORARY_FOLDER = tempfile.TemporaryDirectory()
for folder in ["resources", "licenses"]:
    os.symlink(
        os.path.join(PATH_ROOT, folder),
        os.path.join(TEMPORARY_FOLDER.name, folder))
os.chdir(TEMPORARY_FOLDER.name)
