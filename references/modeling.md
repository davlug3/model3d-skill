# Pick the technique a modeler would
| Shape | Technique |
|---|---|
| Round/turned (cup, bottle, wheel, vase) | `m3.lathe(profile)`; profile goes outer then inner for wall thickness |
| Boxy (furniture, devices) | `m3.box()` with bevel; inset/extrude in bmesh for panels |
| Tubes, cables, handles, frames | `m3.tube(points, radius)` |
| Symmetric (vehicle, creature) | model half, Mirror modifier |
| Repeats (teeth, keys, bolts, slats) | loop with linked copies or Array |
| Flat outline (blade, logo plate) | bmesh face from traced points, extrude, bevel |
| Organic | Skin or metaballs -> voxel Remesh -> Smooth; low-poly by hand-placed cross-section rings |
| Holes/cuts | Boolean (exact), then check the mesh and apply |

- Big forms, then medium, then small. Never detail before proportions match.
- Edge loops follow form; prefer quads; no n-gons on curved surfaces.
- Bevel every hard edge in realistic work; razor edges look fake.
- Spend polygons on the silhouette; put fine detail in normal maps.
- Measure from orthographic refs: convert pixel ratios to metres.
