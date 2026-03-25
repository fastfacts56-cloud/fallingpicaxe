# Falling Pickaxe – Ultimate Edition (Enhanced)

A Minecraft-themed falling-pickaxe livestream overlay controlled via **commands.txt**.

---

## commands.txt – Full Command Reference

Write one command per line. The file is read every 0.5 s and cleared after processing.

### Pickaxe Commands  *(change pickaxe type + show a message on screen)*

| Command | Format | Effect |
|---------|--------|--------|
| `WOOD`      | `WOOD:username:Your message here`      | Switch to Wooden Pickaxe |
| `STONE`     | `STONE:username:Your message here`     | Switch to Stone Pickaxe  |
| `IRON`      | `IRON:username:Your message here`      | Switch to Iron Pickaxe   |
| `GOLD`      | `GOLD:username:Your message here`      | Switch to Golden Pickaxe |
| `DIAMOND`   | `DIAMOND:username:Your message here`   | Switch to Diamond Pickaxe|
| `NETHERITE` | `NETHERITE:username:Your message here` | Switch to Netherite Pickaxe |

The message is optional. If omitted a default message is shown.  
The pickaxe auto-reverts to Wood after `PICKAXE_REVERT_DURATION_SECONDS` (config).

Legacy format also works: `PICKAXE:username:IRON`

---

### Explosive Commands

| Command | Format | Effect |
|---------|--------|--------|
| `TNT`   | `TNT:username`   | Drop a regular TNT |
| `SUB`   | `SUB:username`   | Drop a MegaTNT (subscriber event) |
| `SUPER` | `SUPER:username:message` | Superchat → 10 TNTs + message overlay |
| `RAIN`  | `RAIN:username`  | Drops **15 TNTs** in a spread |
| `NUKE`  | `NUKE:username`  | Enlarge pickaxe + 30 TNTs |

---

### Physics / Speed Commands

| Command | Format | Effect |
|---------|--------|--------|
| `SPEED` | `SPEED:username:FAST` or `SPEED:username:SLOW` | Change physics speed |
| `RUSH`  | `RUSH:username` | **3× speed** burst for 4 seconds |
| `FLIP`  | `FLIP:username` | Reverse gravity for 5 seconds |

---

### Visual Commands

| Command | Format | Effect |
|---------|--------|--------|
| `BIG`   | `BIG:username` | Enlarge the pickaxe temporarily |

---

## New in this Enhanced Edition

- **Wide play field** – 30 playable columns between bedrock walls (was 7)
- **Coloured debris** – every broken block sprays matching-coloured particles
- **Ore explosions** – mining ores triggers a sparkling glow burst
- **Shockwave rings** – TNT explosions now include expanding ring effects
- **Pickaxe trail** – a subtle glowing trail follows the pickaxe (colour matches type)
- **Depth milestones** – announcements at 25, 50, 100, 200, 500, 1000 … 5000 blocks
- **Announcement overlays** – all events show animated text on screen
- **RAIN command** – viewer TNT storm
- **FLIP command** – gravity flip with auto-restore
- **RUSH command** – 3× physics speed burst

---

## Setup

1. Install requirements: `pip install -r requirements.txt`
2. Edit `config.json`:
   - Set `CHAT_CONTROL: true` to enable commands.txt polling
   - Set `CHAT_CONTROL: false` for auto-play demo mode
3. Run: `python src/main.py`
4. Write commands to `commands.txt` from your bot/StreamerBot
