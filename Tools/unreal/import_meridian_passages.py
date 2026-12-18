"""Narrow Meridian passage floors, cable drops, duct banks and overhead galleries."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import validate_kit, import_kit
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import validate_kit, import_kit

KIT = HERE.parents[1] / 'SourceAssets/generated/loc_kit/meridian_passages'
FOLDER = '/Game/Art/Modular/MeridianPassages'
EXPECTED = {'mp42_'+k for k in ('steel04', 'stone04', 'stone18', 'elbow',
                                 'cord', 'tray', 'loom', 'walk', 'quay04', 'shale04',
                                 'vault', 'sail', 'shade', 'relay04', 'relay06', 'relay08')}


def validate(source=KIT, inventory=None):
    parts = validate_kit(source, 'passages.json', 'meridian_passages_v1', FOLDER,
                         r'mp42_[a-z]+[0-9]*', EXPECTED, inventory)
    for p in parts:
        key = p['id']
        if p['path'] != f'{FOLDER}/SM_{key}.SM_{key}' or p['glass'] or not p['collision_triangles']:
            raise ValueError('Incomplete passage kit '+key)
        a, b = p['collision_bounds_min'], p['collision_bounds_max']
        if not key.startswith('mp42_relay') and not (a[2] >= 3.4 or b[2] == .04):
            raise ValueError('Obstruction in pedestrian space '+key)
    return parts


def run_editor(ue):
    import_kit(ue, validate(), KIT, FOLDER, 'mn-passage-v1', 'MeridianPassages')


if __name__ == '__main__':
    try:
        import unreal
    except ImportError:
        print('MeridianPassages OK', len(validate()), 'paired meshes')
    else:
        run_editor(unreal)
