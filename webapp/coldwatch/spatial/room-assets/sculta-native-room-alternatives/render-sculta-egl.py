
# Surfaceless Mesa EGL, presentation-only physically based approximation of exact Sculta GLBs.
# No geometry authoring or texture downloads. Ground, softbox lighting, approximate glass and
# deterministic fine finish variation are inspection context, not product measurements.
import os,sys,ctypes as C,ctypes.util as CU,json,struct,math,pathlib
import numpy as np
from PIL import Image
os.environ["EGL_PLATFORM"]="surfaceless";os.environ["LIBGL_ALWAYS_SOFTWARE"]="true"
E=C.CDLL(CU.find_library("EGL"));G=C.CDLL(CU.find_library("GLESv2"));void=C.c_void_p;I=C.c_int;U=C.c_uint;F=C.c_float;B=C.c_ubyte;S=C.c_char_p
def fn(lib,n,r,*args):
 f=getattr(lib,n);f.restype=r;f.argtypes=list(args);return f
eglGetDisplay=fn(E,"eglGetDisplay",void,void);eglInitialize=fn(E,"eglInitialize",U,void,C.POINTER(I),C.POINTER(I))
eglBindAPI=fn(E,"eglBindAPI",U,U);eglChooseConfig=fn(E,"eglChooseConfig",U,void,C.POINTER(I),C.POINTER(void),I,C.POINTER(I))
eglCreatePbufferSurface=fn(E,"eglCreatePbufferSurface",void,void,void,C.POINTER(I));eglCreateContext=fn(E,"eglCreateContext",void,void,void,void,C.POINTER(I));eglMakeCurrent=fn(E,"eglMakeCurrent",U,void,void,void,void)
eglDestroyContext=fn(E,"eglDestroyContext",U,void,void);eglDestroySurface=fn(E,"eglDestroySurface",U,void,void);eglTerminate=fn(E,"eglTerminate",U,void)
W=H=2304; SH=2048; d=eglGetDisplay(None);a=I();b=I()
assert eglInitialize(d,C.byref(a),C.byref(b));assert eglBindAPI(0x30A0)
attrs=(I*17)(0x3033,1,0x3040,0x40,0x3024,8,0x3023,8,0x3022,8,0x3025,24,0x3021,8,0x3031,0,0x3038);config=void();num=I();assert eglChooseConfig(d,attrs,C.byref(config),1,C.byref(num)) and num.value
surface=eglCreatePbufferSurface(d,config,(I*5)(0x3057,W,0x3056,H,0x3038));ctx=eglCreateContext(d,config,None,(I*3)(0x3098,3,0x3038));assert surface and ctx and eglMakeCurrent(d,surface,surface,ctx)
def gl(n,r,*arg):return fn(G,"gl"+n,r,*arg)
GetString=gl("GetString",S,U);GetError=gl("GetError",U);print("EGL",a.value,b.value,GetString(0x1F02).decode(),GetString(0x1F01).decode(),flush=True)
CreateShader=gl("CreateShader",U,U);ShaderSource=gl("ShaderSource",None,U,I,C.POINTER(S),C.POINTER(I));CompileShader=gl("CompileShader",None,U);GetShaderiv=gl("GetShaderiv",None,U,U,C.POINTER(I));GetShaderInfoLog=gl("GetShaderInfoLog",None,U,I,C.POINTER(I),void);CreateProgram=gl("CreateProgram",U);AttachShader=gl("AttachShader",None,U,U);LinkProgram=gl("LinkProgram",None,U);GetProgramiv=gl("GetProgramiv",None,U,U,C.POINTER(I));GetProgramInfoLog=gl("GetProgramInfoLog",None,U,I,C.POINTER(I),void);UseProgram=gl("UseProgram",None,U);GetUniformLocation=gl("GetUniformLocation",I,U,S)
UniformMatrix4fv=gl("UniformMatrix4fv",None,I,I,B,void);Uniform3f=gl("Uniform3f",None,I,F,F,F);Uniform1f=gl("Uniform1f",None,I,F);Uniform1i=gl("Uniform1i",None,I,I)
GenBuffers=gl("GenBuffers",None,I,C.POINTER(U));BindBuffer=gl("BindBuffer",None,U,U);BufferData=gl("BufferData",None,U,C.c_ssize_t,void,U);DeleteBuffers=gl("DeleteBuffers",None,I,C.POINTER(U))
GenVertexArrays=gl("GenVertexArrays",None,I,C.POINTER(U));BindVertexArray=gl("BindVertexArray",None,U);DeleteVertexArrays=gl("DeleteVertexArrays",None,I,C.POINTER(U));EnableVertexAttribArray=gl("EnableVertexAttribArray",None,U);VertexAttribPointer=gl("VertexAttribPointer",None,U,I,U,B,I,void);DrawElements=gl("DrawElements",None,U,I,U,void)
GenTextures=gl("GenTextures",None,I,C.POINTER(U));BindTexture=gl("BindTexture",None,U,U);TexImage2D=gl("TexImage2D",None,U,I,I,I,I,I,U,U,void);TexParameteri=gl("TexParameteri",None,U,U,I);ActiveTexture=gl("ActiveTexture",None,U)
GenFramebuffers=gl("GenFramebuffers",None,I,C.POINTER(U));BindFramebuffer=gl("BindFramebuffer",None,U,U);FramebufferTexture2D=gl("FramebufferTexture2D",None,U,U,U,U,I);CheckFramebufferStatus=gl("CheckFramebufferStatus",U,U);DrawBuffers=gl("DrawBuffers",None,I,C.POINTER(U));ReadBuffer=gl("ReadBuffer",None,U)
Viewport=gl("Viewport",None,I,I,I,I);ClearColor=gl("ClearColor",None,F,F,F,F);Clear=gl("Clear",None,U);Enable=gl("Enable",None,U);Disable=gl("Disable",None,U);DepthMask=gl("DepthMask",None,B);BlendFunc=gl("BlendFunc",None,U,U);PolygonOffset=gl("PolygonOffset",None,F,F);ReadPixels=gl("ReadPixels",None,I,I,I,I,U,U,void);Finish=gl("Finish",None)
def shader(kind,src):
 s=CreateShader(kind);ss=S(src.encode());ShaderSource(s,1,C.byref(ss),None);CompileShader(s);ok=I();GetShaderiv(s,0x8B81,C.byref(ok))
 if not ok.value:
  log=C.create_string_buffer(4096);GetShaderInfoLog(s,4096,None,log);raise RuntimeError(log.value.decode())
 return s
def program(v,f):
 p=CreateProgram();AttachShader(p,shader(0x8B31,v));AttachShader(p,shader(0x8B30,f));LinkProgram(p);ok=I();GetProgramiv(p,0x8B82,C.byref(ok))
 if not ok.value:
  log=C.create_string_buffer(4096);GetProgramInfoLog(p,4096,None,log);raise RuntimeError(log.value.decode())
 return p
VS="""#version 300 es
precision highp float;
layout(location=0) in vec3 pos;layout(location=1) in vec3 normal;
uniform mat4 vp,lightVP;out vec3 wpos,n;out vec4 lp;
void main(){wpos=pos;n=normal;lp=lightVP*vec4(pos,1);gl_Position=vp*vec4(pos,1);}
"""
DS="""#version 300 es
precision highp float;layout(location=0) in vec3 pos;uniform mat4 lightVP;void main(){gl_Position=lightVP*vec4(pos,1);}
"""
FS="""#version 300 es
precision highp float;precision highp sampler2D;
in vec3 wpos,n;in vec4 lp;out vec4 color;
uniform vec3 base,eye,keydir;
uniform float metal,rough,opacity,grain,kind;
uniform sampler2D shadow;
float hash(vec3 p){p=fract(p*.1031);p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
float visibility(vec3 N){
 vec3 p=lp.xyz/lp.w*.5+.5;if(p.z>1.0||p.x<0.0||p.x>1.0||p.y<0.0||p.y>1.0)return 1.0;
 float bias=max(.00016,.0007*(1.-max(dot(N,keydir),0.)));float s=0.;
 for(int i=-3;i<=3;i++)for(int j=-3;j<=3;j++){float z=texture(shadow,p.xy+vec2(float(i),float(j))*.00125).r;s+=step(p.z-bias,z);}
 return .32+.68*(s/49.);
}
vec3 brdf(vec3 N,vec3 V,vec3 L,vec3 albedo,float a,float metallic,vec3 light){
 float nl=max(dot(N,L),0.),nv=max(dot(N,V),.001);vec3 H=normalize(L+V);float nh=max(dot(N,H),0.),vh=max(dot(V,H),0.);
 float a2=a*a;float D=a2/(3.14159*pow(max(nh*nh*(a2-1.)+1.,.001),2.));
 float k=pow(a+.99,2.)/8.;float gv=nv/(nv*(1.-k)+k);float gl=nl/(nl*(1.-k)+k);
 vec3 F0=mix(vec3(.04),albedo,metallic),fr=F0+(1.-F0)*pow(1.-vh,5.);
 vec3 spec=D*gv*gl*fr/max(4.*nl*nv,.001);vec3 diff=(1.-fr)*(1.-metallic)*albedo/3.14159;
 return (diff+spec)*light*nl;
}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec3 N=normalize(n),V=normalize(eye-wpos);if(!gl_FrontFacing)N=-N;
 float ng=hash(floor(wpos/.0025));float fade=1.-smoothstep(.0007,.003, length(fwidth(wpos)));vec3 albedo=base*(1.+(ng-.5)*grain*fade);
 float ro=clamp(rough+(ng-.5)*grain*1.2*fade,.06,1.);float a=ro*ro;
 vec3 r=reflect(-V,N);float sky=.46+.34*max(r.y,0.);float strip=pow(max(dot(r,normalize(vec3(-.55,1.,.85))),0.),10.);vec3 env=vec3(.39,.42,.45)*sky+vec3(.62,.59,.55)*strip*.55;
 vec3 F0=mix(vec3(.04),albedo,metal);float fc=pow(1.-max(dot(N,V),0.),5.);vec3 fres=F0+(1.-F0)*fc;
 vec3 ambient=albedo*(1.-metal)*(.19+.19*max(N.y,0.))+env*fres*(.50+.50*(1.-ro));
 vec3 c=ambient+brdf(N,V,keydir,albedo,a,metal,vec3(1.90,1.83,1.72))*visibility(N)+brdf(N,V,normalize(vec3(.9,.62,.5)),albedo,a,metal,vec3(.68,.71,.77))+brdf(N,V,normalize(vec3(-.1,.7,-1.)),albedo,a,metal,vec3(.38,.42,.48));
 float alpha=opacity;
 if(kind==1.){c=env*.75+vec3(.15,.20,.22);alpha=.10+.45*fc;} // approximate clear glass, not ray-traced refraction
 if(kind==2.){c=albedo*.62+env*.45;alpha=.70;} // smooth room-facing acrylic
 color=vec4(pow(aces(c*.98),vec3(1./2.2)),alpha);}
"""
DEPTHFS="""#version 300 es
precision highp float;void main(){}
"""
prog=program(VS,FS);dep=program(DS,DEPTHFS)
tex=U();GenTextures(1,C.byref(tex));BindTexture(0x0DE1,tex);TexImage2D(0x0DE1,0,0x81A6,SH,SH,0,0x1902,0x1405,None)
for p,v in [(0x2801,0x2600),(0x2800,0x2600),(0x2802,0x812F),(0x2803,0x812F)]:TexParameteri(0x0DE1,p,v)
fbo=U();GenFramebuffers(1,C.byref(fbo));BindFramebuffer(0x8D40,fbo);FramebufferTexture2D(0x8D40,0x8D00,0x0DE1,tex,0);DrawBuffers(1,(U*1)(0));ReadBuffer(0);assert CheckFramebufferStatus(0x8D40)==0x8CD5,hex(CheckFramebufferStatus(0x8D40));BindFramebuffer(0x8D40,0)
def norm(v):return v/np.linalg.norm(v)
def look(eye,center):
 z=norm(eye-center);x=norm(np.cross(np.array([0,1,0.]),z));y=np.cross(z,x);m=np.eye(4,dtype=np.float32);m[:3,:3]=[x,y,z];m[:3,3]=-m[:3,:3]@eye;return m
def ortho(r,near,far):
 return np.array([[1/r,0,0,0],[0,1/r,0,0],[0,0,-2/(far-near),-(far+near)/(far-near)],[0,0,0,1]],dtype=np.float32)
def uniform(p,k,val):
 l=GetUniformLocation(p,k.encode())
 if l<0:return
 if np.shape(val)==(4,4):
  mat=np.ascontiguousarray(val.T,dtype=np.float32);UniformMatrix4fv(l,1,0,mat.ctypes.data)
 elif np.shape(val)==(3,):Uniform3f(l,*map(float,val))
 elif isinstance(val,int):Uniform1i(l,val)
 else:Uniform1f(l,float(val))
def load_mesh(path,view):
 b=path.read_bytes();jlen=struct.unpack_from("<I",b,12)[0];g=json.loads(b[20:20+jlen]);bin=b[28+jlen:]; dt={5126:np.float32,5123:np.uint16,5125:np.uint32};num={"SCALAR":1,"VEC3":3}
 def arr(i):
  a=g["accessors"][i];bv=g["bufferViews"][a["bufferView"]];return np.frombuffer(bin,dtype=dt[a["componentType"]],count=a["count"]*num[a["type"]],offset=bv.get("byteOffset",0)+a.get("byteOffset",0)).reshape(a["count"],num[a["type"]])
 result=[]
 for n in g["nodes"]:
  if "mesh" not in n:continue
  if view=="internal" and n["name"]=="smooth_acrylic_lens":continue
  assert not n.get("rotation") and not n.get("matrix"),n.get("name")
  s=np.array(n.get("scale",[1,1,1]));t=np.array(n.get("translation",[0,0,0])); 
  for p in g["meshes"][n["mesh"]]["primitives"]:
   xyz=arr(p["attributes"]["POSITION"]).copy()*s+t;ns=arr(p["attributes"]["NORMAL"]).copy()/s;ns/=np.linalg.norm(ns,axis=1)[:,None]
   if view in ("under","internal"):xyz[:,1:]*=-1;ns[:,1:]*=-1
   result.append([xyz,ns,arr(p["indices"]).flatten().astype(np.uint32),g["materials"][p["material"]]])
 lo=np.min([x[0].min(0) for x in result],0);hi=np.max([x[0].max(0) for x in result],0);center=(lo+hi)/2;off=np.array([center[0],lo[1],center[2]]);size=hi-lo
 for x in result:x[0]-=off
 return result,size
def upload(arr):
 v,n,ix,m=arr;data=np.ascontiguousarray(np.hstack((v,n)),dtype=np.float32);vao=U();vb=U();ib=U();GenVertexArrays(1,C.byref(vao));BindVertexArray(vao);GenBuffers(1,C.byref(vb));BindBuffer(0x8892,vb);BufferData(0x8892,data.nbytes,data.ctypes.data,0x88E4);GenBuffers(1,C.byref(ib));BindBuffer(0x8893,ib);BufferData(0x8893,ix.nbytes,ix.ctypes.data,0x88E4);EnableVertexAttribArray(0);VertexAttribPointer(0,3,0x1406,0,24,None);EnableVertexAttribArray(1);VertexAttribPointer(1,3,0x1406,0,24,void(12));return vao,vb,ib,len(ix),m
def draw(item):
 BindVertexArray(item[0]);DrawElements(4,item[3],0x1405,None)
def render(name,view):
 parts,size=load_mesh(pathlib.Path(name+".glb"),view); extent=max(size); c=np.array([0,size[1]/2,0.]);key=norm(np.array([-.65,1.6,1.05]));dirs={"front":[0,.015,1],"side":[1,.06,0],"rear":[-.7,.2,-1.4],"under":[.7,1,1.4],"internal":[.7,1,1.4]}
 direction=np.array(dirs.get(view,[.46,.40,1.7] if name.startswith("dahlia") else [.8,.85,1.5] if name.startswith("signify") else [.9,.31,1.5]));eye=c+norm(direction)*extent*3
 vp=ortho(extent*.76,.01,extent*10)@look(eye,c);lightVP=ortho(extent*1.0,.01,extent*8)@look(c+key*extent*3,c)
 # Neutral studio floor is not geometry of the assets.
 e=extent*8;ground=np.array([[-e,-.001,-e],[e,-.001,-e],[e,-.001,e],[-e,-.001,e]],np.float32);floor=[ground,np.array([[0,1,0]]*4),np.array([0,2,1,0,3,2],dtype=np.uint32),{"name":"studio_floor","pbrMetallicRoughness":{"baseColorFactor":[.66,.68,.70,1],"metallicFactor":0,"roughnessFactor":.9}}]
 objs=[upload(x) for x in parts];ground_obj=upload(floor)
 glass=lambda m: m.get("name") in ("clear_float_glass_4mm","prismatic_acrylic_smooth_face")
 BindFramebuffer(0x8D40,fbo);Viewport(0,0,SH,SH);Enable(0x0B71);DepthMask(1);Clear(0x0100);Enable(0x8037);PolygonOffset(1,2);UseProgram(dep);uniform(dep,"lightVP",lightVP)
 for o in objs:
  if not glass(o[4]):draw(o)
 Disable(0x8037);BindFramebuffer(0x8D40,0);Viewport(0,0,W,H);ClearColor(.82,.84,.86,1);Clear(0x4000|0x0100);UseProgram(prog);uniform(prog,"vp",vp);uniform(prog,"lightVP",lightVP);uniform(prog,"eye",eye);uniform(prog,"keydir",key);ActiveTexture(0x84C0);BindTexture(0x0DE1,tex);uniform(prog,"shadow",0)
 def draw_mat(o,g=False):
  m=o[4];x=m.get("pbrMetallicRoughness",{});b=x.get("baseColorFactor",[.5,.5,.5,1]);uniform(prog,"base",np.array(b[:3]));uniform(prog,"metal",float(x.get("metallicFactor",0)));uniform(prog,"rough",float(x.get("roughnessFactor",.5)));uniform(prog,"opacity",float(b[3]));name=m.get("name","");uniform(prog,"grain",.07 if name=="copper_orange_baked_coating" else .025 if ("coated" in name or "phenolic" in name or "polyester" in name) else 0.0);uniform(prog,"kind",1.0 if name=="clear_float_glass_4mm" else 2.0 if name=="prismatic_acrylic_smooth_face" else 0.0);draw(o)
 draw_mat(ground_obj)
 for o in objs:
  if not glass(o[4]):draw_mat(o)
 Enable(0x0BE2);BlendFunc(0x0302,0x0303);DepthMask(0)
 for o in objs:
  if glass(o[4]):draw_mat(o)
 DepthMask(1);Disable(0x0BE2);Finish();raw=np.empty((H,W,4),np.uint8);ReadPixels(0,0,W,H,0x1908,0x1401,raw.ctypes.data);err=GetError();assert err==0,hex(err)
 out=pathlib.Path(name+"-egl-"+view+".png");Image.fromarray(raw[::-1,:,:3]).resize((1536,1536),Image.Resampling.LANCZOS).save(out);print(name,view,size.tolist(),"parts",len(parts),"rendered",out.stat().st_size,flush=True)
 for o in [*objs,ground_obj]:DeleteBuffers(1,C.byref(o[1]));DeleteBuffers(1,C.byref(o[2]));DeleteVertexArrays(1,C.byref(o[0]))
for a in sys.argv[1:]:render(*a.split(":"))
eglMakeCurrent(d,None,None,None);eglDestroyContext(d,ctx);eglDestroySurface(d,surface);eglTerminate(d)

