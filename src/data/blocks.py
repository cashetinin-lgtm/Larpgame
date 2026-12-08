"""Data-driven block catalog and 10-ore definitions (Section 4 & 6)."""

from dataclasses import dataclass
from settings import (
    STEEL_DARK,
    STEEL_MID,
    STEEL_LIGHT,
    WARN_ORANGE,
    POWER_BLUE,
    O2_CYAN,
    URANIUM_GREEN,
    ALARM_RED,
)


@dataclass(frozen=True)
class BlockDef:
    id: str
    name: str
    category: str
    size: tuple[int, int]
    mass: float
    hp: int
    parts_cost: dict[str, int]
    power_w: float          # positive = produces, negative = consumes
    thrust_n: float = 0.0   # thrust force in Newtons
    gyro_torque: float = 0.0
    color: tuple[int, int, int] = STEEL_MID
    accent: tuple[int, int, int] = STEEL_LIGHT
    explosive: bool = False


BLOCKS: dict[str, BlockDef] = {
    "light_armor": BlockDef(
        id="light_armor",
        name="Light Armor",
        category="structure",
        size=(1, 1),
        mass=20.0,
        hp=120,
        parts_cost={"steel_plate": 4},
        power_w=0.0,
        color=STEEL_MID,
        accent=STEEL_LIGHT,
    ),
    "heavy_armor": BlockDef(
        id="heavy_armor",
        name="Heavy Armor",
        category="structure",
        size=(1, 1),
        mass=55.0,
        hp=320,
        parts_cost={"steel_plate": 10},
        power_w=0.0,
        color=STEEL_DARK,
        accent=STEEL_MID,
    ),
    "cockpit": BlockDef(
        id="cockpit",
        name="Cockpit",
        category="propulsion",
        size=(1, 1),
        mass=45.0,
        hp=160,
        parts_cost={"steel_plate": 6, "computer": 2},
        power_w=-10.0,
        color=STEEL_MID,
        accent=O2_CYAN,
    ),
    "ion_thruster": BlockDef(
        id="ion_thruster",
        name="Ion Thruster",
        category="propulsion",
        size=(1, 1),
        mass=30.0,
        hp=100,
        parts_cost={"steel_plate": 4, "motor": 2},
        power_w=-45.0,
        thrust_n=18000.0,
        color=STEEL_DARK,
        accent=O2_CYAN,
    ),
    "hydrogen_thruster": BlockDef(
        id="hydrogen_thruster",
        name="Hydrogen Thruster",
        category="propulsion",
        size=(1, 1),
        mass=35.0,
        hp=110,
        parts_cost={"steel_plate": 5, "tube": 3},
        power_w=-15.0,
        thrust_n=28000.0,
        color=STEEL_DARK,
        accent=WARN_ORANGE,
    ),
    "gyroscope": BlockDef(
        id="gyroscope",
        name="Gyroscope",
        category="propulsion",
        size=(1, 1),
        mass=40.0,
        hp=140,
        parts_cost={"steel_plate": 4, "motor": 4},
        power_w=-25.0,
        gyro_torque=160000.0,
        color=STEEL_MID,
        accent=POWER_BLUE,
    ),
    "uranium_reactor": BlockDef(
        id="uranium_reactor",
        name="Uranium Reactor",
        category="power",
        size=(1, 1),
        mass=65.0,
        hp=150,
        parts_cost={"steel_plate": 8, "reactor_comp": 4},
        power_w=500.0,
        color=STEEL_DARK,
        accent=URANIUM_GREEN,
        explosive=True,
    ),
    "battery": BlockDef(
        id="battery",
        name="Battery",
        category="power",
        size=(1, 1),
        mass=45.0,
        hp=140,
        parts_cost={"steel_plate": 4, "computer": 1},
        power_w=120.0,
        color=STEEL_MID,
        accent=POWER_BLUE,
    ),
    "conveyor": BlockDef(
        id="conveyor",
        name="Conveyor Tube",
        category="logistics",
        size=(1, 1),
        mass=15.0,
        hp=80,
        parts_cost={"steel_plate": 2, "tube": 2},
        power_w=0.0,
        color=STEEL_DARK,
        accent=WARN_ORANGE,
    ),
    "cargo_container": BlockDef(
        id="cargo_container",
        name="Cargo Container",
        category="logistics",
        size=(1, 1),
        mass=35.0,
        hp=130,
        parts_cost={"steel_plate": 6, "tube": 2},
        power_w=0.0,
        color=STEEL_MID,
        accent=WARN_ORANGE,
    ),
    "dock_connector": BlockDef(
        id="dock_connector",
        name="Dock Connector",
        category="logistics",
        size=(1, 1),
        mass=35.0,
        hp=140,
        parts_cost={"steel_plate": 5, "motor": 1},
        power_w=-10.0,
        color=STEEL_DARK,
        accent=O2_CYAN,
    ),
    "autocannon": BlockDef(
        id="autocannon",
        name="Fixed Autocannon",
        category="weapons",
        size=(1, 1),
        mass=35.0,
        hp=120,
        parts_cost={"steel_plate": 5, "motor": 2},
        power_w=-20.0,
        color=STEEL_DARK,
        accent=ALARM_RED,
    ),
}

ORES: dict[str, dict] = {
    "iron_ore": {"name": "Iron", "hardness": 1.4, "color": (160, 120, 100)},
    "copper_ore": {"name": "Copper", "hardness": 1.1, "color": (210, 125, 75)},
    "silicon_ore": {"name": "Silicon", "hardness": 1.2, "color": (140, 155, 175)},
    "coal_ore": {"name": "Coal", "hardness": 1.0, "color": (52, 54, 62)},
    "water_ice": {"name": "Water Ice", "hardness": 0.9, "color": (120, 210, 245)},
    "titanium_ore": {"name": "Nickel / Titanium", "hardness": 2.8, "color": (185, 195, 210)},
    "gold_ore": {"name": "Gold / Silver", "hardness": 2.0, "color": (240, 200, 75)},
    "cobalt_ore": {"name": "Cobalt / Magnesium", "hardness": 2.4, "color": (85, 130, 225)},
    "uranium_ore": {"name": "Uranium", "hardness": 4.5, "color": (90, 215, 60), "light": 4},
    "alien_crystal": {"name": "Alien Crystal", "hardness": 5.5, "color": (195, 95, 245)},
}
