"""Validate and import the non-colliding finishes on Meridian's terraces."""
from pathlib import Path
import hashlib
import json
import sys

HERE=Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import validate_kit, import_kit
else:
    sys.path.insert(0,str(HERE))
    from import_orbital_decks import validate_kit, import_kit

KIT=HERE.parents[1]/'SourceAssets/generated/loc_kit/meridian_paving'
LAYOUT=HERE.parents[1]/'Content/Places/meridian_next_quarters_v1.json'
FOLDER='/Game/Art/Modular/MeridianPaving'
MANIFEST='meridian_paving.json'


def validate(source=KIT, layout=LAYOUT, inventory=None):
    parts=validate_kit(source,MANIFEST,'meridian_paving_v1',FOLDER,
                       r'mp45_[0-9]{3}',{'mp45_000'},inventory)
    pages=(source/MANIFEST).read_bytes()
    plan=json.loads(layout.read_bytes())
    if plan.get('paving')!=hashlib.sha256(pages).hexdigest():
        raise ValueError('The city has changed since this survey')
    blocks=[i for p in parts for i in p['blocks']]
    if len(blocks)!=len(set(blocks)) or len(blocks)!=json.loads(pages)['sections']['blocks']:
        raise ValueError('Bad paving partition')
    rows=plan['instances'][:plan['cuts'][0]]
    for p in parts:
        key=p['id']
        slot=plan['block_part_ids'].index(key)
        if (plan['blocks'][slot]!=p['path'] or p['moving'] or p['glass'] or
                p.get('collision_triangles') or [slot,0,*p['position'],0.] not in rows):
            raise ValueError('Invalid inlay '+key)
    return parts


def configure(ue,mk,mesh):
    mk._configure_glass_overlay_mesh(mesh)
    precision(ue,mk,mesh,.08,3)


def precision(ue,mk,mesh,fallback,bits):
    """Preserve metre-scale UVs and sub-centimetre landings on wide structural meshes."""
    tools=ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    opts=tools.get_lod_build_settings(mesh,0)
    for key in ('use_full_precision_u_vs','use_full_precision_uvs'):
        if hasattr(opts,key):
            opts.set_editor_property(key,True)
            break
    else:
        raise RuntimeError('Missing full precision UV option')
    tools.set_lod_build_settings(mesh,0,opts)
    mk._configure_nanite_mesh(mesh,fallback_pct=fallback,apply_changes=False)
    settings=mesh.get_editor_property('nanite_settings')
    settings.set_editor_property('position_precision',bits)
    tools.set_nanite_settings(mesh,settings,True)


def run_editor(ue):
    import_kit(ue,validate(),KIT,FOLDER,'mn-paving-v1','MeridianPaving',opaque_overlay=configure)


if __name__=='__main__':
    try:
        import unreal
    except ImportError:
        print('MeridianPaving OK',len(validate()),'sectors')
    else:
        run_editor(unreal)
