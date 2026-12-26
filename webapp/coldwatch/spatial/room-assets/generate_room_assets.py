"""Coldwatch room asset source. Blender 4.3+; manufacturer reference dimensions in metres; actual room fit remains provisional.
Run in a fresh, headless Blender instance, never an existing editing session.
Exports editable BLEND, GLB and individual-component OBJ/Sculta assembly. No network or deployment.
"""
import bpy, math, json, os, sys
from pathlib import Path
from mathutils import Vector

args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
if len(args) not in (1,2):
    raise SystemExit("Pass output directory and optional comma-separated asset selection after --")
OUT=Path(args[0]).resolve()
OUT.mkdir(parents=True,exist_ok=True)

# Three.js world is Y-up, front +Z; Blender's glTF export maps (x,-z,y) back to (x,y,z).
def bv(v): return Vector((v[0],-v[2],v[1]))
def clear():
    # A fresh scene also clears orphaned datablocks, retaining exact material names.
    bpy.ops.wm.read_factory_settings(use_empty=True)

PALETTE={
 "paint":((0.67,0.72,0.70),0.52,0.04),
 "steel":((0.56,0.61,0.63),0.30,0.82),
 "shadow":((0.105,0.134,0.145),0.72,0.05),
 "door":((0.42,0.50,0.54),0.55,0.10),
 "frame":((0.25,0.34,0.39),0.43,0.25),
 "glass":((0.43,0.60,0.64),0.28,0.12),
 "gasket":((0.085,0.12,0.14),0.76,0.0),
 "diffuser":((0.89,0.93,0.91),0.41,0.0),
 "utility":((0.80,0.83,0.80),0.55,0.03),
 "cabinet_blue":((0.011,0.063,0.30),0.49,0.06),
 "door_blue":((0.008,0.125,0.43),0.47,0.06),
 "phenolic":((0.008,0.011,0.016),0.40,0.01),
 "mirror":((0.72,0.75,0.78),0.16,0.92),
 "clear_glass":((0.60,0.74,0.76),0.11,0.03),
 "rubber":((0.018,0.022,0.025),0.62,0.0),
}
M={}
def material(name):
    if name in M: return M[name]
    rgb,rough,metal=PALETTE[name]
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(*rgb,1)
    bs.inputs["Roughness"].default_value=rough
    bs.inputs["Metallic"].default_value=metal
    if name=="diffuser":
        bs.inputs["Emission Color"].default_value=(*rgb,1)
        bs.inputs["Emission Strength"].default_value=0.42
    if name=="clear_glass":
        bs.inputs["Alpha"].default_value=.27
        m.surface_render_method="DITHERED"
    m.diffuse_color=(*rgb,1)
    M[name]=m
    return m
def finish(o,name,mat,bevel=0.0):
    o.name=name
    o.data.materials.append(material(mat))
    if bevel:
        b=o.modifiers.new("manufactured edge radius","BEVEL")
        b.width=bevel;b.segments=3;b.harden_normals=True;b.limit_method='ANGLE'
        n=o.modifiers.new("weighted surface normals","WEIGHTED_NORMAL");n.keep_sharp=True
    return o
def box(name,s,p,m,bevel=.003):
    bpy.ops.mesh.primitive_cube_add(size=1,location=bv(p))
    o=bpy.context.object;o.dimensions=(s[0],s[2],s[1])
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,name,m,min(bevel,min(s)*.22))
def cyl(name,r,a,b,m,segments=20):
    av,bv_=bv(a),bv(b);delta=bv_-av
    bpy.ops.mesh.primitive_cylinder_add(vertices=segments,radius=r,depth=delta.length,location=(av+bv_)/2)
    o=bpy.context.object;o.rotation_mode='QUATERNION';o.rotation_quaternion=delta.to_track_quat('Z','Y')
    for f in o.data.polygons:
        if len(f.vertices)==4: f.use_smooth=True
    return finish(o,name,m)
def bar_handle(name,x,y,z,width,height=.035):
    # Continuous rounded U grip with two standoffs. Geometry, not painted handles.
    left=x-width/2;right=x+width/2
    pts=[(left,y,z),(left,y,z+.023),(left+.006,y,z+.033),(left+.016,y,z+.039),
         (right-.016,y,z+.039),(right-.006,y,z+.033),(right,y,z+.023),(right,y,z)]
    c=bpy.data.curves.new(name,"CURVE");c.dimensions="3D";c.resolution_u=1;c.bevel_depth=height/5;c.bevel_resolution=3;c.use_fill_caps=True
    sp=c.splines.new('POLY');sp.points.add(len(pts)-1)
    for p,co in zip(sp.points,pts): p.co=(*bv(co),1.0)
    ob=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=ob;ob.select_set(True)
    bpy.ops.object.convert(target='MESH');ob=bpy.context.object;finish(ob,name,"steel")
    for f in ob.data.polygons:f.use_smooth=True
    return ob
def screw(name,x,y,z,r=.006):
    cyl(name,r,(x,y,z-.001),(x,y,z+.002),"steel",12)
# Reference-backed revision. Dimensions documented by the named products; where
# their fit to the actual freezer room is unknown, positions remain provisional.
def rounded_panel(name,w,h,t,p,r,mat):
    # Rounded rectangle extruded through the glazing depth; genuine mesh, not decal.
    pts=[]
    for cx,cy,a in ((w/2-r,-h/2+r,-90),(w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180)):
        for i in range(7):
            q=math.radians(a+90*i/6)
            pts.append((cx+r*math.cos(q),cy+r*math.sin(q)))
    n=len(pts);verts=[bv((p[0]+x,p[1]+y,p[2]+z)) for z in (-t/2,t/2) for x,y in pts]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o)
    return finish(o,name,mat)

def workstation():
    # Photo 2 in LCP published article: blue faces, white case, black worktop.
    # VitalLab modular wall-bench catalog, 600 mm depth and 850 mm height, length configurable.
    # 1200-mm length is a selected modular configuration; not measured on site.
    box("black phenolic worktop, nominal 20 mm",(1.20,.020,.60),(0,.840,0),"phenolic",.003)
    for x in (-.554,.554):
        box("powder-coated outer case panel",(.020,.70,.545),(x,.445,-.025),"paint",.002)
    box("cabinet back",(1.09,.70,.016),(0,.445,-.288),"paint",.002)
    box("white cabinet bottom",(1.09,.022,.545),(0,.105,-.025),"paint",.002)
    box("centre cabinet partition",(.018,.70,.545),(-.132,.445,-.025),"paint",.002)
    box("upper white steel rail",(1.09,.045,.54),(0,.796,-.025),"paint",.002)
    box("inset black toe space",(1.04,.070,.46),(0,.048,-.052),"shadow",.002)
    for x in (-.51,.51):
        for z in (-.24,.20):
            cyl("round leveling foot",.023,(x,.005,z),(x,.044,z),"shadow",16)
            cyl("foot spindle",.009,(x,.044,z),(x,.095,z),"steel",16)
    # One drawer stack and one double-door module visible in the VitalLab catalog
    # family; this is its 1.2m configurable wall-bench layout, not an LCP serial/model claim.
    for y,h in ((.701,.145),(.514,.208),(.267,.268)):
        box("blue powder-coated drawer front",(.382,h,.020),(-.335,y,.252),"cabinet_blue",.003)
        bar_handle("horizontal brushed steel drawer pull",-.335,y,.266,.128,.027)
    for x in (.040,.374):
        box("blue double-wall hinged cabinet front",(.322,.655,.020),(x,.444,.252),"cabinet_blue",.003)
        bar_handle("horizontal brushed steel cabinet pull",x,.705,.266,.128,.027)
    return {"position":[-2.12,.055,-.98],"rotationY":0,
      "source":"LCP photo 2 and VitalLab manufacturer's configurable wall-bench catalog, 600 mm depth/850 mm height. 1200 mm selected length; installed identity and placement unverified.",
      "reference_ids":["reference:lcp-genomics-photo-2","reference:vitallab-wall-bench","reference:cv-su-lab-spec"],"reference_dimension_m":[1.2,.85,.6],
      "replace":["illustrative stainless worktop","worktop rear splashback","under-counter cabinet","cabinet toe kick","cabinet door seam","cabinet pull left","cabinet pull right","worktop front stainless edge","cabinet recessed lower trim"]}

def service_door():
    # Willson WPSD-900 photo + dimension table, 900 x 2100 frame; opening and hinge geometry inferred from image.
    for x in (-.429,.429):
        box("powder-coated PCGI side jamb",(.042,2.056,.050),(x,1.028,0),"door_blue",.002)
        box("dark rebate seal",(.009,2.046,.011),(x-math.copysign(.023,x),1.032,.019),"gasket",.001)
    box("PCGI top jamb",(.90,.044,.050),(0,2.078,0),"door_blue",.002)
    w=.81;low=.012;high=2.05;glo=1.18;ghi=1.78;gw=.40;leafz=.026
    box("PCGI leaf lower section",(w,glo-low,.044),(0,(low+glo)/2,leafz),"door_blue",.002)
    box("PCGI leaf upper section",(w,high-ghi,.044),(0,(ghi+high)/2,leafz),"door_blue",.002)
    for x in (-.3025,.3025):
        box("PCGI side stile",((w-gw)/2,ghi-glo,.044),(x,(glo+ghi)/2,leafz),"door_blue",.002)
    # Product 400 x 600 vision unit with dark perimeter and rounded inner sightline.
    rounded_panel("black vision-unit substrate",.400,.600,.020,(0,1.48,.049),.002,"gasket")
    rounded_panel("rounded corner inset glazing",.336,.536,.008,(0,1.48,.063),.049,"glass")
    for y in (.30,.988,1.78):
        cyl("left hinge knuckle",.010,(-.409,y-.036,.057),(-.409,y+.036,.057),"steel",16)
        box("hinge leaf",(.022,.076,.005),(-.395,y,.047),"steel",.001)
    cyl("round lever rose",.022,(.341,.991,.048),(.341,.991,.060),"steel",24)
    cyl("lever spindle",.010,(.341,.991,.060),(.341,.991,.088),"steel",20)
    cyl("horizontal lever handle",.011,(.341,.991,.088),(.219,.991,.088),"steel",20)
    cyl("separate key escutcheon",.017,(.341,.914,.048),(.341,.914,.059),"steel",24)
    box("keyway",(.004,.013,.002),(.341,.914,.060),"shadow",.0005)
    return {"position":[1.86,.055,-1.40],"rotationY":0,
        "source":"Willson WPSD-900, 900 x 2100 frame, 400 x 600 vision panel, 50 mm frame. Blue single-leaf catalog photo, three left hinges and right lever. Leaf/head clearances and window position estimated from the photograph. Optional kick plate omitted.",
        "reference_ids":["reference:willson-wpsd900"],"reference_dimension_m":[.9,2.1,.05],
        "replace":["rear service door frame","rear service door","door observation panel frame","frosted door observation panel","door lever","door stainless kick plate"]}

def observation_window():
    # PBSC AR-V flush double-glazed, stainless architrave, no exposed fixings.
    # Their width is bespoke; keep existing 1.88 x 1.06 scene opening only as provisional fit.
    w=1.88;h=1.06;edge=.035;depth=.060
    for x in (-(w-edge)/2,(w-edge)/2):
        box("flush stainless side architrave",(edge,h,depth),(x,0,0),"steel",.002)
    for y in (-(h-edge)/2,(h-edge)/2):
        box("flush stainless horizontal architrave",(w-2*edge,edge,depth),(0,y,0),"steel",.002)
    box("central mullion for opening wider than 1400 mm",(.044,h-2*edge,depth),(0,0,0),"steel",.002)
    for x in (-.466,.466):
        box("screen-printed dark glass border",(.886,.990,.012),(x,0,.021),"gasket",.002)
        box("flush neutral glass, obscured view to avoid imaginary adjoining room",(.846,.95,.006),(x,0,.028),"glass",.001)
        box("rear glazing leaf",(.846,.95,.006),(x,0,-.028),"glass",.001)
    return {"position":[-3.455,1.76,.23],"rotationY":math.pi/2,
      "source":"PBSC AR-V double-glazed flush panel, standard mullion at >=1400 mm. Manufacturer makes bespoke sizes; existing 1880 x 1060 opening and glass finish are scene approximations, not a physical survey.",
      "reference_ids":["reference:pbsc-ar-v"],"reference_dimension_m":[1.88,1.06,.06],
      "replace":["side observation frame","side observation glass","side window mullion","side observation sill"]}

def light_fixture():
    # L&E LRST600/2L/CT nominal 595 x 1195 x 85 mm: white recessed casing, two tubes and mirror louvers.
    # Model local Y-up underside at -0.0425; no extra Three.js dynamic light.
    w=1.195;d=.595;h=.085;rim=.018
    box("white sheet-steel casing back",(w,.010,d),(0,.0375,0),"paint",.002)
    for x in (-(w-rim)/2,(w-rim)/2):
        box("formed end housing",(rim,.075,d),(x,0,0),"paint",.002)
    for z in (-(d-rim)/2,(d-rim)/2):
        box("side housing",(w-2*rim,.075,rim),(0,0,z),"paint",.002)
    for x in (-(w-rim)/2,(w-rim)/2):
        box("white recessed ceiling end flange",(rim,.010,d),(x,-.0375,0),"paint",.001)
    for z in (-(d-rim)/2,(d-rim)/2):
        box("white recessed ceiling side flange",(w-2*rim,.010,rim),(0,-.0375,z),"paint",.001)
    for z in (-.15,.15):
        cyl("T8 opal tubular lamp",.013,(-.557,.009,z),(.557,.009,z),"diffuser",24)
        for x in (-.566,.566):
            cyl("lamp end cap",.014,(x-.009,.009,z),(x+.009,.009,z),"steel",16)
    # Two reflector bays with cross vanes; vane spacing estimated from product photography.
    for z in (-.279,0,.279):
        box("anodized longitudinal reflector vane",(1.155,.039,.014),(0,-.018,z),"mirror",.002)
    for i in range(1,12):
        x=-.5775+i*(1.155/12)
        box("mirror cross-louver vane",(.012,.034,.56),(x,-.022,0),"mirror",.001)
    return {"positions":[[-2.45,3.05,-.72],[1.65,3.05,-.72]],"rotationY":0,
      "source":"L&E LRST600/2L/CT catalog drawing: 1195 x 595 x 85 mm, two T8 lamps, polished louvers. Ceiling placement adapted from LCP photo 2; positions and louver spacing remain illustrative.",
      "reference_ids":["reference:lcp-genomics-photo-2","reference:le-lrst600-2l"],"reference_dimension_m":[1.195,.085,.595],
      "replace":["linear light housing","linear light diffuser"]}

def wall_cupboard():
    # Exact Machlab WCG-903560, 900 x 350 x 600; blue custom powder finish
    # shown in analogous LCP cabinets. Catalog image front, one reinforced shelf.
    w=.9;h=.6;d=.35;th=.014;z0=.165
    for x in (-(w-th)/2,(w-th)/2):
        box("powder coated side carcass",(th,h,d),(x,h/2,0),"paint",.002)
    for y in (th/2,h-th/2):
        box("powder coated top and bottom",(w-2*th,th,d),(0,y,0),"paint",.002)
    box("electro-galvanised back panel",(w-2*th,h-2*th,.010),(0,h/2,-.17),"paint",.001)
    box("adjustable middle shelf",(w-2*th,.014,.321),(0,h/2,-.012),"paint",.001)
    box("reinforced shelf U-channel front edge",(w-2*th,.020,.014),(0,h/2-.006,.147),"steel",.001)
    # Product front elevation from manufacturer: two equal glazed panel doors,
    # dark narrow central gap, long upright pulls below glass region.
    dw=.422;dh=.568;glassw=.245;glassh=.398;cy=.300
    for side,x in enumerate((-.219,.219)):
        frame_side=(dw-glassw)/2;frame_top=(dh-glassh)/2
        for xx in (x-(dw-frame_side)/2,x+(dw-frame_side)/2):
            box("glazed hinged door side rail",(frame_side,dh,.018),(xx,cy,z0),"cabinet_blue",.003)
        for yy in (cy-(dh-frame_top)/2,cy+(dh-frame_top)/2):
            box("glazed door top/bottom rail",(glassw,frame_top,.018),(x,yy,z0),"cabinet_blue",.003)
        box("5 mm framed tempered glass",(glassw,glassh,.005),(x,cy,z0+.006),"clear_glass",.001)
        # Vertical pull with visible two standoffs, per catalog photo.
        hx=x+(.170 if side==0 else -.170);hy=.146
        cyl("upright pull",.005,(hx,hy-.056,z0+.038),(hx,hy+.056,z0+.038),"steel",16)
        for y in (hy-.051,hy+.051):
            cyl("pull standoff",.005,(hx,y,z0+.012),(hx,y,z0+.038),"steel",16)
        # Hinges on inner side are concealed when closed, as the datasheet notes.
        for y in (.09,.51):
            box("concealed inner hinge mounting plate",(.025,.028,.012),(x+(-1 if side==0 else 1)*.185,y,z0-.016),"steel",.001)
    return {"position":None,"rotationY":0,"integrate":False,
      "source":"Machlab WCG-903560 exact 900 x 350 x 600 mm cabinet, 5 mm safety glass, concealed hinges, reinforced adjustable shelf. Blue powder finish is documented manufacturer custom option matched to LCP genomics photograph. Not verified present in monitored room.",
      "reference_ids":["reference:machlab-wcg903560","reference:lcp-genomics-photo-2"],"reference_dimension_m":[.9,.6,.35],"replace":[]}

def lathe_seat(name,profile,mat):
    n=64;verts=[];faces=[]
    for r,y in profile:
        for i in range(n):
            a=2*math.pi*i/n;verts.append(bv((r*math.cos(a),y,r*math.sin(a))))
    for j in range(len(profile)-1):
        for i in range(n):faces.append((j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n))
    faces += [tuple(reversed(range(n))),tuple(range((len(profile)-1)*n,len(profile)*n))]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);finish(o,name,mat)
    for f in o.data.polygons:f.use_smooth=True
    # Fix consistent outward normals for the watertight circular profile.
    select([o]);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
    return o

def stool():
    # ASIT CH040 option B: 320-mm black PU seat, 400-mm stainless footring,
    # metal five-star base and wheels. Documented adjustable height 440–570 mm.
    # Selected height 510 mm; overall base span estimated from product photo
    # because the 260-mm base spec does not define overall tip-to-tip span.
    prof=[(.04,.468),(.105,.462),(.144,.470),(.158,.481),(.160,.492),(.156,.503),
          (.143,.506),(.126,.506),(.117,.502),(.111,.506),(.094,.506),(.088,.502),
          (.082,.506),(.065,.505),(.060,.502),(.054,.505),(.037,.505),(.007,.505)]
    lathe_seat("moulded contoured concentric-groove PU seat",prof,"rubber")
    cyl("underseat gas-lift mount",.055,(0,.439,0),(0,.469,0),"shadow",32)
    cyl("chrome gas lift",.019,(0,.083,0),(0,.445,0),"steel",32)
    cyl("lower telescopic sleeve",.026,(0,.060,0),(0,.270,0),"steel",24)
    cyl("stool base hub",.050,(0,.047,0),(0,.088,0),"steel",24)
    for i in range(5):
        a=math.radians(72*i);x,z=.240*math.cos(a),.240*math.sin(a)
        cyl("polished metal star-base spoke",.014,(.035*math.cos(a),.067,.035*math.sin(a)),(x,.043,z),"steel",20)
        cyl("caster swivel pivot",.011,(x,.032,z),(x,.053,z),"steel",16)
        tx,tz=-math.sin(a),math.cos(a)
        for off in (-.010,.010):
            cx=x+off*tx;cz=z+off*tz
            cyl("non-marking dual caster wheel",.022,(cx-.007*tx,.022,cz-.007*tz),(cx+.007*tx,.022,cz+.007*tz),"rubber",24)
    bpy.ops.mesh.primitive_torus_add(major_radius=.194,minor_radius=.006,major_segments=64,minor_segments=12,location=bv((0,.233,0)))
    o=bpy.context.object;finish(o,"400 mm stainless foot ring","steel")
    for f in o.data.polygons:f.use_smooth=True
    cyl("foot-ring adjustable central clamp",.040,(0,.220,0),(0,.246,0),"shadow",24)
    for i in range(3):
        a=2*math.pi*i/3
        cyl("foot-ring radial support",.007,(.033*math.cos(a),.233,.033*math.sin(a)),(.188*math.cos(a),.233,.188*math.sin(a)),"steel",16)
    cyl("height adjustment lever",.007,(-.037,.446,0),(-.167,.437,0),"steel",16)
    cyl("black adjustment lever grip",.012,(-.167,.437,0),(-.197,.434,0),"rubber",16)
    return {"position":None,"rotationY":0,"integrate":False,
      "source":"ASIT CH040 option B black grooved 320 mm PU seat, 400 mm stainless footring and 440–570 mm adjustable height; chosen 510 mm pose. Five-spoke metal base and black caster geometry interpreted from option B product photo; overall base span approximate.",
      "reference_ids":["reference:asit-ch040"],"reference_dimension_m":[.32,.510,.4],"replace":[]}

DEFAULT_ASSETS=["workstation","service-door","observation-window","linear-light"]
BUILDERS={"workstation":workstation,"service-door":service_door,"observation-window":observation_window,"linear-light":light_fixture,"wall-cupboard-wcg903560":wall_cupboard,"stool-ch040":stool}

def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:o.select_set(True)
    if objects:bpy.context.view_layer.objects.active=objects[0]
def metrics():
    deps=bpy.context.evaluated_depsgraph_get()
    verts=tris=0;bounds=[]
    for o in bpy.context.scene.objects:
        if o.type!="MESH":continue
        e=o.evaluated_get(deps);mesh=e.to_mesh();mesh.calc_loop_triangles()
        verts+=len(mesh.vertices);tris+=len(mesh.loop_triangles)
        for v in mesh.vertices:
            t=e.matrix_world@v.co;bounds.append((t.x,t.z,-t.y))
        e.to_mesh_clear()
    lo=[min(v[i] for v in bounds) for i in range(3)]
    hi=[max(v[i] for v in bounds) for i in range(3)]
    return {"vertices":verts,"triangles":tris,"bounds_min_m":lo,"bounds_max_m":hi,"size_m":[hi[i]-lo[i] for i in range(3)]}

def run_asset(name,builder):
    clear();M.clear()
    folder=OUT/name;folder.mkdir(exist_ok=True)
    placement=builder()
    objects=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    for o in objects:o["evidence"]="Manufacturer reference geometry; physical room placement not surveyed"
    info={"name":name,**placement,**metrics(),"material_names":sorted(M),"parts":[o.name for o in objects]}
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/(name+".blend")))
    # Sculta treats a mesh as one manufactured component. Preserve separate shells
    # even if they share a material, so touching cabinet panels do not weld together.
    sculta=[]
    for i,o in enumerate(objects):
        mat_name=o.data.materials[0].name
        select([o])
        obj_name=f"{name}-part-{i:03d}.obj"
        bpy.ops.wm.obj_export(filepath=str(folder/obj_name),export_selected_objects=True,apply_modifiers=True,export_materials=False,forward_axis='NEGATIVE_Y',up_axis='Z')
        rgb,rough,metal=PALETTE[mat_name]
        sculta.append(f'part_{i:03d} = load("{obj_name}") | material(color=({rgb[0]},{rgb[1]},{rgb[2]}),roughness={rough},metallic={metal}) | smooth(angle=35)')
    (folder/(name+".sculta")).write_text("# Editable Blender components, metres/Z-up; each imported component is checked strictly.\n"+"\n".join(sculta)+"\n")
    # Apply modifiers and batch static surfaces by material AFTER saving editable source.
    for o in objects:
        select([o])
        for mod in list(o.modifiers):
            try:bpy.ops.object.modifier_apply(modifier=mod.name)
            except RuntimeError:pass
    # Multiple hardware pieces use the same mesh material and become one draw-call per material.
    for mat_name in sorted(M):
        group=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.data.materials and o.data.materials[0].name==mat_name]
        if len(group)>1:
            select(group);bpy.ops.object.join();bpy.context.object.name=name+"_"+mat_name
    select([o for o in bpy.context.scene.objects if o.type=="MESH"])
    bpy.ops.export_scene.gltf(filepath=str(folder/(name+".glb")),export_format='GLB',use_selection=True,export_yup=True,export_apply=True)
    info["batched_drawcalls_upper_bound"]=sum(o.type=="MESH" for o in bpy.context.scene.objects)
    (folder/"validation.json").write_text(json.dumps(info,indent=2))
    print("ASSET_BUILT",name,info["triangles"],info["batched_drawcalls_upper_bound"],flush=True)
    return info
selected=args[1].split(",") if len(args)==2 else DEFAULT_ASSETS
if not selected or len(set(selected))!=len(selected) or any(n not in BUILDERS for n in selected):
    raise SystemExit("Unknown or duplicate asset selection")
all_info=[]
for name in selected:
    all_info.append(run_asset(name,BUILDERS[name]))
(OUT/"room-assets-manifest.json").write_text(json.dumps({"schema_version":1,"units":"metres","up":"Y","layout":"illustrative; exact current scene coordinates, not surveyed","assets":all_info},indent=2))
print("ROOM_ASSET_BLENDER_SOURCE_PASS",flush=True)
