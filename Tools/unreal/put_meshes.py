"""Lays mesh results that were built on another machine into this editor's own store, so that the cook finds them ready. One heavy tree or rock takes a single
core up to forty minutes. The folder (SG_MESH_RESULTS, one file a result, named by its key) is written there by zen_take.sh."""
import glob, os, urllib.request
import unreal

FOLDER = os.environ.get("SG_MESH_RESULTS", "/opt/dlami/nvme/mesh_results")
files = sorted(f for f in glob.glob(FOLDER + "/*") if os.path.isfile(f))
if not files:
    raise RuntimeError("no mesh results in " + FOLDER)
sent, failed, much = 0, [], 0
for f in files:
    data = open(f, "rb").read()
    ask = urllib.request.Request("http://[::1]:8558/z$/ue.ddc/staticmesh/" + os.path.basename(f), data=data, method="PUT",
                                 headers={"Content-Type": "application/x-ue-cbpkg"})
    try:
        with urllib.request.urlopen(ask, timeout=120) as got:
            sent += 200 <= got.status < 300
            much += len(data)
    except Exception as problem:  # (a result that does not arrive is built again: slow, not wrong)
        failed.append(f"{os.path.basename(f)}: {problem}")
unreal.log(f"[meshes] {sent} of {len(files)} results laid in, {much / 1e6:.0f} MB")
for line in failed[:5]:
    unreal.log_warning("[meshes] " + line)
if not sent:
    raise RuntimeError("none of the mesh results was taken")
