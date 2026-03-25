# ==========================================
# MODIFIED By EXPOSUREEE  (enhanced edition)
# ==========================================

import pygame, pymunk, random
from config import config
from atlas import create_texture_atlas
from pathlib import Path
from chunk import get_block, clean_chunks, chunks
from constants import (BLOCK_SCALE_FACTOR, BLOCK_SIZE, CHUNK_HEIGHT, CHUNK_WIDTH,
                       INTERNAL_HEIGHT, INTERNAL_WIDTH, FRAMERATE,
                       VIEWPORT_W, VIEWPORT_H)
from pickaxe import Pickaxe
from camera import Camera
from sound import SoundManager
from tnt import Tnt, MegaTnt
from explosion import Explosion, DebrisExplosion, OreExplosion, PickaxeTrail
from hud import Hud, RANK_WEIGHTS

# ──────────────────────────────────────────────────────────
#  Block colours & ore set
# ──────────────────────────────────────────────────────────
BLOCK_COLORS = {
    "stone":(128,128,128),"andesite":(100,100,100),"diorite":(210,210,210),
    "granite":(170,95,75),"coal_ore":(40,40,40),"iron_ore":(200,155,110),
    "copper_ore":(210,110,55),"gold_ore":(255,205,0),"diamond_ore":(80,220,255),
    "emerald_ore":(0,200,80),"obsidian":(50,0,80),"redstone_ore":(220,30,30),
    "lapis_ore":(30,80,210),"mossy_cobblestone":(80,120,60),
    "cobblestone":(130,130,130),"bedrock":(50,50,50),
    "dirt":(134,96,67),"grass_block":(94,160,65),"tnt":(220,40,40),
}
ORE_NAMES = {"coal_ore","iron_ore","copper_ore","gold_ore",
             "diamond_ore","emerald_ore","redstone_ore","lapis_ore"}

# Pickaxe visual metadata
PICKAXE_META = {
    "wooden_pickaxe":   {"trail":(180,140,80), "accent":(180,140,80), "label":"Wooden",    "icon":"🪵"},
    "stone_pickaxe":    {"trail":(160,160,160),"accent":(200,200,200),"label":"Stone",     "icon":"🪨"},
    "iron_pickaxe":     {"trail":(200,200,220),"accent":(180,200,220),"label":"Iron",      "icon":"⚙"},
    "golden_pickaxe":   {"trail":(255,220,50), "accent":(255,220,50), "label":"Golden",   "icon":"✨"},
    "diamond_pickaxe":  {"trail":(80,220,255), "accent":(80,220,255), "label":"Diamond",  "icon":"💎"},
    "netherite_pickaxe":{"trail":(180,80,255), "accent":(200,100,255),"label":"Netherite","icon":"🔥"},
}

# ──────────────────────────────────────────────────────────
#  Global queues & leaderboard
# ──────────────────────────────────────────────────────────
tnt_queue=[];tnt_superchat_queue=[];fast_slow_queue=[];big_queue=[]
pickaxe_queue=[];mega_tnt_queue=[];rain_queue=[];flip_queue=[];rush_queue=[];like_queue=[]
leaderboard = {}   # username -> score

def award(user, cmd):
    pts = RANK_WEIGHTS.get(cmd, 0)
    if pts:
        leaderboard[user] = leaderboard.get(user, 0) + pts


# ══════════════════════════════════════════════════════════
#  commands.txt watcher
# ══════════════════════════════════════════════════════════
def check_command_file():
    cmd_file = Path(__file__).parent.parent / "commands.txt"
    if not cmd_file.exists():
        open(cmd_file,'w').close(); return
    try:
        lines = open(cmd_file,'r').readlines()
        if not lines: return
        for line in lines:
            line=line.strip()
            if not line: continue
            print(f"[CMD] {line}")
            parts=line.split(':'); cmd=parts[0].upper()
            user=parts[1] if len(parts)>1 else "Chat"
            value=parts[2] if len(parts)>2 else ""

            if   cmd=="TNT":   tnt_queue.append(user);          award(user,"TNT")
            elif cmd=="SUB":   mega_tnt_queue.append(user);     award(user,"SUB")
            elif cmd=="SUPER": tnt_superchat_queue.append((user,':'.join(parts[2:]))); award(user,"SUPER")
            elif cmd=="BIG":   big_queue.append(user);          award(user,"BIG")
            elif cmd=="RAIN":  rain_queue.append(user);         award(user,"RAIN")
            elif cmd=="FLIP":  flip_queue.append(user);         award(user,"FLIP")
            elif cmd=="RUSH":  rush_queue.append(user);         award(user,"RUSH")
            elif cmd=="LIKE":  like_queue.append(user);         award(user,"LIKE")
            elif cmd=="SPEED":
                if "FAST" in value.upper(): fast_slow_queue.append((user,"Fast"))
                elif "SLOW" in value.upper(): fast_slow_queue.append((user,"Slow"))
            elif cmd=="NUKE":
                # NUKE: top-1 ranked player only
                top1 = max(leaderboard, key=leaderboard.get) if leaderboard else None
                if top1 and user == top1:
                    big_queue.append(user)
                    for _ in range(30): tnt_queue.append(user)
                else:
                    print(f"[CMD] NUKE denied for {user} – not top-1")
            elif cmd in ("WOOD","STONE","IRON","GOLD","DIAMOND","NETHERITE"):
                pmap={"WOOD":"wooden_pickaxe","STONE":"stone_pickaxe","IRON":"iron_pickaxe",
                      "GOLD":"golden_pickaxe","DIAMOND":"diamond_pickaxe","NETHERITE":"netherite_pickaxe"}
                pickaxe_queue.append((user,pmap[cmd])); award(user,"PICKAXE")
            elif cmd=="PICKAXE":   # legacy
                pmap={"WOOD":"wooden_pickaxe","STONE":"stone_pickaxe","IRON":"iron_pickaxe",
                      "GOLD":"golden_pickaxe","DIAMOND":"diamond_pickaxe","NETHERITE":"netherite_pickaxe"}
                p=pmap.get(value.upper())
                if p: pickaxe_queue.append((user,p)); award(user,"PICKAXE")
        open(cmd_file,'w').close()
    except Exception as e:
        print(f"[CMD Error] {e}")


# ══════════════════════════════════════════════════════════
#  GAME LOOP
# ══════════════════════════════════════════════════════════
def game():
    # ── Fixed 1080×1920 output window (YT Shorts) ─────────
    WIN_W, WIN_H = 1080, 1920

    pygame.init()
    clock = pygame.time.Clock()
    space = pymunk.Space(); space.gravity=(0,1000)

    screen = pygame.display.set_mode((WIN_W, WIN_H), pygame.RESIZABLE)
    pygame.display.set_caption("Falling Pickaxe (Ultimate Edition) by EXPOSUREEE")

    # Internal surface: 1024×1820 (integer block math)
    internal_surface = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))

    # ── Assets ────────────────────────────────────────────
    assets_dir = Path(__file__).parent.parent / "src/assets"
    texture_atlas, atlas_items = create_texture_atlas(assets_dir)
    bg_img = pygame.image.load(assets_dir/"background.png")
    bg_img = pygame.transform.scale(bg_img,(int(bg_img.get_width()*1.5),
                                             int(bg_img.get_height()*1.5)))
    bg_w,bg_h=bg_img.get_size()

    # Scale atlas by BLOCK_SCALE_FACTOR (now exactly 2 → integer coords)
    texture_atlas = pygame.transform.scale(
        texture_atlas,
        (texture_atlas.get_width() *BLOCK_SCALE_FACTOR,
         texture_atlas.get_height()*BLOCK_SCALE_FACTOR))
    for cat in atlas_items:
        for item in atlas_items[cat]:
            x,y,w,h = atlas_items[cat][item]
            atlas_items[cat][item] = (int(x*BLOCK_SCALE_FACTOR), int(y*BLOCK_SCALE_FACTOR),
                                       int(w*BLOCK_SCALE_FACTOR), int(h*BLOCK_SCALE_FACTOR))

    # ── Sounds ────────────────────────────────────────────
    sm=SoundManager()
    try:
        sm.load_sound("tnt",assets_dir/"sounds"/"tnt.mp3",0.3)
        for i in range(1,5):
            sm.load_sound(f"stone{i}",assets_dir/"sounds"/f"stone{i}.wav",0.5)
            sm.load_sound(f"grass{i}",assets_dir/"sounds"/f"grass{i}.wav",0.1)
    except Exception as e:
        print(f"Sound error (ignored): {e}")

    pickaxe = Pickaxe(space, INTERNAL_WIDTH//2, INTERNAL_HEIGHT//2,
                      texture_atlas.subsurface(atlas_items["pickaxe"]["wooden_pickaxe"]),sm)

    # ── State ─────────────────────────────────────────────
    curr=pygame.time.get_ticks()
    last_tnt_spawn=curr
    tnt_interval=1000*random.uniform(config["TNT_SPAWN_INTERVAL_SECONDS_MIN"],
                                      config["TNT_SPAWN_INTERVAL_SECONDS_MAX"])
    tnt_list=[]; last_rpick=curr; rpick_interval=1000*5
    enlarge_dur=1000*config["PICKAXE_ENLARGE_DURATION_SECONDS"]
    fast_slow_active=False; fast_slow="Fast"; last_fast_slow=curr
    camera=Camera(); hud=Hud(texture_atlas,atlas_items); explosions=[]
    last_file_check=curr
    pickaxe_reset_time=0; pickaxe_duration=1000*config.get("PICKAXE_REVERT_DURATION_SECONDS",30)
    current_p="wooden_pickaxe"
    trail=PickaxeTrail(PICKAXE_META["wooden_pickaxe"]["trail"]); last_trail=curr
    gravity_flipped=False; gravity_restore=0
    rush_active=False; rush_restore=0
    # Window size (may change via VIDEORESIZE)
    win_w,win_h=WIN_W,WIN_H

    running=True
    while running:
        curr=pygame.time.get_ticks()

        for event in pygame.event.get():
            if event.type==pygame.QUIT: running=False
            elif event.type==pygame.VIDEORESIZE:
                w,h=event.w,event.h
                # Maintain 9:16
                if w/9>h/16: w=int(h*(9/16))
                else:         h=int(w*(16/9))
                win_w,win_h=w,h
                screen=pygame.display.set_mode((w,h),pygame.RESIZABLE)

        # ── Physics ───────────────────────────────────────
        step=1/FRAMERATE
        if rush_active:       step=1/(FRAMERATE/3)
        elif fast_slow_active: step=1/(FRAMERATE/2) if fast_slow=="Fast" else 1/(FRAMERATE*2)
        space.step(step)

        pickaxe.update()
        camera.update(pickaxe.body.position.y, target_x=pickaxe.body.position.x)

        cy0=int(pickaxe.body.position.y//(CHUNK_HEIGHT*BLOCK_SIZE)-1)-1
        cy1=int(pickaxe.body.position.y+INTERNAL_HEIGHT)//(CHUNK_HEIGHT*BLOCK_SIZE)+1
        clean_chunks(cy0)

        # ── Render world to internal_surface ─────────────
        internal_surface.blit(bg_img,((INTERNAL_WIDTH-bg_w)//2,(INTERNAL_HEIGHT-bg_h)//2))

        # ── Auto-spawn (demo mode) ─────────────────────────
        if not config["CHAT_CONTROL"]:
            if curr-last_tnt_spawn>=tnt_interval:
                tnt_list.append(Tnt(space,pickaxe.body.position.x,pickaxe.body.position.y-100,
                                    texture_atlas,atlas_items,sm))
                last_tnt_spawn=curr; tnt_interval=1000*random.uniform(2,5)
            if curr-last_rpick>=rpick_interval:
                pickaxe.random_pickaxe(texture_atlas,atlas_items)
                last_rpick=curr; rpick_interval=1000*random.uniform(10,20)

        # ── Chat queue processing ─────────────────────────
        if config["CHAT_CONTROL"] and curr-last_file_check>=500:
            check_command_file(); last_file_check=curr

            def spawn_tnt(u):
                tnt_list.append(Tnt(space,pickaxe.body.position.x,
                                    pickaxe.body.position.y-100,
                                    texture_atlas,atlas_items,sm,owner_name=u))

            if tnt_queue: spawn_tnt(tnt_queue.pop(0))

            if mega_tnt_queue:
                u=mega_tnt_queue.pop(0)
                tnt_list.append(MegaTnt(space,pickaxe.body.position.x,
                                        pickaxe.body.position.y-100,
                                        texture_atlas,atlas_items,sm,owner_name=u))
                hud.add_announcement(u,"★ just subscribed! ★",win_w,win_h,
                                     accent=(255,220,50),duration=3200)

            if tnt_superchat_queue:
                u,msg=tnt_superchat_queue.pop(0)
                hud.add_announcement(u,f"Super Chat! {msg}" if msg else "Super Chat!",
                                     win_w,win_h,accent=(255,200,50),duration=3800)
                for _ in range(config.get("TNT_AMOUNT_ON_SUPERCHAT",10)): spawn_tnt(u)

            if big_queue:
                u=big_queue.pop(0); pickaxe.enlarge(enlarge_dur)
                hud.add_announcement(u,"made it HUGE!",win_w,win_h,accent=(255,140,0))

            if pickaxe_queue:
                u,p=pickaxe_queue.pop(0)
                pickaxe.pickaxe(p,texture_atlas,atlas_items)
                meta=PICKAXE_META[p]; trail.set_color(meta["trail"])
                current_p=p; pickaxe_reset_time=curr+pickaxe_duration
                hud.add_announcement(u,f"{meta['icon']} got the {meta['label']} Pickaxe!",
                                     win_w,win_h,accent=meta["accent"],
                                     username_color=meta["accent"])

            if fast_slow_queue:
                u,mode=fast_slow_queue.pop(0)
                fast_slow=mode;fast_slow_active=True;last_fast_slow=curr
                col=(255,140,50) if mode=="Fast" else (100,160,255)
                hud.add_announcement(u,"SUPER FAST!" if mode=="Fast" else "SLOW MOTION!",
                                     win_w,win_h,accent=col)

            if rain_queue:
                u=rain_queue.pop(0)
                hud.add_announcement(u,"unleashed TNT Rain! ☔",win_w,win_h,accent=(255,80,50))
                for _ in range(15):
                    tnt_list.append(Tnt(space,
                        pickaxe.body.position.x+random.randint(-300,300),
                        pickaxe.body.position.y-random.randint(80,400),
                        texture_atlas,atlas_items,sm,owner_name=u))

            if flip_queue:
                u=flip_queue.pop(0)
                if not gravity_flipped:
                    space.gravity=(0,-1000);gravity_flipped=True;gravity_restore=curr+5000
                    hud.add_announcement(u,"flipped gravity! 🔄",win_w,win_h,accent=(180,80,255))
                else:
                    space.gravity=(0,1000);gravity_flipped=False;gravity_restore=0
                    hud.add_announcement(u,"restored gravity! 🔄",win_w,win_h,accent=(180,80,255))

            if rush_queue:
                u=rush_queue.pop(0);rush_active=True;rush_restore=curr+4000
                hud.add_announcement(u,"RUSH MODE! ⚡",win_w,win_h,accent=(255,255,50))

            if like_queue:
                u=like_queue.pop(0)
                hud.add_hearts(win_w,win_h,count=random.randint(16,28))
                hud.add_announcement(u,"liked the stream! ♥",win_w,win_h,
                                     accent=(255,80,130),duration=2400)

        # ── Timeouts ──────────────────────────────────────
        if fast_slow_active and curr-last_fast_slow>=1000*config["FAST_SLOW_DURATION_SECONDS"]:
            fast_slow_active=False
        if pickaxe_reset_time>0 and curr>pickaxe_reset_time:
            pickaxe.pickaxe("wooden_pickaxe",texture_atlas,atlas_items)
            trail.set_color(PICKAXE_META["wooden_pickaxe"]["trail"])
            current_p="wooden_pickaxe";pickaxe_reset_time=0
        if gravity_restore>0 and curr>gravity_restore:
            space.gravity=(0,1000);gravity_flipped=False;gravity_restore=0
        if rush_active and curr>rush_restore:
            rush_active=False

        # ── Draw blocks ───────────────────────────────────
        for cy in range(cy0,cy1):
            for cx in range(-1,2):
                for by in range(CHUNK_HEIGHT):
                    for bx in range(CHUNK_WIDTH):
                        b=get_block(cx,cy,bx,by,texture_atlas,atlas_items,space)
                        if b:
                            was=b.destroyed; b.update(space,hud)
                            if not was and b.destroyed and not getattr(b,'pfx',False):
                                b.pfx=True
                                col=BLOCK_COLORS.get(b.name,(150,150,150))
                                if b.name in ORE_NAMES:
                                    explosions.append(OreExplosion(b.body.position,col))
                                else:
                                    explosions.append(DebrisExplosion(b.body.position,col,9))
                            b.draw(internal_surface,camera)

        # ── Trail ─────────────────────────────────────────
        if curr-last_trail>=50:
            trail.emit(pickaxe.body.position);last_trail=curr
        trail.update();trail.draw(internal_surface,camera)

        # ── Pickaxe, TNT, Particles ────────────────────────
        pickaxe.draw(internal_surface,camera)
        for tnt in tnt_list:
            tnt.update(tnt_list,explosions,camera); tnt.draw(internal_surface,camera)
        for exp in explosions:
            exp.update(); exp.draw(internal_surface,camera)
        explosions=[e for e in explosions if e.particles]

        # ══════════════════════════════════════════════════
        #  VIEWPORT ZOOM  →  1080×1920 crisp output
        #  Crop VIEWPORT_W×VIEWPORT_H centred on pickaxe,
        #  scale with nearest-neighbour to fill screen.
        # ══════════════════════════════════════════════════
        screen.fill((0,0,0))

        # Pickaxe screen-space X on internal_surface
        px_surf = int(pickaxe.body.position.x - camera.offset_x)
        # Pickaxe screen-space Y is always ≈ INTERNAL_HEIGHT//2 (camera centres it)
        py_surf = INTERNAL_HEIGHT // 2

        vx = px_surf - VIEWPORT_W // 2
        vy = py_surf - VIEWPORT_H // 2
        vx = max(0, min(INTERNAL_WIDTH  - VIEWPORT_W, vx))
        vy = max(0, min(INTERNAL_HEIGHT - VIEWPORT_H, vy))

        viewport = internal_surface.subsurface((vx, vy, VIEWPORT_W, VIEWPORT_H))
        # Scale to actual window size; use scale (nearest-neighbour) for crisp pixels
        scaled = pygame.transform.scale(viewport, (win_w, win_h))
        screen.blit(scaled, (0,0))

        # ── HUD drawn on screen (immune to viewport crop) ─
        hud.draw(screen, win_w, win_h,
                 pickaxe.body.position.y, fast_slow_active, fast_slow,
                 leaderboard)

        pygame.display.flip()
        clock.tick(FRAMERATE)

    pygame.quit()
    import sys; sys.exit()

if __name__=="__main__":
    game()
