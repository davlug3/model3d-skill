# UVs and textures
1. Low-poly flat style: `m3.material(obj, color)` only. Done; no bake needed.
2. Textured: `m3.unwrap(obj)` (Smart UV). For cylinders and organic shapes mark seams
   where a modeler would (underside, back, inner edges) and pass `seams=True`.
3. Build procedural node materials (noise for roughness variation, wear on edges, dirt
   in cavities, grain for wood, brushed streaks for metal). Never one flat value on a realistic surface.
4. glTF cannot carry procedural nodes: `m3.bake(obj, size=2048)` turns them into
   base colour, roughness, metallic and normal images and rewires the material.
5. Several parts: join them before unwrapping so they share one atlas.
6. Check the sheet for stretching, visible seams and black bake patches (raise `ray` in bake).
