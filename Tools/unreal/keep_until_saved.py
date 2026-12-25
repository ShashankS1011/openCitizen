"""Keep the files of an asset while a script replaces it.

Several import scripts delete the old asset first, as Unreal cannot import over a mesh in use.
If the import then fails, the game has lost the old asset. Here the package files are copied
aside before the delete. They go back if the import fails or its result was never saved, and
the copies are deleted only once the new package is on the disk.

    kept = keep_until_saved.take("/Game/Art/SM_wall")
    ...delete, import, check...      on any fault: kept.put_back("why")
    kept.imported()                  the editor writes a raw file as it renames; that is not the save
    ...save...                       then: kept.settle()

Whatever nobody settled is settled at the end of the script. If the editor dies before that,
the copies stay and the next script that uses this module sorts them out first.
"""

from __future__ import annotations

import atexit
import shutil
from pathlib import Path

try:
    import unreal
except ImportError:
    unreal = None

ENDINGS = (".uasset", ".uexp", ".ubulk", ".uptnl")
_open: dict[str, "Kept"] = {}
_recovered: set[Path] = set()


def _say(text: str, fault: bool = False) -> None:
    if unreal is None:
        print(text)
    elif fault:
        unreal.log_error(text)
    else:
        unreal.log(text)


def _content() -> Path:
    return Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()))


def _aside() -> Path:
    return Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())) / "KeptAssets"


def _rescan(files: list[Path]) -> None:
    if unreal is None:
        return
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    registry.scan_files_synchronous([str(f) for f in files], True)


def _unsaved(package: str) -> bool:
    if unreal is None:
        return True
    return package in {p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()}


class Kept:
    """The old files of one package, and where they came from."""

    def __init__(self, package: str, content: Path, aside: Path):
        self.package = package
        self.stem = content / package.removeprefix("/Game/")
        self.copy = aside / package.removeprefix("/Game/")
        self.had = [e for e in ENDINGS if self.stem.with_name(self.stem.name + e).exists()]
        self.done = False
        self.raw = 0

    def _live(self, ending: str) -> Path:
        return self.stem.with_name(self.stem.name + ending)

    def _old(self, ending: str) -> Path:
        return self.copy.with_name(self.copy.name + ending)

    def store(self) -> None:
        if self.had:
            self.copy.parent.mkdir(parents=True, exist_ok=True)
        # The .uasset comes last: its copy says that the set is complete.
        for ending in sorted(self.had, key=lambda e: e == ".uasset"):
            part = self._old(ending).with_name(self._old(ending).name + ".part")
            shutil.copy2(self._live(ending), part)
            part.replace(self._old(ending))

    def _mark(self) -> Path:
        return self.copy.with_name(self.copy.name + ".imported")

    def imported(self) -> None:
        """The import has worked. Remember its raw file, to tell it from the finished one."""
        new = self._live(".uasset")
        if self.had and new.exists():
            self._mark().write_text(str(new.stat().st_mtime_ns))
        self.raw = new.stat().st_mtime_ns if new.exists() else 0

    def put_back(self, why: str) -> None:
        """The old asset stands again, exactly as it was."""
        if self.done:
            return
        for ending in ENDINGS:
            if ending not in self.had:
                self._live(ending).unlink(missing_ok=True)
        for ending in self.had:
            self._live(ending).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self._old(ending), self._live(ending))
        _rescan([self._live(e) for e in self.had if e == ".uasset"])
        _say(f"[keep-until-saved] REFUSED {self.package}: {why}; "
             + ("the old asset is back" if self.had else "there was no old asset"), fault=True)
        self._forget()

    def settle(self) -> bool:
        """After the save. True if the new package is on the disk; otherwise the old one goes back."""
        if self.done:
            return True
        new = self._live(".uasset")
        if not new.exists() or not new.stat().st_size:
            self.put_back("the new asset was never saved")
            return False
        if new.stat().st_mtime_ns == self.raw and _unsaved(self.package):
            self.put_back("the new asset was changed after its import, but not saved")
            return False
        self._forget()
        return True

    def _forget(self) -> None:
        for ending in self.had:
            self._old(ending).unlink(missing_ok=True)
        self._mark().unlink(missing_ok=True)
        self.done = True
        _open.pop(self.package, None)


def recover(content: Path, aside: Path) -> list[str]:
    """Copies left by a script that died. A package that is missing now gets its old files back."""
    back = []
    for old in sorted(aside.rglob("*.uasset")) if aside.exists() else []:
        package = "/Game/" + old.relative_to(aside).with_suffix("").as_posix()
        if package in _open:
            continue
        kept = Kept(package, content, aside)
        kept.had = [e for e in ENDINGS if kept._old(e).exists()]
        new = kept._live(".uasset")
        raw = kept._mark().read_text() if kept._mark().exists() else ""
        if not new.exists() or str(new.stat().st_mtime_ns) == raw:
            kept.put_back("an earlier script ended before it saved")
            back.append(package)
        else:
            kept._forget()
    return back


def take(package: str, content: Path | None = None, aside: Path | None = None) -> Kept:
    """Call before the old asset is deleted. Copies its files aside."""
    if not package.startswith("/Game/"):
        raise ValueError("Only packages below /Game/: " + package)
    content, aside = content or _content(), aside or _aside()
    if aside not in _recovered:
        _recovered.add(aside)
        recover(content, aside)
    if package in _open:
        _open[package].settle()
    kept = Kept(package, content, aside)
    kept.store()
    _open[package] = kept
    return kept


def settle_all() -> list[str]:
    """Everything still open. Returns the packages whose old asset had to go back."""
    return [k.package for k in list(_open.values()) if not k.settle()]


def fault_of(mesh) -> str:
    """Empty if a freshly imported static mesh can be used, otherwise what is wrong with it."""
    if mesh is None:
        return "the import made no static mesh"
    editor = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    if editor.get_number_verts(mesh, 0) < 3 or mesh.get_num_triangles(0) < 1:
        return "the new mesh has no triangles"
    if not mesh.get_editor_property("static_materials"):
        return "the new mesh has no materials"
    return ""


if unreal is None:
    atexit.register(settle_all)
else:
    # Python's own end comes when half of the engine has gone already.
    unreal.register_python_shutdown_callback(settle_all)
