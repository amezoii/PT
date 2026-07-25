import pytest

from app.matcher import InventoryPool, match_build, render_steps
from app.partspec import PartSpec


def line(name, color="Red", quantity=10, part_num="0001"):
    return {
        "part_num": part_num,
        "name": name,
        "color_name": color,
        "color_rgb": "C91A09",
        "quantity": quantity,
        "img_url": None,
    }


def test_allocates_requested_quantity():
    pool = InventoryPool([line("Brick 2 x 4", quantity=6)])
    spec = PartSpec(id="wall", label="wall", kind="brick", qty=4, min_studs=8)
    result = match_build([spec], pool)

    assert result.satisfied
    assert sum(a["quantity"] for a in spec.matched) == 4
    assert result.coverage == 1.0


def test_pool_is_consumed_across_specs():
    pool = InventoryPool([line("Brick 2 x 4", quantity=5)])
    first = PartSpec(id="a", label="a", kind="brick", qty=4)
    second = PartSpec(id="b", label="b", kind="brick", qty=4)
    result = match_build([first, second], pool)

    assert sum(a["quantity"] for a in first.matched) == 4
    assert sum(a["quantity"] for a in second.matched) == 1
    assert not result.satisfied
    assert result.coverage == pytest.approx(5 / 8)


def test_falls_back_to_substitute_kinds():
    pool = InventoryPool([line("Plate 2 x 4", quantity=8)])
    spec = PartSpec(id="wall", label="wall", kind="brick", qty=4)
    result = match_build([spec], pool)

    assert result.satisfied
    assert all(a["substitute"] for a in spec.matched)


def test_optional_specs_do_not_block_buildability():
    pool = InventoryPool([line("Brick 2 x 4", quantity=4)])
    needed = PartSpec(id="a", label="a", kind="brick", qty=4)
    extra = PartSpec(id="b", label="b", kind="windscreen", qty=1, optional=True)
    result = match_build([needed, extra], pool)

    assert result.satisfied
    assert extra.matched == []
    assert result.missing == []


def test_color_hint_is_preferred_when_available():
    pool = InventoryPool(
        [
            line("Brick 1 x 2", color="Blue", quantity=20, part_num="3004b"),
            line("Brick 1 x 2", color="Brown", quantity=6, part_num="3004n"),
        ]
    )
    spec = PartSpec(id="trunk", label="trunk", kind="brick", qty=3, color_hint="brown")
    match_build([spec], pool)

    assert spec.matched[0]["color_name"] == "Brown"


def test_missing_parts_are_reported():
    pool = InventoryPool([line("Brick 2 x 4", quantity=1)])
    spec = PartSpec(id="wall", label="wall", kind="brick", qty=5)
    result = match_build([spec], pool)

    assert not result.satisfied
    assert result.missing  # names the shortfall so the UI can show it


def test_render_steps_substitutes_real_part_names():
    pool = InventoryPool([line("Brick 2 x 4", color="Blue")])
    spec = PartSpec(id="base", label="base", kind="brick", qty=1)
    match_build([spec], pool)

    rendered = render_steps(["Put the {base} down."], [spec])
    assert rendered == ["Put the blue 2x4 brick down."]


def test_render_steps_absorbs_a_repeated_noun():
    pool = InventoryPool([line("Brick 2 x 4", color="Blue")])
    spec = PartSpec(id="legs", label="legs", kind="brick", qty=1)
    match_build([spec], pool)

    # "…{legs} brick on each foot" must not become "…brick brick on each foot".
    assert render_steps(["Stand a {legs} brick on each foot."], [spec]) == [
        "Stand a blue 2x4 brick on each foot."
    ]


def test_render_steps_carries_plurality_onto_the_part():
    pool = InventoryPool([line("Plate 2 x 6", color="Black", quantity=4)])
    spec = PartSpec(id="hull", label="hull", kind="plate", qty=2)
    match_build([spec], pool)

    assert render_steps(["Stack the two {hull} plates."], [spec]) == [
        "Stack the two black 2x6 plates."
    ]
    # The generic noun "pieces" is absorbed the same way.
    assert render_steps(["Stack the {hull} pieces."], [spec]) == [
        "Stack the black 2x6 plates."
    ]


def test_render_steps_keeps_words_that_are_not_the_part_noun():
    pool = InventoryPool([line("Brick 2 x 4", color="Red")])
    spec = PartSpec(id="base", label="base", kind="brick", qty=1)
    match_build([spec], pool)

    assert render_steps(["Put the {base} flat on the table."], [spec]) == [
        "Put the red 2x4 brick flat on the table."
    ]


def test_render_steps_falls_back_when_nothing_matched():
    spec = PartSpec(id="base", label="base", kind="hinge", qty=1)
    rendered = render_steps(["Attach the {base}."], [spec])
    assert "hinge" in rendered[0]
    assert "{base}" not in rendered[0]


def test_render_steps_pluralizes_from_quantity_when_no_noun_follows():
    pool = InventoryPool([line("Wheel Rim 8 x 17.5", color="Black", quantity=8)])
    spec = PartSpec(id="wheels", label="wheels", kind="wheel", qty=4)
    match_build([spec], pool)

    # No trailing noun to absorb, so the quantity decides plurality.
    assert render_steps(["Press two {wheels} onto the base."], [spec]) == [
        "Press two black wheels onto the base."
    ]
