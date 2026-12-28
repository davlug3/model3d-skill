# Spec format
Metres. Z is up. The model stands on z=0.

Top level: `name`, `style` (realistic | lowpoly), `size` [x,y,z] expected overall,
`materials`, `parts`, optional `texture_size`, `max_tris` {"lowpoly": n, "realistic": n}.

Material: `color` [r,g,b] 0-1, optional `rough`, `metal`, `noise` (surface variation), `scale`.

Every part: unique `name`, `shape`, `material`.
Optional: `at` [x,y,z], `rotate` [x,y,z] degrees, `bevel`, `mirror` "x"|"y",
`repeat` {"count": 3, "offset": [dx,dy,dz]}.

| shape | needs | `at` is |
|---|---|---|
| box | size [x,y,z] | centre |
| cylinder (upright) | radius, height | centre |
| sphere | radius | centre |
| lathe | profile [[radius,z],...] outside then inside | offset of the profile |
| tube | points [[x,y,z],...], radius | offset of the points |
| mesh | verts, faces | offset of the verts |

Example: `examples/mug.json`.
