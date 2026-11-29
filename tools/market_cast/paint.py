"""Pixel cloth and leather painted in garment space, deterministic at 512 px."""
import io
import numpy as np
from PIL import Image, ImageDraw

# UV rectangles in pixels, independent sewn surfaces.
REGIONS = dict(lining=(248,256,320,319),bill=(322,256,380,319),body=(0,0,256,160), sleeve=(256,0,384,160), leg=(384,0,512,160),
               hood=(0,160,128,224), leather=(128,160,256,224), plaid=(256,160,384,256),
               hair=(384,160,448,224), sole=(448,160,512,224), cap=(0,224,128,288),
               bib=(128,224,192,256), trim=(192,224,248,256), beard=(384,224,448,288))

def atlas(name, original):
    mara = name == 'Mara'
    rng = np.random.default_rng(4441 if mara else 4442)
    image = Image.new('RGB',(512,512),(54,45,42))
    colors = dict(lining=(96,73,66),bill=(124,70,47),body=(170,130,55) if mara else (67,64,60), sleeve=(167,127,51) if mara else (128,83,64),
                  leg=(72,77,88) if mara else (78,82,88), hood=(153,112,46),leather=(103,76,52),
                  plaid=(125,80,61), hair=(65,45,34),sole=(60,50,43), cap=(137,77,54),
                  bib=(200,172,133),trim=(112,82,39) if mara else (93,78,69),beard=(68,49,37))
    for key,(x,y,r,b) in REGIONS.items():
        w,h=r-x,b-y
        v,u=np.mgrid[:h,:w]
        noise = rng.normal(0,2.7,(h,w))
        cloud=Image.fromarray(rng.integers(50,200,(max(3,h//9),max(3,w//9)),dtype='uint8')).resize((w,h),Image.Resampling.BILINEAR)
        light=noise+(np.asarray(cloud,dtype=float)-125)*.15
        if key in ('body','sleeve','leg','plaid','hood'):
            light+=3*np.cos(u*.20+.8*np.sin(v*.044))+1.9*((u+v)%3==0)
            light-=9*np.exp(-((v-h*.96)/(h*.04))**2)
        if key=='plaid' or (key=='sleeve' and not mara):
            light-=20*((u%23<7).astype(float)+(v%24<8))
            light+=13*((u%23==9).astype(float)+(v%24==10))
            light-=7*((u%23==17).astype(float)+(v%24==17))
        if key=='leg':
            light+=9*np.exp(-((v-h*.57)/(h*.12))**2)
            light+=5*np.sin(v*.58+3*np.cos(u*.065))*((v>h*.76)|(abs(v-h*.56)<9))
        if key in ('beard','hair'):
            light+=9*np.sin(u*1.5+2*np.sin(v*.1))+3*np.cos(u*.3+v*.11)
        tile=Image.fromarray(np.uint8(np.clip(np.array(colors[key])+light[:,:,None],0,255)))
        d=ImageDraw.Draw(tile)
        if key=='plaid':
            d.line((w//2-2,0,w//2-2,h),fill=(82,60,50))
            for yy in range(9,h,15): d.ellipse((w//2-1,yy,w//2+1,yy+2),fill=(64,51,43))
        def seam(points, hi=9):
            col=colors[key]
            for off,k in [(1,-22),(0,hi)]:
                d.line([(a+off,c+off) for a,c in points], fill=tuple(max(0,min(255,j+k)) for j in col))
        if key=='body':
            for start in [0,w//2]:
                seam([(start,27),(start+24,32),(start+48,22)])
            for cx in (101,155):
                for yy,ww,hh in ([(48,15,23),(102,20,29)] if mara else [(44,18,30),(112,18,21)]):
                    seam([(cx-ww//2,yy),(cx-ww//2,yy+hh-3),(cx,yy+hh),(cx+ww//2,yy+hh-3),(cx+ww//2,yy)])
                    d.polygon([(cx-ww//2,yy),(cx+ww//2,yy),(cx+ww//2,yy+5),(cx,yy+8),(cx-ww//2,yy+5)],fill=tuple(max(0,j-13) for j in colors[key]))
                    seam([(cx-ww//2-1,yy),(cx+ww//2+1,yy),(cx+ww//2,yy+6),(cx,yy+9),(cx-ww//2,yy+6),(cx-ww//2-1,yy)])
                    d.point((cx,yy+5),fill=(99,80,53))
            seam([(0,h-6),(w,h-6)])
            if mara:
                for i in (124,131): seam([(i,16),(i,h-2)])
                for yy in range(33,155,22): d.ellipse((126,yy,129,yy+3),fill=(85,72,51))
        if key=='leg':
            for i in (w//4,w*3//4): seam([(i,0),(i,h)])
            seam([(38,4),(46,16),(56,19)])
            seam([(0,h-5),(w,h-5)])
        if key in ('sleeve','leather','cap','hood'):
            seam([(0,h-6),(w,h-6)])
        if key=='leather':
            seam([(0,35),(30,32),(52,38),(74,38),(98,32),(127,35)])
            for yy in (29,33,37,41):
                d.line((55,yy,72,yy+2),fill=(170,139,98),width=2)
                d.point((54,yy),fill=(66,52,40))
        if key=='cap':
            d.polygon([(47,4),(81,4),(85,55),(43,55)],fill=(184,155,118))
            d.rounded_rectangle((56,28,73,41),radius=2,fill=(103,61,46),outline=(143,104,72))
            d.polygon([(59,37),(63,31),(65,35),(68,32),(71,37)],fill=(197,166,121))
            for xx in (15,25,103,112):
                for yy in range(10,52,3): d.point((xx+yy%2,yy),fill=(91,62,48))
        image.paste(tile,(x,y))
    # Only the verified original head, neck and hand islands are carried forward.
    for box,at in [((0,146,161,254),(0,320)),((163,114,329,279),(166,320)),((279,0,361,41),(338,320))]:
        image.paste(original.crop(box),at)
    stream=io.BytesIO()
    image.save(stream,format='PNG')
    return stream.getvalue()
