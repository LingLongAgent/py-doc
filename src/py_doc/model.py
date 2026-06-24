"""Data model for German business documents — parties, money, line items.

Money is the hard part to get right: representing it as floats invites rounding
drift that, accumulated over an invoice, produces totals that are off by a cent
and that no accountant will accept. So every amount lives as an **integer number
of cents** and all arithmetic stays in integer cents until the very last step,
where :func:`format_euro` turns it into the German display form ``1.234,56 €``.

VAT (Umsatzsteuer) is computed per line and rounded to whole cents per line,
then aggregated per rate — this matches how German invoices show "USt 19 %" and
"USt 7 %" as separate summary lines.
"""

from __future__ import annotations

from dataclasses import dataclass, field


def format_euro(cents: int) -> str:
    """Format an integer cent amount as German currency, e.g. ``1.234,56 €``.

    Negative amounts keep the sign in front of the number: ``-1.234,56 €``.
    """
    sign = "-" if cents < 0 else ""
    whole, fraction = divmod(abs(cents), 100)
    # German grouping uses a dot as the thousands separator and a comma as the
    # decimal separator — the opposite of the English convention.
    grouped = f"{whole:,}".replace(",", ".")
    return f"{sign}{grouped},{fraction:02d} €"


def format_quantity(quantity: float) -> str:
    """Format a quantity for display: integers without decimals, else 1–3 places.

    ``3.0`` becomes ``3`` and ``2.5`` becomes ``2,5`` (German decimal comma).
    """
    if quantity == int(quantity):
        return str(int(quantity))
    text = f"{quantity:.3f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


def format_percent(rate: float) -> str:
    """Format a VAT rate like ``0.19`` as ``19 %`` (or ``8,5 %`` if fractional)."""
    # Round first: 0.07 * 100 is 7.0000000000000009 in float, so a bare
    # equality check against int(percent) would wrongly take the decimal branch.
    percent = round(rate * 100, 4)
    if percent == int(percent):
        return f"{int(percent)} %"
    return f"{percent:.1f}".replace(".", ",") + " %"


@dataclass(frozen=True)
class Party:
    """A person or organisation on a document (sender or recipient).

    Only ``name`` is strictly required; the rest are optional so the model can
    describe both a private individual and a full company with VAT id.
    """

    name: str
    company: str | None = None
    street: str | None = None
    postal_code: str | None = None
    city: str | None = None
    country: str | None = None
    contact: str | None = None
    email: str | None = None
    phone: str | None = None
    vat_id: str | None = None

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("Party.name must not be blank")

    def address_lines(self) -> list[str]:
        """Return the postal address as the lines printed in the address field.

        Order follows German convention: company (if any), then the person,
        street, and finally the "PLZ Ort" line, with country last if given.
        """
        lines: list[str] = []
        if self.company:
            lines.append(self.company)
        lines.append(self.name)
        if self.street:
            lines.append(self.street)
        city_line = " ".join(part for part in (self.postal_code, self.city) if part)
        if city_line:
            lines.append(city_line)
        if self.country:
            lines.append(self.country)
        return lines


@dataclass(frozen=True)
class Sender:
    """The document's issuer: a :class:`Party` plus banking and tax details.

    These extra fields populate the footer line (bank/IBAN/BIC, tax number) that
    German invoices are legally required to carry.
    """

    party: Party
    bank_name: str | None = None
    iban: str | None = None
    bic: str | None = None
    tax_number: str | None = None  # Steuernummer
    vat_id: str | None = None  # USt-IdNr. (may differ from party.vat_id)
    register_court: str | None = None  # Amtsgericht / Handelsregister
    register_number: str | None = None  # HRB ...

    def footer_lines(self) -> list[str]:
        """Build the optional footer block: a bank line and a tax/register line."""
        bank_parts = [
            part
            for part in (
                self.bank_name,
                f"IBAN {self.iban}" if self.iban else None,
                f"BIC {self.bic}" if self.bic else None,
            )
            if part
        ]
        tax_parts = [
            part
            for part in (
                f"Steuer-Nr. {self.tax_number}" if self.tax_number else None,
                f"USt-IdNr. {self.vat_id}" if self.vat_id else None,
                f"{self.register_court} {self.register_number}"
                if self.register_court and self.register_number
                else None,
            )
            if part
        ]
        lines: list[str] = []
        if bank_parts:
            lines.append(" · ".join(bank_parts))
        if tax_parts:
            lines.append(" · ".join(tax_parts))
        return lines


@dataclass(frozen=True)
class LineItem:
    """A single billable position on an invoice or offer.

    ``unit_price_cents`` is the net price per unit in integer cents; ``vat_rate``
    is a fraction such as ``0.19``. All money helpers return integer cents so no
    floating-point money ever leaves this class.
    """

    description: str
    quantity: float
    unit: str
    unit_price_cents: int
    vat_rate: float

    def __post_init__(self) -> None:
        if not self.description or not self.description.strip():
            raise ValueError("LineItem.description must not be blank")
        if self.quantity <= 0:
            raise ValueError("LineItem.quantity must be positive")
        if self.unit_price_cents < 0:
            raise ValueError("LineItem.unit_price_cents must not be negative")
        if self.vat_rate < 0:
            raise ValueError("LineItem.vat_rate must not be negative")

    def net_cents(self) -> int:
        """Net line total: quantity × unit price, rounded to whole cents."""
        return round(self.quantity * self.unit_price_cents)

    def vat_cents(self) -> int:
        """VAT for this line, rounded to whole cents (per-line rounding)."""
        return round(self.net_cents() * self.vat_rate)

    def gross_cents(self) -> int:
        """Gross line total = net + VAT, in integer cents."""
        return self.net_cents() + self.vat_cents()


@dataclass(frozen=True)
class Totals:
    """Aggregated money for a set of line items, all in integer cents.

    ``vat_by_rate`` maps each VAT rate present to its summed (per-line-rounded)
    VAT amount, so an invoice mixing 19 % and 7 % goods shows both lines.
    """

    net_cents: int
    vat_by_rate: dict[float, int]
    gross_cents: int

    @property
    def vat_total_cents(self) -> int:
        return sum(self.vat_by_rate.values())


def compute_totals(items: list[LineItem]) -> Totals:
    """Sum a list of line items into net / per-rate VAT / gross integer cents.

    Per-line rounding is applied first (in :class:`LineItem`), then summed, which
    is the method German invoices use and which keeps net + VAT == gross exactly.
    """
    net = sum(item.net_cents() for item in items)
    vat_by_rate: dict[float, int] = {}
    for item in items:
        vat_by_rate[item.vat_rate] = vat_by_rate.get(item.vat_rate, 0) + item.vat_cents()
    gross = net + sum(vat_by_rate.values())
    # Drop zero-VAT noise but keep an explicit 0 % line if that is the only rate.
    vat_by_rate = {rate: amount for rate, amount in vat_by_rate.items()} or {0.0: 0}
    return Totals(net_cents=net, vat_by_rate=vat_by_rate, gross_cents=gross)


@dataclass(frozen=True)
class DocumentMeta:
    """Per-document metadata shared by all letter types.

    ``info_fields`` is an ordered list of (label, value) pairs that the renderer
    prints right-aligned as the Informationsblock (e.g. "Rechnungs-Nr.", "Datum").
    """

    subject: str
    date: str  # already formatted, e.g. "24.06.2026"
    info_fields: list[tuple[str, str]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.subject or not self.subject.strip():
            raise ValueError("DocumentMeta.subject must not be blank")
