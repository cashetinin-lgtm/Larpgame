"""Component inventory, welder/grinder logic, and cargo mass calculation (CMD-010)."""

from src.data.blocks import COMPONENT_MASS, BlockInstance


class ComponentInventory:
    """Tracks physical ship-building components and computes their total cargo mass."""

    def __init__(self, initial: dict[str, int] | None = None) -> None:
        self.items: dict[str, int] = {}
        if initial:
            for k, v in initial.items():
                if v > 0:
                    self.items[str(k)] = int(v)

    @classmethod
    def starter(cls) -> "ComponentInventory":
        return cls(
            {
                "steel_plate": 24,
                "motor": 8,
                "computer": 6,
                "glass_pane": 8,
                "reactor_comp": 2,
            }
        )

    def count(self, part_id: str) -> int:
        return self.items.get(part_id, 0)

    def add(self, part_id: str, qty: int = 1) -> None:
        if qty <= 0:
            return
        self.items[part_id] = self.items.get(part_id, 0) + int(qty)

    def remove(self, part_id: str, qty: int = 1) -> bool:
        if qty <= 0:
            return True
        have = self.items.get(part_id, 0)
        if have < qty:
            return False
        rem = have - qty
        if rem == 0:
            self.items.pop(part_id, None)
        else:
            self.items[part_id] = rem
        return True

    def total_mass(self) -> float:
        return sum(
            qty * COMPONENT_MASS.get(part_id, 1.0)
            for part_id, qty in self.items.items()
            if qty > 0
        )

    def to_dict(self) -> dict[str, int]:
        return {k: int(v) for k, v in self.items.items() if v > 0}

    @classmethod
    def from_dict(cls, data: dict | None) -> "ComponentInventory":
        if not isinstance(data, dict):
            return cls.starter()
        return cls({str(k): int(v) for k, v in data.items() if int(v) > 0})


def missing_components(block: BlockInstance) -> list[tuple[str, int]]:
    """Return remaining (part_id, qty_needed) required to finish welding this block."""
    needed: list[tuple[str, int]] = []
    for part_id, req_qty in block.definition.components:
        already = block.welded_parts.get(part_id, 0)
        if already < req_qty:
            needed.append((part_id, req_qty - already))
    return needed


def weld_block(
    block: BlockInstance,
    inventory: ComponentInventory,
    dt: float,
    weld_rate: float = 0.55,
) -> tuple[str, str | None]:
    """Weld frame/damaged block using parts from inventory.

    Returns (status, detail) where status is one of:
    'already_complete', 'progress', 'complete', 'missing_parts'.
    """
    bdef = block.definition
    if block.build_progress >= 1.0:
        if block.hp >= bdef.max_hp:
            return "already_complete", None
        block.hp = min(bdef.max_hp, block.hp + max(1, int(45.0 * dt)))
        return ("complete" if block.hp >= bdef.max_hp else "progress"), None

    total_req = sum(qty for _, qty in bdef.components)
    target_prog = min(1.0, block.build_progress + max(0.01, weld_rate * dt))

    if total_req == 0:
        block.build_progress = target_prog
        if block.build_progress >= 1.0:
            block.hp = bdef.max_hp
            return "complete", None
        return "progress", None

    # Number of parts that should be installed by target_prog
    desired_installed = min(total_req, max(1, int(target_prog * total_req + 1e-6)))
    currently_installed = sum(block.welded_parts.values())

    while currently_installed < desired_installed:
        rem = missing_components(block)
        if not rem:
            break
        part_id, _ = rem[0]
        if not inventory.remove(part_id, 1):
            # Advance only up to installed parts ratio; cannot finish without parts!
            block.build_progress = min(
                block.build_progress,
                currently_installed / max(1, total_req),
            )
            return "missing_parts", part_id
        block.welded_parts[part_id] = block.welded_parts.get(part_id, 0) + 1
        currently_installed += 1

    if missing_components(block):
        block.build_progress = min(0.99, target_prog)
        return "progress", None

    block.build_progress = min(1.0, target_prog)
    if block.build_progress >= 1.0:
        block.hp = bdef.max_hp
        return "complete", None
    return "progress", None


def grind_block(block: BlockInstance, inventory: ComponentInventory) -> dict[str, int]:
    """Disassemble block and return installed (or full pre-built) components into inventory."""
    returned: dict[str, int] = {}
    if block.build_progress >= 1.0 and not block.welded_parts:
        for part_id, qty in block.definition.components:
            inventory.add(part_id, qty)
            returned[part_id] = qty
    else:
        for part_id, qty in block.welded_parts.items():
            if qty > 0:
                inventory.add(part_id, qty)
                returned[part_id] = qty
        block.welded_parts.clear()
    return returned
