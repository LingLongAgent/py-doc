# din5008 — Bauplan

Ziel: einsatzbereites Package bis heute 21:00 — getestet.

- [x] Geometrie-Kern: DIN-5008-Maße Form A & B (Anschriftfeld, Falzmarken, Lochmarke, mm/pt). Tests.
- [ ] Datenmodell: Address/Party, LineItem, Money/USt, Dokument-Metadaten (Datum, Nummer, Betreff). Tests.
- [ ] Renderer: ReportLab-Letter-Layout (Anschriftfeld, Rücksendeangabe, Informationsblock rechts, Falz-/Lochmarken, Betreff, Fließtext, Fußzeile) für Form A & B.
- [ ] Rechnung: Positions-Tabelle + Netto/USt/Brutto + Zahlungsziel. Tests (Textextraktion + Summen).
- [ ] Angebot: Positionen + Gültigkeit. Tests.
- [ ] Vertrag: Parteien + nummerierte §-Klauseln + Unterschriftszeilen. Tests.
- [ ] Zahlungserinnerung/Mahnung: Bezug auf Rechnung, Stufe, Mahngebühr, Frist. Tests.
- [ ] High-Level-API + README-Beispiele + Beispiel-PDFs erzeugbar.
