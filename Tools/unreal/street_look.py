"""The material of the distant figures alone (and one figure, by which the importer shows that it fits): all of them wear it."""
import os
from pathlib import Path
import runpy

os.environ["SPACEGAME_STREET_ROLES"] = "guard"
try:
    runpy.run_path(str(Path(__file__).resolve().with_name("import_street_wear.py")), run_name="__main__")
finally:
    del os.environ["SPACEGAME_STREET_ROLES"]
