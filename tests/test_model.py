import pytest

from py_doc.model import (
    DocumentMeta,
    LineItem,
    Party,
    Sender,
    compute_totals,
    format_euro,
    format_percent,
    format_quantity,
)


def test_format_euro_german_grouping_and_decimal():
    assert format_euro(123456) == "1.234,56 €"
    assert format_euro(5) == "0,05 €"
    assert format_euro(0) == "0,00 €"
    assert format_euro(1000000) == "10.000,00 €"
    assert format_euro(-123456) == "-1.234,56 €"


def test_format_quantity_and_percent():
    assert format_quantity(3.0) == "3"
    assert format_quantity(2.5) == "2,5"
    assert format_percent(0.19) == "19 %"
    assert format_percent(0.07) == "7 %"
    assert format_percent(0.085) == "8,5 %"


def test_line_item_cents_math_rounds_per_line():
    item = LineItem("Beratung", quantity=3, unit="Std.", unit_price_cents=9000, vat_rate=0.19)
    assert item.net_cents() == 27000
    assert item.vat_cents() == 5130  # round(27000 * 0.19)
    assert item.gross_cents() == 32130


def test_line_item_rounding_is_per_line_not_float():
    # 0.333 * 100 = 33.3 -> rounded net, then VAT on the rounded net.
    item = LineItem("Anteil", quantity=0.333, unit="Stk.", unit_price_cents=100, vat_rate=0.19)
    assert item.net_cents() == 33
    assert item.vat_cents() == 6  # round(33 * 0.19) == round(6.27)


def test_compute_totals_multi_rate_vat():
    items = [
        LineItem("Ware A", quantity=2, unit="Stk.", unit_price_cents=10000, vat_rate=0.19),
        LineItem("Ware B", quantity=1, unit="Stk.", unit_price_cents=5000, vat_rate=0.07),
    ]
    totals = compute_totals(items)
    assert totals.net_cents == 25000
    assert totals.vat_by_rate == {0.19: 3800, 0.07: 350}
    assert totals.vat_total_cents == 4150
    assert totals.gross_cents == 29150
    # Invariant that keeps accountants happy.
    assert totals.net_cents + totals.vat_total_cents == totals.gross_cents


def test_party_validation_and_address_lines():
    with pytest.raises(ValueError):
        Party(name="   ")
    p = Party(
        name="Erika Mustermann",
        company="Muster GmbH",
        street="Musterstr. 1",
        postal_code="10115",
        city="Berlin",
        country="Deutschland",
    )
    assert p.address_lines() == [
        "Muster GmbH",
        "Erika Mustermann",
        "Musterstr. 1",
        "10115 Berlin",
        "Deutschland",
    ]


def test_line_item_validation():
    with pytest.raises(ValueError):
        LineItem("", quantity=1, unit="Stk.", unit_price_cents=100, vat_rate=0.19)
    with pytest.raises(ValueError):
        LineItem("X", quantity=0, unit="Stk.", unit_price_cents=100, vat_rate=0.19)
    with pytest.raises(ValueError):
        LineItem("X", quantity=1, unit="Stk.", unit_price_cents=-1, vat_rate=0.19)


def test_document_meta_requires_subject():
    with pytest.raises(ValueError):
        DocumentMeta(subject="", date="24.06.2026")


def test_sender_footer_lines():
    sender = Sender(
        party=Party(name="Muster GmbH"),
        bank_name="Sparkasse",
        iban="DE12 3456",
        bic="ABCDEF",
        tax_number="12/345/67890",
        vat_id="DE123456789",
    )
    lines = sender.footer_lines()
    assert any("IBAN DE12 3456" in line for line in lines)
    assert any("USt-IdNr. DE123456789" in line for line in lines)
