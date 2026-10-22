# Kontrollresultat

Kört 2026-10-22T13:29:48.346512+00:00. 54 originalfiler, 1,085,792,227 byte.

- IFC: 27 parsade filer, 207699 IfcProduct (inte unika byggnadsdelar mellan discipliner).
- PDF: 6 filer, 20 sidor; 16 sidor utan extraherbar text.
- Frågor: 329 aktiva, 0 olösta modellreferenser.
- IFC-geometri: högst 24 spridda objekt per fil. Placeringar/enheter/plan/system sparade. Stickprovsbounds bevisar inte samordning. Visuell federationskontroll återstår.
- Parse-resultat bevisar inte projekteringskvalitet. PDF-skalor och facitgranskning redovisas separat.
- Fel: 1; detaljer i validation-summary.json.

Miljö: Python 3.11.15; huggingface_hub 2.2.0, ifcopenshell 0.9.0.post1, pypdf 6.21.2, pymupdf 2.0.
