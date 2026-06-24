# py_doc — Bauplan

Ziel: einsatzbereites Package bis heute 21:00 — getestet.

- [x] Geometrie-Kern: DIN-5008-Maße Form A & B (Anschriftfeld, Falzmarken, Lochmarke, mm/pt). Tests.
- [x] Datenmodell: Address/Party, LineItem, Money/USt, Dokument-Metadaten (Datum, Nummer, Betreff). Tests.
- [x] Renderer: ReportLab-Letter-Layout (Anschriftfeld, Rücksendeangabe, Informationsblock rechts, Falz-/Lochmarken, Betreff, Fließtext, Fußzeile) für Form A & B.
- [x] Rechnung: Positions-Tabelle + Netto/USt/Brutto + Zahlungsziel. Tests (Textextraktion + Summen).
- [x] Angebot: Positionen + Gültigkeit. Tests.
- [x] Vertrag: Parteien + nummerierte §-Klauseln + Unterschriftszeilen. Tests.
- [x] Zahlungserinnerung/Mahnung: Bezug auf Rechnung, Stufe, Mahngebühr, Frist. Tests.
- [x] High-Level-API + README-Beispiele + Beispiel-PDFs erzeugbar.
