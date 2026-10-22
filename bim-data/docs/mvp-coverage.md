# MVP-täckning: dataunderlag, inte godkända appkrav

| Funktion / krav | Källa och lokala filer | Konkret prov | Belägg/facit | Återstår |
| --- | --- | --- | --- | --- |
| Flera PDF-plan R1.1/R1.3 | se-skr, `raw/se-skr/2026-10-22/*plan.pdf` | Växla entré/övre plan, spara sida | 2 fysiska sidor per planfil; ritningsnummer i skalprotokoll | Explicita byggnadsplan-ID i appen |
| A/V/VS och flera BIM R1.2–R1.3 | digital_hub, sixty5, `raw/ifc-bench/<SHA>/projects/` | Samläs discipliner med fryst kamera | Faktiska filer, schema/enheter/GlobalId/plan i inventarium | Visuell/geodetisk samordning och appimport |
| Avlopp/dränering R1.4 | DigitalHub plumbing, objektindex/system | Välj S_Schmutzwasser/S_Regenwasser och granska lutning | Namngivna spill-/regnvattensystem; lutningsfält finns | Markdränering, fysisk riktning och full geometrisk lutningskontroll |
| Objekt-/rumsfrågor R2.1/T15 | Fyra IFC-projekt, `processed/qa/selected_questions.csv` | Samma 329 frågor i A och B | 25 granskade, endast 13 verified; korrigeringar separata | B:s IFC-retrieval saknas i appen; 304 ogranskade |
| Svensk dokumentchatt R2.1–R2.2 | se-ovk, Ekerö-PDF, `processed/qa/swedish_document_questions.csv` | Fråga om flöde/anmärkning och öppna fysisk sida 2/3 | 9 egna frågor med sidbelägg | Malung-Sälen kräver OCR; liveAI ej kört |
| Versionsbundna källor R2.3 | Oföränderliga original och manifesthash | Uppdatera en separat märkt testkopia och öppna historisk källa | Identitet/version finns; ingen verklig källrevision hämtad | Revisionsfixtur får inte beskrivas som äkta historik |
| Rapportfel och modell från ritning R2.4–R2.5 | se-ovk respektive se-skr som separata prov | Granska preliminärt förslag och källa | Svensk rapport/ritning, inga matchade IFC-par | Säker felplacering och ritning→modell-facit saknas |
| Förstaperson/navigation R3.1 | duplex, digital_hub IFC | Gå mellan rum; chattfokus får inte flytta kamera | Rums-/objekt-ID och geometri finns | Verkligt browserprov på dessa filer |
| Problemplats/kamera R3.2/R3.4/P1 | IFC GlobalId och PDF-sida | Skapa tydligt märkt testärende, återöppna samma plats | Objekt- och versionsidentitet finns | Verkliga skadeärenden/positioner saknas |
| Beskrivning/bilagor R3.3/P2–P3 | LTU, se-ovk separat | Länka relevant underlag i rätt testbyggnad | Äkta skickbeskrivningar/rapporter | Verkliga skadefoton och samhörande BCF saknas |
| Informationsruta R4.1–R4.3 | LTU IFC/CSV, `processed/qa/ltu_object_mapping.csv` | Välj dörr via GUID; visa skick och källskillnad | 10 exakt mappade av 11 CSV-rader | Namnkonflikt för o06 och materialskillnader |
| PDF-markering/sparande R5.1–R5.2 | se-skr ritningar | Markera, spara, öppna rätt sida/version | 7 riktiga sidor med läsbilder | Appflöde ej kört med dessa data |
| Kalibrering/mått R5.3–R5.4 | se-skr, `reports/skr-scale-checks.json` | Kalibrera utsatt mått, mät längd/area/omkrets | Ett verifierat linjemått per sida; cirka 1:100 | Oberoende areafacit och full verktygsacceptans |
| Räkna objekt R5.5 | se-skr och IFC-dörrar | Markera dörrar i plan; jämför med relevant IFC endast inom samma källa | IFC-antal belagt, inga matchade SKR-IFC | Manuellt dörrfacit för PDF ännu inte upprättat |
| Revisionsjämförelse R6.1–R6.3 | Inget verifierat kronologiskt par | Använd senare separat märkt fixtur | Inget äkta revisionsfacit | Riktiga revisionspar saknas; ny-/tillbyggnad är inget bevisat par |
| Mobil/prestanda | Duplex 12,8 MB IFC mot Sixty5 839,9 MB IFC | Samma enhet/nät; mät importtid, minne, FPS | Bytes, objekt, geometriantal och stickprovstrianglar inventerade | Full geometri, mobil och konverteringsprestanda ej uppmätt |

Samtliga sökvägar utgår från `bim-data/`. Exakt SHA och filer finns i [manifestet](../manifest.csv). Jämför inte resultat som bygger på olika filversioner eller kalla ett parse-resultat ett godkänt appkrav.
