"""usage: build.py spec.json [--check] [--style lowpoly|realistic]
Builds a JSON spec, validates it, then textures, renders and exports."""
import argparse, json, math, os, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SHAPES = {"box": ["size"], "cylinder": ["radius", "height"], "sphere": ["radius"],
          "lathe": ["profile"], "tube": ["points", "radius"], "mesh": ["verts", "faces"]}
COMMON = {"name", "shape", "material", "at", "rotate", "bevel", "mirror", "repeat"}

def check_spec(s):
    e = []
    if not s.get("name"): e.append("add \"name\" at the top level")
    if not s.get("parts"): e.append("add a non-empty \"parts\" list")
    mats = s.get("materials", {})
    for k, m in mats.items():
        c = m.get("color")
        if not (isinstance(c, list) and len(c) == 3 and all(0 <= v <= 1 for v in c)):
            e.append(f"material {k}: \"color\" must be 3 numbers from 0 to 1")
    seen = set()
    for i, p in enumerate(s.get("parts", [])):
        n = p.get("name") or f"#{i}"
        if n in seen: e.append(f"part {n}: names must be unique")
        seen.add(n)
        sh = p.get("shape")
        if sh not in SHAPES:
            e.append(f"part {n}: \"shape\" must be one of {list(SHAPES)}"); continue
        e += [f"part {n}: add \"{k}\"" for k in SHAPES[sh] if k not in p]
        e += [f"part {n}: remove unknown key \"{k}\"" for k in p if k not in COMMON | set(SHAPES[sh])]
        if p.get("material") not in mats: e.append(f"part {n}: \"material\" must be one of {list(mats)}")
        if p.get("mirror") not in (None, "x", "y"): e.append(f"part {n}: \"mirror\" must be \"x\" or \"y\"")
    return e

def make(m3, p, low):
    sh, n = p["shape"], p["name"]
    sides = 10 if low else 48
    bev = 0 if low else p.get("bevel", 0.002)
    if sh == "box":
        o = m3.box(n, p["size"], bev=min(bev, min(p["size"]) * 0.3))
    elif sh == "cylinder":
        r, h = p["radius"], p["height"] / 2
        o = m3.lathe(n, [(0, -h), (r, -h), (r, h), (0, h)], steps=sides)
        if bev: o = m3.bevel(o, min(bev, r * 0.3, h * 0.6))
    elif sh == "sphere":
        r, k = p["radius"], sides // 2
        o = m3.lathe(n, [(r*math.sin(math.pi*i/k), -r*math.cos(math.pi*i/k)) for i in range(k+1)], steps=sides)
    elif sh == "lathe":
        o = m3.lathe(n, p["profile"], steps=sides)
    elif sh == "tube":
        o = m3.tube(n, p["points"], p["radius"], sides=6 if low else 12, res=3 if low else 8)
    else:
        o = m3.mesh(n, p["verts"], p["faces"])
    o.location = p.get("at", (0, 0, 0))
    o.rotation_euler = [math.radians(a) for a in p.get("rotate", (0, 0, 0))]
    return m3.apply(o)

def copies(m3, bpy, o, p):
    out = [o]
    rep = p.get("repeat")
    if rep:
        for i in range(1, rep["count"]):
            c = o.copy(); c.data = o.data.copy(); c.name = f"{p['name']}_{i+1}"
            bpy.context.collection.objects.link(c)
            c.location = [v * i for v in rep["offset"]]
            out.append(m3.apply(c))
    if p.get("mirror"):
        axis = "xy".index(p["mirror"])
        for s in list(out):
            c = s.copy(); c.data = s.data.copy(); c.name = s.name + "_mirror"
            bpy.context.collection.objects.link(c)
            for v in c.data.vertices: v.co[axis] *= -1
            c.data.flip_normals()
            out.append(c)
    return out

def check_model(spec, objs):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    errors = []
    data = []
    for o in objs:
        v = [x.co.copy() for x in o.data.vertices]
        data.append((o.name, v, BVHTree.FromPolygons(v, [list(f.vertices) for f in o.data.polygons])))
    def inside(p, bvh):
        for d in ((0.577, 0.611, 0.542), (-0.301, 0.447, -0.842)):
            d, q, hits = Vector(d).normalized(), p, 0
            while hits < 100:
                hit = bvh.ray_cast(q, d)[0]
                if hit is None: break
                hits += 1; q = hit + d * 1e-5
            if hits % 2 == 0: return False
        return True
    def gap(a, b):
        """(distance, vector that moves a onto b)"""
        if a[2].overlap(b[2]): return 0, None
        best = (1e9, None)
        for src, dst, sign in ((a, b, 1), (b, a, -1)):
            for v in src[1]:
                co, _, _, d = dst[2].find_nearest(v)
                if inside(v, dst[2]): return 0, None
                if d < best[0]: best = (d, (co - v) * sign)
        return best
    group, todo = {0}, [0]
    while todo:
        i = todo.pop()
        for j in range(len(data)):
            if j not in group and gap(data[j], data[i])[0] <= 0.0005:
                group.add(j); todo.append(j)
    for j in range(len(data)):
        if j not in group:
            d, vec = min((gap(data[j], data[i]) for i in group), key=lambda g: g[0])
            move = [round(c * 1.05, 4) for c in vec]
            errors.append(f"{data[j][0]} floats {d*1000:.1f} mm from the model: add {move} to its \"at\"")
    pts = [v for _, vs, _ in data for v in vs]
    lo = [min(p[i] for p in pts) for i in range(3)]
    size = [max(p[i] for p in pts) - lo[i] for i in range(3)]
    if abs(lo[2]) > 0.002:
        errors.append(f"lowest point is z={lo[2]:.4f}: add {-lo[2]:.4f} to the z of every \"at\"")
    for i, want in enumerate(spec.get("size", [])):
        if abs(size[i] - want) > 0.1 * want:
            errors.append(f"{'xyz'[i]} size is {size[i]:.3f} m, expected {want} m")
    return errors, [round(s, 3) for s in size]

def run(a, say):
    with open(a.spec) as f: spec = json.load(f)
    errors = check_spec(spec)
    if errors: return errors
    import bpy, m3
    style = a.style or spec.get("style", "realistic")
    low = style == "lowpoly"
    m3.reset()
    mats, objs = {}, []
    for p in spec["parts"]:
        made = copies(m3, bpy, make(m3, p, low), p)
        key = p["material"]
        if key not in mats:
            d = spec["materials"][key]
            mats[key] = m3.material(made[0], d["color"], d.get("rough", 0.5), d.get("metal", 0),
                                    0 if low else d.get("noise", 0), d.get("scale", 12), name=key)
        for o in made:
            o.data.materials.clear(); o.data.materials.append(mats[key])
        objs += made
    errors, size = check_model(spec, objs)
    tris = 0
    for o in objs:
        o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
    budget = spec.get("max_tris", {}).get(style, 8000 if low else 150000)
    if tris > budget: errors.append(f"{tris} triangles exceeds {budget}: use fewer parts or repeats")
    say(f"style={style} parts={len(objs)} tris={tris} size={size}")
    if errors or a.check: return errors
    out = os.path.join(os.path.dirname(os.path.abspath(a.spec)), style)
    os.makedirs(out, exist_ok=True)
    o = m3.join(objs, spec["name"])
    m3.unwrap(o)
    if not low: m3.bake(o, size=spec.get("texture_size", 1024), out=out + "/textures")
    m3.turntable(out + "/sheet.png", res=384)
    m3.export(spec["name"], out=out)
    say(f"LOOK AT: {out}/sheet.png\nMODEL: {out}/{spec['name']}.glb")
    return []

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("--check", action="store_true")
    ap.add_argument("--style", choices=["lowpoly", "realistic"])
    a = ap.parse_args()
    log = os.path.abspath(a.spec) + ".log"
    real = os.dup(1)
    say = lambda t: os.write(real, (t + "\n").encode())
    with open(log, "w") as f:                 # Blender's chatter goes to the log
        os.dup2(f.fileno(), 1); os.dup2(f.fileno(), 2)
        try:
            errors = run(a, say)
        except Exception as ex:
            traceback.print_exc()
            errors = [f"{type(ex).__name__}: {ex} (details in {log})"]
        sys.stdout.flush()
    for e in errors[:8]: say("FIX: " + e)
    say("FAILED" if errors else "OK")
    os._exit(1 if errors else 0)
