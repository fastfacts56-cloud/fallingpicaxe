"""
hud.py – drawn on the real SCREEN surface so it's immune to viewport crop.
"""
import pygame, math, random
from constants import BLOCK_SIZE

# ═══════════════════════════════════════════════════════════
#  Helpers
# ═══════════════════════════════════════════════════════════

def _ease_out_back(t):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3*(t-1)**3 + c1*(t-1)**2

def _ease_out_cubic(t):
    return 1 - (1-t)**3

def _ease_in_out(t):
    return t*t*(3-2*t)

def render_outlined(text, font, fg, outline=(0,0,0), ow=2):
    base = font.render(text, True, fg)
    w, h = base.get_size()
    surf = pygame.Surface((w+ow*2, h+ow*2), pygame.SRCALPHA)
    for dx in range(-ow, ow+1):
        for dy in range(-ow, ow+1):
            if dx or dy:
                surf.blit(font.render(text, True, outline), (dx+ow, dy+ow))
    surf.blit(base, (ow, ow))
    return surf

def fit_font(text, max_px_w, start_size, min_size=12):
    """Return a font whose rendered width fits max_px_w."""
    size = start_size
    while size >= min_size:
        f = pygame.font.Font(None, size)
        if f.size(text)[0] <= max_px_w:
            return f
        size -= 2
    return pygame.font.Font(None, min_size)

def draw_heart(surf, color, cx, cy, size, alpha=255):
    h = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
    col = (*color[:3], alpha)
    pygame.draw.circle(h, col, (size//2, size//2), size//2)
    pygame.draw.circle(h, col, (size*3//2, size//2), size//2)
    pygame.draw.polygon(h, col, [(0,size//2),(size*2,size//2),(size,size*2-2)])
    surf.blit(h, (cx-size, cy-size//2))

def draw_rrect(surf, color, rect, r=12, alpha=200):
    s = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
    pygame.draw.rect(s, (*color[:3], alpha), (0,0,rect[2],rect[3]), border_radius=r)
    surf.blit(s, (rect[0], rect[1]))


# ═══════════════════════════════════════════════════════════
#  HeartFloat
# ═══════════════════════════════════════════════════════════
class HeartFloat:
    COLORS = [(255,80,120),(255,40,80),(255,120,180),(255,200,220),(220,40,100)]
    def __init__(self, sw, sh):
        self.sw,self.sh = sw,sh
        self.x  = float(random.randint(int(sw*.1),int(sw*.9)))
        self.y  = float(sh-random.randint(40,int(sh*.15)))
        self.vy = random.uniform(-sh*.18,-sh*.08)
        self.vx = random.uniform(-sw*.02,sw*.02)
        self.size = random.randint(int(sw*.016),int(sw*.04))
        self.life = random.uniform(1200,2400)
        self.t0  = pygame.time.get_ticks(); self.tp=self.t0
        self.color=random.choice(self.COLORS)
        self.wo=random.uniform(0,math.pi*2); self.ws=random.uniform(2.5,5.0)
        self.finished=False
    def update(self):
        now=pygame.time.get_ticks()
        if now-self.t0>=self.life: self.finished=True; return
        dt=(now-self.tp)/1000.0; self.tp=now
        age=(now-self.t0)/1000.0
        self.y+=self.vy*dt
        self.x+=self.vx*dt+math.sin(age*self.ws+self.wo)*self.sw*.012*dt
    def draw(self,screen):
        if self.finished: return
        age=pygame.time.get_ticks()-self.t0; prog=age/self.life
        alpha=max(0,int(255*(1.-max(0.,(prog-.55)/.45))))
        sz=max(4,int(self.size*(1.+.15*math.sin(prog*math.pi*4))))
        draw_heart(screen,self.color,int(self.x),int(self.y),sz,alpha)


# ═══════════════════════════════════════════════════════════
#  Announcement (username auto-fits, action line)
# ═══════════════════════════════════════════════════════════
class Announcement:
    def __init__(self, username, action, sw, sh,
                 accent=(255,215,50), duration=3000, username_color=None):
        self.username=username; self.action=action
        self.accent=accent; self.ucolor=username_color or accent
        self.duration=duration; self.sw,self.sh=sw,sh
        self.t0=pygame.time.get_ticks(); self.finished=False
        self.base_y=int(sh*.30)

        # Auto-fit username: start large, shrink if too wide
        max_u_w = int(sw * 0.88)
        base_u_size = max(28, int(sh*0.060))
        self.ufont = fit_font(username, max_u_w, base_u_size, min_size=20)

        max_a_w = int(sw * 0.92)
        base_a_size = max(20, int(sh*0.038))
        self.afont = fit_font(action, max_a_w, base_a_size, min_size=16)

    def _upulse(self,t):
        r,g,b=self.ucolor; p=.88+.12*math.sin(t*math.pi*8)
        return (min(255,int(r*p)),min(255,int(g*p)),min(255,int(b*p)))

    def update(self):
        if pygame.time.get_ticks()-self.t0>=self.duration: self.finished=True

    def draw(self,screen):
        if self.finished: return
        now=pygame.time.get_ticks(); age=now-self.t0; t=age/self.duration
        fade=max(0,int(255*(1.-max(0.,(t-.72)/.28))))
        u_in=min(1.,t/.12); u_ease=_ease_out_back(u_in)
        bounce=(1.+.025*math.sin(t*math.pi*14)) if u_in>=1. else u_ease
        ucol=self._upulse(t)
        gbase=self.ufont.render(self.username,True,tuple(max(0,c-80) for c in ucol))
        ubase=render_outlined(self.username,self.ufont,ucol,(0,0,0),ow=4)
        uw_,uh_=ubase.get_width()+12,ubase.get_height()+12
        uraw=pygame.Surface((uw_,uh_),pygame.SRCALPHA)
        for gx,gy in [(-3,-3),(3,-3),(-3,3),(3,3),(0,4),(4,0),(-4,0),(0,-4)]:
            gc=gbase.copy(); gc.set_alpha(55); uraw.blit(gc,(6+gx,6+gy))
        uraw.blit(ubase,(6,6)); uraw.set_alpha(fade)
        uw=max(1,int(uw_*bounce)); uh=max(1,int(uh_*bounce))
        uscaled=pygame.transform.smoothscale(uraw,(uw,uh))
        u_slide=self.base_y-int(120*max(0,1-u_ease))-uh//2
        screen.blit(uscaled,(self.sw//2-uw//2,u_slide))
        a_in=max(0.,min(1.,(t-.08)/.12)); a_ease=_ease_out_cubic(a_in)
        asurf=render_outlined(self.action,self.afont,(255,255,255),(0,0,0),ow=3)
        asurf.set_alpha(fade)
        screen.blit(asurf,(self.sw//2-asurf.get_width()//2,
                           u_slide+uh+8+int((1.-a_ease)*50)))


# ═══════════════════════════════════════════════════════════
#  Ore glow flash  (when a new ore is collected)
# ═══════════════════════════════════════════════════════════
class OreGlow:
    """Tracks per-ore glow timing when count increases."""
    DURATION = 800  # ms

    def __init__(self):
        self._glow = {}   # ore_key -> start_ms

    def trigger(self, key):
        self._glow[key] = pygame.time.get_ticks()

    def alpha(self, key):
        """0-255 glow alpha for this ore (0 = no glow)."""
        t0 = self._glow.get(key)
        if t0 is None: return 0
        age = pygame.time.get_ticks() - t0
        if age >= self.DURATION: return 0
        # Pulse: bright flash then fade
        p = age / self.DURATION
        return max(0, int(255 * math.sin(p * math.pi)))


# ═══════════════════════════════════════════════════════════
#  Rank weights & display
# ═══════════════════════════════════════════════════════════
RANK_WEIGHTS = {
    "TNT":5, "BIG":8, "PICKAXE":8,
    "RAIN":15, "FLIP":12, "RUSH":12,
    "SUPER":60, "SUB":80, "LIKE":10,
    # NUKE intentionally omitted (top-1 only, no points)
}

RANK_COLORS = [(255,215,50),(192,192,192),(205,127,50)]
RANK_GLOW   = [(255,200,0),(160,160,160),(160,90,20)]
RANK_MEDAL  = ["#1","#2","#3"]   # text fallback


class RankDisplay:
    def __init__(self):
        self._prev_top3=[]
        self._flash={}
        self._anim_start=pygame.time.get_ticks()
        # Try loading medal images
        self._medal_imgs = []
        try:
            from pathlib import Path
            base = Path(__file__).parent / "assets"
            for fn in ("crown.png","silver.png","bronze.png"):
                self._medal_imgs.append(pygame.image.load(str(base/fn)).convert_alpha())
        except Exception:
            self._medal_imgs = []

    def _notify(self,top3):
        new=[u for u,_ in top3]; old=[u for u,_ in self._prev_top3]
        for n in new:
            if n not in old or new.index(n)<old.index(n):
                self._flash[n]=pygame.time.get_ticks()+1200
        self._prev_top3=top3[:]
        self._anim_start=pygame.time.get_ticks()

    def draw(self,screen,sw,sh,leaderboard):
        if not leaderboard: return
        now=pygame.time.get_ticks()
        top3=sorted(leaderboard.items(),key=lambda x:-x[1])[:3]
        if top3!=self._prev_top3: self._notify(top3)

        PAD   =int(sw*.018); ROW_H=int(sh*.042)
        BOX_W =int(sw*.37)
        title_font=pygame.font.Font(None,max(16,int(sh*.028)))
        BOX_H =PAD*2+title_font.size("X")[1]+8+ROW_H*len(top3)+PAD
        bx=sw-BOX_W-PAD; by=PAD

        draw_rrect(screen,(10,10,20),(bx,by,BOX_W,BOX_H),r=14,alpha=190)
        # Pulsing border
        pulse=0.5+0.5*math.sin(now/350)
        bs=pygame.Surface((BOX_W,BOX_H),pygame.SRCALPHA)
        pygame.draw.rect(bs,(255,215,50,int(70+110*pulse)),(0,0,BOX_W,BOX_H),2,border_radius=14)
        screen.blit(bs,(bx,by))

        title=render_outlined("TOP MINERS",title_font,(255,215,80),(0,0,0),ow=2)
        screen.blit(title,(bx+BOX_W//2-title.get_width()//2,by+PAD))
        ty=by+PAD+title.get_height()+8

        anim_t=min(1.,(now-self._anim_start)/400)
        ease=1-(1-anim_t)**3

        for i,(uname,score) in enumerate(top3):
            mcol=RANK_COLORS[i]; gcol=RANK_GLOW[i]
            row_y=ty+i*ROW_H
            ox=int((1-ease)*70)   # slide-in from right

            # Flash row bg on rank-up
            if self._flash.get(uname,0)>now:
                fp=1.-(self._flash[uname]-now)/1200
                fa=int(160*math.sin(fp*math.pi))
                fs=pygame.Surface((BOX_W-4,ROW_H-2),pygame.SRCALPHA)
                fs.fill((*gcol,fa)); screen.blit(fs,(bx+2-ox,row_y))

            # Medal image or glow ring for #1
            base_sz=ROW_H-6
            if i==0:
                gp=0.5+0.5*math.sin(now/250); fy=int(math.sin(now/300)*2)
                gr=pygame.Surface((ROW_H,ROW_H),pygame.SRCALPHA)
                pygame.draw.circle(gr,(255,215,50,int(110*gp)),(ROW_H//2,ROW_H//2),ROW_H//2-1)
                screen.blit(gr,(bx+PAD//2-ox,row_y+fy))
                medal_scale=1.+.08*math.sin(now/200)
                sz=int(base_sz*medal_scale)
            else:
                sz=base_sz; fy=0

            if self._medal_imgs and i<len(self._medal_imgs):
                med=pygame.transform.smoothscale(self._medal_imgs[i],(sz,sz))
            else:
                med_f=pygame.font.Font(None,max(14,sz-2))
                med=render_outlined(RANK_MEDAL[i],med_f,mcol,(0,0,0),ow=2)
            screen.blit(med,(bx+PAD-ox, row_y+(ROW_H-med.get_height())//2+fy))

            # Username – auto-fit
            text_max=BOX_W-PAD*3-base_sz-52
            name_str=uname[:18]+"…" if len(uname)>18 else uname
            u_font=fit_font(name_str,text_max,max(14,int(sh*.026)),min_size=11)
            ucol=mcol if i==0 else (220,220,220)
            usurf=render_outlined(name_str,u_font,ucol,(0,0,0),ow=1)
            screen.blit(usurf,(bx+PAD+base_sz+6-ox,
                               row_y+(ROW_H-usurf.get_height())//2))

            sc_font=fit_font(f"{score}pt",50,max(12,int(sh*.022)),min_size=10)
            sc=render_outlined(f"{score}pt",sc_font,(160,255,160),(0,0,0),ow=1)
            screen.blit(sc,(bx+BOX_W-sc.get_width()-PAD-ox,
                            row_y+(ROW_H-sc.get_height())//2))

        # Return bottom Y so CmdInfo panel can anchor below
        return by+BOX_H


# ═══════════════════════════════════════════════════════════
#  CmdInfo rotating panel
# ═══════════════════════════════════════════════════════════
CMD_INFOS = [
    ("TNT",        "Drop a TNT on the pickaxe!",       (255,100,50)),
    ("SUBSCRIBE(delay)",        "Subscribe → Giant TNT(only sometime work)!",            (255,215,50)),
    ("SUPERCHAT",      "Super Chat → 10 TNTs!",             (255,200,50)),
    ("LIKE",       "Like → Floating hearts!",           (255,80,130)),
    ("RAIN",       "TNT Rain – 15 bombs!",              (255,140,30)),
    ("NUKE",       "top #1 only! Nuke everything!",         (255,50,50)),
    ("FLIP",       "Flip gravity for 5 sec",            (180,80,255)),
    ("RUSH",       "3× speed burst (4 sec)",            (255,255,50)),
    ("BIG",        "Enlarge the pickaxe!",              (255,140,0)),
    ("DIAMOND",    "Upgrade to Diamond Pickaxe!",       (80,220,255)),
    ("NETHERITE",  "Upgrade to Netherite Pickaxe!",     (200,100,255)),
    ("IRON",       "Upgrade to Iron Pickaxe!",          (180,200,220)),
    ("STONE",      "Upgrade to Stone Pickaxe!",         (200,200,200)),
    ("GOLD",       "Upgrade to Golden Pickaxe!",        (255,220,50)),
]

class CmdInfo:
    CYCLE_MS   = 4000    # ms per command shown
    ANIM_MS    = 400     # slide-in/out transition

    def __init__(self):
        self._idx      = 0
        self._t_start  = pygame.time.get_ticks()
        self._prev_idx = -1

    def _progress(self, now):
        """0→1 within current cycle, wraps every CYCLE_MS."""
        return ((now - self._t_start) % self.CYCLE_MS) / self.CYCLE_MS

    def draw(self, screen, sw, sh, top_y):
        now = pygame.time.get_ticks()

        # Advance index every CYCLE_MS
        cycle_idx = (now - self._t_start) // self.CYCLE_MS
        self._idx = int(cycle_idx) % len(CMD_INFOS)

        PAD   = int(sw * .018)
        BOX_W = int(sw * .37)
        bx    = sw - BOX_W - PAD
        by    = top_y + PAD // 2

        cmd_str, info_str, accent = CMD_INFOS[self._idx]

        prog = self._progress(now)

        # Slide-in for first ANIM_MS, slide-out for last ANIM_MS
        if prog < self.ANIM_MS / self.CYCLE_MS:
            t_anim = prog / (self.ANIM_MS / self.CYCLE_MS)
            slide  = int((1-_ease_out_cubic(t_anim)) * 40)
            alpha  = int(255 * _ease_out_cubic(t_anim))
        elif prog > 1 - self.ANIM_MS / self.CYCLE_MS:
            t_anim = (1 - prog) / (self.ANIM_MS / self.CYCLE_MS)
            slide  = int((1-_ease_out_cubic(t_anim)) * 40)
            alpha  = int(255 * _ease_out_cubic(t_anim))
        else:
            slide  = 0
            alpha  = 255

        # Auto-fit fonts to BOX_W
        cmd_font  = fit_font(cmd_str,  BOX_W - PAD*2, max(14, int(sh*.024)), min_size=11)
        info_font = fit_font(info_str, BOX_W - PAD*2, max(12, int(sh*.022)), min_size=10)

        cmd_surf  = render_outlined(cmd_str,  cmd_font,  accent,       (0,0,0), ow=2)
        info_surf = render_outlined(info_str, info_font, (210,210,210),(0,0,0), ow=1)

        # Dynamic panel height
        title_font = pygame.font.Font(None, max(13, int(sh*.022)))
        title_surf = render_outlined("CMD INFO", title_font, (180,180,255),(0,0,0), ow=1)
        BOX_H = PAD*2 + title_surf.get_height()+4 + cmd_surf.get_height()+4 + info_surf.get_height() + PAD

        # Draw panel
        panel = pygame.Surface((BOX_W, BOX_H), pygame.SRCALPHA)
        pygame.draw.rect(panel,(10,10,30,int(185*alpha/255)),
                         (0,0,BOX_W,BOX_H),border_radius=12)
        # Border tinted with accent
        ar,ag,ab = accent
        pygame.draw.rect(panel,(ar,ag,ab,int(90*alpha/255)),
                         (0,0,BOX_W,BOX_H),2,border_radius=12)
        screen.blit(panel,(bx, by + slide))

        # Title
        ts = title_surf.copy(); ts.set_alpha(alpha)
        screen.blit(ts,(bx+PAD, by+PAD+slide))
        ty = by+PAD+title_surf.get_height()+4+slide

        # Command (coloured, accent)
        cs = cmd_surf.copy(); cs.set_alpha(alpha)
        screen.blit(cs,(bx+PAD, ty))
        ty += cmd_surf.get_height()+4

        # Info line
        is_ = info_surf.copy(); is_.set_alpha(alpha)
        screen.blit(is_,(bx+PAD, ty))


# ═══════════════════════════════════════════════════════════
#  Depth milestones
# ═══════════════════════════════════════════════════════════
DEPTH_MILESTONES=[25,50,100,200,300,500,750,1000,1500,2000,3000,5000]
MILESTONE_COLORS={
    25:(180,230,180),50:(150,220,150),100:(100,220,255),200:(80,180,255),
    300:(60,140,255),500:(200,80,255),750:(255,80,200),1000:(255,220,50),
    1500:(255,160,30),2000:(255,80,30),3000:(255,30,30),5000:(200,50,255),
}


# ═══════════════════════════════════════════════════════════
#  Main HUD
# ═══════════════════════════════════════════════════════════
class Hud:
    def __init__(self, texture_atlas, atlas_items):
        self.texture_atlas=texture_atlas; self.atlas_items=atlas_items
        self.amounts={"coal":0,"iron_ingot":0,"copper_ingot":0,
                      "gold_ingot":0,"redstone":0,"lapis_lazuli":0,
                      "diamond":0,"emerald":0}
        self._ann=[]
        self._hearts=[]
        self._depth_hit=set()
        self.rank_display=RankDisplay()
        self.cmd_info=CmdInfo()
        self._ore_glow=OreGlow()

    # ── Public API ─────────────────────────────────────────

    def add_announcement(self, username, action, sw, sh,
                         accent=(255,215,50), duration=3000, username_color=None):
        self._ann.append(Announcement(username,action,sw,sh,accent,duration,username_color))

    def add_hearts(self, sw, sh, count=20):
        for _ in range(count): self._hearts.append(HeartFloat(sw,sh))

    def update_amounts(self, d):
        for k,v in d.items():
            if self.amounts.get(k,0)!=v:
                self._ore_glow.trigger(k)
            self.amounts[k]=v

    def notify_ore_collected(self, ore_key):
        """Call after incrementing ore count to trigger glow."""
        self._ore_glow.trigger(ore_key)

    # ── Draw (on real screen) ──────────────────────────────

    def draw(self, screen, sw, sh, pickaxe_y, fsa, fs_mode, leaderboard):
        self._draw_inventory(screen, sw, sh)
        self._draw_depth(screen, sw, sh, pickaxe_y, fsa, fs_mode)
        for h in self._hearts: h.update(); h.draw(screen)
        self._hearts=[h for h in self._hearts if not h.finished]
        for a in self._ann: a.update(); a.draw(screen)
        self._ann=[a for a in self._ann if not a.finished]
        rank_bottom = self.rank_display.draw(screen, sw, sh, leaderboard)
        if rank_bottom:
            self.cmd_info.draw(screen, sw, sh, rank_bottom)

    # ── Inventory ──────────────────────────────────────────

    def _draw_inventory(self, screen, sw, sh):
        ICON=int(sh*.033); PAD=int(sh*.007)
        font=pygame.font.Font(None,max(14,int(sh*.028)))
        x,y=int(sw*.030),int(sh*.016)

        for ore,amt in self.amounts.items():
            if ore not in self.atlas_items["item"]: continue
            icon=pygame.transform.scale(
                self.texture_atlas.subsurface(pygame.Rect(self.atlas_items["item"][ore])),
                (ICON,ICON))
            screen.blit(icon,(x,y))

            # Glow effect on number when ore collected
            glow_alpha=self._ore_glow.alpha(ore)
            txt_col=(255,255,255)
            num_surf=render_outlined(str(amt),font,txt_col,(0,0,0),2)

            if glow_alpha>0:
                # White glow overlay behind the number
                glow_surf=pygame.Surface((num_surf.get_width()+12,num_surf.get_height()+12),pygame.SRCALPHA)
                gc=min(255,200+glow_alpha//5)
                pygame.draw.rect(glow_surf,(gc,gc,255,glow_alpha),
                                 (0,0,glow_surf.get_width(),glow_surf.get_height()),
                                 border_radius=6)
                screen.blit(glow_surf,(x+ICON+PAD-6,
                                       y+(ICON-glow_surf.get_height())//2))
                # Bright text during glow
                num_surf=render_outlined(str(amt),font,(255,255,200),(0,0,0),2)

            screen.blit(num_surf,(x+ICON+PAD,y+(ICON-num_surf.get_height())//2))
            y+=ICON+PAD

    # ── Depth & Speed ──────────────────────────────────────

    def _draw_depth(self, screen, sw, sh, pickaxe_y, fsa, fs_mode):
        font=pygame.font.Font(None,max(14,int(sh*.030)))
        depth=-int(pickaxe_y//BLOCK_SIZE)

        for m in DEPTH_MILESTONES:
            if depth>=m and m not in self._depth_hit:
                self._depth_hit.add(m)
                col=MILESTONE_COLORS.get(m,(255,255,255))
                act=f">> {m} BLOCKS DEEP! <<" if m>=1000 else f"{m} blocks deep!"
                self.add_announcement("DEPTH",act,sw,sh,accent=col,duration=3400,username_color=col)

        ICON=int(sh*.033); PAD=int(sh*.007)
        x=int(sw*.030)
        y=int(sh*.016)+len(self.amounts)*(ICON+PAD)+PAD

        ds=render_outlined(f"Y: {depth}",font,(255,255,255),(0,0,0),2)
        screen.blit(ds,(x,y)); y+=ds.get_height()+PAD

        if fsa:
            sc,mc=(fs_mode,(255,120,50) if fs_mode=="Fast" else (100,150,255))
        else:
            sc,mc=("Normal",(200,200,200))
        screen.blit(render_outlined(sc,font,mc,(0,0,0),2),(x,y))
