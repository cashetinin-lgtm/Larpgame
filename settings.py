"""Configuration, Dark Space Industrial palette, and fixed-timestep constants."""

# Native pixel-art display (16:9, integer nearest-neighbor scaling)
INTERNAL_WIDTH = 640
INTERNAL_HEIGHT = 360
SCALE = 2  # 1280x720 (2x); 1920x1080 (3x); 2560x1440 (4x)
WINDOW_TITLE = "MINEENGINEER // 2D Space Sandbox"
FPS = 60

# Deterministic fixed timesteps
FIXED_DT = 1.0 / 60.0       # 60 Hz physics, thrust, collisions, player
LOGISTICS_DT = 1.0 / 10.0   # 10 Hz conveyors, machines, power/O2 solvers, nodes

# World & Grid metrics
TILE_SIZE = 16              # 16x16 px = 1.0 meter
CHUNK_SIZE = 32             # 32x32 tiles = 512x512 px per chunk
WORLD_WIDTH = 4096
WORLD_HEIGHT = 4096
STAR_COUNT = 340

# Dark Space Industrial Palette (Section 2.2)
OUTLINE_DARK = (20, 16, 19)        # #141013
SPACE_BLACK = (6, 8, 15)           # #06080F
SPACE_NAVY = (13, 19, 33)          # #0D1321
SPACE_BLUE = (29, 45, 68)          # #1D2D44

STEEL_DARK = (43, 48, 58)          # #2B303A
STEEL_MID = (74, 82, 96)           # #4A5260
STEEL_LIGHT = (124, 133, 148)      # #7C8594
STEEL_BRIGHT = (184, 192, 204)     # #B8C0CC

WARN_ORANGE = (224, 159, 62)       # #E09F3E
ALARM_RED = (214, 64, 69)          # #D64045
POWER_BLUE = (58, 134, 255)        # #3A86FF
O2_CYAN = (76, 201, 240)           # #4CC9F0
URANIUM_GREEN = (56, 176, 0)       # #38B000

GHOST_VALID = (64, 192, 87)        # #40C057
GHOST_INVALID = (250, 82, 82)      # #FA5252

UI_BG = (35, 39, 46)               # #23272E
UI_BORDER_INNER = (92, 101, 115)   # #5C6573
UI_BORDER_OUTER = OUTLINE_DARK     # #141013

# Legacy color aliases for compatibility
BG_COLOR = SPACE_BLACK
WHITE = (240, 244, 255)
GRAY = STEEL_LIGHT
DARK_GRAY = STEEL_DARK
CYAN = O2_CYAN
BLUE = POWER_BLUE
RED = ALARM_RED
ORANGE = WARN_ORANGE
YELLOW = (250, 220, 90)
GREEN = URANIUM_GREEN
PURPLE = (165, 95, 235)
