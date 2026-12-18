"""Validate and import Meridian's shared foundations, upper floors and workshops."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from .import_orbital_decks import validate_kit, import_kit
    from .import_meridian_paving import configure, precision
else:
    sys.path.insert(0, str(HERE))
    from import_orbital_decks import validate_kit, import_kit
    from import_meridian_paving import configure, precision

SOURCE = HERE.parents[1] / 'SourceAssets/generated/loc_kit/meridian_works'
LAYOUT = HERE.parents[1] / 'Content/Places/meridian_next_quarters_v1.json'
FOLDER = '/Game/Art/Modular/MeridianWorks'
MANIFEST = 'meridian_works.json'
SCHEMA = 'meridian_works_v1'
OVERLAY = {'ub49_grade', 'ub49_intake', 'ub49_diffuser'}
HALLS = ('ub49_loft_', 'ub49_sorting_')
SHELL = {'ub49_' + key for key in (
    'manifold', 'stair', 'support', 'extractor', 'interchanger',
    'landing1', 'landing2', 'landing3', 'structure1', 'structure2',
    'structure3', 'structure4',
)}


def validate(source=SOURCE, inventory=None, layout=None):
    parts = validate_kit(source, MANIFEST, SCHEMA, FOLDER, r'ub49_[a-z0-9_]+',
                         SHELL | OVERLAY, inventory)
    raw = (source / MANIFEST).read_bytes()
    data = json.loads(raw)
    if data.get('study') is not False or not data.get('placements'):
        raise ValueError('Production build required')
    placed = {key for key, pose in data['placements']}
    if 'assemblies' in data:
        rows=data['assemblies']
        ids=[a['block'] for a in rows]
        if (not ids or len(set(ids))!=len(ids)
                or any(not a['placements'] for a in rows)):
            raise ValueError('Duplicate building site or empty assembly')
        expected=[p for a in rows for p in a['placements']]
        if expected!=data['placements'][:len(expected)]:
            raise ValueError('Incorrect assembly placement order')
        if placed.intersection({p['id'] for p in parts}) != {k for k in placed if k.startswith('ub49_')}:
            raise ValueError('Missing building asset')
    for part in parts:
        key = part['id']
        if (part['path'] != f'{FOLDER}/SM_{key}.SM_{key}' or key not in placed
                or part['moving'] or part['glass']
                or bool(part.get('collision_triangles')) == (key in OVERLAY or key.endswith('_grade') or key.startswith(HALLS))):
            raise ValueError('Incorrect structural or collision assignment ' + key)
    if layout is not None:
        plan = json.loads(layout.read_bytes())
        if plan.get('works') != hashlib.sha256(raw).hexdigest():
            raise ValueError('Regenerate the city with the current structure')
        if 'assemblies' in data and (ids != plan.get('sections')
                or ids != [a['block'] for a in plan.get('architecture',())]):
            raise ValueError('Missing building site')
        indices = {key: i for i, key in enumerate(plan['block_part_ids'])}
        poses = set(map(tuple, plan['instances']))
        for key, pose in data['placements']:
            if (indices[key], 0, *pose) not in poses:
                raise ValueError('Site missing tenancy or structural part ' + key)
    return parts


def structure(ue, mk, mesh):
    precision(ue, mk, mesh, .45, 4)


def finish(ue, mk, mesh):
    # Existing opaque halls provide collision for these fitted exterior panels.
    # Keep their Nanite geometry, distance fields and shadows on the streets below.
    if not mesh.get_name().startswith(tuple('SM_' + key for key in HALLS)):
        return configure(ue, mk, mesh)
    tools = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    tools.remove_collisions(mesh)
    mesh.set_editor_property('complex_collision_mesh', None)
    body = mesh.get_editor_property('body_setup')
    if body is not None:
        body.set_editor_property('collision_trace_flag', ue.CollisionTraceFlag.CTF_USE_DEFAULT)
        instance = body.get_editor_property('default_instance')
        instance.set_editor_property('collision_profile_name', 'NoCollision')
        instance.set_editor_property('collision_enabled', ue.CollisionEnabled.NO_COLLISION)
        body.set_editor_property('default_instance', instance)
    structure(ue, mk, mesh)


def run_editor(ue):
    import_kit(ue, validate(layout=LAYOUT), SOURCE, FOLDER, 'mn-works-1',
               'MeridianWorks', opaque_overlay=finish, structure=structure)


if __name__ == '__main__':
    try:
        import unreal
    except ImportError:
        print('MeridianWorks OK', len(validate()), 'meshes')
    else:
        run_editor(unreal)
