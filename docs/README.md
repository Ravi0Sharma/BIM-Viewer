# Projektdokumentation

[Snabbväg för objektfrågor och anteckningar, D-164](backend.md#snabbväg-för-objektfrågor-och-anteckningar-d-164): delad svensk/engelsk ordlista, antal och listor per namngiven våning utan AI, våningsfördelning, anteckningar med kopplat objekt som alltid kommer med vid anteckningsfrågor. Jämförelse med BIM-Assistant i [beslutet](decisions.md#snabbväg-för-objektfrågor-och-anteckningar-d-164). [Körbevis och gränser](verification.md#d-164--snabbväg-för-objektfrågor-och-anteckningar).

[LlamaIndex för chatt, D-162](../graphdatabase.md#llamaindex-för-chatt-d-162): AI-planering, fryst text-/objekt-/grafretrieval och objektfokus inom valda underlag. Sexkällstaket ersatt av synlig källbudget; ingen generell fullständighetsgaranti. [Körbevis](verification.md#d-162--llamaindex-för-chatt).

[Implementerad IFC-relationsgraf, D-161](../graphdatabase.md#ifc-relationsgraf-d-161): källbundna kanter, generationslåsta flerstegsfrågor och väggens fönster/dörrar i chatten. Befintliga modeller behöver ny indexgeneration. [Kontroller](verification.md#d-161--ifc-relationsgraf).

[BIM-grafresearch, D-160](../graphdatabase.md#kombinerad-bim-graf-research-d-160): Sol 6.1/Terra 6.1, 33 primärkällor, egen avvägning och ny inventering av Dental ARC/HVAC. Kombinerad inriktning vald; mappnings- och teknikval återstår med användaren. PDF-spåret är parkerat.

[Samlad grafplan](../graphdatabase.md): nuläge, luckor, byggnadsgraf, grafdatabas, LlamaParse för dokument, byggordning, beslut och verifiering. En fil äger planen.

[Gemensam utforskning, D-157](../graphdatabase.md#gemensam-utforskning-d-157): originalidéer och öppna produktval styr nästa diskussion. Implementation i grafplanen är förslag; användaren deltar i valen.

[Chatt utan screenshot, D-153](visual-chat.md#chatt-utan-screenshot-d-153): automatisk modell-/PDF-bild, förhandsbild och bildrad är borttagna. Objekt-/filurval och serverberäkningar består. Guiden skiljer befintligt stöd från fortsatt arbete för verifierat fönsterantal per vägg. [Körstatus](verification.md#d-153--chatt-utan-screenshot). Äldre D-114-beskrivningar av automatisk bild nedan är historik.

[RAG vid obesvarad modellfråga, D-152](backend.md#rag-vid-obesvarad-modellfråga-d-152): okända antalfrågor går vidare till PDF/IFC-sökning och AI med eventuell bild. Standardsvaret med enklare frågeexempel är borttaget. [Körstatus och gränser](verification.md#d-152--rag-vid-obesvarad-modellfråga).

[Sändkö, sparade modellgenerationer och formatprov, D-147–D-149](dalux-improvements.md): bakgrundskö för nya problem (dold i UI, [D-163](decisions.md#dold-sändkö-d-163)), exakt generationskarta och retry med bevarad vy. DigitalHub/Sixty5 har mätts separat; ingen produktionsvinst påstås. [Körstatus](verification.md#d-147-d-149--dalux-inspiration).

[Följ ärenden mellan modellrevisioner, D-146](model-analysis.md#återkontroll-mellan-modellrevisioner-d-146): fyra kontrollstatusar, bestående ärende, frysta belägg per körning och frågan ”Är problemet löst?”. Åtgärdat kräver uttryckligt parkontrollbevis. [API/lagring](data-and-api.md#ärendets-återkontroller-d-146), [körda prov](verification.md#d-146--återkontroll-mellan-modellrevisioner).

[Granskningsanteckningar för D-143–D-145](../anteckingar.md#granskningsanteckningar-gemensamt-objekturval): användarbeslut, exakt levererat beteende, filkarta, lagring, testomfattning, fel/rättningar, begränsningar och manuell checklista. Befintlig notering om svenska ordlistan är bevarad.

[Gemensamt objekturval, D-145](frontend.md#gemensamt-objekturval-d-145): från chatt till synliga filter, tabell, generationssäker 3D-markering och sparad granskning. [API/lagring](data-and-api.md#objektgranskningar-d-145), [körbevis](verification.md#d-145--gemensamt-objekturval). Registrering på bygget kvarstår; [U21](TODO_GRANSKNING.md#u21--ta-bort-offlinekö-senare) är senare ersatt av användarens köbeslut D-147.

[Langfuse inkopplat, U17/D-142](langfuse.md): API → worker → rapportdel/provider i samma spår, sparade spår-ID:n och kontroll av faktisk mottagning. [Körbevis](verification.md#d-142--langfuse-u17) för riktig AI-chatt och rapportanalys på syntetiskt underlag.

[Gemensamt facit och körd baslinje, U06/D-140](cross-document-test-plan.md#u06--körbar-gemensam-baslinje-d-140): tolv låsta IFC/PDF-fall, separat facit, åtta riktiga AI-anrop och två bildfall. Nio fullt uppfyllda fall; tre synliga luckor. Återkörning och A/B-stöd finns; ingen B-vinst eller generell kvalitetsgaranti. [Kontroller](verification.md#d-140--gemensam-utvärderingsbaslinje).

[Snabbare CPU-laddning, D-138](model-switching.md#cpu-skanning-d-138): begränsad native-skanning i mesh-JSON-parsern. Nätfri VS-laddning gav 37 % lägre mediantid för Sixty5 och 43 % för DigitalHub i tre A/B-varv; samma objektdata/geometri. [Exakt metod, regression och gränser](verification.md#d-138--cpu-skanning), [återkörning](development.md#cpu-prov-d-138). Det är inte hela appens kallstart eller en generell FPS-garanti.

[Chattrouting, U05/D-139](backend.md#chattrouting-d-139): körreproducerad dubblering rättad; okända antalfrågor slukar inte längre efterföljande text-/bildfråga. [Körbevis](verification.md#d-139--chattrouting) och [separat bedömning av D-118](../graphdatabase.md#separat-bedömning-efter-u05-d-139).

[AI alltid aktiv, D-137](development.md#ai-alltid-aktiv-d-137): lägesflaggan och lokala analysersättningar är borttagna. U04 borttagen ur todo-listan; nya chatt-/analysfall använder OpenAI med tydliga konfigurations-/leverantörsfel. [Verifiering](verification.md#d-137--ai-alltid-aktiv).

[Första 3D-laddningen, U01/D-136](TODO_GRANSKNING.md#u01--första-3d-laddningen-och-respons): bedömning av Google-råden mot koden, små försökskandidater och separat manifest-/transport-/CPU-/inputmätning. Förundersökning; ingen ny uppmätt laddvinst. [Kontroller](verification.md#d-136--förundersökning-av-u01).

[Samlad todo för granskning, D-135](TODO_GRANSKNING.md): 20 prioriterade undersökningar från plansammanfattningen, 3D-laddningen och funktionsanteckningarna. Skiljer kodbelagt nuläge, historiska mätningar, möjliga åtgärder och klart-kriterier. [Riktade kontroller och gränser](verification.md#d-135--samlad-granskningslista).

[Sammanfattning av implementationsplanen](IMPLEMENTATION_PLAN_SUMMARY.md): separat läsöversikt, skriven av en subagent. Sammanfattar hela planens innehåll och skiljer planering från dess statusnoteringar; aktuell krav- och verifieringsstatus ägs fortsatt av guiderna här. [D-134](decisions.md#separat-sammanfattning-av-implementationsplanen).

[Tydligt workerval, D-133](development.md#workerval-d-133): `1` startar inbyggd worker, `0` stänger av den och andra värden stoppar API-start före databasåtkomst. Saknat värde ger fortsatt `0`. [Verifiering](verification.md#d-133--tydligt-workerval).

[Även rotmoduler i mappar, D-132](backend.md#mappar-för-rotmoduler-d-132): `core/` för gemensam kod, `app/` för appstart och `cli/` för drift/processkommandon. Bara `__init__.py` kvar i roten. Manuella Pythonmodulvägar ändras; repoets startskript, Docker och Compose är uppdaterade. [Verifiering](verification.md#d-132--mappar-för-rotmoduler).

[Hela backendens ansvar, D-131](backend.md#ansvarsfördelning-d-131): dokument, modeller, problem, retrieval, chatt, analys och jobb har egna paket. Samlingsfilerna är uppdelade; D-132 ovan ersätter därefter de gamla manuella startvägarna. [Verifiering och oberoende review](verification.md#d-131--hela-backendens-organisation).

[Projektinnehållspanelens namn, D-124](frontend.md#projektinnehållspanelens-namn-d-124): den synliga panelrubriken är “Project content”; panelbeteendet och interna komponentnamnet är oförändrade. [Verifiering](verification.md#d-124--projektinnehållspanelens-namn) redovisar typkontroll, enhetstester, bygge och E2E-gräns.

[Mittflikens vyvärd, D-125](frontend.md#mittflikens-vyvärd-d-125): `WorkspaceTabHost` väljer modell-, dokument- eller jämförelsevy för aktiv arbetsfliks mittpanel. PDF-sidmetadata hämtas bara för dokument- och jämförelseflikar.

[Funktioner att tänka över](../FUNKTIONER_ATT_TANKA_PA.md): kort lista i repo-roten. [Chattens funktioner i dag](chat-function-inventory.md) visar kodvägar, separata analyser och vad lazy loading laddar.

[Granska 3D-laddningen](../GRANSKA_3D_LADDNING.md): kort rotöversikt över laddningsfiler, D-127:s möjliga våningsfilter i chatten och D-128:s befintliga objektkontext från 3D-vyn. [D-122](model-switching.md#aktuellt-beteende-d-122) äger laddningsdetaljerna.

[Mjukare modellväxling, D-122](model-switching.md#aktuellt-beteende-d-122): små laddningspass, fortsatt bakgrundsjobb med högre prioritet vid påslag och begränsad cache. D-121:s förundersökning bevaras som historik; [faktiska prov](verification.md#d-122--små-laddningspass-och-prioritet-vid-påslag) skiljer syntetiska kontroller från riktiga stora modeller.

[Workspace-mappar, D-120](frontend.md#mappstruktur-d-120): komponenter, enhetstester, CSS och hjälpkod har egna undermappar. Appskal/API/typer och visarnas funktionsgrupp behåller sina platser; [körkontroller](verification.md#d-120--workspace-mappar).

[Aktuell repokarta och raderingsjournal, D-119](repo-audit.md): en appstart via `workspace`, bevarad legacyimport, fristående datakit och status för äldre appkod. [Backendens filinventering](backend-audit.md) och [frontendens filinventering](frontend-audit.md) visar detaljer. Läs dessa före äldre arkitektur- och planbeskrivningar.

[BIM-frågor och GraphRAG, D-118](../graphdatabase.md): reproducerat stopp för elmodellens antalfråga, verifierat IFC-facit och konkret byggplan för frågeplanering, relationssökning och dokumentkopplingar. Förundersökning; ingen ny appfunktion.

[Langfuse, D-115](langfuse.md): installerad backendintegration, aktivering, token/kostnad och granskade kvalitetspoäng. Export kräver projektnycklar; [körbevis](verification.md#d-115--langfuse).

D-114 tillför frysta modell-/PDF-bilder i chatten; se [aktuellt bildkontrakt](visual-chat.md). Äldre beskrivningar av text-only-chatten nedan gäller flödet utan bifogad bild.

[Sammanhörande testkällor, D-112](correlated-test-sources.md): IFC, planritningar och övriga handlingar från samma byggnad. [Testplanen](cross-document-test-plan.md) skiljer textsamband och geometrisk matchning. [Mercellanalysen](mercell-value.md) beskriver värdet av nordiska upphandlingshandlingar samt åtkomst och återanvändning. Research och planering; inga nya appresultat godkänns genom dokumentationen.

[Visuell BIM-chatt, D-114](visual-chat.md): fryst 3D-/PDF-bild, renare svar, avgränsad verktygsrouting och utvecklarspårning. [Ursprunglig byggplan D-111](visual-chat-plan.md) skiljer fortsatt arbete från genomförd funktion.

[Fragments-prov, D-108](fragments-experiment.md): separat verklig IFC-konvertering, browserprov och geometrikontroll efter LinkedIn-demonstrationen. Produktionsvisaren och dess datakontrakt är oförändrade.

[Stora modeller, D-102](large-models.md): samlad rendering, mindre visningsmanifest, avbrytbar laddning, komprimeringsutredning och målmaskinens mätprotokoll. Historiska 2,7–3 GB-observationer skiljs från nya kontrollerade prov.

D-105 säkrar [restore och vanlig start](development.md#återställning-och-chattomstart-d-105) samt [återförsök efter chattavbrott](data-and-api.md#avbruten-chatt-och-återförsök-d-105). [Verifieringen](verification.md#d-105--återställning-och-chattomstart) skiljer isolerade process-/browserprov från produktionsdrift.

Guiderna beskriver kod, krav och plan med angiven omfattning. Den ursprungliga kartläggningen avsåg främst den äldre dokumentappen; flera guider har därefter uppdaterats mot `backend/workspace`. Den avgränsade [BIM-RAG-analysen](bim-rag-analysis.md) kopplar källbelagda påståenden till sökning, IFC-import, AI-förslag och krav. Läs status och kodväg innan du bygger vidare; plan eller kodnärvaro är inte ett verifierat krav.

| Behöver förstå | Läs |
| --- | --- |
| Systemets delar, flöden och målarkitektur | [Arkitektur](architecture.md) |
| Komponenter, state, citationer, PDF och stil | [Frontend](frontend.md) |
| Våningsväljare, Dalux-jämförelse och föreslagen UX-byggordning | [Viewerbedömning](viewer-usability-review.md) |
| Byggnadsöversikt: första implementation och fortsatt plan | [Byggnadsöversikt](building-overview-plan.md) |
| Gångläge, trappor, touch och modellplan | [Aktuellt beteende](frontend.md#gångläge-d-080), [trappstöd](frontend.md#trappor-och-golvföljning-d-094), [ursprunglig plan](walk-mode-plan.md) |
| Våningsurval, modellplan, objektgranskning och helskärm | [Aktuell implementation D-101](frontend.md#modellnavigation-och-våningsurval-d-101), [historisk Dalux-/viewerbedömning](viewer-usability-review.md) |
| Extraktion, indexering, sökning, AI och lagring | [Backend](backend.md) |
| Datamodell, relationer, HTTP och SSE | [Data och API](data-and-api.md) |
| Stack, paket och beroenden mellan funktioner | [Beroenden](dependencies.md) |
| Lokal start, miljövariabler, drift och verifiering | [Utveckling](development.md) |
| Fallgropar och konsekvenser vid ändringar | [Gotchas](gotchas.md) |
| Beslut, konsekvenser, preliminära val och öppna frågor | [Beslutslogg](decisions.md) |
| Krav → aktuell kod → status → verifiering | [Kravspårning](traceability.md) |
| Artikelns påståenden → källor → BIM-RAG → krav och implementation | [BIM-RAG-analys](bim-rag-analysis.md) |
| Nästa sökbatch: BIM-objekt, anteckningar, historik och PDF/filer | [Granskad byggplan B0–B5](bim-rag-analysis.md#byggplan-för-objekt-anteckningar-och-utveckling) |

## Källor och status

Koden visar nuvarande beteende. [req.md](../req.md) beskriver önskat resultat. [IMPLEMENTATION_PLAN.md](../IMPLEMENTATION_PLAN.md) beskriver genomförande och rekommenderade val. Planeringsinriktning betyder inte färdig implementation eller verifierad drift. [DESIGN.md](../DESIGN.md) gäller en äldre landningssidereferens; faktisk CSS finns i [styles.css](../bim-main/frontend/src/styles.css).

Beslutsloggen återskapar endast beslut och inriktningar som går att belägga i dessa källor. Historiska samtal, okända motiv och tidigare överskrivna revisioner går inte att återskapa från den här mappen. Märk sådant som okänt.

## Håll dokumentationen aktuell

1. Läs berörd kod, docs och krav före ändringen.
2. Logga varje nytt beslut med stabilt ID, datum, status, motiv, konsekvens och källor enligt [beslutsloggen](decisions.md). Länka ersatta beslut; radera inte deras historik.
3. Uppdatera rätt fackguide när beteende, kontrakt, stack, relationer eller gotchas ändras. Länka till den guide som äger detaljen i stället för att kopiera text.
4. Koppla berörda krav till faktisk kod och verifiering i [kravspårningen](traceability.md). Ett föreslaget test är inte ett godkänt test.
5. Kontrollera lokala länkar och beskrivningarnas överensstämmelse med koden. Redovisa genomförd verifiering och kvarvarande osäkerhet.

Dokumentera sådant som påverkar förståelse eller framtida ändringar: beständighet, identiteter, koordinater, sena svar, felvägar, externa tjänster, drift och dolda beroenden. Vanliga lokala implementationsteg behöver ingen egen beslutsrad om de inte innebär ett nytt beslut.

## Agentinstruktioner och skills

[AGENTS.md](../AGENTS.md) håller de gemensamma reglerna korta och är skriven på engelska, liksom de lokala skillsen. Svarsspråket följer caveman-skillen och användarens språkval. Repoägda skills finns i [skills folder](<../skills folder/>). Caveman aktiveras vid varje svar, Karpathy vid planering/design/granskning eller oklara krav, ponytail vid kodändringar och RTK före shellkommandon. Läs respektive `SKILL.md` när triggern gäller; en mapp i repot är inte en installerad RTK-binär eller en automatisk hook.

Triggerindelningen följer mönstret som granskades i `Projects/TC/AGENTS.md`. TC är referens, inte ett runtimeberoende. Instruktionsfilens placering följer [OpenAI Docs om AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md). Öppna arbetsytan från projektroten `bim/`; flyttas appen till ett fristående repo måste instruktioner och relevanta docs följa med.

## Kontroll av den ursprungliga dokumentationsleveransen

Den 22 oktober 2026 kontrollerades lokala länkar, rubrikankare, källradreferenser, alla 12 uttryckliga API-routes, de sju direkta frontendberoendenas deklarerade/låsta versioner samt unika besluts- och krav-ID. Kravmatrisen täcker samtliga 27 punkter i req.md; beslutsloggen har nu 37 poster efter språkbeslutet D-037. Källkod och konfiguration jämfördes med en hashbaslinje för 36 filer och var oförändrade. Arbetsmappen saknar `.git`, så någon Git-diff användes inte som bevis.

Detta var en dokumentationsleverans med tre granskande subagenter. Inga apptester, AI-anrop, importjobb eller driftsättningar kördes. Testkatalogen i kravspårningen beskriver framtida verifiering, inte godkända körresultat.

## Implementationsverifiering

Se [körda tester och återstående prov](verification.md). D-040–D-047 beskriver de genomförda teknikvalen och avvikelserna från tidigare planering. De tidigare dokumentationskontrollerna ovan är historik, inte aktuell funktionsstatus.

## Verkliga utvecklingsdata

[Datakitet](../bim-data/README.md), D-053, innehåller 54 hämtade originalfiler om 1 085 792 227 byte, fyra huvudprojekt och separata svenska underlag enligt [AGENT_BIM_DATA.md](../AGENT_BIM_DATA.md). Källguiderna beskriver innehåll, motiv, lokala filer, test och begränsning. 27 av 28 IFC parsas; Dental Clinic MEP har ett sparat parserfel. [A/B-protokollet](../bim-data/docs/ab-test.md) för nuvarande chatt mot förbättrad BIM-sökning är förberett, inte kört. Dataimport i appen och variant B har inte implementerats av dataleveransen.

## Rensad app med riktiga underlag

D-060 tar bort automatisk demoseedning och rensar 50 verifierade demo-/testbyggnader med provad återställningskopia. 32 användbara IFC-/PDF-original är färdigbearbetade i 19 källseparerade arbetsytor; original- och artefakthashar godkända. [Börja i webbläsaren](../bim-data/docs/browser-guide.md); [importrapporten](../bim-data/reports/workspace-import.md) skiljer uppladdat från färdigkonverterat. Arkitektur visas först för att undvika samtidig laddning av stora discipliner. D-059 tillför lexikal sökning i PDF-text och konverterad modellmetadata; full BIM-sökning och A/B återstår.

## Objekt- och anteckningssökning, B0–B1

D-066–D-068 implementerar schema 2, bevarade anteckningsrevisioner/bilagor, modellgenerationer samt gemensam lexikal sökning i PDF/modellmetadata/anteckningar. Objektval kan användas som synligt sökurval. Gamla källor öppnar sparat underlag även efter ändring/radering; okänd äldre generation märks. [Körbevis](verification.md#d-066d-068--b0b1-22-oktober-2026), [uppgradering](development.md#uppgradering-till-schema-2) och [kvarvarande B2–B5](bim-rag-analysis.md#byggpaket-och-agentansvar). Full IFC-semantik, revisionsdiff, OCR/bilageindex och hybrid återstår.

## Rapporterade ärenden i chatten, D-072

D-071:s granskning följdes av strukturerad ärendelista, separat synligt ärendeurval, revisionskälla för valt problem och källnummerkontroll före AI-text. [Kontrakt](data-and-api.md#ärendelista-och-källkontroll-d-072), [körbevis](verification.md#d-072--ärendechatt-och-källkontroll-22-oktober-2026). Referensidentitet kontrolleras; generell semantisk faktagranskning och visuell röranalys återstår.


## Automatisk chattkontext, D-075

Kontext-raden ersätter separata val för anteckningar och ärenden. Fråga, underlag och valt objekt styr sökningen; manuellt filurval finns kvar i popover. [Beteende och API](data-and-api.md#automatisk-chattkontext-d-075), [körresultat](verification.md#d-075--automatisk-chattkontext).

## Chattens underlag och begränsningar, D-081

Varje svar visar sitt frysta urval och kända sökbegränsningar; ofullständig generering skiljs från begränsat underlag. Chatten får fortfarande ingen bild av den öppna 3D-vyn. [Beteende](frontend.md#chattens-underlag-och-ofullständiga-svar-d-081), [kontrakt](data-and-api.md#chattens-underlag-och-svarsslut-d-081), [aktuell körstatus](verification.md#d-081--chattens-underlag-och-ofullständiga-svar).

## Verkliga komplexa byggnader, D-076

[Manuella observationer och originalkontroll](real-buildings-verification.md) skiljer DigitalHub/Sixty5 i browser från API-/IFC-prov på 13 modeller och två OVK-underlag. Statusfilter, svenska objektord, tomt filurval, strömläsning av stor 3D-fil, tappad PDF-fortsättning och GUID-källor utan punkt har rättats. 14 AI-/chattfall är granskade, inklusive OVK-omprov. Hög minnesåtgång, söktid och geometrisk felanalys kvarstår; test med demo är inget godkännande av dessa frågor.

## Strukturerad IFC-sökning och beräkningar, D-083

Nya IFC-importer får ett generationsbundet produktindex med typade egenskaper, enheter och stödda relationer. Antal/summor beräknas över hela valt modellurval före källimit. Äldre modeller märks ofullständiga tills [semantisk omindexering](development.md#semantiskt-ifc-index-för-befintliga-modeller-d-083) körts. [Kontrakt](data-and-api.md#strukturerad-modellsökning-d-083), [körbevis](verification.md#d-083--strukturerad-ifc-sökning).

## Säker sidkoppling för planritningar, D-084

Byggnadsöversikten kan bekräfta en exakt PDF-revision/sida för registrerade våningar. Ny revision ärver inget; ändringar och borttagningar bevarar historik. [Kontrakt](data-and-api.md#säker-sidkoppling-för-planritningar-d-084), [verifiering](verification.md#d-084--säker-sidkoppling-för-planritningar).

## OCR och geometriska underlag, D-090–D-092

[Lokal OCR](ocr.md) ger generationsbunden text från tidigare textsaknade sidor, med synlig provenance och OCR-luckor. Dental MEP:s korrupta original bevaras; separata verifierade buildingSMART-exporter tillför el, ventilation och VS. [Kollisions-/röranalys](model-analysis.md) nås i Granska underlag och skapar källbundna förslag med täckning och tydliga gränser. Historiska uppgifter ovan om saknad OCR/analys gäller de dåvarande leveranserna. [Faktiskt körresultat och kvarstående gränser](verification.md#d-090d-092--ocr-dental-och-modellanalys).

## Aktuella index i samtliga underlag, D-095

29 modeller och sex PDF-källor är nu indexerade i den lokala appen. 241 101 modellprodukter verifierade per original och via sök-API; 20/20 PDF-sidor har text, 16 genom OCR. [Körbevis och egenskapsbegränsningar](verification.md#d-095--index-för-alla-aktiva-underlag), [slutrapport](../bim-data/reports/all-index-verification.json). Tidigare uppgifter om enbart DigitalHubs aktivering är historik.


## Rapportanalysens faktiska täckning, D-103

Rapportanalys visar nu granskade och utelämnade block/tecken samt sidstatus per fryst revision. D-106 utökar analysen till all indexerad text i automatiska delar, med synlig förloppsräknare; noll fynd döljer inte luckor. [Kontrakt](data-and-api.md#rapportanalysens-täckning-d-103), [körstatus](verification.md#d-103--rapportanalysens-täckning).
