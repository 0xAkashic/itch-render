# =====================================================================================
#  STAGE 03  -  itch interiors: skin (forearm tissue + nerve), brain (+brainstem serotonin),
#  cord (spinal cord in canal + dorsal-horn itch neurons). Real tissue context, no void/diagram.
#  Run:  blender -b --python 03_anatomy.py   (reads build/02_set.blend)  Out: build/03_anatomy.blend
# =====================================================================================
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import bpy, bmesh
from mathutils import Vector, Quaternion, noise

O = {k: Vector(v) for k, v in C.INT_ORIGIN.items()}
V = Vector

# ------------------------------------------------------------------ small material kit
def vnode(nt, name, val, loc=(0, 0)):
    n = nt.nodes.new("ShaderNodeValue"); n.name = name; n.label = name; n.outputs[0].default_value = val; n.location = loc; return n
def math_(nt, op, a=None, b=None, c=None):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n
def mix_shader(nt, fac, s1, s2):
    n = nt.nodes.new("ShaderNodeMixShader")
    if isinstance(fac, (int, float)): n.inputs[0].default_value = fac
    else: nt.links.new(fac, n.inputs[0])
    nt.links.new(s1, n.inputs[1]); nt.links.new(s2, n.inputs[2]); return n
def to_output(nt, shader_socket):
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None) or nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(shader_socket, out.inputs["Surface"])

def fibre_bump(m, scale=30, stretch=0.10, strength=0.35):
    """muscle-fibre striations: noise stretched along Z, used as bump"""
    nt = m.node_tree; b = C.bsdf_of(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, stretch)
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = scale; ns.inputs["Detail"].default_value = 6
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"]); return ns

DRY_PARTS = ("Hair", "Backdrop", "Cavity", "Canal", "Bone", "Septa")   # ROUND5: only these stay matte
def tissue(name, rgb, rough=0.24, sss=0.55, coat=0.85, bump=(40, 0.10, 0.3), **kw):
    # ROUND5 (Akash: "kather toiri" = looks made of wood): living tissue is WET - glossy
    # specular sheen, strong subsurface, clearcoat wet layer. Dry call-site values are
    # clamped wet here so no interior material can drift back to matte carved wood.
    if not any(d in name for d in DRY_PARTS):
        rough = min(max(rough, 0.34), 0.42); sss = max(sss, 0.45); coat = max(coat, 0.45)   # ROUND5b: 5a overshot to glossy plastic
    m = C.new_mat(name, rgb, rough, sss=sss, coat=coat, coat_rough=0.20, spec=0.50, **kw)   # ROUND5b soft wet sheen, not plastic
    C.setp(C.bsdf_of(m), sss_rad=(rgb[0] * 1.6, rgb[1] * 0.30, rgb[2] * 0.22), sss_scale=0.035)
    if bump: fibre_bump(m, *bump)
    return m
def translucent(name, rgb, opacity, rough=0.25, ring_value=None):
    """thin vessel/organ wall: Mix(Transparent, Principled). ring_value -> node 'Tension' makes smooth-muscle ring bands show"""
    m = C.new_mat(name, rgb, rough, coat=0.5, coat_rough=0.08, sss=0.2); nt = m.node_tree; b = C.bsdf_of(m)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); op = vnode(nt, "Opacity", opacity)
    mx = mix_shader(nt, op.outputs[0], tr.outputs[0], b.outputs[0]); to_output(nt, mx.outputs[0])
    if ring_value is not None:
        t = vnode(nt, "Tension", 0.0); tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ")
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Z"; wv.inputs["Scale"].default_value = 160
        wv.inputs["Distortion"].default_value = 1.2; sm = math_(nt, "MULTIPLY", wv.outputs["Fac"], t.outputs[0])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(sm.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
def blood(name, rgb=(0.42, 0.02, 0.03), level=False, plasma=(0.55, 0.22, 0.10)):
    """blood in a lumen: red-cell speckle streaming along Z. Animated value nodes (stage 04):  Density (cells), Offset (flow position),
    LevelZ (blood column top, only when level=True: transparent above it so the empty vein shows)"""
    m = C.new_mat(name, rgb, 0.3, coat=0.5, sss=0.4); nt = m.node_tree; b = C.bsdf_of(m)
    dens = vnode(nt, "Density", 1.0); off = vnode(nt, "Offset", 0.0)
    tc = nt.nodes.new("ShaderNodeTexCoord"); cb = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(off.outputs[0], cb.inputs["Z"])
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 0.16)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(cb.outputs[0], mp.inputs["Location"])
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 420; ns.inputs["Detail"].default_value = 2; nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    thr = math_(nt, "MULTIPLY_ADD", dens.outputs[0], -0.30, 0.78); thr2 = math_(nt, "ADD", thr.outputs[0], 0.10)
    mr = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(thr.outputs[0], mr.inputs["From Min"]); nt.links.new(thr2.outputs[0], mr.inputs["From Max"])
    mix = C.mix_into_base(nt, b, rgb, fac_socket=mr.outputs["Result"]); mix.inputs[6].default_value = (*plasma, 1.0)   # plasma where no cells
    C.setp(b, emit=rgb, emit_str=0.25)
    if level:
        lv = vnode(nt, "LevelZ", 9.0); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0])
        mr2 = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(sp.outputs["Z"], mr2.inputs["Value"]); nt.links.new(lv.outputs[0], mr2.inputs["From Min"])
        add = math_(nt, "ADD", lv.outputs[0], 0.03); nt.links.new(add.outputs[0], mr2.inputs["From Max"])
        mr2.inputs["To Min"].default_value = 1.0; mr2.inputs["To Max"].default_value = 0.0
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = mix_shader(nt, mr2.outputs["Result"], tr.outputs[0], b.outputs[0]); to_output(nt, mx.outputs[0])
    return m
def nerve_mats():
    fibre = C.new_mat("NERVE_Fibre", (0.92, 0.84, 0.64), 0.36, sss=0.5, coat=0.45, coat_rough=0.20, spec=0.50)   # ROUND5 wet gloss
    bead = C.new_mat("NERVE_Bead", (0.62, 0.24, 0.02), 0.30, coat=0.2); C.setp(C.bsdf_of(bead), emit=(1.0, 0.40, 0.05), emit_str=1.25)   # ROUND4: glowing amber particles (medical-3D serotonin), NOT pale cream balls
    return fibre, bead

def spindle(n, r_max, r_end=0.004, p=0.6): return [max(r_end, r_max * math.sin(math.pi * i / (n - 1)) ** p) for i in range(n)]
def light(coll, name, loc, tgt, energy, color, size=0.15, kind="AREA"):
    l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = color
    if kind == "AREA": l.size = size
    else: l.shadow_soft_size = size
    ob = bpy.data.objects.new(name, l); ob.location = Vector(loc); ob.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); C.link(ob, coll); return ob
def import_asset(path):
    ext = os.path.splitext(path)[1].lower(); before = set(bpy.data.objects)
    if not os.path.exists(path): C.die(f"asset not found: {path}")
    if ext in (".glb", ".gltf"): bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj": bpy.ops.wm.obj_import(filepath=path)
    elif ext == ".fbx": bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".blend":
        with bpy.data.libraries.load(path) as (src, dst): dst.objects = list(src.objects)
        for o in dst.objects:
            if o is not None: bpy.context.scene.collection.objects.link(o)
    else: C.die(f"unsupported asset type {ext}")
    new = [o for o in bpy.data.objects if o not in before]
    if not any(o.type == "MESH" for o in new): C.die(f"no mesh found in asset {path}")
    return new
def fit_asset(objs, target_size, origin, keep_mat, mat):
    """join-free: parent to an empty, scale so the largest dimension = target_size, centre at origin"""
    meshes = [o for o in objs if o.type == "MESH"]; C.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    k = target_size / max((hi - lo)); root = bpy.data.objects.new("ASSET_root", None); C.link(root); root.location = origin - (lo + hi) / 2 * k; root.scale = (k, k, k)
    for o in objs:
        if o.parent is None: o.parent = root
        if o.type == "MESH" and not keep_mat: C.assign(o, mat)
    return root


# =====================================================================================  FIX ROUND 2 helpers
def mottle(m, dark, light, scale=18.0, detail=5.0, bump_strength=0.26):   # ROUND5: bump 0.55->0.26, carved-wood grain was too strong
    """organic colour variation + bump from one noise field (kills flat candy slabs)"""
    nt = m.node_tree; b = C.bsdf_of(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = scale; ns.inputs["Detail"].default_value = detail
    ns.inputs["Roughness"].default_value = 0.75
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    if not any(d in m.name for d in ("Fat", "Fibre", "Bone", "Vein", "Hair", "Backdrop", "Cavity", "Canal")):
        # ROUND5: dry brown -> living pink-red (boost red, cut green/blue = saturation up)
        dark = (min(dark[0] * 1.22, 0.85), dark[1] * 0.78, dark[2] * 0.80)
        light = (min(light[0] * 1.20, 0.88), light[1] * 0.80, light[2] * 0.82)
    ramp.color_ramp.elements[0].position = 0.25; ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].position = 0.78; ramp.color_ramp.elements[1].color = (*light, 1)
    nt.links.new(ns.outputs["Fac"], ramp.inputs["Fac"])
    # disconnect any existing base-colour link, then drive base from ramp
    for lk in list(b.inputs["Base Color"].links): nt.links.remove(lk)
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump_strength; bp.inputs["Distance"].default_value = 0.004   # ROUND5
    nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
    for lk in list(b.inputs["Normal"].links): nt.links.remove(lk)
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def rough_sphere(name, r, loc, mat, coll, scale=(1, 1, 1), seed=1, amp=0.16, seg=20, rings=14, rot=(0, 0, 0)):
    """noise-deformed sphere: irregular tissue lump, never a uniform egg"""
    rnd = random.Random(seed)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    off = V((rnd.uniform(0, 9), rnd.uniform(0, 9), rnd.uniform(0, 9)))
    for v in bm.verts:
        p = v.co.copy(); d = p.normalized() if p.length > 1e-6 else V((0, 0, 1))
        v.co = p + d * r * amp * noise.noise(p / max(r, 1e-4) * 1.6 + off)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); ob.location = loc; ob.scale = scale; ob.rotation_euler = rot
    C.link(ob, coll); return ob

def slab(name, w, y_front, y_back, z0, z1, mat, coll, origin, seed=3, amp=0.006, nx=30, nz=12, wave_top=0.0):
    """tissue layer as a cut-face slab facing -Y: displaced front grid, extruded back.
    The cut face is what the camera sees: layered, irregular, never a flat box face."""
    rnd = random.Random(seed); off = V((rnd.uniform(0, 9), rnd.uniform(0, 9), 0))
    verts, faces = [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            x = -w / 2 + w * i / nx; z = z0 + (z1 - z0) * j / nz
            if wave_top and j == nz: z += wave_top * math.sin(x * 55 + seed) + wave_top * 0.6 * noise.noise(V((x * 30, seed, 0)))
            y = y_front + amp * noise.noise(V((x * 26, z * 26, seed)) + off)
            verts.append((x, y, z))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i; faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    base = len(verts)
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, y, z = verts[j * (nx + 1) + i]; verts.append((x, y_back, z))
    for j in range(nz):
        for i in range(nx):
            a = base + j * (nx + 1) + i; faces.append((a, a + nx + 1, a + nx + 2, a + 1))
    for i in range(nx):  # top + bottom rims
        a = nz * (nx + 1) + i; faces.append((a, base + a, base + a + 1, a + 1))
        faces.append((i, i + 1, base + i + 1, base + i))
    for j in range(nz):  # side rims
        a = j * (nx + 1); faces.append((a, base + a, base + a + nx + 1, a + nx + 1))
        a = j * (nx + 1) + nx; faces.append((a, a + nx + 1, base + a + nx + 1, base + a))
    return C.mesh_obj(name, verts, faces, origin, mat, coll)

def branch_tube(name, start, direction, length, r0, mat, coll, origin, rnd, depth=0,
                have_jit=0.35, taper=0.72, child_r=0.55, max_depth=2, rmin=0.00035):
    """organic branching dendrite: curved, tapered, bifurcating - not spider legs"""
    d = direction.normalized(); pts = [V(start)]; p = V(start)
    steps = 4
    for i in range(steps):
        d = (d + V((rnd.uniform(-have_jit, have_jit), rnd.uniform(-have_jit/2, have_jit/2), rnd.uniform(-have_jit, have_jit)))).normalized()
        p = p + d * (length / steps); pts.append(p.copy())
    C.tube_obj(name, C.resample(pts, 3), [max(rmin, r0 * (1 - taper * i / (len(C.resample(pts, 3)) - 1)))
                                         for i in range(len(C.resample(pts, 3)))], mat, 7, True, coll, None, origin)
    if depth < max_depth:
        for k in range(2):
            nd = (d + V((rnd.uniform(-0.9, 0.9), rnd.uniform(-0.3, 0.3), rnd.uniform(-0.9, 0.9)))).normalized()
            branch_tube(f"{name}_{k}", p, nd, length * rnd.uniform(0.45, 0.65), r0 * child_r, mat, coll, origin, rnd, depth + 1,
                        have_jit, taper, child_r, max_depth, rmin)

# =====================================================================================  SKIN (forearm cross-section, cut face to camera)
def build_skin():
    o = O["skin"]; coll = C.collection("INT_skin"); rnd = random.Random(5)
    epi = mottle(tissue("SKIN_Epidermis", (0.34, 0.20, 0.14), 0.62, sss=0.18, coat=0.0, bump=None),
                 (0.20, 0.11, 0.08), (0.44, 0.28, 0.19), scale=26)
    derm = mottle(tissue("SKIN_Dermis", (0.30, 0.13, 0.10), 0.58, sss=0.2, coat=0.0, bump=None),
                  (0.17, 0.07, 0.06), (0.42, 0.20, 0.15), scale=20)
    fatm = mottle(tissue("SKIN_FatMatrix", (0.26, 0.16, 0.09), 0.6, sss=0.15, coat=0.0, bump=None),
                  (0.14, 0.08, 0.05), (0.36, 0.24, 0.13), scale=16)
    fat1 = mottle(tissue("SKIN_Fat", (0.46, 0.34, 0.16), 0.5, sss=0.22, coat=0.0, bump=None),
                  (0.32, 0.22, 0.10), (0.58, 0.45, 0.24), scale=30)
    fat2 = mottle(tissue("SKIN_Fat2", (0.40, 0.29, 0.14), 0.55, sss=0.2, coat=0.0, bump=None),
                  (0.27, 0.18, 0.09), (0.52, 0.40, 0.21), scale=34)
    mus = mottle(tissue("SKIN_Muscle", (0.20, 0.05, 0.045), 0.55, sss=0.18, coat=0.0, bump=None),
                 (0.10, 0.025, 0.025), (0.32, 0.09, 0.07), scale=14)
    sept = tissue("SKIN_Septa", (0.38, 0.26, 0.18), 0.65, sss=0.1, coat=0.0, bump=None)
    dark = mottle(tissue("SKIN_Backdrop", (0.05, 0.03, 0.025), 0.8, sss=0.03, coat=0.0, bump=None),
                  (0.02, 0.012, 0.01), (0.09, 0.05, 0.04), scale=8)
    # surrounding dark tissue fills the frame behind/around the block (no void)
    slab("SKIN_Backdrop", 0.85, 0.10, 0.20, -0.42, 0.42, dark, coll, o, seed=31, amp=0.02)
    W, YF, YB = 0.36, -0.020, 0.10
    slab("SKIN_MuscleBlock", W, YF, YB, -0.175, -0.055, mus, coll, o, seed=11, amp=0.007)
    # muscle fibre striations on the cut face: thin darker cords running across
    for i in range(9):
        z = -0.165 + i * 0.0135
        P = C.resample([V((-0.18, YF - 0.004, z)), V((-0.06, YF - 0.007, z + 0.004)),
                        V((0.07, YF - 0.005, z - 0.003)), V((0.18, YF - 0.004, z + 0.002))], 5)
        C.tube_obj(f"SKIN_MuscleFibre_{i}", P, [0.0032] * len(P), sept if i % 3 == 0 else mus, 8, True, coll, None, o)
    slab("SKIN_FatBlock", W, YF + 0.004, YB, -0.058, 0.052, fatm, coll, o, seed=12, amp=0.008)
    for i in range(110):  # irregular fat lobules embedded in the matrix, varied size/rot/tone
        r = rnd.uniform(0.007, 0.019)
        rough_sphere(f"SKIN_Fat_{i}", r,
                     o + V((rnd.uniform(-0.175, 0.175), YF - rnd.uniform(-0.004, 0.010), rnd.uniform(-0.052, 0.046))),
                     fat1 if i % 2 else fat2, coll,
                     scale=(rnd.uniform(0.8, 1.5), rnd.uniform(0.45, 0.7), rnd.uniform(0.7, 1.25)),
                     seed=100 + i, amp=0.22, seg=16, rings=11,
                     rot=(rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3)))
    for i in range(7):  # connective septa strands through the fat
        x = -0.15 + i * 0.05 + rnd.uniform(-0.01, 0.01)
        P = C.resample([V((x, YF - 0.006, -0.055)), V((x + rnd.uniform(-0.02, 0.02), YF - 0.008, 0.0)),
                        V((x + rnd.uniform(-0.015, 0.015), YF - 0.006, 0.05))], 5)
        C.tube_obj(f"SKIN_Septa_{i}", P, [0.0022] * len(P), sept, 7, True, coll, None, o)
    slab("SKIN_DermisBlock", W, YF, YB, 0.050, 0.138, derm, coll, o, seed=13, amp=0.006)
    slab("SKIN_EpidermisBlock", W, YF + 0.002, YB, 0.136, 0.172, epi, coll, o, seed=14, amp=0.004, wave_top=0.0022)
    # scratch-reddened surface + grooves on top, above the nerve ending
    red = mottle(tissue("SKIN_Reddened", (0.36, 0.08, 0.06), 0.5, sss=0.22, coat=0.0, bump=None),
                 (0.22, 0.04, 0.035), (0.48, 0.13, 0.09), scale=24)
    rough_sphere("SKIN_RedPatch", 0.055, o + V((0.045, 0.01, 0.170)), red, coll,
                 scale=(1.25, 1.0, 0.20), seed=77, amp=0.18, seg=24, rings=14)
    for i in range(3):
        P = C.resample([V((-0.01 + i * 0.03, -0.035, 0.176)), V((0.03 + i * 0.03, 0.01, 0.179)),
                        V((0.07 + i * 0.03, 0.05, 0.176))], 5)
        C.tube_obj(f"SKIN_ScratchGroove_{i}", P, [0.0026] * len(P), red, 8, True, coll, None, o)
    # hair follicles + shafts, sweat-gland coil (dermis detail)
    hairm = tissue("SKIN_Hair", (0.05, 0.035, 0.03), 0.6, sss=0.0, coat=0.0, bump=None)
    for i in range(8):
        x = rnd.uniform(-0.16, 0.16)
        P = C.resample([V((x, YF - 0.003, 0.075)), V((x + 0.008, YF - 0.004, 0.13)),
                        V((x + 0.016, YF - 0.002, 0.175)), V((x + 0.030, YF + 0.004, 0.215))], 5)
        C.tube_obj(f"SKIN_Hair_{i}", P, [0.0016 - 0.0009 * j / (len(P) - 1) for j in range(len(P))], hairm, 6, True, coll, None, o)
    coil = []
    for j in range(40):
        a = j / 39 * math.pi * 7
        coil.append(V((-0.115 + 0.011 * math.cos(a), YF - 0.006, 0.082 + 0.011 * math.sin(a))))
    C.tube_obj("SKIN_SweatGland", coil, [0.0028] * len(coil),
               tissue("SKIN_Gland", (0.36, 0.20, 0.16), 0.5, sss=0.2, coat=0.0, bump=None), 8, True, coll, None, o)
    # THE nerve: thick cream fascicle crossing the cut face diagonally, half-embedded,
    # from the reddened surface (top) down through dermis/fat into muscle. Beads ride it.
    fibre, bead = nerve_mats()
    mottle(fibre, (0.48, 0.38, 0.22), (0.80, 0.68, 0.44), scale=40, bump_strength=0.22)   # ROUND5: wet cream fibre, less grain
    np_ = C.resample([V((0.055, YF - 0.010, 0.168)), V((0.040, YF - 0.013, 0.105)), V((0.018, YF - 0.012, 0.045)),
                      V((-0.005, YF - 0.013, -0.020)), V((-0.028, YF - 0.011, -0.085)),
                      V((-0.045, YF - 0.008, -0.150))], 7)
    C.tube_obj("SKIN_Nerve", np_, [0.0075 + 0.0035 * j / (len(np_) - 1) for j in range(len(np_))], fibre, 16, True, coll, None, o)
    for i, (sx, sz, dx, dz) in enumerate(((0.045, 0.12, 0.05, 0.045), (0.030, 0.08, -0.055, 0.04),
                                          (0.008, 0.02, 0.06, 0.03), (-0.018, -0.05, -0.05, 0.035))):
        P = C.resample([V((sx, YF - 0.010, sz)), V((sx + dx * 0.55, YF - 0.008, sz + dz * 0.6)),
                        V((sx + dx, YF - 0.005, sz + dz))], 5)
        C.tube_obj(f"SKIN_NerveTwig_{i}", P, [0.0032 - 0.0020 * j / (len(P) - 1) for j in range(len(P))], fibre, 8, True, coll, None, o)
    C.make_beads("SKIN_Bead", 42, 0.0027, bead, coll)   # ROUND4: 10 big -> 42 small
    # vessels on the cut face, wavy, with branches
    art = mottle(tissue("SKIN_Artery", (0.38, 0.07, 0.06), 0.48, sss=0.18, coat=0.0, bump=None),
                 (0.22, 0.035, 0.03), (0.50, 0.12, 0.09), scale=28)
    vein = mottle(tissue("SKIN_Vein", (0.13, 0.12, 0.28), 0.48, sss=0.18, coat=0.0, bump=None),
                  (0.07, 0.06, 0.17), (0.20, 0.18, 0.38), scale=28)
    for nm, mat, x0, r in (("SKIN_ArteryTube", art, 0.115, 0.0085), ("SKIN_VeinTube", vein, 0.145, 0.010)):
        P = C.resample([V((x0, YF - 0.007, 0.135)), V((x0 + 0.012, YF - 0.009, 0.06)),
                        V((x0 - 0.008, YF - 0.008, -0.02)), V((x0 + 0.006, YF - 0.007, -0.10)),
                        V((x0 - 0.004, YF - 0.006, -0.165))], 6)
        C.tube_obj(nm, P, [r] * len(P), mat, 14, True, coll, None, o)
        for i in range(3):
            z = 0.09 - i * 0.07
            Q = C.resample([V((x0, YF - 0.007, z)), V((x0 - 0.035, YF - 0.006, z + 0.018)),
                            V((x0 - 0.065, YF - 0.004, z + 0.028))], 5)
            C.tube_obj(f"{nm}Branch_{i}", Q, [0.0035 - 0.0022 * j / (len(Q) - 1) for j in range(len(Q))], mat, 8, True, coll, None, o)
    light(coll, "SKIN_Key", o + V((-0.24, -0.34, 0.24)), o, 7, (1.0, 0.86, 0.72), 0.12)   # ROUND5b small key = wet specular
    light(coll, "SKIN_WetSpec", o + V((0.20, -0.30, 0.30)), o, 0.5, (1.0, 0.92, 0.85), 0.03, kind="POINT")   # ROUND5b softer kicker
    light(coll, "SKIN_Rim", o + V((0.28, 0.10, 0.20)), o, 3, (0.85, 0.58, 0.5), 0.2)
    light(coll, "SKIN_Fill", o + V((0.10, -0.36, -0.16)), o, 1.8, (1.0, 0.83, 0.76), 0.2)
    C.log("skin interior built (fix round 3)")

def build_brain():
    o = O["brain"]; coll = C.collection("INT_brain"); rnd = random.Random(21)
    tis = C.new_mat("BRAIN_Tissue", (0.40, 0.15, 0.13), 0.36, sss=0.55, coat=0.45, coat_rough=0.20, spec=0.50)   # ROUND5 wet
    mottle(tis, (0.20, 0.07, 0.065), (0.52, 0.22, 0.18), scale=22, bump_strength=0.3)   # ROUND5 pink-red
    cb = mottle(tissue("BRAIN_Cerebellum", (0.30, 0.15, 0.13), 0.52, sss=0.22, coat=0.0, bump=None),
                (0.17, 0.08, 0.07), (0.42, 0.22, 0.19), scale=30)
    stem = mottle(tissue("BRAIN_Stem", (0.40, 0.27, 0.22), 0.52, sss=0.22, coat=0.0, bump=None),
                  (0.24, 0.15, 0.12), (0.52, 0.37, 0.30), scale=26)
    wm = translucent("BRAIN_VesselWall", (0.45, 0.14, 0.12), 0.55)
    cen = V((0, 0.0, 0.095)); rx, ry, rz = 0.078, 0.092, 0.064
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1.0)
    warp = lambda p: V(noise.noise_vector(p * 1.7)) * 0.35
    for v in bm.verts:
        p = v.co.copy(); q = (p + warp(p)) * 6.4
        d = noise.voronoi(q)[0]; edge = d[1] - d[0]; sulcus = 1.0 - C.smooth(edge / 0.24)
        fiss = math.exp(-(p.x / 0.035) ** 2) * C.smooth((p.z + 0.1) / 0.5) * 0.17
        r = 1.0 - 0.075 * sulcus - fiss + 0.012 * noise.noise(p * 3.0)
        v.co = p * r
        if v.co.z < 0: v.co.z *= 0.55
        v.co = V((v.co.x * rx, v.co.y * ry, v.co.z * rz))
    me = bpy.data.meshes.new("BRAIN_Cerebrum"); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(tis)
    ob = bpy.data.objects.new("BRAIN_Cerebrum", me); ob.location = o + cen; C.link(ob, coll)
    # cerebellum: two hemispheres with fine folia, behind/below, visible beside the stem
    for sx in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
        for v in bm.verts:
            p = v.co.copy(); r = 1.0 - 0.055 * (0.5 + 0.5 * math.sin(p.z * 46 + 2.5 * noise.noise(p * 2)))
            v.co = V((p.x * 0.034 * r, p.y * 0.032 * r, p.z * 0.027 * r))
        me = bpy.data.meshes.new(f"BRAIN_Cerebellum_{sx}"); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(cb)
        ob = bpy.data.objects.new(f"BRAIN_Cerebellum_{sx}", me); ob.location = o + V((sx * 0.034, 0.062, 0.038)); C.link(ob, coll)
    # brainstem with real anatomy: midbrain -> pons bulge -> medulla -> spinal cord column
    # continuing down out of frame (serotonin descends INTO this column, beads stream beside it)
    sp_pts = [(0, 0.020, 0.075), (0, 0.026, 0.048), (0, 0.030, 0.022), (0, 0.034, -0.006),
              (0, 0.037, -0.045), (0, 0.040, -0.110), (0, 0.042, -0.190), (0, 0.044, -0.270)]
    sp_r = [0.017, 0.019, 0.0235, 0.019, 0.0155, 0.0145, 0.014, 0.0135]   # pons bulge at index 2
    P = C.resample([V(p) for p in sp_pts], 6)
    radii = []
    for j in range(len(P)):
        u = j / (len(P) - 1) * (len(sp_r) - 1); i = min(int(u), len(sp_r) - 2)
        radii.append(C.lerp(sp_r[i], sp_r[i + 1], u - i))
    C.tube_obj("BRAIN_Stem", P, radii, stem, 22, True, coll, None, o)
    rough_sphere("BRAIN_Pons", 0.0235, o + V((0, 0.018, 0.022)), stem, coll,
                 scale=(1.25, 0.85, 0.95), seed=55, amp=0.08, seg=24, rings=16)
    for sx in (-1, 1):  # medulla pyramids: two subtle columns on the front of the stem
        Q = C.resample([V((sx * 0.006, 0.016, 0.0)), V((sx * 0.006, 0.020, -0.05)),
                        V((sx * 0.005, 0.024, -0.12))], 5)
        C.tube_obj(f"BRAIN_Pyramid_{sx}", Q, [0.0048] * len(Q), stem, 10, True, coll, None, o)
    # pial arteries hugging the cortex
    def on_brain(dirv, lift=0.0035):
        d = dirv.normalized(); return cen + V((d.x * rx, d.y * ry, d.z * rz if d.z > 0 else d.z * rz * 0.55)) + d * lift
    for i in range(18):
        a0 = rnd.uniform(0, 2 * math.pi); a1 = a0 + rnd.uniform(-0.9, 0.9); n = 14; P = []
        for j in range(n):
            t = j / (n - 1); ang = C.lerp(a0, a1, t) + 0.12 * math.sin(t * 9 + i); el = C.lerp(-0.25, 1.15, t) + 0.05 * math.sin(t * 7)
            P.append(on_brain(V((math.cos(ang) * math.cos(el), math.sin(ang) * math.cos(el), math.sin(el)))))
        P = C.resample(P, 3); C.tube_obj(f"BRAIN_PialArtery_{i}", P, [0.0032 - 0.0020 * k / (len(P) - 1) for k in range(len(P))], wm, 8, True, coll, None, o)
    # dark cranial context close behind (no void, no empty frame)
    shell = mottle(tissue("BRAIN_Cavity", (0.045, 0.028, 0.026), 0.8, sss=0.03, coat=0.0, bump=None),
                   (0.02, 0.012, 0.011), (0.085, 0.05, 0.045), scale=7)
    rough_sphere("BRAIN_CavityShell", 0.34, o + V((0, 0.30, -0.02)), shell, coll,
                 scale=(1.05, 0.72, 1.25), seed=91, amp=0.10, seg=24, rings=16)
    for i in range(14):  # dark tissue masses flanking the descending column
        sx = -1 if i % 2 else 1
        rough_sphere(f"BRAIN_Flank_{i}", rnd.uniform(0.03, 0.055),
                     o + V((sx * rnd.uniform(0.07, 0.13), rnd.uniform(0.05, 0.12), rnd.uniform(-0.24, 0.05))),
                     shell, coll, scale=(1, 0.8, 1.3), seed=200 + i, amp=0.2, seg=16, rings=11)
    # serotonin: TWO bead streams released at the pons/medulla, descending beside the column
    fibre, bead = nerve_mats()
    mottle(fibre, (0.48, 0.38, 0.22), (0.80, 0.68, 0.44), scale=40, bump_strength=0.22)   # ROUND5: wet cream fibre, less grain
    for tag, xoff in (("", -0.020), ("2", 0.021)):
        sp = C.resample([V((xoff * 0.4, 0.012, 0.035)), V((xoff, 0.014, -0.02)),
                         V((xoff * 1.15, 0.016, -0.11)), V((xoff * 0.9, 0.018, -0.20)),
                         V((xoff * 1.05, 0.020, -0.285))], 6)
        C.tube_obj(f"BRAIN_SerotoninPath{tag}", sp, [0.0042] * len(sp), fibre, 12, True, coll, None, o)
        C.make_beads(f"BRAIN_Bead{tag}", 36, 0.0025, bead, coll)   # ROUND4: 10 big -> 36 small per stream
    light(coll, "BRAIN_Key", o + V((-0.24, -0.32, 0.22)), o + V((0, 0.0, 0.06)), 7.5, (1.0, 0.86, 0.72), 0.12)   # ROUND5b
    light(coll, "BRAIN_WetSpec", o + V((0.20, -0.28, 0.28)), o + V((0, 0.0, 0.02)), 0.5, (1.0, 0.92, 0.85), 0.03, kind="POINT")   # ROUND5b softer kicker
    light(coll, "BRAIN_Rim", o + V((0.28, 0.20, 0.24)), o + V((0, 0.0, 0.06)), 3.2, (0.78, 0.60, 0.66), 0.2)
    light(coll, "BRAIN_StemLight", o + V((-0.16, -0.24, -0.10)), o + V((0, 0.03, -0.06)), 2.8, (1.0, 0.84, 0.72), 0.15)
    light(coll, "BRAIN_Fill", o + V((0.14, -0.30, -0.20)), o + V((0, 0.03, -0.10)), 1.7, (1.0, 0.83, 0.76), 0.15)
    C.log("brain interior built (fix round 3)")


# =====================================================================================  CORD (spinal cord + dorsal horn neurons)
def build_cord():
    o = O["cord"]; coll = C.collection("INT_cord"); rnd = random.Random(9)
    white = mottle(tissue("CORD_WhiteMatter", (0.38, 0.28, 0.23), 0.56, sss=0.2, coat=0.0, bump=None),
                   (0.24, 0.12, 0.10), (0.52, 0.30, 0.24), scale=24)   # ROUND5 pink-cream white matter, wet
    grey = mottle(tissue("CORD_GreyMatter", (0.30, 0.16, 0.145), 0.56, sss=0.2, coat=0.0, bump=None),
                  (0.18, 0.06, 0.055), (0.46, 0.19, 0.16), scale=26)   # ROUND5 deep pink-red grey matter
    bone = mottle(tissue("CORD_Bone", (0.36, 0.31, 0.24), 0.72, sss=0.06, coat=0.0, bump=None),
                  (0.22, 0.18, 0.13), (0.48, 0.42, 0.33), scale=20)
    mus = mottle(tissue("CORD_Muscle", (0.20, 0.05, 0.045), 0.58, sss=0.16, coat=0.0, bump=None),
                 (0.10, 0.025, 0.025), (0.32, 0.09, 0.07), scale=14)
    fatm = mottle(tissue("CORD_Fat", (0.42, 0.31, 0.15), 0.55, sss=0.18, coat=0.0, bump=None),
                  (0.27, 0.18, 0.09), (0.55, 0.43, 0.23), scale=28)
    dark = mottle(tissue("CORD_Canal", (0.04, 0.025, 0.022), 0.8, sss=0.03, coat=0.0, bump=None),
                  (0.018, 0.011, 0.01), (0.08, 0.05, 0.04), scale=8)
    rough_sphere("CORD_CanalShell", 0.36, o + V((0, 0.28, 0)), dark, coll,
                 scale=(1.0, 0.72, 1.3), seed=93, amp=0.10, seg=24, rings=16)
    for sx in (-1, 1):  # paraspinal muscle masses + epidural fat pads
        rough_sphere(f"CORD_Muscle_{sx}", 0.085, o + V((sx * 0.115, 0.05, 0.0)), mus, coll,
                     scale=(0.75, 0.8, 2.7), seed=40 + sx, amp=0.14, seg=20, rings=14)
        for i in range(7):
            rough_sphere(f"CORD_Fat_{sx}_{i}", rnd.uniform(0.012, 0.024),
                         o + V((sx * rnd.uniform(0.055, 0.085), rnd.uniform(-0.01, 0.05), rnd.uniform(-0.19, 0.19))),
                         fatm, coll, scale=(1, 0.75, 1.25), seed=300 + i + (0 if sx < 0 else 50), amp=0.22, seg=14, rings=10)
    for i, z in enumerate((-0.185, -0.075, 0.035, 0.145)):  # vertebra arcs, thicker + irregular
        P = []
        for j in range(19):
            a = math.pi * (0.05 + 0.90 * j / 18)
            rr = 0.082 + 0.006 * noise.noise(V((j * 0.7, i * 3.1, 0)))
            P.append(V((rr * math.cos(a), rr * math.sin(a) - 0.012, z + 0.004 * math.sin(a * 3 + i))))
        C.tube_obj(f"CORD_Vertebra_{i}", P, [0.0165 - 0.004 * abs(j - 9) / 9 for j in range(len(P))], bone, 14, True, coll, None, o)
        Q = C.resample([V((0, 0.070, z)), V((0.004, 0.115, z - 0.012)), V((0.002, 0.150, z - 0.030))], 4)
        C.tube_obj(f"CORD_Spinous_{i}", Q, [0.011 - 0.005 * j / (len(Q) - 1) for j in range(len(Q))], bone, 10, True, coll, None, o)
    # the cord itself: slightly oval, longitudinal fibre texture
    cp = [V((0, 0, -0.26)), V((0.002, 0, -0.12)), V((-0.002, 0, 0.02)), V((0, 0, 0.16)), V((0, 0, 0.27))]
    cord = C.tube_obj("CORD_Cord", C.resample(cp, 5), [0.043] * 21, white, 28, True, coll, None, o)
    cord.scale = (1.08, 0.92, 1.0)
    # grey-matter butterfly embedded in the front (dorsal) face: two horn mounds + bridge
    for sx in (-1, 1):
        rough_sphere(f"CORD_GreyHorn_{sx}", 0.031, o + V((sx * 0.0165, -0.026, 0.012)), grey, coll,
                     scale=(0.62, 0.52, 3.6), seed=60 + sx, amp=0.10, seg=22, rings=16)
    rough_sphere("CORD_GreyBridge", 0.020, o + V((0, -0.030, 0.012)), grey, coll,
                 scale=(1.15, 0.5, 3.4), seed=63, amp=0.10, seg=20, rings=14)
    # itch (GRPR) neurons EMBEDDED in the horn tissue: soma half-sunk in grey matter,
    # nucleus visible, dendrites branching organically within the horn plane
    neur = mottle(tissue("CORD_Neuron", (0.46, 0.18, 0.14), 0.22, sss=0.55, coat=0.9, bump=None),
                  (0.246, 0.128, 0.106), (0.50, 0.325, 0.244), scale=36)   # ROUND5e middle: post-mottle ~0.60/0.26/0.20 pink-red, not coral, not beige   # ROUND5d pink, not coral (post-mottle ~0.58/0.32/0.27)   # ROUND5b deeper, less salmon   # ROUND5: living pink-red neuron, wet gloss (was dry brown wood)
    nt = neur.node_tree; b = C.bsdf_of(neur)
    fire = vnode(nt, "Fire", 0.0)
    C.setp(b, emit=(0.82, 0.16, 0.05))   # ROUND5b deep-red firing glow (pale peach emission washed neurons to plastic)
    nt.links.new(fire.outputs[0], b.inputs["Emission Strength"])
    nuc = tissue("CORD_Nucleus", (0.26, 0.06, 0.08), 0.34, sss=0.4, coat=0.5, bump=None)   # ROUND5 glossy dark-red nucleus
    spots = [(0.016, -0.038, 0.058), (-0.017, -0.037, 0.032), (0.018, -0.036, 0.006),
             (-0.015, -0.039, -0.020), (0.014, -0.039, -0.046), (-0.018, -0.036, 0.080),
             (0.004, -0.041, -0.068)]
    for i, s in enumerate(spots):
        r = rnd.uniform(0.0105, 0.0125)   # ROUND3: bigger soma (was 0.0072-0.0092)
        rough_sphere(f"CORD_Neuron_{i}", r, o + V(s), neur, coll,
                     scale=(0.95, 0.82, 1.32), seed=400 + i, amp=0.07, seg=20, rings=14)   # ROUND5 smoother soma
        rough_sphere(f"CORD_Nucleus_{i}", r * 0.42, o + V(s) + V((0.001, -r * 0.62, 0.001)), nuc, coll,
                     seed=450 + i, amp=0.1, seg=14, rings=10)
        # grey tissue collar around the soma base so it reads embedded, not stuck on
        rough_sphere(f"CORD_NeuronCollar_{i}", r * 1.45, o + V(s) + V((0, 0.006, 0)), grey, coll,
                     scale=(1.0, 0.55, 1.15), seed=470 + i, amp=0.16, seg=16, rings=11)
        # ROUND3: fewer but THICK tapering primary dendrites (root starts inside the soma = cone base),
        # smoother paths, thicker children -> multipolar neuron, not cobweb
        n_prim = 4 + (i % 2)
        a0 = rnd.uniform(0, 2 * math.pi)
        for k in range(n_prim):
            ang = a0 + 2 * math.pi * k / n_prim + rnd.uniform(-0.35, 0.35)
            d = V((math.cos(ang), rnd.uniform(-0.18, 0.04), math.sin(ang)))
            branch_tube(f"CORD_Dendrite_{i}_{k}", V(s) + d * r * 0.30, d,
                        rnd.uniform(0.026, 0.040), 0.0046, neur, coll, o, rnd,
                        have_jit=0.20, taper=0.66, child_r=0.72, max_depth=2, rmin=0.0011)   # ROUND5 fleshy dendrites, not twigs
        # one axon leaving downward
        branch_tube(f"CORD_Axon_{i}", V(s) + V((0, -0.002, -r * 0.6)), V((rnd.uniform(-0.3, 0.3), -0.05, -1)),
                    0.050, 0.0028, neur, coll, o, rnd, have_jit=0.12, taper=0.55, max_depth=1, rmin=0.0010)
    # ROUND3: dense background (small darker cells sunk into the horn surface) so neurons are not alone on bare tissue
    bgm = mottle(tissue("CORD_BgCell", (0.36, 0.14, 0.11), 0.26, sss=0.5, coat=0.85, bump=None),
                 (0.20, 0.07, 0.06), (0.46, 0.20, 0.15), scale=40)   # ROUND5 wet pink-red
    brnd = random.Random(777); nbg = 0; tries = 0
    while nbg < 46 and tries < 2000:
        tries += 1
        sx = brnd.choice((-1, 1)); x = brnd.uniform(-0.034, 0.034); z = brnd.uniform(-0.085, 0.100)
        dx = (x - sx * 0.0165) / 0.019; dz = (z - 0.012) / 0.112; q = dx * dx + dz * dz
        if q > 0.72: continue
        yy = -0.026 - 0.0158 * math.sqrt(1 - q) + 0.0012     # on the horn surface, slightly sunk
        if any((x - s_[0]) ** 2 + (z - s_[2]) ** 2 < 0.0004 for s_ in spots): continue   # keep clear of main neurons
        rr = brnd.uniform(0.0022, 0.0040)
        rough_sphere(f"CORD_BgCell_{nbg}", rr, o + V((x, yy, z)), bgm, coll,
                     scale=(1.0, 0.7, 1.1), seed=900 + nbg, amp=0.15, seg=12, rings=8)
        nbg += 1
    fibre, bead = nerve_mats()
    mottle(fibre, (0.48, 0.38, 0.22), (0.80, 0.68, 0.44), scale=40, bump_strength=0.22)   # ROUND5: wet cream fibre, less grain
    bp = C.resample([V((-0.006, -0.030, 0.27)), V((-0.004, -0.036, 0.17)), V((-0.002, -0.040, 0.105)),
                     V((0.006, -0.042, 0.070)), V((0.015, -0.040, 0.056))], 6)
    C.tube_obj("CORD_BeadPath", bp, [0.0046] * len(bp), fibre, 12, True, coll, None, o)
    C.make_beads("CORD_Bead", 48, 0.0023, bead, coll)   # ROUND4: 12 big -> 48 small
    # ROUND3: no physical plug. S18 shows serotonin ARRIVING while the neurons stay dark (receptor blocked, as in the mice study)
    light(coll, "CORD_Key", o + V((-0.22, -0.32, 0.22)), o, 7, (1.0, 0.86, 0.72), 0.12)   # ROUND5b small key = wet specular
    light(coll, "CORD_WetSpec", o + V((0.19, -0.27, 0.27)), o + V((0, -0.03, 0.02)), 0.5, (1.0, 0.92, 0.85), 0.03, kind="POINT")   # ROUND5b softer kicker
    light(coll, "CORD_Rim", o + V((0.26, 0.14, 0.20)), o, 3, (0.85, 0.58, 0.5), 0.2)
    light(coll, "CORD_Fill", o + V((0.06, -0.34, -0.18)), o, 1.8, (1.0, 0.83, 0.76), 0.2)
    C.log("cord interior built (fix round 3)")


def main():
    C.open_blend(C.build_path("02_set.blend"))
    for fn in (build_skin, build_brain, build_cord):
        C.log("building", fn.__name__); fn()
    n_clamped = 0
    for m in bpy.data.materials:
        if not m.node_tree: continue
        if m.name.split("_")[0] not in ("SKIN", "BRAIN", "CORD", "NERVE"): continue
        # ROUND5: this clamp USED to force rough>=0.52 / coat<=0.05 / sss<=0.25 / base*0.68
        # = dry matte brown "kather toiri" (wood). Now it enforces WET living tissue instead.
        wet = not any(d in m.name for d in DRY_PARTS + ("Bead",))
        for _, b in C.find_principled(m.node_tree):
            if wet:
                fat = "Fat" in m.name
                if "Coat Weight" in b.inputs: b.inputs["Coat Weight"].default_value = 0.30 if fat else max(min(b.inputs["Coat Weight"].default_value, 0.55), 0.45)
                if "Coat Roughness" in b.inputs: b.inputs["Coat Roughness"].default_value = 0.20
                if "Subsurface Weight" in b.inputs: b.inputs["Subsurface Weight"].default_value = max(b.inputs["Subsurface Weight"].default_value, 0.45)
                if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.50
                b.inputs["Roughness"].default_value = 0.42 if fat else min(max(b.inputs["Roughness"].default_value, 0.34), 0.42)
                if m.name == "CORD_Neuron":   # ROUND5d closeups read coral plastic at full gloss
                    b.inputs["Roughness"].default_value = 0.44; b.inputs["Coat Weight"].default_value = 0.28
            a = b.inputs["Alpha"].default_value
            if 0.0 < a < 1.0: b.inputs["Alpha"].default_value = max(a, 0.85)
            n_clamped += 1
    C.log("ROUND5 wet-tissue clamp applied to", n_clamped, "shaders")
    C.setup_scene(); C.probe()
    n_obj = sum(1 for o in bpy.data.objects if o.name.startswith(("SKIN_", "BRAIN_", "CORD_")))
    C.log("interior objects:", n_obj)
    C.save(C.build_path("03_anatomy.blend"))
    print("ANATOMY OK")

C.stage("03 itch interiors", main)
