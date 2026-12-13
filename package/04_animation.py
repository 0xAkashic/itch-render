# =====================================================================================
#  STAGE 04  -  itch animation, timed to MEASURED voice (1586f + 45 tail = 1631)
#  Man seated whole video, RIGHT hand scratching LEFT forearm (contact solved per frame),
#  intensity escalates S1->S8, stops exhausted S9. Interiors: pain/serotonin beads + neuron fire.
#  20 cameras bound to markers. Run: blender -b --python 04_animation.py -> build/04_animated.blend
# =====================================================================================
import os, sys, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import bpy
from mathutils import Vector

X, Y, Z = C.X, C.Y, C.Z
TAU = 2 * math.pi
S = lambda x: C.smooth(x)

def need(name):
    o = bpy.data.objects.get(name)
    if o is None: C.die(f"object '{name}' not found - re-run earlier stages in order")
    return o

# scratch intensity (amp 0..1) + expression + head pitch (deg, + = look down at arm)
INT_TBL = [(1,0.55),(123,0.55),(160,0.32),(320,0.38),(442,0.45),(772,0.55),(983,0.7),
           (1060,0.85),(1200,1.0),(1385,1.0),(1398,0.18),(1418,0.0),(1631,0.0)]
EXPR_TBL = [(1,"annoyed"),(110,"annoyed"),(150,"relief"),(300,"relief"),(340,"neutral"),
            (760,"neutral"),(800,"itchy"),(1100,"itchy"),(1150,"frantic"),(1385,"frantic"),
            (1430,"exhausted"),(1560,"exhausted"),(1600,"relieved"),(1631,"relieved")]
PITCH_TBL = [(1,0),(90,6),(160,16),(320,18),(442,14),(983,14),(1060,8),(1200,16),
             (1385,18),(1430,10),(1560,2),(1631,2)]
def expr_at(f):
    for (a, na), (b, nb) in zip(EXPR_TBL, EXPR_TBL[1:]):
        if a <= f <= b:
            k = S((f - a) / max(1, b - a)); A, B = C.EXPR[na], C.EXPR[nb]
            return {u: C.lerp(A.get(u, 0), B.get(u, 0), k) for u in set(A) | set(B)}
    return C.EXPR["relieved"]
_rnd = random.Random(7); BLINKS = []; _t = 32.0
while _t < C.TOTAL_FRAMES - 10: BLINKS.append(int(_t)); _t += _rnd.uniform(2.0, 3.6) * C.FPS
BLINK_CURVE = [0, .35, .8, 1, 1, .8, .5, .2, 0]
def blink_at(f):
    v = 0.0
    for b in BLINKS:
        if 0 <= f - b < len(BLINK_CURVE): v = max(v, BLINK_CURVE[f - b])
    return {"eyeBlinkLeft": v, "eyeBlinkRight": v}

def animate_man(L, arm, body):
    P = arm.pose.bones; sc = bpy.context.scene
    wp = lambda v: arm.matrix_world @ v
    C.clear_anim(arm); C.clear_anim(body.data.shape_keys)
    for o in list(bpy.data.objects):
        if o.name.startswith(("IK_", "FootRot_", "IKPole_")): bpy.data.objects.remove(o, do_unlink=True)
    for pb in P:
        for c in list(pb.constraints): pb.constraints.remove(c)
        pb.matrix_basis.identity()
    arm.location = (0, 0, 0); arm.rotation_mode = "XYZ"; arm.rotation_euler = (0, 0, 0); C.update()
    hip0 = L["hip0"]; seat = L["hip_seat"]
    # planted IK feet (seated)
    foot_rest = {s: (arm.matrix_world @ P["foot." + s].matrix).to_3x3().normalized() for s in ("L", "R")}
    helpers = C.collection("Rig_Helpers"); TGT, ROT, POLE = {}, {}, {}
    for s, sx in (("L", 1), ("R", -1)):
        for nm, d in (("IK_", TGT), ("FootRot_", ROT), ("IKPole_", POLE)):
            e = bpy.data.objects.new(nm + s, None); C.link(e, helpers); d[s] = e
        c = P["lowerleg02." + s].constraints.new("IK"); c.target = TGT[s]; c.pole_target = POLE[s]
        c.chain_count = 4; c.use_stretch = False; c.use_tail = True
        cr = P["foot." + s].constraints.new("COPY_ROTATION"); cr.target = ROT[s]
        cr.owner_space = "WORLD"; cr.target_space = "WORLD"
        TGT[s].location = (L["stand"].x + sx * L["foot_x"], L["feet_y"], L["ankle"].z)
        ROT[s].rotation_euler = (C.Rz(sx * 5.0) @ foot_rest[s]).to_euler()
        POLE[s].location = (L["stand"].x + sx * 0.14, L["stand"].y - 1.2, 0.45)
    arm.location = seat - hip0; C.update()
    for s in ("L", "R"):
        c = P["lowerleg02." + s].constraints[0]; best = None
        for a in range(-180, 180, 10):
            c.pole_angle = math.radians(a); C.update()
            k = wp(P["lowerleg01." + s].head); h = wp(P["upperleg01." + s].head)
            score = k.y + 2 * abs(k.x - h.x) - 0.5 * k.z
            if best is None or score < best[0]: best = (score, a)
        c.pole_angle = math.radians(best[1]); C.log("knee pole angle", s, best[1])

    names = C.ARM_KEY_BONES + [f"{b}.{s}" for b in ("lowerarm02", "wrist") for s in ("L", "R")] + \
            ["spine05", "spine04", "spine03", "spine02", "spine01", "neck01", "neck02", "neck03", "head", "jaw"] + \
            [f"finger{f}-{j}.{s}" for f in "12345" for j in (1, 2, 3) for s in ("L", "R")]
    POSE_BONES = [n for n in names if n in P]
    EYES, HEADP, ARMP, CONTACT = {}, {}, {}, {}
    frames = [69, 71, 274, 276, 1024, 1026] if os.environ.get("WH3D_TEST") else list(range(1, C.TOTAL_FRAMES + 1, 2))
    if frames[-1] != C.TOTAL_FRAMES: frames.append(C.TOTAL_FRAMES)
    C.log(f"solving seated scratching man on {len(frames)} frames")
    with C.interp("LINEAR"):
        for i, f in enumerate(frames):
            sc.frame_set(f); t = f / C.FPS
            inten = C.interp_table(INT_TBL, f)
            bob = 0.006 * inten * math.sin(TAU * t * 2.2)
            arm.location = seat - hip0 + Vector((0, 0, bob)); arm.rotation_euler = (0, 0, 0)
            for n in POSE_BONES: P[n].matrix_basis.identity()
            C.update()
            lean = 7 + 5 * inten
            C.rot_world(arm, P["spine05"], X, lean * 0.55); C.rot_world(arm, P["spine03"], X, lean * 0.45)
            pitch = C.interp_table(PITCH_TBL, f)
            C.rot_world(arm, P["neck02"], X, pitch * 0.6); C.rot_world(arm, P["head"], X, pitch * 0.4)
            if f >= 1590: C.rot_world(arm, P["neck02"], Z, 8 * math.sin(TAU * (f - 1590) / 22.0) * S((1631 - f) / 14))
            C.rot_world(arm, P["spine03"], X, 0.7 * math.sin(TAU * t / 3.6))  # breathing
            C.relaxed_hands(arm, twist=55, curl=0.8)
            C.pose_arms(arm, elbow=18, up_fwd=22, fore_fwd=34, out=0.13, fore_out=-0.05)
            # LEFT forearm across the lap, palm down-ish; wrist near centre-front
            lw_target = Vector((seat.x + 0.16, seat.y - 0.35, seat.z + 0.11))
            C.reach_wrist(arm, "L", lw_target, Vector((0.45, -0.35, -0.75)), 1.0)
            C.update()
            fa0 = wp(P["lowerarm01.L"].head); fa1 = wp(P["wrist.L"].tail)
            axis = (fa1 - fa0).normalized()
            arm_pt = fa0.lerp(fa1, 0.45) + Vector((0, 0, 0.034))
            # RIGHT hand ON the left forearm, scratching back/forth along it
            osc = math.sin(TAU * t * (1.6 + 1.5 * inten)) * 0.045 * inten
            lift = max(0.0, math.cos(TAU * t * (1.6 + 1.5 * inten))) * 0.010 * inten
            if inten < 0.02:  # exhausted: right hand rests on right thigh
                rw_target = Vector((seat.x - 0.16, seat.y - 0.34, seat.z + 0.06))
                k = S((0.02 - inten) / 0.02)
                rw_target = (arm_pt + Vector((0, -0.01, 0.030))).lerp(rw_target, k)
            else:
                rw_target = arm_pt + axis * osc + Vector((0, -0.012, 0.026 + lift))
            C.relaxed_hands(arm, twist=40, curl=1.0 + 0.9 * inten, sides=("R",))
            err = C.reach_wrist(arm, "R", rw_target, Vector((-0.55, -0.45, -0.65)), 1.0)
            if inten >= 0.02:  # fingers rake ALONG the forearm, tips down into the skin
                C.aim(arm, P["wrist.R"], axis * 0.35 + Vector((0, -0.55, -0.75)))
            CONTACT[f] = err
            arm.keyframe_insert("location", frame=f); arm.keyframe_insert("rotation_euler", frame=f)
            C.key_bones(arm, POSE_BONES, f)
            C.face_set(body, expr_at(f), blink_at(f)); C.face_key(body, f)
            C.update()
            EYES[f] = (wp(P["eye.L"].head) + wp(P["eye.R"].head)) / 2
            HEADP[f] = wp(P["head"].head); ARMP[f] = arm_pt
            if i % 200 == 0: C.log(f"  man solved {i}/{len(frames)} (frame {f}, contact err {err*1000:.1f} mm)")
    worst = max(CONTACT.values())
    C.log(f"right-wrist contact residual: max {worst*1000:.1f} mm over {len(CONTACT)} frames")
    if worst > 0.03 and not os.environ.get("WH3D_ALLOW_MISS"):
        C.die(f"right wrist misses forearm target by {worst*1000:.0f} mm - hand would not touch the arm")
    return EYES, HEADP, ARMP


def blocked_beads(O):
    """S18 (ROUND3): receptor blocked, NOT the path. Serotonin beads still descend and gather right at the
    dorsal-horn neurons (end of CORD_BeadPath), but the neurons stay dark. Contrast with S10/S14 where they glow."""
    bs = sorted([o for o in bpy.data.objects if o.name.startswith("CORD_Bead_")], key=lambda o: o.name)
    path = C.path_from(need("CORD_BeadPath")); n = len(bs)
    with C.interp("CONSTANT"):
        for f in range(1461, 1541):
            t = C.smooth((f - 1461) / 55.0)
            for i, b in enumerate(bs):
                jit = list(b.get("wh3d_scatter", (0, 0, 1, 0)))[3] / n   # ROUND4 phase jitter
                u_start = 0.02 + 0.40 * i / n + jit      # spread over the upper path at shot start
                u_stop = 0.18 + 0.74 * i / n + jit       # cloud arrives along the last stretch, lead particles at the neuron
                u = C.lerp(u_start, u_stop, t)
                pos, tan = path.at(u); pos, size = C.bead_pose(b, pos, tan)
                s = C.smooth(u / 0.05) * C.smooth((1 - u) / 0.04) * size
                b.location = O["cord"] + pos; b.scale = (s, s, s)
                b.keyframe_insert("location", frame=f); b.keyframe_insert("scale", frame=f)

def animate_interiors():
    O = {k: Vector(v) for k, v in C.INT_ORIGIN.items()}
    def beads(prefix, path_obj, origin, ranges):
        bs = sorted([o for o in bpy.data.objects if o.name.startswith(prefix + "_")], key=lambda o: o.name)
        if not bs: C.die(f"no beads {prefix} - re-run 03")
        path = C.path_from(need(path_obj))
        for f0, f1, speed in ranges:
            C.animate_beads(bs, path, origin, f0, f1, speed if callable(speed) else (lambda f, s=speed: s))
        # hidden outside animated ranges
        with C.interp("CONSTANT"):
            for b in bs:
                b.scale = (0, 0, 0); b.keyframe_insert("scale", frame=1)
                b.scale = (0, 0, 0); b.keyframe_insert("scale", frame=C.TOTAL_FRAMES)
    # pain beads travel UP the skin nerve: path built top->bottom, so speed negative direction via reversed ranges
    beads("SKIN_Bead", "SKIN_Nerve", O["skin"], [(321, 442, -0.010), (1271, 1330, -0.016)])
    beads("BRAIN_Bead", "BRAIN_SerotoninPath", O["brain"], [(541, 629, 0.011), (1331, 1385, 0.015)])
    beads("BRAIN_Bead2", "BRAIN_SerotoninPath2", O["brain"], [(541, 629, 0.013), (1331, 1385, 0.017)])
    beads("CORD_Bead", "CORD_BeadPath", O["cord"], [(630, 983, 0.009), (1201, 1270, 0.014)])
    blocked_beads(O)
    # neuron firing emission
    m = bpy.data.materials.get("CORD_Neuron")
    if m is None or "Fire" not in m.node_tree.nodes: C.die("CORD_Neuron Fire node missing - re-run 03")
    nd = m.node_tree.nodes["Fire"]
    with C.interp("LINEAR"):
        FIRE_GAIN = 1.05   # ROUND5d: 2.2 saturated neurons to coral plastic on wet base   # ROUND3: tune this one number. Firing was too faint to read (S9 vs S10); S9 = waking, S10/S14 = clearly lit, S18 = dark
        for f, v in [(1,0.0),(760,0.0),(835,0.35),(900,0.2),(940,1.0),(983,0.6),
                     (1201,0.6),(1240,1.15),(1270,0.6),(1461,0.45),(1505,0.08),(1540,0.0),(1631,0.0)]:
            C.key_value_node(nd, f, v * FIRE_GAIN)
    C.log("interiors animated")

def build_cameras(EYES, HEADP, ARMP):
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.name.startswith("CAM_S"): bpy.data.objects.remove(o, do_unlink=True)
    sc.timeline_markers.clear()
    O = {k: Vector(v) for k, v in C.INT_ORIGIN.items()}
    def at(d, f):
        ks = sorted(d); 
        if f in d: return d[f]
        a = max([k for k in ks if k < f], default=ks[0]); b = min([k for k in ks if k > f], default=ks[-1])
        return d[a].lerp(d[b], (f - a) / max(1, b - a)) if b > a else d[a]
    # ext shot framings: (cam offset from target, target kind, lens, move scale end)
    EXT = {1: ((-0.20,-2.85,0.42),"chest",42,0.86), 2: ((-0.30,-1.05,0.16),"eyes",55,0.88),
           3: ((-0.22,-0.80,0.26),"arm",60,0.84), 11: ((-0.38,-1.0,0.15),"eyes",55,0.87),
           12: ((-0.45,-1.3,0.22),"armface",50,0.9), 13: ((-0.34,-1.55,0.35),"chest",46,0.88),
           17: ((-0.30,-1.75,0.38),"chest",44,1.10), 19: ((-0.22,-1.15,0.12),"eyes",55,0.9),
           20: ((-0.4,-2.6,0.6),"chest",42,1.1)}
    INT = {4: ("skin",(-0.11,-0.40,0.05),(0.0,-0.02,0.0),55), 15: ("skin",(0.12,-0.39,0.08),(0.0,-0.02,0.01),55),
           5: ("brain",(-0.19,-0.38,0.14),(0,0.01,0.045),52), 6: ("brain",(0.13,-0.33,-0.01),(0,0.02,-0.045),55),
           16: ("brain",(-0.24,-0.40,0.08),(0,0.01,0.01),50),
           7: ("cord",(-0.18,-0.38,0.15),(0,-0.02,0.05),55), 8: ("cord",(0.13,-0.29,0.07),(0.005,-0.03,0.04),60),
           9: ("cord",(-0.14,-0.27,0.03),(0,-0.035,0.02),62), 10: ("cord",(0.105,-0.21,0.0),(0,-0.038,0.015),65),
           14: ("cord",(-0.17,-0.35,0.10),(0,-0.025,0.03),55), 18: ("cord",(0.12,-0.26,0.09),(0.0,-0.036,0.055),60)}
    with C.interp("LINEAR"):
        for s in C.SHOTS:
            n, f0, f1 = s["n"], s["f0"], s["f1"]
            cam = C.new_camera(f"CAM_S{n:02d}", 50, fstop=5.6)
            if n in EXT:
                off, kind, lens, k1 = EXT[n]
                def tgt(f, kind=kind):
                    if kind == "eyes": return at(EYES, f)
                    if kind == "arm": return at(ARMP, f)
                    if kind == "armface": return at(ARMP, f).lerp(at(EYES, f), 0.45)
                    return at(HEADP, f) + Vector((0, 0, -0.28))
                for f, k in ((f0, 1.0), (f1, k1)):
                    C.cam_key(cam, f, tgt(f) + Vector(off) * k, tgt(f), lens=lens)
            else:
                area, off, toff, lens = INT[n]; o = O[area]
                for f, k in ((f0, 1.08), (f1, 0.92)):
                    C.cam_key(cam, f, o + Vector(off) * k + Vector((0, 0, 0.02 * (k - 1))), o + Vector(toff), lens=lens)
            mk = sc.timeline_markers.new(f"S{n:02d}", frame=f0); mk.camera = cam
    C.log("cameras built:", len(C.SHOTS))

def main():
    C.open_blend(C.build_path("03_anatomy.blend")); C.check_voice(); sc = C.setup_scene()
    arm = need("Man_rig"); body = need("Man_body")
    L = C.layout(C.load_measures())
    EYES, HEADP, ARMP = animate_man(L, arm, body)
    if not os.environ.get("WH3D_TEST"): animate_interiors()
    build_cameras(EYES, HEADP, ARMP)
    sc.camera = bpy.data.objects.get("CAM_S01")
    C.probe(sc)
    with open(C.build_path("shots.json"), "w") as fh: json.dump({"shots": C.SHOTS, "extra": C.EXTRA_STILLS}, fh, indent=1)
    out = "04_test.blend" if os.environ.get("WH3D_TEST") else "04_animated.blend"
    C.save(C.build_path(out)); print("ANIMATION OK frames 1", C.TOTAL_FRAMES, out)

C.stage("04 itch animation", main)
