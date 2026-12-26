#!/usr/bin/env python3
import struct, zlib, math, random, os

OUT_DIR = os.path.join(os.path.dirname(__file__), "textures")
os.makedirs(OUT_DIR, exist_ok=True)

def _chunk(tag, data):
    c = struct.pack(">I", len(data)) + tag + data
    return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

def write_png(path, pixels, width, height, channels=3):
    color_type = 2 if channels == 3 else 6
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            idx = (y * width + x) * channels
            for c in range(channels):
                raw.append(pixels[idx + c])
    comp = zlib.compress(bytes(raw), 6)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", comp) + _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    print(f"  {os.path.basename(path)}")

def lerp(a, b, t): return a + (b - a) * t
def smooth(t): return t * t * (3 - 2 * t)

class Noise:
    def __init__(self, seed=0):
        rng = random.Random(seed)
        self.p = list(range(256)); rng.shuffle(self.p); self.p *= 2
    def _g(self, h, x, y):
        h &= 3
        return x+y if h==0 else -x+y if h==1 else x-y if h==2 else -x-y
    def n(self, x, y):
        X=int(math.floor(x))&255; Y=int(math.floor(y))&255
        xf=x-math.floor(x); yf=y-math.floor(y)
        u=smooth(xf); v=smooth(yf)
        aa=self.p[self.p[X]+Y]; ab=self.p[self.p[X]+Y+1]
        ba=self.p[self.p[X+1]+Y]; bb=self.p[self.p[X+1]+Y+1]
        x1=lerp(self._g(aa,xf,yf),self._g(ba,xf-1,yf),u)
        x2=lerp(self._g(ab,xf,yf-1),self._g(bb,xf-1,yf-1),u)
        return (lerp(x1,x2,v)+1)/2
    def fbm(self, x, y, o=6):
        val,amp,freq=0.0,0.5,1.0
        for _ in range(o):
            val+=amp*self.n(x*freq,y*freq); amp*=0.5; freq*=2.0
        return max(0.0,min(1.0,val))

def make_concrete_albedo(size=512):
    no = Noise(42); pix = []
    for y in range(size):
        for x in range(size):
            v = no.fbm(x/size*4, y/size*4, o=7)
            streak = no.fbm(x/size*20, y/size*1.5, o=3)*0.12
            v = v*0.85 + streak
            base = int(100 + v*45)
            pix += [max(0,min(255,base-5)), max(0,min(255,base)), max(0,min(255,base-8))]
    write_png(os.path.join(OUT_DIR,"concrete_albedo.png"), pix, size, size)

def make_concrete_normal(size=512):
    no = Noise(99)
    h = [[no.fbm(x/size*8, y/size*8, o=5) for x in range(size)] for y in range(size)]
    pix = []
    for y in range(size):
        for x in range(size):
            nx=h[y][(x-1)%size]-h[y][(x+1)%size]; ny=h[(y-1)%size][x]-h[(y+1)%size][x]; nz=0.25
            ln=math.sqrt(nx*nx+ny*ny+nz*nz)+1e-9; nx/=ln; ny/=ln; nz/=ln
            pix += [int((nx*.5+.5)*255), int((ny*.5+.5)*255), int((nz*.5+.5)*255)]
    write_png(os.path.join(OUT_DIR,"concrete_normal.png"), pix, size, size)

def make_concrete_rough(size=512):
    no = Noise(7); pix = []
    for y in range(size):
        for x in range(size):
            v = no.fbm(x/size*6, y/size*6, o=4)
            val = int(180 + v*60); pix += [val, val, val]
    write_png(os.path.join(OUT_DIR,"concrete_rough.png"), pix, size, size)

def make_metal_albedo(size=512):
    no = Noise(13); pix = []
    for y in range(size):
        for x in range(size):
            v = no.fbm(x/size*8, y/size*8, o=5)
            rust = no.fbm(x/size*3, y/size*3, o=3)
            t = max(0.0, min(1.0, (rust-0.62)*5)) if rust>0.62 else 0.0
            r=int(lerp(45,90,t)+v*15); g=int(lerp(48,45,t)+v*10); b=int(lerp(50,25,t)+v*8)
            pix += [max(0,min(255,r)), max(0,min(255,g)), max(0,min(255,b))]
    write_png(os.path.join(OUT_DIR,"metal_albedo.png"), pix, size, size)

def make_metal_normal(size=512):
    no = Noise(55)
    h = [[(no.fbm(x/size*30,y/size*2,o=3)*0.4+no.fbm(x/size*6,y/size*6,o=4)*0.6) for x in range(size)] for y in range(size)]
    pix = []
    for y in range(size):
        for x in range(size):
            nx=h[y][(x-1)%size]-h[y][(x+1)%size]; ny=h[(y-1)%size][x]-h[(y+1)%size][x]; nz=0.3
            ln=math.sqrt(nx*nx+ny*ny+nz*nz)+1e-9; nx/=ln; ny/=ln; nz/=ln
            pix += [int((nx*.5+.5)*255), int((ny*.5+.5)*255), int((nz*.5+.5)*255)]
    write_png(os.path.join(OUT_DIR,"metal_normal.png"), pix, size, size)

def make_metal_rough(size=512):
    no = Noise(23); pix = []
    for y in range(size):
        for x in range(size):
            v = no.fbm(x/size*5, y/size*5, o=4)
            val = int(120+v*80); pix += [val,val,val]
    write_png(os.path.join(OUT_DIR,"metal_rough.png"), pix, size, size)

def make_glass_albedo(size=256):
    no = Noise(77); pix = []
    for y in range(size):
        for x in range(size):
            v = no.fbm(x/size*3, y/size*3, o=3)*0.15
            pix += [int(20+v*30), int(25+v*30), int(35+v*40)]
    write_png(os.path.join(OUT_DIR,"glass_albedo.png"), pix, size, size)

def make_wood_albedo(size=512):
    no = Noise(31); pix = []
    for y in range(size):
        for x in range(size):
            grain = no.fbm(x/size*0.5, y/size*20, o=4)
            knot = no.fbm(x/size*2, y/size*2, o=2)
            v = grain*0.7 + knot*0.3
            pix += [max(0,min(255,int(80+v*50))), max(0,min(255,int(55+v*35))), max(0,min(255,int(30+v*20)))]
    write_png(os.path.join(OUT_DIR,"wood_albedo.png"), pix, size, size)

def make_floor_albedo(size=512):
    no = Noise(88); pix = []
    for y in range(size):
        for x in range(size):
            v = no.fbm(x/size*5, y/size*5, o=6)
            crack = no.fbm(x/size*15, y/size*15, o=2)
            base = int(75+v*40)
            if crack > 0.72: base = max(0, base-30)
            pix += [max(0,base-3), base, max(0,base-5)]
    write_png(os.path.join(OUT_DIR,"floor_albedo.png"), pix, size, size)

def make_wall_inscription(w=1024, h=256):
    no = Noise(42)
    bg = [(max(0,int(55+no.fbm(x/w*8,y/h*8,o=5)*30)-3), int(55+no.fbm(x/w*8,y/h*8,o=5)*30), max(0,int(55+no.fbm(x/w*8,y/h*8,o=5)*30)-6)) for y in range(h) for x in range(w)]
    # Simple font: dict of char -> list of (x,y) pixel offsets in 5x7 grid
    F = {' ':[],'.':[( 2,6)],"'":[(2,0),(2,1)],'-':[(i,3) for i in range(5)],
         'O':[(j,0) for j in [1,2,3]]+[(0,i) for i in [1,2,3,4,5]]+[(4,i) for i in [1,2,3,4,5]]+[(j,6) for j in [1,2,3]],
         'T':[(j,0) for j in range(5)]+[(2,i) for i in range(1,7)],
         'S':[(j,0) for j in [1,2,3,4]]+ [(0,1),(0,2),(1,3),(2,3),(3,3),(4,4),(4,5),(0,6),(1,6),(2,6),(3,6)],
         'E':[(j,0) for j in range(5)]+[(0,i) for i in range(7)]+[(1,3),(2,3),(1,6),(2,6),(3,6),(4,6)],
         'L':[(0,i) for i in range(7)]+[(j,6) for j in range(1,5)],
         'I':[(j,0) for j in range(5)]+[(2,i) for i in range(1,6)]+[(j,6) for j in range(5)],
         'o':[(j,2) for j in [1,2,3]]+[(0,i) for i in [3,4,5]]+[(4,i) for i in [3,4,5]]+[(j,6) for j in [1,2,3]],
         'n':[(j,2) for j in [0,1,2,3]]+[(0,i) for i in [3,4,5,6]]+[(4,i) for i in [3,4,5,6]],
         'l':[(1,i) for i in range(7)]+[(2,6)],
         'y':[(0,2),(4,2),(0,3),(4,3),(1,4),(3,4),(2,5),(2,6)],
         't':[(1,0),(1,1),(0,2),(1,2),(2,2),(3,2),(1,3),(1,4),(1,5),(2,6)],
         'h':[(0,i) for i in range(7)]+[(1,2),(2,2),(3,2),(4,3),(4,4),(4,5),(4,6)],
         's':[(1,2),(2,2),(3,2),(0,3),(1,4),(2,4),(3,4),(4,5),(0,6),(1,6),(2,6),(3,6)],
         'e':[(1,2),(2,2),(3,2),(0,3),(4,3),(0,4),(1,4),(2,4),(3,4),(4,4),(0,5),(1,6),(2,6),(3,6)],
         'w':[(0,2),(4,2),(0,3),(4,3),(0,4),(2,4),(4,4),(1,5),(3,5),(0,6),(2,6),(4,6)],
         'i':[(2,0),(2,2),(2,3),(2,4),(2,5),(2,6)],
         'r':[(0,2),(1,2),(2,2),(3,2),(0,3),(0,4),(0,5),(0,6)],
         'k':[(0,i) for i in range(7)]+[(3,2),(2,3),(3,4),(4,5)],
         'g':[(1,2),(2,2),(3,2),(4,2),(0,3),(4,3),(0,4),(4,4),(1,5),(2,5),(3,5),(4,5),(4,6),(1,7),(2,7),(3,7)],
         'f':[(2,0),(3,0),(1,1),(1,2),(0,3),(1,3),(2,3),(1,4),(1,5),(1,6)],
         'a':[(1,2),(2,2),(3,2),(4,2),(4,3),(1,4),(2,4),(3,4),(4,4),(0,5),(4,5),(1,6),(2,6),(3,6),(4,6)],
         'c':[(1,2),(2,2),(3,2),(0,3),(0,4),(0,5),(1,6),(2,6),(3,6)],
         'u':[(0,2),(4,2),(0,3),(4,3),(0,4),(4,4),(0,5),(4,5),(1,6),(2,6),(3,6),(4,6)],
         'p':[(0,2),(1,2),(2,2),(3,2),(0,3),(4,3),(0,4),(4,4),(0,5),(1,5),(2,5),(3,5),(0,6),(0,7)],
         'd':[(4,0),(4,1),(1,2),(2,2),(3,2),(4,2),(0,3),(4,3),(0,4),(4,4),(0,5),(4,5),(1,6),(2,6),(3,6),(4,6)],
         'b':[(0,i) for i in range(7)]+[(1,2),(2,2),(3,2),(4,3),(4,4),(1,5),(2,5),(3,5)],
         'm':[(0,2),(1,2),(3,2),(4,2),(0,3),(2,3),(4,3),(0,4),(2,4),(4,4),(0,5),(4,5),(0,6),(4,6)],
         'v':[(0,2),(4,2),(0,3),(4,3),(0,4),(4,4),(1,5),(3,5),(2,6)],
         'x':[(0,2),(4,2),(1,3),(3,3),(2,4),(1,5),(3,5),(0,6),(4,6)],
         'A':[(2,0),(1,1),(3,1),(0,2),(4,2),(0,3),(1,3),(2,3),(3,3),(4,3),(0,4),(4,4),(0,5),(4,5)],
         'B':[(0,i) for i in range(7)]+[(1,0),(2,0),(3,0),(4,1),(4,2),(1,3),(2,3),(3,3),(4,4),(4,5),(1,6),(2,6),(3,6)],
         'C':[(1,0),(2,0),(3,0),(0,1),(0,2),(0,3),(0,4),(0,5),(1,6),(2,6),(3,6)],
         'D':[(0,i) for i in range(7)]+[(1,0),(2,0),(3,0),(4,1),(4,2),(4,3),(4,4),(4,5),(1,6),(2,6),(3,6)],
         'F':[(0,i) for i in range(7)]+[(1,0),(2,0),(3,0),(4,0),(1,3),(2,3)],
         'G':[(1,0),(2,0),(3,0),(0,1),(0,2),(0,3),(2,3),(3,3),(4,3),(0,4),(4,4),(0,5),(4,5),(1,6),(2,6),(3,6)],
         'H':[(0,i) for i in range(7)]+[(4,i) for i in range(7)]+[(1,3),(2,3),(3,3)],
         'M':[(0,i) for i in range(7)]+[(4,i) for i in range(7)]+[(1,1),(3,1),(2,2)],
         'N':[(0,i) for i in range(7)]+[(4,i) for i in range(7)]+[(1,1),(2,2),(3,3)],
         'P':[(0,i) for i in range(7)]+[(1,0),(2,0),(3,0),(4,1),(4,2),(1,3),(2,3),(3,3)],
         'R':[(0,i) for i in range(7)]+[(1,0),(2,0),(3,0),(4,1),(4,2),(1,3),(2,3),(3,3),(3,4),(4,5),(4,6)],
         'U':[(0,i) for i in range(6)]+[(4,i) for i in range(6)]+[(1,6),(2,6),(3,6)],
         'W':[(0,i) for i in range(7)]+[(4,i) for i in range(7)]+[(1,5),(3,5),(2,4)],
         'V':[(0,0),(4,0),(0,1),(4,1),(0,2),(4,2),(1,3),(3,3),(1,4),(3,4),(2,5),(2,6)],
         'Y':[(0,0),(4,0),(0,1),(4,1),(1,2),(3,2),(2,3),(2,4),(2,5),(2,6)],
         '1':[(2,0),(2,1),(2,2),(2,3),(2,4),(2,5),(2,6),(1,1)],
         '9':[(1,0),(2,0),(3,0),(0,1),(4,1),(0,2),(4,2),(1,3),(2,3),(3,3),(4,3),(4,4),(4,5),(1,6),(2,6),(3,6)],
         '8':[(1,0),(2,0),(3,0),(0,1),(4,1),(0,2),(4,2),(1,3),(2,3),(3,3),(0,4),(4,4),(0,5),(4,5),(1,6),(2,6),(3,6)],
         '7':[(j,0) for j in range(5)]+[(4,1),(3,2),(2,3),(2,4),(2,5),(2,6)],
         '4':[(0,0),(0,1),(0,2),(0,3),(1,3),(2,3),(3,3),(4,3),(3,0),(3,1),(3,2),(3,4),(3,5),(3,6)],
         'J':[(2,0),(3,0),(4,0),(3,1),(3,2),(3,3),(3,4),(0,5),(3,5),(1,6),(2,6)],
    }
    def put_text(pix, text, x, y, col, sc=1):
        cx = x
        for ch in text:
            for (gx,gy) in F.get(ch,[]):
                for sy in range(sc):
                    for sx in range(sc):
                        px=cx+gx*sc+sx; py=y+gy*sc+sy
                        if 0<=px<w and 0<=py<h:
                            pix[py*w+px]=col
            cx += 5*sc+sc
    pix = list(bg)
    COL1=(210,205,190); COL2=(160,155,145); COL3=(90,88,82)
    put_text(pix,"Only those who will risk going too far",10,10,COL1,2)
    put_text(pix,"can possibly find out how far one can go",10,32,COL1,2)
    put_text(pix,"T.S. Eliot - Capt. Bradford Shirai 1994",10,54,COL2,2)
    put_text(pix,"CANNOT ESCAPE FROM BELOW",15,100,COL3,2)
    put_text(pix,"DAY 847 - STILL WATCHING",15,125,COL3,2)
    put_text(pix,"W.T. GARRISON  OPS 1979-1986",15,150,COL3,2)
    put_text(pix,"SEMPER VIGILANS - FOR GOD AND COUNTRY",15,175,COL3,2)
    flat=[]
    for (r2,g2,b2) in pix: flat+=[r2,g2,b2]
    write_png(os.path.join(OUT_DIR,"wall_inscription.png"), flat, w, h)

if __name__=="__main__":
    print("Generating textures...")
    make_concrete_albedo(); make_concrete_normal(); make_concrete_rough()
    make_metal_albedo(); make_metal_normal(); make_metal_rough()
    make_glass_albedo(); make_wood_albedo(); make_floor_albedo()
    make_wall_inscription()
    print("Done.")
