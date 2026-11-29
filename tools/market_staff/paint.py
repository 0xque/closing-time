"""Paint the staff desk atlas in pixel space. Each tile has a two-pixel gutter."""
from PIL import Image, ImageDraw
from random import Random
import atlas

def paint(path):
    atlas.IMAGE = Image.new("RGB", (256, 256), "#59564c")
    def tile(name, cell, size, colour):
        x,y = cell
        w,h = size
        atlas.REGIONS[name] = (x+2,y+2,w-4,h-4)
        im = Image.new("RGB",(w-4,h-4),colour)
        return im,ImageDraw.Draw(im)
    im,d = tile("laminate",(0,0),(128,64),"#836b50")
    rng = Random(2006)
    for _ in range(90):
        x,y = rng.randrange(-18,124),rng.randrange(60)
        d.line([(x,y),(x+5,y),(x+rng.randrange(7,34),y+1)],fill=rng.choice(["#80684d","#8b7356","#796449"]))
    for x,y,l in [(18,56,8),(83,52,5),(101,55,11),(27,14,7)]:
        d.line((x,y,x+l,y-1), fill="#a18a69")
    atlas.place("laminate",im)
    im,d = tile("cloth",(128,0),(64,64),"#706b49")
    for y in range(3,58,4):
        for x in range(2+(y%8),58,8):
            d.line((x,y,x+3,y),fill="#746f4c")
    d.line([(4,49),(3,33),(4,8),(9,4),(50,4)],fill="#87805a")
    d.line([(6,54),(12,56),(48,55),(55,48)],fill="#56543b")
    for x,y,l in [(12,9,7),(8,13,4),(41,49,6),(38,51,5),(13,11,4)]:
        d.line((x,y,x+l,y),fill="#91865d")
    atlas.place("cloth",im)
    im,d=tile("steel",(192,0),(64,64),"#76766a")
    for x,y,l in [(4,54,8),(7,52,4),(48,56,6),(2,8,2),(52,7,4)]:
        d.line((x,y,x+l,y-1),fill="#9a9581")
    atlas.place("steel",im)
    colours={"iron":"#494a42","trim":"#574d3f","foot":"#393a33","binding":"#59573e",
             "abs":"#aca38a","lip":"#847c68","coal":"#4d504b","glass":"#35413b",
             "nickel":"#a9a593","key":"#c6bda4","led":"#9eab6a","black":"#30342f"}
    for i,(name,c) in enumerate(colours.items()):
        im,d=tile(name,(32*i%256,64+32*(i//8)),(32,32),c)
        atlas.place(name,im)
    im,d=tile("vents",(128,96),(64,32),"#4d504b")
    for x in range(8,51,4):
        d.line((x,8,x,18),fill="#30342f",width=2)
        d.line((x+1,19,x+2,19),fill="#62645a")
    atlas.place("vents",im)
    im,d=tile("dial",(192,96),(64,64),"#9f9780")
    d.rectangle((4,2,55,14),fill="#494a40")
    d.rectangle((7,5,51,11),fill="#777e65")
    d.line((10,8,25,8),fill="#464c40")
    for i,ch in enumerate("123456789*0#"):
        x,y=5+i%3*18,18+i//3*10
        d.rectangle((x,y,x+13,y+8), fill="#45463e")
        d.rectangle((x,y,x+12,y+6), fill="#d0c6ac")
        atlas.text(d,(x+4,y),ch,"#4e4b40")
    atlas.place("dial",im)
    im,d=tile("keys",(0,160),(256,96),"#aca38a")
    def key(x,y,w,h,label='',dark=False):
        d.rectangle((x,y,x+w-1,y+h-1),fill="#686658")
        d.rectangle((x+1,y,x+w-2,y+h-3),fill="#a09882" if dark else "#c6bda5")
        if label: atlas.text(d,(x+2,y+1),label,"#59584d")
    for i in range(13):
        key(4+i*12+(i>0)*3+(i>4)*3+(i>8)*3,5,10,10,'',True)
    for row,chars in enumerate(["1234567890-=","QWERTYUIOP[]","ASDFGHJKL;'","ZXCVBNM,./"]):
        y=22+row*13
        x=4
        if row:
            key(x,y,9+row*3,12,'',True)
            x+=10+row*3
        for ch in chars:
            key(x,y,11,12,ch)
            x+=12
        key(x,y,174-x,12,'',True)
    for x,w in [(4,17),(22,14),(37,13),(51,81),(133,15),(149,25)]: key(x,74,w,12)
    for i in range(6): key(179+i%3*9,22+i//3*13,8,12,'',True)
    for x,y in [(188,61),(179,74),(188,74),(197,74)]: key(x,y,8,12)
    for i,ch in enumerate("789456123"):
        key(210+i%3*10,35+i//3*13,9,12,ch)
    for i in range(4): key(210+i*10,22,9,12,'',True)
    key(240,35,9,24); key(240,61,9,25); key(210,74,19,12,'0'); key(230,74,9,12,'.')
    for x in [215,225,235]: d.rectangle((x,11,x+3,12),fill="#686f51")
    atlas.place("keys",im)
    atlas.IMAGE.save(path)
