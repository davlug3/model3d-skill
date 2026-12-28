"""Helpers for headless Blender modeling. Z up, metres."""
import bpy, bmesh, math, os
from mathutils import Vector

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def meshes():
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]

def _link(name, me):
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o

def _select(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o

def apply(o):
    """Apply modifiers and transforms; curves become meshes."""
    _select(o)
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return bpy.context.active_object

def mesh(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = _link(name, me)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return o

def bevel(o, width, segments=2):
    m = o.modifiers.new("bevel", "BEVEL")
    m.width, m.segments, m.limit_method = width, segments, "ANGLE"
    return apply(o)

def box(name, size, loc=(0, 0, 0), bev=0.0, segments=2):
    x, y, z = (s / 2 for s in size)
    v = [(i, j, k) for i in (-x, x) for j in (-y, y) for k in (-z, z)]
    f = [(0,1,3,2), (4,6,7,5), (0,4,5,1), (2,3,7,6), (0,2,6,4), (1,5,7,3)]
    o = mesh(name, v, f); o.location = loc
    o = apply(o)
    return bevel(o, bev, segments) if bev else o

def lathe(name, profile, steps=32, smooth=True):
    """profile: [(radius, z), ...] revolved around Z. Radius 0 closes an end."""
    verts, rings, faces = [], [], []
    for r, z in profile:
        n = 1 if r <= 1e-6 else steps
        rings.append(list(range(len(verts), len(verts) + n)))
        verts += [(r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n), z) for i in range(n)]
    for a, b in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            q = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            q = list(dict.fromkeys(q))
            if len(q) > 2: faces.append(q)
    o = mesh(name, verts, faces)
    if smooth: shade(o)
    return o

def shade(o, angle=35):
    _select(o)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))

def tube(name, points, radius, sides=8, res=8):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.use_fill_caps = "3D", radius, True
    cu.bevel_resolution = max(0, (sides - 4) // 2); cu.resolution_u = res
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(points) - 1)
    for p, co in zip(sp.bezier_points, points):
        p.co = co; p.handle_left_type = p.handle_right_type = "AUTO"
    o = apply(_link(name, cu)); shade(o)
    return o

def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    return objs[0]

def material(o, color, rough=0.5, metal=0.0, noise=0.0, scale=12.0, name=None):
    """PBR material. noise 0..1 adds colour/roughness/bump variation (bake to export)."""
    m = bpy.data.materials.new(name or o.name + "_mat"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if noise:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 8
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        e = ramp.color_ramp.elements
        e[0].position, e[1].position = 0.3, 0.7
        e[0].color = (*[c*(1-noise) for c in color], 1)
        e[1].color = (*[min(1, c*(1+noise)) for c in color], 1)
        nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = noise; bump.inputs["Distance"].default_value = 0.002
        nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    o.data.materials.clear(); o.data.materials.append(m)
    return m

def unwrap(o, seams=False, margin=0.01):
    _select(o)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    if seams:
        bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=margin)
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(margin=margin)
    else:
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin)
    bpy.ops.object.mode_set(mode="OBJECT")

def bake(o, size=1024, high=None, ray=0.02, out="textures", samples=8):
    """Bake base colour, roughness, metallic, normal. high=[objs] bakes high->low."""
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = samples
    os.makedirs(out, exist_ok=True)
    if not o.data.uv_layers: unwrap(o)
    if not o.data.materials: material(o, (0.5, 0.5, 0.5))
    sources = high or [o]
    mats = {s.material for x in sources for s in x.material_slots if s.material}
    target_mats = [s.material for s in o.material_slots]
    images = {}
    for key in ("basecolor", "roughness", "metallic", "normal"):
        img = bpy.data.images.new(f"{o.name}_{key}", size, size, alpha=False)
        if key != "basecolor": img.colorspace_settings.name = "Non-Color"
        for m in target_mats:
            n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = img
            m.node_tree.nodes.active = n
        undo = []
        if key != "normal":   # route the value through emission
            socket = {"basecolor": "Base Color", "roughness": "Roughness", "metallic": "Metallic"}[key]
            for m in mats:
                nt = m.node_tree
                out_n = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
                b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
                em = nt.nodes.new("ShaderNodeEmission"); s = b.inputs[socket]
                if s.is_linked: nt.links.new(s.links[0].from_socket, em.inputs["Color"])
                else:
                    v = s.default_value
                    em.inputs["Color"].default_value = tuple(v) if socket == "Base Color" else (v, v, v, 1)
                nt.links.new(em.outputs[0], out_n.inputs["Surface"])
                undo.append((nt, b, out_n, em))
        _select(o)
        if high:
            for h in high: h.select_set(True)
        bpy.ops.object.bake(type="NORMAL" if key == "normal" else "EMIT", margin=8,
                            use_selected_to_active=bool(high), cage_extrusion=ray if high else 0)
        for nt, b, out_n, em in undo:
            nt.links.new(b.outputs[0], out_n.inputs["Surface"]); nt.nodes.remove(em)
        img.filepath_raw = os.path.abspath(f"{out}/{img.name}.png"); img.file_format = "PNG"; img.save()
        images[key] = img
    m = bpy.data.materials.new(o.name + "_baked"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    for key, img in images.items():
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
        if key == "normal":
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(t.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
        else:
            nt.links.new(t.outputs["Color"], b.inputs[{"basecolor": "Base Color",
                         "roughness": "Roughness", "metallic": "Metallic"}[key]])
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.material_index = 0
    if high:
        for h in high: bpy.data.objects.remove(h)

def report():
    total = 0
    for o in meshes():
        bm = bmesh.new(); bm.from_mesh(o.data)
        tris = len(bm.calc_loop_triangles()); total += tris
        print(f"{o.name}: tris={tris} open_or_nonmanifold_edges={sum(not e.is_manifold for e in bm.edges)} "
              f"loose_verts={sum(not v.link_faces for v in bm.verts)} uv={bool(o.data.uv_layers)} "
              f"size={tuple(round(d, 3) for d in o.dimensions)}")
        bm.free()
    print("TOTAL tris:", total)

def turntable(path="sheet.png", res=512, samples=16):
    """Contact sheet: front, side, back, top, 3/4, wireframe. Temporary objects are removed."""
    from PIL import Image, ImageDraw
    sc = bpy.context.scene; objs = meshes()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    mid = (lo + hi) / 2; r = (hi - lo).length / 2
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", r * 2.1
    cam.data.clip_start, cam.data.clip_end = r * 0.01, r * 20
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
    sun.data.energy = 3; sun.rotation_euler = (math.radians(45), 0, math.radians(30))
    world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
    bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.25, 0.27, 0.3, 1)
    sc.camera = cam; sc.render.engine = "CYCLES"; sc.cycles.samples = samples
    sc.render.resolution_x = sc.render.resolution_y = res
    views = [("front", (0,-1,0)), ("right", (1,0,0)), ("back", (0,1,0)),
             ("top", (0,-0.001,1)), ("3/4", (1,-1,0.7)), ("wire", (1,-1,0.7))]
    sheet = Image.new("RGB", (res*3, res*2))
    tmp = os.path.abspath(path + ".tmp.png"); wires = []
    for i, (label, d) in enumerate(views):
        if label == "wire":
            black = bpy.data.materials.new("wire"); black.use_nodes = True
            b = black.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0, 0, 0, 1)
            for o in objs:
                w = o.copy(); w.data = o.data.copy(); sc.collection.objects.link(w)
                w.data.materials.clear(); w.data.materials.append(black)
                md = w.modifiers.new("w", "WIREFRAME"); md.thickness = r * 0.004
                md.use_even_offset = False; wires.append(w)
        d = Vector(d).normalized()
        cam.location = mid + d * r * 5
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = tmp; bpy.ops.render.render(write_still=True)
        sheet.paste(Image.open(tmp).convert("RGB"), ((i % 3)*res, (i // 3)*res))
        ImageDraw.Draw(sheet).text(((i % 3)*res + 8, (i // 3)*res + 8), label, fill="white")
    sheet.save(path); os.remove(tmp)
    for o in wires + [cam, sun]: bpy.data.objects.remove(o)

def export(name, out=".", formats=("glb",)):
    os.makedirs(out, exist_ok=True); base = os.path.abspath(os.path.join(out, name))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=base + ".blend")
    if "glb" in formats: bpy.ops.export_scene.gltf(filepath=base + ".glb", export_format="GLB")
    if "fbx" in formats: bpy.ops.export_scene.fbx(filepath=base + ".fbx", path_mode="COPY", embed_textures=True)
    if "obj" in formats: bpy.ops.wm.obj_export(filepath=base + ".obj")
    if "stl" in formats: bpy.ops.wm.stl_export(filepath=base + ".stl")
    print("exported", base)
