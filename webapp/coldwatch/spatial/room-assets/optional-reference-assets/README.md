# Optional reference-based 3D assets

**Not placed in the monitored room.** These are independent reusable models of actual catalog products. LCP's published lab photo shows comparable glass-front storage and seating, but their presence and positions in the freezer room are not confirmed.

- [Machlab WCG-903560](https://machlab.com.my/wp-content/uploads/2022/01/Machlab-Wall-Cabinet-WCG-Glass-Swing-Door-Datasheet.pdf): 900 × 350 × 600 mm; reinforced adjustable shelf, two glazed swinging doors, 5 mm tempered glass. Blue custom powder-coat option visually matches the actual LCP genomics lab cabinet style; the supplier photo shows another finish.
- [ASIT CH040](https://esdfurniture.com/product/lab-stool-chair/): option B, 320 mm black molded grooved polyurethane seat, 400 mm stainless footring, selected 510 mm seat height within documented 440–570 mm range. Overall five-star base span estimated from catalog photograph because the manufacturer's 260 mm base label is ambiguous.

Editable .blend sources and individual Sculta component meshes can be regenerated:
```
blender -b --factory-startup --python ../generate_room_assets.py -- /owner-selected/output-directory wall-cupboard-wcg903560,stool-ch040
```

Runtime-ready GLBs, exact measured model dimensions, hashes and strict validation receipts are here. These optional models are excluded from the default four room assets and are not imported by the dashboard.
