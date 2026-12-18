"""Import paired outdoor civic works for Meridian NEXT."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import validate_kit, import_kit
else:
    sys.path.insert(0,str(HERE))
    from import_orbital_decks import validate_kit, import_kit

KIT=HERE.parents[1]/'SourceAssets/generated/loc_kit/meridian_rain_court'
FOLDER='/Game/Art/Modular/MeridianRainCourt'
EXPECTED={'mr45_'+k for k in ('calendar','loggia','treewell','bed','quay','awning','ocean')}


def validate(source=KIT,inventory=None):
    parts=validate_kit(source,'rain_court.json','meridian_rain_court_v1',FOLDER,
                       r'mr45_[a-z]+',EXPECTED,inventory)
    for p in parts:
        key=p['id']
        if p['path']!=f'{FOLDER}/SM_{key}.SM_{key}' or p['moving'] or p['glass'] or not p['collision_triangles']:
            raise ValueError('Incomplete public assembly '+key)
        a,b=p['collision_bounds_min'],p['collision_bounds_max']
        if key in ('mr45_awning','mr45_ocean'):
            if a[2]<3.6 or b[2]>6.05:
                raise ValueError('Obstruction in crossing '+key)
        elif a[2]>0. or b[2]<.25:
            raise ValueError('Unseated '+key)
    return parts


def run_editor(ue):
    import_kit(ue,validate(),KIT,FOLDER,'mn-rain-court-v1','MeridianRainCourt')


if __name__=='__main__':
    try:
        import unreal
    except ImportError:
        print('MeridianRainCourt OK',len(validate()),'paired meshes')
    else:
        run_editor(unreal)

