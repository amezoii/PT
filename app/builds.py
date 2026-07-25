"""The rule-based build library.

Each entry describes a small model in terms of *shapes* rather than specific
part numbers, so it can be matched against whatever the user actually owns.
Step text may reference a spec by ``{spec_id}``; the matcher substitutes the
real part that got allocated.
"""

from __future__ import annotations

from typing import Any

BUILD_LIBRARY: list[dict[str, Any]] = [
    {
        "id": "micro-car",
        "name": "Micro Car",
        "tagline": "A pocket-sized car you can finish in two minutes.",
        "difficulty": "easy",
        "specs": [
            {"id": "chassis", "label": "chassis", "kind": "plate", "qty": 1, "min_studs": 8},
            {"id": "body", "label": "body", "kind": "brick", "qty": 2, "min_studs": 4, "max_studs": 8},
            {"id": "wheels", "label": "wheels", "kind": "wheel", "qty": 4},
            {"id": "windshield", "label": "windshield", "kind": "slope", "qty": 1, "optional": True},
            {"id": "roof", "label": "roof", "kind": "tile", "qty": 1, "optional": True},
        ],
        "steps": [
            "Start with the {chassis} flat on the table — this is the floor of the car.",
            "Press two {wheels} onto the underside near the front and two near the back. If they only clip on top, put them at the four corners instead and accept a slightly taller car.",
            "Stack the {body} pieces on top of the chassis, leaving the front two studs empty for the windshield.",
            "Add the {windshield} at the front, sloping forwards.",
            "Cap the cabin with the {roof} so the top is smooth.",
        ],
    },
    {
        "id": "tiny-house",
        "name": "Tiny House",
        "tagline": "Four walls, a door, and a pitched roof.",
        "difficulty": "easy",
        "specs": [
            {"id": "floor", "label": "floor", "kind": "plate", "qty": 1, "min_studs": 16},
            {"id": "walls", "label": "wall bricks", "kind": "brick", "qty": 8, "min_studs": 4},
            {"id": "door", "label": "door or doorway", "kind": "door", "qty": 1, "optional": True},
            {"id": "windows", "label": "windows", "kind": "window", "qty": 2, "optional": True},
            {"id": "roof", "label": "roof slopes", "kind": "slope", "qty": 4, "optional": True},
            {"id": "ceiling", "label": "ceiling plate", "kind": "plate", "qty": 1, "min_studs": 12, "optional": True},
        ],
        "steps": [
            "Lay the {floor} down as the footprint of the house.",
            "Build a rectangle of {walls} around the edge, two bricks high. Leave a one-brick gap on the front wall for the door.",
            "Fit the {door} into the gap, and swap two wall bricks on the sides for the {windows}.",
            "Add one more ring of wall bricks so the walls are three high.",
            "Cover the top with the {ceiling}.",
            "Line the {roof} pieces up along the two long edges facing outwards so they meet in a ridge down the middle.",
        ],
    },
    {
        "id": "little-robot",
        "name": "Little Robot",
        "tagline": "A blocky robot with movable arms.",
        "difficulty": "easy",
        "specs": [
            {"id": "feet", "label": "feet", "kind": "plate", "qty": 2, "max_studs": 8},
            {"id": "legs", "label": "legs", "kind": "brick", "qty": 2, "max_studs": 4},
            {"id": "torso", "label": "torso", "kind": "brick", "qty": 3, "min_studs": 4, "max_studs": 12},
            {"id": "arms", "label": "arms", "kind": "brick", "qty": 2, "max_studs": 4},
            {"id": "head", "label": "head", "kind": "brick", "qty": 1, "max_studs": 6},
            {"id": "eyes", "label": "eyes", "kind": "round", "qty": 2, "max_studs": 2, "optional": True},
            {"id": "antenna", "label": "antenna", "kind": "cone", "qty": 1, "optional": True},
        ],
        "steps": [
            "Put the two {feet} side by side with a one-stud gap between them.",
            "Stand a {legs} brick on each foot.",
            "Bridge the legs with the first {torso} brick, then stack the remaining torso bricks on top.",
            "Attach one {arms} brick to each side of the torso — hang them off the edge so they stick out.",
            "Sit the {head} on top of the torso.",
            "Press the {eyes} onto the front of the head and stick the {antenna} on top.",
        ],
    },
    {
        "id": "micro-plane",
        "name": "Micro Aeroplane",
        "tagline": "A swooshable little plane with a fat fuselage.",
        "difficulty": "easy",
        "specs": [
            {"id": "fuselage", "label": "fuselage", "kind": "brick", "qty": 2, "min_studs": 8},
            {"id": "wings", "label": "wings", "kind": "plate", "qty": 2, "min_studs": 6},
            {"id": "nose", "label": "nose", "kind": "slope", "qty": 1},
            {"id": "tail", "label": "tail fin", "kind": "slope", "qty": 1, "optional": True},
            {"id": "cockpit", "label": "cockpit", "kind": "windscreen", "qty": 1, "optional": True},
        ],
        "steps": [
            "Stack the two {fuselage} bricks end to end to make a long body.",
            "Slide a {wings} plate under each side of the body, sticking out symmetrically.",
            "Put the {nose} on the front, sloping down.",
            "Stand the {tail} upright at the very back — if it won't stand, lay it flat pointing backwards as a tailplane instead.",
            "Add the {cockpit} just behind the nose.",
        ],
    },
    {
        "id": "watchtower",
        "name": "Watchtower",
        "tagline": "A tall tower — a good way to use up spare bricks.",
        "difficulty": "easy",
        "specs": [
            {"id": "base", "label": "base", "kind": "plate", "qty": 1, "min_studs": 16},
            {"id": "columns", "label": "tower bricks", "kind": "brick", "qty": 12, "min_studs": 2},
            {"id": "platform", "label": "platform", "kind": "plate", "qty": 1, "min_studs": 8},
            {"id": "battlements", "label": "battlements", "kind": "brick", "qty": 4, "max_studs": 4, "optional": True},
        ],
        "steps": [
            "Set the {base} down as a foundation.",
            "Build a square column from the {columns}, overlapping the joints on each layer like real brickwork so it doesn't split.",
            "Keep going until the tower is at least eight bricks tall.",
            "Cap it with the {platform}, letting it overhang slightly on all sides.",
            "Space the {battlements} around the edge of the platform with gaps between them.",
        ],
    },
    {
        "id": "brick-dog",
        "name": "Brick Dog",
        "tagline": "A small four-legged friend.",
        "difficulty": "medium",
        "specs": [
            {"id": "body", "label": "body", "kind": "brick", "qty": 2, "min_studs": 6},
            {"id": "legs", "label": "legs", "kind": "brick", "qty": 4, "max_studs": 2},
            {"id": "head", "label": "head", "kind": "brick", "qty": 1, "max_studs": 6},
            {"id": "snout", "label": "snout", "kind": "slope", "qty": 1, "optional": True},
            {"id": "ears", "label": "ears", "kind": "plate", "qty": 2, "max_studs": 2, "optional": True},
            {"id": "tail", "label": "tail", "kind": "plate", "qty": 1, "max_studs": 4, "optional": True},
        ],
        "steps": [
            "Stack the two {body} bricks to make a chunky body.",
            "Attach the four {legs} underneath, one near each corner.",
            "Build the head from the {head} brick and stick it on the front of the body, one level higher.",
            "Add the {snout} to the front of the head.",
            "Clip the {ears} on top of the head, angled outwards.",
            "Add the {tail} at the back, tilted upwards if your pieces allow it.",
        ],
    },
    {
        "id": "micro-spaceship",
        "name": "Micro Spaceship",
        "tagline": "A wedge-shaped fighter that fits in your palm.",
        "difficulty": "easy",
        "specs": [
            {"id": "hull", "label": "hull", "kind": "plate", "qty": 1, "min_studs": 8},
            {"id": "nose", "label": "nose wedge", "kind": "slope", "qty": 1},
            {"id": "engines", "label": "engines", "kind": "round", "qty": 2, "max_studs": 4},
            {"id": "wings", "label": "wings", "kind": "plate", "qty": 2, "max_studs": 8, "optional": True},
            {"id": "cockpit", "label": "cockpit", "kind": "windscreen", "qty": 1, "optional": True},
        ],
        "steps": [
            "Take the {hull} as the spine of the ship.",
            "Put the {nose} at the front, pointing forwards and down.",
            "Attach the two {engines} at the back, side by side.",
            "Add the {wings} to the left and right, angled backwards.",
            "Drop the {cockpit} on top, just behind the nose.",
        ],
    },
    {
        "id": "small-boat",
        "name": "Small Boat",
        "tagline": "A simple hull with a cabin — floats in the bath at your own risk.",
        "difficulty": "easy",
        "specs": [
            {"id": "hull", "label": "hull", "kind": "plate", "qty": 2, "min_studs": 12},
            {"id": "sides", "label": "hull sides", "kind": "brick", "qty": 6, "min_studs": 4},
            {"id": "bow", "label": "bow", "kind": "slope", "qty": 2, "optional": True},
            {"id": "cabin", "label": "cabin", "kind": "brick", "qty": 2, "max_studs": 8, "optional": True},
            {"id": "deck", "label": "deck", "kind": "tile", "qty": 2, "optional": True},
        ],
        "steps": [
            "Stack the two {hull} plates on top of each other for a sturdy base.",
            "Build a low wall of {sides} around the outside edge, leaving the middle open.",
            "Angle the {bow} pieces at the front so they taper to a point.",
            "Build a small box from the {cabin} bricks and place it in the middle of the deck.",
            "Smooth the open deck area with the {deck} tiles.",
        ],
    },
    {
        "id": "tree",
        "name": "Little Tree",
        "tagline": "Scenery that makes any other build look finished.",
        "difficulty": "easy",
        "specs": [
            {"id": "base", "label": "base", "kind": "plate", "qty": 1, "min_studs": 4, "color_hint": "green"},
            {"id": "trunk", "label": "trunk", "kind": "brick", "qty": 3, "max_studs": 4, "color_hint": "brown"},
            {"id": "canopy", "label": "leaves", "kind": "plate", "qty": 4, "max_studs": 12, "color_hint": "green"},
            {"id": "top", "label": "treetop", "kind": "cone", "qty": 1, "optional": True, "color_hint": "green"},
        ],
        "steps": [
            "Put the {base} down as a patch of ground.",
            "Stack the {trunk} bricks in the middle to make a narrow trunk.",
            "Layer the {canopy} plates on top, rotating each one slightly so the leaves fan out.",
            "Finish with the {top} at the very peak.",
        ],
    },
    {
        "id": "table-and-chairs",
        "name": "Table and Chairs",
        "tagline": "Minifigure-scale furniture for a house build.",
        "difficulty": "easy",
        "specs": [
            {"id": "tabletop", "label": "tabletop", "kind": "plate", "qty": 1, "min_studs": 4, "max_studs": 16},
            {"id": "legs", "label": "table legs", "kind": "brick", "qty": 4, "max_studs": 2},
            {"id": "seats", "label": "chair seats", "kind": "plate", "qty": 2, "max_studs": 4},
            {"id": "backs", "label": "chair backs", "kind": "brick", "qty": 2, "max_studs": 4},
        ],
        "steps": [
            "Stand the four {legs} in a square, one stud apart.",
            "Press the {tabletop} down across all four legs.",
            "For each chair, put a {seats} plate on a single supporting brick.",
            "Attach a {backs} brick upright at the rear of each seat.",
            "Arrange the chairs on opposite sides of the table.",
        ],
    },
    {
        "id": "arch-bridge",
        "name": "Arch Bridge",
        "tagline": "Spans a gap between two other models.",
        "difficulty": "medium",
        "specs": [
            {"id": "piers", "label": "bridge piers", "kind": "brick", "qty": 8, "min_studs": 4},
            {"id": "arch", "label": "arch pieces", "kind": "arch", "qty": 2, "optional": True},
            {"id": "deck", "label": "roadway", "kind": "plate", "qty": 2, "min_studs": 12},
            {"id": "railings", "label": "railings", "kind": "brick", "qty": 6, "max_studs": 4, "optional": True},
        ],
        "steps": [
            "Build two matching towers from the {piers}, four bricks tall, a good hand-span apart.",
            "Bridge the gap between them with the {arch} pieces facing each other. No arch pieces? Step plates inwards layer by layer to fake the curve.",
            "Lay the {deck} plates across the top to make the roadway.",
            "Line both edges of the roadway with the {railings}, leaving gaps so it looks like a fence.",
        ],
    },
    {
        "id": "mosaic-frame",
        "name": "Mosaic Tile Picture",
        "tagline": "A flat picture — the best use for a pile of odd single tiles.",
        "difficulty": "easy",
        "specs": [
            {"id": "canvas", "label": "canvas plate", "kind": "plate", "qty": 1, "min_studs": 16},
            {"id": "tiles", "label": "picture tiles", "kind": "tile", "qty": 16, "max_studs": 4},
            {"id": "frame", "label": "frame", "kind": "plate", "qty": 8, "max_studs": 8, "optional": True},
        ],
        "steps": [
            "Use the {canvas} as your picture surface.",
            "Sort the {tiles} into colour piles.",
            "Lay the tiles onto the canvas to make a simple pattern — a heart, a smiley, or diagonal stripes all work at this size.",
            "Border the edge with the {frame} pieces in a single contrasting colour.",
        ],
    },
    {
        "id": "flower-pot",
        "name": "Flower in a Pot",
        "tagline": "A tiny desk plant.",
        "difficulty": "easy",
        "specs": [
            {"id": "pot", "label": "pot", "kind": "brick", "qty": 4, "max_studs": 8},
            {"id": "soil", "label": "soil", "kind": "plate", "qty": 1, "max_studs": 8, "color_hint": "brown"},
            {"id": "stem", "label": "stem", "kind": "brick", "qty": 2, "max_studs": 2, "color_hint": "green"},
            {"id": "bloom", "label": "flower", "kind": "round", "qty": 3, "max_studs": 4, "optional": True},
        ],
        "steps": [
            "Build a small open box from the {pot} bricks, two layers high.",
            "Drop the {soil} plate inside so it sits flush with the rim.",
            "Stack the {stem} bricks up from the centre of the soil.",
            "Cluster the {bloom} pieces at the top of the stem as petals.",
        ],
    },
    {
        "id": "treasure-chest",
        "name": "Treasure Chest",
        "tagline": "A box with a lid that actually opens if you have a hinge.",
        "difficulty": "medium",
        "specs": [
            {"id": "base", "label": "chest base", "kind": "plate", "qty": 1, "min_studs": 6, "max_studs": 24},
            {"id": "walls", "label": "chest walls", "kind": "brick", "qty": 6, "max_studs": 8},
            {"id": "hinge", "label": "hinge", "kind": "hinge", "qty": 1, "optional": True},
            {"id": "lid", "label": "lid", "kind": "plate", "qty": 1, "min_studs": 6, "max_studs": 24},
            {"id": "slopes", "label": "curved lid", "kind": "slope", "qty": 2, "optional": True},
        ],
        "steps": [
            "Start with the {base} as the bottom of the chest.",
            "Wall the outside edge with the {walls}, two bricks high, leaving the inside hollow.",
            "Attach the {hinge} along the back rim. Without a hinge, just rest the lid on top.",
            "Build the lid from the {lid} plate and clip it to the hinge.",
            "Top the lid with the {slopes} facing outwards for a rounded chest shape.",
        ],
    },
    {
        "id": "staircase",
        "name": "Stepped Staircase",
        "tagline": "A technique exercise: offset stacking.",
        "difficulty": "easy",
        "specs": [
            {"id": "base", "label": "base", "kind": "plate", "qty": 1, "min_studs": 12},
            {"id": "steps", "label": "step bricks", "kind": "brick", "qty": 10, "min_studs": 4},
            {"id": "treads", "label": "treads", "kind": "tile", "qty": 4, "optional": True},
        ],
        "steps": [
            "Lay the {base} down lengthways.",
            "Put one {steps} brick at the near end.",
            "Add the next brick on top, pushed back by two studs so a step is exposed.",
            "Repeat, moving back two studs each time, until you run out of bricks or reach the far end.",
            "Cap each exposed step with a {treads} tile so the stairs are smooth to walk on.",
        ],
    },
]


def get_build(build_id: str) -> dict[str, Any] | None:
    return next((b for b in BUILD_LIBRARY if b["id"] == build_id), None)
