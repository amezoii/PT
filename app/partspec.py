"""Turn Rebrickable part names into a coarse shape classification.

Rebrickable gives us names like ``Brick 2 x 4``, ``Plate Special 1 x 2 with Clip``,
``Slope 45 2 x 2``, ``Tyre 21mm D. x 12mm``.  Build templates want to say things
like "four bricks of at least 8 studs", so we need to map free-text names onto a
small vocabulary of shapes plus dimensions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

# Ordered: first matching rule wins, so put the specific ones first.
_KIND_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("minifig", ("minifig", "figure torso", "figure head", "figure legs")),
    ("wheel", ("wheel", "tyre", "tire")),
    ("technic", ("technic",)),
    ("windscreen", ("windscreen", "windshield")),
    ("window", ("window",)),
    ("door", ("door",)),
    ("panel", ("panel",)),
    ("arch", ("arch",)),
    ("baseplate", ("baseplate",)),
    ("cone", ("cone",)),
    ("round", ("round", "dish", "cylinder")),
    ("slope", ("slope", "wedge", "roof")),
    ("hinge", ("hinge", "turntable")),
    ("bar", ("bar ", "antenna", "rod")),
    ("plant", ("plant", "tree", "flower", "leaves")),
    ("tile", ("tile",)),
    ("plate", ("plate",)),
    ("brick", ("brick",)),
]

# Kinds that can substitute for one another when a template can't be satisfied
# exactly. A plate is a fine stand-in for a brick in a simple model.
SUBSTITUTES: dict[str, tuple[str, ...]] = {
    "brick": ("plate",),
    "plate": ("brick", "tile"),
    "tile": ("plate",),
    "slope": ("brick", "wedge"),
    "round": ("cone", "tile"),
    "cone": ("round",),
    "wheel": ("round",),
}

# Kinds whose part names carry millimetre measurements or torso/leg codes rather
# than stud dimensions — parsing "21mm x 12mm" as a 21x12 brick is nonsense.
_DIMENSIONLESS = {"wheel", "minifig", "bar", "plant"}

_DIM_RE = re.compile(r"(\d+)\s*x\s*(\d+)", re.IGNORECASE)


@dataclass(frozen=True)
class PartShape:
    kind: str
    width: int | None = None
    length: int | None = None

    @property
    def studs(self) -> int | None:
        if self.width is None or self.length is None:
            return None
        return self.width * self.length

    def describe(self) -> str:
        if self.width and self.length:
            return f"{self.width}x{self.length} {self.kind}"
        return self.kind


def classify(name: str) -> PartShape:
    """Classify a Rebrickable part name into a shape."""
    lowered = name.lower()

    kind = "other"
    for candidate, needles in _KIND_RULES:
        if any(needle in lowered for needle in needles):
            kind = candidate
            break

    width = length = None
    match = None if kind in _DIMENSIONLESS else _DIM_RE.search(lowered)
    if match:
        a, b = int(match.group(1)), int(match.group(2))
        # Guard against silly values parsed out of part descriptions.
        if 1 <= a <= 48 and 1 <= b <= 48:
            width, length = min(a, b), max(a, b)

    return PartShape(kind=kind, width=width, length=length)


@dataclass
class PartSpec:
    """A requirement in a build: "4 bricks of at least 8 studs"."""

    id: str
    label: str
    kind: str
    qty: int = 1
    min_studs: int | None = None
    max_studs: int | None = None
    width: int | None = None
    length: int | None = None
    color_hint: str | None = None
    optional: bool = False
    allow_substitutes: bool = True
    # Populated by the matcher.
    matched: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PartSpec":
        known = {f for f in cls.__dataclass_fields__ if f != "matched"}
        return cls(**{k: v for k, v in data.items() if k in known})

    def acceptable_kinds(self) -> list[str]:
        kinds = [self.kind]
        if self.allow_substitutes:
            kinds.extend(SUBSTITUTES.get(self.kind, ()))
        return kinds

    def matches(self, shape: PartShape, *, strict: bool = True) -> bool:
        """Does a classified part satisfy this spec?"""
        if strict:
            if shape.kind != self.kind:
                return False
        elif shape.kind not in self.acceptable_kinds():
            return False

        if self.width is not None and shape.width != self.width:
            return False
        if self.length is not None and shape.length != self.length:
            return False

        studs = shape.studs
        if self.min_studs is not None:
            if studs is None or studs < self.min_studs:
                return False
        if self.max_studs is not None:
            if studs is None or studs > self.max_studs:
                return False
        return True

    def describe(self) -> str:
        bits = []
        if self.width and self.length:
            bits.append(f"{self.width}x{self.length}")
        elif self.min_studs and self.max_studs:
            bits.append(f"{self.min_studs}-{self.max_studs} stud")
        elif self.min_studs:
            bits.append(f"{self.min_studs}+ stud")
        elif self.max_studs:
            bits.append(f"up to {self.max_studs} stud")
        bits.append(self.kind)
        return f"{self.qty}x {' '.join(bits)}"
