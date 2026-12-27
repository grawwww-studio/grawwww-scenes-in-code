# MIT licence (see LICENSE). Code written by Claude. We changed only the glow lines, for Blender 5.
"""THE CLOCKWORK OWL - a 10 second Blender shot, built entirely from code.

Night, a mountain village under snow. A brass owl as big as a house sleeps on a
roof ridge. Its gears start, the eye shutters open, the head ratchets up and
sheds its snow, the wings unfold, and the camera pulls back over the roofs.

  blender -b --factory-startup --python-exit-code 1 --python scene.py -- [settings]
    --frames 1,120,240   only these frames     --start 1 --end 240  a range
    --size 1280x720      --samples 64          --exposure 0.0
    --out frames         --no-blur             --save owl.blend     --force
"""
import bpy, sys, math, random, time, os, argparse
from mathutils import Vector as V, Matrix, Euler, noise

ap = argparse.ArgumentParser()
ap.add_argument("--frames", default="")
ap.add_argument("--start", type=int, default=1)
ap.add_argument("--end", type=int, default=240)
ap.add_argument("--step", type=int, default=1)      # 2 = every second frame, for quick previews at 12 fps
ap.add_argument("--size", default="1280x720")
ap.add_argument("--samples", type=int, default=64)
ap.add_argument("--exposure", type=float, default=0.0)
ap.add_argument("--out", default="frames")
ap.add_argument("--no-blur", action="store_true")
ap.add_argument("--save", default="")
ap.add_argument("--force", action="store_true")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
random.seed(7)
noise.seed_set(7)
S = bpy.context.scene
S.frame_start, S.frame_end, S.render.fps = 1, 240, 24
END = 240
pi, sin, cos, rad = math.pi, math.sin, math.cos, math.radians
U = random.uniform

# ------------------------------------------------------------------ helpers


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(f, a, b):
    t = clamp((f - a) / (b - a))
    return t * t * (3 - 2 * t)


def ratchet(f, a, b, n):
    """0..1 in n clock ticks: each a quick move with a small overshoot, then a hold."""
    t = clamp((f - a) / (b - a)) * n
    k = min(int(t), n - 1)
    u = clamp((t - k) / 0.62)
    e = 1 - (1 - u) ** 3 + 0.16 * sin(u * pi) * u
    return (k + e) / n


class MB:
    """Mesh builder: collects vertices, faces and a material number per face."""

    def __init__(s):
        s.v, s.f, s.m, s.sm = [], [], [], []

    def add(s, vs, fs, m=0, smooth=True, M=None):
        o = len(s.v)
        s.v += [tuple(M @ V(p)) if M else tuple(p) for p in vs]
        for f in fs:
            s.f.append([i + o for i in f])
            s.m.append(m)
            s.sm.append(smooth)

    def grid(s, fn, nu, nv, m=0, smooth=True, M=None, wrap=False):
        vs = [fn(i / nu, j / nv) for i in range(nu + 1) for j in range(nv + 1)]
        w = nv + 1
        s.add(vs, [(i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1)
                   for i in range(nu) for j in range(nv)], m, smooth, M)

    def box(s, c, d, m=0, M=None):
        x, y, z = (q / 2 for q in d)
        vs = [(c[0] + a * x, c[1] + b * y, c[2] + e * z)
              for a in (-1, 1) for b in (-1, 1) for e in (-1, 1)]
        s.add(vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)],
              m, False, M)

    def tube(s, pts, radii, seg=12, m=0, M=None, flat=1.0):
        """Tapered tube through points. flat < 1 squashes the section."""
        pts = [V(p) for p in pts]
        vs, n = [], len(pts)
        up = V((0, 0, 1)) if abs((pts[-1] - pts[0]).normalized().z) < .9 else V((0, 1, 0))
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            a = t.cross(up).normalized()
            b = a.cross(t).normalized()
            for k in range(seg):
                q = 2 * pi * k / seg
                vs.append(p + a * cos(q) * radii[i] * flat + b * sin(q) * radii[i])
        fs = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k)
              for i in range(n - 1) for k in range(seg)]
        fs += [tuple(range(seg))[::-1], tuple((n - 1) * seg + k for k in range(seg))]
        s.add(vs, fs, m, True, M)

    def torus(s, R, r, m=0, M=None, nu=64, nv=10):
        """Ring lying in the XZ plane (faces -Y)."""
        s.grid(lambda u, v: ((R + r * cos(v * 2 * pi)) * cos(u * 2 * pi), r * sin(v * 2 * pi),
                             (R + r * cos(v * 2 * pi)) * sin(u * 2 * pi)), nu, nv, m, True, M)

    def ball(s, c, r, m=0, seg=10):
        rr = r if hasattr(r, "__len__") else (r, r, r)
        s.grid(lambda u, v: (c[0] + rr[0] * sin(v * pi) * cos(u * 2 * pi), c[1] + rr[1] * sin(v * pi) * sin(u * 2 * pi),
                             c[2] + rr[2] * cos(v * pi)), seg * 2, seg, m)

    def plate(s, P, side, down, nrm, w, l, lift=.1, m=0, pointed=.5, nu=6, nv=6):
        """One metal feather: rounded tip, raised midrib, edges curling down."""
        P, side, down, nrm = V(P), V(side), V(down), V(nrm)

        def fn(u, v):
            t = v * 2 - 1
            hw = w * .5 * (.72 + .5 * u - .22 * u * u) * (max(0., 1 - max(0, (u - .55) / .45) ** 2)) ** pointed
            h = lift * u - .28 * w * t * t * (.4 + .6 * u) + .05 * w * (1 - min(1, abs(t) * 4))
            return P + side * t * hw + down * u * l + nrm * h
        s.grid(fn, nu, nv, m)

    def obj(s, name, mats, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), solid=0, bevel=0):
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", s.m)
        me.polygons.foreach_set("use_smooth", s.sm)
        me.update()
        ob = inst(name, me, parent, loc, rot)
        if bevel:
            b = ob.modifiers.new("b", 'BEVEL')
            b.width, b.segments, b.limit_method = bevel, 2, 'ANGLE'
        if solid:
            ob.modifiers.new("s", 'SOLIDIFY').thickness = solid
        return ob


def inst(name, data, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    ob = bpy.data.objects.new(name, data)
    ob.location, ob.rotation_euler, ob.scale, ob.parent = loc, rot, scale, parent
    S.collection.objects.link(ob)
    return ob


def empty(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return inst(name, None, parent, loc, rot, scale)


def key(ob, f, **kw):
    for k, v in kw.items():
        setattr(ob, k, v)
        ob.keyframe_insert(k, frame=f)


def fbm(x, y, z=0, o=4):
    return noise.fractal(V((x, y, z)), 1.0, 2.0, o)


def gear(mb, R, teeth, depth, m=0, M=None, hub=1):
    """Spoked gear in the XZ plane, facing -Y."""
    out, n = [], teeth * 4
    for i in range(n):
        r = R if i % 4 in (1, 2) else R * (1 - 1.7 / teeth - .03)
        a = 2 * pi * (i + (.18 if i % 4 == 1 else -.18 if i % 4 == 2 else 0)) / n
        out.append((r * cos(a), r * sin(a)))
    ri = R * .68
    vs = []
    for y in (-depth / 2, depth / 2):
        vs += [(x, y, z) for x, z in out]
        vs += [(ri * cos(2 * pi * i / n), y, ri * sin(2 * pi * i / n)) for i in range(n)]
    fs = []
    for i in range(n):
        j = (i + 1) % n
        fs += [(i, j, n + j, n + i), (2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j),
               (i, 2 * n + i, 2 * n + j, j), (n + i, n + j, 3 * n + j, 3 * n + i)]
    mb.add(vs, fs, m, False, M)
    M = M or Matrix()
    for k in range(5):
        mb.box((R * .4, 0, 0), (R * .7, depth * .7, R * .13), m, M @ Matrix.Rotation(k * 2 * pi / 5, 4, 'Y'))
    mb.tube([(0, -depth, 0), (0, depth, 0)], [R * .2] * 2, 16, hub, M)


# ---------------------------------------------------------------- materials
FOG = (.017, .036, .082)


class NT:
    """Tiny node helper: n(type, inputs, **attributes) returns the first output."""

    def __init__(s, tree):
        s.t = tree

    def __call__(s, typ, inp=None, out=0, **kw):
        nd = s.t.nodes.new(typ)
        for k, v in kw.items():
            setattr(nd, k, v)
        for k, v in (inp or {}).items():
            if isinstance(v, bpy.types.NodeSocket):
                s.t.links.new(v, nd.inputs[k])
            else:
                nd.inputs[k].default_value = v
        return nd.outputs[out] if len(nd.outputs) else None

    def math(s, op, a, b=0.0, c=0.0):
        return s('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op)

    def smooth(s, x, a, b, to0=0.0, to1=1.0):
        return s('ShaderNodeMapRange', {'Value': x, 'From Min': a, 'From Max': b, 'To Min': to0, 'To Max': to1},
                 interpolation_type='SMOOTHSTEP')

    def mix(s, f, a, b):
        nd = s.t.nodes.new('ShaderNodeMix')
        nd.data_type = 'RGBA'
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket):
                s.t.links.new(v, nd.inputs[i])
            else:
                nd.inputs[i].default_value = (*v, 1) if hasattr(v, "__len__") and len(v) == 3 else v
        return nd.outputs[2]

    def noise(s, scale, detail=4, vec=None):
        i = {'Scale': scale, 'Detail': detail}
        if vec:
            i['Vector'] = vec
        return s('ShaderNodeTexNoise', i)


def material(name, build):
    """build(n) returns a shader; distance haze is mixed over it for camera rays."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    n = NT(m.node_tree)
    sh = build(n)
    d = n('ShaderNodeCameraData', out=1)
    f = n.math('SUBTRACT', 1.0, n.math('EXPONENT', n.math('DIVIDE', d, -210.0)))
    f = n.math('MULTIPLY', f, n('ShaderNodeLightPath'))
    e = n('ShaderNodeEmission', {'Color': (*FOG, 1), 'Strength': 1.0})
    n('ShaderNodeOutputMaterial', {'Surface': n('ShaderNodeMixShader', {0: f, 1: sh, 2: e})})
    return m


def bsdf(n, col, rough=.5, metal=0.0, bump=None, strength=.3, dist=.05, **extra):
    i = {'Base Color': (*col, 1) if isinstance(col, tuple) and len(col) == 3 else col, 'Roughness': rough, 'Metallic': metal}
    if bump:
        i['Normal'] = n('ShaderNodeBump', {'Height': bump, 'Strength': strength, 'Distance': dist})
    i.update(extra)
    return n('ShaderNodeBsdfPrincipled', i)


def obco(n):
    return n('ShaderNodeTexCoord', out=3)


def nz(n):
    return n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeNewGeometry', out=1)}, out=2)


def snow_shader(n):
    c = obco(n)
    b = n.math('ADD', n.noise(2.2, 5, c), n.math('MULTIPLY', n.noise(40, 2, c), .12))
    return bsdf(n, (.80, .84, .90), .75, 0, b, .45, .12)


FROST = []      # value nodes: how much snow lies on the owl (animated)


def metal(c1, c2, rough, patina=.5):
    def build(n):
        c = obco(n)
        isl = n('ShaderNodeNewGeometry', out=8)
        big = n.noise(1.3, 6, c)
        col = n.mix(isl, c1, c2)
        col = n.mix(n.math('MULTIPLY', n.smooth(big, .52, .72), patina), col, (.045, .13, .115))
        ro = n.math('ADD', rough, n.math('MULTIPLY', n.noise(7, 5, c), .22))
        met = bsdf(n, col, ro, 1.0, n.noise(16, 4, c), .12, .03)
        v = n.t.nodes.new('ShaderNodeValue')
        v.outputs[0].default_value = 1
        FROST.append(v.outputs[0])
        k = n.math('ADD', nz(n), n.math('MULTIPLY', n.math('SUBTRACT', n.noise(3.5, 5, c), .5), 1.0))
        k = n.math('MULTIPLY', n.smooth(k, .22, .42), v.outputs[0])
        return n('ShaderNodeMixShader', {0: k, 1: met, 2: snow_shader(n)})
    return build


def wood(n):
    c = obco(n)
    sx = n('ShaderNodeSeparateXYZ', {0: c}, out=2)
    plank = n.math('PINGPONG', sx, .14)
    grain = n.noise(5, 6, n('ShaderNodeMapping', {'Vector': c, 'Scale': (.5, .5, 7)}))
    col = n.mix(grain, (.035, .019, .011), (.13, .07, .038))
    return bsdf(n, col, .8, 0, n.math('ADD', n.smooth(plank, 0, .025), n.math('MULTIPLY', grain, .3)), .6, .03)


def stone(n):
    c = obco(n)
    d = n('ShaderNodeTexVoronoi', {'Vector': c, 'Scale': 2.2}, feature='DISTANCE_TO_EDGE')
    col = n.mix(n.noise(3, 5, c), (.07, .07, .075), (.24, .22, .20))
    return bsdf(n, n.mix(n.smooth(d, 0, .07), (.02, .02, .02), col), .9, 0, n.smooth(d, 0, .12), .7, .06)


def pane(n):
    """Lit window: some panes are dark, decided per house and per window."""
    r = n.math('ADD', n('ShaderNodeObjectInfo', out=5), n('ShaderNodeNewGeometry', out=8))
    r = n('ShaderNodeTexWhiteNoise', {'W': r}, noise_dimensions='1D')
    on = n.math('GREATER_THAN', r, .42)
    st = n.math('MULTIPLY', on, n.math('ADD', 1.6, n.math('MULTIPLY', r, 3.0)))
    g = n.noise(1.6, 2, obco(n))
    e = n('ShaderNodeEmission', {'Color': n.mix(g, (1, .30, .06, 1), (1, .55, .20, 1)), 'Strength': st})
    return n('ShaderNodeAddShader', {0: e, 1: bsdf(n, (.01, .012, .02), .1)})


def animated_glow(name, col, base=None):
    holder = []

    def build(n):
        v = n.t.nodes.new('ShaderNodeValue')
        holder.append(v.outputs[0])
        e = n('ShaderNodeEmission', {'Color': (*col, 1), 'Strength': v.outputs[0]})
        return n('ShaderNodeAddShader', {0: e, 1: bsdf(n, base or (.02, .015, .01), .3)})
    return material(name, build), holder[0]


def eye_shader(n):
    c = n('ShaderNodeVectorMath', {0: obco(n)}, operation='NORMALIZE')
    x, y, z = (n('ShaderNodeSeparateXYZ', {0: c}, out=i) for i in range(3))
    a = n.math('ARCCOSINE', n.math('MULTIPLY', y, -1.0))              # angle from the front of the eye
    q = n.math('ARCTAN2', z, x)
    teeth = n.math('MULTIPLY', n.math('SIGN', n.math('SINE', n.math('MULTIPLY', q, 14.0))), .035)
    iris = n.math('MULTIPLY', n.smooth(n.math('ADD', a, teeth), .45, .48), n.smooth(a, 1.12, 1.0))
    blades = n.math('ADD', .62, n.math('MULTIPLY', n.math('SINE', n.math('ADD', n.math('MULTIPLY', q, 36.0),
                                                                         n.math('MULTIPLY', a, 9.0))), .38))
    ring = n.smooth(n.math('ABSOLUTE', n.math('SUBTRACT', a, .74)), .02, .035)
    st = n.math('MULTIPLY', n.math('MULTIPLY', iris, blades), n.math('ADD', .25, n.math('MULTIPLY', ring, .75)))
    v = n.t.nodes.new('ShaderNodeValue')
    EYE.append(v.outputs[0])
    col = n.mix(n.smooth(a, .4, 1.05), (1, .46, .05, 1), (1, .15, .008, 1))
    e = n('ShaderNodeEmission', {'Color': col, 'Strength': n.math('MULTIPLY', st, v.outputs[0])})
    return n('ShaderNodeAddShader', {0: e, 1: bsdf(n, (.004, .003, .003), .3, **{'Specular IOR Level': 0.0})})


def ground_shader(n):
    c = obco(n)
    k = n.smooth(n.math('ADD', nz(n), n.math('MULTIPLY', n.math('SUBTRACT', n.noise(.06, 8, c), .5), .55)), .56, .72)
    rock = bsdf(n, n.mix(n.noise(.2, 8, c), (.02, .024, .032), (.10, .10, .115)), .95)
    return n('ShaderNodeMixShader', {0: k, 1: rock, 2: snow_shader(n)})


def pine_shader(n):
    k = n.smooth(n.math('ADD', nz(n), n.math('MULTIPLY', n.math('SUBTRACT', n.noise(1.6, 4, obco(n)), .5), 1.2)), .35, .6)
    return n('ShaderNodeMixShader', {0: k, 1: bsdf(n, (.012, .030, .022), .9), 2: bsdf(n, (.72, .78, .86), .8)})


EYE = []
SNOW = material("snow", snow_shader)
BRASS = material("brass", metal((.60, .39, .15), (.40, .23, .085), .27))
COPPER = material("copper", metal((.55, .20, .085), (.34, .11, .05), .26, .6))
STEEL = material("steel", metal((.16, .165, .18), (.09, .095, .11), .3, .1))
GEAR = material("gear", metal((.80, .50, .16), (.60, .30, .09), .2, .15))
WOOD, STONE, PANE = material("wood", wood), material("stone", stone), material("pane", pane)
ICE = material("ice", lambda n: bsdf(n, (.55, .70, .85), .12, 0, None))
GROUND, PINE = material("ground", ground_shader), material("pine", pine_shader)
EYEM = material("eye", eye_shader)
FURN, FURN_V = animated_glow("furnace", (1, .27, .045))
DORM, DORM_V = animated_glow("dormer pane", (1, .42, .11))
LAMP, LAMP_V = animated_glow("lamp", (1, .50, .16))
LAMP_V.default_value = 14

# ------------------------------------------------------------- architecture
HM = [WOOD, STONE, SNOW, PANE, ICE, DORM]


def window(mb, M, w=.95, h=1.25, mat=3):
    """Window in the XZ plane facing -Y: glowing pane, frame, mullions, snowy sill."""
    mb.box((0, -.02, 0), (w, .04, h), mat, M)
    for x in (-w / 2, w / 2):
        mb.box((x, -.07, 0), (.11, .16, h + .12), 0, M)
        mb.box((x * 1.62, -.05, 0), (w * .48, .07, h + .05), 0, M)
    for z in (-h / 2, h / 2):
        mb.box((0, -.07, z), (w + .12, .16, .11), 0, M)
    mb.box((0, -.06, 0), (.05, .08, h), 0, M)
    mb.box((0, -.06, h * .12), (w, .08, .05), 0, M)
    mb.box((0, -.15, -h / 2 - .1), (w * 1.3, .3, .08), 0, M)
    mb.ball((M @ V((0, -.17, -h / 2 - .05))), (w * .62, w * .62, .11) if abs(M[0][0]) > .5 else (.16, w * .62, .11), 2, 6)


def roof_top(H, R, d, y):
    return H + R * (1 - math.sqrt(y * y + .06) / (d / 2))


def house(w, d, H, R, seed, chim=True, dormers=()):
    rng = random.Random(seed)
    mb = MB()
    D, L = d + 1.5, w + 1.3                       # roof overhangs the walls
    slope = R / (d / 2)
    mb.box((0, 0, -1.2), (w + .16, d + .16, 4.0), 1)
    x, y = w / 2, d / 2
    mb.add([(-x, -y, .5), (x, -y, .5), (x, y, .5), (-x, y, .5), (-x, -y, H), (x, -y, H), (x, y, H), (-x, y, H),
            (-x, 0, H + R), (x, 0, H + R)],
           [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 9, 5), (3, 0, 4, 8, 7)], 0, False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.box((sx * x, sy * y, H / 2 + .4), (.32, .32, H - .5), 0)
    for sy in (-1, 1):                            # roof boards and rafters
        e = V((0, sy * D / 2, H + R - slope * D / 2))
        t = V((0, 0, H + R))
        mb.add([(sx * L / 2, p.y, p.z + o) for sx in (-1, 1) for p in (t, e) for o in (0, .2)],
               [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], 0, False)
        for k in range(int(L / 1.1)):
            px = -L / 2 + .4 + k * 1.1
            mb.tube([(px, sy * (y - .1), H - .1), (px, sy * D / 2 * .99, H + R - slope * D / 2 - .08)], [.08, .08], 6, 0)

    def snow(u, v):                               # thick, soft, sagging snow blanket
        a, b = u * 2 - 1, v * 2 - 1
        edge = ((1 - abs(a) ** 10) * (1 - abs(b) ** 14)) ** .5
        px, py = b * (L / 2 + .12), a * (D / 2 + .16)
        th = .40 + .16 * fbm(px * .35 + seed, py * .35, seed) + .05 * fbm(px * 1.4, py * 1.4, seed)
        return (px + .1 * fbm(py * .6, seed, 1), py, H + R - slope * math.sqrt(py * py + .10) + .16 + th * edge - .12 * (1 - edge))
    mb.grid(snow, 56, 44, 2)
    for sy in (-1, 1):                            # icicles
        for k in range(int(L * 3.2)):
            if rng.random() < .62:
                px, l = rng.uniform(-L / 2, L / 2), rng.uniform(.12, .62) * rng.random() + .1
                z = H + R - slope * D / 2 + .12
                mb.tube([(px, sy * (D / 2 + .04), z), (px, sy * (D / 2 + .04), z - l * .6), (px, sy * (D / 2 + .04), z - l)],
                        [.05, .028, .003], 5, 4)
    for sy in (-1, 1):
        R_ = Matrix.Rotation(0 if sy < 0 else pi, 4, 'Z')
        n = max(2, int(w / 2.4))
        for k in range(n):
            px = (k + .5) / n * w - w / 2
            for z in ([1.9, H - 1.0] if H > 4.4 else [H - 1.35]):
                window(mb, Matrix.Translation((px, sy * (y + .02), z)) @ R_)
    for sx in (-1, 1):
        R_ = Matrix.Rotation(sx * pi / 2, 4, 'Z')
        for py, z in ((-d * .23, H - 1.3), (d * .23, H - 1.3), (0, H + R * .33)):
            window(mb, Matrix.Translation((sx * (x + .02), py, z)) @ R_)
    if chim:
        cx, cy = rng.choice((-1, 1)) * w * .3, d * .17
        cz = H + R - slope * cy
        mb.box((cx, cy, cz + .5), (.9, .8, 2.2), 1)
        mb.box((cx, cy, cz + 1.62), (1.1, 1.0, .16), 1)
        mb.ball((cx, cy, cz + 1.72), (.58, .54, .26), 2, 8)
    for dx in dormers:                            # small gabled windows in the roof
        yf = -d * .37
        zb = H + R - slope * abs(yf) + .1
        mb.box((dx, yf + 1.0, zb + .55), (1.7, 2.0, 1.9), 0)
        window(mb, Matrix.Translation((dx, yf - .02, zb + .78)), .9, 1.05, 5)

        def dsnow(u, v, dx=dx, yf=yf, zb=zb):
            a, b = u * 2 - 1, v
            edge = ((1 - abs(a) ** 8) * (1 - (1 - b) ** 14)) ** .5
            return (dx + a * 1.2, yf - .42 + b * 2.7, zb + 2.35 - math.sqrt(a * a + .03) * .95 + .3 * edge + .05 * fbm(a + dx, b * 2))
        mb.grid(dsnow, 24, 16, 2)
        mb.add([(dx - .85, yf, zb + 1.4), (dx + .85, yf, zb + 1.4), (dx, yf, zb + 2.3)], [(0, 1, 2)], 0, False)
    return mb


OW, OD, OH, OR = 13.0, 8.4, 4.2, 4.0              # the owl's house; ridge at z = 8.2
hero_house = house(OW, OD, OH, OR, 3, False, (-4.7, 4.7)).obj("owl house", HM)
VAR = [house(9, 7, 4.7, 3.6, 11), house(7.5, 6.5, 4.0, 3.5, 12), house(10.5, 7.5, 5.2, 4.0, 13), house(6.5, 6, 3.6, 3.3, 14)]
VAR = [m.obj("house%d" % i, HM, loc=(0, 0, -500)).data for i, m in enumerate(VAR)]

# ---------------------------------------------------------- ground, mountains


def hgt(x, y):
    base = .16 * y if y < 6 else .96 + .15 * (y - 6)
    if y > 90:
        base += .16 * (y - 90)
    return base + 1.3 * fbm(x * .035, y * .035, 5) * clamp((abs(x) + abs(y) - 8) / 20) + .02 * abs(x)


g = MB()
g.grid(lambda u, v: (u * 280 - 140, v * 230 - 60, hgt(u * 280 - 140, v * 230 - 60)), 150, 130)
g.obj("ground", [GROUND])


def peak(u, v):
    x, y = u * 900 - 450, 130 + v * 420
    r = noise.ridged_multi_fractal(V((x * .0052 + 3.1, y * .0052, 2.0)), 1.0, 2.1, 7, 1.0, 2.0)
    return (x, y, 12 + ease(v, 0, .55) * (30 + 44 * r + 26 * fbm(x * .004, 9)) + 2.5 * fbm(x * .05, y * .05))


g = MB()
g.grid(peak, 300, 150)
g.obj("mountains", [GROUND])

placed = [(0, 0, 9)]


def put_house(x, y, i, rz, dz=0.0):
    placed.append((x, y, 6.6))
    inst("house", VAR[i], None, (x, y, hgt(x, y) + dz), (0, 0, rz), (1, 1, 1))


for a in [(-14.5, -11, 0, .22, 1.0), (13.5, -10.5, 1, -.25, .9), (-17, 3.5, 3, 1.45, .4), (17, 4, 2, 1.7, .2),
          (-12.5, 14.5, 1, .15), (13.5, 16.5, 0, -.2), (-25, 13, 2, .3), (27, 14, 1, 1.35), (-30, -2, 0, 1.4), (30, -3, 0, .2)]:
    put_house(*a)
for _ in range(900):
    x, y = U(-75, 75), U(16, 84)
    if abs(x) < 9 and y < 40 or any((x - p) ** 2 + (y - q) ** 2 < (r + 4.2) ** 2 for p, q, r in placed):
        continue
    if len(placed) > 58:
        break
    put_house(x, y, random.randrange(4), random.choice((0, pi / 2, 0)) + U(-.3, .3))

# church tower, a landmark on the slope behind
mb = MB()
mb.box((0, 0, 5), (4, 4, 14), 1)
for a in range(4):
    window(mb, Matrix.Rotation(a * pi / 2, 4, 'Z') @ Matrix.Translation((0, -2.02, 9.6)), 1.0, 2.0)
mb.add([(-2.5, -2.5, 12), (2.5, -2.5, 12), (2.5, 2.5, 12), (-2.5, 2.5, 12), (0, 0, 21)],
       [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)], 2, False)
mb.tube([(0, 0, 20.6), (0, 0, 22.6)], [.09, .05], 6, 0)
mb.box((0, 0, 21.9), (.8, .1, .1), 0)
mb.obj("church", HM, loc=(-19, 40, hgt(-19, 40)), rot=(0, 0, .3), bevel=.05)
placed.append((-19, 40, 6))

# pines
pines = []
for k in range(3):
    mb = MB()
    mb.tube([(0, 0, -1), (0, 0, 8)], [.22, .05], 6)
    for i in range(9):
        t = i / 9

        def skirt(u, v, t=t, i=i, k=k):
            q = u * 2 * pi
            r = (2.3 * (1 - t) + .25) * v * (1 + .28 * sin(q * 9 + i * 2) * v + .2 * fbm(cos(q) * 2 + i, sin(q) * 2, k))
            return (r * cos(q), r * sin(q), 1.0 + t * 7.4 + 1.25 * (1 - v) ** 1.2 - .25 * v * v)
        mb.grid(skirt, 36, 5)
    pines.append(mb.obj("pine%d" % k, [PINE], loc=(0, 0, -500)).data)
cnt = 0
while cnt < 420:
    x, y = U(-130, 130), U(8, 165)
    if random.random() > (y / 110) ** 1.2 + .12 or abs(x) < 11 and y < 30:
        continue
    if any((x - p) ** 2 + (y - q) ** 2 < (r - .6) ** 2 for p, q, r in placed):
        continue
    s = U(.75, 1.5)
    inst("pine", pines[cnt % 3], None, (x, y, hgt(x, y) - .3), (0, 0, U(0, 6)), (s, s, s * U(.95, 1.25)))
    cnt += 1


def light(name, typ, loc, col, energy, rot=(0, 0, 0), parent=None, **kw):
    L = bpy.data.lights.new(name, typ)
    L.color, L.energy = col, energy
    for k, v in kw.items():
        setattr(L, k, v)
    return inst(name, L, parent, loc, rot)


# street lanterns: small warm pools of light between the houses
mb = MB()
mb.tube([(0, 0, -.5), (0, 0, 3.0)], [.08, .06], 8, 0)
mb.box((0, 0, 3.3), (.3, .3, .45), 1)
for a in (-1, 1):
    for b in (-1, 1):
        mb.box((a * .18, b * .18, 3.3), (.04, .04, .55), 0)
mb.ball((0, 0, 3.62), (.32, .32, .17), 2, 6)
lant = mb.obj("lantern", [STEEL, LAMP, SNOW], loc=(0, 0, -500)).data
for x, y in [(-9.5, -7), (9.2, -6.5), (-9.3, 7.5), (9.5, 9), (-19, 9.5), (20, 10.5), (-8.5, 22), (8, 25), (-20, 27), (22, 28)]:
    z = hgt(x, y)
    inst("lantern", lant, None, (x, y, z))
    light("lantern light", 'POINT', (x, y - .1, z + 3.95), (1, .52, .20), 260, shadow_soft_size=.25)

# ------------------------------------------------------------------ the owl
# Local space: feet at z = 0 on the ridge, facing -Y. About 9.7 m tall.
OWL = empty("OWL", None, (0, 0, OH + OR + .42))
TORSO = empty("torso", OWL)
OM = [BRASS, COPPER, STEEL, GEAR, FURN]
PROF = [(.7, .9), (1.1, 1.75), (1.8, 2.4), (2.7, 2.8), (3.6, 2.88), (4.5, 2.66), (5.3, 2.2), (6.0, 1.65), (6.5, 1.3)]


def prof(z):
    for (a, ra), (b, rb) in zip(PROF, PROF[1:]):
        if z <= b:
            t = clamp((z - a) / (b - a))
            return ra + (rb - ra) * t
    return PROF[-1][1]


CH_Z, CH_R = 3.25, 1.22                          # chest porthole
mb = MB()
mb.grid(lambda u, v: (.96 * prof(.7 + v * 5.8) * cos(u * 2 * pi), .87 * prof(.7 + v * 5.8) * sin(u * 2 * pi), .7 + v * 5.8), 64, 30, 2)
rows = 15
for i in range(rows):
    z = 1.35 + (6.35 - 1.35) * i / (rows - 1)
    r = prof(z)
    n = max(14, int(2 * pi * r / .56))
    for k in range(n):
        a = 2 * pi * (k + .5 * (i % 2)) / n
        P = V((r * cos(a), .9 * r * sin(a), z))
        if P.y < 0 and (P.x ** 2 + (P.z - .32 - CH_Z) ** 2) < (CH_R + .22) ** 2:
            continue
        dr = (prof(z + .1) - prof(z - .1)) / .2
        nr = V((cos(a), sin(a) / .9, -dr)).normalized()
        side = V((-sin(a), cos(a), 0))
        down = nr.cross(side).normalized()
        if down.z > 0:
            down = -down
        mb.plate(P + nr * .03, side, down, nr, .74 * U(.95, 1.05), .82, .15 + U(-.02, .03), 0 if random.random() > .16 else 1)
body = mb.obj("body plates", OM, TORSO, solid=.03)

yc = -.9 * prof(CH_Z)                            # chest housing with the furnace behind the gears
mb = MB()
M = Matrix.Translation((0, yc - .22, CH_Z))
mb.torus(CH_R + .06, .16, 1, M)
mb.torus(CH_R - .1, .07, 0, M @ Matrix.Translation((0, -.1, 0)))
mb.grid(lambda u, v: ((CH_R + .05) * cos(u * 2 * pi), yc - .2 + v * .9, CH_Z + (CH_R + .05) * sin(u * 2 * pi)), 48, 2, 2)
for k in range(16):
    a = 2 * pi * k / 16
    mb.ball((( CH_R + .06) * cos(a), yc - .39, CH_Z + (CH_R + .06) * sin(a)), .06, 0, 5)
mb.grid(lambda u, v: (v * CH_R * cos(u * 2 * pi), yc + .02, CH_Z + v * CH_R * sin(u * 2 * pi)), 48, 2, 4)
mb.torus(1.72, .13, 1, Matrix.Translation((0, 0, 6.02)) @ Matrix.Rotation(pi / 2, 4, 'X'))
mb.obj("chest housing", OM, TORSO)
GEARS = []                                        # (object, turns per unit of clock time)
for gx, gz, R, T, dy, m in [(-.30, .22, .66, 20, -.20, 3), (.56, -.02, .36, 11, -.20, 1), (.12, -.66, .42, 13, -.27, 3),
                            (.42, .66, .34, 10, -.27, 2), (-.66, -.56, .36, 11, -.24, 1)]:
    mb = MB()
    gear(mb, R, T, .1, m, hub=2)
    GEARS.append((mb.obj("gear", OM, TORSO, (gx, yc + dy, CH_Z + gz), bevel=.008),
                  (1 if len(GEARS) in (0, 3) else -1) * 20 / T))
chest_light = light("furnace light", 'POINT', (0, yc - .75, CH_Z), (1, .36, .09), 0, parent=TORSO, shadow_soft_size=.5)

# legs and talons gripping the ridge
mb = MB()
for sx in (-1, 1):
    c = V((sx * 1.15, -.2, 0))
    mb.tube([c + V((0, .1, 1.7)), c + V((0, .05, .9)), c + V((0, 0, .35))], [.85, .62, .36], 20, 2)
    for i in range(3):
        for k in range(12):
            a = 2 * pi * (k + .5 * (i % 2)) / 12
            r = .42 + .17 * i
            nr = V((cos(a), sin(a), 0))
            mb.plate(c + nr * r + V((0, 0, .85 + i * .33)), V((-sin(a), cos(a), 0)), (0, 0, -1), nr, .36, .55, .08, i % 2)
    for q in (-.5, 0, .5, pi):                    # three toes forward, one back, curling over the ridge
        d = V((sin(q), -cos(q), 0))
        pts = [c + d * s + V((0, 0, h)) for s, h in ((0, .34), (.45, .42), (.85, .27), (1.2, -.08), (1.42, -.5))]
        mb.tube(pts, [.25, .24, .2, .17, .12], 12, 1)
        tip = [pts[-1] + d * s + V((0, 0, h)) for s, h in ((-.03, .12), (.1, -.15), (.1, -.42), (.0, -.66))]
        mb.tube(tip, [.13, .12, .07, .01], 10, 2)
        for s, h in ((.45, .42), (.85, .27), (1.2, -.08)):
            mb.ball(c + d * s + V((0, 0, h)), .265, 0, 7)
mb.obj("legs", OM, OWL, solid=0)

# head ---------------------------------------------------------------------
HEAD = empty("head", TORSO, (0, -.1, 7.25))
ha, hb, hc = 2.25, 1.85, 1.62
mb = MB()
mb.ball((0, 0, 0), (ha * .97, hb * .96, hc * .97), 2, 24)
for i in range(10):
    th = rad(48 + i * 13)
    n = max(8, int(2 * pi * sin(th) * 2.0 / .5))
    for k in range(n):
        ph = 2 * pi * (k + .5 * (i % 2)) / n
        P = V((ha * sin(th) * cos(ph), -hb * cos(th), hc * sin(th) * sin(ph)))
        nr = V((P.x / ha ** 2, P.y / hb ** 2, P.z / hc ** 2)).normalized()
        dn = V((ha * cos(th) * cos(ph), hb * sin(th), hc * cos(th) * sin(ph))).normalized()
        mb.plate(P + nr * .02, dn.cross(nr).normalized(), dn, nr, .62, .72, .13 + U(-.02, .02), 0 if random.random() > .14 else 1)
mb.obj("head plates", OM, HEAD, solid=.03)

LIDS, ER = [], .66
hard = MB()
for sx in (-1, 1):
    F = Matrix.Translation((sx * .98, -1.50, .12)) @ Matrix.Rotation(sx * rad(15), 4, 'Z')

    def dish(u, v):                               # fluted facial disc
        r, q = .55 + v * .72, u * 2 * pi
        fl = .035 * (abs(sin(q * 16)) - .5) * sin(v * pi)
        return (r * cos(q), -.12 - .38 * v ** 1.6 + .25 * max(0, v - .86) + fl, r * sin(q) * 1.03)
    hard.grid(dish, 128, 14, 0, True, F)
    hard.torus(1.27, .09, 1, F @ Matrix.Translation((0, -.45, 0)) @ Matrix.Diagonal((1, 1, 1.03, 1)))
    hard.torus(.74, .10, 2, F @ Matrix.Translation((0, -.34, 0)))
    hard.torus(.80, .045, 0, F @ Matrix.Translation((0, -.43, 0)))
    for k in range(12):
        a = 2 * pi * k / 12
        hard.ball(F @ V((1.27 * cos(a), -.55, 1.30 * sin(a))), .05, 0, 5)
    E = empty("eye", HEAD)
    E.matrix_local = F @ Matrix.Translation((0, -.22, 0))
    e = MB()
    e.ball((0, 0, 0), ER, 0, 24)
    e.obj("eyeball", [EYEM], E)

    def lid(a0, a1, r):
        def fn(u, v):                             # orange-peel slice around the X axis
            t, p = u * pi, rad(a0 + (a1 - a0) * v)
            lip = .035 * (1 if v in (0., 1.) else 0) + .045 * ((v * 5) % 1.0)   # overlapping slats
            return (cos(t) * r, -sin(t) * cos(p) * (r + lip), sin(t) * sin(p) * (r + lip))
        q = MB()
        q.grid(fn, 32, 40, 0)
        return q
    up = lid(-14, 100, ER + .045).obj("upper lid", [STEEL], E, solid=.03)
    lo = lid(-100, -13, ER + .03).obj("lower lid", [STEEL], E, solid=.03)
    LIDS.append((up, lo))
    # stern brow running from the beak into the ear tuft
    pts = [(sx * .10, -2.12, .28), (sx * .45, -2.22, .78), (sx * 1.05, -2.02, 1.26), (sx * 1.7, -1.45, 1.72), (sx * 2.15, -.85, 2.25)]
    hard.tube(pts, [.10, .19, .22, .19, .05], 12, 1, flat=.8)
    for k in range(6):                            # ear tuft: a fan of blades
        a = rad(14 + k * 9)
        d = V((sx * sin(a), .22 + .05 * k, cos(a))).normalized()
        s_ = V((sx * cos(a), 0, -sin(a)))
        hard.plate((sx * (1.05 + k * .15), -.75 + .06 * k, 1.12 - k * .07), s_, d, s_.cross(d).normalized() * (-1 if s_.cross(d).y > 0 else 1),
                   .46, 1.75 - abs(k - 2) * .22, .12, k % 2, .9)
# hooked beak
hard.tube([(0, -1.70, .12), (0, -2.08, -.05), (0, -2.34, -.36), (0, -2.38, -.76), (0, -2.24, -1.10)], [.24, .33, .30, .19, .015], 16, 2, flat=.8)
hard.tube([(0, -1.6, -.55), (0, -1.95, -.68), (0, -2.10, -.86)], [.28, .20, .03], 12, 2)
hard.obj("face", OM, HEAD, solid=.02)
eye_spots = []
for sx in (-1, 1):
    eye_spots.append(light("eye beam", 'SPOT', (sx * 1.15, -2.6, .12), (1, .55, .17), 0, (rad(-76), 0, sx * rad(5)), HEAD,
                           spot_size=rad(44), spot_blend=.7, shadow_soft_size=.3))
eye_glow = light("eye glow", 'POINT', (0, -3.0, .25), (1, .45, .10), 0, parent=HEAD, shadow_soft_size=.7)

for L_ in eye_spots + [eye_glow, chest_light]:
    L_.data.specular_factor = 0                   # these lamps light things but are never seen themselves
    L_.visible_camera = L_.visible_glossy = False

# wind-up key, showing over the right shoulder
d = V((.72, .25, .62)).normalized()
KEYP = empty("key pivot", TORSO, (1.9, 1.2, 5.0))
KEYP.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
mb = MB()
mb.tube([(0, 0, 0), (0, 0, 2.5)], [.17, .17], 14, 2)
mb.tube([(0, 0, 1.3), (0, 0, 1.6)], [.34, .34], 18, 1)
for sx in (-1, 1):
    mb.torus(.66, .15, 0, Matrix.Translation((sx * .74, 0, 2.95)), 40, 10)
mb.ball((0, 0, 2.75), .3, 0, 8)
KEY = mb.obj("wind-up key", OM, KEYP)

# wings: every feather is its own blade on its own pivot --------------------
WINGS, NF = [], 12
long_f = MB(); long_f.plate((0, 0, 0), (1, 0, 0), (0, 0, -1), (0, -1, 0), .92, 1.0, .10, 0, .6, 14, 8)
cov_f = MB(); cov_f.plate((0, 0, 0), (1, 0, 0), (0, 0, -1), (0, -1, 0), .82, 1.0, .12, 0, .5, 10, 8)
for mbx, nm in ((long_f, "primary"), (cov_f, "covert")):   # raised quill down the middle
    mbx.tube([(0, -.07, 0), (0, -.10, -.5), (0, -.14, -.95)], [.045, .035, .012], 8, 1)
fd = [long_f.obj("primary", [BRASS, STEEL], loc=(0, 0, -500)).data, cov_f.obj("covert", [COPPER, STEEL], loc=(0, 0, -500)).data,
      cov_f.obj("covert2", [BRASS, STEEL], loc=(0, 0, -500)).data]
for sx in (-1, 1):
    mir = empty("mirror", TORSO, (sx * 2.72, -.75, 5.15), scale=(sx, 1, 1))
    W = empty("wing", mir)
    fs = []
    for layer, (count, l0, l1) in enumerate(((NF, 3.5, 5.0), (NF, 2.0, 2.9), (NF - 1, 1.1, 1.5))):
        for i in range(count):
            t = i / (count - 1)
            o = inst("feather", fd[layer], W, scale=(1.0 - .08 * layer, 1, l0 + (l1 - l0) * sin(t * pi * .62)))
            o.modifiers.new("s", 'SOLIDIFY').thickness = .03
            fs.append((o, layer, t))
    mb = MB()
    mb.tube([(0, 0, 0), (1, 0, 0)], [.17, .11], 14, 0)
    arm = mb.obj("arm", [STEEL], W)
    mb = MB()                                     # shoulder: a gear under a domed cap
    gear(mb, .82, 18, .16, 3, hub=2)
    mb.ball((0, -.1, 0), (.5, .26, .5), 1, 12)
    mb.torus(.52, .06, 0, Matrix.Translation((0, -.1, 0)))
    cap = mb.obj("shoulder", OM, mir, (.12, -.28, .05), (0, 0, rad(38)), bevel=.01)
    WINGS.append((W, fs, arm, cap))


# ------------------------------------------------------------------- motion
def clock(f):                                     # clock time: ticks first, then runs smoothly
    if f < 28:
        return 0
    run = max(0, f - 62)
    return ratchet(f, 28, 66, 5) * .55 + (run * run / 60 if run < 30 else run - 15) * .034


def lid_open(f):
    o = .20 * ratchet(f, 66, 78, 2) + .80 * ratchet(f, 88, 104, 3)
    for b in (150, 212):                          # blinks
        o *= 1 - .95 * max(0, 1 - abs(f - b) / 4.5)
    return clamp(o, 0, 1.06)


def wing_open(f):
    return ratchet(f, 160, 206, 5) * .94 + .06 * ease(f, 200, 236)


for f in range(1, END + 2):
    c = clock(f)
    for g_, k in GEARS:
        key(g_, f, rotation_euler=(0, c * 1.7 * k, 0))
    key(KEY, f, rotation_euler=(0, 0, .35 - c * .55))
    lo_ = lid_open(f)
    for up, lo in LIDS:
        key(up, f, rotation_euler=(rad(-62) * lo_, 0, 0))
        key(lo, f, rotation_euler=(rad(38) * lo_, 0, 0))
    lift = ratchet(f, 98, 126, 4)
    shake = sin((f - 112) * 1.5) * math.exp(-((f - 119) / 5.5) ** 2) * 9
    yaw = 7 * (1 - lift) - 34 * ratchet(f, 130, 146, 3) + 62 * ratchet(f, 156, 178, 5) - 44 * ratchet(f, 188, 204, 4)
    roll = -4 * (1 - lift) + 13 * ratchet(f, 216, 230, 2)
    key(HEAD, f, rotation_euler=Euler((rad(27 * (1 - lift) - 3 * lift), rad(roll), rad(yaw + shake)), 'XYZ'),
        location=(0, -.35 + .25 * lift, 6.88 + .37 * lift))
    breath = .035 * sin(f * .11) * (1 - ease(f, 28, 60))
    key(TORSO, f, location=(0, 0, -.38 + breath + .38 * ratchet(f, 136, 158, 3)))
    glow = ease(f, 30, 92) * (1 + .12 * noise.noise(V((f * .23, 0, 0))))
    FURN_V.default_value = .004 + .75 * glow
    FURN_V.keyframe_insert("default_value", frame=f)
    key(chest_light.data, f, energy=70 * glow)
    eg = (.35 * ease(f, 64, 76) + .65 * ease(f, 88, 106)) * (1 + .5 * math.exp(-((f - 106) / 5) ** 2))
    EYE[0].default_value = .02 + 2.0 * eg
    EYE[0].keyframe_insert("default_value", frame=f)
    vis = eg * clamp(lo_ * 1.2)
    for s_ in eye_spots:
        key(s_.data, f, energy=3800 * vis)
    key(eye_glow.data, f, energy=130 * vis)
    for fr in FROST:                              # snow leaves the plates when it moves
        fr.default_value = 1 - .55 * ease(f, 108, 130) - .25 * ease(f, 160, 195)
        fr.keyframe_insert("default_value", frame=f)
    DORM_V.default_value = 4.5 * (clamp((f - 142) / 2) if f < 150 or f > 152 else .3)
    DORM_V.keyframe_insert("default_value", frame=f)

for f in list(range(1, 158, 156)) + list(range(158, END + 2)):
    o = wing_open(f)
    for W, fs, arm, cap in WINGS:
        key(W, f, rotation_euler=(rad(-4) * o, 0, rad(90 - 76 * o)))
        key(cap, f, rotation_euler=(0, -2.2 * o, rad(38 - 24 * o)))
        a = V((3.9, 0, 2.15))
        key(arm, f, rotation_euler=(0, -math.atan2(a.z, a.x) * o, 0), scale=(1.4 + (a.length - 1.4) * o, 1, 1))
        for ob, layer, t in fs:
            fold = V((t * 1.55, 0, .10 - .25 * t))
            u = V((a.x * t, 0, a.z * t + .25 * sin(t * pi)))
            p = fold.lerp(u, o)
            p.y = -.10 * layer - .028 * t * 11
            ang = (4 + 9 * t) * (1 - o) + (2 + 92 * t ** 1.15) * o
            key(ob, f, location=p, rotation_euler=(0, -rad(ang), 0))

# ------------------------------------------------------- snow on and off the owl
mb = MB()


def cap_fn(u, v):
    q, t = u * 2 * pi, v * rad(72)
    e = (1 - v ** 6) ** .5
    k = 1.06 + (.26 + .10 * fbm(cos(q) * v * 2, sin(q) * v * 2, 4)) * e
    wob = 1 + .16 * fbm(cos(q) * 1.4, sin(q) * 1.4, 8) * v
    return (ha * k * sin(t * wob) * cos(q), hb * k * sin(t * wob) * sin(q) + .25, hc * k * cos(t * wob))


mb.grid(cap_fn, 72, 22)
CAP = mb.obj("snow on head", [SNOW], HEAD)
for f in range(1, END + 2):
    s = ease(f, 111, 127)
    key(CAP, f, location=(.3 * s, 1.3 * s, -.25 * s), scale=(1 - .35 * s, 1 - .45 * s, max(.001, 1 - s)))
    if f == 128:
        CAP.hide_render = False
        CAP.keyframe_insert("hide_render", frame=f)
        CAP.hide_render = True
        CAP.keyframe_insert("hide_render", frame=f + 1)

lumps = []
for k in range(4):
    mb = MB()

    def lump(u, v, k=k):
        p = V((sin(v * pi) * cos(u * 2 * pi), sin(v * pi) * sin(u * 2 * pi), cos(v * pi)))
        return p * (1 + .55 * fbm(p.x * 1.3 + k * 5, p.y * 1.3, p.z * 1.3))
    mb.grid(lump, 14, 8)
    lumps.append(mb.obj("lump%d" % k, [SNOW], loc=(0, 0, -500)).data)


def roof_at(x, y):
    if abs(x) < OW / 2 + .7 and abs(y) < OD / 2 + .75:
        return OH + OR - (OR / (OD / 2)) * abs(y) + .55
    return hgt(x, y)


def off_owl(p, v, sz):
    """Keep a lump outside the owl's body and head: push it out and turn its speed along the surface."""
    q = p - OWL.location
    for z0, z1, rx, ry in ((.7, 6.2, None, None), (5.6, 9.0, 2.45, 2.45)):
        if not z0 < q.z < z1:
            continue
        if rx is None:
            rx = prof(q.z) + .22
            ry = .9 * rx + (.45 if q.y < 0 and abs(q.z - CH_Z) < 1.4 and abs(q.x) < 1.4 else 0)
        else:
            k = math.sqrt(max(0, 1 - ((q.z - 7.25) / 1.75) ** 2))
            rx, ry = rx * k, ry * k
        rx, ry = rx + sz, ry + sz
        e = math.hypot(q.x / rx, q.y / ry)
        if 1e-4 < e < 1:
            nr = V((q.x / rx ** 2, q.y / ry ** 2, 0)).normalized()
            q.x, q.y = q.x / e, q.y / e
            v = v + nr * (max(0, -v.dot(nr)) + .12)
    return q + OWL.location, v


def shed(n, f0, f1, src):
    """Snow thrown off: ballistic flight, then a slide down the roof."""
    for _ in range(n):
        b = int(U(f0, f1))
        p, v = src(b)
        sz = .045 + .28 * random.random() ** 2.0
        o = inst("falling snow", random.choice(lumps), None, p, (U(0, 6), U(0, 6), 0), (0, 0, 0))
        key(o, b - 1, scale=(0, 0, 0))
        key(o, b, scale=(sz, sz * U(.7, 1), sz * U(.6, 1)))
        spin = U(-.25, .25)
        for f in range(b, END + 2):
            key(o, f, location=p)
            if f % 4 == 0:
                key(o, f, rotation_euler=(spin * f, spin * f * .7, 0))
            v = v + V((0, 0, -9.8 / 24)) - v * (.012 + .004 / sz)
            p, v = off_owl(p + v / 24, v, sz)
            g_ = roof_at(p.x, p.y)
            if p.z < g_:
                p.z = g_
                on = abs(p.y) < OD / 2 + .75
                v = V((v.x * .6, (v.y + math.copysign(.16, p.y)) if on else 0, -.4 if on else 0))


ox, oz = OWL.location.x, OWL.location.z


def from_head(b):                                 # off the sides and back, never over the face
    a = rad(U(-22, 202))
    return V((2.2 * cos(a), 1.95 * sin(a), oz + 7.7 + U(-.3, .8))), V((cos(a) * U(.8, 3.4), sin(a) * U(.5, 2.4), U(-.2, 1.8)))


def from_wings(b):                                # from a point on a feather, where the wing is on frame b
    s, t, o = random.choice((-1, 1)), U(0, 1), clamp(wing_open(b))
    th, ang = rad(90 - 76 * o), rad((4 + 9 * t) * (1 - o) + (2 + 92 * t ** 1.15) * o)
    l = U(0, .75) * (3.5 + 1.5 * sin(t * pi * .62))
    ux = t * (1.55 * (1 - o) + 3.9 * o) + sin(ang) * l
    uz = (.10 - .25 * t) * (1 - o) + (2.15 * t + .25 * sin(t * pi)) * o - cos(ang) * l
    front = -.12 - .3 * t                         # just outside the outer face of the wing
    x, y = 2.72 + ux * cos(th) - front * sin(th), -.75 + ux * sin(th) + front * cos(th)
    return V((s * x, y, oz + 5.15 + uz)), V((s * U(.3, 2.0), U(-1.8, .3), U(-.4, 1.4)))


shed(190, 110, 128, from_head)
shed(330, 161, 205, from_wings)

random.seed(21)                                   # the snowfall stays the same if the thrown snow changes
# gentle snowfall: three sheets of flakes sinking at different speeds
for k in range(3):
    mb = MB()
    for _ in range(1500):
        p = V((U(-26, 26), U(-15, 34), U(2, 52)))
        r = U(.016, .036)
        mb.add([p + V(q) * r for q in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))],
               [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)])
    o = mb.obj("snowfall%d" % k, [SNOW])
    for f in range(1, END + 2, 8):
        key(o, f, location=(.9 * sin(f * .02 + k * 2) + f * .006, .5 * cos(f * .017 + k), -f / 24 * (1.0 + .3 * k)))

# ------------------------------------------------------------ light and sky


def aim(loc, to):
    return (V(to) - V(loc)).to_track_quat('-Z', 'Y').to_euler()


# main light: the moon, high on the left and slightly in front. Shadows: warm village light from below.
light("moon", 'SUN', (0, 0, 60), (.56, .72, 1.0), 1.5, aim((-30, -9, 21), (0, 0, 0)), angle=rad(1.2))
p = (15, 17, 25)
light("cold rim", 'AREA', p, (.45, .66, 1.0), 2600, aim(p, (0, 0, 14)), size=9)
p = (7, -15, 3.2)
light("village glow", 'AREA', p, (1, .47, .17), 170, aim(p, (0, 0, 12.5)), size=7)

W = bpy.data.worlds.new("night")
S.world = W
W.use_nodes = True
W.node_tree.nodes.clear()
n = NT(W.node_tree)
gen = n('ShaderNodeTexCoord')
z = n('ShaderNodeSeparateXYZ', {0: gen}, out=2)
sky = n.mix(n.smooth(z, .0, .55), FOG, (.004, .009, .028))
vor = n('ShaderNodeTexVoronoi', {'Vector': gen, 'Scale': 170.0})
pick = n('ShaderNodeSeparateColor', {0: n('ShaderNodeTexVoronoi', {'Vector': gen, 'Scale': 170.0}, out=1)})
star = n.math('MULTIPLY', n.smooth(vor, .13, .03), n.math('POWER', pick, 16.0))
star = n.math('MULTIPLY', star, n('ShaderNodeLightPath'))
bg = n('ShaderNodeBackground', {'Color': sky, 'Strength': 1.0})
st = n('ShaderNodeBackground', {'Color': (.8, .88, 1, 1), 'Strength': n.math('MULTIPLY', star, 2.2)})
n('ShaderNodeOutputWorld', {'Surface': n('ShaderNodeAddShader', {0: bg, 1: st})})

# ------------------------------------------------------------------- camera
cam = inst("camera", bpy.data.cameras.new("camera"))
cam.data.lens, cam.data.clip_end = 35, 1500
S.camera = cam
for f in range(1, END + 2):
    t = ease(f, 20, 232)
    loc = V((-5.6, -17.5, 11.6)).lerp(V((-8.6, -28.0, 9.3)), t)
    to = V((.1, -.6, 13.3)).lerp(V((.3, 0, 13.7)), t)
    to += V((.05 * sin(f * .045), 0, .04 * sin(f * .06)))
    key(cam, f, location=loc, rotation_euler=aim(loc, to))

# ---------------------------------------------------------- render settings
R = S.render
R.engine = 'CYCLES'
R.resolution_x, R.resolution_y = map(int, A.size.lower().split("x"))
R.image_settings.file_format = 'PNG'
R.use_motion_blur = not A.no_blur
R.motion_blur_shutter = .45
R.use_persistent_data = True
C = S.cycles
C.samples, C.use_denoising, C.adaptive_threshold = A.samples, True, .02
C.max_bounces, C.diffuse_bounces, C.glossy_bounces = 5, 2, 3
C.sample_clamp_indirect, C.caustics_reflective, C.caustics_refractive = 3.0, False, False
S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.view_settings.exposure = .75 + A.exposure
device = "CPU"
try:
    cp = bpy.context.preferences.addons['cycles'].preferences
    for typ in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try:
            cp.compute_device_type = typ
        except TypeError:
            continue
        cp.get_devices()
        if any(x.type == typ for x in cp.devices):
            for x in cp.devices:
                x.use = x.type == typ
            C.device, device = 'GPU', typ
            break
except Exception as e:
    print("GPU lookup failed, using the CPU:", e)
C.denoising_use_gpu = device != "CPU"   # added by us: clean the grain on the card

S.use_nodes = True                                # soft bloom around eyes and windows
B5 = bpy.app.version >= (5, 0, 0)                 # 5.0 moved the compositor and turned Glare settings into inputs
if B5:
    T = S.compositing_node_group = bpy.data.node_groups.new("Compositor", "CompositorNodeTree")
    T.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
else:
    T = S.node_tree
T.nodes.clear()
rl, gl, co = (T.nodes.new(x) for x in ('CompositorNodeRLayers', 'CompositorNodeGlare', 'NodeGroupOutput' if B5 else 'CompositorNodeComposite'))
if B5:
    gl.inputs['Type'].default_value = 'Bloom'
else:
    gl.glare_type = 'BLOOM'
for k, v in (('Threshold', 1.0), ('Strength', .15), ('Size', .55)):
    gl.inputs[k].default_value = v
T.links.new(rl.outputs['Image'], gl.inputs['Image'])
T.links.new(gl.outputs['Image'], co.inputs['Image'])

print("DEVICE", device, "| mesh faces", sum(len(m.polygons) for m in bpy.data.meshes), "| objects", len(S.objects))
if A.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save))
os.makedirs(A.out, exist_ok=True)
for f in ([int(q) for q in A.frames.split(",")] if A.frames else range(A.start, A.end + 1, A.step)):
    path = os.path.abspath(os.path.join(A.out, "%04d.png" % f))
    if os.path.exists(path) and not A.force:
        print("skip", f)
        continue
    t0 = time.time()
    S.frame_set(f)
    R.filepath = path
    bpy.ops.render.render(write_still=True)
    print("FRAME %d  %.1f s" % (f, time.time() - t0), flush=True)
