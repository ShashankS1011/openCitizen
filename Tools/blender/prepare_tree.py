"""Builds game-ready levels of detail from a film-resolution scanned tree, with headless Blender.

    blender -b --factory-startup --python-exit-code 1 -P Tools/blender/prepare_tree.py -- \
        tree.gltf out_dir --alpha leaves_alpha.jpg --foliage leaves --trunk "trunk$" [options]

Normally run for every tree in Tools/assets/trees.json by Tools/assets/build_trees.py.

A scanned tree is a trunk, thousands of small branches, and tens or hundreds of thousands of
small cards, each showing a sprig of needles or a few leaves cut out by an alpha mask. Ordinary
triangle reduction collapses the cards and leaves a bare skeleton. This instead:

  - keeps a random share of the cards and enlarges the survivors so the crown stays full, which
    is how tree levels of detail are normally made, and simplifies each kept card;
  - keeps the trunk, reduced on its own budget so it is never starved by the small parts;
  - keeps the large limbs and a random share of the small branches;
  - makes the last level a pair of crossed flat cards showing a picture of the whole tree, for
    forests seen from a distance.

Per variant in the file this writes <name>_LOD0.glb .. <name>_LOD2.glb, <name>_LOD3.glb (the
crossed cards) with <name>_billboard.png, a preview picture, and an entry in report.json. Origins
are on the ground under the trunk; +Z is up; units are metres. Materials keep their source names
so the engine can attach its own; no textures are embedded.

Without Nanite this is what a forest is drawn with. The untouched source stays the input for a
later full-detail Nanite build.
"""

import argparse
import json
import math
import os
import re
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

BIG_BRANCH_TRIANGLES = 400  # branch pieces at least this large are limbs and are always kept


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("output_dir")
    parser.add_argument("--alpha", required=True, help="cut-out mask for the foliage material")
    parser.add_argument("--foliage", default="twig", help="regular expression matching the foliage material")
    parser.add_argument("--trunk", default="trunk", help="regular expression matching the trunk material")
    parser.add_argument("--cards", default="16000,3000,700", help="foliage cards kept per level")
    parser.add_argument("--card-max-triangles", type=int, default=8,
                        help="foliage pieces up to this size are cards; larger ones are twigs")
    parser.add_argument("--card-triangles", type=int, default=0,
                        help="simplify kept cards to about this many triangles each (0 leaves them alone)")
    parser.add_argument("--trunk-triangles", default="1500,400,150", help="trunk triangles per level")
    parser.add_argument("--branch-share", default="1,1,0", help="share of small branches kept per level")
    parser.add_argument("--wood", default="4500,2500,0", help="branch triangles per level; 0 drops the branches")
    parser.add_argument("--max-scale", type=float, default=5.5, help="most a kept card may be enlarged")
    parser.add_argument("--scale", type=float, default=1.0, help="resize the whole tree")
    parser.add_argument("--only", default="", help="comma-separated variant names to build (default: all)")
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:])


def clean_name(name):
    for suffix in ("_LOD0", "_lod0"):
        if name.endswith(suffix):
            name = name[: -len(suffix)]
    return name


def activate(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def bounds(obj):
    points = np.array([obj.matrix_world @ Vector(corner) for corner in obj.bound_box])
    return points.min(axis=0), points.max(axis=0)


def triangle_count(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def lowest_point(obj):
    """Lowest vertex height, read from the mesh itself (bound_box can lag behind an edit)."""
    heights = np.zeros(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", heights)
    return float(heights.reshape(-1, 3)[:, 2].min()) if len(heights) else 0.0


def face_kind(mesh):
    values = np.zeros(len(mesh.polygons), dtype=np.int32)
    mesh.attributes["kind"].data.foreach_get("value", values)
    return values


def select_faces(obj, mask):
    """Leaves exactly the faces in mask selected, in face-select edit mode."""
    activate(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.data.polygons.foreach_set("select", mask.astype(bool))
    obj.data.update()
    bpy.ops.object.mode_set(mode="EDIT")


def unlit_cutout(material, alpha_image):
    """Rewires a material to show its base colour unlit, cut out by alpha_image if given.

    Used for the previews and the billboard picture, which must hold colour, not lighting.
    """
    tree = material.node_tree
    base = next((node for node in tree.nodes if node.type == "TEX_IMAGE" and node.image), None)
    output = next(node for node in tree.nodes if node.type == "OUTPUT_MATERIAL")
    emission = tree.nodes.new("ShaderNodeEmission")
    if base:
        tree.links.new(base.outputs["Color"], emission.inputs["Color"])
    result = emission
    if alpha_image is not None:
        mask = tree.nodes.new("ShaderNodeTexImage")
        mask.image = alpha_image
        mask.image.colorspace_settings.name = "Non-Color"
        cut = tree.nodes.new("ShaderNodeMath")
        cut.operation = "GREATER_THAN"
        cut.inputs[1].default_value = 0.4
        tree.links.new(mask.outputs["Color"], cut.inputs[0])
        transparent = tree.nodes.new("ShaderNodeBsdfTransparent")
        mix = tree.nodes.new("ShaderNodeMixShader")
        tree.links.new(cut.outputs[0], mix.inputs[0])
        tree.links.new(transparent.outputs[0], mix.inputs[1])
        tree.links.new(emission.outputs[0], mix.inputs[2])
        result = mix
    tree.links.new(result.outputs[0], output.inputs["Surface"])
    material.use_backface_culling = False
    for attribute, value in (("blend_method", "HASHED"), ("surface_render_method", "DITHERED")):
        if hasattr(material, attribute):
            try:
                setattr(material, attribute, value)
            except (TypeError, AttributeError):
                pass


def connected_pieces(triangles, vertex_count):
    """Labels every vertex with the smallest vertex index it is joined to through the triangles."""
    labels = np.arange(vertex_count, dtype=np.int64)
    if len(triangles) == 0:
        return labels
    while True:
        smallest = labels[triangles].min(axis=1)
        updated = labels.copy()
        for corner in range(3):
            np.minimum.at(updated, triangles[:, corner], smallest)
        updated = updated[updated]
        if np.array_equal(updated, labels):
            return labels
        labels = updated


def piece_order(labels):
    """A fixed pseudo-random number in 0..1 per piece, so each level keeps a subset of the one above."""
    return ((labels * 2654435761) % 4294967296) / 4294967296.0


def analyse(obj, foliage_pattern, trunk_pattern, card_max_triangles):
    """Sorts the mesh into trunk, branch pieces and foliage cards, and finds each card's centre."""
    mesh = obj.data
    mesh.calc_loop_triangles()
    triangles = len(mesh.loop_triangles)
    tri_verts = np.zeros(triangles * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices", tri_verts)
    tri_verts = tri_verts.reshape(-1, 3)
    tri_material = np.zeros(triangles, dtype=np.int32)
    mesh.loop_triangles.foreach_get("material_index", tri_material)

    names = [slot.material.name if slot.material else "" for slot in obj.material_slots]
    foliage_slots = [i for i, name in enumerate(names) if re.search(foliage_pattern, name)]
    trunk_slots = [i for i, name in enumerate(names) if re.search(trunk_pattern, name) and i not in foliage_slots]
    if not foliage_slots:
        raise SystemExit(f"no material matches foliage pattern '{foliage_pattern}' in {names}")

    vertex_count = len(mesh.vertices)
    coords = np.zeros(vertex_count * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", coords)
    coords = coords.reshape(-1, 3)

    tri_is_foliage = np.isin(tri_material, foliage_slots)
    tri_is_trunk = np.isin(tri_material, trunk_slots)
    foliage_tris = tri_verts[tri_is_foliage]
    labels = connected_pieces(foliage_tris, vertex_count)
    piece_triangles = np.bincount(labels[foliage_tris[:, 0]], minlength=vertex_count)
    is_card = (piece_triangles > 0) & (piece_triangles <= card_max_triangles)

    foliage_vertices = np.unique(foliage_tris)
    sums = np.zeros((vertex_count, 3))
    np.add.at(sums, labels[foliage_vertices], coords[foliage_vertices])
    members = np.bincount(labels[foliage_vertices], minlength=vertex_count)
    centres = sums / np.maximum(members, 1)[:, None]

    polygon_count = len(mesh.polygons)
    poly_material = np.zeros(polygon_count, dtype=np.int32)
    mesh.polygons.foreach_get("material_index", poly_material)
    loop_start = np.zeros(polygon_count, dtype=np.int32)
    mesh.polygons.foreach_get("loop_start", loop_start)
    loop_vertex = np.zeros(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", loop_vertex)
    first_vertex = loop_vertex[loop_start]
    poly_is_foliage = np.isin(poly_material, foliage_slots)
    poly_label = labels[first_vertex]
    poly_is_card = poly_is_foliage & is_card[poly_label]
    poly_is_trunk = np.isin(poly_material, trunk_slots)

    # Everything else is branch wood, including the twigs the cards sit on. Pieces of it are
    # found the same way, so small ones can be thinned out and large limbs kept.
    tri_is_branch = ~tri_is_trunk & ~(tri_is_foliage & is_card[labels[tri_verts[:, 0]]])
    branch_tris = tri_verts[tri_is_branch]
    branch_labels = connected_pieces(branch_tris, vertex_count)
    branch_triangles = np.bincount(branch_labels[branch_tris[:, 0]], minlength=vertex_count) if len(branch_tris) else np.zeros(vertex_count, dtype=np.int64)
    poly_is_branch = ~poly_is_trunk & ~poly_is_card
    poly_branch_label = branch_labels[first_vertex]

    card_labels = np.nonzero(is_card)[0]
    return {
        "coords": coords,
        "labels": labels,
        "centres": centres,
        "foliage_vertices": foliage_vertices,
        "poly_label": poly_label,
        "poly_is_card": poly_is_card,
        "poly_is_trunk": poly_is_trunk,
        "poly_is_branch": poly_is_branch,
        "poly_branch_big": branch_triangles[poly_branch_label] >= BIG_BRANCH_TRIANGLES,
        "poly_branch_order": piece_order(poly_branch_label),
        "card_labels": card_labels,
        "order": piece_order(card_labels),
    }


def split_off(level, kind_value):
    """Moves the faces of one kind into their own object and returns it (None if there are none)."""
    mask = face_kind(level.data) == kind_value
    if not mask.any():
        return None
    select_faces(level, mask)
    before = set(bpy.context.scene.objects)
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    return next(obj for obj in bpy.context.scene.objects if obj not in before)


def reduce_to(obj, target):
    count = triangle_count(obj)
    if count > target > 0:
        activate(obj)
        modifier = obj.modifiers.new("Decimate", "DECIMATE")
        modifier.ratio = target / count
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    return triangle_count(obj)


def build_level(source, data, name, card_target, card_triangles, trunk_target, branch_share, wood_target, max_scale):
    card_count = len(data["card_labels"])
    keep_share = min(1.0, card_target / max(card_count, 1))
    scale = 1.0 if keep_share >= 1.0 else min(max_scale, math.sqrt(1.0 / keep_share) * 0.85)

    level = source.copy()
    level.data = source.data.copy()
    level.name = name
    level.hide_render = False  # the source is hidden from renders, and a copy inherits that
    bpy.context.scene.collection.objects.link(level)
    mesh = level.data

    kept = np.zeros(len(data["labels"]), dtype=bool)
    kept[data["card_labels"][data["order"] < keep_share]] = True

    # Enlarge each surviving card about its own centre.
    coords = data["coords"].copy()
    vertices = data["foliage_vertices"]
    grow = vertices[kept[data["labels"][vertices]]]
    centre = data["centres"][data["labels"][grow]]
    coords[grow] = centre + (coords[grow] - centre) * scale
    mesh.vertices.foreach_set("co", coords.reshape(-1))

    # 0 = trunk; 3 = branch wood to keep; 1 = card to keep; 2 = to drop. The trunk is reduced on
    # its own: reduced together with the branches, the thousands of small branch pieces use up
    # the whole budget and the trunk collapses to nothing.
    kind = np.full(len(mesh.polygons), 2, dtype=np.int32)
    kind[data["poly_is_trunk"]] = 0
    kind[data["poly_is_card"] & kept[data["poly_label"]]] = 1
    if wood_target > 0 and branch_share > 0.0:
        keep_branch = data["poly_is_branch"] & (data["poly_branch_big"] | (data["poly_branch_order"] < branch_share))
        kind[keep_branch] = 3
    attribute = mesh.attributes.new("kind", "INT", "FACE")
    attribute.data.foreach_set("value", kind)
    mesh.update()

    if (kind == 2).any():
        select_faces(level, kind == 2)
        bpy.ops.mesh.delete(type="FACE")
        bpy.ops.object.mode_set(mode="OBJECT")

    trunk = split_off(level, 0)
    trunk_kept = reduce_to(trunk, trunk_target) if trunk else 0
    branches = split_off(level, 3)
    branches_kept = reduce_to(branches, wood_target) if branches else 0
    # What is left in the level itself is the cards.
    if card_triangles > 0:
        reduce_to(level, int(kept.sum()) * card_triangles)

    bpy.ops.object.select_all(action="DESELECT")
    for part in (trunk, branches):
        if part:
            part.select_set(True)
    level.select_set(True)
    bpy.context.view_layer.objects.active = level
    if trunk or branches:
        bpy.ops.object.join()
    level.data.attributes.remove(level.data.attributes["kind"])
    return level, {"cards": int(kept.sum()), "card_scale": round(scale, 2), "trunk_triangles": trunk_kept,
                   "branch_triangles": branches_kept, "triangles": triangle_count(level)}


def render_picture(objects, path, width_px, height_px, centre, extent, distance):
    scene = bpy.context.scene
    visible = set(objects)
    hidden = []
    for obj in scene.objects:
        if obj.type == "MESH" and obj not in visible and not obj.hide_render:
            obj.hide_render = True
            hidden.append(obj)
    camera_data = bpy.data.cameras.new("Shot")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = extent
    camera_data.clip_end = distance * 4.0
    camera = bpy.data.objects.new("Shot", camera_data)
    scene.collection.objects.link(camera)
    camera.location = Vector(centre) + Vector((0.0, -distance, 0.0))
    camera.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    scene.camera = camera
    scene.render.resolution_x = width_px
    scene.render.resolution_y = height_px
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera)
    for obj in hidden:
        obj.hide_render = False


def build_billboard(name, low, high):
    """Two crossed upright cards the size of the tree, both showing the same picture."""
    width = float(max(high[0] - low[0], high[1] - low[1]))
    height = float(high[2] - low[2])
    half = width * 0.5
    vertices = [
        (-half, 0.0, 0.0), (half, 0.0, 0.0), (half, 0.0, height), (-half, 0.0, height),
        (0.0, -half, 0.0), (0.0, half, 0.0), (0.0, half, height), (0.0, -half, height),
    ]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], [(0, 1, 2, 3), (4, 5, 6, 7)])
    uv = mesh.uv_layers.new(name="UVMap")
    for polygon in mesh.polygons:
        for loop, corner in zip(polygon.loop_indices, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            uv.data[loop].uv = corner
    material = bpy.data.materials.new(name + "_billboard")
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj, width, height


def export(obj, path):
    activate(obj)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_image_format="NONE")


def main():
    args = parse_args()
    card_targets = [int(v) for v in args.cards.split(",")]
    wood_targets = [int(v) for v in args.wood.split(",")]
    trunk_targets = [int(v) for v in args.trunk_triangles.split(",")]
    branch_shares = [float(v) for v in args.branch_share.split(",")]
    only = {name for name in args.only.split(",") if name}
    os.makedirs(args.output_dir, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    bpy.ops.import_scene.gltf(filepath=args.source)
    alpha = bpy.data.images.load(args.alpha)
    for material in bpy.data.materials:
        unlit_cutout(material, alpha if re.search(args.foliage, material.name) else None)

    sources = sorted((obj for obj in scene.objects if obj.type == "MESH"), key=lambda o: o.name)
    report = {"source": args.source, "variants": []}
    for source in sources:
        name = clean_name(source.name)
        if only and name not in only:
            source.hide_render = True
            continue

        # Bake the placement into the vertices and put the origin on the ground under the trunk.
        activate(source)
        source.matrix_world = source.matrix_world.copy()
        source.parent = None
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        low, high = bounds(source)
        source.data.transform(Matrix.Translation((-(low[0] + high[0]) * 0.5, -(low[1] + high[1]) * 0.5, -low[2])))
        if args.scale != 1.0:
            source.data.transform(Matrix.Scale(args.scale, 4))
        source.data.update()
        bpy.context.view_layer.update()
        low, high = bounds(source)

        data = analyse(source, args.foliage, args.trunk, args.card_max_triangles)
        entry = {
            "name": name,
            "source_triangles": triangle_count(source),
            "source_cards": int(len(data["card_labels"])),
            "size_m": [round(float(high[i] - low[i]), 2) for i in range(3)],
            "levels": [],
        }
        source.hide_render = True

        levels = []
        for index, (cards, trunk, share, wood) in enumerate(zip(card_targets, trunk_targets, branch_shares, wood_targets)):
            level, stats = build_level(source, data, f"{name}_LOD{index}", cards, args.card_triangles, trunk, share,
                                       wood, args.max_scale)
            stats["file"] = f"{name}_LOD{index}.glb"
            export(level, os.path.join(args.output_dir, stats["file"]))
            entry["levels"].append(stats)
            levels.append(level)

        # The far level: a picture of the nearest level on two crossed cards.
        low0, high0 = bounds(levels[0])
        board, width, height = build_billboard(f"{name}_LOD{len(levels)}", low0, high0)
        picture = os.path.join(args.output_dir, f"{name}_billboard.png")
        pixels_high = 1024
        pixels_wide = max(64, int(round(pixels_high * width / height / 4.0)) * 4)
        render_picture([levels[0]], picture, pixels_wide, pixels_high, (0.0, 0.0, height * 0.5), max(width, height),
                       max(width, height) * 3.0)
        export(board, os.path.join(args.output_dir, f"{name}_LOD{len(levels)}.glb"))
        entry["levels"].append({"file": f"{name}_LOD{len(levels)}.glb", "triangles": 4, "billboard": True,
                                "picture": os.path.basename(picture), "size_m": [round(width, 2), round(height, 2)]})

        # Preview: the levels side by side, to check by eye that the crown survived.
        spacing = width * 1.25
        for index, level in enumerate(levels):
            level.location.x = index * spacing
        span = spacing * len(levels)
        render_picture(levels, os.path.join(args.output_dir, f"{name}_preview.png"), 1600,
                       max(64, int(1600 * height * 1.05 / span)), ((span - spacing) * 0.5, 0.0, height * 0.5),
                       max(span, height * 1.05), max(span, height) * 3.0)
        for level in levels:
            level.hide_render = True
        board.hide_render = True
        report["variants"].append(entry)
        print("VARIANT " + json.dumps(entry))

    with open(os.path.join(args.output_dir, "report.json"), "w") as handle:
        json.dump(report, handle, indent=2)
    print("DONE " + os.path.join(args.output_dir, "report.json"))


main()
