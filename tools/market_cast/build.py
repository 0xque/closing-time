"""Build independent Bellwick customers. Measurements are metres, Y up, +Z forward."""
import argparse
import io
import math
import numpy as np
from PIL import Image
from rig import OUT, donor
from paint import REGIONS, atlas

def blend(a,b,f):
    f=max(0,min(1,f))
    return {a:1-f,b:f}

def torso(y):
    if y<1.18: return blend('Hips','Spine',(y-.98)/.2)
    return blend('Spine','Chest',(y-1.18)/.18)

def limb(y,side,leg):
    suffix='_'+side
    if leg:
        if y<.17: return blend('Foot'+suffix,'LowerLeg'+suffix,(y-.085)/.085)
        if y<.7: return blend('LowerLeg'+suffix,'UpperLeg'+suffix,(y-.445)/.155)
        return blend('UpperLeg'+suffix,'Hips',(y-.84)/.16)
    if y<.96: return blend('Hand'+suffix,'LowerArm'+suffix,(y-.875)/.075)
    return blend('LowerArm'+suffix,'UpperArm'+suffix,(y-.998)/.13)

class Tailor:
    def __init__(self,name):
        self.g=donor()
        self.name=name
        self.mara=name=='Mara'
        self.bones=[self.g.doc['nodes'][i]['name'] for i in self.g.doc['skins'][0]['joints']]
        self.data=[[] for _ in range(5)]
        self.faces=[]
        self.lookup={}

    def vert(self,p,n,uv,j,w):
        key=tuple(tuple(v) for v in (p,n,uv,j,w))
        if key not in self.lookup:
            self.lookup[key]=len(self.data[0])
            for arr,vals in zip(self.data,key): arr.append(vals)
        return self.lookup[key]

    def original(self):
        p,n,uv,j,w=(self.g.array(i) for i in range(5))
        for tri in self.g.array(5).reshape(-1,3):
            u,v=uv[tri].mean(axis=0)*512
            head=u<161 and 146<v<254
            neck=279<u<361 and v<41
            hand=163<u<329 and 114<v<279 and p[tri,1].mean()<(.93 if self.mara else .985)
            if not (head or neck or hand): continue
            dx,dy=(0,174) if head else (59,320) if neck else (3,206)
            f=[]
            for i in tri:
                x,y,z=p[i]
                if head:
                    if self.mara:
                        x*=.92 if y<1.65 else 1.02
                        if y>1.685 or (y>1.62 and z<.035):
                            t=min(1,max(0,(y-1.62)/.065))
                            x+=.005*t
                            y-=t*.027*(1-max(0,z/.11)**2)*max(0,1-abs(y-1.66)/.087)
                            if z<.04: z-=.012*t
                        z*=.96
                        y-=.014*max(0,(y-1.63)/.15)
                    else:
                        x*=1.10
                        z+=.008*max(0,1-abs(y-1.56)/.10)
                        if y>1.68: y=1.68+(y-1.68)*.72
                f.append(self.vert((x,y,z),n[i],uv[i]+np.array([dx,dy])/512,j[i],w[i]))
            self.faces.extend(f)

    def surface(self,key,rows,bone,steps=12,interval=(-math.pi,math.pi),warp=None,cap=True):
        """Sewn horizontal sections (height, centre x/z, half-width/depth)."""
        rings=[]
        x0,y0,x1,y1=REGIONS[key]
        def vertex(p,u,v):
            weights=bone(p[1]) if callable(bone) else {bone:1}
            pairs=[(self.bones.index(b),f) for b,f in weights.items() if f>0]+[(0,0)]*4
            j,w=zip(*pairs[:4])
            return (p,((x0+.5+u*(x1-x0-1))/512,(y0+.5+(1-v)*(y1-y0-1))/512),j,w)
        for row,(y,cx,cz,rx,rz) in enumerate(rows):
            ring=[]
            for k in range(steps+1):
                t=k/steps
                a=interval[0]+t*(interval[1]-interval[0])
                p=(cx+rx*math.sin(a),y,cz+rz*math.cos(a))
                if warp: p=warp(p,a,row)
                ring.append(vertex(p,((a+math.pi)/(2*math.pi))%1 if interval!=(-math.pi,math.pi) else t,(y-rows[0][0])/(rows[-1][0]-rows[0][0])))
            rings.append(ring)
        def face(verts):
            points=[np.array(v[0]) for v in verts]
            normal=np.cross(points[1]-points[0],points[2]-points[0])
            length=np.linalg.norm(normal)
            if length<1e-10: return
            normal=normal/length
            ids=[self.vert(p,normal,uv,j,w) for p,uv,j,w in verts]
            self.faces.extend(ids)
        for lo,hi in zip(rings,rings[1:]):
            for i in range(steps):
                quad=[lo[i],lo[i+1],hi[i+1],hi[i]]
                if interval!=( -math.pi,math.pi) and abs(quad[0][1][0]-quad[1][1][0])>(x1-x0)/1024:
                    quad=[(p,((x1-.5)/512,v),j,w) if u<(x0+1)/512 else (p,(u,v),j,w) for p,(u,v),j,w in quad]
                face(quad[:3])
                face([quad[0],quad[2],quad[3]])
        if cap:
            for ring,reverse in [(rings[0],True),(rings[-1],False)]:
                for i in range(1,steps-1):
                    tri=[ring[0],ring[i],ring[i+1]]
                    face(tri[::-1] if reverse else tri)

    def clothes(self):
        m=self.mara
        for sign,side in [(1,'L'),(-1,'R')]:
            leg=lambda y:limb(y,side,True)
            arm=lambda y:limb(y,side,False)
            def section(key,rows,bone,n=9):
                sections=[]
                for y,x,z,w,d in rows:
                    if not m and key=='leg':
                        y+=.055*max(0,1-(y-.126)/.26)
                        w*=1.065
                    if not m and key=='sleeve':
                        x+=.018*max(0,(y-.98)/.485)
                        w*=1.08
                    sections.append((y,sign*x,z,w,d))
                self.surface(key,sections,bone,n)
            # Broad trouser hems break over the instep. Knees are swept forward.
            section('leg',[(.126,.15,-.013,.073,.078),(.148,.15,-.010,.079,.082),
                (.19,.148,-.014,.075,.075),(.29,.147,-.015,.072,.071),
                (.465,.14,.003,.072,.074),(.52,.133,.008,.077,.082),
                (.58,.128,-.001,.074,.081),(.76,.106,-.011,.081,.094),
                (.886,.090,-.012,.090,.098),(.974,.087,-.01,.090,.095)],leg)
            w=.066 if m else .077
            length=.104 if m else .123
            section('sole',[(.002,.15,.035,w,length),(.012,.15,.037,w+.003,length+.004),
                (.026 if m else .035,.15,.037,w+.002,length+.003)],'Foot_'+side)
            section('leather',[(.025 if m else .034,.15,.038,w,length),(.052,.15,.038,w,length),
                (.075,.15,.033,w-.002,length-.005),(.093,.15,.010,w-.006,length-.02),
                (.12,.15,-.011,w-.012,.069),(.212 if not m else .174,.15,-.015,w-.01,.061)],leg)
            cuff=.907 if m else .973
            section('sleeve',[(cuff,.247,.031,.046,.050),(cuff+.018,.247,.029,.050,.052),
                (cuff+.044,.246,.022,.048,.051),(1.055,.245,.006,.058,.062),
                (1.10,.238,-.003,.061,.064),(1.23,.221,-.009,.058,.070),
                (1.356,.202,-.015,.068,.078),(1.414,.187,-.015,.065,.077),
                (1.457,.179,-.022,.049,.055),(1.465,.166,-.023,.030,.033)],arm)
        if m:
            self.surface('lining',[(.810,0,-.011,.182,.118),(1.10,0,-.018,.155,.106),
                (1.38,0,-.015,.159,.104),(1.455,0,-.013,.136,.084),(1.503,0,-.01,.062,.062)],torso,12)
            def open_coat(p,a,row):
                # The open throat and walking slit reveal the inner shirt at the placket.
                spread=[.12,.115,.023,.016,.016,.05,.17,.30,.44,.48][row]
                ang=a+spread*math.sin(a*.5+math.pi/2)
                widths=[.215,.215,.203,.186,.174,.184,.194,.163,.096,.065]
                return (p[0]+widths[row]*(math.sin(ang)-math.sin(a)),p[1],p[2])
            self.surface('body',[(.810,0,-.009,.215,.135),(.824,0,-.008,.215,.136),
                (.94,0,-.013,.203,.13),(1.06,0,-.014,.186,.126),(1.17,0,-.018,.174,.12),
                (1.33,0,-.017,.184,.124),(1.418,0,-.016,.194,.113),
                (1.46,0,-.017,.163,.095),(1.49,0,-.013,.096,.073),(1.508,0,-.012,.065,.059)],torso,20,(.03,math.tau-.03),open_coat,False)
            # The hood hangs down at centre back, open around the neckline.
            def hood(p,a,row):
                back=(1-math.cos(a))/2
                return (p[0],p[1]-[.149,.111,.054,.012][row]*back,p[2]-.034*back)
            self.surface('hood',[(1.456,0,-.010,.132,.130),(1.473,0,-.01,.145,.139),
                (1.495,0,-.012,.134,.119),(1.525,0,-.009,.081,.073)],'Chest',18,(.46,2*math.pi-.46),hood,False)
        else:
            self.surface('plaid',[(.906,0,-.01,.18,.118),(.948,0,-.009,.19,.126),
                (1.18,0,-.012,.167,.122),(1.38,0,-.013,.192,.128),
                (1.45,0,-.017,.173,.106),(1.510,0,-.012,.063,.06)],torso,16)
            def vest(p,a,row):
                front=max(0,math.cos(a))
                return (p[0],p[1]-(.105*front**5 if row>=6 else .012*front),p[2])
            # Open vest starts and ends on either side of the shirt placket.
            self.surface('body',[(.922,0,-.010,.195,.137),(.948,0,-.010,.197,.14),
                (1.08,0,-.013,.187,.138),(1.22,0,-.014,.189,.142),
                (1.34,0,-.016,.197,.147),(1.424,0,-.016,.198,.131),
                (1.467,0,-.015,.167,.119),(1.508,0,-.012,.082,.082)],torso,24,(.26,math.tau-.26),lambda p,a,r:vest((p[0]*1.095,p[1],p[2]),a,r),False)

    def collar(self):
        for sign in (-1,1):
            # Turned triangular collar leaf folds across the chest in two planes.
            points=[(.016,1.502,.055),(.070,1.501,.050),(.115,1.455,.082),
                    (.078,1.404,.111),(.041,1.460,.096)]
            if self.mara:
                points=[(.048,1.503,.056),(.085,1.512,.040),(.131,1.463,.077),
                        (.077,1.412,.104),(.046,1.456,.098)]
            key='hood' if self.mara else 'plaid'
            l,t,r,b=REGIONS[key]
            tex=[(.38,.08),(.68,.12),(.82,.41),(.49,.83),(.36,.5)]
            verts=[]
            for (x,y,z),(u,v) in zip(points,tex):
                verts.append(self.vert((sign*x,y,z),tuple(np.array([.12*sign,.441,.8895])/np.linalg.norm([.12,.441,.8895])),
                             ((l+u*(r-l))/512,(t+v*(b-t))/512),
                             (self.bones.index('Chest'),0,0,0),(1,0,0,0)))
            for a,b,c in [(0,1,4),(1,2,4),(2,3,4)]:
                self.faces.extend([verts[a],verts[c],verts[b]] if sign==1 else [verts[a],verts[b],verts[c]])

    def heads(self):
        if self.mara:
            # Separate tapered locks emerge from the textured donor crown. Vary
            # their sweep around both ears, leaving a clear part above the eyes.
            for side in (-1,1):
                for k,(cx,cz,y) in enumerate([(.078,.039,1.618),(.091,.001,1.591),(.079,-.044,1.584),(.052,-.078,1.589)]):
                    offset=.008*side+.004*math.sin(k)
                    self.surface('hair',[(y+offset,side*(cx+.004),cz-.012,.003,.005),
                        (y+.032+offset,side*(cx+.009),cz-.007,.014,.021),
                        (1.677,side*cx,cz,.021,.030),
                        (1.723,side*(cx-.013),cz+.011,.014,.020)],'Head',5)
        else:
            def chin(p,a,row):
                front=math.cos(a)
                rise=(1-front)*.059
                return (p[0],p[1]+rise+[0,.002,.007][row]*math.sin(a*4)**2,p[2])
            self.surface('beard',[(1.514,0,.034,.046,.059),(1.544,0,.024,.075,.087),
                (1.579,0,.019,.082,.094)],'Head',14,(-1.94,1.94),chin,False)
            for sign in (-1,1):
                self.surface('beard',[(1.578,sign*.022,.108,.013,.006),
                    (1.589,sign*.019,.109,.020,.008),(1.598,sign*.014,.106,.014,.006)],'Head',6)
            # Curved bill with its own welt, tapered crown and front patch.
            self.surface('trim',[(1.697,0,-.01,.108,.111),(1.713,0,-.01,.110,.112)],'Head',18)
            self.surface('cap',[(1.707,0,-.012,.110,.113),(1.733,0,-.012,.112,.113),
                (1.767,0,-.014,.103,.105),(1.789,0,-.016,.077,.081),
                (1.797,0,-.018,.042,.045)],'Head',18)
            self.surface('bill',[(1.691,0,.095,.090,.081),(1.699,0,.095,.094,.083),
                (1.704,0,.087,.086,.077)],'Head',12,
                warp=lambda p,a,r:(p[0],p[1]-.010*(p[0]/.095)**2-.010*(p[2]-.08)/.10,p[2]))
    def save(self):
        self.original()
        self.clothes()
        self.heads()
        self.collar()
        g=self.g
        g.views[7]=atlas(self.name,Image.open(io.BytesIO(g.views[7])).convert('RGB'))
        for i,arr in enumerate(self.data+[self.faces]): g.replace(i,arr)
        for collection in ('meshes','materials','skins','nodes'):
            g.doc[collection][0]['name']=self.name+'_'+{'meshes':'Body','materials':'Atlas','skins':'Skeleton','nodes':'Mesh'}[collection]
        g.doc['scenes'][0]['name']=self.name
        g.doc['samplers']=[dict(magFilter=9728,minFilter=9728,wrapS=33071,wrapT=33071)]
        g.doc['textures'][0]['sampler']=0
        g.doc['asset']['generator']='Closing Time / tools/market_cast/build.py'
        g.write(OUT/(self.name.lower()+'.glb'))
        print(self.name,len(self.faces)//3,'triangles')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('names',nargs='*',default=['Mara','Ben'])
    for name in parser.parse_args().names:
        if name not in ('Mara','Ben'): parser.error('expected Mara or Ben')
        Tailor(name).save()
