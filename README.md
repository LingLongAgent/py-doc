# din5008

Python-Package zum Erzeugen **offizieller Geschäftsdokumente** als PDF nach
**DIN 5008 – Form A und Form B**:

- **Rechnung** (Positionen, USt, Summen, Zahlungsziel)
- **Angebot**
- **Vertrag**
- **Zahlungserinnerung / Mahnung**

Klare Struktur: Geometrie (DIN-Maße) ist von der Darstellung getrennt und voll
getestet. Form A (kleiner/kein Briefkopf, Anschriftfeld bei 27 mm) und Form B
(großer Briefkopf, Anschriftfeld bei 45 mm) sind jeweils implementiert.

```python
from din5008 import Form
from din5008.documents import Invoice, InvoiceItem
# ... Absender/Empfänger/Positionen füllen ...
pdf_bytes = invoice.render(form=Form.B)
open("rechnung.pdf", "wb").write(pdf_bytes)
```

## Entwicklung
```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
ruff check . && pytest -q
```

Status: Geometrie-Kern (Form A/B) steht; Dokumenttypen folgen — siehe `docs/PLAN.md`.
