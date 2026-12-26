"""Coldwatch room asset source. Blender 4.3+; all inputs are illustrative scene dimensions in metres.
Run in a fresh, headless Blender instance, never an existing editing session.
Exports editable BLEND, GLB and material-separated OBJ/Sculta assembly. No network or deployment.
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
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for m in list(bpy.data.materials):
        if m.users==0: bpy.data.materials.remove(m)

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
def workstation():
    # Origin at floor under centre of the existing workstation, front +Z.
    box("cabinet recessed plinth",(1.04,.070,.43),(0,.055,-.010),"shadow",.004)
    for x in (-.571,.571):
        box("cabinet side panel",(.018,.76,.48),(x,.435,-.006),"paint",.004)
    box("cabinet back",(1.13,.76,.018),(0,.435,-.237),"paint")
    box("cabinet bottom",(1.13,.024,.466),(0,.077,-.006),"paint")
    box("cabinet top rail",(1.13,.036,.46),(0,.817,-.005),"paint")
    box("underside shadow reveal",(1.16,.020,.49),(0,.852,0),"shadow")
    for x in (-.288,.288):
        box("separate recessed cabinet door",(.559,.744,.021),(x,.461,.240),"paint",.006)
        box("door perimeter inset shadow",(.563,.748,.007),(x,.461,.224),"gasket",.002)
        bar_handle("brushed steel cabinet pull",x,.728,.253,.190)
    box("rounded stainless worktop",(1.32,.048,.61),(0,.885,.010),"steel",.010)
    box("rolled front edge",(1.30,.034,.024),(0,.876,.306),"steel",.008)
    box("rear splashback folded face",(1.29,.115,.035),(0,.958,-.270),"steel",.005)
    box("rear splashback upper return",(1.29,.016,.052),(0,1.006,-.264),"steel")
    return {"position":[-2.12,.055,-.98],"rotationY":0,"source":"Existing illustrative worktop/cabinet footprint and placement, not surveyed.","replace":["illustrative stainless worktop","worktop rear splashback","under-counter cabinet","cabinet toe kick","cabinet door seam","cabinet pull left","cabinet pull right","worktop front stainless edge","cabinet recessed lower trim"]}
def service_door():
    # Origin at the floor centre of rear door frame.
    for x in (-.442,.442):
        box("door jamb folded steel",(.056,2.13,.055),(x,1.065,0),"frame",.004)
        box("rebated jamb seal",(.012,2.02,.014),(x-math.copysign(.029,x),1.027,.026),"gasket",.002)
    box("door head frame",(.94,.056,.055),(0,2.102,0),"frame",.004)
    box("threshold plate",(.85,.018,.08),(0,.017,.015),"steel")
    # Split leaf forms actual recessed observation opening, not a texture painted on a solid box.
    leaf_z=.035;w=.83;low=.015;high=2.035;glo=1.21;ghi=1.79;gw=.43
    box("door lower leaf",(w,glo-low,.045),(0,(low+glo)/2,leaf_z),"door",.006)
    box("door upper leaf",(w,high-ghi,.045),(0,(ghi+high)/2,leaf_z),"door",.006)
    for x in (-.315,.315):
        box("door vertical leaf stile",((w-gw)/2,ghi-glo,.045),(x,(glo+ghi)/2,leaf_z),"door",.003)
    for x in (-.200,.200):
        box("observation glazing rebate",(.030,.58,.022),(x,1.50,.063),"frame")
    for y in (1.225,1.775):
        box("observation glazing rebate top/bottom",(.43,.030,.022),(0,y,.063),"frame")
    box("frosted inset door glass",(.37,.52,.016),(0,1.50,.071),"glass",.002)
    for y in (.34,1.06,1.82):
        cyl("hinge knuckle",.011,(.418,y-.044,.072),(.418,y+.044,.072),"steel")
        box("hinge mounting leaf",(.025,.068,.006),(.400,y,.057),"steel",.002)
    cyl("lock rose",.024,(-.35,1.005,.058),(-.35,1.005,.067),"steel")
    cyl("lever spindle",.010,(-.35,1.005,.066),(-.35,1.005,.102),"steel")
    cyl("brushed lever",.011,(-.35,1.005,.102),(-.225,1.005,.102),"steel")
    box("door kick plate",(.72,.23,.012),(0,.215,.063),"steel",.003)
    for x in (-.328,.328):
        for y in (.116,.314):screw("kickplate fastener",x,y,.070,.0035)
    return {"position":[1.86,.055,-1.40],"rotationY":0,"source":"Existing illustrative service door, hardware dimensions estimated.","replace":["rear service door frame","rear service door","door observation panel frame","frosted door observation panel","door lever","door stainless kick plate"]}
def observation_window():
    # Local origin frame center. World placement rotates +Z front toward +X.
    w=1.88;h=1.06
    for x in (-.914,.914):
        box("window extruded side frame",(.052,h,.075),(x,0,0),"frame",.004)
        box("window glazing bead",(.014,.91,.024),(x+(-1 if x>0 else 1)*.025,0,.052),"steel")
    for y in (-.504,.504):
        box("window horizontal frame",(w,.052,.075),(0,y,0),"frame",.004)
    # Muted opaque frosted glazing avoids rendering an invented adjacent room.
    for x in (-.437,.437):
        box("frosted fixed observation pane",(.81,.89,.028),(x,0,.053),"glass",.002)
    box("central mullion",(.048,.89,.045),(0,0,.071),"frame",.003)
    box("brushed window sill",(w,.055,.17),(0,-.53,.075),"steel",.008)
    box("sill front edge",(w,.022,.015),(0,-.543,.157),"steel",.004)
    return {"position":[-3.455,1.76,.23],"rotationY":math.pi/2,"source":"Existing illustrative side-window frame width and height; no surveyed reference.","replace":["side observation frame","side observation glass","side window mullion","side observation sill"]}
def light_fixture():
    box("formed linear fixture housing",(1.30,.098,.12),(0,0,0),"frame",.010)
    box("inset diffuser bedding",(1.24,.072,.027),(0,0,.052),"gasket",.004)
    box("curved opal diffuser",(1.23,.065,.025),(0,0,.074),"diffuser",.007)
    for x in (-.635,.635):
        box("fixture end cap",(.028,.090,.114),(x,0,0),"steel",.006)
    return {"positions":[[-2.45,2.76,-1.383],[1.65,2.76,-1.383]],"rotationY":0,"source":"Existing two illustrative fixtures; shared geometry, no added lights.","replace":["linear light housing","linear light diffuser"]}
def outlets():
    # Additional supporting architectural details. Not an assertion of actual facility inventory.
    box("wall service outlet plate",(.125,.082,.011),(0,0,0),"utility",.006)
    for x in (-.028,.028):
        box("recessed face socket",(.041,.051,.004),(x,0,.008),"shadow",.004)
        for o in (-.010,.010):
            box("socket opening",(.004,.020,.002),(x+o,0,.011),"gasket",.001)
        box("earth opening",(.008,.009,.002),(x,-.017,.011),"gasket",.001)
    for x in (-.053,.053):screw("faceplate screw",x,0,.009,.003)
    box("wire raceway cover",(.36,.026,.023),(0,-.070,-.005),"utility",.003)
    return {"position":[-1.37,1.14,-1.428],"rotationY":0,"source":"Optional illustrative neutral outlet/raceway, not an identified physical appliance.","replace":[]}
BUILDERS={"workstation":workstation,"service-door":service_door,"observation-window":observation_window,"linear-light":light_fixture,"wall-outlet":outlets}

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
    for o in objects:o["evidence"]="illustrative scene proportions, not surveyed"
    info={"name":name,**placement,**metrics(),"material_names":sorted(M),"parts":[o.name for o in objects]}
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/(name+".blend")))
    # Export the material-separated OBJ meshes; Sculta uses these exact metre/Y-up meshes.
    sculta=[]
    for i,mat_name in enumerate(sorted(M)):
        group=[o for o in objects if o.data.materials and o.data.materials[0].name==mat_name]
        if not group: continue
        select(group)
        obj_name=f"{name}-{mat_name}.obj"
        bpy.ops.wm.obj_export(filepath=str(folder/obj_name),export_selected_objects=True,apply_modifiers=True,export_materials=False,forward_axis='NEGATIVE_Z',up_axis='Y')
        rgb,rough,metal=PALETTE[mat_name]
        sculta.append(f'{mat_name}_{i} = load("{obj_name}") | material(color=({rgb[0]},{rgb[1]},{rgb[2]}),roughness={rough},metallic={metal}) | smooth(angle=35)')
    (folder/(name+".sculta")).write_text("# Editable Blender mesh groups, metres/Y-up. Sculta validates and assembles the authored geometry.\n"+"\n".join(sculta)+"\n")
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
selected=args[1].split(",") if len(args)==2 else list(BUILDERS)
if not selected or len(set(selected))!=len(selected) or any(n not in BUILDERS for n in selected):
    raise SystemExit("Unknown or duplicate asset selection")
all_info=[]
for name in selected:
    all_info.append(run_asset(name,BUILDERS[name]))
(OUT/"room-assets-manifest.json").write_text(json.dumps({"schema_version":1,"units":"metres","up":"Y","layout":"illustrative; exact current scene coordinates, not surveyed","assets":all_info},indent=2))
print("ROOM_ASSET_BLENDER_SOURCE_PASS",flush=True)
