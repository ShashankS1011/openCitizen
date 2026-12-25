"""Validate and import the low rails for Port Meridian's open edges."""
from __future__ import annotations

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import validate_kit, import_kit
    from .import_meridian_paving import precision
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import validate_kit, import_kit
    from import_meridian_paving import precision

SOURCE = HERE.parents[1] / 'SourceAssets/generated/loc_kit/meridian_mends'
FOLDER = '/Game/Art/Modular/MeridianMends'
# A level piece, eight that follow a slope with upright posts, and a post that ends the line.
PARTS = {'ub49_edgerail_' + quarter + slope for quarter in ('dusk', 'garden', 'pearl', 'wharf')
         for slope in ('', *(f'_r{n:03d}' for n in (15, 30, 45, 60, 80, 100, 125, 150)), '_end')}


def validate(source=SOURCE, inventory=None):
    parts = validate_kit(source, 'meridian_mends.json', 'meridian_mends_kit_v1', FOLDER,
                         r'ub49_edgerail_[a-z]+(_r\d{3}|_end)?', PARTS, inventory)
    for part in parts:
        key = part['id']
        # A rail that people can walk through is worse than none.
        if part['path'] != f'{FOLDER}/SM_{key}.SM_{key}' or part['moving'] or part['glass'] or not part.get('collision_triangles'):
            raise ValueError('Incorrect rail ' + key)
    return parts


def structure(ue, mk, mesh):
    precision(ue, mk, mesh, .45, 4)


def run_editor(ue):
    import_kit(ue, validate(), SOURCE, FOLDER, 'mn-mends-2', 'MeridianMends', structure=structure)


if __name__ == '__main__':
    try:
        import unreal
    except ImportError:
        print('MeridianMends OK', len(validate(Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE)), 'meshes')
    else:
        run_editor(unreal)
