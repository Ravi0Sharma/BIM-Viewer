# Todo: förstå och granska bygget

26 oktober 2026. Samlar [plansammanfattningen](IMPLEMENTATION_PLAN_SUMMARY.md), [3D-anteckningen](../GRANSKA_3D_LADDNING.md) och [funktionsanteckningarna](../FUNKTIONER_ATT_TANKA_PA.md), kontrollerade mot berörd kod. [D-135](decisions.md#samlad-granskningslista) dokumenterar uppdraget.

**Status:** första kodgranskning klar. Kodbelagt betyder läst implementation, inte att hela användarflödet har provats. Historiska mätningar märks separat. U04 är genomförd och borttagen enligt [D-137](decisions.md#ai-alltid-aktiv); U05 är rättad enligt [D-139](decisions.md#bevarade-delfrågor-och-enkla-verktygssvar). 18 undersökningar återstår med bevarade ID. Övriga produktändringar beslutas separat. P0 betyder undersök först, P1 nästa steg, P2 därefter; det är arbetsordning, inte felens allvarlighetsgrad.

## Bygget just nu

### U21 — Ta bort offlinekö senare

- [x] **Ersatt av nytt användarbeslut D-147, inte genomförd borttagning:** efter förklaring av kön bad användaren ”kör på implementera det”. Inventeringen fann ingen tidigare klientkö. Ny kö för registrering är nu implementerad; [omfattning och gränser](dalux-improvements.md#sändkö-d-147). D-144 bevaras som historik.

### Aktuella delar

- **Arbetsyta:** React/TypeScript → `workspace/App.tsx` → `WorkspaceTabHost` → PDF-, modell- eller jämförelsevy. Chatt och byggnadsöversikt delar appskal. `LazyViewport` skjuter upp visarkoden; geometriladdningen är ett separat flöde.
- **Backend:** FastAPI `workspace.app.main:app` → API-grupper → dokument, modeller, retrieval, chatt och analys. Databas och BlobStore bevarar original, revisioner, generationer och källor.
- **Bearbetning:** beständig DB-kö → worker → PDF-extraktion/IFC-konvertering eller analys → kontrollerad publicering. API och worker behöver samma databas och åtkomst till samma original/artefakter.
- **3D:** IFC → IfcOpenShell → mesh-JSON och semantiskt IFC-index → litet visningsmanifest → objektvis strömläsning → xeokit. XKT kan läsas av klienten men är inte den vanliga konverteringskedjan.
- **Chatt:** fryst fil-/generations-/objekturval → lexikal eller strukturerad sökning/verktyg → direkt beräkningssvar eller AI med separat källskydd. Fryst bild kan bifogas separat. Rapportanalys, ritning-till-modell och geometrikontroll har egna jobbflöden.

Ägare och detaljer: [repokarta](repo-audit.md), [arkitektur](architecture.md), [beroenden](dependencies.md), [chattinventering](chat-function-inventory.md). Planens äldre motorval, köval och B2/B4-status är inte dagens facit. IFC-semantik och lokal OCR finns redan; bredare hybrid/GraphRAG är fortsatt planering.

## P0 — fastställ beteende och mät grundproblemen

### U01 — Första 3D-laddningen och respons

**Aktuell avgränsning, D-138:** användaren prioriterar CPU-/SDK-prestanda; nätverks-/manifestoptimering ingår inte i genomförandet. Objektströmmens native-skanning är införd; [nya mätningar och verifiering](verification.md#d-138--cpu-skanning) skiljer den avgränsade laddvinsten från återstående full input-/appmätning. D-136:s bredare kandidater nedan bevaras som förundersökning.

- [påbörjat] **Nuläge, kodbelagt:** `ModelLoading` använder `LoadWork` med cirka 4 ms för vald modell och 2 ms i bakgrunden. `JSON.parse` per objekt, `createMesh`, `preFinalize` och `finalize` kan ändå blockera. `ModelViewport` väntar på hela önskade modellurvalet före publicering och behandlar källorna i en sekventiell loop.
  **Undersök:** separera manifestets server-/DB-tid, överföring, avkodning/parsing, geometri, SDK-bygge och publicering enligt protokollet nedan. Skilj första synliga modell, färdigt urval och input-to-paint.
  **Möjlig åtgärd:** välj en uppmätt flaskhals. Pröva billigare manifestläsning, komprimerad överföring eller SDK-batchstorlek före större worker-/format-/publiceringsändringar. Ingen av kandidaterna är ännu en bevisad snabbvinst.
  **Klart när:** reproducerbar baslinje för DigitalHub/Sixty5 och målmaskinen pekar ut flaskhals, vald minsta åtgärd och numeriskt förbättringsmål. Implementationsacceptans kräver därefter separat A/B-prov och bevarade modellkontrakt. [Kod](../bim-main/frontend/src/workspace/viewports/modelLoading.ts), [publicering](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx), [mätguide](development.md#stora-modellprov-d-102), [D-136](decisions.md#avgränsad-förundersökning-för-u01).

#### U01: säkra första försök

26 oktober 2026, förundersökning; inga nya prestandamätningar eller runtimeändringar. Googles generella råd har jämförts med koden och primärkällor.

**Redan gjort:** [IFC-konverteraren](../bim-main/backend/workspace/models/conversion.py) producerar mesh-JSON före browserladdning. Klienten använder xeokit, små visningsmanifest, objektvis strömläsning, uppdelat CPU-arbete och begränsad cache. Rå IFC parsas inte i webbläsaren. Modeller kan redan väljas per fil/disciplin. Strömläsning betyder här hela valda filen objektvis, inte kamerastyrd hämtning av bara synlig geometri.

| Kandidat | Belägg och när försöket är relevant | Omfattning/risk |
| --- | --- | --- |
| Billigare första manifestläsning | D-102 uppmätte cirka 15,56 s till första Sixty5-manifestets headers. [Generationsläsaren](../bim-main/backend/workspace/models/generations.py) projicerar fortfarande ett stort lagrat JSON-värde vid cachemiss. Mät DB-arbetet separat från nätverket. | Utred ett litet generationsbundet visningsmanifest som skapas vid konvertering och har fallback för äldre data. Mer än en cacheinställning: kräver kontroll av publicering, historiska generationer och lagring. |
| Komprimerad artefaktöverföring | Historiskt gzip-prov på Sixty5 VS: 672,85 → 217,15 MB, cirka 68 % färre bytes. [Artefaktrouten](../bim-main/backend/workspace/api/documents.py) returnerar vanlig FileResponse; appfabriken installerar ingen gzip-middleware. Kontrollera även faktiska HTTP-headers/proxy. | Bra kandidat om överföringen begränsar. Jämför förkomprimerad generationsbunden sidofil med dynamisk komprimering; mät server-CPU, första byte och avbrott. Bevara original/fallback, autentisering och korrekt Content-Encoding/Vary/cache-/Range-hantering. Ingen automatisk minskning av JSON-parsing eller geometri-/GPU-minne. |
| Ändrad SDK-batchstorlek | Nuvarande flush och maxGeometryBatchSize är 250 000 vertex. Mät createMesh/createEntity/preFinalize/finalize var för sig. | Litet avgränsat försök, men mindre batch kan öka lager/draw calls och total laddtid. En stor mesh delas inte av batchgränsen. Behåll 4/2 ms-budgeten som baslinje. |
| Worker för parsing/geometriberedning | Relevant om dessa CPU-steg orsakar långa blockeringar. | Medelstor ändring: överför typed arrays med begränsad kö, generationskontroll och avbrott. Nuvarande SDK-/GPU-arbete ligger kvar på huvudtråden; worker är inget löfte om kortare totaltid. |

Storlekar/tider ovan är [historiska D-102-resultat](large-models.md), inte nya resultat eller prognoser. [Starlettes gzip-dokumentation](https://starlette.dev/middleware/#gzipmiddleware) beskriver stöd och komprimeringsnivåer; installerad version och verkligt strömbeteende måste provas innan införande.

**Senare, separat beslut:** stegvis publicering kan ge tidigare bild men kräver uttrycklig skillnad mellan önskat, laddat och synligt urval i chattbild, gångläge, filter och felhantering. Obegränsad Promise.all kan öka samtidigt geometri-/GPU-minne. Binärformat/XKT, geometriinstanser och geometriförenkling ändrar konvertering/representation; bevara GUID, generation, koordinater och exakta ytträffar. Ta inte bort små detaljer utan kvalitetskrav för modellgranskningen.

Xeokits dokumentation beskriver [GLB-konvertering och uppdelade XKT-modeller](https://xeokit.github.io/xeokit-bim-viewer/); det belägger inte automatisk kamerastyrd streaming i vår app eller omedelbar laddning. [IfcOpenShells geometri-ID](https://docs.ifcopenshell.org/ifcopenshell-python/geometry_processing.html) ger en möjlig grund för instanser, men dagens exporter skriver ut varje instans i världskoordinater. Ett viewer-/WebGPU-byte är därför inget första litet försök.




#### U01: mätprotokoll och acceptans

1. **Frys underlaget:** käll-/bygghash, modellgenerationer, objekt-/triangelantal, browser, grafikbackend, viewport och målmaskin. Använd [isolerad skrivskyddad API](development.md#stora-modellprov-d-102). Befintligt D-122-prov täcker modellväxling; det saknar den fullständiga fas- och inputmätningen nedan.
2. **Separera cachefallen:** ny viewer med tom HTTP-cache + tom API-manifestcache; ny viewer med varm HTTP-/API-cache; återval i samma viewer med färdig modellcache. OS-/DB-cache är okontrollerad om den inte uttryckligen mäts/styrs. Kör lokalt nät och en dokumenterad begränsad nätprofil var för sig. Minst tre körningar per fall, median och min/max; alternera baslinje/kandidat vid A/B.
3. **Mät kedjan:** manifestets DB-/serverarbete och TTFB; artefaktens överförda/avkodade bytes och nätverkstidslinje; textavkodning/skanning/JSON.parse; typed-array-/RTC-beredning; createMesh/createEntity, varje preFinalize och slutlig finalize; filter/lookup/commit samt första faktiskt renderade modellbild och färdigt önskat urval. Summera CPU-arbetstid utan await-pauser. Nätverk, backpressure och CPU överlappar: hela strömläsarens väggtid är inte ren nätverkstid. SDK-anropstid bevisar inte avslutat GPU-arbete.
4. **Mät respons och minne:** återkommande samma klick/tangentinteraktion under laddning, event-till-nästa-paint via browsertrace/Event Timing där stödet räcker; separat orbit-/framegap. Redovisa saknade events/mätprecision. Heartbeat/rAF är stöddata, inte direkt inputlatens eller bevisad skärmpresentation. Sampla renderer-RSS och heap/backing inklusive laddtopp; uppge att GPU-minnet inte är fullständigt täckt. [Event Timing-arbetsutkast](https://w3c.github.io/event-timing/), [Resource Timing-arbetsutkast](https://w3c.github.io/resource-timing/).
5. **Täck fallen:** DigitalHub och Sixty5 arkitektur, VS-tillägg och arkitektur+ventilation+VS; första öppning samt återval. Lägg till ett kontrollerat enskilt stort objekt, uttryckligen syntetiskt om det överstiger verkligt material. Prova avbrott, snabbt ändrat urval, generationsbyte, fel och återhämtning.
6. **Välj en åtgärd efter baslinjen:** skriv numeriskt mål före A/B. Föreslagen försöksgrind, inte produkt-SLA: minst 20 % lägre median till färdigt urval **eller** minst 20 % lägre p95 input-to-paint med tillräckligt många jämförbara interaktioner; det andra måttet och toppminnet får försämras högst 10 %. Redovisa antal interaktioner, råvärden och spridning; utöka provet om variationen kan förklara vinsten. Oförändrade objekt/GUID/generationer, koordinater, ytträffar, filter, kamera/snitt och bildkontext är obligatoriska. Första bild redovisas separat och får inte döljas av bättre totaltid.

D-136 ovan var förundersökningen. D-138 har därefter genomfört CPU-delen med riktig loader-A/B och parseroptimering; se körbeviset vid U01:s början. U01:s bredare app-/inputacceptans är fortsatt öppen. Den historiska försöksplanen innebär inget separat godkännande av nätverks- eller formatändringar.

### U05 — Chattens routing och konkret dubbleringsfynd

- [påbörjat ] **Nuläge, kodbelagt:** stödda beräkningar/verktyg svarar före vanlig AI-gren. Okända antalfrågor kan stoppas som unsupported. I `workflow.generate` lägger grenen för openai + inga källor + inget valt ärende till `toolAnswer` två gånger genom två identiska `if`-block.
  **Undersök:** reproducera blandad verktygsfråga med kvarvarande delfråga och tom källista, exempelvis geometrikontroll utan valda modeller följd av en fråga. Följ även missade el-/antalfrågor genom infer_query → verktyg → retrieval → svar.
  **Möjlig åtgärd:** liten dubbleringsrättning med regression; därefter separat bedömning av D-118:s validerade AI-frågeplanerare. Dubbleringen är statiskt belagd men inte körreproducerad här.
  **Klart när:** varje frågedel får ett tydligt resultat, verktygssvar visas exakt en gång och ofullständigt stöd inte blir säkra antal. [Workflow](../bim-main/backend/workspace/chat/workflow.py), [verktyg](../bim-main/backend/workspace/chat/tools.py), [befintlig byggplan](../graphdatabase.md).

### U06 — Gemensamt facit för vidare utvärdering

- [x] **Genomfört, D-140:** sex syntetiska snabbprov bevarade; tolv versionslåsta IFC/PDF-fall och separat originalfacit tillagda för antal, egenskap, relation, bild, rapport och saknat underlag. Ny isolerad körning sparar kod, generationer, svar, källor, tid och usage; granskningsfiler och A/B-sammanställning håller måtten separata.
  **Körd baslinje:** 12/12 slutförda, åtta riktiga AI-anrop, två bildfall. Nio fall helt uppfyllda enligt dokumenterad Codex-granskning. Höjd/våningsrelation och förklaring av saknad personkapacitet återstår som produktbrister. Kostnad okänd; ASGI-tid är inte browserlatens.
  **Gräns:** A finns före nästa routing-/parser-/sökändring. Ingen B-vinst, oberoende mänsklig granskning eller generell kvalitet är godkänd. [Runner](../bim-main/backend/workspace/cli/evaluate_baseline.py), [facit och resultat](cross-document-test-plan.md#u06--körbar-gemensam-baslinje-d-140), [verifiering](verification.md#d-140--gemensam-utvärderingsbaslinje).

## P1 — undersök funktion och möjliga förbättringar

### U07 — Rapportanalysens uppdelning och fyndgränser

- [ ] **Nuläge, kodbelagt:** 40 segment per batch, 1 800 tecken per segment, 200 överlapp, tre samtidiga anrop. AI-gränsen 50 fynd gäller **per batch**, inte hela rapporten. Lokal fallback har högst 100 fynd totalt/fem per block. AI-delarna jämförs inte i ett gemensamt helrapportsteg; ett delfel stoppar slutpubliceringen.
  **Undersök:** samband över sid-/batchgränser, tabeller/bilder, dubbletter, missade fynd, faktisk tokenmängd och omkörningskostnad. Täckningskvittot gäller indexerad text, inte bevisat förstått originalinnehåll.
  **Möjlig åtgärd:** annan segmentering, sammanvägning eller återanvändning av färdiga delar med exakt generationsidentitet.
  **Klart när:** facit från U06 visar vilken parameterändring som ger nytta och hur luckor/fel visas. [Rapport](../bim-main/backend/workspace/analysis/report.py), [gränser/täckning](../bim-main/backend/workspace/analysis/coverage.py).

### U08 — Tidsgränser, avbrott och kökapacitet

- [ ] **Nuläge, kodbelagt:** PDF/IFC/geometrianalys körs i subprocess med `WORKSPACE_JOB_TIMEOUT_SECONDS`, standard 180 s och klampning 1–3 600 s. Analysprovidern har separat 90 s timeout; chatten 60 s. Kön har 120 s lease, 20 s heartbeat och högst tre claims. En worker behandlar ett jobb i taget; rapportjobb har intern parallellism.
  **Undersök:** skilj långa friska jobb från låsta processer, kötid från arbetstid och avbokad publicering från faktiskt stoppad CPU/API-körning. Mät olika filtyper och vad som händer vid worker-/DB-avbrott.
  **Möjlig åtgärd:** jobbtypsspecifika gränser, framstegsbaserad kontroll eller återupptagbara delar. Att ta bort alla tidsgränser är inte beslutat.
  **Klart när:** stora legitima jobb kan slutföras, låsta jobb kan stoppas och sena resultat inte publiceras. [Process](../bim-main/backend/workspace/cli/processing.py), [kö](../bim-main/backend/workspace/jobs/queue.py), [runner](../bim-main/backend/workspace/jobs/runner.py), [modelljobb](../bim-main/backend/workspace/analysis/model_jobs.py).

### U09 — Retrieval, embeddings och graf

- [x] **D-162, LlamaIndex i chatten:** AI-planering, fryst text-/objekt-/grafretrieval och fokus inom valda filer; sexkällstaket ersatt av budget med synligt bortfall. Tre riktiga syntetiska plannerprov och Dental 11/11 fönster godkända. [Kontrakt/gränser](../graphdatabase.md#llamaindex-för-chatt-d-162), [körbevis](verification.md#d-162--llamaindex-för-chatt). Embeddings och representativ U06-jämförelse återstår; hela U09 är inte avslutad.

- [x] **D-161, första relationsleverans:** explicit generationsbunden IFC-graf, typade flerstegsvägar, antal före källgräns och väggens fönster/dörrar i chatten. [Avgränsning och kvarvarande grafplan](../graphdatabase.md#ifc-relationsgraf-d-161), [körbevis](verification.md#d-161--ifc-relationsgraf). Hybrid, PDF-/ärendekopplingar och extern motorjämförelse återstår; hela U09 är inte avslutad.

- [ ] **Nuläge, kodbelagt:** vanlig sökning ordmatchar; strukturerade frågor räknar över fryst IFC-index. Indexet innehåller stödda egenskaper/enheter/relationer, men det är ingen generell GraphRAG-motor. Den aktuella sökvägen använder inte embeddings eller en separat grafdatabas.
  **Undersök:** vilka frågor missas på grund av ordval, saknade relationer, extraktion eller routing? Prova befintliga IFC-relationer före beslut om separat grafmotor. Inventera även bilageinnehåll och revisionsdiff som ännu saknar full sökväg.
  **Möjlig åtgärd:** hybridrankning, relationsverktyg eller generationsbundet vektor-/grafindex utifrån facit. CLI-organisationen i sig löser inte retrieval.
  **Klart när:** förbättring mot U06 är uppmätt och scope, gamla källor, omindexering samt borttagning är specificerade. [Sökning](../bim-main/backend/workspace/retrieval/search.py), [scope](../bim-main/backend/workspace/retrieval/scope.py), [IFC-index](../bim-main/backend/workspace/models/index.py), [D-118](../graphdatabase.md).

### U10 — Fler chattverktyg och deras datakontrakt

- [ ] **Nuläge, kodbelagt:** verktygsroutern har tre sorters anrop: IFC-fråga, våningsantal och modellanalys. Funktionerna `plan_tools`, `_levels`, `_geometry_job` och `search_with_tools` är fyra koddelar, inte fyra fristående användarverktyg. `analysis/schemas.py` beskriver analysfynd och ritningsförslag, inte hela RAG-kontraktet.
  **Undersök:** prioritera verkliga frågor, exempelvis systemtillhörighet, egenskapsjämförelse, relationsväg och läsning av ett färdigt analysjobb. Skilj läsning från att starta kostsamt arbete.
  **Möjlig åtgärd:** ett litet typat verktyg per belagt behov, med servervaliderat scope och tydlig svarstäckning.
  **Klart när:** varje valt verktyg har indata, källidentitet, felbeteende och acceptansfrågor. [Verktyg](../bim-main/backend/workspace/chat/tools.py), [analysscheman](../bim-main/backend/workspace/analysis/schemas.py), [API-scheman](../bim-main/backend/workspace/core/schemas.py).

### U11 — Modellvåning, valt objekt och bild i chatten

- [ ] **Nuläge:** valt objekt och fryst bild kan skickas. Modellvyns flervåningsval skickas inte automatiskt som chattfilter. Våningsidentitet är modellversion + generation + IFC-ID; samma namn är inte samma våning. Bilden är ett utsnitt, inte hela geometrin.
  **Undersök:** explicit användarval av objekt/våning/modell, blandade discipliner, tomt scope, generationsbyte och bild av annat urval. Skilj bildens synliga objekt från beräkningens objektmängd.
  **Möjlig åtgärd:** synligt, generationsbundet våningsfilter enligt D-127.
  **Klart när:** UI, sökning och svar visar samma avsiktliga urval utan tyst breddning. [Befintlig objektkoppling och våningsförslag](chat-function-inventory.md), [visuell kontext](visual-chat.md), [storeys](../bim-main/frontend/src/workspace/viewports/storeys.ts).

### U12 — PDF och möjligt LlamaParse-flöde

- [ ] **Nuläge, kodbelagt:** workspace använder PyMuPDF och lokal OCR endast när sidan saknar native text. Blandade text-/bildsidor kan därför ha innehåll som inte extraheras. LlamaParse ingår inte i denna importväg.
  **Undersök:** jämför extraktion av svenska rapporter, tabeller, skannade och blandade sidor mot U06. Utred aktuell leverantörsfunktion, datahantering och kostnad när integrationsprovet genomförs; dessa har inte kontrollerats här.
  **Möjlig åtgärd:** separat parseradapter som publicerar ny indexgeneration och bevarar exakt fysisk sida/källa. PDF-visning, kalibrering, mått, versionslagring och sidkoppling behöver fortfarande egna kontrakt.
  **Klart när:** bättre extraktion är belagd och sid-/koordinatkoppling, fel, omkörning och historiska källor fungerar. [Extraktion](../bim-main/backend/workspace/documents/pdf_extract.py), [OCR-gränser](ocr.md), [PDF-mått](../bim-main/backend/workspace/documents/geometry.py).

### U13 — Modellkonvertering och semantik utan geometri

- [ ] **Nuläge, kodbelagt:** konverteraren samlar geometri och skriver mesh-JSON; semantiken kan inkludera produkter utan mesh. En helt geometrilös ny IFC-import stoppas ändå av `_write`. `index_models` kan skapa semantik utan ny triangulering för redan färdiga modeller med verifierad artefakt.
  **Undersök:** kostnad för triangulering, normaler, properties, full JSON-serialisering och semantiskt index var för sig. Jämför representerade, renderade och sökbara objekt samt varningarnas synlighet. Kontrollera om index-CLI ska bli ett vanligt bakgrundsjobb.
  **Möjlig åtgärd:** separat semantisk importstatus, mindre artefakt eller annan konverteringsstrategi efter mätning. Fragments-provet är inte en redan genomförd motorflytt.
  **Klart när:** varje bortfall är förklarat och tid/minne kan tillskrivas rätt steg. [Konvertering](../bim-main/backend/workspace/models/conversion.py), [index-CLI](../bim-main/backend/workspace/cli/index_models.py), [Fragments-prov](fragments-experiment.md).

### U14 — Modellanalysens täckning och betydelse

- [ ] **Nuläge, kodbelagt:** separat analys av frysta IFC-original, med gränser bland annat för produkter, trianglar och fynd. Geometrisk skärning eller rörportars läge är observationer; de bevisar inte projekteringsfel eller korrekt flödesriktning.
  **Undersök:** verkliga kollisioner/icke-kollisioner, avsiktliga genomföringar, lutning och utelämnade objekt. Bedöm timeout och övriga täckningsgränser separat från viewerprestanda.
  **Möjlig åtgärd:** snävare objektpar-/systemurval, bättre täckningsrapport eller nya kontroller där facit finns.
  **Klart när:** användaren ser både fynd och vad som inte kontrollerats, även vid noll fynd. [Analysmotor](../bim-main/backend/workspace/models/analysis.py), [funktionsgränser](model-analysis.md).

### U15 — Ritning till modell

- [ ] **Nuläge, kodbelagt:** AI föreslår högst 150 väggsegment; skala och höjd ger en schematisk modell. D-137 har tagit bort lokal vektorspårning som ersättning; väggklassificeringen behöver fortfarande verifieras.
  **Undersök:** vilka ritningar/objekt som ska stödjas, segmentgräns, redigerbarhet, skala och vad användaren faktiskt godkänner. Samordna med D-137/U12 utan att likställa textparser och 3D-rekonstruktion.
  **Möjlig åtgärd:** tydligare avgränsning och kvalitetsgrind, eller en ny metod för ett definierat ritningsslag.
  **Klart när:** ett referensplan kan jämföras mot facit och korrigeras före publicering; dolda installationer förblir okända. [Ritningstolkning](../bim-main/backend/workspace/analysis/drawing.py), [schema](../bim-main/backend/workspace/analysis/schemas.py).

## P2 — drift och återstående produktflöden

### U18 — CLI och eventuell rensning

- [ ] **Nuläge:** `legacy_import` är en uttrycklig migreringsväg; `index_models` behövs för äldre semantiska index; maintenance sköter backup/restore. De är inte automatiskt död kod för att de saknar UI. [D-119](repo-audit.md) dokumenterar tidigare rensning och bevarad import.
  **Undersök:** faktisk driftanvändning, återstående äldre datakällor, körinstruktioner och vilka kommandon som ska bli jobb/UI. Skilj driftverktyg från datakit och utvecklingsprov.
  **Möjlig åtgärd:** förenklad operatörsväg eller avveckling med dokumenterad ersättning.
  **Klart när:** varje borttagningskandidat saknar kvarvarande behov och historiska original fortfarande kan återställas. [Legacyimport](../bim-main/backend/workspace/cli/legacy_import.py), [indexering](../bim-main/backend/workspace/cli/index_models.py), [maintenance](../bim-main/backend/workspace/cli/maintenance.py).

### U19 — Modellplan, PDF-våning och jämförelsevy

- [ ] **Nuläge enligt kodkarta/guider:** modellplanen avser en referensmodell/höjd; PDF-sidans registrerade våningskoppling är inte geometrisk PDF→IFC-inpassning. Jämförelsevyn överlagrar två PDF-revisioner och kan spara inpassning. Gångläge kräver bekräftad verklig stödyta.
  **Undersök:** användarflöden för hitta/öppna rätt plan, flera discipliner, återöppnad jämförelse, sparade problem, snitt och gång. Kontrollera att laddad, registrerad och geometriskt verifierad inte blandas ihop.
  **Möjlig åtgärd:** tydligare UI eller separat kalibrerad PDF→modell-koppling om det är ett produktbehov.
  **Klart när:** användarprov visar rätt revision, våning och återställd vy utan antagna samband. [Frontendguide](frontend.md), [modellplan](../bim-main/frontend/src/workspace/viewports/WalkMap.tsx), [jämförelse](../bim-main/frontend/src/workspace/viewports/CompareViewport.tsx), [sidkoppling](../bim-main/frontend/src/workspace/components/PlanPageEditor.tsx).

### U20 — Dokumentens nuläge och historik

- [ ] **Nuläge:** sammanfattningen ligger i `docs/`, trots den äldre rotlänken. Äldre avsnitt nämner saknad OCR, bildkontext eller semantik som senare beslut infört; flera är uttryckligen historiska men behöver läsas med datum.
  **Undersök:** kvarvarande motsägelser i aktuella introduktioner, filvägar och kravtabeller. Börja med plansammanfattningens uppgift om placering och D-134:s flyttstatus.
  **Möjlig åtgärd:** rätta aktuella sammanfattningar och markera historik utan att skriva om tidigare körresultat.
  **Klart när:** läsaren hittar en tydlig aktuell ägare för varje beteende och kan skilja plan, kod och körbevis. [Dokumentationsindex](README.md), [kravstatus](traceability.md), [verifiering](verification.md).

## Ordning och beroenden

1. U01–U06: mät laddning/precision, klargör AI-beteende och säkra facit. Dubbleringsfyndet U05 kan hanteras som separat liten rättning.
2. U07–U15: jämför alternativ mot facit. D-137 fastställer AI utan lokal analysersättning; U03 styr koordinatkrav; U06 ska finnas före parser-/sökbyte. U08 omfattar även körresurser för U07/U13/U14.
3. U16–U20: bind drift och användarflöden till de valda kontrakten. U17 kan påbörjas tidigare för att stödja mätningen.

För varje avslutad punkt: spara prov/facit, dokumentera slutsats och kvarvarande osäkerhet, länka beslut och först därefter markera rutan klar. Ingen tidsestimering gjord innan undersökningarnas omfattning fastställts.

## Kontroll gjord för denna lista

- Statisk läsning av plan, aktuella guider, huvudkedjor för modellladdning/konvertering, retrieval/chatt, analys, PDF och driftkonfiguration. U19 är främst dokument-/kodkartläggning; inget nytt manuellt UI-prov.
- Frontend: fyra befintliga testfiler (`loadWork`, `meshStream`, `meshGeometry`, `storeys`), **14 tester godkända**.
- Backend: `test_chat_tools`, `test_report_coverage`, `test_model_conversion`, `test_evaluate_chat`, **23 tester godkända** i isolerade fixturer. Sju SWIG-deprecationsvarningar samt en avslutsvarning. Ingen extern AI-/traceexport.
- Inte kört: full testsvit, typecheck/bygge, browser/E2E, ny stor-modellbenchmark, GPU-profilering, live-AI, LlamaParse, Langfuse-export, Railway/containerdrift eller produktionsdata-/konfigurationskontroll. Riktade testresultat godkänner inte de öppna punkterna ovan.
- Endast dokumentation ändrad. [Verifieringspost](verification.md#d-135--samlad-granskningslista) redovisar även dokumentkontrollerna.





väntar med:

### U02 — Cache, minne och modellväxling

- [ ] **Nuläge, kodbelagt:** högst en bortvald modell, 30 sekunder och 256 MiB räknad CPU-geometri. Aktiva modeller har inte denna gräns. Återval höjer samma jobbs prioritet; gamla generationer ska inte återanvändas. Gränsen täcker inte allt GPU-/browserminne.
  **Undersök:** långa av/på-serier, flera discipliner, snabb generations-/byggnadsväxling, avbrott, dold flik och grafikåterstart. Mät heap/backing, renderer-RSS och GPU där verktygen medger det; kontrollera även cacheövergång under fortsatt inläsning.
  **Möjlig åtgärd:** justera budget/livstid först efter mätning. Automatisk förladdning av alla discipliner är inte införd.
  **Klart när:** retention och frigöring kan förklaras per fas, utan fel aktivt urval, dolda träffar eller fel bildkontext. [Kontrakt](model-switching.md#aktuellt-beteende-d-122).

**Historisk baslinje U01–U02, 23–24 oktober:** D-122 rapporterar DigitalHub VS-fas 3,779 s och cachepåslag 74–94 ms; Sixty5 VS-fas 20,473 s och cachepåslag 151–180 ms. VS-fasen inkluderade avsiktlig bakgrundsväntan. Sixty5 ventilationstillägg tog 42,961 s. Största 50 ms-timergap var 156,6 ms. Detta är varken kallstartsmätning, FPS, direkt inputlatens eller totalt GPU-minne. [Exakt körning och gränser](verification.md#d-122--små-laddningspass-och-prioritet-vid-påslag). Ingen ny stor-modellmätning gjordes i denna granskning.

### U03 — Koordinater och geometrisk riktighet

- [ ] **Nuläge, kodbelagt:** konverteraren applicerar IFC-placering och meteromvandling, därefter `(x,y,z) → (x,z,-y)`. Ingen separat modellcentrering dras bort. Klienten använder 100-meters RTC-celler för rendering och behåller Float64-positioner för precisa träffar. IFC MapConversion/CRS projiceras inte automatiskt. PDF-rotation normaliseras i minnet; originalet skrivs inte om.
  **Undersök:** skilj IFC-placering, renderingsprecision och PDF-sidtransform. Jämför kända punkter, längder, samordnade discipliner, stora koordinater, snitt och sparade problem mot original. Inkludera meter/mm, rotation, CropBox och UserUnit samt en modell med MapConversion.
  **Möjlig åtgärd:** rätta ett belagt transformfel eller inför uttrycklig CRS-hantering. Tyngre laddning är ingen visad lösning på koordinatfrågan.
  **Klart när:** varje transform och dess tolerans är dokumenterad, med numeriskt facit och synlig kontroll. [Konverterare](../bim-main/backend/workspace/models/conversion.py), [renderingsgeometri](../bim-main/frontend/src/workspace/viewports/meshGeometry.ts), [PDF-extraktion](../bim-main/backend/workspace/documents/pdf_extract.py), [PDF-validering/mått](../bim-main/backend/workspace/documents/geometry.py).

### U16 — Railway, databas och beständiga filer

- [ ] **Nuläge, kodbelagt:** `railway.toml` väljer Dockerfile, `/status` och omstartspolicy. Den provisionerar inte själv databas, bloblager eller separat worker. BlobStore har lokal lagring och valfri S3-kompatibel implementation; S3-stödet finns redan.
  **Undersök:** önskad driftarkitektur, API/worker-åtkomst, beständighet vid omstart/redeploy, cache, backup/restore och externa workers hälsa. Läs aktuell Railway-dokumentation och faktisk projektkonfiguration i driftutredningen; tjänsten har inte inspekterats här.
  **Möjlig åtgärd:** konkret driftspecifikation och isolerat installationsprov före rensning av lagringskod.
  **Klart när:** original, gamla källor och pågående jobb överlever dokumenterade omstarts-/restoreprov. [Railway-konfiguration](../bim-main/railway.toml), [BlobStore](../bim-main/backend/workspace/core/blobstore.py), [utveckling](development.md).
