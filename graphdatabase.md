# Byggnadsgraf, grafdatabas och dokumentindexering

**Samlad plan, uppdaterad 10 november 2026.** Här finns nuläge, luckor, byggordning, LlamaParse, databasval, beroenden, beslut och verifiering. Funktionerna är planerade där inget annat uttryckligen anges. Övriga guider hänvisar hit; de ska inte underhålla parallella grafplaner.

- [Implementerat: IFC-relationsgraf D-161](#ifc-relationsgraf-d-161)
- [Implementerat: LlamaIndex för chatt D-162](#llamaindex-för-chatt-d-162)
- [Aktuellt arbetssätt och öppna val](#gemensam-utforskning-d-157)
- [Aktuellt fokus: BIM-grafen](#bim-grafen-först-d-159)
- [Research: kombinerad BIM-graf](#kombinerad-bim-graf-research-d-160)
- [Valt objektscenario och sökbeteende](#objektfrågan-och-sökområdet-d-158)
- [Vad finns och saknas](#vad-vi-har-och-vad-som-saknas)
- [Byggordning](#datamodell-och-första-genomförande)
- [Grafdatabas](#konkret-plan-för-grafdatabas)
- [LlamaParse för dokument](#llamaparse-för-dokument-d-155)
- [Beslut, beroenden och kontroller](#beslut-beroenden-och-kontroller)
- [Ursprungliga idéanteckningar](#ursprungliga-idéanteckningar)
- [Historisk förundersökning](#ursprunglig-förundersökning-d-118)

## LlamaIndex för chatt, D-162

**10 november 2026. Implementerat efter användarens uttryckliga LlamaIndex-begäran.** [Beslut och skäl](docs/decisions.md#llamaindex-för-chatt-d-162), [körbevis](docs/verification.md#d-162--llamaindex-för-chatt), [drift](docs/development.md#llamaindex-för-chatt-d-162). Äldre diskussionsavsnitt nedan är historiska där de beskriver LlamaIndex eller objektfokus som helt oimplementerat.

- [x] Planerare: högst ett AI-anrop, ursprungsfråga och upp till tre sökvarianter, högst fyra katalogvaliderade strukturerade frågor. Endast fryst scope, kända fält/ID:n/relationer och tidigare användarfrågor; avvisade planer får inte skapa fakta.
- [x] Byggare: riktiga LlamaIndex `BaseRetriever`, `TextNode` och `NodeWithScore` över befintlig PDF/OCR-text, alla objektfält, anteckningar och IFC-graf. Normaliserad score-fusion med fokuserad grafrankning; inte embeddings eller RRF.
- [x] Integration: `focusRef` anger valt objekt utan att utesluta andra tillåtna filer. Legacy `objectRef` förblir strikt. Exakta verktyg går först, planner/RAG kör efter transaktionssläpp med frysta generationer och anteckningsrevisioner.
- [x] Granskning: scope, gamla bild-/ärendekällor, lokala ärendefrågor, avbrott, replay, budget och OCR-ursprung kontrollerade. Sparad objektgranskning stöder inte den sammanslagna kontextplanen; dess knapp visas inte för LlamaIndex-svar.
- [x] Kvalitetsprov: tre riktiga syntetiska plannerfall godkända; Dental-väggens 11/11 fönster med rätt `voids→fills`-kedja återhämtade. Gemensamma våningsnoder viktas ned så direkta samband prioriteras.
- [ ] Driftstart/äldre grafgenerationer: ordinarie API/worker inte omstartade och driftmodeller inte omindexerade i proven.
- [ ] Senare: embeddings/hybridutvärdering, fler representativa frågefall, korsmodellslänkar, dokument–objektgraf, LlamaParse och motorjämförelse.

Flöde: valt underlag → fryst snapshot → deterministiska verktyg → vid behov AI-planerare → validerade beräkningar + LlamaIndex text-/objekt-/grafretrieval → källbudget → sparade källor/SSE → befintlig svarsmodell. Filurval får aldrig vidgas av planen; identiska texter från olika revisioner behåller skilda identiteter. Okända eller begränsade resultat märks; antal från sökträffar är aldrig ett byggnadsfacit.

Sex källor och första 12 egenskaper/8 relationer styr inte längre RAG-chatten. Alla fält får påverka rankningen; slututdrag väljer relevanta fältrader. Högst 80 sammanslagna källor, utöver nödvändiga redan numrerade fasta verktygsbevis, och standard 16 000 cl100k-tokens för källunderlag. Detta är inte modellens hela kontextfönster. Avkortning, bortfall, saknad graf och arbetsgränser redovisas. För stora fasta verktygs-/ärendeuppgifter ger uttryckligt fel.

Skyddsgränser: 240 kandidater per kanal/frågevariant, 500 000 lästa poster och 16 miljoner texttecken, 100 000 grafkanter i traverseringsarbete, åtta grafstarter, två generella relationssteg och högst 2 400 tokens per källutdrag. Explicit grafberäkning behåller D-161:s upp till fyra typade steg. Sök utan AI och sparade objektgranskningar behåller sina egna sökvägar.

Teknikval kontrollerat mot LlamaIndexs [retriever-API](https://developers.llamaindex.ai/python/framework-api-reference/retrievers/), [query fusion](https://developers.llamaindex.ai/python/framework/integrations/retrievers/reciprocal_rerank_fusion/) och [property graph-guide](https://developers.llamaindex.ai/python/framework/module_guides/indexing/lpg_index_guide/). Egen score-fusion undviker implicit standard-LLM; befintliga IFC-kanter återanvänds i stället för ny AI-extraktion. Pinnat paket finns på [PyPI](https://pypi.org/project/llama-index-core/0.14.25/). Detta är ett lokalt implementationsval, ingen uppmätt jämförelse med alla alternativa motorer.

## IFC-relationsgraf, D-161

**10 november 2026. Första implementationen klar; övriga förslag nedan är fortsatt plan.** Användaren har nu begärt bygge med planerare, byggare, granskare och kontrollpunkter. D-161 konkretiserar första mappning/lagring efter D-157–D-160. [Beslut och motiv](docs/decisions.md#ifc-relationsgraf-d-161), [API-kontrakt](docs/data-and-api.md#ifc-relationsgraf-d-161), [körbevis](docs/verification.md#d-161--ifc-relationsgraf).

- [x] Planerare: läst befintlig kod/plan, låst första scope och acceptansgrindar.
- [x] Byggare: explicit IFC-graf i generationsmanifestet; 12 relationsfamiljer med käll-ID och täckning. Nya importer och CLI-uppgradering använder samma extraktion.
- [x] Integration: separat startnod, 1–4 riktade steg, slutklassfilter, lista/antal och beviskedjor. Väggens fönster/dörrar kan frågas i befintlig chatt med valt objekt.
- [x] Granskare: seedklass, förlorad felorsak i blandade frågor och felaktig granskningsknapp identifierade och rättade. Blandad graf-/helmodellfråga får inte skapa ett falskt nollantal från startväggen; separat modellurval krävs för den andra beräkningen.
- [x] Originalfacit: Dental ARC-vägg #94 når 11 fönster; HVAC-port #78494 når ett ägarobjekt. Direkt originaljoin och executor överens. [Rapport](bim-data/reports/graph-d161.json), [återkörning](bim-data/experiments/graph/verify_original.py).
- [ ] Driftaktivering: ordinarie API/worker är inte omstartade och befintliga modeller är inte omindexerade. [Instruktion](docs/development.md#ifc-relationsgraf-d-161).
- [ ] Senare arbete: PDF-/ärendegraf, korsmodellslänkar, fysisk påverkan, full detaljmappning, grafvisualisering och motorjämförelse. Dessa är inte genomförda genom D-161.

Aktuell lagring är `semanticIndex.graph`, med eget schema 1. Produktindexets äldre schema och utplattade relationer består för kompatibilitet. En nod per källentitet; unik GlobalId eller STEP-ID, aldrig sammanslagning mellan filer. Typ/system/material är separata kontextnoder. Uppgifter som lagertjocklek och individuellt egenskapsursprung är ännu inte fullständigt projicerade.

Relationsfamiljer: direkt containment, aggregation, nesting, rumslig referens, typ, grupp, materialassociation, öppning, fyllning, portägande, anslutning och rumsgräns. Materialrelationen bevarar originalets associerade mål; IFC4-nesting bevarar ordning. Port-/elementanslutning betyder inte bevisad fysisk försörjning. Alla kanter bär `origin:ifc`; inga AI-/geometrikanter fabriceras.

Källbegränsningen är medveten: saknad graf/relationsfamilj, tvetydig identitet eller nådd arbetsgräns ger okänt totalantal. En begränsad källista ändrar inte ett komplett beräknat antal. Riktiga ARC-originalets 209 rumsgränser utan målelement är partiella; fönsterkedjans familjer är kompletta. Ett sådant komplett källresultat säger inget om vad exportören utelämnat i verkligheten.

Riktad internetkontroll: IfcOpenShell beskriver öppningens [separata relation till byggdelen](https://docs.ifcopenshell.org/autoapi/ifcopenshell/api/feature/add_feature/index.html) och [fyllning till dörr/fönster](https://docs.ifcopenshell.org/autoapi/ifcopenshell/api/feature/add_filling/index.html). BuildingSMART-sidorna gav HTTP 403 denna gång; kontraktet kontrollerades dessutom mot installerat IFC-schema och riktiga original. Ingen bred ny crawler behövdes utöver tidigare D-160-research.

## Gemensam utforskning, D-157

**27 oktober 2026. Arbetsformen beslutad av användaren; implementationsval öppna.** Källa: användarens instruktion att utgå från de ursprungliga idéanteckningarna, behandla dokumentets implementation som ett förslag att ifrågasätta och hålla användaren delaktig i implementationsvalen. Motivet är att undersöka behoven innan tidigare förslag låser lösningen.

Vi prövar alternativ tillsammans. Varken lokal grafprojektion, Neo4j, begränsat antal relationssteg, agentorganisation eller föreslagen byggordning är fastställda genom texten nedan. D-118/D-154/D-155 bevaras som underlag; D-156:s samlade fil består. Detta ändrar planeringens arbetssätt, ingen appfunktion eller tidigare genomförd funktion.

Tre separata researchspår har läst originalidéerna, kontrollerat aktuell kod respektive granskat antaganden mot primärkällor. Korta slutsatser och hänvisningar hålls här som gemensamt arbetsminne; fulla agenttranskript kopieras inte in. Användarens önskade kontextgräns är 200 000 tokens. Exakt totalräknare är inte tillgänglig i denna session, så en exakt gränsvarning kan inte garanteras.

| Fråga | Aktuellt läge |
| --- | --- |
| Första konkreta scenario | Objektfrågan består; aktuell diskussion fokuserar BIM-modeller och graf enligt [D-159](#bim-grafen-först-d-159). PDF-spåret i [D-158](#objektfrågan-och-sökområdet-d-158) är parkerat. Ingen motor vald. |
| Grafens auktoritet | Återge vad varje källa säger, bära godkända projektuppgifter eller båda? Hur hanteras olika revisioner, krav och observationer som motsäger varandra? |
| Betydelsen av påverkan | Anslutna komponenter, förlorad försörjning, berörda rum, möjliga följdskador eller arbetsuppgifter? |
| Agenternas ansvar | Vilka uppgifter behöver självständig AI-research, vilka är avgränsade beräkningar, och vilka samband får publiceras automatiskt? |
| Omfattning och arbetsstatus | Vad betyder ”allt”, hur hittas samband över områdesgränser, och vad avses med ”scm for progress”? |

Första läsgranskningen ger tre hållpunkter, inga nya implementationsbeslut:

- **Kodbelagt:** indexet har direkta relationer, men vald `objectRef` begränsar både modellurval och resultatobjekt. Generell grafvandring från ett valt objekt till andra resultatobjekt finns inte i denna väg. Se [index](bim-main/backend/workspace/models/index.py), [urval](bim-main/backend/workspace/retrieval/scope.py) och [beräkning](bim-main/backend/workspace/retrieval/structured.py).
- **Källbelagt och öppet produktval:** [W3C PROV-DM](https://www.w3.org/TR/prov-dm/) beskriver ursprung, bearbetning och ansvar. Vår slutsats är att källspårning behöver hållas isär från beslutet om vilken uppgift som ska gälla i projektet.
- **Källbelagt och inferens:** [IFC:s portar](https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/HTML/lexical/IfcDistributionPort.htm) beskriver anslutningar och valfri flödesriktning. Vår slutsats är att systemmedlemskap ensamt inte räcker för att bestämma en rörskadas påverkan. [Anthropics erfarenheter av flera agenter](https://www.anthropic.com/research/multi-agent-research-system) ger stöd för att pröva oberoende undersökningsspår, men visar också samordningsproblem och större tokenåtgång; någon BIM-vinst är inte uppmätt här.

**Relationer och krav:** användarens senaste arbetsinstruktion → idéanteckningar → gemensamt valda scenarier och kriterier → senare implementationsbeslut. R2.1–R2.3/RAG1–RAG4 får ingen höjd leveransstatus. Beroenden i D-154/D-155 är fortsatt förslag; inga paket, datamodeller eller tjänster ändras.

**Kontrollomfattning:** riktad dokument-/kodläsning och extern primärkällereview. 48 lokala länkar/ankare och inkommande D-157-hänvisningar kontrollerade utan fel. Diffkontroll för de fyra ändrade guiderna och blankstegskontroll för det nya grafavsnittet godkända. Oberoende läsgranskning fann inga införda implementationsval. Tidigare IFC-prov är inte återkörda. Inga app-/browsertester, importer, omindexeringar, live-AI-prov eller prestandamätningar ingår i denna runda.

## Kombinerad BIM-graf: research, D-160

**27 oktober 2026. Kombinerad inriktning vald; konkret mappning och implementation öppna.** Källa: användaren väljer kombinationen begriplig byggnadsgraf/källspårbarhet, vill undvika brus från internstruktur och begär bred research av **Sol 6.1** och **Terra 6.1**, följd av huvudagentens egen avvägning. PDF-spåret är fortsatt parkerat.

Sol undersökte mappning, ontologier och IFCtoLBD. Terra undersökte relationer, federation, revisioner och publicerade implementationer. Huvudagenten jämförde rapporterna, återläste centrala primärkällor och berörd kod samt inventerade två lokala IFC-original. Källregistret omfattar 33 lästa primärkällor. Dokumenterade produktfunktioner, forskningsresultat och egna körbevis hålls isär. Inga paket eller tjänster installerades.

### Samlad avvägning

**Rekommendation att diskutera:** byggnadens begrepp styr frågegrafen; tekniska detaljer bevaras där de bär betydelse; uppgifter kan följas till originalet. Kombinationen kräver inte två fullständiga grafer eller två databastjänster.

| Del | Föreslagen roll | Viktig gräns |
| --- | --- | --- |
| Byggnadsgraf | Objekt, rum, våningar, typer, system och tydligt skilda relationer. | Modellens beskrivning är inte automatiskt gemensam fysisk identitet. |
| Strukturerade detaljer | Egenskaper, materialuppbyggnad, portar, öppningar och relationsbevis hämtas vid behov. | Dold detalj får inte bli bortkastad information. En port kan vara en viktig nod utan att ingå i varje AI-kontext. |
| Källunderlag | Oförändrad fil, revision/generation, IFC-identitet och originalreferenser. | Källan måste gå att återläsa; en sammanfattning återställer inte alla detaljer. |

Detta är en informationsmodell, inte ett krav på grafvisualisering i gränssnittet. RDF/property graph, lagringsmotor och materialiserade respektive beräknade genvägar är öppna teknikval.

```mermaid
flowchart LR
  A[Fryst IFC-original] --> B[Extraktion med källa och schemaversion]
  B --> C[Byggnadsobjekt och tydliga relationer]
  B --> D[Strukturerade detaljer och källkedjor]
  C --> E[Frågans relevanta delgraf]
  D --> E
  E --> F[Svar med belägg och täckning]
```

### Föreslagen översättning, inte fastställt schema

Relationsnamnen är arbetsnamn. K01–K33 hänvisar till källregistret.

| IFC-innehåll | Föreslagen representation | Betydelse som bevaras |
| --- | --- | --- |
| Projekt, plats, byggnad, våning, rum och zon | Kontextnoder med källidentitet. | Hierarki, råa etiketter och separat eventuell mappning mellan modeller. Namn/höjd ensamt bevisar inte identitet. K03, K07, K21. |
| Byggdelar och installationskomponenter | Objektnoder med exakt IFC-klass och begriplig benämning. | Även objekt utan mesh; okända/proxyklasser behåller källklass och uppgifter. |
| Aggregation / nesting | Skilda del–helhet-relationer. | Del–helhet och ordning där källschemat anger den. IFC2X3/IFC4 behöver schemaspecifik tolkning. K01–K02. |
| Containment / spatial referens | Primär rumslig tillhörighet respektive ytterligare rumslig referens. | Direkt relation, härledd våningsväg och geometrisk utbredning är olika påståenden. K03–K04, K14. |
| Typ / instans | Typnod och `ärAvTyp`; effektivt värde kan visas på instansen. | Typvärde, instansvärde och vilket som ger det effektiva värdet. K05. |
| Psets, mängder och attribut | Strukturerade egenskaper, vanligen utan nod för varje skalär. | Pset/namn, datatyp, råvärde, enhet, normaliserat värde och källa; listor/intervall/tabeller behåller struktur. K08–K09. |
| Material och lager | Materialidentiteter samt strukturerad uppbyggnad. | Lagerordning, tjocklek, användning, riktning och offset där de finns. Materialnamn ensamt räcker inte. K06, K28. |
| Klassificering | Kod med systemidentitet; nod vid behov av hierarkisökning. | System, version där tillgänglig, kod och typ-/instansursprung. K10. |
| Grupper och system | Grupp-/systemnoder med uttryckligt medlemskap. | Grupp är inte automatiskt tekniskt system; medlemskap bevisar inte anslutning/försörjning. K11, K22. |
| Portar och anslutningar | Portidentitet och portkoppling bevaras; komponentkoppling kan vara härledd genväg. | Portägare, originalrelation, riktning och full bevisväg. Deklarerad riktning intygar inte faktisk drift. K11, K15. |
| Öppning och fyllning | Öppningsobjekt och båda relationerna bevaras; vägg–fönster kan vara en genväg. | Geometriskt hål och semantisk öppning är olika underlag. K06, K12–K13. |
| Rumsgränser och geometri | Explicit gräns och beräknad närhet/skärning hålls isär. | Transformationer, enheter, tolerans, metod och generation. Närhet bevisar inte anslutning. K16–K18. |

**Huvudagentens korrigering efter jämförelsen:** relationens **ursprung** och **granskningsstatus** bör vara separata dimensioner. Ursprung kan vara explicit IFC, regelhärledning, geometri eller AI-förslag. Status kan vara ogranskad, godkänd eller avvisad. Ett godkänt AI-förslag blir inte en exporterad IFC-relation. Namn/regler är förslag; PROV hjälper källspårning men avgör inte projektets sanning (K33).

### Alternativ och återanvändning

| Alternativ | Styrka för oss | Begränsning / avvägning |
| --- | --- | --- |
| Egen mappning ovanpå IfcOpenShell | Passar Pythonkedjan och befintligt revisionskontrakt. | Vi äger mappning, täckningsprov och exporter-/schemastöd. |
| BOT som begreppsreferens | Liten byggnadstopologi för rum, våningar, element och gränssnitt. | Community Group Public Draft, inte W3C Recommendation; täcker inte all IFC-/installationssemantik. K21. |
| Brick / RealEstateCore | Begrepp för utrustning, platser, system och funktionella samband. | `feeds` får inte härledas enbart ur systemmedlemskap. Brick flyttade platsklasser till REC från 1.4 och utökade integrationen i 1.5. K22–K24. |
| ifcOWL | Källnära schema-/utbytesmodell. | Mer internstruktur än önskad frågekontext. Granskat repo listar IFC2X3 och IFC4 till ADD2; belägger inte IFC4.3-stöd. K25. |
| IFCtoLBD som adapter eller referens | Förenklad topologi, produktklasser och flera egenskapsnivåer. Separat native Python/IfcOpenShell/RDFLib-implementation finns. | Inte provkörd här. Port-/systemtäckning, Java/Python-paritet och vårt relations-/revisionskontrakt återstår att verifiera. K26–K28. |
| IfcQuery / ConMan2 | Kontrollfrågor respektive grafbaserad revisionsforskning. | JSON-CLI respektive prototyp; ingen verifierad direkt ersättning för appens kontrakt. K29–K30. |

**Min avvägning:** IFCtoLBD är det mest direkt relevanta återanvändningsspåret att jämföra med egen IfcOpenShell-mappning. Dess detaljnivåer kan vara användbar inspiration även med annan lagring. Direkt beroende kräver samma källkedjor och täckning som egen kod. BOT/Brick/REC ger begrepp, inte automatiskt komplett översättning av våra exporter. Inget alternativ är valt.

GQL4BIM prövar grafqueries på fem IFC-modeller och beskriver behov av vidare bearbetning/förenkling. Rumskopplingarna blir exempelvis inte automatiskt en färdig förbindelsegraf för hela byggnaden. Federationsstudien använder en modifierad Duplex-modell. Studierna stöder genomförbarhet, inte generell automatisk identitetsmatchning eller uppmätt vinst i vårt repo. K31–K32.

### Egen kontroll av två IFC-original

Kört 27 oktober 2026 med lokalt **IfcOpenShell 0.9.0.post1**, endast filläsning, utan appdatabas eller AI-anrop. `by_type` räknar instanser inklusive underklasser. Relationsantal avser IFC-relationsposter, inte expanderade grafkanter eller verifierade fysiska samband. Båda filerna anger **IFC2X3**.

| Post | Dental ARC | Dental HVAC |
| --- | ---: | ---: |
| `IfcProduct` | 3 298 | 11 363 |
| `IfcTypeObject` | 481 | 825 |
| `IfcSpace` | 269 | 263 |
| `IfcSystem` | 0 | 0 |
| `IfcDistributionPort` | 0 | 7 390 |
| `IfcRelContainedInSpatialStructure` | 80 | 241 |
| `IfcRelReferencedInSpatialStructure` | 0 | 0 |
| `IfcRelAggregates` | 40 | 6 |
| `IfcRelNests` | 0 | 0 |
| `IfcRelDefinesByType` | 481 | 825 |
| `IfcRelAssociatesMaterial` | 1 333 | 0 |
| `IfcRelAssociatesClassification` | 0 | 815 |
| `IfcRelVoidsElement` | 403 | 0 |
| `IfcRelFillsElement` | 302 | 0 |
| `IfcRelConnectsPorts` | 0 | 3 695 |
| `IfcRelConnectsElements` | 2 103 | 0 |
| `IfcRelSpaceBoundary` | 3 124 | 0 |

HVAC har även 7 390 `IfcRelConnectsPortToElement`-poster med 3 700 distinkta ägarobjekt. Deklarerad `FlowDirection`: 3 695 `SOURCE`, 3 695 `SINK`. Inga `IfcRelAssignsToGroup` med `IfcSystem` som mål hittades i någon fil. Systemuppgifter i egenskapstext har inte inventerats; noll `IfcSystem` betyder inte att verkliga system saknas. Portarnas funktion och hela nätets sammanhang har inte validerats.

- [ARC-original](bim-data/raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/dental_clinic/arc.ifc), nykontrollerad SHA-256: `b90fe57b8aa9329d762a564770e697d4f7357677484e3a78ede4ab6d2163c0c0`.
- [HVAC-original](bim-data/raw/buildingsmart-dental/7ddf57a201f88a0c213d5322b02ed15e94a60a40/Clinic_HVAC.ifc), nykontrollerad SHA-256: `39c88a79f48fbe56da86afb0fb3ebd188f8930df3df7dbfbd9ecaa535aaeab9b`.

**Konsekvens:** portar utgör en stor del av HVAC:s produktposter; bevarad detalj och frågekontext behöver kunna skiljas åt. Relationsfamiljerna skiljer sig tydligt mellan ARC/HVAC. Provet gäller två exporter från samma byggnad, inte generell schema-/exporttäckning eller prestandagodkännande.

### Konsekvenser för dagens kod

Riktad läsning av [models/index.py](bim-main/backend/workspace/models/index.py) visar:

- Produktinventeringen skapar inte självständiga typ-/system-/materialnoder; målmetadata är begränsad.
- Effektiva typ-/instansvärden bevaras utan individuellt källursprung i den slutliga egenskapsraden.
- `get_container` kan ge indirekt container; även våningsmålet läggs in som `containedIn`. Dessa resultat får inte okontrollerat bli direkta källkanter. K08.
- Materiallistan saknar full lager-/användningsstruktur. Relationsposter saknar originalrelationens identitet. K08.
- [scope.py](bim-main/backend/workspace/retrieval/scope.py) och [structured.py](bim-main/backend/workspace/retrieval/structured.py) binder valt objekt som resultatfilter. D-158 kräver skilda betydelser för startobjekt och tillåtna resultat.

**Rekommendation:** läs nödvändig semantik ur originalet till en versionerad mappning. Att flytta dagens JSON-index till en grafdatabas återställer inte redan bortförenklad information.

### AI-kontext och öppna val

Föreslagen ansvarsfördelning: kod extraherar deklarerade fakta och kör bestämda relations-/geometrifrågor; AI väljer undersökningsspår, tolkar frågor och förklarar belägg. Agenter kan granska oberoende modellområden, men behövs inte för varje rutinrelation. Frågan kan få en liten delgraf och detaljer på begäran, medan extraktionen är bredare. Ingen fast tvåstegsgräns eller obegränsad grafvandring beslutas.

| Öppet val | Rekommendation att pröva | Påverkan |
| --- | --- | --- |
| Detaljer i frågekontext | Objekt, rum/våning, typ och relevanta system först; portar/lager/öppningar vid behov. | Kontext, förklaringar och verktyg. |
| Identitet mellan discipliner | Bevara källobjekt separat, lägg belagda matchningar ovanpå. | Deduplicering och eventuell gemensam byggnadsentitet. |
| Härledda samband | Skilj källkedjor från geometriska slutsatser och AI-hypoteser. | Lagring, granskning och bevisvärde. |
| Återanvändning | Jämför IFCtoLBD-output med egen extraktion på samma original. | Beroenden och ägarskap för mappningen. |

Framtida jämförelse bör pröva direkt/indirekt placering, typöverstyrning, enheter, materiallager, öppningar, portägare/anslutning, saknade relationsfamiljer och frysta revisioner. Mät förlorade fakta och återläsbara källkedjor före slutsatser om hastighet. Adapterprovet är inte genomfört.

### Källregister för D-160

Relevanta avsnitt öppnade och lästa 27 oktober 2026 av Sol/Terra inom respektive spår; huvudagenten återläste centrala verktyg, ontologier, IFCtoLBD och forskningsavsnitt. K01–K07 är officiella **rörliga utvecklingskällor**, använda när standardens HTML gav 403; de är inte låsta normativa releaser. K02 kontrollerades av huvudagenten i utvecklingsrepot efter att både normativ HTML och första råfilslänken varit otillgängliga. IfcOpenShell-webbguiderna angav 0.9.0post1. Inga påståenden om generell produktionskvalitet härleds från dokumentationen.

| ID | Primärkälla | Granskat stöd |
| --- | --- | --- |
| K01 | [buildingSMART: aggregation](https://raw.githubusercontent.com/buildingSMART/IFC4.3.x-development/master/docs/schemas/core/IfcKernel/Entities/IfcRelAggregates.md) | Oordnad del–helhet. |
| K02 | [buildingSMART: nesting](https://github.com/buildingSMART/IFC4.x-development/blob/master/docs/schemas/core/IfcKernel/Entities/IfcRelNests.md) | Inordning och dokumenterad IFC4-ändring av ordning. |
| K03 | [buildingSMART: containment](https://raw.githubusercontent.com/buildingSMART/IFC4.3.x-development/master/docs/schemas/core/IfcProductExtension/Entities/IfcRelContainedInSpatialStructure.md) | Primär rumslig tillhörighet. |
| K04 | [buildingSMART: spatial reference](https://raw.githubusercontent.com/buildingSMART/IFC4.3.x-development/master/docs/schemas/core/IfcProductExtension/Entities/IfcRelReferencedInSpatialStructure.md) | Ytterligare rumsliga referenser. |
| K05 | [buildingSMART: typ/instans](https://raw.githubusercontent.com/buildingSMART/IFC4.3.x-development/master/docs/schemas/core/IfcKernel/Entities/IfcRelDefinesByType.md) | Typkoppling och överstyrning. |
| K06 | [buildingSMART: IfcWall](https://raw.githubusercontent.com/buildingSMART/IFC4.3.x-development/master/docs/schemas/shared/IfcSharedBldgElements/Entities/IfcWall.md) | Material och öppningsrepresentationer. |
| K07 | [buildingSMART: IfcRoot](https://raw.githubusercontent.com/buildingSMART/IFC4.3.x-development/master/docs/schemas/core/IfcKernel/Entities/IfcRoot.md) | Identitet och ändringsinformation. |
| K08 | [IfcOpenShell: element](https://docs.ifcopenshell.org/autoapi/ifcopenshell/util/element/index.html) | Indirekt container, material och egenskapsarv. |
| K09 | [IfcOpenShell: enheter](https://docs.ifcopenshell.org/autoapi/ifcopenshell/util/unit/index.html) | Explicit enhet och projektstandard. |
| K10 | [IfcOpenShell: klassificering](https://docs.ifcopenshell.org/autoapi/ifcopenshell/util/classification/index.html) | Referenser och arv. |
| K11 | [IfcOpenShell: system](https://docs.ifcopenshell.org/autoapi/ifcopenshell/util/system/index.html) | System, portar, anslutningar. |
| K12 | [IfcOpenShell: features](https://docs.ifcopenshell.org/autoapi/ifcopenshell/api/feature/index.html) | Semantiska öppningar och geometri. |
| K13 | [IfcOpenShell: fyllning](https://docs.ifcopenshell.org/autoapi/ifcopenshell/api/feature/add_filling/index.html) | Fyllning–öppning. |
| K14 | [IfcOpenShell: spatial reference](https://docs.ifcopenshell.org/autoapi/ifcopenshell/api/spatial/reference_structure/index.html) | Rumsliga referenser över flera nivåer. |
| K15 | [IfcOpenShell: portanslutning](https://docs.ifcopenshell.org/autoapi/ifcopenshell/api/system/connect_port/index.html) | Koppling och deklarerad riktning. |
| K16 | [IfcOpenShell: rumsgräns](https://docs.ifcopenshell.org/autoapi/ifcopenshell/api/boundary/assign_connection_geometry/index.html) | Valfri gränsgeometri. |
| K17 | [IfcOpenShell: georeferering](https://docs.ifcopenshell.org/autoapi/ifcopenshell/util/geolocation/index.html) | Koordinatomvandlingar. |
| K18 | [IfcOpenShell: geometri/placering](https://docs.ifcopenshell.org/ifcopenshell-python/geometry_creation.html) | Representation och lokalt ursprung. |
| K19 | [IfcPatch: GlobalId](https://docs.ifcopenshell.org/autoapi/ifcpatch/recipes/RegenerateGlobalIds/index.html) | Felaktiga/dubblerade ID:n. |
| K20 | [IfcDiff](https://docs.ifcopenshell.org/ifcdiff.html) | Revisionsantaganden och geometrigränser. |
| K21 | [BOT](https://w3c-lbd-cg.github.io/bot/) | Minimal byggnadstopologi; Public Draft. |
| K22 | [Brick: relationer](https://docs.brickschema.org/brick/relationships.html) | Plats, delar, funktionella samband. |
| K23 | [Brick–REC](https://docs.brickschema.org/extra/brick-rec.html) | Ändringar i 1.4/1.5. |
| K24 | [RealEstateCore](https://dev.realestatecore.io/docs/) | Entiteter och representationer. |
| K25 | [ifcOWL](https://github.com/buildingsmart-community/ifcOWL) | Schemaontologi och listade versioner. |
| K26 | [IFCtoLBD: koncept](https://github.com/jyrkioraskari/IFCtoLBD/blob/master/docs/overview.md) | Topologi, produktklasser, egenskapsnivåer. |
| K27 | [IFCtoLBD Python](https://github.com/jyrkioraskari/IFCtoLBD_Python) | Separat native implementation; inte provkörd. |
| K28 | [IFCtoLBD: profilguide](https://github.com/jyrkioraskari/IFCtoLBD/blob/master/docs/java_examples.md) | Materialprofil, varningar, geometriartefakter. |
| K29 | [IfcQuery](https://docs.ifcopenshell.org/ifcquery.html) | JSON-frågor och kontroller. |
| K30 | [ConMan2](https://github.com/seb-esser/ConMan2) | Grafbaserad revisionsprototyp. |
| K31 | [GQL4BIM, accepterad artikel](https://www.repository.cam.ac.uk/bitstreams/3d04eebd-1214-4c63-be49-31525876921c/download) | Fem modeller; särskilt §5.6 om vidare bearbetning. |
| K32 | [Teclaw m.fl., 2024](https://pure.tue.nl/ws/portalfiles/portal/341590084/1-s2.0-S147403462400418X-main.pdf) | Federation på modifierad Duplex. |
| K33 | [W3C PROV-DM](https://www.w3.org/TR/prov-dm/) | Ursprung, bearbetning och ansvar. |

**Relationer/krav/status:** D-157/D-159 → användarvald kombination → research och öppna mappningsval → senare gemensamt implementationsbeslut. R2.1–R2.3/RAG1–RAG4 preciseras genom bevarad betydelse, källa, revision och täckning utan höjd leveransstatus. Berör framtida extraktion, generationsmetadata, urval, frågemotor och källpresentation. Inga appändringar, grafgenerationer, installationsprov, app-/browsertester, AI-utvärderingar eller benchmark är genomförda. Originalinventeringen ovan är däremot nykörd.

## BIM-grafen först, D-159

**27 oktober 2026. Diskussionsfokus valt av användaren; ingen implementation.** Källa: ”skit i pdf just nu vi berhöver fokusera på graph delarna och bim modell och diksutera där”. Val/skäl: parkera PDF, dokumentmatchning och frågan om lagring av PDF-kandidater för att fördjupa själva BIM-grafen tillsammans.

Objektet som frågans fokus och byggnadens tillgängliga modellunderlag som normalt sökområde består från D-158, med möjlighet till användarens begränsning. Fortsatta öppna val gäller grafens innehåll, detaljnivå, objektidentitet mellan modeller, relationernas ursprung, lagringsmotor och AI:s arbete med grafen. Inget av detta är beslutat genom äldre byggförslag. PDF-anteckningar och tidigare användarval bevaras som bakgrund; diskussionen om kandidatlagring har inte avgjorts.

**Relationer/krav:** avgränsar den aktuella utforskningen i D-157/D-158 till BIM-modell → objekt/relationer → graf → frågekontext. Dokumentparsern är inget villkor för denna diskussion. R2.1–R2.3/RAG1–RAG4 behåller status; inga kod-, schema- eller runtimeberoenden ändras. Endast dokumentation uppdaterad; inga app- eller datakörningar.

## Objektfrågan och sökområdet, D-158

**Aktuell avgränsning:** [D-159](#bim-grafen-först-d-159) parkerar PDF-delen. Följande bevarar tidigare val och research.

**27 oktober 2026. Scenario och produktbeteende valda av användaren; inte implementerade.** Källa: användarens tre svar i den gemensamma utforskningen:

1. ”Fråga om ett objekt – hitta relevanta modeller, dokument och ärenden.”
2. ”Sök automatiskt i hela byggnadens tillgängliga underlag; jag kan begränsa vid behov.”
3. ”Visa den som ett möjligt samband i svaret, med skäl och tydlig osäkerhet”, när en PDF har samma typbeteckning men saknar bekräftad objektkoppling.

**Val och motiv:** objektet är frågans fokus. Som standard söks relevant underlag inom hela den aktuella byggnadens tillgängliga innehåll; användaren kan begränsa sökområdet. Möjliga samband får visas i svaret med skäl och osäkerhet. Det gör det möjligt att upptäcka kopplingar över filgränser utan att en obevisad matchning presenteras som bekräftad. Scenariovalet ger ett konkret arbetsmoment att pröva originalidéerna mot, inte ett generellt implementationsgodkännande.

Tre begrepp hålls isär i fortsatt design: **fokus** (objektet frågan gäller), **sökområde** (tillåtna underlag och användarens begränsning) och **relevans/belägg** (varför en uppgift kan gälla objektet). Att visa en kandidat betyder inte att publicera den som en bekräftad grafrelation. Beständig lagring av kandidatkopplingar, regler för bekräftelse, revisionsurval, konflikthantering och agenternas skrivansvar är fortfarande öppna val.

**Kodbelagt nuläge:** [freeze_scope](bim-main/backend/workspace/retrieval/scope.py) tar med `objectRef` bort andra modellfiler och behåller anteckningar som länkar exakt modellversion + objekt-ID. [rank_passages](bim-main/backend/workspace/retrieval/search.py) söker endast PDF-versioner som redan ingår i filurvalet och dessutom länkas från dessa anteckningar/ärenden. Den passerade PDF:ens indexerade text ordmatchas; det är ingen verifierad objektskoppling för varje passage. [Klientens filurval](bim-main/frontend/src/workspace/utils/chatContext.ts) erbjuder redan aktuell flik, öppna flikar, alla underlag och manuellt urval. Valt objekt och större filurval ger alltså inte dagens app hela det önskade beteendet.

**Verkligt diskussionsexempel, inte beslutat acceptansfall:** Dental Clinic har IFC-rummet **1E15 / CENTRAL MECH. RM.**, GUID `0ztdC3L1HAzhbhMHypqc7F`, och detaljritningen `V2-SD-05-MechanicalRoom1E15.pdf`. Tidigare [identitetskontroll](bim-data/research/correlated-sources/dental-clinic/ifc-identity-check.json) och [ritningsgranskning](docs/correlated-test-sources.md#konkret-identitetsbevis-och-revisionsgräns) ger ett underlag för frågan ”Vilka modeller och handlingar beskriver rummet, och vilka registrerade problem hör till det?”. Gemensam revision, automatisk länkning och motsvarande objekt i andra modeller är inte verifierade. Datakitet saknar [verkliga ärenden med verifierad modellposition](bim-data/docs/data-gaps.md); det är en provlucka, inte belägg för noll problem. AHU-1-rapporten anger ett annat rum, 2D-05, och ska inte antas gälla 1E15.

**Relationer och krav:** D-157 → valt objektscenario → sökning över modeller/dokument/ärenden → svar med källor och uttryckligen möjliga samband. Preciserar R2.1–R2.3/RAG1–RAG4 utan höjd leveransstatus. Berör framtida objekt-/filurval, retrieval, källpresentation och eventuell lagring av kopplingar. Inga schema-, paket-, tjänste- eller appändringar har gjorts; tidigare arkitekturförslag prövas fortsatt med användaren.

**Kontrollomfattning:** riktad kod- och dokumentläsning med två subagenter. Originaltolkning, hashkontroll, app-/browsertester och AI-/importkörningar är inte utförda i denna runda. Tidigare datakontroller används som historiskt underlag.

## Hela byggnaden som graf, D-154

27 oktober 2026. **Utvidgad målbild och byggförslag, inte implementerat.** Källa: användarens Langfuse-bild, väggens fönsterfråga och preciseringen ”hela byggnaden allt”. D-118:s historiska etapper nedan kvarstår som bakgrund. D-153 har tagit bort nya screenshots från vanlig klientchatt.

Målet är en gemensam byggnadsgraf med samtliga importerade disciplinmodeller, deras objekt, rum/våningar, system, dokument och ärenden. Byggnaden är grafens rot; varje objekt är en egen nod. Ingen garanti om alla verkliga byggnadsdelar följer av att alla importerade poster finns i grafen. Saknat originalinnehåll, relationer eller dokumentlänkar ska redovisas.

### Vad vi har och vad som saknas

| Del | Kodbelagt nuläge | Behöver tillkomma |
| --- | --- | --- |
| Objekt | `models/index.py:build_ifc_index` extraherar IfcProduct inklusive objekt utan mesh, typade egenskaper och enheter | Noder även för relevanta relationsmål utanför IfcProduct, stabil källidentitet och IFC-arv |
| Relationer | `containedIn`, `aggregatedIn`, `type`, `group`, `material`; målmetadata i objektets lista | Belagda kanter med relationens IFC-identitet, riktning och extraktionstäckning; öppning/fyllning saknas |
| Frågor | `retrieval/structured.py:_matches` filtrerar direktrelationer; antal/summa före källgränsen | Validerad frågeplan, startmängd, riktade flerstegsvägar, distinkta slutobjekt och kedjebevis |
| Urval | `freeze_scope` fryser filer/generationer; `objectRef` begränsar idag även beräkningens resultatobjekt | Skilj uttrycklig grafstart från slutobjekt. En vald vägg ska kunna nå sina fönster inom tillåtna generationer |
| Historik | Oföränderliga generationer, källreferenser och anteckningsrevisioner | Samma beständighet för grafen; atomisk publicering och återställning |
| Dokument/ärenden | PDF-text och egna anteckningsrevisioner samt vissa explicita objektlänkar | Gemensamma grafreferenser. Automatiska textmatchningar måste märkas som kandidater |
| Langfuse | Tid, steg, token/kostnad och tillåtna metadata; inga prompt-/svarstexter exporteras | Separata plan-/grafsteg och strukturerade antal, täckning och avvisningsorsaker |

`Input/Output: undefined` i användarens bild överensstämmer med innehållsfri export i `core/observability.py`; det bevisar inte utebliven retrieval. Den markerade generationen har tid/token/kostnad. Exakt orsak till eventuellt saknade retrieval-/tool-steg kräver aktuellt trace-ID och körande serverversion; ingen fjärrtrace har lästs i denna undersökning.

### Datamodell och första genomförande

1. **Inventera och lås facit.** Läs verkliga IFC-original och lista objekt, relationstyper och luckor. Dental ARC:s fönsterkedja är första regression, inte hela funktionens omfattning. Lägg till annan byggnad och relationer till system, våning och ärenden.
2. **Bygg generationsbunden grafprojektion.** Noder identifieras med byggnad, filversion, generation och källans IFC-identitet; använd lokal STEP-identitet där GlobalId saknas och redovisa dubbletter. Kanter bevarar källrelation och riktning. Typade egenskaper kan stanna som egenskaper; tessellerad geometri behöver inte bli grafnoder. Original och mesh behålls.
3. **Börja med belagda relationsfamiljer.** Rumslig struktur, aggregation/nesting, typ, grupp/system, material och `IfcRelVoidsElement`/`IfcRelFillsElement`. Portar, anslutningar och rumsgränser följer med egna täckningsprov. IFC-härledd relation, geometriskt beräknat samband och AI-föreslagen länk måste ha olika proveniens. En gemensam graf får inte slå samman discipliner/revisioner efter namn eller GUID ensam.
4. **Kör typade frågor på servern.** Planen anger tillåtet filurval, startobjekt/filter, relationer/riktning, slutklass och operation. AI får föreslå planen; servern validerar och räknar. Ingen fri genererad SQL/Cypher. För väggfrågan följs vägg → öppning → fönster och unika fönster räknas före utdragsgränsen. Spara relationernas kedjor tillsammans med antal, revision och täckning. För allmänt fönsterantal räcker klassinventeringen; den behöver inte gå via väggar.
5. **Publicera och uppgradera index säkert.** Befintliga generationer saknar kanterna och behöver ny extraktion. `cli/index_models.py:_state` hoppar idag över allt som redan har `semanticIndex`; kommandot måste kunna upptäcka äldre kapabiliteter och publicera en ny generation. Skriv inte över historiska index eller gamla svar. Saknad relationskapabilitet får inte ge noll fönster.
6. **Koppla chatt, underlag och spårning.** Visa beräknad objektmängd och belägg i befintliga käll-/granskningsflöden. Rapportera komplett/partiellt/okänt relativt källorna, avkortning och saknade länkar. En komplett extraktion bevisar inte att IFC-författaren har modellerat alla verkliga samband. Återanvänd PDF-sökningen för textbelägg; grafen ersätter inte dokumentläsning eller geometrisk analys.

### Lagringsval

Rekommendation för första leveransen: bygg grafkontrakt och avgränsad traversal på befintliga generationsdata med IfcOpenShell/Python. Det räcker funktionellt för tvåstegskedjan och kräver ingen ny tjänst. Detta är ett förslag, inte ett genomfört lagringsbeslut eller prestandalöfte.

Neo4j kan förenkla mönsterfrågor över många relationsfamiljer; [Cyphers MATCH](https://neo4j.com/docs/cypher-manual/current/clauses/match/) stöder sådana kedjor. Mät aktuell projektion mot en grafdatabas på stora modeller, upprepade frågor och samtidig last innan slutligt val. Ny tjänst innebär import/synkronisering, drift, backup, index och samma versions-/åtkomstregler. Den skapar inte saknade IFC-relationer och löser inte frågetolkningen. En gemensam byggnadsgraf är därför målet oavsett lagringsmotor. Ingen Neo4j-installation är gjord.

### Konkret plan för grafdatabas

Förtydligad genom D-155: grafdatabasen är ett planerat teknikprov, inte dagens lagring eller ett slutligt produktval. Neo4j är jämförelsekandidat. Nuvarande relationsmetadata ligger i modellmanifestets `semanticIndex`; någon separat byggnadsgraf finns inte.

| Arbete | Leverans och klart-kriterium |
| --- | --- |
| Gemensamt kontrakt | Byggnad → källrevision/generation → objekt, rum/våningar, system samt dokumentdelar och ärenderevisioner. Proveniens och täckning på noder/kanter; samma frågeplan kan köras mot båda lagringsvarianterna. |
| Import och index | Generationsbundna identiteter och unika nycklar, index för byggnad/generation/objekt och stödda urvalsattribut. Relationernas käll-ID sparas. Upprepad import ger inga dubbletter. |
| Synkronisering | Bygg ny projektion separat, validera, publicera sedan dess generationsreferens. Om databas och graf är separata behövs beständig kö/outbox och idempotent konsument; ingen låtsad atomisk transaktion mellan tjänster. Läs bara färdig projektion för exakt fryst generation. Fel behåller senaste godkända generation och synlig felstatus. |
| Frågor | Servern kompilerar validerade operationer till parameteriserade, tillåtna frågor. Byggnad och generation begränsar alla start-/slutnoder och kanter. Tids-/arbetsgränser, distinkta resultat och komplett/partiellt/okänt ingår. |
| Jämförelse | Samma frysta facit och urval mot lokal projektion och Neo4j: exakt resultat/kedja, importtid, lagring/minne, p50/p95-frågetid och samtidig last. Prestanda- och kostnadsgränser bestäms före provet. Välj motor först efter dokumenterat resultat. |
| Drift | Autentisering, tjänsteåtkomst, versionskompatibilitet, övervakning, återförsök och återställningsprov. Backup måste bevara original, revisionsdata och möjlighet att återbygga samma grafgeneration. Pilot på isolerad byggnad före bred omindexering. |

Grafen blir den gemensamma läsmodellen för samband. Originalfiler och oföränderliga källrevisioner förblir belägg; en AI-genererad kant får inte ersätta dem som facit. [Ursprungliga idéanteckningar](#ursprungliga-idéanteckningar) innehåller vidare idéer om kontext, påverkan och agentroller. Dessa behöver egna kontrakt och verifiering; denna plan installerar ingen agentorkestrering eller obegränsad grafvandring.

[IfcOpenShells dokumentation om öppningar](https://docs.ifcopenshell.org/autoapi/ifcopenshell/api/feature/add_feature/index.html) beskriver semantiska öppningar och IfcRelVoidsElement. [buildingSMARTs IfcElement](https://standards.buildingsmart.org/IFC/RELEASE/IFC4/FINAL/HTML/schema/ifcproductextension/lexical/ifcelement.htm) beskriver fyllningsrelationen. Befintligt lokalt IfcOpenShell kunde läsa båda relationstyperna i originalprovet.

Godkänt först när frysta original ger rätt distinkta antal och kedjor, äldre generationer förblir öppningsbara, inget urval breddas, ofullständigt index inte blir säker nolla och flera discipliner inte dubbelräknas som en fysisk byggnad. Lägg även regressionsfall för dörrfyllning, tom öppning, saknad startvägg, dubblettvägar, trasiga referenser, serveravbrott och otillåten AI-plan. Separat verifiering krävs för naturliga omskrivningar i riktig chatt och levererade plan-/grafsteg i Langfuse. [Faktiska undersökningsprov](#verifiering-d-154).

## LlamaParse för dokument, D-155

27 oktober 2026. **Inlagt i byggplanen på användarens begäran; inte integrerat eller provkört.** IfcOpenShell läser fortsatt IFC-objekt, egenskaper, enheter och relationer. LlamaParse förbereder dokumentunderlag till sökning, grafkoppling och analys. Parsning i sig utför inte en verifierad BIM-kontroll.

### Nuläge och luckor

`documents/pdf_extract.py` använder PyMuPDF för sidtext och Tesseract-OCR på helt textsaknade sidor. Text delas i sidbundna utdrag; strukturerade tabellceller och figurer indexeras inte som egna enheter. Bildtext på en sida som redan har text kan missas. LlamaParse fanns i äldre appkod men används inte av workspace. Dokument–objektmatchning, bredare grafkoppling och LlamaParse-jobb återstår.

| Underlag eller uppgift | Planerad behandling |
| --- | --- |
| IFC och geometriska modellkontroller | Befintlig IfcOpenShell-/geometrikedja, utökad enligt D-154. |
| Beskrivningar, besiktningsrapporter och produktblad | Prova LlamaParse som valbar parser; bevara rubriker, stycken, fysisk sida och position. |
| Fönster-/dörrförteckningar och kravtabeller | Spara tabell, rad/cell, värde, enhet, rubriksammanhang och källposition; jämför med manuellt granskat facit. |
| Skannade eller blandade dokument/ritningar | Prova OCR, layout och bildregioner. Semantisk symboltolkning, geometri och exakta mängder behöver separata kontroller. |
| Uppgifter till byggnadsgrafen | Matcha dokumentets beteckningar mot frysta objekt-/typ-/systemidentiteter. Spara kandidat, verifierad eller avvisad koppling med metod och belägg. |
| Analys | Regler/beräkningar jämför matchade dokumentuppgifter mot IFC; AI förklarar belagda resultat och luckor. Saknad modelluppgift är inte automatiskt ett fysiskt fel. |

### Införande och beroenden

1. **Lås dokumentfacit.** Välj sammanhörande IFC och handlingar: minst en förteckning, rapport och skannad/blandad sida. Märk korrekta värden, enheter, sidor och objektreferenser separat från sökindexet.
2. **Lägg parseradapter i dokumentjobben.** Befintlig lokal väg finns kvar. Konfigurera LlamaParse på servern för uttryckligt valt underlag; inga nycklar i klienten. Före liveprov ange dokumenturval, tjänsteregion och kostnadsram. Ingen uppladdning följer av denna planändring.
3. **Normalisera resultatet.** Spara text, tabellrader/celler och relevanta figurer som källbundna dokumentdelar. Bevara originalhash, parser-/inställningsversion, fysisk sida, extraktionsfel och oföränderlig generation. Ladda hem bildartefakter till eget befintligt bloblager; tillfälliga leverantörslänkar får inte bli beständiga källor.
4. **Verifiera källpositioner.** Mappa leverantörens koordinater till appens oroterade PDF-punkter med kontroller för rotation/CropBox. Flerbladstabeller ska bevara varje rads verkliga ursprungssida, inte bara den sammanslagna tabellens första sida. Saknad positionssäkerhet redovisas.
5. **Indexera och länka.** Behåll sammanhang vid chunkning av tabeller. Sökning får textbelägg; grafen får dokumentdelar och explicita matchningar till modell/ärende. Namnlikhet ensam verifierar ingen identitet. Frys både dokument- och modellgeneration för varje koppling; ny revision får inte tyst ändra tidigare länkar.
6. **Gör analysen användbar.** Första dokument–modell-fallet: jämför fönsterförteckningens beteckning, mått och brandklass mot identifierade IFC-fönster/typer. Skilj överensstämmelse, avvikande värde, saknad uppgift och oklar matchning. Visa dokumentrad och modellobjekt som belägg.
7. **Jämför före bred aktivering.** Kör samma original med PyMuPDF/OCR respektive LlamaParse. Mät rätt värden/enheter, tabellstruktur, sid-/positionsriktighet, dokument–objektmatchning, missar/falska träffar, tid och faktisk kostnad. Fördefiniera acceptansgränser; ingen kvalitetsvinst är uppmätt ännu. Prova timeout, återförsök, avbrott och gammal generations sena jobb före pilot.

Parserprovet kan göras parallellt med grafextraktionen. Verifierade dokument–objektfrågor kräver däremot både stabilt graf-/källkontrakt och rätt dokumentextraktion. LlamaParse, embeddings, grafdatabas och AI-analys utvärderas som separata delar; en parserintegration kräver inte att hela sökningen flyttas till en extern indexeringstjänst.

Föreslagna nya Langfuse-mått: parsersteg, valda/behandlade/misslyckade sidor, tabellantal, matchningsstatus, tid och känd leverantörskostnad. Innehållsfri export består; rå dokumenttext, tabeller och bilder börjar inte exporteras genom detta förslag.

Officiella källor kontrollerade 27 oktober 2026: [tabellformat](https://developers.llamaindex.ai/llamaparse/parse/features/tables/), [layout och positioner](https://developers.llamaindex.ai/llamaparse/parse/features/layout-and-bounding-boxes/), [figurer och bildartefakter](https://developers.llamaindex.ai/llamaparse/parse/features/charts-and-figures/). Dokumenterade produktfunktioner är inte verifierad kvalitet på våra byggnadshandlingar. [Beroenden](#beroenden-d-155), [kravspårning](#kravspårning-d-155), [kontrollstatus](#verifiering-d-155).


## Beslut, beroenden och kontroller

### Samlad fil, D-156

27 oktober 2026, genomfört. Källa: användarens precisering att allt om grafen ska finnas i en enda fil, exempelvis `graphdatabase`. Beslut/skäl: denna fil äger hela planeringen för grafdatabas och tillhörande dokumentkedja, så nuläge och nästa steg inte sprids mellan guider. D-154/D-155, deras underlag och tidigare förundersökning är flyttade hit. Övriga guider behåller endast hänvisningar för dessa tillägg. Ingen appfunktion eller tekniskt motorval ändras.

Kontroll: 65 lokala länkar/ankare i den samlade planen och inkommande hänvisningar godkända; `git diff --check` godkänd. Endast dokument flyttade/uppdaterade, inga apptester eller externa anrop körda.

### Beslut D-154

**D-154 — Hela importerade byggnaden som graf; fönsterkedjan som första kontroll.**

- Datum/status: 27 oktober 2026. Användarens omfattning dokumenterad; arkitektur/byggordning föreslagen, ingen appimplementation.
- Källa: användarens Langfuse-skärmbild, önskan att implementera vägg → öppning → fönster samt preciseringen ”hela byggnaden allt”.
- Val/skäl: målbilden omfattar modeller, objekt, system, dokument och ärenden med källbundna revisioner. Originalprov visar att befintlig extraktion tappar tillgängliga relationskedjor; bättre textsökning ensam löser inte det.
- Föreslagen start: grafprojektion och validerad traversal på befintligt lager. Grafdatabas jämförs vid uppmätt behov; Neo4j är inte valt eller installerat. Bevara källproveniens, okänd täckning och fysisk identitet över discipliner som separata frågor.
- Relationer/beroenden: utvidgar D-118/P1–P4 och D-153:s fortsatt arbete; kräver extractor, indexuppgradering, urvalskontrakt, frågerouting, kedjekällor och spårning. [Byggförslag](#hela-byggnaden-som-graf-d-154), [beroenden](#beroenden-d-154), [krav](#kravspårning-d-154), [prov](#verifiering-d-154).

### Beroenden D-154

Föreslagen kedja: IFC-original → `models/index.py` → oföränderlig grafgeneration → `retrieval/scope.py` och validerad relationsfråga → `chat/tools.py`/`workflow.py` → källor och `core/observability.py`. `core/schemas.py`, källkontrakt och klientens objekturval behöver skilja grafstart från resultatfilter. `cli/index_models.py` behöver kunna uppgradera redan indexerade modeller; dagens kontroll hoppar över dem. PDF/anteckningsrevisioner länkas med egna befintliga identiteter. Inga nya paket, tjänster eller migrationer har införts. [Omfattning och lagringsval](#hela-byggnaden-som-graf-d-154).

### Kravspårning D-154

Användarens ”hela byggnaden” och väggens fönsterfråga → föreslagen generationsbunden graf, validerad frågeplan och kedjeberäkning. Preciserar R2.1–R2.3/RAG1–RAG4 utan höjd leveransstatus. Första facit: fönster via vägg/öppning; därefter system, våning, dokument och ärenden. Antal, relationstäckning, historik och scope måste provas separat. [Byggordning och godkänt-kriterier](#hela-byggnaden-som-graf-d-154), [genomförd förundersökning](#verifiering-d-154).

### Verifiering D-154

27 oktober 2026. Read-only kontroll med befintlig backend-venv/IfcOpenShell, `PYTHON_DOTENV_DISABLED=1`, utan appdatabas eller nätverksanrop till AI/Langfuse.

- Original: `bim-data/raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/dental_clinic/arc.ifc`, IFC2X3. 58 IfcWindow, 403 IfcRelVoidsElement och 302 IfcRelFillsElement. Traversal från IfcWall genom RelatedOpeningElement/HasFillings nådde 58 distinkta fönster från 16 väggar, 58 kedjor. Gäller denna fil, inte användarens valda vägg eller hela projektet.
- Originalets SHA-256: `b90fe57b8aa9329d762a564770e697d4f7357677484e3a78ede4ab6d2163c0c0`.
- Isolerad IFC4-fixtur i minnet: en vägg, öppning och ett fönster, med båda riktiga IFC-relationerna. Nuvarande `build_ifc_index` gav alla tre objekten men tomma relationslistor för samtliga. Luckan reproducerad; ingen ändring av extraktorn.
- Kodgranskat: direktfilter i `structured._matches`, bindande `objectRef` i scope/execute, fem tillåtna relationsslag i API, indexkommandots `already-indexed` och innehållsfri Langfuse-export. Skärmbildens exakta fjärrtrace och körande serverversion är inte kontrollerade.
- Ingen implementation, omindexering, serveromstart, grafdatabas, benchmark, live-AI eller nya app-/browsertester. [Föreslagen leverans och acceptansprov](#hela-byggnaden-som-graf-d-154).

### Beslut D-155

**D-155 — Planera LlamaParse för dokument och konkretisera grafdatabasprovet.**

- Datum/status: 27 oktober 2026, dokumentationsändring genomförd; funktionerna är planerade. Källa: användarens begäran att skriva in LlamaParse för docs och samla grafdatabasplanen med vad som finns/saknas.
- Val/skäl: IfcOpenShell äger IFC-extraktion. LlamaParse provas för dokumenttext, tabeller/layout och bildregioner, där dagens text-/OCR-väg har luckor. Matchning och analys byggs ovanpå källbundna resultat; parsern blir inte IFC-facit.
- Grafval: bevara D-154:s byggnadsgraf och komplettera med konkret Neo4j-jämförelse, import/synkronisering, frågebegränsningar och driftprov. Ingen grafmotor slutligt vald. Bred aktivering förutsätter uppmätt nytta på frysta facitfall.
- Omfattning: inga paket, nycklar, externa uppladdningar, appändringar eller indexgenerationer tillkommer här. Befintliga original och revisioner förblir belägg. [Plan](#llamaparse-för-dokument-d-155), [beroenden](#beroenden-d-155), [krav](#kravspårning-d-155), [kontroller](#verifiering-d-155).

### Beroenden D-155

Planerad dokumentkedja: befintliga dokument-/indexjobb → valbar LlamaParse-adapter → normalisering av text/tabell/figur och PDF-koordinater → generationsbundet bloblager/sökindex → dokument–objektmatchning → byggnadsgraf → analys/källöppning. Berör `documents/pdf_extract.py`, `cli/processing.py`, jobbhanterare/kö, generations-/källkontrakt, retrieval och observability. Paket/API-version väljs vid implementation; inga beroenden är tillagda.

Planerat grafdatabasprov tillför en alternativ projektion bakom samma validerade frågekontrakt. Om separat tjänst väljs behövs beständig synkronisering, idempotens, färdigmarkering per generation, åtkomstkontroll och backup/återbyggnad. Dokumentparserprovet kan köras utan grafdatabas; korsfrågor kräver stabila identiteter och verifierade länkar. [Samlad plan](#konkret-plan-för-grafdatabas).

### Kravspårning D-155

Användarens planeringsbegäran → [D-155:s dokumentkedja](#llamaparse-för-dokument-d-155) och [grafdatabasprov](#konkret-plan-för-grafdatabas). Preciserar R2.1–R2.3/RAG1–RAG4: källbundna dokumentdelar, tabellvärden, verifierade modellkopplingar och samma scope/revisioner över grafmotorer. Planerade acceptansprov omfattar värden/enheter, sidpositioner, tvetydig matchning, generationshistorik, idempotens och prestanda/kostnad. Ingen kravstatus höjs genom dokumentationen. [Kontrollstatus](#verifiering-d-155).

### Verifiering D-155

27 oktober 2026. Dokumentationsändring: samlad nuläges-/luckbeskrivning, LlamaParse-etapp och konkret grafdatabasprov. Underlag: tidigare kodläsning av `documents/pdf_extract.py`, D-154:s IFC-prov och LlamaParses officiella tabell-/layout-/figurguider. Leverantörsbeskrivningar är inte körbevis på våra handlingar.

Godkänt: 17 lokala länkar/ankare i aktuella planavsnitt och D-155-tillägg samt `git diff --check`. Inga appändringar; app-/browsertester, LlamaParse-anrop, grafbenchmark och ny omindexering kördes inte för denna planändring. Idéanteckningarna från `graph.md` återges nedan; ursprungsfilen är nu en hänvisning. [Plan och framtida acceptansprov](#llamaparse-för-dokument-d-155).

## Ursprungliga idéanteckningar

Flyttade oförändrade från `graph.md`. Öppna idéer, inte implementerade funktioner eller slutliga teknikbeslut.

```text
vi behöver mapa allt så allt är indexbart


hur söker - hur identiferar vi contexten/ vad är releveant

kan man kopla problem på ett sätt här t.ex detta rör är sönder kan har det för påverkan 

-stämmer plannlösningen med modell om inte vad är skillnaden,

fråga om object 

koplingar mellan bim pdf och andra saker

går det använad paracella processer med ai som har olika roller så det inte heller överlapar så som crawlar graphen en som ge svaret eller ddu hänger så feedar man bara allt relvant till ai för att bevera contxten men det kräver flera kordinators på olika levervar - en som integerar information till rätt plats och en som sköter hand off till chatt ai

graph database som source of truth sen behöver vi skapa till context som lätt att söka igenom

det man kan göra att kan man assgina agenter till folders eller visa specfika områden det förstår jätte bra för att limit scope
sen kan man break down själva scopen distrubera det structuren som är anchord on the graph
dedicated steps för syncozation så det gör flera saker automatiskt är självklart så vi behhöver desgina piplinene

scm for progress så olika stages i varje box har vi egna agent workstream
```

## Ursprunglig förundersökning, D-118

23 oktober 2026. Förundersökning med tre subagenter; användaren valde **förundersökning och konkret byggplan**. Ingen appkod, driftkonfiguration eller indexering ändrades då. Etapperna nedan bevarar ursprungsplanen; D-154/D-155 ovan preciserar nuvarande målbild och återstående arbete.

## Aktuell rättning, D-152

26 oktober 2026: [RAG-fortsättningen](docs/backend.md#rag-vid-obesvarad-modellfråga-d-152) tar bort stoppet före AI för okända antalfrågor. Befintlig lexikal PDF-/IFC-/anteckningssökning och fryst bild används; inget statiskt exempel på enklare frågor visas. Detta genomför inte P0–P4 eller en separat grafdatabas. Nedanstående reproduktion och D-139-bedömning beskriver läget före D-152.

## Bedömning

### Separat bedömning efter U05, D-139

26 oktober 2026: [U05-rättningen](docs/backend.md#chattrouting-d-139) löser dubblering och tappade text-/bilddelar i befintlig routing. Den gör inte ”delar i elmodellen” till ett definierat komponentantal. Originalfrasen och ”Hur många objekt finns i elmodellen?” ger fortsatt `unsupported` med `value=None`.

Rekommendation: inför inte P1 som del av denna buggfix. P0:s frysta facit, validerat disciplinurval och IFC-härledd skillnad mellan IfcProduct/IfcElement behövs före ny frågetolkning. Servern måste fortfarande avvisa okända filter och bevara explicit scope. GraphRAG behövs inte för dubbleringsrättningen. P0–P4 nedan förblir plan; D-137 har ersatt det historiska förslaget om valbart sources-läge med alltid aktiv AI och bevarat källskydd.

### Ursprunglig inriktning

Börja med en validerad frågeplan och tydligt beräkningsurval. Bygg sedan GraphRAG på befintliga IFC-relationer för frågor som går mellan system, komponenter, dokument och ärenden. En grafmotor ensam löser inte den stoppade antalfrågan.

| Del | Aktuellt beteende | Föreslagen roll |
| --- | --- | --- |
| Frågetolkning | Strikta svenska helfraser; okänd antalfråga stoppas | Språkmodell föreslår typad plan; server validerar mot tillåtna verktyg och verkliga källor |
| IFC-index | IfcProduct, egenskaper, enheter och vissa relationer; exakta beräkningar före källgräns | Fortsatt facit för indexerade mängder; separat definition för komponenter |
| LlamaParse | Fanns i äldre backend före D-119, används inte i nuvarande workspace | Valfri parseradapter för dokument som behöver bättre tabell-/bildextraktion |
| Langfuse | Spårning, token/kostnad och manuellt granskade kvalitetspoäng | Mäta planerare, retrieval, graf och svar var för sig |
| GraphRAG | Ingen generell graftraversering eller gemensam dokument–objektgraf | Hämta belagda relationskedjor till svar och källhänvisningar |
| Bifogad bild | Beständig bildkälla; beräkningsgrenen kan svara utan AI | Visuell delfråga får egen behandling; antal hämtas ur IFC |

## Reproducerat fel

Frågan `hur många delar har alla el sektion totlat` ger precis den rapporterade förtydligandetexten i `infer_query`. Även `Hur många objekt finns i elmodellen?` stoppas. `Hur många objekt finns?` och `Hur många dörrar finns?` känns igen.

1. [structured_search.py](bim-main/backend/workspace/retrieval/structured.py), `infer_query`: liten substantivtabell och helmatchning; saknar fri ordföljd och disciplinurval.
2. [search.py](bim-main/backend/workspace/retrieval/search.py), `rank_frozen`: okänd antalfråga blir ett beräkningsresultat med `unsupported`. `freeze_scope` kopierar inte dokumentets `discipline`.
3. [api/chat.py](bim-main/backend/workspace/api/chat.py), `generate`: beräkningsresultatet besvaras före AI-grenen. Bilden finns bland källorna men skickas inte till modellen i denna väg. Därav endast bildkälla och etiketten Modellberäkning.
4. [visualContext.ts](bim-main/frontend/src/workspace/utils/visualContext.ts), `objectRefForQuestion`: separat språkregel kan behålla ett tidigare klickat objekt för samma fråga. Skärmbilden bevisar inte att ett sådant objekt var valt.

Tomma listpunkter i inklistrad text har inte reproducerats. ChatPanel har text/fallback för varje underlagsrad; skärmbilden visar hopfällda detaljer. Kontrollera i browser före eventuell UI-fix.

## Kontrollerat original och betydelsen av ”delar”

`Clinic_Electrical.ifc`, buildingSMART-revision `7ddf57a201f88a0c213d5322b02ed15e94a60a40`, öppnades direkt med IfcOpenShell. SHA-256: `70c436de1f1e8a860acfba61b68da1c9243d18dcbbddb98b88b550a642d95d32`.

| Inventering | Antal |
| --- | ---: |
| IfcElement, inklusive 29 generiska IfcBuildingElementProxy | 2 118 |
| IfcSpace | 266 |
| IfcSite + IfcBuilding + IfcBuildingStorey | 5 |
| Alla IfcProduct | 2 389 |

Detta är antal poster i originalet, inte verifierat antal fysiska elinstallationer. Nuvarande generella objekträkning omfattar IfcProduct. Föreslagen etikett för `delar/komponenter`: **modellkomponenter (IfcElement)**, med definition och faktiskt filurval synligt. Proxyobjekt kan behöva separat klassificering vid en mer specifik fråga om elutrustning. [Originalets proveniens och klasser](bim-data/reports/dental-mep-recovery.json), [tidigare index/API-kontroll](bim-data/reports/all-index-verification.json).

Ett önskat svar för den avgränsningen: ”Elmodellen innehåller 2 118 modellkomponenter. Rum och våningsposter är inte medräknade.” Lägg till revisionskälla. Om frågan avser ett namngivet system, snitt eller område som inte kan identifieras: fråga efter just den avgränsningen.

## Artikeln och teknikvalet

[Den länkade artikeln](https://medium.com/@ion.stefanache0/local-multimodal-graphrag-under-ubuntu-24-04-lts-using-my-modest-hobby-gpu-nvidia-rtx-4060-8gb-vram-9eb664a29c26) visar ett experiment med PDF-standarder, LlamaParse i molnet, lokal LLM och LlamaIndex PropertyGraph. Bilder knyts till sidor; den visade frågekoden söker textgraf och visar tillhörande bilder. Det demonstrerar inte exakt inventering av IFC eller verifierad geometri. Artikeln är jämförelseunderlag, inte installationsinstruktion för detta repo.

[LlamaIndex PropertyGraph](https://developers.llamaindex.ai/python/framework/module_guides/indexing/lpg_index_guide/) stöder egna noder/relationer, befintliga grafer, schemastyrd extraktion och flera retrievers. Det är en möjlig senare adapter. [Microsoft GraphRAG Local Search](https://microsoft.github.io/graphrag/query/local_search/) kombinerar grafrelationer och dokumenttext; [Global Search](https://microsoft.github.io/graphrag/query/global_search/) sammanfattar tematiska kluster. Bedömning för denna app: relevanta principer för sambandsfrågor, men prioriterade utdrag och LLM-extraherade tripplar ska inte vara antalsfacit.

Första grafprovet återanvänder IFC-index och befintligt lager. Separat Neo4j, Microsofts fulla pipeline, lokal GPU-stack och LangGraph är inte krav. Välj nytt paket eller grafdatabas först när provet visar ett konkret behov av dess funktioner eller prestanda.

## Föreslagen datakedja

```mermaid
flowchart LR
  A[Fråga och frysta källor] --> B[Typad frågeplan]
  B --> C[Servervalidering och urval]
  C --> D[IFC-beräkning]
  C --> E[Relationssökning]
  C --> F[Dokument och bild]
  D --> G[Svar med revisioner och täckning]
  E --> G
  F --> G
  C --> H[Langfuse-mått]
  G --> H
```

### P0 — Facit och fryst regressionspaket

- Spara separat facit från IFC-original, källhashar och revisions-ID. Utgå från Dental El/V/VS, därefter minst en annan byggnad. Återanvänd [testplanen för sammanhörande underlag](docs/cross-document-test-plan.md).
- Minst 30 fall: tio antal/urval, tio relationsfrågor, fem dokument-/bildfrågor och fem tvetydiga eller otillåtna avgränsningar. Inkludera originalfrasen, stavfel, omskrivningar och korrekt formulerad elmodellfråga.
- Kör dagens flöde som baslinje. Håll utvärderingsfall skilda från exemplen som används för att bygga planeraren. Spara förväntad plan, svarsdefinition och källor; ett tidigare AI-svar är inte facit.

### P1 — Frågeplan och användbart antalssvar

- Behåll säkra deterministiska snabbvägar. För övriga frågor i AI-läge: högst ett inledande planeringsanrop som returnerar ett validerat schema, inte fri SQL/Python eller egna verktygsnamn. Sources-läget fungerar fortsatt lokalt med riktat förtydligande när det behövs.
- Planen anger operation, objektdefinition (`products` eller `elements`), kandidatfiler/disciplin, typ/våning/system/egenskap samt eventuell separat bild- eller textfråga. Ge planeraren ett kompakt register över tillåtna källor och egenskaper; hämta inte hela IFC-filen till prompten.
- Servern kontrollerar referenser mot det frysta användarurvalet, verifierar egenskap/enhet och avvisar okända filter. Metadata och återhämtad text behandlas som data. En ofullständig plan får inte bli en bredare totalberäkning.
- Frys disciplin och använd definitionen `E` för el i det registrerade underlaget. Saknad disciplin får inte ersättas av gissning från ett filnamn utan synlig, kontrollerad upplösning. Flera E-filer ger resultat per revision och tydligt beskriven eventuell summa; ingen fysisk deduplicering utifrån GUID ensam.
- Lägg till en IFC-härledd kategori för IfcElement i ny semantisk generation. Gissa inte arv genom en lista med klassnamn. Äldre generationer utan kategorin får uttalad begränsning eller kräver ny indexering; tidigare citationer bevaras.
- Separera valt objekt som visuell kontext från uttryckligt beräkningsfilter. Ta bort behovet av två växande, oberoende språkregler i frontend/backend. Befintligt explicit API-`objectRef` ska fortsatt vara bindande; kontraktsändringen behöver kompatibilitetsprov.
- Bildens källurval kan vara större än beräkningens delurval. Bevara bildens originalproveniens, visa beräkningens E-urval separat och bredda aldrig utanför användarens filer. Blandade frågor besvarar både beräkningen och kvarvarande bildfråga.
- Fel ska säga vad som saknas, exempelvis ”Vilken sektion menar du?”. Visa bildkälla som bild och modellkälla som beräkningsunderlag; en sparad bild får inte antyda utförd bildanalys.

Berör: schemas, search, structured_search, chat_tools, chat_evidence, main, model_index, visualContext, ChatPanel och gemensamma typer. Godkänt när originalfrågan ger ett tydligt E-urval med definierat komponentantal, eller ett specifikt förtydligande vid verkligt oidentifierbar sektion. Alla entydiga facitfrågor ska ge exakt antal och rätt källrevision.

### P2 — BIM-graf från belagda relationer

- Bygg grafprojektion från befintlig containment, aggregation, typ, grupp/system och material. Skapa även identifierbara mål för relationer vars mål inte är IfcProduct, exempelvis system. Noder och kanter binds till filversion + generation + IFC-ID samt källa.
- Ärenden och anteckningar använder sin egen identitet: byggnad + entityId + entityRevision. Frys även includeNotes/noteScope. Grafkanter ska peka på den sparade revisionen; senare redigering/radering får inte ändra tidigare svar eller återinföra uteslutna ärenden.
- Börja med typade, avgränsade sökvägar på högst två relationssteg. Bevara relationens riktning och redovisa nådd resultat-/arbetsgräns. En avkortad relationssökning får inte beskrivas som komplett total.
- Prova ”vilka komponenter tillhör system X?” och ”vilka ärenden gäller dessa komponenter?”. Använd explicita IFC-grupper och befintliga ärendekällor; systemtillhörighet bevisar inte fysisk anslutning eller flödesriktning.
- Port-/anslutningsgraf blir ett separat tillägg när verkliga frågor kräver den. Samma våningsnamn, position eller GUID i olika filer skapar ingen automatisk identitet.
- Första försöket kan bygga grafen från den frysta indexinformationen utan ny tjänst. Mät minne och tid på större befintliga modeller innan lagringsval. Beständig grafprojektion ska publiceras atomiskt med generationen och omfattas av backup/restore.

Berör: model_index och ny liten relationsmodul, search/chat_tools, worker vid beständig projektion. Godkänt när minst en förhandsvald flerstegsfråga som baslinjen missar får komplett, kontrollerad relationskedja och klickbara källor utan regression i P1.

### P3 — Dokumentkopplingar och valfri LlamaParse-adapter

Preciserad genom [D-155:s dokumentplan](#llamaparse-för-dokument-d-155): nuläge, tabell-/positionskontrakt, matchning till graf och parserjämförelse. Status är fortsatt planerad.

- Börja med befintliga sid-/objekt-/ärendekällor och IFC-systemrelationer där de finns. Generella dokument–systemlänkar tillkommer i denna etapp. Textmatchning eller AI-extraktion skapar kandidatlänkar, inte verifierad identitet. Spara metod, textbelägg, sida, generation och status på varje länk. Namnlikhet ensam räcker inte för att koppla olika modeller/revisioner.
- Integrera LlamaParse i workspace endast som valbar parseradapter för utpekade dokument. Bevara originalhash, fysisk sida, koordinatkontrakt, parserkonfiguration, extraktionsluckor och oföränderliga generationer. Befintlig PyMuPDF/OCR-väg ska fungera utan tjänsten.
- Verifiera sid-/koordinatmappning före publicering. Återanvänd jobbens lease/återförsök och atomiska publicering; säkra idempotens så återförsök inte publicerar dubbla generationer. Felaktig mappning får inte skapa klickbara positioner som ser verifierade ut.
- Prova tabeller och bildregioner mot nuvarande parser på samma original före bred omindexering. Artikelns LlamaParse-steg skickar dokument till molntjänst; välj aktivering och dokumenturval uttryckligt i implementationen.
- Kombinera grafträffar med dokumentpassager och vid behov hybrid textsökning. Lägg till embeddings endast om den separata retrieval-utvärderingen visar bättre beläggstäckning. LLM-genererade kanter hålls åtskilda från IFC-fakta och bekräftade manuella länkar.

Berör: pdf_extract/processing/worker, generationsmetadata, sökning och källöppning. Kräver först verifierade sammanhörande handlingar; denna förundersökning bevisar ingen viss PDF–IFC-relation.

### P4 — Utvärdering och införande

- Återkör frysta fall med baslinje, P1 och P1+graf; parser/hybrid tillkommer som separata varianter. Granska plan, källurval, belägg och svar var för sig.
- Hårda grindar: alla entydiga antal/urval korrekta, noll källor utanför valt scope, bevarad historik och inga säkra totalsvar från ofullständigt underlag. Grafen måste förbättra de förhandsvalda sambandsfrågorna med kontrollerbara källkedjor.
- Mät p50/p95-tid, anrop, token/kostnad när uppgiften finns, förtydliganden och granskat källstöd. Lägg plan-/grafsteg i befintlig RequestTrace; bevara Langfuses nuvarande datagräns utan råa promptar, dokument och bilder.
- Fastställ accepterad svarstid och kostnad per frågetyp utifrån P0 innan pilot. Gränser är ännu inte beslutade; utvärderingen ska visa både kvalitetsvinst och merkostnad, inte anta att fler steg är bättre.
- Kör riktade backendprov, frontendtest/typkontroll/bygge och isolerat browserprov enligt [utvecklingsguiden](docs/development.md). Prov måste täcka tomt urval, flera discipliner, gammalt klickat objekt, flera generationer, felaktig plan, providerfel, blandad fråga och separat bild-/beräkningsurval.
- Inför etapper separat. Behåll befintlig beräkningsväg och möjlighet att stänga av ny planerare/graf. Rapportera ny indexering, datamigrering och extern aktivering som egna genomförda åtgärder först efter prov.

## Agentfördelning vid implementation

| Arbete | Ansvar | Beroende |
| --- | --- | --- |
| Backend | Frågeplan, validering, disciplin/objektdefinition, exakta beräkningar | P0 och gemensamt kontrakt |
| Frontend | Urval, visual-kontext, tydliga förtydliganden och källor | Backendkontrakt beslutat före parallella ändringar |
| Data/graf | IFC-facit, relationsprojektion, dokument-/parserprov | P0; P2 efter fungerande P1 |
| Oberoende granskare | Scope, revisioner, falska totaler och samlade tester | Ingen egen implementation av det granskade paketet |

## Faktisk kontroll denna gång

- Exakt fel reproducerat direkt i `infer_query` och `plan_tools`; ingen extern AI behövdes.
- Originalets hash och 2 389 IfcProduct/2 118 IfcElement verifierade på nytt, oberoende av appens retrieval.
- 47 backendprov godkända: `test_structured_search.py`, `test_chat_tools.py`, `test_visual_chat.py`. Befintliga SWIG-deprecationsvarningar.
- Frontendgranskaren körde `visualContext.test.ts` och `chatContext.test.ts`: 10 godkända.
- Två separat granskande subagenter kontrollerade planen. 40 lokala länkar/ankare och `git diff --check` godkända; D-118 är unikt.
- Ingen ny funktion, grafbenchmark, live-AI-utvärdering, browserkontroll, serveromstart eller extern export. Befintliga tester visar kontraktens nuläge; de godkänner inte den föreslagna lösningen.
