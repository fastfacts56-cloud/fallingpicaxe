CHUNK_WIDTH  = 32   # 30 playable + 2 bedrock walls
CHUNK_HEIGHT = 16
SEED = 12345
INTERNAL_WIDTH  = 1024  # 32 cols × 32 px = integer everywhere
INTERNAL_HEIGHT = 1820  # ≈ 16:9 portrait (1024 × 16/9)
BLOCK_TEXTURE_SIZE  = 16
BLOCK_SCALE_FACTOR  = 2   # exact integer → no fractional atlas coords
BLOCK_SIZE          = 32  # 16 × 2 = 32, perfectly matches atlas scaling
FRAMERATE = 60
# Viewport: 9 columns zoomed in, scaled to 1080×1920 screen
VIEWPORT_COLS = 9
VIEWPORT_W    = VIEWPORT_COLS * BLOCK_SIZE   # 288 px  on internal surface
VIEWPORT_H    = int(VIEWPORT_W * 1920 / 1080)  # 512 px  (keeps 9:16 ratio)
