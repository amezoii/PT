from app.partspec import PartShape, PartSpec, classify


def test_classifies_basic_bricks_and_plates():
    assert classify("Brick 2 x 4") == PartShape("brick", 2, 4)
    assert classify("Plate 1 x 8") == PartShape("plate", 1, 8)
    assert classify("Tile 2 x 2") == PartShape("tile", 2, 2)


def test_dimensions_are_order_independent():
    assert classify("Plate 4 x 2") == classify("Plate 2 x 4")


def test_specific_kinds_win_over_generic_ones():
    # "Technic Brick 1 x 4" contains "brick" but should classify as technic.
    assert classify("Technic Brick 1 x 4 [4 Holes]").kind == "technic"
    # "Plate Round 1 x 1" contains "plate" but round is the more useful shape.
    assert classify("Plate Round 1 x 1").kind == "round"
    assert classify("Minifig Head Standard Grin").kind == "minifig"


def test_unparseable_names_still_classify():
    shape = classify("Tyre 21mm D. x 12mm")
    assert shape.kind == "wheel"
    assert shape.studs is None


def test_absurd_dimensions_are_ignored():
    # 87 studs wide isn't a real brick dimension — don't trust it.
    assert classify("Sticker Sheet for Set 87 x 100").width is None


def test_spec_matching_respects_stud_bounds():
    spec = PartSpec(id="x", label="x", kind="brick", min_studs=8)
    assert spec.matches(classify("Brick 2 x 4"))
    assert not spec.matches(classify("Brick 1 x 2"))

    capped = PartSpec(id="x", label="x", kind="brick", max_studs=4)
    assert capped.matches(classify("Brick 2 x 2"))
    assert not capped.matches(classify("Brick 2 x 4"))


def test_substitutes_only_apply_in_loose_mode():
    spec = PartSpec(id="x", label="x", kind="brick")
    plate = classify("Plate 2 x 4")
    assert not spec.matches(plate, strict=True)
    assert spec.matches(plate, strict=False)


def test_substitutes_can_be_disabled():
    spec = PartSpec(id="x", label="x", kind="brick", allow_substitutes=False)
    assert not spec.matches(classify("Plate 2 x 4"), strict=False)
