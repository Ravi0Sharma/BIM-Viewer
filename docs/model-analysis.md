# Kollisions- och röranalys, D-092

## Återkontroll mellan modellrevisioner, D-146

Godkända IFC-fynd följs nu som bestående ärenden. I problemkortet visas **Återkontroll** separat från Öppet/Pågår/Åtgärdat, med kontrollhistorik och knappen **Kontrollera aktuella revisioner**. Granska underlag och chattens geometrikontroll följer också tidigare accepterade fynd för berörda modeller. Samma fynd blir nya belägg, inte ett nytt förslag.

| Kontrollstatus | Beviskrav |
| --- | --- |
| Kvarstår | Samma fynd, oförändrade mått/mätpunkter/klassificering och samma kontrollkontrakt. |
| Åtgärdat | Exakt samma objektpar eller portkoppling har kontrollerats utan fynd, med samma kontrakt. Avser denna kontroll, inte fysisk besiktning. |
| Behöver ombedömas | Ändrade mått, klassificering, metod, motor, tolerans, koordinatkontrakt; okänd äldre identitet; eller ny aktuell modellgeneration som ännu inte kontrollerats. |
| Kunde inte kontrolleras | Paret saknas/är tvetydigt, geometri eller portrelation saknas, kontrollbelägg saknas, jobb felar/avbryts eller aktuellt underlag är otillgängligt. Väntande/pågående jobb visar samma status med uttrycklig väntorsak. |

Fyndidentitet bygger på dokument-ID + IFC-ID-par + metod; portkontroll även port-ID-par. Ny fil måste därför vara en revision av samma modell. Namn eller liknande geometri matchas inte automatiskt. Gamla portfynd utan port-ID går inte att entydigt matcha. Baslinjen förblir det ursprungligen godkända analysfyndet; ingen ny manuell ombasering ingår.

Motorn ger separata parkontrollbelägg för de frysta ärendemålen, även om den allmänna fyndlistan avkortas. Geometriparet måste faktiskt ingå i triangulering/kontroll. Borttagen portrelation är utebliven kontroll, inte åtgärdad koppling. Kända begränsningar hos triangulering/öppna skal och gemensamma engineering-koordinater gäller fortsatt. Täckning av andra objekt kan vara ofullständig samtidigt som just detta par har kontrollerats.

Frågan **Är problemet löst?**, med valt ärende, läser sparad återkontroll deterministiskt och jämför tidigare/senaste mått. Den startar ingen ny körning; knappen gör det. Svaret fryser kontrollhistoriken i meddelandet, så senare revisioner inte ändrar ett gammalt svar. Utan valt ärende efterfrågas ett val; manuella/PDF-ärenden får tydligt saknat kontrollunderlag.

[API och lagring](data-and-api.md#ärendets-återkontroller-d-146), [verifiering](verification.md#d-146--återkontroll-mellan-modellrevisioner).

Aktuell implementation: **Granska underlag → Kollisioner och rör i IFC**. Välj färdiga IFC-revisioner och tolerans i mm, starta och tryck Uppdatera när jobbet avslutats. Resultat visar antal, täckning, begränsningar och rörmätningar. Fynd blir granskningsförslag; de registreras som problem först vid Godkänn.

## Underlag och beräkning

[API](../bim-main/backend/workspace/api/jobs.py) fryser filversion och modellgeneration vid köläggning. [Jobbhanteraren](../bim-main/backend/workspace/analysis/model_jobs.py) hämtar hashkontrollerade IFC-original och samma generations GUID-urval. [Analysen](../bim-main/backend/workspace/models/analysis.py) kör i den befintliga tidsbegränsade barnprocessen. Resultat publiceras endast med giltig lease/claim-token och validerade objektkällor. Avbrutna eller felande jobb publicerar inga förslag.

IfcOpenShells triangle-BVH testar triangulerade kroppar med `clash_intersection_many`, standardtolerans 0,002 m och trianguleringens linjära avvikelse 0,001 m. Överlappande bounding boxes räknas inte som kollisionsbevis. Motorns protrusion/pierce redovisas som geometriska skärningar; collision är en separat osäker ytträff, särskilt för öppna skal. Toleransen kan inte garanteras för sådana ytor. [Motorns dokumentation](https://docs.ifcopenshell.org/ifcopenshell-python/geometry_tree.html).

Placering och enhetskonvertering följer IFC-motorn. Rapportpunkter är meter i visningssystemet `(x,z,-y)`. Modeller antas dela engineering-koordinater; CRS/MapConversion och disciplinpassning löses inte automatiskt. Fysiska IfcElement ingår; rumvolymer, öppningar och virtuella element undantas. Avsiktliga anslutningar, överlapp mellan skikt och exporter av samma byggnadsdel kan ge träffar som behöver avvisas.

Rör kräver `IfcPipeSegment`/`IfcPipeFitting` eller generisk IFC2X3-instans med en uttrycklig rörtyp. En rak Axis-polyline eller två placerade IFC-portar ger absolut geometrisk lutning. Portkorda är inte automatiskt verklig centrumlinjelängd. Flödesriktning, minsta föreskrivna fall, dimensionering och hydraulik förblir okända. Deklarerade portkopplingar vars ursprung ligger isär blir granskningsfynd; portar utan kopplingsmetadata räknas som täckningsuppgift, aldrig som bevis för fysisk frånkoppling.

## Källor, gränser och lagring

Varje fynd har båda objektens `documentId/versionId/indexGenerationId/objectId`. Källklick öppnar exakta generationer genom befintlig modellöppning. D-100 placerar fynd automatiskt vid `points[0]`, med första källans exakta filversion, generation och renderade objekt-ID. Punkten kommer från triangelanalysen eller portens modellerade ursprung; den är ingen manuellt verifierad ytträff. Portursprung kan ligga inne i röret. Saknad/ogiltig punkt, okänd analysmetod eller otillgängligt objekt ger ingen placering. En senare omkonvertering ändrar inte analysens källor.

Högst 20 modeller, 20 000 geometriska objekt och 2 000 000 trianglar analyseras per jobb; högst 100 fynd och 100 rörmätningar returneras. Räknare och separata avkortningsflaggor visar bortfall. Saknad geometri, dubblett-GUID eller objekt utanför visningsgenerationen gör täckningen ofullständig. `complete` avser denna geometriska täckning, inte fullständig IFC-semantik, korrekt samordning eller felfri byggnad.

Rapporten sparas i `Job.result.analysis`, förslagen i befintliga Entity-poster. Backupens databassnapshot bevarar dem och deras historiska modellgenerationer. Ingen ny databastabell, Python-dependency eller extern AI-tjänst tillkommer. Arbetsfiler under `analysis/<job>/<claim>` är tillfälliga; beständig rapport innehåller inte lokala originalvägar.

Chatten ser fortsatt inte den öppna 3D-vyn och startar inte denna analys automatiskt. Godkända förslag blir sökbara som sparade problem. Ett rapporterat geometriskt fynd är inte ett automatiskt verifierat projekteringsfel.

## Verifiering

[Geometritester](../bim-main/backend/tests/test_model_analysis.py) provar motorns positiva/negativa fall, enheter, placeringar, IFC-portar och begränsningar. [Jobbtester](../bim-main/backend/tests/test_model_analysis_jobs.py) provar fryst generation, godkännande, scope, parametrar, cancel och felaktiga källor. [Browserprov](../bim-main/frontend/tests/e2e/model-analysis.spec.ts) provar formulär, täckning och exakt källöppning med simulerat API. Faktiska körresultat och verkliga modeller redovisas i [protokollet](verification.md#d-090d-092--ocr-dental-och-modellanalys).

## Automatisk öppning och äldre fynd, D-100

Godkänn sparar platsen och öppnar problemkort, rätt modellgeneration, objektval och röd markör. Endast ankarets modell visas automatiskt; den andra objektkällan kan öppnas via Underlag. Manuell korrigering har företräde, även uttryckligt borttagen plats. Vanliga PDF-/textförslag får ingen gissad modellplats.

Äldre godkända IFC-fynd med tom sparad plats får ett separat `analysisLocation` i aktuellt problem-API från sitt accepterade ursprungsförslag. Läsningen skriver inte om problem eller revisionshistorik. UI använder sparad plats först, annars analysplatsen; redigering kan spara den som vanlig plats. En uttrycklig platsändring stänger av denna reserv. Äldre väntande förslag får beräknad plats i granskningssvaret och sparar den vid Godkänn. Historiska analysrapporter kan fortfarande innehålla den gamla texten om att välja plats manuellt.

Objektfokus utan sparad kamera använder minst 0,5 m omfång per axel, så små rördelar inte hamnar innanför kamerans närklipp. Markörens mätpunkt ändras inte.
