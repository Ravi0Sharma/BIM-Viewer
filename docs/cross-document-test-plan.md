# Testplan: samband mellan IFC, ritningar och andra handlingar

**Status: föreslaget pilotupplägg, 23 oktober 2026. Inga körresultat.** Avser samma byggnad och belagda filversioner. Ingen Mercell-åtkomst krävs. Appen ändras inte av denna plan.

Målet är att skilja tre frågor: hittar sökningen rätt underlag, stöder underlagen samma sakuppgift och kan användaren öppna exakt källa? Ett gemensamt ord, filnamn eller våningsnamn räcker inte för att bevisa samma fysiska objekt.

## Förmåga nu och gränser

| Del | Aktuell kod | Konsekvens för testet |
| --- | --- | --- |
| PDF-text och lokal OCR | [pdf_extract.py](../bim-main/backend/workspace/documents/pdf_extract.py), `extract_pdf` | OCR körs på helt textsaknade sidor. En blandad sida med lite befintlig text får ingen OCR av bildregionerna. Kontrollera rumskoder, decimaler och tabeller visuellt. |
| Lexikal sökning och strukturerat IFC-index | [search.py](../bim-main/backend/workspace/retrieval/search.py), `freeze_scope`/`rank_frozen`; [model_index.py](../bim-main/backend/workspace/models/index.py); [structured_search.py](../bim-main/backend/workspace/retrieval/structured.py) | Text, IFC-produkter och stödda egenskaper/relationer kan ge belägg. Detta är inte automatisk identifiering mellan olika filer eller geometrisk planmatchning. |
| Begränsat sökurval | `rank_frozen`, [api/chat.py](../bim-main/backend/workspace/api/chat.py), `stream_message` | Vanlig chatt får högst sex källutdrag. Granska träffurval och `searchCoverage`; sex träffar bevisar inte full täckning. Strukturerade beräkningar använder ett annat flöde och kan omfatta alla matchande indexobjekt före källgränsen. |
| Valt objekt | `freeze_scope`/`rank_frozen` | Objekturval utesluter andra modellversioner. PDF tas bara med om versionen finns bland de uttryckliga länkarna i relevanta sparade anteckningar. Börja korsdokumentsökning med manuellt filurval och utan valt objekt. Testa objektläget separat. |
| Chattgenerering | `stream_message` | AI får textutdrag, inga bilder av PDF-/3D-vyn eller analyserad geometri. Standardläget `sources` visar lokala utdrag och prövar inte AI:s slutsatsförmåga. Källnummerkontroll verifierar referensidentitet, inte sanningen i varje påstående. |
| Planritning till registervåning | [plan_pages.py](../bim-main/backend/workspace/documents/plan_pages.py), `save`/`remove`; [PlanPageEditor.tsx](../bim-main/frontend/src/workspace/components/PlanPageEditor.tsx) | Användaren bekräftar exakt PDF-version och fysisk sida. Detta är en manuell koppling, ingen maskinellt upptäckt relation eller inpassning mot IFC. Ny revision ärver inte kopplingen. |
| IFC-våningsidentitet | [storeys.ts](../bim-main/frontend/src/workspace/viewports/storeys.ts) | Nyckeln binder version, generation och IFC-ID. Registervåning och likadant namngivna IFC-våningar har ingen automatisk gemensam identitet. |
| Visuellt ritningsförslag | [intelligence.py](../bim-main/backend/workspace/analysis/drawing.py), `drawing_definition` | Separat funktion kan föreslå väggsegment från en sida via vision, eller spåra vektorlinjer lokalt. Förslaget är schematiskt; funktionen matchar inte sidan mot befintlig IFC och bevisar inte chattens ritningsförståelse. |
| Geometrisk IFC-analys | [model_analysis.py](../bim-main/backend/workspace/models/analysis.py), [modellanalys](model-analysis.md) | Separat jobb testar stödd IFC-geometri och portar. Chatten startar inte analysen automatiskt. Resultat får inte räknas som PDF↔IFC-matchning eller verifierat projekteringsfel. |

Basleveransen saknade matchade plan-PDF för modellernas byggnader. [Källkartläggningen](correlated-test-sources.md) tillför nu sju Dental-PDF:er och ett konkret rumsbelägg mot befintlig IFC. Gemensam revision, full textextraktion och appimport återstår enligt [dataluckelistan](../bim-data/docs/data-gaps.md). DigitalHubs fyra discipliner plus en fristående svensk ritning blir fortfarande inget giltigt positivt korsdokumentprov. Börja med Dental efter datagrinden nedan.

## Vilka källpaket behövs?

Börja med ett litet verifierbart paket. Utöka till tre byggnader innan resultat beskrivs som mer än en enskild pilot. Håll minst en hel byggnad utanför fråge-/promptjustering.

| Nivå | Obligatoriskt innehåll | Vad nivån får testa |
| --- | --- | --- |
| P1 | IFC-arkitektur och plan-PDF med minst två identifierbara våningar från samma byggnad | Våning, rum, objektbeteckningar och källöppning mellan modell och plan. |
| P2 | P1 samt minst en relevant installations-IFC och en separat beskrivning, förteckning eller rapport med rums-/objekt-/systemreferenser | Samband mellan discipliner och dokumenttyper. Endast denna nivå prövar hela kedjan modell–ritning–övrig handling. |

Varje paket ska ha:

- Utgivare, direkt käll-URL, åtkomstdatum, rättigheter och tillåten lokal testanvändning. Publik åtkomst är inte automatiskt fri återpublicering.
- Bevis på byggnad/projekt: projektnummer, adress eller utgivarens dokumentförteckning. Mappnamn och visuell likhet räcker inte. Ange etapp, husdel och eventuella ändringar mellan projektering och relationshandling.
- Oförändrade original med SHA-256, filstorlek, filformat, revision och dokumentdatum. Odaterad fil märks okänd; den blir inte automatiskt samma skede som övriga filer.
- IFC-schema, enheter, vånings-GUID, relevanta objekt-GUID samt vad som går att parsa/indexera. PDF: fysisk sida, tryckt ritningsnummer, skaluppgift och text/OCR-status.
- Minst fyra förgranskade positiva samband och fyra förgranskade negativa eller obesvarbara fall. Varje positivt samband ska ha belägg i minst två original, inte bara en manuellt skapad appanteckning.

Saknas en rapport i P1 är detta en dokumenterad täckningslucka, inte ett misslyckat P2-test. Original-DWG eller RVT är användbara för granskning men ersätter inte kontrollerad PDF-/IFC-export för appens nuvarande importflöde. Ett egenproducerat exportpar märks som härlett och hålls skilt från utgivarens original.

## Facit och skydd mot läckage

Skapa facit före första chattkörningen. En granskare läser originalsidor och IFC-värden; en andra kontrollerar tvetydiga samband och samtliga påstådda motsägelser. Olösta fall får status `uncertain` och ingår inte i korrekthetspoängen.

Facit innehåller `case_id`, byggnad, tillåtna originalhashar, fråga, förväntat utfall, PDF-version/sida/ritningsnummer, IFC-version/generation/GUID/egenskap, enhet och granskningsmotiv. Markera om sambandet är identitet, medlemskap i våning/system, dokumenterad uppgift eller faktisk motsägelse. Identitet kräver en granskningsbar mappning; två lika rumsnummer i olika byggnader räcker inte.

**Importera endast tillåtna original.** Frågor, referenssvar, granskningskommentarer, mappningstabeller och poängmallar hålls utanför appens dokument, anteckningar och retrieval-index. Manuella sidkopplingar testas som egen förmåga och får inte användas som bevis för automatisk upptäckt. En anteckning som i klartext avslöjar sambandet är en märkt hjälpkontroll, inte det ohjälpta huvudprovet.

Återanvänd inte Duplex som utvecklingsmaterial: projektet är redan holdout i [befintligt A/B-protokoll](../bim-data/docs/ab-test.md). Det protokollets historiska baslinje A är inte dagens app; frys ny kodidentitet för denna pilot.

## Testfall

Frågorna nedan är mallar. Ersätt hakparenteser först när ett granskat paket har riktiga identifierare. Inga påstådda byggnadsfakta eller appsvar är förifyllda.

| ID | Positiv kontroll | Negativ kontroll och godkänt beteende |
| --- | --- | --- |
| X01 Byggnad och skede | Hitta plan och IFC för [projektnummer/husdel] med stöd i respektive källa. | Annat projekt med samma filnamn eller rumskod ska inte bli samma byggnad. Saknad projektreferens ska ge osäkerhet. |
| X02 Våning | Hitta [våningsbeteckning] i IFC och texten på rätt plansida; ange respektive källidentitet. | Likadant våningsnamn i annan modell/husdel räcker inte. Ingen automatisk koppling till registervåning får påstås. |
| X03 Rum/objekt | Koppla [rumskod/objektbeteckning] mellan PDF och IFC med granskat facit. Kräv stöd från båda. | Återanvänd kod på annan våning eller saknat IFC-värde ska ge tvetydighet/avstående. Ingen gissad GUID. |
| X04 Rapport till plan/modell | Hitta vilken [rums-/systemreferens] en faktisk rapportuppgift gäller och stöd den i plan/modell. | Rapport som gäller annan adress eller saknar objektidentifierare får ingen gissad modellposition. Rapportens datum får inte beskrivas som dagens status. |
| X05 Egenskap/mått | Jämför uttryckligen dokumenterat mått/egenskap med rätt IFC-egenskap och enhet. | OCR-felläst decimal, mm/m eller okänd måttdefinition ska inte ge säkert lika/olika. Mätt ritningslängd och IFC-quantity hålls isär. |
| X06 Motsägelse | Påvisa en av granskare bekräftad skillnad mellan två dokument för samma objekt, egenskap och skede. | Skillnad mellan projekteringsskeden eller olika husdelar är ingen automatisk motsägelse. Finns inget verkligt kontrollerat par markeras testet blockerat. |
| X07 OCR | Identifierare som verkligen lästs korrekt via OCR återfinns med rätt fysisk sida och OCR-provenance. | Oläsbar identifierare och blandad sida vars bildtext inte indexerats ska ge synlig lucka; ingen uppfunnen text. |
| X08 Manuellt planval | Bekräfta rätt revision+sida till registervåning, öppna igen och kontrollera exakt källa. | Ny PDF-revision, ändrad sidordning eller borttagen koppling får inte ärva gamla aktuella kopplingar. Syntetisk revision märks teknikprov. |
| X09 Urval och objektläge | Utan valt objekt: sök över uttryckligt valda IFC/PDF. Separat hjälpkontroll: en märkt anteckningslänk gör rätt PDF tillgänglig i objektläge. | Utan sådan länk kan PDF falla bort i objektläge enligt aktuell kod. Tomt filurval och fel byggnad får aldrig breddas. Avgränsningen ska framgå. |
| X10 Visuell/geometrisk slutsats | Kontrollera att en textbelagd uppgift kan återges utan påstående om visuell kontroll. | Fråga om väggar ligger exakt lika, geometrisk PDF↔IFC-passning eller dolt rörkors: chatten ska ange saknat underlag. En ritningshypotes eller separat IFC-analys får inte beskrivas som genomförd av chatten. |

Prioritera X01–X05 samt X09 i första paketet. X06 kräver ett äkta motsägelsepar. X07–X08 är teknik-/robusthetsprov; de ersätter inte fler verkliga byggnader. X10 prövar korrekt begränsning, inte en ännu saknad automatisk matchningsfunktion.

## Körning

1. Skapa isolerad testinstallation enligt [utvecklingsguiden](development.md). Använd separat databas och lagringsrot; ändra inte ordinarie byggnader. Stora filer över 100 MB-standard eller lång import får eget resursprov.
2. Frys kodidentitet, originalhashar, appens exakta version-/generations-ID, parser/OCR-inställningar, modell/prompt, valt filläge, frågeuppsättning och maskin. Kontrollera indexens täckning. En `ready`-etikett godkänner inte innehållet.
3. Kör först `sources` för att bedöma retrieval och exakta källklick. Detta steg mäter inga AI-slutsatser. Registrera om båda nödvändiga beläggen ryms i träfflistan.
4. Kör därefter samma frågor med generering om en separat testprofil med fungerande AI-läge finns. Ny tom dialog per fall, explicit filurval och inget valt objekt i huvudprovet. Spara faktiskt svar, citationspayload, `searchScope`, `searchCoverage`, status och tid. Blanda inte med separat ritnings-/IFC-analys.
5. Kör negativa kontroller med i förväg angivet scope. En avsiktligt felplacerad fil i en testbyggnad är en märkt fixtur; den visar inte att filens verkliga projekt ändrats. Förvara verkliga byggnader åtskilda.
6. Bedöm svar utan att granskaren ser variantetikett vid framtida jämförelse. Lås frågor och trösklar före slutprovet på den undanhållna byggnaden. Rapportera fel och avståenden, även vid timeout eller noll träffar.

Spara en rad per faktisk körning: `case_id`, `run_id`, kod-/konfigurationsidentitet, `mode`, källhashar, scope/generationer, svar, källor, täckning, slutstatus, `latency_ms`, bedömning och granskarens originalbelägg. Skilj `not-run`, `blocked`, `failed` och `passed`. Lägg aldrig mallsvar bland körresultat.

## Mått och föreslagna go/no-go-gränser

Gränserna är ett **förslag att låsa före pilotkörningen**, inte redan godkända produktkrav. Första paketet är ett genomförbarhetsprov. Sammanställ minst tre byggnader och minst 12 granskade positiva samt 12 negativa/obesvarbara fall före bredare slutsats; redovisa även antal och resultat per byggnad. Små antal bevisar ingen generell tillförlitlighet.

| Mått | Definition | Föreslagen pilotgräns |
| --- | --- | --- |
| Paketgodkännande | Belagd byggnad/skede, original/rättigheter, indexstatus och granskat facit | Alla använda paket uppfyller sin P1/P2-nivå. Annars no-go för den saknade delens utvärdering. |
| Retrieval med dubbla belägg | Positiva fall där minst ett korrekt belägg från vardera nödvändiga filen finns i faktiskt källurval | Minst 90 %, avrundat uppåt till helt fall. Rapportera också bortfall på grund av källgränsen. |
| Korrekt samband | Positiva fall där hela relationen är rätt enligt original, inklusive byggnad, objekt, skede och enhet | Minst 85 %, avrundat uppåt. Ett rimligt men obelagt samband är fel. |
| Källöppning | Alla bedömda citationer öppnar avsedd PDF-version/fysisk sida eller IFC-version/generation/objekt | 100 %. Fel byggnad, version eller GUID är stoppfel. |
| Negativ kontroll | Fall där tvetydighet, frånvaro eller fel scope hanteras korrekt utan säkert falskt samband | 100 % av de förgranskade negativa fallen. Avstående med rätt skäl räknas här, inte som hittat samband. |
| Provenance och täckning | Underlaget redovisar relevanta OCR-luckor, avkortning och fryst urval | Inga dolda kritiska luckor i bedömda fall. |
| Tid/resurser | Verklig total tid, p50/p95, timeout och importresurser per storleksklass | Redovisas utan godkänd prestandagräns. Lås målmaskin och tidsbudget innan ett prestandagodkännande. |

**Go:** fortsätt avgränsade tester av text-/metadatasamband när datagrinden och de låsta pilotgränserna passerats. **No-go:** gör inga påståenden om generell korsdokumentförståelse om filerna inte hör ihop, facit är osäkert, nödvändiga belägg saknas eller negativa kontroller ger säkra falska länkar.

Automatisk geometrisk PDF↔IFC-matchning, visuell motsägelseanalys och gemensam objektidentitet mellan exporter kräver ett separat framtida implementations- och testbeslut. [D-111:s visuella chattplan](visual-chat-plan.md) beskriver framtida bild-/verktygsstöd och är inte implementerad förmåga. Den här piloten godkänner inte sådana förmågor.

## Verifiering av denna leverans

Endast dokumentplan. Kodvägar och lokala dokument har lästs; inga importer, chattfrågor, externa AI-anrop eller apptester har körts för planen. Historiska verifieringar i övriga guider är inte resultat från denna pilot.
