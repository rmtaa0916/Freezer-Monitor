# Optional reference-based 3D assets

**Not placed in the monitored room.** These are independent reusable models of actual catalog products. LCP's published lab photo shows comparable glass-front storage and seating, but their presence and positions in the freezer room are not confirmed.

- [Machlab WCG-903560](https://machlab.com.my/wp-content/uploads/2022/01/Machlab-Wall-Cabinet-WCG-Glass-Swing-Door-Datasheet.pdf): 900 × 350 × 600 mm; reinforced adjustable shelf, two glazed swinging doors, 5 mm tempered glass. Blue custom powder-coat option visually matches the actual LCP genomics lab cabinet style; the supplier photo shows another finish.
- [ASIT CH040](https://esdfurniture.com/product/lab-stool-chair/): option B, 320 mm black molded grooved polyurethane seat, 400 mm stainless footring, selected 510 mm seat height within documented 440–570 mm range. Overall five-star base span estimated from catalog photograph because the manufacturer's 260 mm base label is ambiguous.

Editable .blend sources and individual Sculta component meshes can be regenerated:
```
blender -b --factory-startup --python ../generate_room_assets.py -- /owner-selected/output-directory wall-cupboard-wcg903560,stool-ch040
```

Runtime-ready GLBs, exact measured model dimensions, hashes and strict validation receipts are here. These optional models are excluded from the default four room assets and are not imported by the dashboard.

### Sculta-native refinement (preferred)
The current GLBs are authored entirely with Sculta-Pipe, not imported from Blender. Use Sculta 0.4.7:
```
sculta eval --strict --scene --unit mm --out stool-ch040.glb --render stool-ch040.png --size 1536 --view quad stool-ch040.sculta
sculta eval --strict --scene --unit mm --out wall-cupboard-wcg903560.glb --render wall-cupboard-wcg903560.png --size 1536 --view quad wall-cupboard-wcg903560.sculta
```
Both finished with zero strict warnings. Cabinet: continuous cutout door panels, separate 5 mm transmissive panes, reinforced shelf and actual pull/hinge geometry. Stool: rounded grooved seat, curved chrome legs, four dark foot-ring supports, individual dual wheels and rounded caster shells. No unreadable label text was invented. Measured body depth 350 mm excluding the cabinet handles; geometry including handles 376 mm. Seat height 509.88 mm, and base span is reference-estimated. The prior Blender-authored variant is preserved in repository history; the current optional models and source are Sculta-only.
