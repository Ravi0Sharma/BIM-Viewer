# Stora modeller, D-102

[D-122 inför nu små laddningspass och prioritet vid återval](model-switching.md#aktuellt-beteende-d-122), efter D-121:s utredning. Äldre 12 ms-yield och omedelbar borttagning vid bortval nedan är historik. D-102:s uppmätta värden ändras inte; [D-122:s nya prov](verification.md#d-122--små-laddningspass-och-prioritet-vid-påslag) har eget kontrakt och mätgränser.

23 oktober 2026. Användaren begärde stabil stora-modellvisning, mätning på måldatorn och komprimeringsutredning. Tre Sol-agenter arbetade med implementation, oberoende undersökning och läsande browserprov. Tidigare 2,7–3 GB och 240 sekunders timeout bevaras som historik i [D-076](real-buildings-verification.md).

## Referensbilden

Bilagans ”55 KB of code” avser kod som genererar ett förenklat hotellplan med upprepade rum. Inlägget anger att rördimensioner inte är beräknade och att modellen inte är kollisionskontrollerad. Bilden belägger inte komprimering av en verklig IFC-modell till 55 KB. Genereringskod, överföringsbytes och färdig scen i browserminnet är olika mått.

## Aktuell implementation

- **Samlad rendering:** xeokit 2.6.114 grupperar lager efter avrundat RTC-ursprung men använder lagrets första ursprung. Tidigare objektspecifika ursprung gav många lager och kunde ge felplacering inom samma avrundade grupp. Nu används identiska ursprung i ett 100 m-rutnät och 250 000 vertex per vanlig SDK-batch. Enskilda större mesh begränsas inte av detta batchvärde.
- **Exakt CPU-geometri:** originalens världspositioner behålls som Float64Array för ytträff/gång. Index blir Uint16Array när vertexantalet tillåter, annars Uint32Array. Normaler lämnas till SDK och tas bort från appens objektkarta. SDK:s läsbara geometri och kanter är kvar. Renderarens kvantisering ändrar inte sparade världspunkter eller den exakta triangelkontrollen.
- **Lätt visningsmanifest:** `GET /model-versions/{id}/manifest?view=viewer` utelämnar `semanticIndex`; mesh-json får tom `objects` eftersom strömmen redan innehåller objektmetadata. XKT behåller objektlistan. Urvalet sker i databasen innan stora JSON-värden avkodas i Python, även när artefaktvägen hämtas. Utan parametern returneras hela manifestet. Generation, bounds, våningar och artefaktens generations-URL bevaras. Original och sparade generationer ändras inte.
- **Underlagslista:** workspace-/versionslistor hämtar inte den stora manifestkolumnen när de bara behöver versionsmetadata.
- **Begränsad metadatacache:** API-processen återanvänder små visningsmanifest för oföränderliga färdiga mesh-generationer. Versions-/generationskoppling och ready-status kontrolleras före träff. Högst 64 poster, 8 MiB sammanlagd serialiserad JSON och 256 KiB per post; kopior skyddar mot anroparmutation. Ingen geometri eller sökindex cachas här. Äldre manifest utan fryst generationssnapshot och XKT-inventarier cachas inte. Omstart tömmer cachen; första läsningen av ett mycket stort index är fortsatt dyr.
- **Avbrott:** Avbryt laddning stoppar fetch/läsare och förstör ofärdiga scener; föregående färdiga vy behålls. Byte/unmount städar staging direkt. Efter publicering äger den färdiga scenen modellerna. Grafikavbrott fångas före SDK:s automatiska destroy så appen inte förstör samma scen igen. Input får tid mellan objekt efter cirka 12 ms arbete; enskild JSON.parse/meshskapande och slutlig finalize är fortsatt synkrona.
- **XKT:** tillfällig loader och loaded/error/abort-lyssnare städas. Map ersätter upprepad linjär metadatasökning.

Kedja: versionslista → generationsbundet visningsmanifest → objektström → RTC-batch/SDK och exakt CPU-geometri → atomiskt scenbyte. Inga nya paket, lagringsformat eller migreringar. [Visare](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx), [geometri](../bim-main/frontend/src/workspace/viewports/meshGeometry.ts), [manifest](../bim-main/backend/workspace/models/generations.py).

Aktiverat i ordinarie lokalapp på port 8000 efter kontroll att inga jobb eller chattsvar pågick. Samma dataprofil och miljö bevarades. Hälsa/databas/worker godkända; sju generationsbundna visningsmanifest kontrollerade och processcachen fylld. [Aktiveringsbevis](../bim-data/reports/viewer-activation.json). Ladda om redan öppna browsersidor för ny frontend.

## Komprimeringsutredning

Läsande gzip-prov, nivå 1, på sju befintliga Sixty5-artefakter. Inga original/driftartefakter ändrades. MB är decimala.

| Disciplin | Mesh-JSON MB | Gzip MB |
| --- | ---: | ---: |
| Arkitektur | 226,90 | 59,91 |
| Fasad | 7,50 | 1,69 |
| Konstruktion | 14,58 | 3,42 |
| Kök | 117,83 | 36,57 |
| El | 887,42 | 286,54 |
| Ventilation | 1 245,32 | 486,75 |
| VS | 672,85 | 217,15 |
| Totalt | 3 172,39 | 1 092,03 |

Gzip gav cirka 2,91 gånger färre överföringsbytes. Uppackad geometri och GPU-lager förblir stora. Gzip är mätt, **inte infört** i serverflödet genom D-102.

[Råvärden för storlek/geometri](../bim-data/reports/large-model-compression.json) och [objektmaxima/RTC-grupper](../bim-data/reports/large-model-geometry.json). Sixty5 arkitektur hade 7 736 avrundade ursprungsgrupper för 16 760 objekt; 8 945 objekt hade ett annat exakt ursprung än gruppens första, med upp till 1,205 m skillnad. Det är en kod-/databelagd placeringsrisk, inte en uppmätt förskjutning av varje renderat objekt. Största enskilda VS-mesh hade 28 045 vertex/54 270 trianglar; kantcache ensam förklarade därför inte gigabyteminnet.

Nästa möjliga steg: återanvänd IFC-geometri med instansmatriser och generationsbundet binärformat/XKT, eventuellt uppdelat. Konverteraren använder lokal IfcOpenShell-geometri men bakar sedan ut varje instans till världsvertex i JSON. [IfcOpenShells geometri-ID](https://docs.ifcopenshell.org/ifcopenshell-python/geometry_processing.html) kan användas för återanvändning; [world-coords-inställningen](https://docs.ifcopenshell.org/ifcopenshell/geometry_settings.html#use-world-coords) beskriver begränsningen. [Xeokit-konverteraren](https://github.com/xeokit/xeokit-convert) och [uppdelning](https://xeokit.io/blog/automatically-splitting-large-models-for-better-performance/) är framtida alternativ, inte infört format.

[D-108 provar nu Fragments separat](fragments-experiment.md): fem verkliga IFC-filer, 108 browsersteg, vektorsnitt och en sexobjektsbrygga från befintlig IfcOpenShell-geometri. Laddtiderna är lovande, men standardimporten avviker geometriskt och ingen minnesvinst är belagd. D-102:s produktionsvisare och stödprofil ersätts inte av experimentet.

DTX/geometriåteranvändning kan byta minnesvinst mot lägre FPS eller fler draw calls enligt [xeokits prestandagenomgång](https://xeokit.io/blog/xeokit-performance-and-memory-trade-offs/). Därför behålls VBO och befintliga artefakter. Nytt format kräver egna prov av GUID, generation, koordinater, ytträffar och sparade problem.

## Mätning och stödd omfattning

[Browserprovet](../bim-data/scripts/benchmark_viewer.mjs) använder separat Chrome, verkliga importer, läsande anrop, laddtid, 100 ms heartbeat, renderer-RSS och JS-heap efter GC. Renderer-RSS omfattar inte hela GPU-/driverminnet. Ändlig repetition är ett avgränsat stabilitetsprov, ingen generell läckagegaranti.

Måldatorn är Apple M4 med 16 GiB RAM, macOS-kärna 25.5.0 och Chrome 155.0.8059.85, headless med ANGLE/Metal. Appen körs under vanlig värdlast; andra processer kan påverka tider. Backendens API-processcache börjar tom i slutprovet, men operativsystemets/PostgreSQL:s cache töms inte. ”Första” betyder därför första API-cacheläsning, inte kall disk. JS-måttet skiljer `usedSize` från `backingStorageSize` och retention använder summan för att även fånga typade arrayer.

Valda provgränser, inte en tidigare produkt-SLA: högst 180 s per laddningssteg, högst 2 s gap i browserns 100 ms-timer, tre återgångspunkter med högst 64 MiB ökning i heap+backing och 128 MiB i renderer-RSS från första till tredje. Alla förväntade objektantal kontrolleras. Varje flerdisciplinvy provas också kort med orbit/zoom och rAF-mätning; detta är ingen långvarig FPS-mätning. JS-/CSS-hashar får inte ändras under körningen.

[Separat databasmätning](../bim-data/reports/large-model-db-projection.json): efter tidigare databasläsningar tog tom API-cache 13,965/3,389/1,134 s för arkitektur/VS/ventilation; cacheträff med nya SQL-sessioner tog 5,6/1,9/1,6 ms. Tidigare arkitekturprov gav 35,392 s. Dessa är inte kontrollerade OS-kallstarter. Visningsmanifesten är cirka 2,5–2,6 KB; arkitekturens bevarade indexkonfiguration var 654 890 619 JSON-byte.

**Slutresultat: 32/32 steg, 6/6 orbit-/zoomprov och sex avbrott/återhämtningar godkända.** Tre varv per byggnad; total provtid 395,35 s. [Full JSON-rapport](../bim-data/reports/viewer-stability.json), [DigitalHub-bild](../bim-data/reports/viewer-stability-digital-hub.png), [Sixty5-bild](../bim-data/reports/viewer-stability-sixty5.png). Båda bilderna är visuellt granskade; rätt modeller och objektantal syns. Inga pageerrors, viewer-HTTP-fel eller skrivförsök. JS-/CSS-hashar oförändrade genom hela provet.

| Modellurval | Renderade objekt | Mesh-JSON | Första laddning | Efterföljande laddningar |
| --- | ---: | ---: | ---: | ---: |
| DigitalHub, fyra discipliner | 5 152 | 192,82 MB | 7,00 s | 6,25 / 6,29 s |
| Sixty5 arkitektur | 16 760 | 226,90 MB | 22,92 s | 7,31 / 6,93 / 7,07 s |
| Sixty5 VS | 22 703 | 672,85 MB | 28,14 s | 24,60 / 25,30 s |
| Sixty5 arkitektur + ventilation + VS | 51 497 | 2 145,07 MB | 72,90 s | 71,18 / 71,31 s |

Flerdisciplinstiderna avser tillägg från den redan laddade arkitekturen, inte alla filer från en tom scen. Första arkitektursteget inkluderar tom API-processcache; tidigare OS-/databasläsningar består. Första Sixty5-manifestet tog cirka 15,56 s till headers medan dess följande artefaktkontroll tog cirka 0,22 s tack vare återanvänd metadata. Geometri-/kanter/SDK-arbetet dominerar fortsatt stora varma laddningar.

**Stödd, körverifierad desktopprofil på denna dator:** upp till det provade Sixty5-urvalet med tre discipliner, 51 497 objekt, 14 385 123 vertex och 26 023 065 trianglar från 2 145 065 752 mesh-JSON-byte. DigitalHubs fyra discipliner ingår också. Detta är en verifierad profil, inte en matematisk garanti att alla modeller under samma byte-/objektantal fungerar. Enstaka mesh, metadata, trianglar och GPU spelar roll. Ingen ny hård importgräns införs; större/samtidiga urval kräver nytt prov. Alla sju Sixty5-discipliner, verklig mobil och andra datorer är inte godkända.

**Minne och respons:** högsta sekundvis samplade renderer-RSS var 2 369 421 312 byte (**2,21 GiB**) under laddning. Korta högre toppar kan missas. Sista färdiga tre-disciplinvyn hade efter GC cirka **915 MB heap+backing** och **1,29 GB renderer-RSS**. Det är inte totalt browser-/GPU-minne och ska inte direkt kvoteras mot D-076:s äldre Chrome-observation.

| Återgång till arkitektur efter hela varvet | Varv 1 | Varv 2 | Varv 3 | Första → sista |
| --- | ---: | ---: | ---: | ---: |
| DigitalHub heap+backing | 35,85 MB | 36,22 MB | 36,43 MB | +0,58 MB |
| Sixty5 heap+backing | 198,34 MB | 199,21 MB | 199,31 MB | +0,97 MB |
| DigitalHub renderer-RSS | 731,23 MB | 768,70 MB | 784,27 MB | +53,04 MB |
| Sixty5 renderer-RSS | 1 222,90 MB | 881,97 MB | 1 152,78 MB | −70,12 MB |

Alla värden ligger inom förutbestämda tillväxtgränser; provet visar ingen växande modellstor minnesrest över dessa tre varv. Största 100 ms-timergap var **276,3 ms**. Sixty5 avbryt/återgång tog **1,40–1,45 s**, inklusive provets avsiktliga väntan. Kort orbit/zoom fungerade; första stora scenens längsta av tio rAF-intervall var 164 ms. Ingen uthållig hög-FPS-garanti påstås.

Två automatiska chatt-historik-GET gav 500 eftersom testprofilens PostgreSQL är skrivskyddad och D-105 försöker återhämta meddelanden även vid GET. Detta finns i rårapporten; modellen hade inga motsvarande HTTP-fel. Inget live-AI- eller chattgodkännande följer av viewerprovet. [Övriga tester och avgränsningar](verification.md#d-102--stora-modeller-och-avbrytbar-laddning).
