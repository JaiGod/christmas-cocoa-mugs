
import bpy, bmesh, math, random, os, sys, json, traceback
from mathutils import Vector, Matrix, Euler
from math import sin, cos, pi, sqrt, radians

ROOT = "C:/Users/jaine/OneDrive/christmas-cocoa-mugs"
STATUS = {"stage": "start", "errors": []}
def save_status():
    with open(ROOT + "/build_status.json", "w") as f:
        json.dump(STATUS, f, indent=1)
save_status()
random.seed(25)
scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
COL = bpy.data.collections.new("CocoaMugs")
scene.collection.children.link(COL)
STAGE = bpy.data.collections.new("Stage")
scene.collection.children.link(STAGE)
FRONT = -pi / 2

# ---------------------------------------------------------------- materials
MATS = {}
def M(name, col, rough=0.5, metal=0.0, emit=None, estr=0.0, alpha=1.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    b = None
    for n in nt.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            b = n
    if b is None:
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        nt.links.new(b.outputs[0], out.inputs[0])
    b.inputs["Base Color"].default_value = (col[0], col[1], col[2], 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (emit[0], emit[1], emit[2], 1)
        b.inputs["Emission Strength"].default_value = estr
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            try:
                m.blend_method = 'BLEND'
            except Exception:
                pass
    m.diffuse_color = (col[0], col[1], col[2], alpha)
    MATS[name] = m
    return m

RED = M("CeramicRed", (0.50, 0.015, 0.02), 0.18)
GREEN = M("CeramicGreen", (0.015, 0.20, 0.07), 0.18)
WHITEC = M("CeramicWhite", (0.86, 0.85, 0.82), 0.22)
CREAM = M("WhippedCream", (0.92, 0.88, 0.78), 0.55)
MARSH = M("Marshmallow", (0.95, 0.94, 0.92), 0.7)
COCOA = M("HotCocoa", (0.10, 0.04, 0.02), 0.15)
CHOC = M("Chocolate", (0.07, 0.028, 0.012), 0.3)
SNOW = M("SnowflakeGlow", (0.95, 0.95, 0.95), 0.5, emit=(0.8, 0.9, 1.0), estr=0.6)
ICING = M("Icing", (0.96, 0.96, 0.96), 0.45)
CANDY = M("CandyRed", (0.72, 0.01, 0.02), 0.2)
CANDYW = M("CandyWhite", (0.95, 0.95, 0.93), 0.2)
GOLD = M("Gold", (1.0, 0.62, 0.18), 0.22, metal=1.0)
GOLDGLOW = M("GoldGlow", (1.0, 0.62, 0.18), 0.3, metal=0.6, emit=(1.0, 0.65, 0.15), estr=3.0)
GINGER = M("Gingerbread", (0.42, 0.20, 0.06), 0.8)
CINN = M("Cinnamon", (0.30, 0.12, 0.04), 0.85)
HOLLY = M("HollyLeaf", (0.02, 0.26, 0.05), 0.35)
BERRY = M("HollyBerry", (0.65, 0.01, 0.02), 0.15)
BAND = M("NordicBand", (0.02, 0.10, 0.06), 0.4)
DRED = M("DecalRed", (0.62, 0.03, 0.03), 0.45)
DGREEN = M("DecalGreen", (0.03, 0.34, 0.10), 0.45)
DBLUE = M("DecalBlue", (0.04, 0.16, 0.42), 0.45)
DWHITE = M("DecalWhite", (0.95, 0.95, 0.95), 0.45)
DARK = M("Coal", (0.015, 0.015, 0.015), 0.5)
ORANGE = M("Carrot", (0.95, 0.30, 0.02), 0.5)
STEAM = M("Steam", (1, 1, 1), 0.9, alpha=0.07)
KRAFT = M("KraftBox", (0.45, 0.28, 0.14), 0.8)
WIRE = M("LightWire", (0.02, 0.06, 0.03), 0.6)
BULBS = [M("BulbRed", (1, 0.05, 0.03), 0.3, emit=(1, 0.06, 0.03), estr=2.2),
         M("BulbGold", (1, 0.7, 0.1), 0.3, emit=(1, 0.65, 0.1), estr=2.2),
         M("BulbGreen", (0.05, 1, 0.2), 0.3, emit=(0.05, 1, 0.2), estr=2.2),
         M("BulbBlue", (0.1, 0.4, 1), 0.3, emit=(0.1, 0.4, 1), estr=2.2)]

# ---------------------------------------------------------------- helpers
def empty(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    o = bpy.data.objects.new(name, None)
    COL.objects.link(o)
    o.empty_display_size = 0.3
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    o.scale = scale
    return o

def finish(o, parent, loc, rot, scale):
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    o.scale = scale
    return o

def mk(name, verts, faces, mats, parent=None, fm=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), smooth=True, sharp=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    if not isinstance(mats, (list, tuple)):
        mats = [mats]
    for m in mats:
        me.materials.append(m)
    if fm:
        me.polygons.foreach_set("material_index", fm)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    if sharp:
        try:
            me.set_sharp_from_angle(angle=radians(sharp))
        except Exception:
            pass
    o = bpy.data.objects.new(name, me)
    COL.objects.link(o)
    return finish(o, parent, loc, rot, scale)

def bm_obj(name, bm, mats, parent=None, bevel=0.0, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if not isinstance(mats, (list, tuple)):
        mats = [mats]
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me)
    COL.objects.link(o)
    if bevel > 0:
        md = o.modifiers.new("Bevel", 'BEVEL')
        md.width = bevel
        md.segments = 3
        md.limit_method = 'ANGLE'
        md.angle_limit = radians(40)
    return finish(o, parent, loc, rot, scale)

def lathe(name, prof, mat, parent=None, segs=48, lobes=0, amp=0.0, twist=0.0, **kw):
    verts = []
    rings = []
    for (r, z) in prof:
        if r < 1e-6:
            rings.append([len(verts)])
            verts.append((0, 0, z))
        else:
            ids = []
            for j in range(segs):
                a = 2 * pi * j / segs
                rr = r * (1 + amp * cos(lobes * (a + twist * z))) if lobes else r
                ids.append(len(verts))
                verts.append((rr * cos(a), rr * sin(a), z))
            rings.append(ids)
    faces = []
    for k in range(len(rings) - 1):
        A, B = rings[k], rings[k + 1]
        if len(A) == 1 and len(B) == 1:
            continue
        for j in range(segs):
            j2 = (j + 1) % segs
            if len(A) == 1:
                faces.append((A[0], B[j2], B[j]))
            elif len(B) == 1:
                faces.append((A[j], A[j2], B[0]))
            else:
                faces.append((A[j], A[j2], B[j2], B[j]))
    return mk(name, verts, faces, mat, parent, **kw)

def tube(name, pts, rad, mats, parent=None, segs=12, stripe=None, cap=True, **kw):
    pts = [Vector(p) for p in pts]
    n = len(pts)
    rads = list(rad) if isinstance(rad, (list, tuple)) else [rad] * n
    verts = []
    prev = None
    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        t.normalize()
        if prev is None:
            a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            nrm = (a - t * a.dot(t)).normalized()
        else:
            nrm = prev - t * prev.dot(t)
            if nrm.length < 1e-6:
                nrm = prev
            nrm.normalize()
        prev = nrm
        b = t.cross(nrm)
        for j in range(segs):
            a = 2 * pi * j / segs
            verts.append(pts[i] + rads[i] * (cos(a) * nrm + sin(a) * b))
    faces = []
    fm = []
    for i in range(n - 1):
        for j in range(segs):
            j2 = (j + 1) % segs
            faces.append((i * segs + j, i * segs + j2, (i + 1) * segs + j2, (i + 1) * segs + j))
            if stripe:
                fm.append(1 if ((j + i * stripe) % (segs / 2)) < segs / 4 else 0)
            else:
                fm.append(0)
    if cap:
        c0 = len(verts)
        verts.append(pts[0])
        c1 = len(verts)
        verts.append(pts[-1])
        for j in range(segs):
            j2 = (j + 1) % segs
            faces.append((c0, j2, j))
            fm.append(0)
            faces.append((c1, (n - 1) * segs + j, (n - 1) * segs + j2))
            fm.append(0)
    return mk(name, verts, faces, mats, parent, fm=fm, **kw)

def prim(kind, name, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), bevel=0.0, **kw):
    if kind == 'sphere':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=kw.get('segments', 20), ring_count=kw.get('rings', 12), radius=kw.get('radius', 1))
    elif kind == 'cyl':
        bpy.ops.mesh.primitive_cylinder_add(vertices=kw.get('vertices', 24), radius=kw.get('radius', 1), depth=kw.get('depth', 1))
    elif kind == 'cone':
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=kw.get('radius', 1), radius2=0, depth=kw.get('depth', 1))
    elif kind == 'torus':
        bpy.ops.mesh.primitive_torus_add(major_radius=kw.get('major', 1), minor_radius=kw.get('minor', 0.1), major_segments=kw.get('majseg', 64), minor_segments=12)
    elif kind == 'cube':
        bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.data.name = name
    for c in list(o.users_collection):
        c.objects.unlink(o)
    COL.objects.link(o)
    o.data.materials.append(mat)
    o.data.polygons.foreach_set("use_smooth", [kind != 'cube'] * len(o.data.polygons))
    if bevel > 0:
        md = o.modifiers.new("Bevel", 'BEVEL')
        md.width = bevel
        md.segments = 3
        md.limit_method = 'ANGLE'
        md.angle_limit = radians(40)
    return finish(o, parent, loc, rot, scale)

class Decal:
    def __init__(s, fm3):
        s.fm = fm3
        s.th = 0.0
        s.v = []
        s.fc = []
    def f(s, u, v):
        return s.fm(u, v, s.th)
    def bar(s, p0, p1, w, n=5):
        (u0, v0), (u1, v1) = p0, p1
        du, dv = u1 - u0, v1 - v0
        L = sqrt(du * du + dv * dv) or 1e-6
        px, py = -dv / L * w / 2, du / L * w / 2
        base = len(s.v)
        for i in range(n + 1):
            t = i / n
            cu, cv = u0 + du * t, v0 + dv * t
            s.v.append(s.f(cu - px, cv - py))
            s.v.append(s.f(cu + px, cv + py))
        for i in range(n):
            a = base + 2 * i
            s.fc.append((a, a + 2, a + 3, a + 1))
    def dot(s, c, r, n=10):
        base = len(s.v)
        s.v.append(s.f(c[0], c[1]))
        for k in range(n):
            a = 2 * pi * k / n
            s.v.append(s.f(c[0] + r * cos(a), c[1] + r * sin(a)))
        for k in range(n):
            s.fc.append((base, base + 1 + k, base + 1 + (k + 1) % n))
    def flake(s, c, L, w, rot=pi / 2):
        for k in range(6):
            a = rot + k * pi / 3
            d = (cos(a), sin(a))
            s.bar(c, (c[0] + d[0] * L, c[1] + d[1] * L), w)
            for fr, bl in ((0.45, 0.36), (0.72, 0.24)):
                bx, by = c[0] + d[0] * L * fr, c[1] + d[1] * L * fr
                for sg in (1, -1):
                    a2 = a + sg * pi / 3
                    s.bar((bx, by), (bx + cos(a2) * L * bl, by + sin(a2) * L * bl), w * 0.8, 3)
        s.dot(c, w * 1.1)
    def build(s, name, mat, parent, **kw):
        if not s.fc:
            return None
        return mk(name, s.v, s.fc, mat, parent, **kw)

def cylmap(Rf, eps):
    def f(u, v, th):
        r = Rf(v) + eps
        a = th + u / max(r, 0.2)
        return (r * cos(a), r * sin(a), v)
    return f

# ---------------------------------------------------------------- shared pieces
def make_cup(name, parent, Rf, H, th, mat, segs=64, lobes=0, amp=0.0, floor=0.1):
    n = 26
    prof = [(0, 0)] + [(Rf(H * i / n), H * i / n) for i in range(n + 1)]
    Rt = Rf(H)
    prof += [(Rt - th * 0.5, H + th * 0.45), (Rt - th, H)]
    for i in range(n - 1, -1, -1):
        z = H * i / n
        if z < floor:
            break
        prof.append((max(Rf(z) - th, 0.05), z))
    prof.append((0, floor))
    return lathe(name, prof, mat, parent, segs=segs, lobes=lobes, amp=amp, sharp=50)

def handle(name, parent, Rf, th, zc, rz, rx, rad, mats, side=1, stripe=None):
    zt, zb = zc + rz, zc - rz
    cx = max(Rf(zt), Rf(zb)) + 0.03
    pts = [(Rf(zb) - th * 0.5, 0, zb)]
    k = 52
    for i in range(k + 1):
        a = -pi / 2 + pi * i / k
        pts.append((cx + rx * cos(a), 0, zc + rz * sin(a)))
    pts.append((Rf(zt) - th * 0.5, 0, zt))
    pts = [(side * p[0], 0, p[2]) for p in pts]
    return tube(name, pts, rad, mats, parent, segs=32, stripe=stripe)

def saucer(name, parent, R, mat):
    prof = [(0, 0), (R * 0.5, 0), (R * 0.95, 0.10), (R, 0.15), (R * 0.97, 0.17), (R * 0.55, 0.065), (0, 0.06)]
    return lathe(name, prof, mat, parent, segs=64, sharp=60)

def saucer_z(R, rho):
    t = rho / R
    if t < 0.55:
        return 0.065
    return 0.065 + (0.17 - 0.065) * (t - 0.55) / 0.42

def cocoa(parent, r, z):
    return lathe("Cocoa", [(r, z), (r * 0.5, z + 0.008), (0, z + 0.01)], COCOA, parent)

def dome(name, parent, r, z0, h, mat, n=12):
    prof = [(r * cos(pi / 2 * i / n), z0 + h * sin(pi / 2 * i / n)) for i in range(n)] + [(0, z0 + h)]
    return lathe(name, prof, mat, parent)

def swirl(name, parent, r0, z0, h, mat, lobes=8, turns=3.5, twist=2.4):
    n = 44
    prof = []
    for i in range(n):
        t = i / n
        r = r0 * ((1 - t) ** 0.75) * (1 + 0.10 * cos(2 * pi * turns * t))
        prof.append((max(r, 0.012), z0 + h * t ** 0.95))
    prof.append((0, z0 + h * 1.02))
    return lathe(name, prof, mat, parent, segs=72, lobes=lobes, amp=0.09, twist=twist)

def specks(name, parent, pts, r, mat):
    bm = bmesh.new()
    for p in pts:
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r * random.uniform(0.6, 1.3), matrix=Matrix.Translation(p))
    return bm_obj(name, bm, mat, parent)

def marshmallows(name, parent, spots, size=0.13):
    bm = bmesh.new()
    for (p, s) in spots:
        rot = Euler((random.uniform(-0.7, 0.7), random.uniform(-0.7, 0.7), random.uniform(0, 6.28))).to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=size * s, radius2=size * s, depth=size * 1.5 * s, matrix=Matrix.Translation(p) @ rot)
    return bm_obj(name, bm, MARSH, parent, bevel=size * 0.3)

def dome_spots(count, r, z0, h, size, spread=0.85):
    out = []
    for k in range(count):
        a = random.uniform(0, 2 * pi)
        rho = r * spread * sqrt(random.random())
        z = z0 + h * sqrt(max(0.0, 1 - (rho / r) ** 2)) + size * random.uniform(0.2, 0.9)
        out.append(((rho * cos(a), rho * sin(a), z), random.uniform(0.85, 1.15)))
    return out

def cane(name, parent, L=1.6, rh=0.27, rad=0.075, hook=True, **kw):
    n = int(L / 0.0275)
    pts = [(0, 0, L * i / n) for i in range(n + 1)]
    if hook:
        pts += [(rh - rh * cos(radians(6 * k)), 0, L + rh * sin(radians(6 * k))) for k in range(1, 33)]
    return tube(name, pts, rad, [CANDYW, CANDY], parent, segs=32, stripe=1.0, **kw)

def steam(parent, z, r=0.3, k=3):
    for i in range(k):
        a = 2 * pi * i / k + 0.5
        x, y = r * cos(a), r * sin(a)
        pts = [(x + 0.09 * sin(4 * j / 20 + i), y + 0.09 * cos(3 * j / 20 + i * 2), z + j / 20 * 1.3) for j in range(21)]
        rads = [0.01 + 0.038 * sin(pi * j / 20) for j in range(21)]
        o = tube("Steam", pts, rads, STEAM, parent, segs=8)
        for fr, dz, sc in ((1, 0.0, 1.0), (48 + i * 6, 0.28, 1.12), (96, 0.0, 1.0)):
            o.location = (0, 0, dz)
            o.scale = (sc, sc, 1)
            o.keyframe_insert(data_path="location", frame=fr)
            o.keyframe_insert(data_path="scale", frame=fr)

def star(name, parent, R, r, th, mat, **kw):
    verts = [(0, -th / 2, 0), (0, th / 2, 0)]
    for k in range(10):
        a = pi / 2 + k * pi / 5
        rr = R if k % 2 == 0 else r
        verts.append((rr * cos(a), 0, rr * sin(a)))
    faces = []
    for k in range(10):
        k2 = (k + 1) % 10
        faces.append((0, 2 + k, 2 + k2))
        faces.append((1, 2 + k2, 2 + k))
    return mk(name, verts, faces, mat, parent, smooth=False, **kw)

def cookie(parent, loc, rot, s=0.36):
    E = empty("Cookie", parent, loc, rot)
    prof = [(0, 0), (s, 0), (s * 1.02, 0.03), (s * 0.96, 0.07), (0, 0.075)]
    lathe("GingerbreadCookie", prof, GINGER, E, segs=48, lobes=6, amp=0.16)
    d = Decal(lambda u, v, th: (u, v, 0.082))
    d.flake((0, 0), s * 0.82, 0.04, rot=0)
    d.build("CookieIcing", ICING, E)
    return E

def leaf(name, parent, L=0.5, W=0.14, n=32, **kw):
    spine, up, lo = [], [], []
    for i in range(n + 1):
        t = i / n
        x = L * t
        z = 0.07 * sin(pi * t)
        w = W * (sin(pi * t) ** 0.7) * (0.55 + 0.45 * (1 - abs(sin(4 * pi * t))))
        spine.append((x, 0, z))
        up.append((x, w, z + 0.04 * w / W))
        lo.append((x, -w, z + 0.04 * w / W))
    verts = spine + up + lo
    N = n + 1
    faces = []
    for i in range(n):
        faces.append((i, i + 1, N + i + 1, N + i))
        faces.append((i, 2 * N + i, 2 * N + i + 1, i + 1))
    return mk(name, verts, faces, HOLLY, parent, **kw)

def holly(parent, loc, rot=(0, 0, 0), s=1.0, angles=(0.3, 2.3, 4.3), gold_berry=False):
    E = empty("Holly", parent, loc, rot, (s, s, s))
    for a in angles:
        leaf("HollyLeaf", E, rot=(random.uniform(-0.2, 0.2), -0.25, a))
    for k, (bx, by) in enumerate(((0.06, 0.0), (-0.04, 0.06), (-0.03, -0.06))):
        prim('sphere', "HollyBerry", GOLD if (gold_berry and k == 0) else BERRY, E, loc=(bx, by, 0.08), radius=0.07, segments=14, rings=8)
    return E

def gold_rim(parent, R, z):
    return prim('torus', "GoldRim", GOLD, parent, loc=(0, 0, z), major=R, minor=0.028)

def snow_dots(parent, R, count, r=0.03):
    pts = []
    for k in range(count):
        a = random.uniform(0, 2 * pi)
        rho = random.uniform(0.62, 0.93) * R
        pts.append((rho * cos(a), rho * sin(a), saucer_z(R, rho) + 0.004))
    o = specks("SaucerSnow", parent, pts, r, ICING)
    o.scale = (1, 1, 1)
    return o

def flakes_around(d, big, small):
    for (th, v, L) in big:
        d.th = th
        d.flake((0, v), L, L * 0.13)
    for (th, v, L) in small:
        d.th = th
        d.flake((0, v), L, L * 0.16)

# ---------------------------------------------------------------- MUG 1 : Classic Snowflake Swirl
def mug1(loc):
    G = empty("Mug1_ClassicSnowflakeSwirl", None, loc)
    H, th = 1.25, 0.07
    Rf = lambda z: 0.55 + 0.47 * sin(pi / 2 * min(1.0, max(z, 0.0) / H)) ** 0.6
    saucer("Saucer", G, 1.5, RED)
    snow_dots(G, 1.5, 34)
    C = empty("Cup", G, (0, 0, 0.065))
    make_cup("CupBody", C, Rf, H, th, RED)
    handle("Handle", C, Rf, th, H * 0.52, 0.36, 0.42, 0.085, RED)
    gold_rim(C, Rf(H) - th * 0.5, H + th * 0.4)
    cocoa(C, Rf(H * 0.9) - th, H * 0.9)
    swirl("WhippedCream", C, 0.74, H * 0.9, 1.0, CREAM)
    pts = []
    for k in range(60):
        t = random.uniform(0.05, 0.8)
        a = random.uniform(0, 2 * pi)
        r = 0.74 * ((1 - t) ** 0.75) * 1.07
        pts.append((r * cos(a), r * sin(a), H * 0.9 + t ** 0.95))
    specks("CocoaDust", C, pts, 0.012, CHOC)
    d = Decal(cylmap(Rf, 0.006))
    big = [(FRONT - 0.85, 0.62, 0.25), (FRONT + 0.05, 0.66, 0.30), (FRONT + 0.95, 0.62, 0.26), (FRONT + 2.2, 0.66, 0.28), (FRONT + 3.1, 0.62, 0.25), (FRONT + 4.1, 0.66, 0.28)]
    small = [(FRONT - 0.42, 0.98, 0.10), (FRONT + 0.5, 0.30, 0.09), (FRONT - 0.4, 0.28, 0.08), (FRONT + 0.55, 1.0, 0.10), (FRONT + 1.5, 0.95, 0.10), (FRONT + 2.7, 1.0, 0.09), (FRONT + 3.6, 0.95, 0.10), (FRONT - 1.35, 0.98, 0.10)]
    flakes_around(d, big, small)
    d.build("Snowflakes", SNOW, C)
    cane("CandyCane", C, L=1.25, loc=(0.42, 0.22, 0.85), rot=(0.1, 0.32, 0.2))
    cane("PeppermintStick", C, L=1.75, hook=False, rad=0.085, loc=(-0.45, 0.2, 0.8), rot=(0.1, -0.38, 0))
    # unique: glowing gold star topper
    star("GoldStarTopper", C, 0.2, 0.085, 0.06, GOLDGLOW, loc=(0, 0, H * 0.9 + 1.0 + 0.2))
    cookie(G, (0.95, -0.82, 0.17), (0.28, -0.2, 0.3))
    cookie(G, (1.42, -0.15, 0.20), (0.15, -0.45, 1.0), s=0.33)
    steam(C, H + 0.9, r=0.55)
    return G

# ---------------------------------------------------------------- MUG 2 : Marshmallow Cloud + snowman
def mug2(loc):
    G = empty("Mug2_MarshmallowSnowman", None, loc)
    H, th = 1.25, 0.07
    Rf = lambda z: 0.58 + 0.50 * sin(pi / 2 * min(1.0, max(z, 0.0) / H)) ** 0.6
    saucer("Saucer", G, 1.55, RED)
    snow_dots(G, 1.55, 60, r=0.022)
    C = empty("Cup", G, (0, 0, 0.065))
    make_cup("CupBody", C, Rf, H, th, RED)
    handle("Handle", C, Rf, th, H * 0.55, 0.33, 0.40, 0.085, RED)
    gold_rim(C, Rf(H) - th * 0.5, H + th * 0.4)
    cocoa(C, Rf(H * 0.9) - th, H * 0.9)
    r, z0, h = Rf(H) - th - 0.03, H * 0.92, 0.32
    dome("CreamBase", C, r, z0, h, CREAM)
    marshmallows("Marshmallows", C, dome_spots(26, r, z0, h, 0.13), 0.13)
    marshmallows("SaucerMarshmallows", G, [((-1.05, -0.55, 0.2), 1.0), ((-0.9, -0.85, 0.19), 0.9), ((0.9, -0.95, 0.2), 1.0)], 0.13)
    d = Decal(cylmap(Rf, 0.006))
    big = [(FRONT + k * 0.9 - 0.9, 0.62 + 0.04 * (k % 2), 0.27) for k in range(7)]
    small = [(FRONT + k * 0.9 - 0.45, 1.02, 0.09) for k in range(7)] + [(FRONT + k * 0.9 - 0.45, 0.27, 0.07) for k in range(7)]
    flakes_around(d, big, small)
    d.build("Snowflakes", SNOW, C)
    cane("CandyCane", C, L=1.2, loc=(0.5, 0.2, 0.9), rot=(0.05, 0.3, 0.3))
    # unique: marshmallow snowman lifeguard on top
    S = empty("MarshmallowSnowman", C, (-0.2, -0.15, z0 + h + 0.12), (0, 0, 0.15))
    prim('cyl', "SnowmanBase", MARSH, S, loc=(0, 0, 0.12), radius=0.2, depth=0.24, bevel=0.06)
    prim('cyl', "SnowmanBody", MARSH, S, loc=(0, 0, 0.33), radius=0.16, depth=0.19, bevel=0.05)
    prim('cyl', "SnowmanHead", MARSH, S, loc=(0, 0, 0.50), radius=0.125, depth=0.15, bevel=0.04)
    prim('torus', "SnowmanScarf", CANDY, S, loc=(0, 0, 0.425), major=0.13, minor=0.03, majseg=32)
    for sx in (-1, 1):
        prim('sphere', "SnowmanEye", DARK, S, loc=(sx * 0.045, -0.118, 0.525), radius=0.017, segments=10, rings=6)
        tube("SnowmanArm", [(sx * 0.15, 0, 0.34), (sx * 0.27, -0.02, 0.42), (sx * 0.36, -0.03, 0.52)], 0.013, CINN, S, segs=6)
    prim('cone', "SnowmanNose", ORANGE, S, loc=(0, -0.16, 0.50), rot=(pi / 2, 0, 0), radius=0.022, depth=0.09)
    for bz in (0.30, 0.36):
        prim('sphere', "SnowmanButton", DARK, S, loc=(0, -0.158, bz), radius=0.015, segments=10, rings=6)
    star("SnowmanStar", S, 0.07, 0.03, 0.02, GOLDGLOW, loc=(0, 0, 0.64))
    steam(C, H + 0.75, r=0.6, k=2)
    return G

# ---------------------------------------------------------------- MUG 3 : Icing drip + candy-cane handle
def mug3(loc):
    G = empty("Mug3_IcingDripCandyHandle", None, loc)
    H, th = 1.2, 0.07
    Rf = lambda z: 0.60 + 0.42 * sin(pi / 2 * min(1.0, max(z, 0.0) / H)) ** 0.5
    saucer("Saucer", G, 1.5, RED)
    snow_dots(G, 1.5, 90, r=0.016)
    C = empty("Cup", G, (0, 0, 0.065))
    make_cup("CupBody", C, Rf, H, th, RED)
    # unique: striped candy-cane handle
    handle("CandyCaneHandle", C, Rf, th, H * 0.52, 0.34, 0.42, 0.09, [CANDYW, CANDY], stripe=1.0)
    cocoa(C, Rf(H * 0.9) - th, H * 0.9)
    segs, rows = 96, 7
    Rt = Rf(H)
    verts, rings = [], []
    dl = [0.07 + 0.20 * max(0.0, sin(5 * (2 * pi * j / segs) + 1)) ** 2 + 0.12 * max(0.0, sin(11 * (2 * pi * j / segs))) ** 3 for j in range(segs)]
    for k in range(rows, -1, -1):
        t = k / rows
        ids = []
        for j in range(segs):
            a = 2 * pi * j / segs
            z = H + 0.05 - (0.05 + dl[j]) * t
            rr = Rf(min(z, H)) + 0.010 + 0.035 * sin(pi * t) ** 0.6
            ids.append(len(verts))
            verts.append((rr * cos(a), rr * sin(a), z))
        rings.append(ids)
    ids = []
    for j in range(segs):
        a = 2 * pi * j / segs
        ids.append(len(verts))
        verts.append(((Rt - th - 0.03) * cos(a), (Rt - th - 0.03) * sin(a), H + 0.07))
    rings.append(ids)
    faces = []
    for k in range(len(rings) - 1):
        A, B = rings[k], rings[k + 1]
        for j in range(segs):
            j2 = (j + 1) % segs
            faces.append((A[j], A[j2], B[j2], B[j]))
    mk("IcingDrip", verts, faces, ICING, C)
    pts = []
    for k in range(70):
        a = random.uniform(0, 2 * pi)
        z = H + random.uniform(-0.04, 0.05)
        rr = Rf(min(z, H)) + 0.045
        pts.append((rr * cos(a), rr * sin(a), z))
    specks("SprinklesRed", C, pts[:35], 0.016, CANDY)
    specks("SprinklesGreen", C, pts[35:], 0.016, DGREEN)
    r, z0, h = Rt - th - 0.03, H * 0.95, 0.42
    dome("CreamBase", C, r, z0, h, CREAM)
    marshmallows("Marshmallows", C, dome_spots(34, r, z0, h, 0.125), 0.125)
    marshmallows("MarshmallowsTop", C, dome_spots(8, r * 0.5, z0 + 0.12, h, 0.125), 0.125)
    d = Decal(cylmap(Rf, 0.006))
    big = [(FRONT + k * 1.05 - 1.0, 0.55, 0.24) for k in range(6)]
    small = [(FRONT + k * 1.05 - 0.48, 0.80, 0.10) for k in range(6)] + [(FRONT + k * 1.05 - 0.5, 0.30, 0.08) for k in range(6)]
    flakes_around(d, big, small)
    d.build("Snowflakes", SNOW, C)
    cane("CandyCane", C, L=1.3, loc=(-0.45, 0.15, 0.9), rot=(0.05, -0.25, pi))
    # unique: gingerbread star perched on the rim
    star("GingerbreadStar", C, 0.2, 0.09, 0.05, GINGER, loc=(-0.62, -0.78, H + 0.2), rot=(0.15, 0.2, -0.65))
    steam(C, H + 0.85, r=0.6, k=2)
    return G

# ---------------------------------------------------------------- MUG 4 : Folk-art twin cups
def twin_cup(G, x, mat, side, label):
    H, th = 1.15, 0.065
    Rf = lambda z: 0.42 + 0.50 * sin(pi / 2 * min(1.0, max(z, 0.0) / H)) ** 0.75
    S = empty("Twin" + label, G, (x, 0, 0))
    saucer("Saucer" + label, S, 1.25, mat)
    C = empty("Cup" + label, S, (0, 0, 0.065))
    make_cup("CupBody" + label, C, Rf, H, th, mat, lobes=16, amp=0.016)
    handle("Handle" + label, C, Rf, th, H * 0.55, 0.30, 0.36, 0.075, mat, side=side)
    gold_rim(C, Rf(H) - th * 0.5, H + th * 0.4)
    gold_rim(S, 1.22, 0.165)
    d = Decal(cylmap(Rf, 0.024))
    for k in range(16):
        d.th = 2 * pi * (k + 0.5) / 16
        d.bar((0, 0.14), (0, 0.90), 0.012, 8)
        d.th = 2 * pi * k / 16
        d.bar((-0.19, 0.93), (0.19, 0.93), 0.014, 6)
        d.bar((0, 0.30), (0, 0.78), 0.014, 6)
        for v in (0.40, 0.54, 0.68):
            for sg in (-1, 1):
                d.bar((0, v), (sg * 0.075, v + 0.075), 0.034, 2)
        d.dot((0, 0.84), 0.032)
        d.dot((0, 1.02), 0.030)
        d.bar((-0.09, 1.07), (0, 0.98), 0.012, 2)
        d.bar((0.09, 1.07), (0, 0.98), 0.012, 2)
    d.build("FolkPattern" + label, DWHITE, C)
    cocoa(C, Rf(H * 0.9) - th, H * 0.9)
    r, z0, h = Rf(H) - th - 0.03, H * 0.92, 0.5
    dome("CreamDome" + label, C, r, z0, h, CREAM)
    swirl("CreamPeak" + label, C, 0.42, z0 + h * 0.75, 0.6, CREAM, lobes=6, turns=2.5)
    def dz(px, py):
        return z0 + h * sqrt(max(0.02, 1 - (px * px + py * py) / (r * r))) + 0.012
    pts = []
    for i in range(61):
        t = i / 60
        px = (-0.88 + 1.76 * t) * r
        py = 0.5 * r * sin(t * pi * 7) * sin(pi * t) ** 0.4 - 0.12
        if px * px + py * py < (0.96 * r) ** 2:
            pts.append((px, py, dz(px, py)))
    tube("ChocolateDrizzle" + label, pts, 0.028, CHOC, C, segs=8)
    for k in range(9):
        a = FRONT + (k - 4) * 0.42 + random.uniform(-0.1, 0.1)
        rho = r * random.uniform(0.55, 0.85)
        px, py = rho * cos(a), rho * sin(a)
        prim('sphere', "SugarPearl", ICING, C, loc=(px, py, dz(px, py) + 0.03), radius=0.055, segments=12, rings=8)
    # unique: glowing gold star sprinkles
    for k in range(5):
        a = FRONT + (k - 2) * 0.55
        rho = r * 0.9
        px, py = rho * cos(a), rho * sin(a)
        star("GoldSprinkle", C, 0.06, 0.026, 0.02, GOLDGLOW, loc=(px, py, dz(px, py) + 0.05), rot=(0.5, 0, a - FRONT))
    holly(C, (-side * 0.35 * -1, 0.45, z0 + h * 0.8), rot=(0.3, 0, 0), s=1.25, angles=(0.4, 1.7, 2.9))
    cane("CandyCane" + label, C, L=1.25, loc=(side * 0.3, 0.3, 0.95), rot=(0.1, side * 0.2, 0 if side > 0 else pi))
    cane("StripedStraw" + label, C, L=1.9, hook=False, rad=0.06, loc=(side * 0.05, 0.35, 0.9), rot=(-0.12, -side * 0.12, 0))
    steam(C, H + 1.2, r=0.4, k=2)

def mug4(loc):
    G = empty("Mug4_FolkArtTwins", None, loc)
    twin_cup(G, -1.38, RED, -1, "Red")
    twin_cup(G, 1.38, GREEN, 1, "Green")
    # unique: gold ribbon curls between the cups
    for k in range(4):
        x0 = -0.9 + k * 0.6
        pts = [(x0 + 0.1 * t + 0.14 * cos(t * 2.2), -1.25 + 0.14 * sin(t * 2.2) + 0.03 * t, 0.03 + 0.02 * t) for t in [j * 0.35 for j in range(19)]]
        tube("GoldRibbonCurl", pts, 0.016, GOLD, G, segs=6)
    return G

# ---------------------------------------------------------------- MUG 5 : Nordic reindeer mug
def mug5(loc):
    G = empty("Mug5_NordicReindeerLights", None, loc)
    H, th = 1.8, 0.07
    Rf = lambda z: 0.80 * (1 - 0.22 * (1 - min(1.0, max(z, 0.0) / 0.3)) ** 2) + 0.05 * max(z, 0.0) / H
    C = empty("Cup", G, (0, 0, 0))
    make_cup("CupBody", C, Rf, H, th, WHITEC)
    handle("Handle", C, Rf, th, H * 0.5, 0.50, 0.50, 0.095, WHITEC)
    gold_rim(C, Rf(H) - th * 0.5, H + th * 0.4)
    lathe("NordicBand", [(Rf(1.02) + 0.005, 1.02), (Rf(1.42) + 0.005, 1.42)], BAND, C, segs=64)
    w = Decal(cylmap(Rf, 0.016))
    rd = Decal(cylmap(Rf, 0.011))
    gr = Decal(cylmap(Rf, 0.011))
    bl = Decal(cylmap(Rf, 0.011))
    br = Decal(cylmap(Rf, 0.011))
    lt = Decal(cylmap(Rf, 0.02))
    def reindeer(th0, s=0.8, flip=1):
        w.th = th0
        P = lambda x, y: (flip * x * s, 1.215 + y * s)
        for a, b, wd in (((-0.16, 0), (0.12, 0), 0.11), ((0.09, 0.02), (0.19, 0.14), 0.05), ((0.17, 0.15), (0.27, 0.13), 0.05),
                         ((-0.13, -0.04), (-0.17, -0.19), 0.026), ((-0.08, -0.04), (-0.06, -0.19), 0.026), ((0.06, -0.04), (0.04, -0.19), 0.026), ((0.10, -0.04), (0.15, -0.18), 0.026),
                         ((0.18, 0.16), (0.14, 0.26), 0.016), ((0.16, 0.21), (0.21, 0.25), 0.014), ((0.15, 0.24), (0.10, 0.27), 0.014), ((-0.16, 0.03), (-0.20, 0.07), 0.03)):
            w.bar(P(*a), P(*b), wd * s, 3)
    for k in range(3):
        base = FRONT + k * 2 * pi / 3
        reindeer(base - 0.62)
        reindeer(base + 1.25, flip=-1)
        for off in (0.08, 0.62):
            rd.th = base + off
            rd.bar((-0.15, 1.22), (0.15, 1.22), 0.30, 6)
            w.th = base + off
            w.flake((0, 1.22), 0.12, 0.02)
        for off in (-0.25, 0.95, 1.6):
            w.th = base + off
            w.dot((0, 1.33), 0.014)
            w.dot((0.06, 1.12), 0.012)
            w.dot((-0.05, 1.25), 0.012)
    n = 44
    for k in range(n):
        a = 2 * pi * k / n
        rd.th = a
        rd.dot((0, 1.475), 0.022)
        rd.dot((0, 0.965), 0.022)
        rd.dot((0, 0.70), 0.018)
    n = 22
    for k in range(n):
        a = 2 * pi * k / n
        gr.th = a
        gr.bar((0, 0.80), (-0.075, 0.88), 0.04, 2)
        gr.bar((0, 0.80), (0.075, 0.88), 0.04, 2)
        rd.th = a
        rd.dot((0, 0.895), 0.024)
    for k in range(3):
        base = FRONT + k * 2 * pi / 3
        gr.th = base
        for wd, zz in ((0.34, 0.24), (0.27, 0.32), (0.19, 0.40), (0.11, 0.48)):
            gr.bar((-wd / 2, zz), (wd / 2, zz), 0.085, 5)
        br.th = base
        br.bar((0, 0.13), (0, 0.20), 0.05, 1)
        lt.th = base
        lt.dot((0, 0.56), 0.03)
        for (lx, lz) in ((-0.10, 0.25), (0.08, 0.27), (-0.04, 0.34), (0.07, 0.36), (0.0, 0.42), (-0.02, 0.49)):
            lt.dot((lx, lz), 0.017)
        for off, D in ((-0.62, gr), (0.62, bl), (1.05, rd), (-1.05, rd)):
            D.th = base + off
            D.flake((0, 0.40), 0.13, 0.022)
        for off, D, zz in ((-0.34, rd, 0.52), (0.34, rd, 0.24), (0.85, gr, 0.22), (-0.85, bl, 0.2)):
            D.th = base + off
            D.flake((0, zz), 0.06, 0.014)
    w.build("ReindeerAndFlakes", DWHITE, C)
    rd.build("PatternRed", DRED, C)
    gr.build("PatternGreen", DGREEN, C)
    bl.build("PatternBlue", DBLUE, C)
    br.build("TreeTrunk", CINN, C)
    # unique: tree lights that really glow
    lt.build("TreeLightsGlow", BULBS[1], C)
    cocoa(C, Rf(H * 0.93) - th, H * 0.93)
    swirl("WhippedCream", C, 0.5, H * 0.93, 0.75, CREAM, lobes=7, turns=3.0).location = (-0.18, 0.05, 0)
    pts = []
    for k in range(70):
        t = random.uniform(0.1, 0.95)
        a = random.uniform(0, 2 * pi)
        r = 0.5 * ((1 - t) ** 0.75) * 1.08
        pts.append((-0.18 + r * cos(a), 0.05 + r * sin(a), H * 0.93 + 0.75 * t ** 0.95))
    specks("CinnamonDust", C, pts, 0.013, CINN)
    spots = []
    for k in range(9):
        a = FRONT + random.uniform(-1.5, 1.5)
        rho = random.uniform(0.5, 0.68)
        spots.append(((rho * cos(a), rho * sin(a), H * 0.93 + 0.04), 0.8))
    marshmallows("MiniMarshmallows", C, spots, 0.09)
    def cinnamon(parent, L, **kw):
        return lathe("CinnamonStick", [(0.04, 0), (0.07, 0), (0.07, L), (0.04, L), (0.04, 0)], CINN, parent, segs=20, sharp=40, **kw)
    cinnamon(C, 1.3, loc=(0.42, 0.2, 1.05), rot=(0.1, 0.35, 0))
    cinnamon(G, 1.25, loc=(-2.1, -0.95, 0.07), rot=(0, pi / 2, 0.25))
    # gift box with marshmallow on top
    B = empty("GiftBox", G, (-1.45, -0.25, 0), (0, 0, 0.3))
    prim('cube', "GiftBase", KRAFT, B, loc=(0, 0, 0.15), scale=(0.62, 0.48, 0.30), bevel=0.02)
    prim('cube', "GiftLid", WHITEC, B, loc=(0, 0, 0.34), scale=(0.66, 0.52, 0.10), bevel=0.02)
    prim('cube', "RibbonA", CANDY, B, loc=(0, 0, 0.20), scale=(0.08, 0.535, 0.405))
    prim('cube', "RibbonB", GOLD, B, loc=(0, 0, 0.20), scale=(0.675, 0.06, 0.41))
    for sg in (-1, 1):
        prim('torus', "BowLoop", GOLD, B, loc=(sg * 0.1, 0, 0.45), rot=(pi / 2, 0.5 * sg, 0), major=0.09, minor=0.02, majseg=24)
    marshmallows("GiftMarshmallow", B, [((0.12, 0.05, 0.47), 1.0)], 0.12)
    # star anise
    bm = bmesh.new()
    for k in range(8):
        a = 2 * pi * k / 8
        mtx = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((0.12, 0, 0)) @ Matrix.Diagonal((0.12, 0.045, 0.035, 1))
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=1, matrix=mtx)
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.045)
    bm_obj("StarAnise", bm, CINN, G, loc=(-1.25, -1.45, 0.04))
    for k, (cx, cy) in enumerate(((-0.4, -1.5), (0.25, -1.65), (0.6, -1.3))):
        prim('cube', "ChocolateChunk", CHOC, G, loc=(cx, cy, 0.07), rot=(0, 0, k * 0.7), scale=(0.15, 0.15, 0.14), bevel=0.015)
    marshmallows("LooseMarshmallows", G, [((-0.75, -1.35, 0.1), 1.0), ((-1.7, 0.35, 0.1), 0.9)], 0.13)
    holly(G, (1.35, -0.75, 0.02), rot=(0, 0, -0.4), s=1.9, angles=(-0.5, 0.9, 2.3, 3.8), gold_berry=True)
    # unique: working fairy-light string around the base
    n = 120
    pts = []
    for k in range(n + 1):
        a = 2 * pi * k / n
        rr = 1.12 + 0.07 * sin(9 * a)
        pts.append((rr * cos(a), rr * sin(a), 0.03 + 0.015 * sin(9 * a + 1)))
    tube("FairyLightWire", pts, 0.012, WIRE, G, segs=6, cap=False)
    for k in range(18):
        a = 2 * pi * k / 18 + 0.1
        rr = 1.12 + 0.07 * sin(9 * a)
        prim('sphere', "FairyBulb", BULBS[k % 4], G, loc=(rr * cos(a), rr * sin(a), 0.07), radius=0.05, segments=12, rings=8, scale=(1, 1, 1.4))
    steam(C, H + 0.7, r=0.45, k=2)
    return G

# ---------------------------------------------------------------- build all
GROUPS = {}
BUILDERS = [("mug2", mug2, (-4.0, -1.6, 0)), ("mug3", mug3, (0.0, -1.6, 0)), ("mug5", mug5, (4.3, -1.5, 0)),
            ("mug1", mug1, (-3.1, 2.4, 0.75)), ("mug4", mug4, (2.7, 2.4, 0.75))]
for key, fn, loc in BUILDERS:
    STATUS["stage"] = "build " + key
    save_status()
    try:
        GROUPS[key] = fn(loc)
    except Exception:
        STATUS["errors"].append(key + ": " + traceback.format_exc())
        save_status()

# riser for the back row (gift-box plinth with a snow cap)
try:
    prim('cube', "RiserGiftPlinth", M("PlinthRed", (0.30, 0.01, 0.02), 0.5), None, loc=(-0.2, 2.4, 0.35), scale=(11.6, 3.7, 0.70), bevel=0.05)
    prim('cube', "RiserSnowCap", M("SnowCap", (0.93, 0.95, 0.98), 0.85), None, loc=(-0.2, 2.4, 0.715), scale=(11.8, 3.9, 0.07), bevel=0.03)
    prim('cube', "RiserGoldRibbon", GOLD, None, loc=(-0.2, 2.4, 0.35), scale=(0.5, 3.74, 0.705))
except Exception:
    STATUS["errors"].append("riser: " + traceback.format_exc())

# ---------------------------------------------------------------- stage (not exported)
def stage_obj(o):
    for c in list(o.users_collection):
        c.objects.unlink(o)
    STAGE.objects.link(o)
    return o
try:
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 10, 0))
    fl = stage_obj(bpy.context.active_object)
    fl.name = "SnowFloor"
    fl.data.materials.append(M("SnowFloor", (0.60, 0.65, 0.72), 0.9))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 10, 9), rotation=(pi / 2, 0, 0))
    wl = stage_obj(bpy.context.active_object)
    wl.name = "BackWall"
    wl.scale = (80, 22, 1)
    wl.data.materials.append(M("NightPine", (0.012, 0.045, 0.04), 0.9))
    bok = [M("Bokeh%d" % i, c, 0.5, emit=c, estr=3.0) for i, c in enumerate(((1, 0.6, 0.15), (1, 0.15, 0.08), (1, 0.85, 0.5), (0.3, 0.8, 1.0)))]
    for k in range(70):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=random.uniform(0.05, 0.13), location=(random.uniform(-17, 17), 9.6, random.uniform(1.6, 7.5)))
        s = stage_obj(bpy.context.active_object)
        s.name = "Bokeh"
        s.data.materials.append(bok[k % 4])
    sun = bpy.data.objects.new("KeySun", bpy.data.lights.new("KeySun", 'SUN'))
    sun.data.energy = 1.9
    sun.data.angle = radians(12)
    sun.data.color = (1.0, 0.93, 0.85)
    sun.rotation_euler = (radians(52), 0, radians(-32))
    STAGE.objects.link(sun)
    for nm, loc, en, col, sz in (("Fill", (9, -9, 5), 1400, (0.75, 0.85, 1.0), 9), ("Rim", (-3, 8, 8), 3000, (1.0, 0.8, 0.6), 8)):
        L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'AREA'))
        L.data.energy = en
        L.data.color = col
        L.data.size = sz
        L.location = loc
        L.rotation_euler = (Vector((0, 0, 1.2)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        STAGE.objects.link(L)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.data.lens = 50
    STAGE.objects.link(cam)
    scene.camera = cam
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    bg = None
    for nd in world.node_tree.nodes:
        if nd.type == 'BACKGROUND':
            bg = nd
    if bg:
        bg.inputs[0].default_value = (0.10, 0.13, 0.17, 1)
        bg.inputs[1].default_value = 1.0
except Exception:
    STATUS["errors"].append("stage: " + traceback.format_exc())

scene.frame_start = 1
scene.frame_end = 96
scene.frame_set(30)
scene.render.engine = 'BLENDER_EEVEE'
try:
    scene.eevee.taa_render_samples = 48
    scene.eevee.use_raytracing = True
except Exception:
    pass
try:
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
except Exception:
    pass
scene.render.image_settings.file_format = 'PNG'

STATUS["stage"] = "save"
STATUS["objects"] = len(bpy.data.objects)
save_status()
try:
    bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/blender/ChristmasCocoaMugs.blend")
    STATUS["saved"] = True
except Exception:
    STATUS["errors"].append("save: " + traceback.format_exc())

# ---------------------------------------------------------------- GLB export
STATUS["stage"] = "export"
save_status()
try:
    for o in bpy.data.objects:
        o.select_set(False)
    for o in COL.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=ROOT + "/models/christmas_cocoa_mugs.glb", export_format='GLB', use_selection=True, export_apply=True, export_animations=True)
    STATUS["glb_mb"] = round(os.path.getsize(ROOT + "/models/christmas_cocoa_mugs.glb") / 1e6, 2)
except Exception:
    STATUS["errors"].append("export: " + traceback.format_exc())

# ---------------------------------------------------------------- renders
def shot(name, cam_loc, target, res):
    cam = scene.camera
    cam.location = cam_loc
    cam.rotation_euler = (Vector(target) - Vector(cam_loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = ROOT + "/renders/" + name + ".png"
    bpy.ops.render.render(write_still=True)

SHOTS = [("hero", (0, -17.5, 6.8), (0, 0.4, 1.35), (1920, 1080))]
for key, fn, loc in BUILDERS:
    dist = 9.5 if key == "mug4" else (8.0 if key == "mug5" else 7.0)
    SHOTS.append((key, (loc[0] + (-0.6 if key == "mug5" else 0), loc[1] - dist, loc[2] + 3.4), (loc[0] + (-0.5 if key == "mug5" else 0), loc[1], loc[2] + 1.15), (1100, 1100)))
STATUS["renders"] = []
for nm, cl, tg, res in SHOTS:
    STATUS["stage"] = "render " + nm
    save_status()
    try:
        shot(nm, cl, tg, res)
        STATUS["renders"].append(nm)
    except Exception:
        STATUS["errors"].append("render " + nm + ": " + traceback.format_exc())
try:
    bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/blender/ChristmasCocoaMugs.blend")
except Exception:
    pass
STATUS["stage"] = "done"
save_status()
