from din5008.geometry import (
    PAGE_HEIGHT_MM,
    Form,
    geometry_for,
    mm_to_pt,
    pt_to_mm,
    y_from_top_pt,
)


def test_form_a_places_address_field_higher_than_b():
    a = geometry_for(Form.A)
    b = geometry_for("B")
    assert a.address_field_top_mm == 27.0
    assert b.address_field_top_mm == 45.0
    assert a.address_field_top_mm < b.address_field_top_mm


def test_fold_marks_per_form():
    a, b = geometry_for("A"), geometry_for("B")
    assert (a.first_fold_mark_mm, a.second_fold_mark_mm) == (87.0, 192.0)
    assert (b.first_fold_mark_mm, b.second_fold_mark_mm) == (105.0, 210.0)


def test_recipient_zone_below_field_top():
    a = geometry_for("A")
    assert a.recipient_zone_top_mm > a.address_field_top_mm
    assert a.address_field_bottom_mm == 67.0


def test_mm_pt_roundtrip_and_y_from_top():
    assert round(pt_to_mm(mm_to_pt(50.0)), 6) == 50.0
    # 0 mm from top == top edge == full page height in points
    assert round(y_from_top_pt(0.0), 4) == round(mm_to_pt(PAGE_HEIGHT_MM), 4)
