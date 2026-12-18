"""Create stable direct and cached derivatives of the specialized Arden graph.

Run in the UE editor after specialize_ground.py. The master and specialized
base stay intact. Use -ArdenGround -ArdenNoisePage to request the matched pair
or -ArdenGround -ArdenNoiseDirect to evaluate the stable direct path alone.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import specialize_ground as sg

DIRECT = sg.ARDEN + "_Direct24"
PAGED = sg.ARDEN + "_Page24"
PARAM = "GroundNoise24"
TAG = "// Arden ground lattice v24 "
PAGE = "TGroundNoise"
# Insert the field order and helper functions from the checked shader here.
FIELDS = (
    (2400, 0), (34000, 18), (6200, 13), (1500, 7),
    (1400, 3), (2600, 41), (27000, 286), (5140, 288),
    (7200, 134), (9500, 140), (1400, 144), (3148, 266),
    (3500, 0), (6000, 0), (1800, 203), (1100, 21),
    (6000, 22), (1800, 113), (3800, 110), (1100, 111),
    (26000, 50), (6200, 52),
)
ALLOWED = (0, len(FIELDS))
STABLE = """    // CPU scalarHash uses the same explicitly rounded arithmetic. Contracting
    // one product in the dot can flip the final frac from 0.999 to 0.000.
    float4 StablePlane(float4 x, float4 y, float z, float4 first, float4 zx)
    {
        precise float4 pair = first + y * (z + 33.33);
        precise float4 bias = pair + z * zx;
        precise float4 sum = (x + bias) + (y + bias);
        precise float4 q = sum * (z + bias);
        return frac(q);
    }
    float DirectAt(float3 tiled, float size, float salt)
    {
        float n = max(floor(TILE_CM / size + .5), 1.);
        float3 x = tiled * (n / TILE_CM);
        float3 i = floor(x);
        i -= n * floor((i + .5) / n);
        float3 j = i + 1.;
        j -= n * floor((j + .5) / n);
        precise float3 u = frac((i + salt) * .1031);
        precise float3 v = frac((j + salt) * .1031);
        precise float4 px = float2(u.x, v.x).xyxy;
        precise float4 py = float2(u.y, v.y).xxyy;
        precise float4 first = px * (py + 33.33);
        precise float4 zx = px + 33.33;
        float3 f = frac(x);
        f = f*f*(3. - 2.*f);
        float4 a = StablePlane(px, py, u.z, first, zx);
        float4 b = StablePlane(px, py, v.z, first, zx);
        float2 low = lerp(a.xz, a.yw, f.x);
        float2 high = lerp(b.xz, b.yw, f.x);
        return lerp(lerp(low.x, low.y, f.y), lerp(high.x, high.y, f.y), f.z);
    }
"""
CACHED = """    // The page is 64 texels wide, RGBA32F, non-sRGB, one mip, without filtering.
    // Its two loads yield the same eight hash values as the direct evaluator.
    float PageAt(Texture2D page, uint slot, float3 tiled, float size)
    {
        float n = max(floor(TILE_CM / size + .5), 1.);
        float3 x = tiled * (n / TILE_CM);
        uint4 h = uint4(page.Load(int3(slot, 0, 0)));
        float3 relative = floor(x) - float3(h.xyz & 4095u);
        // Each fractional coordinate is evaluated at full precision. Wrapping
        // after subtracting the origin also handles a warped trail crossing 0.
        // All inputs here are integer valued. A half-step protects exact
        // multiples of n from a compiler reciprocal rounded toward zero.
        uint3 cell = uint3(relative - n * floor((relative + .5) / n));
        uint2 stride = h.xy >> 12u;
        // Clamp extrapolated helper lanes at silhouettes to this field.
        // Every point inside the rendered mesh is already in the window.
        uint p = min(h.w + cell.x + cell.y * stride.x + cell.z * stride.y, h.z >> 12u);
        uint q = p + stride.y;
        float4 a = page.Load(int3(p & 63u, p >> 6u, 0));
        float4 b = page.Load(int3(q & 63u, q >> 6u, 0));
        float3 f = frac(x);
        f = f*f*(3. - 2.*f);
        float2 low = lerp(a.xz, a.yw, f.x);
        float2 high = lerp(b.xz, b.yw, f.x);
        return lerp(lerp(low.x, low.y, f.y), lerp(high.x, high.y, f.y), f.z);
    }
"""
_CALL = re.compile(r"(?<!\w)(?P<obj>Tone\.)?At\(\s*(?P<pos>P\s*\+\s*float3\([^()]+\)|P|tiled)\s*,\s*"
                   r"(?P<size>\d+(?:\.0*)?)\s*,\s*(?P<salt>\d+(?:\.0*)?)\s*\)")

PREVIEW = """// The material preview uses the same 4x4 placeholder as TDetail.
// Never fetch an unbound or undersized lattice as a noise page.
uint pageWidth24, pageHeight24;
TGroundNoise.GetDimensions(pageWidth24, pageHeight24);
[branch] if (pageWidth24 != 64u || pageHeight24 < 2u)
{
    Normal = normalize(Up.rgb);
    Rough = .75;
    AO = 1.;
    Emissive = float3(0., 0., 0.);
    SpecularLevel = .5;
    return float3(.12, .14, .10);
}
"""


def transform(code, count, require_all=True, *, limit=len(FIELDS)):
    """Rewrite only the chosen scalar lattice calls. Leave normal and derivative math untouched."""
    if count not in ALLOWED or count > limit or limit not in ALLOWED[1:]:
        raise ValueError("Unknown lattice page layout")
    if code.count("    float Drift(float3 tiled)") != 1 or "float DirectAt(" in code:
        raise ValueError("Unexpected or already rewritten ground shader")
    specialized = "float3 Field(float3 tiled, float dVal)" in code
    helper = STABLE if count < limit else ""
    if count:
        helper += CACHED
    if "TILE_CM" not in code:
        if code.count("float3 x = tiled * (cells / 307200.0);") < 1:
            raise ValueError("Recheck the CPU period")
        helper = helper.replace("TILE_CM", "307200.0")
    changed = Counter()

    def replace(m):
        key = (int(float(m["size"])), int(float(m["salt"])))
        if key not in FIELDS:
            return m[0]
        slot = FIELDS.index(key)
        if slot >= limit:
            return m[0]
        obj = m["obj"] or ""
        pos = m["pos"]
        cleaned = re.sub(r"\s", "", pos)
        if key == (9500, 140):
            if cleaned != "P+float3(trailW,-trailW*0.7,trailW*0.5)":
                raise ValueError("Trail warp extent changed")
        elif cleaned not in ("P", "tiled"):
            raise ValueError(f"Unsupported position for slot {slot}")
        changed[slot] += 1
        if slot < count:
            return f"{obj}PageAt({PAGE},{slot}u,{pos},{key[0]}.)"
        return f"{obj}DirectAt({pos},{key[0]}.,{key[1]}.)"

    code = _CALL.sub(replace, code)
    if require_all:
        missing = sorted(set(range(limit)) - set(changed))
        if missing:
            raise ValueError(f"Ground-code drift, missing slots {missing}")
        if not re.search(r"float\s+trailW\s*=[^;]+\*\s*3200\.0\s*;", code):
            raise ValueError("Recheck the CPU bound for trailW")
    code = code.replace("    float Drift(float3 tiled)", helper + "    float Drift(float3 tiled)")
    if count:
        if specialized:
            code = PREVIEW + code
        for function in ("Drift", "Field" if specialized else "Grass"):
            if re.search(rf"Tone\.{function}\((?!\s*P\s*[,)])", code):
                raise ValueError(f"{function} must use the unwarped coordinate")
            code = code.replace(f" {function}(float3 tiled", f" {function}(Texture2D {PAGE}, float3 tiled")
            code = code.replace(f"Tone.{function}(", f"Tone.{function}({PAGE},")
    return code, changed


def compile_pair(source):
    if not source.startswith(sg.TAG) or "float3 Field(float3 tiled, float dVal)" not in source:
        raise ValueError("Rebuild the specialized living ground first")
    if PAGE in source or "float PageAt(" in source:
        raise ValueError("Expected an unmodified Arden base")
    if source.count("float3 P = Tone.TileF3(fmod(WP.rgb, 307200.0 * .01) * 100. + patchM * 100.);") != 1:
        raise ValueError("Texture origin path changed, revalidate worker bounds")
    if "p = frac(p * 0.1031);" not in source or "p += dot(p, p.yzx + 33.33);" not in source:
        raise ValueError("Noise hash changed, revalidate the CPU builder")
    result = {}
    digest = sha256(source.encode()).hexdigest()
    for path, count in ((DIRECT, 0), (PAGED, len(FIELDS))):
        text, changed = transform(source, count)
        # Both grass representations sample the 51.4 m swale at the same position.
        if sum(changed.values()) != 24 or changed[0] != 2 or changed[FIELDS.index((5140, 288))] != 2:
            raise ValueError("Unexpected number of terrain noise consumers")
        if text.count("Texture2DSample") != source.count("Texture2DSample"):
            raise ValueError("Unexpected change in texture sample sites")
        if bool(count) != (PAGE in text) or "TILE_CM" in text:
            raise ValueError("Invalid terrain lattice inputs or period")
        result[path] = TAG + path.rsplit("_", 1)[1] + " from " + digest + "\n" + text
    return result


def validate(ue, path, shader, links, old, pins, paired, fresh=False):
    if shader.get_path_name().split(".", 1)[0] != path:
        raise RuntimeError("Unexpected material owner at "+path)
    if not fresh and not old.startswith(TAG + path.rsplit("_", 1)[1] + " from "):
        raise RuntimeError("Refusing to modify an unknown material at "+path)
    has_page = path == PAGED and not fresh
    order = list(pins) + ([PAGE] if has_page else [])
    upgrade = sg.needs_grid(order, links)
    if any(sg.signature(ue, pins[k]) != sg.signature(ue, links[k]) for k in pins if k in links):
        raise RuntimeError("Ground bindings changed, preserve and move existing derivatives first")
    if has_page:
        node = links[PAGE]
        if (not isinstance(node, ue.MaterialExpressionTextureObjectParameter)
                or str(node.get_editor_property("parameter_name")) != PARAM
                or node.get_editor_property("sampler_type") != pins["TDetail"].get_editor_property("sampler_type")
                or node.get_editor_property("texture") != pins["TDetail"].get_editor_property("texture")):
            raise RuntimeError("Unexpected page parameter at "+path)
    return old == paired and not upgrade


def install(ue):
    assets, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
    _, _, master = sg.graph(ue, sg.UNIVERSAL)
    _, pins, source = sg.graph(ue, sg.ARDEN)
    if sg.specialize(master) != source:
        raise RuntimeError("Rebuild specialize_ground.py before generating the noise page derivatives")
    targets = compile_pair(source)
    existing, changed = set(), []
    for path, wanted in targets.items():
        if assets.does_asset_exist(path):
            existing.add(path)
            if not validate(ue, path, *sg.graph(ue, path), pins, wanted):
                changed.append(path)
    if changed:
        from pbr_snapshot import editor_snapshot
        editor_snapshot(ue, changed, "arden_noise24")
    for path, wanted in targets.items():
        if path in existing and path not in changed:
            ue.log("[ArdenNoisePage] Current "+path)
            continue
        fresh = path not in existing
        if fresh and not assets.duplicate_asset(sg.ARDEN, path):
            raise RuntimeError("Cannot duplicate "+sg.ARDEN)
        mat = assets.load_asset(path)
        shader, links, old = sg.graph(ue, path)
        if fresh and old != source:
            raise RuntimeError("Arden duplicate differs from source")
        validate(ue, path, shader, links, old, pins, wanted, fresh)
        if not fresh:
            sg.add_grid(ue, path, shader, pins, list(pins) + ([PAGE] if path == PAGED else []))
        if fresh and path == PAGED:
            slot = ue.CustomInput()
            slot.set_editor_property("input_name", PAGE)
            shader.set_editor_property("inputs", list(shader.get_editor_property("inputs"))+[slot])
            binding = edit.create_material_expression(mat, ue.MaterialExpressionTextureObjectParameter, -900, 7520)
            binding.set_editor_property("parameter_name", PARAM)
            for key in ("texture", "sampler_type"):
                binding.set_editor_property(key, pins["TDetail"].get_editor_property(key))
            if not edit.connect_material_expressions(binding, "", shader, PAGE):
                raise RuntimeError("Cannot connect "+PARAM)
        shader.set_editor_property("code", wanted)
        if not validate(ue, path, *sg.graph(ue, path), pins, wanted):
            raise RuntimeError("Material update did not preserve the full lattice shader at "+path)
        edit.recompile_material(mat)
        if not assets.save_asset(path, only_if_is_dirty=False):
            raise RuntimeError("Cannot save "+path)
        ue.log(f"[ArdenNoisePage] Saved {path}, {len(wanted)} chars, {len(FIELDS) if path == PAGED else 0} fields")


if __name__ == "__main__":
    import unreal
    install(unreal)
