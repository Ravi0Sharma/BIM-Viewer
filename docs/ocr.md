# Lokal PDF-OCR, D-090

## Aktuellt beteende

[Extraktionen](../bim-main/backend/workspace/documents/pdf_extract.py) läser först text från varje fysisk PDF-sida. Helt textsaknade sidor rasteriseras och OCR-tolkas lokalt med PyMuPDF/Tesseract, svenska och engelska. Detta täcker både skannade sidor och bokstäver ritade som vektorkonturer. Originalfilen skrivs aldrig om. Sidor med befintlig text använder den texten; bildregioner på sådana blandade sidor OCR-tolkas inte.

OCR följer [bearbetningsprocessens](../bim-main/backend/workspace/cli/processing.py) befintliga tidsgräns. Standard är 300 dpi. Raster begränsas till 25 miljoner pixlar genom sänkt dpi; skulle det kräva mindre än 72 dpi redovisas `page-too-large`. En misslyckad OCR-sida hindrar inte indexering av läsbar text på andra sidor. Saknade språkdata, avstängd OCR, motorfel och resultat utan text redovisas uttryckligen. Att ett index är `ready` betyder därför inte att alla sidor är läsbara.

## Metadata och relationer

`Generation.config.parser` är `pymupdf-text-ocr-v2`. `Generation.config.pages` sparar sidmetadata för just den extraktionen. `textStatus` är fortsatt `ready` eller `no-text`; `textSource` anger `native`, `ocr` eller `none`. `ocr.status` anger `not-needed`, `ready`, `no-text`, `disabled`, `unavailable` eller `failed`, med motor, språk och använd dpi när OCR prövats.

`Page` bevarar ursprunglig sidmetadata/koordinatgeometri. Omindexering skapar en ny generation med nya textblock och extraktionsmetadata; äldre generationer och citationer finns kvar. Sökning läser generationens metadata, anger `textSource` på textkällor och redovisar `ocrPages`, `ocrGaps` samt `pagesWithoutText`. API:s sidlista använder aktuell generations metadata med äldre `Page`-rader som reserv. Sidnummer, cropbox, rotation, UserUnit och koordinatsystem behåller samma kontrakt som tidigare.

## Installation och drift

D-117 sätter den privata lokala `.env`-filens `TESSDATA_PREFIX` till den redan verifierade `.runtime/tessdata`-katalogen. Därmed hittar också direktstart av API/worker svenska och engelska språkdata vid nästa processstart. Den enda installationsmallen är nu [`.env.example`](../bim-main/.env.example), med kommenterat exempel för annan katalog; den skriver inte en maskinspecifik sökväg i delad konfiguration.

Från projektroten:

```sh
bim-main/backend/.venv/bin/python bim-data/scripts/setup_ocr.py
bim-main/backend/.venv/bin/python bim-data/scripts/setup_ocr.py --offline
```

[Installationsscriptet](../bim-data/scripts/setup_ocr.py) hämtar enbart officiella `swe`-/`eng`-språkfiler från låst tessdata_fast-commit och kontrollerar SHA-256 före skrivning. Befintliga avvikande filer skrivs inte över. Språkdata och `sources.json` ligger lokalt i ignorerade `bim-main/.runtime/tessdata`; inga PDF-filer lämnar datorn.

[Startprofilen](../bim-data/scripts/start_workspace.sh) använder denna katalog som `TESSDATA_PREFIX` om den finns och ingen extern variabel angetts. Annan lokal start behöver explicit `TESSDATA_PREFIX=/absolut/sökväg/tessdata` eller installerad system-Tesseract. [Dockerfilen](../bim-main/Dockerfile) installerar Tesseract med svenska och engelska språkpaket. Inget nytt Python-paket behövs.

| Inställning | Standard |
| --- | --- |
| `WORKSPACE_PDF_OCR` | `1`; annat värde stänger av OCR |
| `WORKSPACE_OCR_LANGUAGE` | `swe+eng`; alla angivna språkdata måste finnas |
| `WORKSPACE_OCR_DPI` | `300`, begränsat till 72–600 före pixelgränsen |
| `TESSDATA_PREFIX` | Systemets språkdatakatalog, eller explicit sökväg |

Omstart krävs efter ändrad processmiljö. Befintliga index får OCR först efter omindexering. Behåll backup och gamla generationer. [Utvecklingsguiden](development.md) beskriver profil, tidsgränser och återställning.

## Verifiering och gränser

Den 23 oktober 2026 passerade 10 fokuserade tester: sidor med respektive utan text, OCR-provenance, saknade språkdata, avstängd OCR, motorfel utan läckt feltext, pixelgräns, immutable generationer, faktisk lokal raster-OCR genom workspace-index och sökning samt befintliga koordinat-/källtester. [Testkod](../bim-main/backend/tests/test_pdf_ocr.py). Den verkliga motortesten hoppas uttryckligen över om språkdata saknas; vid denna körning fanns språkdata och testet kördes.

[Extraktionsprovet på verkliga original](../bim-data/reports/pdf-ocr.json) gav sökbar OCR-text på samtliga 16 sidor i fem tidigare textsaknade filer, totalt 27 textblock. Alla fem originalhashar var oförändrade. Malung gav träff på `VENTILATION`/`Besiktningsprotokoll`; alla SKR-filer på `VITSIPPAN`/`RITNINGSNR`.

| Underlag | OCR-sidor | Textblock | Tid |
| --- | --- | --- | --- |
| Malung-Sälen OVK 2017 | 9/9 | 18 | 92,75 s |
| SKR nybyggnad fasad | 2/2 | 2 | 28,70 s |
| SKR tillbyggnad plan | 2/2 | 3 | 30,79 s |
| SKR nybyggnad plan | 2/2 | 3 | 34,89 s |
| SKR nybyggnad sektion | 1/1 | 1 | 6,69 s |

Driftsprovet är nu också genomfört: de fem befintliga PDF-versionerna har nya OCR-generationer i den lokala appen, 16/16 sidor med text, inga textsaknade sidor och sökträffar på VITSIPPAN respektive VENTILATION. Malungs titel har uppdaterats från OCR saknas. [Versioner, jobb och faktisk söktäckning](../bim-data/reports/data-gaps-workspace.json). Äldre importgenerationer och original finns kvar.

OCR ger sökbar text, inte verifierade mått, tabellrelationer eller fullständig läsning. Stavfel, radordning och tecken som misstas för text förekommer. Kontrollera alltid citerad originalsida före beslut. Numeriska uppgifter i OCR är inte kalibreringsunderlag. Automatisk kvalitetsmätning mot transkriberat facit ingår inte. Dockerpaketeringen har inte byggverifierats.

Tekniska källor: [PyMuPDF:s OCR-API](https://pymupdf.readthedocs.io/en/latest/page.html#Page.get_textpage_ocr), [officiella tessdata_fast-språkmodeller](https://github.com/tesseract-ocr/tessdata_fast/tree/87416418657359cb625c412a48b6e1d6d41c29bd) och [Tesseracts språkdatabeskrivning](https://tesseract-ocr.github.io/tessdoc/Data-Files).
