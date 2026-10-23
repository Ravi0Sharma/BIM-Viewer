# Fragments-prov, D-108

23 oktober 2026. Användaren bad att undersöka och faktiskt prova That Open/Fragments efter två LinkedIn-inlägg. Detta är ett separat lokalt teknikprov. Produktionsvisaren använder fortsatt xeokit enligt [D-102](large-models.md); ingen modellgeneration, databas, originalfil eller sparad ärendeplats migreras.

## Vad som finns att använda

Live npm-registret gav **@thatopen/fragments 3.6.0**. Försöket låser Fragments 3.6.0, Three.js 0.186.1 och web-ifc 0.0.78 i ett eget [paket](../bim-data/experiments/fragments/package.json). Sökmotorindexets 3.4.8 och GitHub mains 3.5.0 var inte aktuella distributionsversionen. Fragments har MIT-licens, web-ifc MPL-2.0. Inga paket läggs till produktionsappen.

[LinkedIn-inlägget](https://www.linkedin.com/feed/update/urn:li:activity:7518077521217744897/) anger 1 813 modeller, under minuten, 60 FPS och kommande leverans om en månad. Dessa är leverantörens demouppgifter. Distribuerad 3.6.0 tar en komplett ArrayBuffer/Uint8Array i `FragmentsModels.load`; ingen motsvarande URL-/HTTP Range-laddare hittades i det exporterade API:t. Tile-strömning från worker till renderare finns. Provet reproducerar därför inte den annonserade nätverksstreamingen eller tusentals modeller.

Primärkällor: [npm-version](https://registry.npmjs.org/@thatopen/fragments/latest), [format och motor](https://github.com/ThatOpen/engine_fragment), [IFC-import](https://github.com/ThatOpen/engine_fragment/blob/main/packages/fragments/src/Importers/IfcImporter/node-example.ts), [Fragments-licens](https://github.com/ThatOpen/engine_fragment/blob/main/LICENSE.md), [web-ifc-licens](https://raw.githubusercontent.com/ThatOpen/engine_web-ifc/main/LICENSE.md). För exakta granskade API:er gäller det låsta paketets `dist/index.d.ts`, inte en flytande main-gren.

## Försökskedja och identitet

Original-IFC → separat Node/web-ifc-konvertering → komprimerad `.frag` → lokal Three.js-visare + matchande lokal worker → oberoende jämförelse mot IfcOpenShell. Befintligt semantiskt index och gamla generationer används inte som Fragments-lagring. Originalhash, version och generationssnapshot följer kontrollrapporten; det innebär inte att Fragments är integrerat med appens generations-API.

Importen kör sekventiellt med `parseOnce=true`, streaming callback för IFC-läsning och `distanceThreshold=null` så avlägsna objekt inte tyst filtreras av 100 km-standardgränsen. Bibliotekets övriga metadata-/geometriinställningar redovisas i [konverteringsrapporten](../bim-data/reports/fragments-conversion.json). IFC-filen hash-läses före tidtagningen; filcache är alltså varm. Tiden omfattar import, geometri, standardegenskaper/relationer och komprimering, men inte efterföljande kontrolläsning.

Importören centrerar varje modell. Provvisaren stänger av laddningsordningsberoende `autoCoordinate` och återställer hela koordinatmatrisens invers för gemensamma världspunkter. Exakta instansmatriser används vid prov av bounds. Ytträffar väljer närmaste träff bland laddade modeller. IFC-värld jämförs i meter, Y-up `(x,y,z) → (x,z,-y)`.

| Modell | Original IFC MB | Fragments MB | Konvertering s | Node topp-RSS GiB |
| --- | ---: | ---: | ---: | ---: |
| DigitalHub arkitektur | 9,02 | 1,13 | 2,04 | 0,39 |
| DigitalHub VS | 25,18 | 4,44 | 4,20 | 0,62 |
| Sixty5 arkitektur | 342,66 | 46,43 | 43,81 | 1,35 |
| Sixty5 VS | 222,10 | 22,76 | 24,07 | 1,27 |
| Sixty5 ventilation | 114,89 | 10,13 | 13,34 | 0,94 |

MB är decimala. Fragments-filerna innehåller också importörens standardmetadata. Storleksförhållandet är inte en minnesfaktor och inte jämförbart med enbart appens geometri-JSON.

## Kvalitetsgrind

[Oberoende kontroll](../bim-data/experiments/fragments/verify_ifc.py) inventerar alla representerade IFC-produkters GUID och beräknar upp till åtta world-coords-mesh per modell med IfcOpenShell. Testgränsen för sampled bounds är 1 cm. Det är en jämförelse mellan konverterare, ingen fullständig geometrisk certifiering.

Fragments standardimport utelämnar öppningar: DigitalHub arkitektur ger 769 objekt mot den befintliga visarens 1 013; skillnaden är 244 IfcOpeningElement. DigitalHub VS ger 1 010 mot 1 034, med 24 öppningar. Sådana urvalsskillnader måste vara uttryckliga vid eventuell integration.

Sixty5 arkitektur ger 16 504 mesh-objekt mot 16 512 representerade produkter efter öppningsundantag. Ett grid och två väggposter saknar även oberoende IfcOpenShell-trianglar. Fem tunna väggar får trianglar i IfcOpenShell men inga i web-ifc. Det fokuserade provet lokaliserar skillnaden till öppningssubtraktion: när fem void-relationer tas bort i en separat in-memory-diagnos får web-ifc åter trianglar. Originalfilen ändras inte. Vilken motor som beskriver den avsedda fysiska geometrin korrekt är inte fastställt; automatisk återinjektion av väggkroppar vore därför fel slutsats.

Ett DigitalHub-sanitetsobjekt har 24,3 mm skillnad i en bounds-komponent mellan motorerna. Det överskrider provets 1 cm-gräns. Befintliga problemankare och mått kan därför inte generellt godkännas mot den nya importen enbart genom matchande GUID.

Slutlig [geometriverifiering](../bim-data/reports/fragments-geometry-verification.json): **39/40 bounds inom 1 cm**, GUID-avvikelser endast i arkitekturfallet ovan. Sixty5 VS har 22 703 och ventilation 12 034 exakt matchande geometri-GUID. Alla fem original och alla fem `.frag`-artefakter omhashades oberoende. Browserrapportens version/generation kommer från facitet, inte från en integrerad kontroll av produktions-API:t. **Geometrisk likvärdighet med befintlig pipeline är underkänd.** [Fokuserad boolean-diagnos](../bim-data/reports/fragments-import-diagnosis.json).

## Browserresultat

M4/16 GiB, installerad Chrome 155.0.8059.85, headless ANGLE/Metal. Separat Three.js-visare på 1512×982, pixel ratio 1, graphicsQuality 1, utan skuggor och med bibliotekets standardmaterial. Varm lokal filcache; annan värdlast förekom. Hela komprimerade Fragments-filen hämtas före workerladdning. Tid till färdig aktuell vy betyder `load` + `update(true)` + två animation frames. Objektinventeringen görs efter denna tidsgräns. Det är inte tid till alla trianglar residenta eller samma renderingsarbete som xeokit-appen.

| Browsersteg | Observerad tid |
| --- | ---: |
| DigitalHub arkitektur | 0,50–0,53 s |
| DigitalHub VS ensam | 1,09–1,12 s |
| Sixty5 arkitektur | 4,77–5,11 s |
| Sixty5 VS ensam | 3,33–3,45 s |
| Sixty5: lägg till VS från arkitektur | 3,24–3,64 s |
| Sixty5: lägg till ventilation efter arkitektur + VS | 5,87–9,02 s |

[Slutrapporten](../bim-data/reports/fragments-browser.json) har **108/108 steg och 12/12 workeravbrott**, sex varv per byggnad. Alla 12 femsekunders rotationer genomfördes. DigitalHub låg cirka 60 FPS; Sixty5 tre discipliner **39,2–41,3 FPS**. FPS avser requestAnimationFrame-kadens under just denna rotation och är ett mätvärde, ingen deklarerad FPS-gräns. Största heartbeatgap: **217,1 ms**. Avbrott tog 0,37–0,38 s för DigitalHub och 1,96–2,03 s för Sixty5, inklusive provets polling. Efter avbrott fanns bara tidigare arkitektur kvar; efter tömning fanns inga registrerade modeller eller GPU-geometrier. Inga pageerrors eller blockerade externa anrop. De tre kontrollerade käll-/låsfilerna var oförändrade under körningen.

**Minne:** högsta sekundvis samplade renderer-RSS **2 517 254 144 byte = 2,34 GiB**. Det omfattar renderer/workerprocessens minne men inte GPU-/driverminne. Main-thread heap i rapporten omfattar inte workers och får inte ensam användas som minnesbevis. Ingen minnesvinst mot D-102:s 2,21 GiB är belagd; arbetslast och renderingsgrad skiljer sig.

Efter återgång till arkitektur ökade renderer-RSS första→sjätte varvet med **110,15 MB DigitalHub** och **114,72 MB Sixty5**, inom den i förväg valda gränsen 128 MiB. DigitalHub ökade dock monotont; Sixty5 varierade kraftigt. Ett [tidigare trevarvsprov](../bim-data/reports/fragments-browser-initial.json) överskred gränsen med +171,38 MB. Slutprovet klarar de deklarerade gränserna, men belägger **ingen minnesplatå eller generell läckagefrihet**. Utökad retention under längre användning krävs före motorbyte.

[Sixty5-bild](../bim-data/reports/fragments-sixty5.png) och [DigitalHub-bild](../bim-data/reports/fragments-digital-hub.png) är visuellt granskade. Byggnader och samordnade discipliner renderas; detta är inget fullständigt visuellt detalj-för-detalj-godkännande. D-102:s flerdisciplinprov, kant-/CPU-geometri och hela appen har andra kostnader. Ingen exakt hastighetsfaktor mot det provet påstås.

## Vektorplan och alternativ geometriväg

`getSection` på hela DigitalHub-arkitekturen vid world Y=1,675 m gav **11 012 segment på 48,9 ms**. Alla aktiva positioner var ändliga och maximalt avstånd till det avsedda planet var cirka 0,000000013 m. [SVG](../bim-data/reports/fragments-section.svg) och [renderad kontrollbild](../bim-data/reports/fragments-section.png) visar exporterade linjer. Biblioteket returnerade även fylltrianglar, men denna SVG exporterar bara linjer. Det är ett geometriskt modellsnitt, inte en bekräftad våningsritning eller den kompletta ritningsmiljön från LinkedIn. Det distribuerade snittets fasta buffert gör också att mycket stora snitt kräver särskild kapacitetskontroll.

En andra, avgränsad väg provades: **befintlig IfcOpenShell-geometri → Fragments via publika edit-/mesh-API:er**, utan ny IFC-tolkning i web-ifc. [Bryggan](../bim-data/experiments/fragments/bridge.mjs) använder centrerade lokala positioner, separata världstransformer och råa trianglar. Sex verkliga objekt omfattar de fem väggarna och sanitetsobjektet. Den väljer att bevara den befintliga pipelinens resultat; det avgör inte vilken boolean-tolkning som är fysiskt korrekt.

[Återläsning från skriven artefakt](../bim-data/reports/fragments-bridge.json): **6/6 objekt, 3 484 trianglar och 10 452 triangelhörn godkända**, inklusive ordning och winding. Maximal hörnavvikelse **0,000741 mm**, under gränsen 0,01 mm. Artefakten är 36 023 byte. [Separat browserprov](../bim-data/reports/fragments-bridge-browser.json) visar samma sex GUID, bounds och triangelantal samt fungerande ytträff och tömning. [Kontrollbild](../bim-data/reports/fragments-bridge.png). Det bevisar en möjlig adapterväg, inte stor-modellprestanda för en färdig adapter.

**Bedömning:** Fragments är tekniskt användbart för en separat framtida visningsväg och vektorsnitt. Den provade standardimporten ska inte ersätta dagens pipeline direkt. Ett nästa avgränsat bygge bör återanvända befintlig geometri och metadata, bevara instanser där möjligt och köra samma stora modellprov igen. Full adapter, historiska ankare, snitt/gång/våningsfilter och längre minnesprov återstår.

## Återkörning

Kommandon körs från projektroten. Se [drift och prov](development.md#fragments-prov-d-108). Genererade stora filer och detaljerat IFC-facit ligger i ignorerade `.runtime/fragments`. Scripts skriver endast försöksartefakter. Lokala HTTP-anrop går till separat port 8024, inte vanliga appens API.

Ingen full migration av gångläge, snittverktyg, våningsurval, ärenden, chattkällor eller historiska generationer ingår. Fragments grundläggande `getSection` är heller inte hela ritningsmiljön i det andra LinkedIn-inlägget: måttsättning, symboler, blad, linjestilar och CAD-export kräver ytterligare arbete.
