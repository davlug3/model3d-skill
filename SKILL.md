---
name: model3d
description: Use when someone asks for a 3D model, game asset, mesh, GLB/GLTF/FBX/OBJ/blend file, low-poly or realistic model of any object, or to turn a photo or idea into 3D, including UV mapping and texturing.
---

# model3d: reference-driven 3D modeling in Blender

Deliver a real model file, built the way a human modeler works: study references,
block out, refine, unwrap, texture, check renders, export.

## Where commands run
- Chat with davlug3/local-commander: `list_devices`, then `run_shell_command`.
  Use `mode: "background"` for setup, renders and bakes; poll `get_shell_job_status`.
  Look at images with `read_image` (host needs `--image-root` set to the work folder).
- Agent with its own shell (Claude Code, opencode): run the same commands directly.
- Neither: say you cannot produce a model here. Never describe a file you did not make.

## Setup (once)
Put this skill folder on the host, then `bash scripts/setup.sh`. Python is then
`$HOME/.model3d/bin/python`. Work in `$HOME/model3d-out/<object>/`.
Write files with `cat > file <<'EOF'` (command limit 65,536 chars; output is truncated near 16,000).

## Default path: JSON spec (use this first)
Do not write Blender code. Read `references/spec.md`, then:
1. Gather references and real dimensions (step 2 below).
2. Write `spec.json`, starting from `examples/mug.json`.
3. `$HOME/.model3d/bin/python <skill>/scripts/build.py spec.json --check`
4. Apply every `FIX:` line, then check again. After 5 failed tries, show the user the errors.
5. Run without `--check` (background mode). Look at `sheet.png`, compare with references,
   edit the spec, rebuild. At least 2 rounds.
6. Low-poly version of the same spec: add `--style lowpoly`.

If you cannot see images, ask the user to review `sheet.png`. If you cannot search, ask for
reference photos and dimensions. If you cannot run commands, give the user `spec.json` and the command.
`OK` means the geometry passed checks, not that it looks right.

Write a custom `build.py` (below) only when the spec shapes cannot express the object.

## Workflow (custom scripts)
1. **Brief.** Object, style (low-poly / realistic / both), use (game, render, print), size.
   Ask only if the object is ambiguous. Default: both, game use, real-world metres.
2. **References.** Search for front, side, back, top, material close-ups and real dimensions.
   Download to `refs/` and LOOK at each with `read_image`. Without a search tool, query
   Wikimedia Commons:
   `curl -sG https://commons.wikimedia.org/w/api.php -d action=query -d generator=search -d gsrnamespace=6 --data-urlencode gsrsearch="OBJECT" -d prop=imageinfo -d iiprop=url -d iiurlwidth=1024 -d format=json`
   References guide shape only. Do not paste downloaded photos into textures unless their licence allows it.
3. **Spec** (`spec.md`): overall dimensions; every part with size, position, primitive
   technique, material; what is visible only in one view; anything guessed.
4. **Blockout.** Primitives at correct proportions. Render, compare side by side with refs, fix.
5. **Detail** part by part. See `references/modeling.md`. Real bevels, thickness, seams,
   separate parts where the real object has them.
6. **UVs and textures.** See `references/texturing.md`.
7. **QA loop.** `m3.turntable()` then `m3.report()`. Read the sheet. Name three specific
   differences from the references, fix them, render again. At least 2 rounds, at most 6.
8. **Export** with `m3.export()`: `.glb` plus `.blend` (FBX/OBJ/STL if asked).

## Script rules
- One `build.py` per object that rebuilds everything from empty. Edit and rerun; never patch a .blend by hand.
- Import helpers: `sys.path.insert(0, "<skill>/scripts"); import m3`.
- Names are meaningful (`leg_front_left`), origin at base centre, Z up, transforms applied.
- Parts must touch or intersect. No floating geometry.

## Budgets (triangles, adjust to the brief)
| Style | Prop | Complex object | Texture |
|---|---|---|---|
| low-poly | 100–1,500 | 1,500–8,000 | flat colours or 512–1024 px |
| realistic | 5k–30k | 30k–150k | 2048–4096 px PBR |

For "both": build the high-detail model, build a clean low-poly by hand (not Decimate),
then `m3.bake(low, high=[...])` to carry detail across.

## Finishing report
Files and paths, triangle count, texture size, the final render sheet, and plainly
what differs from the references. Faces, hands, animals, hair and cloth are much
weaker than hard-surface objects in scripted modeling: say so BEFORE starting, and offer
a stylised version or an image-to-3D tool as a base mesh to clean up here.
