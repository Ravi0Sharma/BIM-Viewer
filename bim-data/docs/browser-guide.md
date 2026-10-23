# Börja med de riktiga underlagen

Öppna [**Byggblick**](http://127.0.0.1:5173/). Gamla demo-/testbyggnader har rensats med återställningskopia. Projektlistan är numrerad för en enkel ordning. Det här är verkligt publicerade utvecklingsunderlag, inte en kunds samordnade projekt.

## Rekommenderad ordning

1. **01 · DigitalHub — arkitektur, ventilation och VS.** Börja med arkitektur. Rotera och zooma, öppna **Objekt** och välj ett rum eller en dörr. Slå på ventilation, värme och vatten/avlopp en i taget i vänsterbiblioteket. Välj modellens våningsplan. I chatten kan du prova ”Hur många registrerade IFC-våningar finns i modellen?” med arkitekturrevisionen vald; kontrollera modellkällan. Prova **Gå i modellen**, **Snitt** och **Dölj**. De fyra disciplinerna hör till samma huvudprojekt, men full geodetisk/visuell samordning är inte godkänd av en lyckad import.
2. **02 · Duplex — liten referensmodell.** Två IFC-filer gör det enklare att känna igen rum, dörrar och installationer. Bra för att lära sig objektval, förstapersonsvy och kamera. Hela Duplex är samtidigt A/B-paketets holdout: använd inte dess facit till promptjustering/träning.
3. **03 · SKR — nybyggnad, ritningsexempel.** Öppna planritningen i biblioteket. Växla mellan fysisk sida 1 (entréplan) och 2 (övre plan). Prova kommentar, markering och mätning. Kalibrera varje sida mot ett utsatt mått; linjens ändmarkeringar är måttpunkterna. Fasader och sektion finns som egna dokument.
4. **04 · SKR — tillbyggnad, ritningsexempel.** Planerna visar tillbyggnad/takterrass. Detta är ett eget underlag, inte ett verifierat kronologiskt revisionspar med nybyggnadsritningarna och inte en ritning till DigitalHub.
5. **05 · Stenhamraskolan — OVK 2020.** Öppna rapporten. Fråga chatten om anmärkningar, kontrollera vilket textutdrag som hittas och klicka källan till rätt fysisk sida. Standardläget ger källutdrag, inte genererade AI-slutsatser. Rapporten beskriver 2020, inte dagens godkännandestatus.
6. **06 · Malung-Sälen — OVK 2017, skannad.** Rapporten kan läsas i PDF-vyn men saknar sökbar text. OCR är inte gjord. Använd den för att förstå skillnaden mellan att en fil kan visas och att chatten kan söka i den.
7. **07 · LTU — enskilda byggnadsdelar.** Varje dörr/fönster har egen arbetsyta, eftersom modellerna är lösa objekt och inte en gemensam byggnad. Öppna objektets egenskaper och leta efter Pset_Condition och Pset_ReclaimedComponent. CSV-källan och IFC kan ha olika material-/namnuppgifter. Window s02 o06 har ingen säker koppling till CSV:s s01 o06.
8. **08 · Dental Clinic — rum och dörrar.** Arkitektur och konstruktion för en större och annan byggnadstyp. MEP-filen har ett dokumenterat parserfel och har därför inte importerats.
9. **09 · Sixty5 — stort flerbostadsprojekt.** Sju discipliner. Arkitekturen visas först; aktivera extra modeller en i taget. Större modellfiler kan ta längre tid att konvertera, ladda och visa. En färdig bakgrundskonvertering är inte ett genomfört mobil-/prestandaprov.

## Vad finns i appen?

**26 IFC-modeller och 6 PDF-original** färdigbearbetade i 19 källseparerade arbetsytor. Samtliga original- och modellartefakthashar är kontrollerade; [slutkontrollen](../reports/workspace-audit.md) passerade. 24 geometri-/CRS-varningar finns kvar och redovisas per modell. Aktuell bearbetningsstatus per fil finns i [importrapporten](../reports/workspace-import.json); uppladdat betyder inte färdigkonverterat. Appens **Jobb** visar kö, bearbetning och eventuella fel för valt projekt.

Originalens SHA-256 jämförs med appens uppladdade versioner. Originalnamn och källversioner bevaras. Den felande Dental Clinic-MEP-filen och LTU:s IFC-egenskapsdefinition är kvar i rådata men visas inte som fungerande modeller. CSV-frågor, facit, licenser och metadataregister har inte lagts i chattens retrieval-index.

Arkitektur är första synliga disciplin där den finns; annars visas första modellen. Övriga modeller finns fortfarande i biblioteket. För SKR/OVK väljer du ett dokument för att lämna den tomma modellvyn. De svenska underlagen är egna projekt och saknar belagd koppling till de internationella modellerna.

**Chatten hämtar underlag ur PDF-text, konverterad modellmetadata och anteckningar.** `sources` visar lokala utdrag; uttryckligt `openai` genererar svar med dessa källor enligt [D-069:s konfiguration](../../docs/development.md#konfiguration). Välj aktuell flik, öppna flikar, allt projektinnehåll eller eget urval och kontrollera revisionsbrickorna. Modellkällor kan innehålla registrerade plan, konverterade objekttyper, namn, ID och egenskaper. Chatten får ingen bild av den öppna 3D-vyn och gör ingen geometrisk kollisionsanalys. Den läser inte hela IFC-relationsgrafen och garanterar inte kompletta antal över flera discipliner. Högst sex utdrag hämtas; källorna måste granskas. SKR:s text är vektorkonturer och Malung-Sälens sidor raster; de behöver OCR/manuell avläsning för textsökning. Full BIM-sökning och själva A/B-jämförelsen återstår.

## Spara ett eget ärende

Välj en verklig modellplats eller en PDF-sida, skapa ett eget tydligt märkt **övningsärende**, skriv en beskrivning och spara. Återöppna det via bibliotekets **Problem** och kontrollera plats/kamera och underlag. En ny övningsanteckning är din testdata, inte en verklig besiktningsanmärkning från källmaterialet. Inga ärenden eller skador har skapats automatiskt vid importen.

## Lokal start och återställningskopia

Backend körs med demo avstängt, en worker, 512 MiB uppladdningsgräns och 1 800 sekunders gräns per konvertering. Den högre gränsen behövs för Sixty5. D-069 låter processmiljön och därefter `bim-main/.env` välja AI-läge; standard är `sources`, lokal konfiguration väljer uttryckligen `openai`. Befintlig API-nyckel bevaras. Ändrad konfiguration kräver omstart; [körstatus](../../docs/verification.md#d-069--ai-läge-från-konfiguration-22-oktober-2026) skiljer aktivt läge från faktiskt genererat svar.

Från projektroten, med den befintliga lokala PostgreSQL-servern på port 55432:

```sh
sh bim-data/scripts/start_workspace.sh
```

Vite på 5173 startas enligt [utvecklingsguiden](../../docs/development.md). För att uppdatera importstatus utan ny uppladdning:

```sh
bim-main/backend/.venv/bin/python bim-data/scripts/load_workspace.py --status
```

[Städprotokollet](../reports/browser-cleanup.json) anger vilka 50 byggnader som rensades och var återställningskopian ligger. Den innehåller databas-/filbackup från före rensningen; alla ursprungliga nedladdade källfiler i `raw/` finns också kvar. Återställning ska göras till separat tom rot/databas enligt projektets underhållsguide, inte ovanpå de nya arbetsytorna.

## OCR, Dental och modellanalys (D-090–D-092)

Malung och SKR kan sökas i chatten efter OCR-omindexeringen; källkort märks OCR och öppnar originalsidan. Granska texten mot bilden, särskilt siffror och tabeller. Dental-byggnaden har separata buildingSMART-modeller för El, Ventilation och VS med egna revisioner. Dessa är källexporter av samma exempelprojekt; den korrupta samlingsfilen är inte reparerad.

Öppna **Granska underlag → Kollisioner och rör i IFC**, välj färdiga modeller och starta. Tryck **Uppdatera** för jobbresultat/förslag. Rapporten skiljer geometriska skärningar från osäkra ytträffar, visar täckning och rörmätningar. Källknappar öppnar exakta objekt; granska före Godkänn. Ett fynd är inte automatiskt ett byggfel. [Metod och begränsningar](../../docs/model-analysis.md), [faktisk appstatus](../reports/data-gaps-workspace.json).

## DigitalHub: uppdaterat sökindex, D-093

DigitalHubs arkitektur, ventilation, värme och vatten/avlopp har nu strukturerade IFC-index. Ladda om arbetsytan och välj önskade modeller i chattkontexten. ”Hur många objekt finns?” räknar alla indexerade produkter i valt urval, oberoende av antalet visade källor. Alla fyra modeller ger tillsammans 13 677 versionsbundna produkter; detta är inte deduplicerade fysiska byggnadsobjekt. Original, geometri och gamla källor är bevarade. [Verifiering](../../docs/verification.md#d-093--digitalhub-index).

## Alla aktiva underlag har aktuella index, D-095

Ladda om appen. Samtliga 29 modeller har strukturerade IFC-index och alla sex PDF-källor har text-/OCR-index. Modellantal beräknas över hela valt modellurval före källimit. 241 101 produkter finns totalt över modellversionerna; samma fysiska objekt kan förekomma i flera discipliner. PDF:ernas 20 sidor har sökbar text, varav 16 genom OCR. Egenskapsvarningar i sex modeller kan fortfarande begränsa filter och summor. Gamla källor öppnar sina tidigare generationer. [Körbevis](../../docs/verification.md#d-095--index-för-alla-aktiva-underlag).
