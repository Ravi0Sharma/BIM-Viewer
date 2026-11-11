# Beslut och öppna vägval

## LlamaIndex för chatt, D-162

- Datum/status: 10 november 2026, implementerat och verifierat enligt [körprotokollet](verification.md#d-162--llamaindex-för-chatt). Källa: användarens begäran att använda LlamaIndex för chattens underlag och minst samma tre subagenter; planerare, byggare och granskare deltog.
- Val/skäl: riktiga LlamaIndex-retrievers över frysta befintliga index, med en AI-planerare för sökvarianter och validerade strukturerade frågor. Normaliserade kanalscores kombinerar lexikal fältsökning och IFC-graf; ingen embeddingtjänst eller duplicerad AI-extraktion av IFC-relationer. Det löser konkreta begränsningar utan ny databas.
- Scope: nya chattfrågor använder `focusRef` som ankare inom valda filer och anteckningar. Legacy `objectRef` förblir strikt. Filurval får aldrig vidgas av planeraren. Explicit structuredQuery, kompletta deterministiska beräkningar och ärendelistor använder befintliga verktyg först.
- Begränsningar: sexkällstaket ersätts i RAG-chatten av högst 80 sammanslagna källor, med undantag för redan numrerade fasta verktygsbevis, och en konfigurerbar källbudget på 16 000 cl100k-tokens. Alla objektfält rankas; utdrag och arbetstid begränsas öppet. Budgeten är inte hela modellens kontextfönster. Ingen garanti att allt relevant underlag hittas.
- Konsekvenser: `llama-index-core==0.14.25`, extra planneranrop vid vanlig RAG, högst 20 sekunders timeout utan SDK-retries. Planering görs efter att första transaktionen släppts; generationer/anteckningsrevisioner är frysta. Sparade citationer motsvarar skickade källor; avbrott och replay bevaras. Planning usage redovisas separat från slutgenereringens kostnad.
- Relationer: konkretiserar delar av D-158/D-161 och ersätter äldre sexkälls-/objektbegränsning för nya AI-chattfrågor. Sök utan AI, objektgranskning och PDF-parsning behåller egna kontrakt. Embeddings, LlamaParse, extern grafmotor, korsmodellslänkar och generell fullständighet är inte levererade. [Detaljer och kontrollpunkter](../graphdatabase.md#llamaindex-för-chatt-d-162), [beroenden](dependencies.md#llamaindex-för-chatt-d-162), [krav](traceability.md#llamaindex-för-chatt-d-162).

## IFC-relationsgraf, D-161

- Datum/status: 10 november 2026, implementerat inom nedanstående avgränsning. Källa: användarens begäran att implementera relationsgraf och arbeta med planerare, byggare, granskare och kontrollpunkter; D-154/D-160 ger tidigare underlag.
- Val/skäl: explicit IFC-extraktion och avgränsad traversal i befintliga generationsmanifest. Återanvänder IfcOpenShell, Python och publiceringskedjan; tvåstegssamband kräver ingen ny databastjänst. Produktindexet förblir schema 1, grafen har eget schema 1. Detta konkretiserar tidigare öppna mappnings-/lagringsval för första leveransen, inte en slutlig motorutvärdering.
- Identitet: en nod per källentitet; unik GlobalId annars STEP-ID. Dubblett-GUID gör inventeringen ofullständig och får inga tvetydiga produktcitationer. Kanter har riktning, explicit IFC-ursprung och originalrelationens klass/STEP-ID/GlobalId. Version och generation binds i varje frågeresultat och kedjebevis. Olika modeller kopplas inte ihop efter namn/GUID.
- Frågor: separat grafstart, 1–4 riktade steg, slutklassfilter och count/list. Högst 500 000 nod-/kantposter vid frågeläsning (ingen sådan extraktionsgräns) och 100 000 traverserade kanter per fråga. Gräns eller ofullständighet ger okänt totalantal; citationstaket begränsar bara visade bevis. Detta är skyddsgränser, inga prestandalöften.
- Chatt: snäv helfrågegrammatik för vald väggs fönster/dörrar; fel startklass avvisas. Okända frågor och saknad graf fortsätter enligt befintlig RAG. Blandade frågor bevarar beräkningar och felorsaker. Grafresultat stöds ännu inte som sparad objektgranskning; svarets granskningsknapp döljs för dessa.
- Publicering: nya importer får graf. CLI uppgraderar index utan aktuell grafkapabilitet till ny generation, med befintliga checksumme-/racekontroller. Ingen automatisk driftomindexering, migration eller ny dependency.
- Gränser: PDF, korsmodellslänkar, full materiallagerstruktur, klassifikationer, individuellt egenskapsursprung, AI-kanter, hydraulik och grafvisualisering ingår inte. IFC4-portägande via nesting följer nestedIn; portOf avser explicit IfcRelConnectsPortToElement. [Kontrakt](data-and-api.md#ifc-relationsgraf-d-161), [krav](traceability.md#ifc-relationsgraf-d-161), [körbevis](verification.md#d-161--ifc-relationsgraf).

**D-160 — Kombinerad BIM-graf med begränsat internt brus.** Inriktning vald av användaren 27 oktober 2026; mappning, motor och implementation öppna. [Sol 6.1/Terra 6.1-research och egen avvägning](../graphdatabase.md#kombinerad-bim-graf-research-d-160) innehåller 33 primärkällor och ny inventering av två IFC-original.

**D-159 — Fokusera diskussionen på BIM-grafen; parkera PDF.** Användarvalt fokus 27 oktober 2026. [Källa, motiv och förhållande till D-158](../graphdatabase.md#bim-grafen-först-d-159). Inga implementationsval eller kodändringar.

**D-158 — Objektfrågor över byggnadens underlag, med synliga möjliga samband.** Produktval från användarens tre svar 27 oktober 2026; inte implementerat. Standard är hela byggnadens tillgängliga underlag, med användarstyrd begränsning. Osäkra kopplingar får visas med skäl och osäkerhet. [Motiv, källor och öppna teknikval](../graphdatabase.md#objektfrågan-och-sökområdet-d-158).

**D-157 — Gemensam utforskning före implementationsval.** Arbetsform beslutad av användaren 27 oktober 2026; teknikval öppna. Motivet, källan och kvarvarande frågor finns i [graphdatabase.md](../graphdatabase.md#gemensam-utforskning-d-157). Tidigare byggförslag är diskussionsunderlag.

**D-156 — En samlad grafplan.** Genomfört på användarens begäran; skäl och omfattning finns i [graphdatabase.md](../graphdatabase.md#samlad-fil-d-156).

## Dokumentparsning och grafdatabas i byggplanen

D-155: se [samlad grafplan](../graphdatabase.md#beslut-d-155).

## Gemensam byggnadsgraf

D-154: se [samlad grafplan](../graphdatabase.md#beslut-d-154).

## Ta bort chattens skärmbilder

**D-153 — Ta bort automatisk screenshot från modell- och PDF-chatt.**

- Datum/status: 27 oktober 2026, implementerat; prov redovisas i [verifieringen](verification.md#d-153--chatt-utan-screenshot). Källa: användarens skärmbild och uttryckliga begäran att ta bort screenshot-funktionen och texten ”Modellvy · fryst vid frågan”, samt fråga om serververifierad fullständig modellkontroll.
- Val/skäl: ta bort chattens capture-callbacks, förhandsbild, uppladdning, bilagereglage och bildrad i meddelanden. Frågan använder fortsatt valt objekt, filrevisioner, serverns IFC-beräkningar och RAG. Skärmbilder ger inte komplett modellunderlag.
- Beständighet: radera inga gamla meddelanden eller bildblobs. Äldre bildcitationer kan fortfarande öppnas och retry av ett gammalt bildsvar behåller dess referens. Backendens bild-API och utvärderingskontrakt kvarstår för kompatibilitet; nya vanliga klientfrågor tar/skickar ingen bild. Platsbilder för problem och modellplanen är separata funktioner.
- Relationer/beroenden: App → WorkspaceTabHost → modell-/PDF-visare tappar capturekopplingen till ChatPanel. ChatPanel → streamMessage skickar text och urval direkt. Inga nya paket eller migrationer; befintliga käll-, täcknings- och felkontroller består. Ersätter D-114:s automatiska klientbildflöde, inte dess historiska underlag.
- Gräns: borttagningen intygar inte fullständig modellkontroll. Vägg–öppning–fönster-relationer och en frågerutt som räknar dem finns inte i nuvarande IFC-index. Föreslagen fortsättning och tydliga verifieringskrav finns i [beteendet](visual-chat.md#chatt-utan-screenshot-d-153); den delen är inte implementerad.
- Krav: R2.1–R2.3/T02, [spårning](traceability.md#chatt-utan-screenshot-d-153).

## RAG när modellfrågan inte kan beräknas

**D-152 — Skicka obesvarade modellfrågor till källsökning och AI.**

- Datum/status: 26 oktober 2026, implementerat; körstatus i [verifieringen](verification.md#d-152--rag-vid-obesvarad-modellfråga). Källa: användarens skärmbild med ”hur många fönster ha vägen” och krav att ta bort generiska förtydliganden, använda RAG och kunna diskutera BIM/PDF-underlag.
- Val/skäl: återanvänd fryst PDF-/IFC-/anteckningssökning och befintligt multimodalt AI-anrop när en implicit beräkning saknar värde. Okända delar av blandade frågor följer med till AI; lyckade beräkningar visas en gång. Även tomma sökträffar når AI för ett frågespecifikt svar. Den gamla texten med exempel på enklare frågor tas bort.
- Kontrakt: exakta beräkningar och explicit structuredQuery består. Sök-API utan AI behåller unsupported; chatten sparar misslyckad implicit beräkning i täckningsdiagnostik och använder mode=openai. Fil-/objekturval, bildgenerationer, källkontroll, avbrott och replay bevaras. Saknad nyckel/providerfel blir felstatus.
- Grafval: ingen separat databas eller ny dependency i denna ändring. Befintliga IFC-relationer är sökbara data; generell graftraversering och dokument–objektlänkar i D-118 är fortsatt plan. Grafmotor löser inte det konstaterade routingstoppet. Allt originalinnehåll är ännu inte garanterat sökbart.
- Ersätter: D-139:s stopp för ensam okänd antalfråga samt stopp före AI vid tomma källor. Historiska svar och källskydd vid ogiltiga hänvisningar består. [Flöde](backend.md#rag-vid-obesvarad-modellfråga-d-152), [kontrakt](data-and-api.md#rag-i-chatten-d-152), [spårning](traceability.md#rag-i-chatten-d-152).

## Större metadata för frysta modellvyer

**D-151 — Tillåt 32 MiB bildmetadata och sammanfatta dolda objekt i AI-prompten.**

- Datum/status: 26 oktober 2026, implementerat. Källa: användarens felrapport `Capture metadata exceeds 64 KiB` och önskemål om mycket större gräns.
- Val/skäl: höj appens metadatagräns från 64 KiB till 32 MiB (512 gånger). Isolering lagrar alla dolda objekts ID:n; stora modeller ryms inte inom det tidigare taket. Samma serialiserade JSON-mått används. Överskridande ger svensk feltext.
- Konsekvens: exakt metadata bevaras i capture, API, historik och backup. Endast AI-promptens kopia ersätter `hiddenObjectIds` med `hiddenObjectCount` och `hiddenObjectIdsOmitted:true`, så godkända stora vyer inte fyller modellens kontext med dolda ID:n. Kamera, modellgenerationer, valt objekt, våning och snitt består.
- Gränser/beroenden: PNG-gränsen 6 MiB och pixelgränser består. Större metadata ökar lagring och historiktrafik; ingen storprojektsgaranti eller säkrare geometrisk längdmätning följer. Befintliga Entity/BlobStore/JSON används, inga nya paket eller migrationer.
- Relationer: [bildkontrakt](visual-chat.md#större-bildmetadata-d-151), [beroenden](dependencies.md#bildmetadata-d-151), [kravspårning](traceability.md#bildmetadata-d-151), [körstatus](verification.md#d-151--större-bildmetadata).

## Dalux-inspiration punkt 3-5

**D-147 — Beständig sändkö för nya problem med bilagor.**

- Datum/status: 26 oktober 2026, implementerat. Källa: användarens begäran om inspo punkt 3–5 och därefter ”kör på implementera det” efter förklaring av kön.
- Val/skäl: native IndexedDB sparar hela registreringen atomiskt före nätverk. Stabil create-/bilagenyckel och checkpoint per kvittens återanvänder serverns befintliga deduplicering. Fyra synliga tillstånd skiljer lokal lagring, väntan, kvittens och åtgärdsbehov; ett postfel stoppar inte andra poster.
- Avgränsning: nya registreringar; befintlig direktredigering och revisionskonflikter består. Ingen service worker, offlinevisare eller ny dependency. Lokal lagring är knuten till webbläsarens origin.
- Ersätter: D-144:s beslut om senare borttagning av offlinekö och U21, efter användarens nya uttryckliga val. Registrering och datorprioritering består.
- Relationer/verifiering: [flöde och datakontrakt](dalux-improvements.md#sändkö-d-147), [körda prov](verification.md#d-147-d-149--dalux-inspiration).

**D-148 — Frys alla modellgenerationer i en sparad vy och bevara scenen under retry.**

- Datum/status: 26 oktober 2026, implementerat. Källa: inspo punkt 4 och lästa `ModelViewport`, `WorkspaceTabHost`, `core/references`.
- Val/skäl: `modelGenerations` förhindrar att bakgrundsmodeller från dagens omindexering blandas med gammalt ankare. Sparad version/generation har ingen aktuell-fallback; okänd äldre kontext märks. Backend validerar varje bindning utan att skriva om journalhistorik.
- Felbeteende: första laddfel beskriver att vy saknas. Misslyckad uppdatering behåller aktiv scen; Försök igen använder samma visare. Grafikfel kräver fortsatt omstart.
- Relationer/verifiering: [kontrakt och legacygränser](dalux-improvements.md#exakt-sparad-modellvy-d-148), [prov](verification.md#d-147-d-149--dalux-inspiration). Ingen migrering av schema/tabeller eller gissad 2D→3D-transform.

**D-149 — Mät format, återanvändbara geometrier och WebGL-buffertanrop separat.**

- Datum/status: 26 oktober 2026, körd förundersökning på DigitalHub VS och Sixty5 VS. Källa: inspo punkt 5 och befintligt CPU-experiment D-138.
- Val/skäl: jämför förlustfria typade data och exakt translationsåteranvändning innan transport eller renderer byts. Mät inskickade WebGL-byte och CPU-anropstid, inte antagen GPU-exekvering.
- Gränser: ett varv per modell; ingen generell hastighetsvinst, nätverkskomprimeringsjämförelse eller produktionsinstansrendering. JSON-formatet består.
- Relationer/verifiering: [resultat, återkörning och gränser](dalux-improvements.md#format-och-gpu-anrop-d-149), [rå rapport](../bim-data/reports/dalux-format-gpu.json).

## Växla objektisolering

**D-150 — Samma knapp isolerar objektet och visar sedan hela byggnaden.**

- Datum/status: 26 oktober 2026, implementerat. Källa: användarens skärmbild och begäran att nästa tryck ska visa hela byggnaden.
- Val/skäl: objektkortet byter från **Isolera objekt** till **Visa hela byggnaden** efter isolering. Återvägen använder befintlig `ModelViewport.reset`, så dolda objekt, våningsfilter och snitt rensas. Efter användarens förtydligande ”kameran ska inte restas då” används `reset(false)`: kamerans position, riktning och zoom bevaras. Detta ersätter den första implementationens kamerainpassning; verktygsfältets återställning passar fortsatt in modellen. Objektvalet avslutas enligt befintlig återställning.
- ID-rättning: objektisoleringen fick först D-147, som samtidigt användes för sändkön. Isoleringens unika ID är nu D-150.
- Omfattning/beroenden: gäller redan valda/laddade modeller; hämtar inga bortvalda discipliner. Lokalt React-state och befintlig xeokit-visare, inga nya paket eller API:er. Enobjektsmodeller ska också få knappbytet.
- Relationer: [frontend](frontend.md#objektisolering-d-150), [kravspårning](traceability.md#objektisolering-d-150), [kontroller](verification.md#d-150--objektisolering).

## Återkontroll mellan modellrevisioner

**D-146 — Bevara ärendet och lägg nya kontrollbelägg till samma fyndidentitet.**

- Datum/status: 26 oktober 2026, implementerat; [körstatus](verification.md#d-146--återkontroll-mellan-modellrevisioner). Källa: användarens begäran ”Följ felet genom modellrevisioner” och [inspo punkt 2](../inspo.md#inspirationspunkter).
- Val/skäl: modellens dokument-ID + båda objektens IFC-ID + kontrollmetod identifierar fyndet oberoende av revision. Portfynd kräver även båda portarnas IFC-ID. Godkänt ursprungsfynd läses från den sparade analysen, inte från redigerbar förslagstext. Källor och mätningar behåller exakta versioner/generationer.
- Status: `persists`/Kvarstår, `resolved`/Åtgärdat, `reassess`/Behöver ombedömas och `not_checked`/Kunde inte kontrolleras. Åtgärdat kräver uttryckligt genomförd kontroll av samma par utan fynd och samma motor/metod/tolerans/koordinatkontrakt. Bara tom fyndlista räcker aldrig. Ändrade mått, mätpunkter eller klassificering kräver ombedömning; mått jämförs avrundade till sex decimaler i meter.
- Beständighet: befintlig Job lagrar frysta ärendemål vid köläggning samt `issueRechecks` atomiskt med analysresultatet. Ärendets ID, arbetsstatus, plats och revisionsjournal skrivs inte om. Matchande fynd skapar inga nya förslag/ärenden. Fel/avbrott visas från det beständiga jobbets status; retry är fortsatt ett försök inom samma jobb.
- Urval/gränser: nya modelljobb följer befintliga accepterade fynd som berör minst en vald modell; utelämnad partner kan inte bli åtgärdad. Ärendekortets kontroll väljer aktuella revisioner av ursprungsfyndets modeller med ursprunglig tolerans. Ny aktuell generation utan motsvarande kontroll gör sammanfattningen inaktuell även om en äldre körning avslutas senare. Äldre portfynd utan port-ID kräver ombedömning. Manuella/PDF-ärenden och automatisk matchning av bytta GUID stöds inte; ingen gissad motsvarighet införs.
- Relationer/beroenden: [modellanalys](model-analysis.md#återkontroll-mellan-modellrevisioner-d-146), [API/lagring](data-and-api.md#ärendets-återkontroller-d-146), [frontend](frontend.md#ärendets-återkontroll-d-146), [beroenden](dependencies.md#återkontroll-d-146), [kravspårning](traceability.md#återkontroll-d-146). Inga nya paket eller tabeller. Ingen automatisk uppgradering av historiska körningars bevisvärde.

## Gemensamt objekturval för granskning

**D-145 — Dela ett fryst objekturval mellan chatt, tabell och 3D; spara granskningen på servern.**

Efterföljande [granskningsanteckningar](../anteckingar.md#granskningsanteckningar-gemensamt-objekturval), skrivna på användarens begäran, redovisar omfattning, filansvar, testhistorik och kvarstående begränsningar. Ingen ny produktändring genom anteckningarna.

- Datum/status: 26 oktober 2026, implementerat; [körda kontroller och gränser](verification.md#d-145--gemensamt-objekturval). Källa: användarens uttryckliga begäran om gemensamt urval, synliga filter och sparad granskning. Ersätter D-143:s förslagsstatus för denna del.
- Val/skäl: återanvänd `freeze_scope` och den strukturerade sökningens matchning över hela inventariet. Frågetolkningen är avgränsad och redigerbar; okänd/tvetydig text kräver filterval. Fullständigt medlemskap hålls skilt från chattens källimit och tabellens 100-raderssidor.
- Beständighet: befintlig `Entity`, kind `object-review`, lagrar frågan, filter, exakta revisioner/generationer, täckning och kompakta resultatrader. Förberedelse skapar en beständig namnlös snapshot; namngivning gör den synlig i Sparade granskningar. Filterändring skapar en ny snapshot och skriver inte över sparat resultat. Namnändring använder befintlig revisionskontroll. Ingen migration eller nytt paket.
- Gränser: modellobjekt, inte PDF-objekt. Saknat/tomt indexvärde skiljs från osäkert underlag. Semantiska objekt utan geometri finns kvar i tabellen. Markeringsidentitet är version + generation + objekt. Ingen automatisk återkontroll mot nya revisioner, byggnadsdeduplicering eller generell språkförståelse införs. Servern läser hela snapshots vid sidbyte; storprojektskostnad är inte mätt. Namnlösa snapshots städas inte automatiskt.
- Relationer/krav: [frontendflöde](frontend.md#gemensamt-objekturval-d-145), [API och data](data-and-api.md#objektgranskningar-d-145), [beroenden](dependencies.md#gemensamt-objekturval-d-145), [kravspårning](traceability.md#gemensamt-objekturval-d-145). Registrering och backendens bearbetningskö behålls.

## Registrering på bygget och senare borttagning av offlinekö

**D-144 — Behåll registrering ute på bygget; lägg borttagning av offlinekö i checklistan.**

Historik: ködelen ersätts senare samma dag av D-147 efter uttrycklig ny implementeringsbegäran.

- Datum/status: 26 oktober 2026, användarbeslut dokumenterat; borttagning inte genomförd. Källa: användarens förtydligande att registrering ute på bygget ingår och senare instruktion ”ta bort offlinekö lägga till checklistan att det ska bort gör inte det ännu”.
- Val/skäl: datorgranskning prioriteras nu utan att ta bort registrering. Offlinekö är inte längre föreslagen kommande funktion; [U21](TODO_GRANSKNING.md#u21--ta-bort-offlinekö-senare) kräver separat inventering och borttagning. Förekomst av en sådan klientkö är inte verifierad genom checklistpunkten.
- Relationer/verifiering: [inspo.md](../inspo.md#produktinriktning), [spårning](traceability.md#registrering-och-offlinekö-d-144). Inga runtime-, paket- eller API-ändringar för offlinekö; backendens jobbkedja och vanliga nätverksfel/återförsök omfattas inte av borttagningsbeslutet.

## Produktfokus: granskning vid datorn

**D-143 — Prioritera granskning vid datorn i fortsatt produktdiskussion.**

Historiskt inriktningsbeslut. D-144 preciserar registrering/offlinekö; D-145 genomför gemensamt objekturval.

- Datum/status: 26 oktober 2026, användarvald produktinriktning; byggordning och implementation ännu inte beslutade. Källa: användarens svar ”granskning vid datorn” efter genomgång av [inspo.md](../inspo.md).
- Val/skäl: värdera förbättringar utifrån arbetet att undersöka underlag, granska objekt och följa upp fynd vid datorn. Offlinebaserad registrering på byggplats är därmed inte det primära flödet i denna diskussion.
- Relationer/beroenden: gemensamt urval mellan chatt, tabell och 3D är nästa diskussionsförslag. Befintlig strukturerad sökning (D-083), modellnavigation (D-101) och revisionsbundna källor är grund; sparade gemensamma urval och återkontroll över modellrevisioner är fortsatt förslag. Inga paket, API:er eller datakontrakt ändras.
- Krav/verifiering: [spårning](traceability.md#produktfokus-granskning-vid-datorn-d-143). Ingen kravstatus höjs. Endast dokumentationsändring; lokala länkmål och unikt besluts-ID kontrolleras, inga app- eller browserprov körs.

## Sammanhängande Langfuse-spårning

**D-142 — Koppla API, analysförsök och provideranrop till samma spår.**

- Datum/status: 26 oktober 2026, implementerat, regressionstestat och extern leverans verifierad för syntetisk chatt/rapport. Källa: användarens begäran att koppla Langfuse och genomföra U17.
- Val/skäl: återanvänd `RequestTrace` och befintligt SDK 4.18.0. Spara validerad trace-/span-kontext i jobbpayload; varje workerförsök och parallell rapportdel får egen observation. Detta ger ett gemensamt träd utan delad muterbar generation mellan trådar. Äldre jobb utan kontext får fortfarande eget spår.
- Kontrakt: chattmeddelandet sparar ursprungligt `traceId`; analys-API ger `X-Trace-Id`/`traceId`, jobbet sparar `result.traceId` och `traceAttempts`. Retry behåller API-spår men skapar nytt försök. Kvalitetsbetyg kan riktas till en särskild observation; inga automatiska sanningsbetyg införs.
- Mätning: samtliga tre nuvarande provideranropsställen täcks. Responses- och Chat Completions-token normaliseras med exklusiva cachetoken; okänd lokal kostnad är `null`. Chattens SDK-retries ingår i generationens tid men räknas inte som ett känt enda HTTP-försök. Rapport/ritning behåller `max_retries=0`. Ritning stänger sin klient och avvisar uttryckligen ofullständigt providersvar.
- Drift: befintliga privata nycklar/aktivering bevaras. `verify` läser faktiskt mottagna observationer via Observations v2, med tidsfönster och paginering. Första liveåterläsningen via legacy-API avvisades för projektet; den vägen används inte i slutkoden. Ingen migration eller nytt paket.
- Relationer/krav: [mätkontrakt och användning](langfuse.md), [beroenden](dependencies.md#langfuse-u17-d-142), [spårning](traceability.md#langfuse-u17-d-142), [körbevis och gränser](verification.md#d-142--langfuse-u17). D-115:s separata workerträd ersätts för nya jobb med giltig kontext. U06:s representativa utvärdering är fortsatt separat arbete.

## Gemensam utvärderingsbaslinje

**D-140 — Lås originalfacit och kör verklig chatt i isolerad installation före nästa ändring.**

- Datum/status: 26 oktober 2026, implementerat och kört; U06 klar som avgränsad utvecklingsbaslinje. Källa: användarens begäran att genomföra U06 samt uttryckligt godkännande av åtta AI-anrop med IFC/PDF-utdrag och två PDF-bilder till OpenAI.
- Val/skäl: behåll sex syntetiska snabbprov och komplettera med tolv låsta frågor över antal, egenskap, relation, rapport, bild och saknat underlag. Återanvänd Dental/OVK-original och tidigare granskade belägg; direkt IFC-kontroll och visuell PDF-granskning fryser facit separat. Duplex-holdout förblir oanvänd.
- Kontrakt: ny SQLite-installation per körning, endast tillåtna hashkontrollerade original importeras. Egen tom dialog/explicit scope per fall; inga facit, poäng eller kommentarer indexeras. Kodarkiv, original-/bildhashar, indexgenerationer, faktisk svarspayload och trace sparas utan att skriva över tidigare resultat. Ingen produktionsrouting, parser eller sökmotor ändras av U06.
- Bedömning: korrekthet, källstöd, fullständighet, tid och kostnad hålls separata. Bedömningsfiler kräver resultatets hash och belägg per fall; automatisk sammanställning ersätter aldrig facit. Codex har granskat första körningen, inte en oberoende människa. Okända priser förblir null; in-process ASGI-tid är inte browserlatens. Inga nya beroenden.
- Relationer/krav: [testupplägg och resultat](cross-document-test-plan.md#u06--körbar-gemensam-baslinje-d-140), [drift](development.md#gemensam-utvärderingsbaslinje-d-140), [beroenden](dependencies.md#gemensam-utvärderingsbaslinje-d-140), [spårning](traceability.md#gemensam-utvärderingsbaslinje-d-140), [verifiering](verification.md#d-140--gemensam-utvärderingsbaslinje). Kompletterar D-114/D-115/D-135; ersätter inget produktkrav eller det större korsdokumentprovet.
- Gräns: A beskriver arkiverad aktuell kod efter D-137/D-139. Ingen B-variant eller förbättringsvinst är uppmätt. Rumshöjd, rums–våningsrelation och personkapacitetsförklaring är synliga brister att pröva vid kommande ändring.

## Bevarade delfrågor och enkla verktygssvar

**D-139 — Rätta U05 inom befintlig deterministisk routing.**

- Datum/status: 26 oktober 2026, implementerat och isolerat regressionstestat. Källa: användarens begäran att fixa U05, med subagenter vid behov.
- Val/skäl: ta bort dubblerad `toolAnswer` i källskyddet. Behandla varje explicit okänd antalfråga som ett eget `unsupported`-resultat i blandade frågor, så att den inte slukar efterföljande text-/bildfrågor. Ensam antalfråga behåller sitt befintliga `calculation`-kontrakt. Detta rättar två körreproducerade fel utan ny språkmodellplanerare.
- Svar: visa kvarvarande fråga vid saknat källstöd; skicka endast kvarvarande frågetext till AI, även med bild. Verktygsresultaten finns kvar som kontext, med instruktion att inte upprepa dem, och fogas till svaret en gång av servern. `partial`/`unsupported`, explicit urval och frysta generationer bevaras.
- Gräns: dagens uppdelning känner igen högst fyra explicita delar. D-118:s validerade AI-planerare bedöms separat och förblir plan; ingen generell språkförståelse eller ny el-/komponentdefinition införs. Ingen migration eller nytt paket.
- Relationer/krav: [aktuellt chattbeteende](backend.md#chattrouting-d-139), [beroendekedja](dependencies.md#chattrouting-d-139), [kravspårning](traceability.md#chattrouting-d-139), [körbevis och gränser](verification.md#d-139--chattrouting). Befintliga parallella ändringar bevaras.

## CPU-skanning vid modellladdning

**D-138 — Hoppa över numeriska JSON-partier i begränsade native-sökningar.**

- Datum/status: 26 oktober 2026, avgränsad CPU-optimering. Källa: användaren avgränsade U01 till CPU-/SDK-prestanda och godkände experiment samt subagenter.
- Val/skäl: profilering av verklig DigitalHub/Sixty5 VS utan nätverk pekar ut objektströmmens teckenvisa skanning som en stor kostnad. `meshStream` söker nu efter nästa klammer/citattecken i högst 8 192 tecken åt gången utanför strängar; strikt `JSON.parse` och befintlig sträng-/escape-/nestningslogik består. Checkpoints mellan sökblock bevarar avbrott/prioritet. Nio produktionsrader; inga nya beroenden.
- Avgränsning: geometri, kanter, SDK-batchstorlek, aktivt urval, atomisk publicering och filformat behålls. Worker och geometriinstanser skjuts upp eftersom den mindre parserändringen angriper uppmätt CPU-arbete. Ett enskilt objekts `JSON.parse` och SDK-anrop kan fortfarande blockera.
- Relationer/krav: [laddkedja](dependencies.md#cpu-skanning-d-138), [spårning](traceability.md#cpu-skanning-d-138), [aktuellt beteende](model-switching.md#cpu-skanning-d-138). D-136:s transport-/manifestkandidater är bakgrund, inte del av denna leverans.
- Verifiering: [råprov, slutkontroller och kvarstående gränser](verification.md#d-138--cpu-skanning). Nätfri loaderharness ska inte beskrivas som full app-/input-to-paint-mätning.

## AI alltid aktiv

**D-137 — Ta bort AI-lägesval och lokala analysersättningar.**

- Datum/status: 26 oktober 2026, implementerat; körstatus i [verifieringen](verification.md#d-137--ai-alltid-aktiv). Källa: användarens begäran att ta bort U04 och låta AI/chatten alltid vara på eftersom nyckeln ska finnas.
- Val/skäl: ta bort `WORKSPACE_AI_MODE` och `cloud_enabled`. Vanlig chatt använder OpenAI; rapportgranskning använder strukturerad AI och ritning-till-modell bildanalys. Ingen tyst ersättning med lokal ordmatchning eller PDF-vektorspår. Saknad/tom nyckel ger ett tydligt fel vid leverantörsanrop. Start kräver inte nyckel, så underlagsvisning och konfigurationsfelsökning förblir tillgängliga.
- Kontrakt: capabilities tar bort `aiMode`; `reportAnalysis` anger alltid `openai-structured-review`, inte leverantörens hälsa. Frontend har inget AI-lägesval. Beräkningar, ärendelistor, kompletta verktygssvar och källskydd vid tomma/ogiltiga hänvisningar behålls. Sparat `message.mode` beskriver svarets proveniens, inte ett konfigurerbart läge. Historiska lokala svar/förslag/kvitton förblir läsbara.
- Relationer/beroenden: `.env`/processmiljö → befintlig OpenAI-klient → chatt/SSE eller worker → validering → beständig publicering. Mall, Docker och Compose tar bort lägesflaggan; privat `.env` bevaras och en gammal flagga ignoreras. Ingen migration eller ny dependency. [Konfiguration](development.md#ai-alltid-aktiv-d-137), [beroenden](dependencies.md#ai-alltid-aktiv-d-137), [kravspårning](traceability.md#ai-alltid-aktiv-d-137).
- Ersätter: D-069:s krav på både läge och nyckel, tidigare lokal rapportfallback och lokal ritningsersättning. U04 tas bort från todo-listan; övriga ID behålls. Verifiering använder SDK-dubblar för isolerade offlineprov; detta är ingen produktfallback eller verifiering av extern leverantör.

## Avgränsad förundersökning för U01

**D-136 — Välj minsta laddningsändring efter separat mätning av manifest, transport och CPU/SDK.**

- Datum/status: 26 oktober 2026, dokumenterad förundersökning och föreslagen försöksordning; U01 öppen. Källa: användarens begäran att förbättra U01 snabbt och säkert samt bedöma inklistrade Google-råd.
- Val/skäl: [U01](TODO_GRANSKNING.md#u01--första-3d-laddningen-och-respons) preciseras med kodbelagda kandidater, cachefall, fas-/inputmätning och föreslagen A/B-grind. Befintlig xeokit/mesh-strömning ska räknas som nuläge. D-102:s gzip-/manifestresultat motiverar undersökning, inte ett löfte om laddvinst.
- Relationer/konsekvens: [manifest → artefakt → CPU/SDK → publicering](dependencies.md#första-laddningen-d-136). Stegvis publicering, worker, nytt format och förenkling är större separata vägval. Inga paket, runtimekontrakt, original eller generationer ändras.
- Krav/verifiering: [spårning](traceability.md#första-laddningen-d-136), [faktiska kontroller och ej körda prov](verification.md#d-136--förundersökning-av-u01). Föreslagna 20/10-procentsgränser är försöksmål att fastställa före A/B, inte verifierad produkt-SLA. D-102/D-122:s körbevis och gränser består.

## Samlad granskningslista

**D-135 — Samla nuläge och öppna undersökningar före nya produktändringar.**

- Datum/status: 26 oktober 2026, dokumenterad förundersökning; U01–U20 öppna. Källa: användarens begäran att förstå bygget, läsa plansammanfattningen och granska 3D-/funktionsanteckningarna till en todo-lista.
- Val/skäl: [en lista i docs](TODO_GRANSKNING.md) ger varje punkt kodbelagt eller dokumenterat nuläge, nästa undersökning, möjlig åtgärd och klart-kriterium. Råanteckningarna och originalplanen bevaras. Historiska mätningar hålls skilda från nya prov; dokumentationsönskemål om AI, tidsgränser, LlamaParse, graf och Railway blir inte automatiskt implementationsbeslut.
- Relationer/beroenden: plansammanfattning + två rotanteckningar + berörd kod → U01–U20 → kommande facit/prov → separat beslut om ändring. [Beroendekedjor](dependencies.md#samlad-granskningslista-d-135). Inga runtimekontrakt eller data ändras.
- Krav/verifiering: befintliga R1–R6/RAG1–RAG4 berörs enligt [spårningen](traceability.md#samlad-granskningslista-d-135), utan höjd kravstatus. Statisk granskning och 14 frontend-/23 backendtester; [omfattning och ej körda prov](verification.md#d-135--samlad-granskningslista). Dubblerad toolAnswer-kod är ett granskningsfynd, inte rättad eller körreproducerad här.
- Öppet: genomför prioriterade undersökningar med representativa underlag. Prioriteterna är föreslagen arbetsordning, inte tidsestimat. Ersätter inget tidigare produktbeslut.

## Separat sammanfattning av implementationsplanen

**D-134 — Sammanfatta hela planen i en separat rotfil med en subagent.**

- Datum/status: 26 oktober 2026, dokumentationsleverans; flytt till `docs` uppskjuten. Källa: användarens uttryckliga begäran om subagent, sammanfattning i en annan Markdownfil och möjlig flytt senare.
- Val/skäl: [sammanfattningen](IMPLEMENTATION_PLAN_SUMMARY.md) ger en kortare läsväg genom hela [originalplanen](../IMPLEMENTATION_PLAN.md), som bevaras oförändrad. Planens rekommendationer och historiska statusnoteringar ska inte bli nya påståenden om dagens verifierade app.
- Relationer/beroenden: originalplan → sammanfattning → aktuell [kravspårning](traceability.md) och [verifiering](verification.md). [Dokumentationsindex](README.md) länkar sammanfattningen. Ingen kod, datamodell eller runtimeberoende ändras.
- Krav/verifiering: dokumentationsuppdrag, inga nya produktkrav eller höjda kravstatusar. Täckning mot hela planen, länkar/rubrikankare och oförändrad originalplan kontrollerade. Flytt och interna länkar uppdaterade 26 oktober 2026; `git diff --check` godkänd. Apptester inte körda eftersom endast dokumentation ändrats. [Spårning](traceability.md#plansammanfattning-d-134).

## Tydligt workerval

**D-133 — Validera workerval före API-start och namnge det booleska startvillkoret.**

- Datum/status: 25 oktober 2026, implementerat. Källa: användarens genomgång av `main.py` och önskemål om tydligare beteende när exempelvis `WORKSPACE_RUN_WORKER=5` tidigare tyst stängde av workern.
- Val/skäl: endast exakt `1` och `0` är giltiga explicita värden. Ogiltig konfiguration ger ett begripligt `ValueError` före databasinitiering; `run_worker` gör startvillkoret läsbart. Saknat värde behåller tidigare avstängda läge. Exempelkonfigurationen förklarar lägena. Ingen generell konfigurationsabstraktion behövs för denna flagga.
- Kompatibilitet/beroenden: avsiktlig ändring för tidigare tyst avstängande värden, inklusive tom sträng och `true`. Befintliga `1`/`0`, dotenvprioritet, lokal profil och Compose med separat worker består. Ingen privat `.env`, datamodell, HTTP/SSE eller runtimeberoende ändras.
- Krav/verifiering: precisering av befintlig drift/jobbsäkerhet, inget nytt produktkrav. Tester provar ogiltiga värden före databasåtkomst, explicit/utelämnat avstängt läge samt befintlig start/stopp av inbyggd worker. [Drift](development.md#workerval-d-133), [beroenden](dependencies.md#workerval-d-133), [spårning](traceability.md#workerval-d-133), [körresultat](verification.md#d-133--tydligt-workerval).

## Mappar även för backendens rotmoduler

**D-132 — Samla återstående rotfiler i core, app och cli.**

- Datum/status: 24 oktober 2026, implementerat. Källa: användarens skärmbild och fråga om även återstående backendfiler ska sorteras i mappar; fortsatt försiktig flytt med oberoende reviewer.
- Val/skäl: roten innehåller bara `__init__.py`. Gemensam databas, bloblagring, entiteter, referenser, historik, indata och observability ligger i `core/`; appfabrik/start i `app/main.py`; process-/driftkommandon i `cli/`. Hela moduler flyttas, utan extra abstraktioner eller ändrade algoritmer.
- Kompatibilitet/beroenden: manuella Pythonvägar ändras till `workspace.app.main:app`, `workspace.cli.{worker,processing,maintenance,index_models,legacy_import,evaluate_chat}` och `workspace.core.observability`. Inga gamla rotalias behålls. Repoimporter, subprocessanrop, testpatchar, startskript, Docker och Compose uppdateras tillsammans. Befintliga shellstartare fortsätter fungera. `.env`, standarddatarot och frontendens `dist` behåller samma absoluta bas trots ny mappnivå; en enda ORM-/LostLease-identitet används.
- Krav/verifiering: inga nya produktkrav, paket, schema-/dataändringar eller höjda funktionsstatusar. Full SQLite-/PostgreSQL-svit med native OCR, default-datarotregression, kontrakts-/import-/CLI-kontroll och oberoende review redovisas i [körprotokollet](verification.md#d-132--mappar-för-rotmoduler). [Kodkarta](backend.md#mappar-för-rotmoduler-d-132), [beroenden](dependencies.md#rotmodulernas-beroenden-d-132), [spårning](traceability.md#mappar-för-rotmoduler-d-132).
- Ersätter: D-129–D-131:s val att bevara gamla manuella modul-/CLI-vägar och D-131:s rotplacering av gemensam kod. Funktionspaket, algoritmer och HTTP/SSE-kontrakt från D-130/D-131 består. Befintliga databaser/original flyttas inte.

## Hela backendens ansvarsfördelning

**D-131 — Slutför workspace-backendens organisationsarbete.**

- Datum/status: 24 oktober 2026, implementerat efter D-130; rotplacering/startvägar ersätts senare av D-132 ovan. Källa: användarens förtydligande att hela backend behöver omorganiseras, med fortsatt försiktig flytt och en oberoende reviewer.
- Val/skäl: samla PDF/dokument, IFC/modeller, problem, retrieval, chatt, analys och jobb i funktionspaket. Dela service till entiteter, referenser, versioner, geometri, problem, sökurval och jobbdata; dela intelligence till kontrakt/provider/rapport/ritning/publicering. Separera köprotokoll, runner och jobbhanterare. Flytta chattflödet sammanhållet bakom sin HTTP-adapter. Detta avlägsnar samlingsfilerna utan att bygga om algoritmer eller transaktioner.
- Kontrakt/beroenden: samma HTTP/SSE/OpenAPI, schema, generationer och request-/revisionsidentiteter. En gemensam LostLease-klass och kömodul används av runner/hanterare; samma entitetsuppdatering och käll-/platsvalidering delas. `worker` och övriga CLI-vägar består. Extra filnivå hanteras uttryckligen för worker-CLI:ns `.env`. Inga nya paket. [Aktuell karta](backend.md#ansvarsfördelning-d-131), [beroenden](dependencies.md#backendens-ansvar-d-131).
- Kompatibilitet: interna Python-importer och testernas monkeypatchmål följer verklig ägare. Kända datakitskript uppdateras samtidigt. Testfixtur och byggare flyttas från test_workspace till conftest/helpers. Algoritmer, tidigare hjälpfunktioner och historiska data behålls; inga gamla generationer eller original rensas.
- Krav/verifiering: underhållsändring, inga nya produktkrav eller höjda funktionsstatusar. Baslinje, etappsviter, import-/annoterings-/AST-/kontraktskontroll och reviewer används. Mellanfynd om lexical-namnkonflikt och borttagna annotationsimporter rättades och omprovades; faktiskt slutresultat och provgränser i [körprotokollet](verification.md#d-131--hela-backendens-organisation). [Spårning](traceability.md#hela-backendens-organisation-d-131).
- Ersätter: D-129:s återstående organisationsplanstatus. D-130:s genomförda API-etapp består. Framtida GraphRAG, frågeplanering och produktfunktioner förblir separata planer.

## Försiktig API-flytt med oberoende review

**D-130 — Genomför API-etappen av D-129 utan ändrade handlerkroppar.**

- Datum/status: 24 oktober 2026, implementerat; [körstatus](verification.md#d-130--försiktig-api-flytt). Källa: användarens begäran att göra en försiktig flytt med en subagent som reviewer.
- Val/skäl: flytta 62 funktioner från `main` till nio API-grupper och bevara chattgeneratorn sammanhållen. Reviewern rekommenderade denna avgränsning som första säkra etapp. Större chatt-/service-/worker-uppdelning skulle samtidigt ändra fler beroenden och behövs inte för routeorganisationen.
- Kontrakt/beroenden: `api/router.py` behåller routeordning och `/api/v1`; `api/dependencies.get_database` återexporteras som samma funktionsobjekt från `main`. Appstart, auth/status, filbaser, worker, databas, service och transaktionsgränser består. [Filkarta](backend.md#api-mappar-d-130), [beroenden](dependencies.md#api-flytt-d-130).
- Krav/verifiering: samma produktkrav och API/SSE-beteende; ingen höjd produktstatus. Exakt före-/efterjämförelse av 69 routes/OpenAPI och 62 funktioners AST, full backendsvit och två regressionsfall för appisolering/override. En oberoende subagent granskar importer, beroenden och oförändrade kroppar. [Spårning](traceability.md#api-flytt-d-130).
- Ersätter: endast API-etappens planstatus i D-129. Vid D-130 förblev övriga etapper förslag; D-131 genomför dem senare. Inga paket, schemaändringar eller nya appfunktioner infördes av API-etappen.

## Föreslagen organisation av workspace-backend

**D-129 — Dela workspace-backend stegvis efter ansvar.**

- Datum/status: 24 oktober 2026, ursprungligen granskat förslag; organisationsarbetet genomfört senare genom D-130/D-131. Källa: användarens begäran att gå igenom workspace-backend och föreslå organisation.
- Förslag/skäl: börja med API-routers ur `main.py` (1 218 rader/69 HTTP-registreringar), hantera chattflödet separat, dela `service.py` efter ansvar och skilj köprotokoll från runner/jobbhanterare. Samlingsfiler och privata hjälpare som används över modulgränser är de konkreta problemen. Enbart filflytt löser inte ansvarsfördelningen.
- Konsekvens/beroenden: föreslagna funktionspaket för dokument, modeller, problem, retrieval, chatt och analys samt API/kö. Behåll befintliga start-/CLI-vägar, schema, SQLAlchemy och transaktionsgränser. Runner och jobbhanterare ska dela kömodul utan att kömodulen importerar dem. [Nuläge, målbild och etapper](backend.md#föreslagen-organisation-d-129), [beroendekarta](dependencies.md#föreslagen-backendorganisation-d-129).
- Krav/verifiering: underhållsförslag, inga nya produktkrav eller höjda kravstatusar. Statisk läsning och AST-inventering samt dokumentationskontroll; inga apptester eller driftändringar. Framtida etapper måste verifiera API/SSE, idempotens, frysta källor, historik och jobbens publiceringsskydd. [Spårning](traceability.md#föreslagen-backendorganisation-d-129).
- Ersätter: inget runtimebeslut. D-118:s framtida frågeplanerare/GraphRAG är separat funktionsutveckling.

## Valt modellobjekt som chattkontext i 3D-granskningsanteckningen

**D-128 — Dokumentera vägen från valt modellobjekt till chattfrågan.**

- Datum/status: 24 oktober 2026, dokumenterat nuläge; ingen funktion ändrad. Källa: användarens önskemål att beskriva hur användaren kan välja ett objekt och fråga chatten om det.
- Nuläge/skäl: modellklick och `ModelObjectBrowser` skickar objektets modellversion, objekt-ID och `indexGenerationId` via `App` till `ChatPanel`. Chatten använder `objectRef` när versionen ingår i urvalet; användaren kan ta bort objektet ur kontexten. Detta finns redan enligt D-075 och ska beskrivas som befintligt beteende, inte en framtida funktion.
- Relationer/beroenden: `ModelViewport`/`ModelObjectBrowser` → `App.selectObject` → `ChatPanel.objectRef`/`objectRefForQuestion` → fryst sökscope. Referensen pekar på indexerat objekt i exakt modellgeneration; den överför inte hela 3D-geometrin. [Beroendekarta](dependencies.md#valt-modellobjekt-i-chatt-d-128), [chattinventering](chat-function-inventory.md#valt-modellobjekt-i-chatten-d-128).
- Krav/spårning: D-075:s befintliga kontrakt består; inga nya produktkrav, kravstatusar eller verifieringsresultat. Se [spårningen](traceability.md#valt-modellobjekt-i-chatten-d-128) och [3D-granskningsanteckningen](../GRANSKA_3D_LADDNING.md#valt-modellobjekt-som-chattkontext-d-128).

## Generationsbundet våningsurval som möjlig chattkontext

**D-127 — Utred om modellvyns uttryckliga våningsval ska kunna avgränsa chattfrågor.**

- Datum/status: 24 oktober 2026, dokumenterat förslag; inte implementerat och inget scopekontrakt beslutat. Källa: användarens observation att våningsidentiteten och indexgenerationen kan vara intressanta för chatten.
- Nuläge: `storeys.ts` binder varje valt våningsplan till modellversion, `indexGenerationId` och IFC-vånings-ID. Chatten har generationsfryst modellscope, verktyget `model-levels` för våningsantal och ett strukturerat `levelId`-filter, men modellvyns flervåningslista skickas inte automatiskt till chattens sökfilter.
- Förslag/skäl: utred ett uttryckligt chattfilter som bevarar hela våningsidentiteten per vald modellrevision. Det kan avgränsa objektsökning och beräkning utan att blanda lika namn/höjder eller återanvända vånings-ID över olika indexgenerationer. Besluta senare om enkel-/flervåningsval och hur användaren aktiverar scopet. Gissa inte koppling efter våningsnamn eller höjd.
- Relationer/beroenden: möjlig kedja `ModelViewport/storeys` → ChatPanel/API:s frysta scope → `structured_search`/`chat_tools` mot samma modellgeneration. Ingen runtimeväg ändras här; se [beroendekartan](dependencies.md#möjlig-modellvåning-som-chattfilter-d-127) och [nuläges-/förslagskartan](chat-function-inventory.md#möjlig-chattkoppling-till-modellvåning-d-127).
- Krav/spårning: inga produktkrav, kravstatusar eller verifieringsresultat ändras. Detta är en öppen produktfråga; se [spårningen](traceability.md#möjligt-generationsbundet-våningsfilter-i-chatten-d-127) och [3D-granskningsanteckningen](../GRANSKA_3D_LADDNING.md#våningsidentitet-och-möjlig-chattkoppling-d-127).

## Kort granskningsanteckning för 3D-laddning

**D-126 — Lägg en kort granskning av 3D-laddningen i reporoten.**

- Datum/status: 24 oktober 2026, dokumenterat; ingen kod eller laddningsfunktion ändrad. Källa: användarens önskemål om en kort Markdown-fil högt upp i repot om vad som kan granskas och eventuellt förbättras.
- Val/skäl: `GRANSKA_3D_LADDNING.md` sammanfattar laddningsfilernas roller och mätstyrda granskningspunkter. Rotplacering gör den lätt att hitta; [D-122](model-switching.md#aktuellt-beteende-d-122) och verifieringsprotokollet behåller detaljer och körbevis.
- Relationer/beroenden: samma kedja `ModelViewport` → `ModelLoading` → `LoadWork`/mesh-hjälpare → xeokit. Inga runtimeberoenden eller anropsvägar ändras; se [beroenden](dependencies.md#prioriterad-modelladdning-d-122).
- Krav/spårning: ingen kravstatus eller verifieringsstatus ändras; se [spårningen](traceability.md#små-laddningspass-och-prioriterat-påslag-d-122).

## Projektinnehållspanelens namn

**D-124 — Använd “Project content” som namn på innehållspanelen.**

- Datum/status: 24 oktober 2026, implementerat. Källa: användarens önskemål att byta den synliga benämningen från “Projektinnehåll” till engelska.
- Val/skäl: panelrubrik och tillgängliga namn använder “Project content”; sök-/stängkontroller och modellvisarens hjälprader benämner panelen konsekvent. Flikarnas innehåll förblir på svenska eftersom önskemålet gällde panelnamnet.
- Konsekvens: uppdatera E2E-selektorer som använder panelens regionnamn. Behåll `LibraryPanel`, CSS-klasser och `bim.libraryOpen`; detta är en UI-benämning, ingen komponent-/lagringsmigrering.
- Relationer/beroenden: App visar samma LibraryPanel med Underlag, Problem och Jobb. Ingen data-, navigations- eller paketrelation ändras; se [beroenden](dependencies.md#projektinnehållspanelens-namn-d-124).
- Krav/spårning: inget nytt produktkrav; befintlig panel och beteende spåras som terminologiändring i [kravspårningen](traceability.md#projektinnehållspanelens-namn-d-124). Verifiering redovisas där.

## Chattkarta och öppna funktionsfrågor

**D-123 — Dokumentera chattens nuvarande funktioner och skilj dem från förbättringsförslag.**

- Datum/status: 24 oktober 2026, dokumenterat; ingen runtimefunktion ändrad. Källa: användarens önskemål om en kort rotfil med funktioner att tänka över och en kodkarta över chattfunktioner.
- Val/skäl: lägg korta förbättringsfrågor i [`FUNKTIONER_ATT_TANKA_PA.md`](../FUNKTIONER_ATT_TANKA_PA.md) och en källbelagd inventering i [`chat-function-inventory.md`](chat-function-inventory.md). Skilj vanlig chatt, separata analysjobb och lazy loading; märk D-118-planer som ej implementerade. Dokumentera också PDF-sidans våningskoppling och jämförelsevyn för användarens genomgång.
- Relationer/beroenden: frontendens ChatPanel/API/urval → backendens frysta sökning och verktygsrouting → eventuellt AI-svar; analysjobb startas separat. LazyViewport laddar kod, medan ModelLoading laddar modellens data. PlanPageEditor kopplar PDF-sidan till en våning; CompareViewport lägger två PDF-revisioner över varandra och sparar inpassning. Befintlig AI-, analys- och PDF-funktion ändras inte.
- Krav/spårning: dokumentationskarta utan ny produktfunktion eller höjd kravstatus. Se [spårning](traceability.md#chattkarta-d-123), [beroenden](dependencies.md#chattkarta-d-123) och [projektdokumentation](README.md).

## Små laddningspass och prioritet vid påslag

**D-122 — Återanvänd samma modelljobb och höj prioriteten när modellen väljs.**

- Datum/status: 24 oktober 2026, implementerat efter D-121; [körstatus](verification.md#d-122--små-laddningspass-och-prioritet-vid-påslag). Källa: användarens begäran att införa små arbetspass och påskynda laddning när en förberedd modell behövs direkt.
- Val/skäl: LoadWork med 4 ms budget för valt arbete och 2 ms för bakgrund, native postTask med timerfallback och omköning vid prioritetsbyte. Strömskanning, arrayer, objekt-/metadataloop och filter-/lookupberedning får checkpoints; SDK flushas ungefär var 250 000 vertex. En kvarvarande bakgrundsmodell behåller påbörjad hämtning/geometri och blir prioriterad vid återval. Detta undviker omstart samtidigt som input får plats mellan passen.
- Resursval: högst en bortvald modell, högst 30 sekunder och 256 MiB räknad CPU-geometri; gränsen gäller inte totalt GPU-/rendererminne. Ingen automatisk disciplinförladdning. Ny generation, okänd generation, stora bakgrundsjobb och XKT hanteras enligt [detaljkontraktet](model-switching.md#aktuellt-beteende-d-122). Första laddning är fortsatt avbrytbar men kan inte garanteras omedelbar.
- Relationer/beroenden: App/ViewportHost:s generationsbundna källor → ModelLoading äger staging/cache → LoadWork/meshStream/meshGeometry → ModelViewport:s aktiva lookup/filter/publicering. Cache får ingen modell-/bild-/chattstatus. Appbounds använder aktivt urval; SDK:s AABB invalideras efter collidable-byte. Döljning av arbetsytan ändrar jobbprioritet, inte färdigt gångläge. Inga paket, backendändringar, migreringar, modellformat eller workers.
- Krav/verifiering: R1.2/R1.3/R3.1/R3.2/R3.4/P1–P3 samt T05/T06/T07/T18 kopplas till strömavbrott, återval, generationsbyte, cachelivstid, dold geometri och kamera-/vånings-/snitt-/gång-/bildkontext. [Spårning](traceability.md#små-laddningspass-och-prioriterat-påslag-d-122), [protokoll](verification.md#d-122--små-laddningspass-och-prioritet-vid-påslag).
- Ersätter: D-121:s föreslagna val med implementation; D-102:s 12 ms-yield och omedelbara borttagning av bortvald färdig geometri ersätts. Atomisk publicering, fel/avbrottsbevarande och D-101:s revisions-/kamerakontrakt består. Enskild JSON.parse, XKT-parser och vissa SDK-/GPU-anrop är fortsatt synkrona; budget är inget hårt tidslöfte.

## Förundersökning av mjukare VS-växling

**D-121 — Prioritera återanvänd geometri vid av/på; utred mindre arbetspass för första laddningen.**

- Datum/status: 23 oktober 2026, rekommenderad inriktning efter förundersökning; inte implementerat. Källa: användarens fråga om långsam bakgrundsladdning vid VS-växling, aktuell kod, installerad SDK 2.6.114 och isolerat browserprov.
- Val/skäl: bortval förstör i dag modellen och nästa påslag bygger den igen. En begränsad cache för senaste bortvalda revision/generation angriper detta direkt. Mindre schemalagda arbetspass kan förbättra första laddningens respons. Worker är ett senare mätstyrt alternativ; nuvarande SDK-/GPU-arbete flyttas inte automatiskt.
- Konsekvens/beroenden: skilj aktivt urval från cache i ModelViewport och bevara App → ViewportHost:s revisions-/generationskontrakt. Minne behålls längre; cachegräns/livstid behöver verkliga modellprov. Dolda modeller får inte påverka bounds, picking, objekt-/våningsfilter, anteckningar, gång, sparade problem eller bildkontext. Ingen automatisk förladdning av alla discipliner rekommenderas.
- Verifiering/krav: syntetiskt A → A+VS → A → A+VS gav två VS-hämtningar. Direkt SDK-dölj/visa av samma 2 048 objekt klarade tre cykler utan ny hämtning/pageerrors. Befintligt laddningsprov passerade. R1.2/R1.3/R3.1/R3.2/R3.4/P1–P3/T05/T06/T07/T18 får föreslagna acceptansprov, ingen höjd funktionsstatus. [Utredning, källor och byggordning](model-switching.md), [spårning](traceability.md#mjukare-vs-växling-d-121), [körgränser](verification.md#d-121--mjukare-vs-växling).
- Ersätter: inget runtimebeslut. D-102:s atomiska publicering/städning och D-101:s kamera-/snittbevarande gäller fortsatt.

## Workspace-mappar efter ansvar

**D-120 — Samla komponenter, tester, CSS och hjälpkod i workspace-undermappar.**

- Datum/status: 23 oktober 2026, implementerat. Källa: användarens begäran att mycket försiktigt organisera workspace med komponent-, test- och eventuella stilmappar.
- Val/skäl: flytta 12 UI-filer till `components`, 14 enhetstestfiler till `tests`/`tests/viewports`, tre CSS-filer till `styles` och fyra hjälpfiler till `utils`. Det minskar blandningen i roten utan nya abstraktioner. `App.tsx`, `api.ts`, `types.ts` och visarnas befintliga funktionsgrupp `viewports` behåller sina platser; global CSS och e2e-/backendtester har redan separata roller.
- Konsekvens/beroenden: uppdatera relativa importer, dynamisk import i ModelProposal, PDF-testets lokala workersökväg och dokumentens kodlänkar. Vitests befintliga `src/**/*.test.ts` och TypeScripts `src` omfattar fortsatt alla enhetstester. CSS-innehåll och importordning bevaras. Inga paket, API:er, schema- eller dataändringar.
- Krav/prov: användarstyrd underhållsändring; R1–R6 behåller sin funktionsstatus. Typkontroll, samma 74 enhetstester och produktionsbygge är godkända; innehållsjämförelse visar enbart relativa sökvägsändringar i befintlig källkod. [Struktur](frontend.md#mappstruktur-d-120), [spårning](traceability.md#workspace-mappar-d-120), [körresultat och gränser](verification.md#d-120--workspace-mappar).
- Ersätter: endast tidigare platta frontendplaceringar i D-119:s karta; tidigare rensning och historik bevaras.

## En aktiv app och bevarad historik

**D-119 — En startväg via workspace; rensa isolerad äldre appkod med filvis återbyggnadsjournal.**

- Datum/status: 23 oktober 2026, genomfört efter inventering och isolerad regression; resultat och ej körda driftprov enligt [journalen](repo-audit.md#raderingsjournal-äldre-backend) och [verifieringen](verification.md#d-119--repogranskning-och-en-appversion). Källa: användarens begäran om full repoinventering, en aktiv appversion och säker rensning; granskning av Dockerfile, Compose, Railway, Vite, importer och tester.
- Val/skäl: `workspace.main:app` och `src/main.tsx → workspace/App` är aktiva startpunkter. Isolerad äldre backend/frontend-appkod raderades efter kontroll av läsare och dokumentation av återbyggnadsvägar. En gammal kodkopia är inte ett återställningskrav. Git-historik och denna journal bevarar syfte, funktion, raderingsmotiv och återimplementation.
- Klassificering: **ta bort** är genomfört för fyra backendfiler och 15 frontendfiler; **behåll** gäller aktiv runtime, migration, tester, datakit och historik; **utred** gäller eventuellt döda selektorer i aktiv `styles.css`, utan automatisk rensning. Motivet är att filens aktiva import är belagd, men varje selectors visuella användning inte är kontrollerad.
- Bevara: `workspace.legacy_import` läser gamla SQLite-/PDF-original uttryckligen utan gammal appkod. Behåll gamla databaser, original, testunderlag, `bim-data/scripts`, Fragments-experiment och relevant dokumenthistorik. Ingen automatisk migration, dataradering eller AI-/nätanrop ingår.
- Förlorad funktion får inte döljas: gammal hybridretrieval, referensregler, DOM-highlights och visionsbaserad datum-/tidslinjeberikning är inte fullt implementerade i workspace. Ny implementation kräver eget versionsbundet kontrakt och prov. D-001–D-004 är historiska nulägesbilder, inte dagens beteende. D-046:s importväg bevaras.
- Verifieringskorrigering: befintliga `evidence-live.spec.ts` öppnar nu källgruppens `<details>` igen efter omladdning före källklick. Samma test och `issue-chat-live.spec.ts` använder stabila grupplokatorer. Playwright-trace visade bevarat källinnehåll men stängd grupp respektive krympande urval och timeout; appbeteendet ändras inte. Ingen ny testfunktion införs. Sex browserfall passerade i slutomprov.
- Relationer/krav: startkedja och beroenden [karta](repo-audit.md), [backend](backend-audit.md), [frontend](frontend-audit.md), [drift](development.md), [spårning](traceability.md#en-appversion-och-historisk-kod-d-119), [kontroller](verification.md). Berör R1/R2/R5 och T01/T02/T11/T12; ändrar ingen funktionsstatus i kravmatrisen.

## Förundersökning av BIM-frågor och GraphRAG

**D-118 — Prioritera validerad frågeplan och exakt IFC-urval före utökad grafretrieval.**

- Datum/status: 23 oktober 2026, förundersökning genomförd; byggordning föreslagen, inte implementerad. Källa: användarens skärmbild, elmodellfråga, Medium-artikel och uttryckliga val ”Förundersökning och konkret byggplan”. Tre subagenter granskade backend, frontend och grafteknik.
- Fynd/skäl: strikt frågegrammatik ger `unsupported` före AI-grenen; den sparade bilden analyseras inte där. Workspace använder lokal PDF/OCR och IFC-index; LlamaParse användes i den äldre appen. Langfuse tillför mätning, inte språkförståelse. Befintligt IFC-index har redan relationer och deterministisk räkning.
- Rekommendation: P0 facit → P1 validerad frågeplan/disciplin/komponentdefinition → P2 revisionsbunden relationssökning → P3 dokumentkopplingar och valfri parseradapter → P4 jämförande verifiering. Ingen separat grafdatabas, ny GPU-stack eller omindexering ingår i förundersökningen. GraphRAG kompletterar källhämtningen; exakta beräkningar använder hela det deklarerade IFC-urvalet.
- Definition: originalet Dental El har 2 118 IfcElement och 2 389 IfcProduct, inklusive rum och rumsliga poster. Föreslagen komponentdefinition och begränsningar måste visas; varken talet eller grafen verifierar fysiska elinstallationer.
- Relationer/krav: R2.1–R2.3/P3/R4.2/RAG1/RAG4/T02/T03/T11/T17. [Byggplan och källor](../graphdatabase.md), [beroenden](dependencies.md#föreslagen-frågeplan-och-bim-graf-d-118), [spårning](traceability.md#bim-frågor-och-graphrag-d-118), [faktiska kontroller](verification.md#d-118--bim-frågor-och-graphrag). Kompletterar D-083/D-114/D-115; ersätter inget aktuellt runtimekontrakt.

## En env-mall och automatisk Langfuse-prissättning

**D-117 — Samla konfigurationen i .env.example och konfigurera befintliga OCR-språkdata.**

- Datum/status: 23 oktober 2026, genomfört. Källa: användarens begäran om ett beslut kring env-mallarna, TESSDATA_PREFIX och WORKSPACE_TRACE_PRICE-fälten.
- Val/skäl: ersätt den äldre .env.example med nuvarande workspace-mall och ta bort .env.workspace.example. En komplett delbar mall räcker; aktiv .env behåller sina nycklar och körinställningar. Ersätter D-116:s beslut att behålla det separata workspace-mallnamnet, men bevarar dess privata env och testisolering.
- OCR: svenska och engelska traineddata finns redan i lokal .runtime/tessdata. Sätt aktiv .env till den verifierade absoluta katalogen så även direkt API-/workerstart hittar data. Mallen har endast ett kommenterat exempel; Docker använder sina installerade språkpaket.
- Kostnad: Langfuses modellkatalog är standard. Ta bort tomma manuella prisfält ur mallen och Compose för att slippa dubbelt prisunderhåll. Befintligt stöd för valfria lokala, versionerade prisöverstyrningar bevaras och dokumenteras som avancerat; inga priser hittas på.
- Relationer/krav: env-mall → operatörens privata .env → befintlig dotenv-laddning → lokal OCR och Langfuse. Compose skickar fortsatt Langfuse-nycklar/flagga men inga standardprisöverstyrningar. R2.1–R2.3/RAG4/T02/T17 samt D-115:s utvecklarmätning; [drift](development.md#env-filer-d-116), [spårning](traceability.md#samlad-env-mall-d-117), [verifiering](verification.md#d-117--samlad-env-mall).

## Aktiv env och isolerad testspårning

**D-116 — Aktivera Langfuse i privat .env och behåll workspace-mallen.**

- Datum/status: 23 oktober 2026, konfigurerat och kontoautentisering verifierad. Källa: användarens ”så fixa det det i env” och fråga om env workspace kan tas bort.
- Val/skäl: använd befintliga Langfuse-nycklar i bim-main/.env; sätt exportflaggan till 1 och miljön till development om den saknas. Övriga värden bevaras. Backendens API, worker och CLI laddar .env; .env.workspace.example är en delbar installationsmall som inte laddas vid körning. Behåll mallen för reproducerbar installation; den är ingen dubbel aktiv konfiguration.
- Konsekvens/beroenden: miljöändringen används vid nästa processstart. Processmiljön har fortsatt företräde. .env är Git-ignorerad. Pytests gemensamma fixture stänger av Langfuse och lokala tracefiler per test, så aktiverad utvecklarkonfiguration inte exporterar provdata; enskilda SDK-prov aktiverar bara sina testdubblar/minnesexportörer.
- Krav/prov: D-115:s utvecklarmätning kompletteras med konfigurationsisolering. [Env-filer](development.md#env-filer-d-116), [spårning](traceability.md#env-aktivering-d-116), [faktiska prov](verification.md#d-116--env-aktivering). Inga nyckelvärden dokumenteras.

## Langfuse-integration

**D-115 — Färdigställ Langfuse-export och granskade kvalitetspoäng.**

- Datum/status: 23 oktober 2026, implementerat; efterföljande lokal aktivering verifierad enligt D-116 ovan. Källa: användarens ”implementera langfuse till detta projekt”.
- Val/skäl: återanvänd D-114:s RequestTrace, installera/lås SDK 4.18.0 och komplettera modellnamn, separata cachetoken, tokentid, felstatus samt tömning av kön vid avslut. Modell/token krävs för kostnadsberäkning.
- Kvalitet/datagräns: operatörs-CLI registrerar granskad korrekthet/källstöd 0–1 med stabila score-ID. Inga automatiska sanningspoäng eller nya HTTP-endpoints. Ingen export av promptar, svar, källtexter eller bilder. Separat OpenTelemetry-provider hindrar export från andra bibliotek.
- Relationer/beroenden: chatt och geometriskt workerjobb → observability → valfri Langfuse SDK → projektet. API/worker stänger kön. Docker installerar tilläggsfilen; Compose/miljöexemplet förmedlar serverkonfiguration. Privat .env bevaras. Avstängd/felande export fungerar utan konto.
- Omfattning/krav: utvecklarmätning och R2.1–R2.5/P3/R4.2/RAG1/RAG4/T02/T03/T11/T13/T17. [Drift](langfuse.md), [spårning](traceability.md#langfuse-d-115), [körbevis](verification.md#d-115--langfuse). Kompletterar D-114 och genomför D-111:s verktygsval för denna avgränsning. Rapportanalysens andra AI-anrop och representativ kvalitetsutvärdering återstår.

## Visuell chatt genomförande

**D-114 — Genomför bildbunden chatt och separat utvecklarspårning.**

- Datum/status: 23 oktober 2026, implementerad avgränsad leverans; [körresultat](verification.md#d-114--visuell-chatt). Källa: användarens uttryckliga begäran att implementera D-111 med subagenter på hög resonemangsnivå och separat reviewer.
- Val/skäl: återanvänd befintlig bildfångst, bloblager, generationsbundna källor och worker. Bild och metadata ska höra till samma frysta urval. Rutinmetadata flyttas till hopfällda detaljer medan relevanta fel förblir synliga.
- Beroenden: frontendens capture → validerad bildkälla → multimodalt provideranrop; backendens spårning mäter verkliga steg utan att råa bilder eller nycklar hamnar i loggar. Langfuse-export är valfri och konfigurationsstyrd.
- Gräns: bildobservation är inte verifierat geometriskt fel. Befintliga ändringar bevaras. Planens övriga delar får endast markeras genomförda när faktisk kod och prov finns.
- Krav/prov: D-111:s V0–V3 och R2.1–R2.5/P3/R4.2/RAG1/RAG4; aktuell implementation och körstatus dokumenteras i [planen](visual-chat-plan.md) och [verifieringen](verification.md).

## Sammanhörande testunderlag och Mercell

**D-112 — Pröva samband med handlingar från samma byggnad och håll Mercell som separat framtida datakälla.**

- Datum/status: 23 oktober 2026, källkartläggning klar och testplan föreslagen. Källa: användarens bild med BIM-filer men tomma ritnings-/underlagslistor, begäran om källor för samband och ett dokument om Mercells värde utan befintlig tillgång. Tre subagenter har undersökt datakällor, Mercell respektive testupplägg enligt uttrycklig beställning.
- Val/skäl: prioritera belagd projekttillhörighet, exakta original och användbara rättigheter framför fler orelaterade modeller eller svenska PDF-filer. Filförteckning, hämtad fil, bekräftad relation och godkänt appprov är skilda statusar. Samma byggnad bevisar inte samma revision.
- Plan: [källor och första paket](correlated-test-sources.md) → separat import och källkontroll → [testfall med facit utanför retrieval](cross-document-test-plan.md). Testa först text/OCR/IFC-egenskaper; visuell och geometrisk PDF–IFC-matchning kräver eget prov och förmåga. Befintliga manuella sidkopplingar är inte automatisk matchning.
- Mercell: [värdeanalysen](mercell-value.md) behandlar nordiska upphandlingar som en möjlig väg till rikare handlingar. Varken abonnemang, API-integration, komplett bilageåtkomst eller rätt till AI-användning förutsätts. Ingen kontakt, kontoanskaffning eller betalning ingår.
- Konsekvens/beroenden: externa original/utgivarvillkor → separat proveniens och granskat facit → befintlig import/indexering/sökning. Inga nya paket, API:er, scheman eller ändringar i appdata. D-053:s manifest och befintliga källrevisioner bevaras. [Relationer](dependencies.md#sammanhörande-testunderlag-d-112), [kravspårning](traceability.md#samband-mellan-underlag-d-112), [kontroller och gränser](verification.md#d-112--källor-och-testplan).

## Rensad standardkonfiguration

**D-113 — Ta bort oanvänd AWS-/S3-konfiguration från Compose och miljöexemplet.**

- Datum/status: 23 oktober 2026, implementerat. Källa: användarens ”ta bort dom grejerna som inte används t.ex aws” efter genomgång av startscript, Compose och backend.
- Val/skäl: ta bort AWS-region, credentials och S3-bucket/prefix/endpoint från Compose samt motsvarande rader i `.env.workspace.example`. Lokala profilen stänger av S3 och Compose kan dela lokal datavolym; dessa inställningar behövs inte där.
- Konsekvens/beroenden: API och separat worker delar fortsatt databas och `workspace-data:/data`. Behåll använda jobb-/uppladdnings-/worker-/devvariabler och Docker-/Railway-filer. Backendens valfria S3-stöd och `boto3` bevaras; framtida S3-drift måste konfigurera båda processerna uttryckligen. Ingen privat `.env`, data eller annan befintlig ändring rensas.
- Krav/verifiering: användarstyrd konfigurationsrensning, inget nytt funktionskrav. [Spårning](traceability.md#standardkonfiguration-d-113), [drift](development.md#rensad-standardkonfiguration-d-113), [körstatus](verification.md#d-113--rensad-standardkonfiguration). Preciserar standardpaketeringen utan att ersätta backendens lagringskontrakt.

## Föreslagen visuell chatt och utvecklarspårning

**D-111 — Koppla aktuell bild till BIM-verktyg och flytta rutindiagnostik ur svaret.**

- Datum/status: 23 oktober 2026, granskad rekommendation; inte implementerad. Källa: användarens citerade Byggblick-svar, fråga om ”langprah” för effektivitet och begäran att AI:n ska se ritning/modell, med flera utredare inklusive `Desktop/bygg`.
- Val/skäl: svar först, kompakta källor och relevanta begränsningar. Skicka fryst aktuell vy/PDF-sida tillsammans med exakta revisioner/generationer. Återanvänd IFC-index, ärendelista och geometriska jobb för kontrollerbara fakta. Textprompt/fler utdrag ensamt löser inte bildglappet.
- Föreslaget teknikval: Langfuse för utvecklarspårning och utvärdering; LangSmith är alternativ. Inget LangGraph-krav för första leveransen eftersom befintlig worker redan sköter beständiga analysjobb. Inga nya paket, konton eller externa exporter införs i granskningen.
- Kontrakt/konsekvens: separat bildkälla, capture utan problemankare, visuellt urval skilt från beräkningsurval, historik/retry/backup och spårning per request. Korta svar får inte gömma relevant partiell analys eller fel. En bild bevisar inte hela modellens geometri eller korrekt projektering.
- Relationer: App/ViewportHost/visare → fryst bildreferens → ChatPanel/API → validerat urval/verktyg → källbundet svar; trace kopplar API och worker. [Plan, källor och acceptans](visual-chat-plan.md), [beroenden](dependencies.md#föreslagen-visuell-chatt-d-111).
- Ersätter vid genomförande: endast D-081:s rutinvarningar före varje svar; fryst evidens och avbrottsstatus består. Kompletterar D-083/D-092/D-105. Nuvarande beteende är oförändrat.
- Krav/verifiering: R2.1–R2.5/P3/R4.2/RAG1/RAG4 samt T02/T03/T05/T06/T07/T11/T13/T17. [Spårning](traceability.md#föreslagen-visuell-chatt-d-111), [granskningens körbevis](verification.md#d-111--visuell-chatt-och-utvecklarspårning). Tre read-only-delgranskningar och 63 befintliga backendprov; inget godkännande av ännu obefintlig multimodal chatt.

## Renare våningsfilter i byggnadsöversikten

**D-110 — Förtydliga dropdownen och ta bort stödtext med lågt värde.**

- Datum/status: 23 oktober 2026, implementerat. Källa: användarens skärmbild och begäran om förbättrad dropdown samt mindre text under.
- Val/skäl: behåll native select med egen dekorativ pil, jämnare luft, hover och befintlig fokusmarkering. Standardvalet heter **Alla underlag**, eftersom även okopplade filer ingår. Ta bort tomtexten om saknade registrerade våningar och förklaringen under filtret för att minska brus.
- Konsekvens/beroenden: BuildingOverview-markup/CSS och befintlig lucide-ikon; samma registerfilter, våningslista och jobbknapp. Inga nya paket eller API-/dataändringar. Kompletterar D-079/D-101; IFC-våningar förblir modellnavigation. [Beteende](frontend.md#byggnadsöversikt-d-079), [spårning](traceability.md#våningsfilter-d-110).
- Kontroll: [körresultat och gränser](verification.md#d-110--våningsfilter).

## Modellplaner i filregistret

**D-109 — Behåll modellplanen som modellnavigation.**

- Datum/status: 23 oktober 2026, tillägget återtaget på användarens begäran. Källa: användaren förtydligade att önskemålet byggde på att separata ritningsfiler antogs finnas.
- Val/skäl: inga genererade modellplaner läggs i arbetsytans eller byggnadsöversiktens ritningslistor. Gånglägets bild skapas från BIM-geometrin; den är ingen registrerad ritningsfil. Det påbörjade tillägget har tagits bort.
- Konsekvens/beroenden: befintlig modellnavigation enligt D-101 och ritningsregister enligt D-079/D-084 behålls. Inga nya paket, API:er eller dataändringar. [Spårning](traceability.md#modellplaner-i-filregistret-d-109).
- Kontroll efter återtagandet: typkontroll, 69 frontendtester och produktionsbygge godkända; befintliga beroende-/chunkvarningar kvarstår. Den pågående browserkörningen avbröts och har inte körts om.

## Isolerat Fragments-prov

**D-108 — Prova publicerad Fragments-version mot verkliga original före motorbyte.**

- Datum/status: 23 oktober 2026, separat experiment; [resultat och begränsningar](fragments-experiment.md). Källa: användarens LinkedIn-länkar och uttryckliga begäran att undersöka och testa, med tidigare godkänt Sol-agentarbete.
- Val/skäl: lås Fragments 3.6.0/Three 0.186.1/web-ifc 0.0.78 i ett eget experiment. Fem verkliga original, exakt källidentitet, GUID-inventering och oberoende world-bounds jämförs tillsammans med tid, minne, avbrott och modellbyten. Leverantörens framtida range-streaming eller FPS-påstående tas inte som lokal mätning.
- Koordinater: återställ per-modell-koordinatmatrisens invers och stäng av automatisk centrering relativt först laddad modell. Det gör geometriprov oberoende av laddningsordning. Metadata-/mesh-urvalsskillnader redovisas öppet.
- Konsekvens/beroenden: original → separat web-ifc/Fragments-konvertering → lokal Three/worker-visare → IfcOpenShell-facit. Inga produktionspaket, datamigreringar eller nya app-API:er. Befintlig xeokit, semantiska index, generationer och problemankare bevaras.
- Gräns: lyckad rendering godkänner inte motorbyte. Geometrisk avvikelse, minnesretention och saknade produktfunktioner måste hanteras innan integration. En separat råmesh-brygga kan prova att bevara den befintliga geometripipelinen; den avgör inte vilken IFC-motors boolean-resultat som är fysiskt rätt.
- Utfall: 108 browsersteg inom valda gränser, men standardimportens geometrilikhet underkänd och minnesplatå obelagd. Alternativ brygga från befintlig geometri godkänd för sex verkliga objekt/3 484 trianglar, inte hela modeller. Vektorsnitt godkänt som linjeexport. Produktionsbyte genomförs inte genom experimentet.
- Relationer/krav: kompletterar D-102 utan att ersätta dess stödprofil. R1.2/R1.3/R3.1/R3.2/R3.4 och T05/T06/T07/T18; [spårning](traceability.md#fragments-prov-d-108), [beroenden](dependencies.md#fragments-prov-d-108).

## Kompakt startplatspanel

**D-107 — Gör gångstarten till en diskret, stegvis verktygspanel.**

- Datum/status: 23 oktober 2026, implementerat; [körstatus](verification.md#d-107--startplatspanel). Källa: användarens skärmbild och önskemål om professionell presentation efter jämförelse med Dalux i `Desktop/bygg`.
- Val/skäl: ersätt den centrerade frågan med en liten panel uppe till vänster, systemtypsnitt och direkt instruktion. Visa vald yta och startknapp först efter giltig träff. Det minskar skymd modell och gör nästa steg tydligt. Ögonhöjd är sekundär metadata; ogiltig träff får egen återkoppling.
- Konsekvens/beroenden: endast ModelViewport-markup/status och viewport-CSS; befintliga lucide-ikoner och systemfonter. Ytprov, golvbekräftelse, kamerastart/återställning och problemankare följer D-080/D-094/D-101. Inga nya paket, API:er eller datakontrakt. [Beteende](frontend.md#gångläge-d-080), [relationer](dependencies.md#startplatspanel-d-107).
- Evidensgräns: sparad dekompilering belägger Dalux platsval och plan→3D-koppling; officiell desktopguide belägger vyval och positionsmarkör. Vår panel är ett eget designval, ingen reproduktion av belagd Dalux-dialog. [Källor](viewer-usability-review.md#startplatspanel-d-107).
- Krav/prov: R3.1/P1–P3/T18, [spårning](traceability.md#startplatspanel-d-107). Ersätter bara presentationen av gångstarten. Original-Dalux har inte körts.

## Stora modeller och avbrytbar laddning

**D-102 — Begränsa renderlager och dubblerad modellmetadata före formatbyte.**

- Datum/status: 23 oktober 2026; implementerat, mätstatus i [stora modeller](large-models.md). Källa: användarens begäran om stabil stora-modellvisning, mätning på måldatorn, flera Sol-agenter och komprimeringsutredning utifrån en bild med ”55 KB of code”.
- Drift: aktiverat i samma lokala dataprofil efter kontroll av inaktiva jobb/chattsvar, så användaren kan använda den provade laddningsvägen. Hälsa och sju visningsmanifest godkända; [aktiveringsbevis](../bim-data/reports/viewer-activation.json). Original, miljö och generationer bevaras.
- Val/skäl: identiska RTC-ursprung per 100 m-cell möjliggör batching och undviker SDK:s alias mellan olika avrundade ursprung. 250 000 vertex per vanlig batch begränsar uppladdningsarbetet. Exakta Float64-positioner och kompakta index bevarar ytträff/gång; normaler behålls inte dubbelt i appkartan.
- Metadata: separat `view=viewer` lämnar sökindex på servern och hämtar mesh-objektmetadata via geometriströmmen. Standardmanifest och XKT-metadata bevaras. Underlags-/versionslistor behöver inte läsa stora manifestkolumner.
- Cache/skäl: en begränsad API-processcache för små oföränderliga ready-mesh-manifest undviker upprepad avkodning för artefakthämtning/modellbyte. Identitet/status kontrolleras före träff; aldrig legacyfallback eller XKT. Gränser 64 poster/8 MiB serialiserad JSON/256 KiB per post. Serverprojektion ensam gav fortfarande cirka 35 s för Sixty5-arkitekturens cirka 655 MB-index; första kalla läsningen förblir en känd gräns. Ingen beständig cache eller datamigrering införs.
- Livscykel: explicit avbrytknapp, stoppad läsare och omedelbar stagingstädning. Publicering överför ägandet till färdig scen; fel/avbrott behåller föregående fungerande vy. XKT-loader/lyssnare städas. Enskilda objekt och finalize är fortfarande synkrona.
- Konsekvens/beroenden: service/versionslista → model_generations/API → ModelViewport/meshStream/meshGeometry → xeokit samt picking/ground. Inga nya paket, format, tabeller eller ändrade original/generationer. [Kontrakt](data-and-api.md#visningsmanifest-d-102), [beroenden](dependencies.md#stora-modeller-d-102).
- Komprimering: gzip-provet minskar sju Sixty5-filer från 3,17 till 1,09 GB men inte uppackat scenminne. Gzip/XKT/instansformat införs inte genom detta beslut; framtida formatbyte kräver separat generations-/geometriverifiering. [Utredning och primärkällor](large-models.md#komprimeringsutredning).
- Krav/prov: R1.2/R1.3/R3.1/R3.2/R3.4, T05/T06/T07/T18 samt användarens nya acceptans för modellbyten, discipliner, avbrott och minnesstabilitet. [Spårning](traceability.md#stora-modeller-d-102). Ersätter D-076:s laddningsimplementation och kompletterar D-101:s atomiska scenbyte; historiska mätningar skrivs inte om.

## Säker återställning och avbruten chatt

**D-105 — Gemensam SQLite-sökväg och återförsök efter processavbrott.**

- Datum/status: 23 oktober 2026, implementerat; körbevis i [verifieringen](verification.md#d-105--återställning-och-chattomstart). Källa: användarens reproduktion av tom arbetsyta efter restore/vanlig start samt kvarhängande `streaming` efter processkrasch.
- Val/skäl: restore använder `<root>/workspace/workspace.db`, samma som standardstart med `PERSIST_DIR=<root>`. Explicit mål-URL behålls; restore ärver aldrig processens `DATABASE_URL`, som kan peka på källdatabasen. Tidigare `restored.db` flyttas inte automatiskt.
- Chatt: en 300-sekunders lease i meddelandets JSON förnyas av producenten, även under buffrad AI-text. Start, historikläsning och återspelning markerar utgångna eller äldre leaselösa strömmar `interrupted`; giltiga andra API-processers strömmar bevaras. Utgången lease eller terminal status stoppar sen publicering. Automatisk återhämtning körs vid nästa kontroll, inte av en separat timer.
- Återförsök: originalindata sparas som `retryInput` utan request-ID. UI hämtar aktuell historik, avbryter vid behov det gamla svaret och skickar en ny fråga med nytt request-ID. Kända filrevisioner, objekt och ärendeurval behålls; ny sökning kan ge ändrade index/anteckningar. Originalsvaret, dess källor och oskickat utkast bevaras. Äldre tvetydiga urval kräver uttrycklig ny fråga.
- Konsekvens/beroenden: maintenance → Database-lagring; API-livscykel/GET/SSE → `chat_recovery` → Entity; sparad request/scope → `chatRetry`/ChatPanel → befintlig cancel/stream. Inga nya paket, tabeller eller endpoints. Stoppa äldre API-versioner vid övergång eftersom de saknar lease. [Drift](development.md#återställning-och-chattomstart-d-105), [kontrakt](data-and-api.md#avbruten-chatt-och-återförsök-d-105).
- Krav/prov: R2.1–R2.3/T11/T12 och användarens två acceptansvillkor; [spårning](traceability.md#återställning-och-chattomstart-d-105). Kompletterar D-066/D-081; bevarar idempotent återspelning av samma request-ID. Ingen automatisk fortsättning av leverantörens avbrutna generering.

## Självläkande bakgrundsjobb

**D-104 — Återförsök i workerloopen och ärlig processlokal hälsa.**

- Datum/status: 23 oktober 2026, implementerat. Källa: användarens reproducerade databasfel som stoppade workern medan API visade `ok`.
- Val/skäl: fånga loopfel med avbrytbar exponentiell väntan 1–30 sekunder. Tillfälliga anslutnings-/databasfel under bearbetning lämnar jobbet till befintlig lease recovery; återkör inte en transaktion vars commit kan ha lyckats. Heartbeat återförsöker, men ägarskap och tid kontrolleras efter låsväntan. Permanent felregistrering använder samma ägarlås som publicering/cancel.
- Hälsa: `/status` provar DB och inbyggd workers tråd/progress; fel ger 503, frisk återhämtning ger 200. Separat worker anges `external`, inte påstått frisk. Ingen delad hälsotabell införs; Compose kan fortsatt starta API före worker.
- Konsekvens/beroenden: befintlig tre-claimsgräns och 120-sekunders lease kvarstår. API-lifespan, köpoll och heartbeat delar processlokal WorkerHealth; standardbibliotek och befintlig SQLAlchemy räcker. Inget schema eller original ändras. Engångskörningar och startupvalidering förblir fail-fast.
- Krav/prov: [spårning](traceability.md#självläkande-worker-d-104), [statuskontrakt](data-and-api.md#workerhälsa-d-104), [körbevis](verification.md#d-104--självläkande-worker). Ersätter konstant `ok` samt att första loop-/heartbeatfelet avslutar arbetet; övriga kö/publiceringsregler bevaras.

Granskat 22 oktober 2026 mot [kraven](../req.md), [implementationsplanen](../IMPLEMENTATION_PLAN.md) och lokal kod. Planens datum är inte ett belägg för när varje beslut fattades eller godkändes. Historiska motiv och godkännanden saknas i underlaget. Loggen skiljer observerad kod från avsedd implementation; planerade val är inte levererade funktioner.

Status: **befintligt beteende** = läst i kod, inte körverifierat här; **planeringsinriktning** = uttryckt i planen; **preliminärt/öppet** = kräver fortsatt beslut eller prov; **dagens dokumentationsbeslut** = struktur vald för denna dokumentation. D-040–D-047 anger vilka tidigare planval som preciseras eller ersätts av implementationen. Krav-ID definieras i [kravspårbarheten](traceability.md).

## Implementationsbeslut 2026-10-22

Användaren beställde implementation med parallella byggare/granskare och prioriterade **fungerande helflöden och datakorrekthet**. Följande poster beskriver utförd implementation och ersätter angivna planval för den nya arbetsytan. D-001–D-037 nedan bevaras som tidigare kartläggning/planering; deras ord ”dagens” och ”saknas” gäller tidpunkten före denna implementation.

| ID | Status | Val, skäl och källa | Konsekvens, krav och verifiering |
| --- | --- | --- | --- |
| D-040 | Implementerat | Ny separat `workspace.main:app` med `/api/v1`, Reactarbetsyta och oföränderliga blob-/versions-/generations-ID:n. Befintlig app/data bevaras för läsning och explicit migration. Källa: användarens implementationsbeställning, [schema](../bim-main/backend/workspace/core/db.py), [API](../bim-main/backend/workspace/app/main.py), [App](../bim-main/frontend/src/workspace/App.tsx). | Konkretiserar D-005/D-007/D-008/D-013/D-025/D-026/D-035; ersätter D-002–D-004 som standardappbeskrivning. Alla krav berörs. Versions-/scope-/racefall körda på SQLite och PostgreSQL; browser A→B→A körd. [Bevis](verification.md). |
| D-041 | Implementerat, ersätter preliminära D-010 | Egen liten databasbackad kö med radlås, claim-token, lease/heartbeat och högst tre försök. En kö äger retry; ingen Procrastinate-projektion eller andra kö. [worker.py](../bim-main/backend/workspace/cli/worker.py). | Valet håller jobb/publicering i samma transaktionsmodell med få driftdelar. SQLite kräver skrivlås eftersom FOR UPDATE ignoreras. Separat worker i Compose; PDF/IFC i tidsbegränsad subprocess. T01; lease/cancel/publication-race verifierade. Hög last/minne ej uppmätt. |
| D-042 | Implementerad pilotkedja, ersätter öppna motorvalet i D-009 | xeokit SDK 2.6.114 SceneModel + IfcOpenShell 0.9 till egen mesh-JSON. xeoIFC/XKT-CLI infördes inte. [converter](../bim-main/backend/workspace/models/conversion.py), [viewport](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx). | World placements, meter, IFC GlobalId/psets/våningar bevaras; en axelrotation, ingen individuell centrering. MapConversion/CRS tillämpas inte. SDK:s ytträff förfinas mot trianglar efter verifierad precisionavvikelse. R1.2–R1.4/R3–R4; verkligt genererade IFC-fixturer och browserrender/picking verifierade. Kunddiscipliner och licensval för faktisk distribution kvar att verifiera. |
| D-043 | Implementerat, preciserar D-016/D-017/D-031 | PDF använder oroterad PyMuPDF top-left-rymd i fysiska punkter; server publicerar full affine pdfToPage och metadata. Rotation nollställs endast i minnet vid extraktion. PDF.js-worker paketeras lokalt. [worker](../bim-main/backend/workspace/cli/worker.py), [PDF-transform](../bim-main/frontend/src/workspace/viewports/pdf.ts). | Ingen originaländring eller dubbel UserUnit. Kalibrering/version/sida och mätning beräknas/valideras på server. R5/R6; CropBox+Rotate+UserUnit-regression och kända mått körda, se protokoll. |
| D-044 | Implementerat avgränsat prov, preciserar D-029/D-030 | Standardläge sources: tydligt märkta källutdrag och lokala rapportnyckelord. Explicit openai aktiverar strukturerad källbunden analys/vision. Modellprov kräver kalibrerad enskild sida och skapar redigerbara segment med höjd. [intelligence](backend.md#ansvarsfördelning-d-131), [review](../bim-main/frontend/src/workspace/components/Dialogs.tsx). | Ingen påhittad felplacering eller dold installation. Höjd/segment kan ändras; varje redigering ger ny dold oföränderlig förhandsversion. Godkännande publicerar modellen. Rapportförslag kan förbli Ej placerade. R2.4/R2.5; syntetiska prov/mocks körda, liveAI/kundkvalitet ej verifierad. |
| D-045 | Implementerat första sökläge, ändrar D-028 | Ny version använder avgränsad lexikal sökning i PyMuPDF-text; gamla embeddings/LlamaParse återanvänds inte. [service.retrieve](../bim-main/backend/workspace/retrieval/search.py). | Källkorrekthet och lokal reproducerbarhet prioriterades. Hybrid/semantisk kvalitetsparitet med gamla appen är kvarstående arbete, inte bevisad förbättring. R2.1–R2.3; exakt versions-/generationsbindning verifierad, frågekorpus behövs. |
| D-046 | Implementerat, preciserar D-032 | Explicit read-only legacyinventering/import, hashbevarad kopiering och nytt index; konsistent backup med checksumkontroll och restore till tom rot/databas. [import](../bim-main/backend/workspace/cli/legacy_import.py), [maintenance](../bim-main/backend/workspace/cli/maintenance.py), [blobstore](../bim-main/backend/workspace/core/blobstore.py). | Inga gamla revisioner uppfinns och befintlig ffu.db migreras inte automatiskt. Lokalt lager eller valfritt S3; rollback kan lämna orefererad blob. T12; syntetisk import/restore/skadefall och separat S3-cache via testadapter körda. RemoteS3 och produktionrestore kvar. |
| D-047 | Implementerat, preciserar D-006/D-012/D-018/D-027 | Desktoparbetsyta med permanent högerchatt, bibliotek, dokument-/modell-/jämförelseflikar, sparade problem och kamera/filter. Modellplats och kamerabild fryses tillsammans. Gemensam valfri lösenordsgrind. [frontend](frontend.md). | Dokumentval får inte nollställa chatt, sena svar får inte byta källrevision och osparade ändringar har gemensam grind. Ingen person-RBAC. Kamera/bild gäller exakt vald modellrevision. T04/T07/T11 och valda browserflöden; full mobilredigering/offline ej verifierade. |

### D-048 — Avsluta färdig isolerad konvertering utan native shutdown-hängning

Status: implementerat 2026-10-22. Källa: slutlig PostgreSQL-testkörning och processampling visade att ett färdigt `processing-result.json` följdes av CPU-loop i ONNX Runtime `OneDsTelemetry::Shutdown`, inte i PDF-extraktionen. [processing.py](../bim-main/backend/workspace/cli/processing.py) skriver och fsync:ar resultatet efter stängda original och avslutar den disponibla barnprocessen med `os._exit`; fel flush:as till stderr och får exitkod 1. Förälderns timeout/claimkontroll är kvar. [pdf_engine.py](../bim-main/backend/workspace/documents/pdf_engine.py) stänger av oanvänd layoutfunktion och ONNX-telemetri före PDF-import enligt [officiellt API](https://onnxruntime.ai/docs/api/python/api_summary.html). Inga källbyte eller indexsemantiker ändras. Berör T01/T02 och importkedjan; slutlig omkörning redovisas i [protokollet](verification.md). Ersätter inget; kompletterar D-041/D-043. Framtida parserbyte ska återpröva native shutdown-beteendet.

### D-049 — Flytande verktyg och luftigare arbetsyta

Status: implementerat 2026-10-22. Källa: användarens nya UI-referens och önskemål att flytta verktygen från toppen till mitten längst ned. Verktyg för modell, PDF och jämförelse ligger nu i flytande dockor centrerade inom visaren. Sid-/zoomkontroller och aktiva verktygsinställningar får egna kompakta dockor; de ändrar inte PDF-sidans layout under ett drag. Kontextkort ligger uppe vänster, problemåtgärd uppe höger och chatten kvar till höger. Biblioteket är infällt som nytt standardval; tidigare sparat val respekteras. Rundat fönsterskal, tunnare flikrader och neutralare textfärger följer referensens visuella hierarki. Smala vyer använder modellikoner med tillgängliga namn och titlar; alla verktyg/våningsval ryms. Dubblerad statusrad togs bort; osparat arbete visas i kontextkort/formulär. [App](../bim-main/frontend/src/workspace/App.tsx), [skalstil](../bim-main/frontend/src/styles.css), [verktygsstil](../bim-main/frontend/src/workspace/styles/viewports.css). Inga backend-, API-, datamodells- eller paketändringar. Kompletterar D-039/D-047, preciserar D-012. Krav: R1.3/R2.1/R3.1/R4.1/R5/R6. Visuellt granskat på desktop/tablet/mobil; typkontroll, bygge och relevanta browserflöden redovisas i [protokollet](verification.md).

### D-050 — DESIGN.md:s färger och typografi i arbetsytan

Status: implementerat 2026-10-22. Källa: användaren bad uttryckligen om DESIGN.md:s detaljer i stället för den gröna stilen. Varmvit #FFFAF0, beige #E6E1D7, marinblå #0A142D och sparsam röd accent #FF1E00 ersätter den gröna temapaletten. Små primärknappar använder mörkare #D51C00 för läsbar vit text. Tektur paketeras lokalt via @fontsource-variable/tektur 5.3.0; OFL följer med i public/licenses/Tektur-OFL.txt. Rakare kort, tunnare ramar och diskretare skuggor överför designspråket till arbetsytan; landningssidans struktur/marknadsinnehåll införs inte. Layout och flytande dockor från D-049 bevaras. Kod: main.tsx, styles.css, viewports.css och frontendmanifest/lockfil. Inga backend-/API-/datamodellsändringar. Krav: R1.3/R2.1/R3.1/R4.1 och presentationen av R5/R6; visuell desktop-/mobilkontroll och relevant regression enligt verifieringsprotokollet. Kompletterar D-049 och ersätter dess olivtoner som aktuell palett.

## Historiskt nuläge vid första kartläggningen

D-001–D-004 beskriver den äldre dokumentappen före D-040. Deras gamla filhänvisningar går nu via [D-119:s journal](repo-audit.md#raderingsjournal-äldre-backend); formuleringar som ”dagens” nedan ska läsas mot den dåvarande revisionen.

| ID | Status | Beslut eller observerat beteende, källa | Konsekvens och verifiering |
| --- | --- | --- | --- |
| D-001 | Befintligt beteende | React/TypeScript/Vite och FastAPI. [Frontendmanifest](../bim-main/frontend/package.json), [historiskt API](repo-audit.md#raderingsjournal-äldre-backend). | Utgångspunkt för fortsatt arbete, inte en färdig BIM-arbetsyta. Bygg- och körresultat ska registreras separat. Gäller samtliga krav. |
| D-002 | Befintligt beteende | SQLite har `documents` och `chunks`, FTS5 och embeddings. `upload` skriver filer med filnamn, `write_index` ersätter dokument och chunks. [historiskt main.py](repo-audit.md#raderingsjournal-äldre-backend), funktionerna `init_db`, `upload`, `write_index`. | Filnamn är dagens identitet i lagringen. Misslyckad indexering kan lämna nya filbyte med gammalt index. Historiska revisioner saknas. Berör R1.1, R2.2–R2.3, R5.2, R6.1–R6.3. Föreslagen verifiering T01/T02. |
| D-003 | Befintligt beteende | Hybrid sökning kombinerar vektorer och BM25 med RRF; dokumenttaggar begränsar sökning till angivna dokument. SSE ger `citations`, `token`, `error`, `done`. [historiskt main.py](repo-audit.md#raderingsjournal-äldre-backend): `retrieve`, `build_messages`, `chat_stream`. | Grund för R2.1–R2.2. Det finns inget servervaliderat byggnads-/versionsscope. Prompten gäller FFU. Källor bär dokument-ID, chunk-ID och sida men ingen oföränderlig revision. Föreslagen verifiering T02/T03/T11. |
| D-004 | Befintligt beteende | PDF, källklick, referenser och tidslinje finns. Chattens historik ligger i React `useState`; högerpanelen kan växla innehåll. [main.tsx](../bim-main/frontend/src/main.tsx), [historisk Chat](frontend-audit.md), [historiska typer](frontend-audit.md). | R2.1 delvis stöd, inte beständig chatt. `ViewerTarget` är dokumentbaserad. Källklick använder chunk-ID som request-ID och skiljer inte upprepade klick på samma chunk. Föreslagen verifiering T02/T04/T11. |

## Leverans, stack och teknikprov

| ID | Status | Inriktning och källa | Konsekvens och verifiering |
| --- | --- | --- | --- |
| D-005 | Planeringsinriktning | Första flödet: byggnad, PDF-versioner, sparad chatt/källor och problem på ritning. Kärnpilot lägger till modellkedjan; utökad pilot lägger till ritverktyg, revisioner och rapportanalys. [Plan: Leveranser och avgränsning](../IMPLEMENTATION_PLAN.md#leveranser-och-avgränsning). | Etapp 0–4 gäller kärnflödet; 5–8 utökar/härdar det. Modell från ritning har separat prov. Se kravmatrisen för varje delkrav. |
| D-006 | Planeringsinriktning | Privat installation för ett team, gemensam projektåtkomst och desktop först. Mobil får anpassad navigation. Samma planavsnitt som D-005. | Full mobil redigering/gångnavigation, kundorganisationer, avancerade roller, samtidig samredigering och komplett offline kräver egna etapper. Scope ska ändå kontrolleras på servern, även vid direkt objekt-ID. T03. |
| D-007 | Planeringsinriktning | Behåll React/TypeScript/Vite, `react-pdf`/PDF.js och FastAPI. En `WorkspaceProvider` med reducer och små komponenter. En API-applikation med moduler, samma kodbas för API och worker. [Plan: Teknikval för hela kedjan](../IMPLEMENTATION_PLAN.md#teknikval-för-hela-kedjan). | Delade kontrakt före bred UI-utbyggnad. Ingen större stateplattform eller uppdelning i domäntjänster planeras initialt. T04; berör alla krav. |
| D-008 | Planeringsinriktning | PostgreSQL med migrationer och BlobStore: lokal disk i utveckling, S3-kompatibelt objektlager i drift. SQLite är migrationskälla. [Plan: Teknikval för hela kedjan](../IMPLEMENTATION_PLAN.md#teknikval-för-hela-kedjan). | API och worker måste nå samma original/artefakter utan gemensam containerdisk. Ingen andra aktiv projektdatabas i klient eller SQLite. T01/T12. |
| D-009 | Ersatt för pilot av D-042 | Xeokit SDK bakom liten `ModelAdapter` provas först; xeoIFC CLI till XKT/metadata är konverteringskandidat. That Open Components/Fragments är alternativ. GLB/metadata/xeokit-convert är reservväg. [Plan: Val av modellmotor och konvertering](../IMPLEMENTATION_PLAN.md#val-av-modellmotor-och-konvertering). | Motor är inte vald. Etapp 0 ska pröva riktiga A/HVAC/VS/VA-filer, koordinater, metadata, våningar, problemåteröppning och felimport; mäta tid, toppminne, artefaktstorlek, laddning/urval. Bygg sedan en integration. Licensuppgifter i planen är underlag som måste bekräftas för vald version/distribution, inte ett nytt licensbesked här. Viewer och konverterare budgeteras separat. T05. |
| D-010 | Ersatt av D-041 | PostgreSQL-baserad kö, preliminärt Procrastinate. [Plan: Teknikval för hela kedjan](../IMPLEMENTATION_PLAN.md#teknikval-för-hela-kedjan), [Import och beständiga jobb](../IMPLEMENTATION_PLAN.md#import-och-beständiga-jobb). | Lås kompatibla versioner efter prov. Kön äger körförsök/retry; appens `Job` är en projektion med domän-ID, köjobb-ID, steg och generation. Ingen andra retrykö. Konverteraren kräver egen verifierad container/runtime; Python-imagen räcker inte som belägg. T01/T05. |
| D-011 | Planeringsinriktning | Portera små regler/testhjälpare från `../bygg/rebuilds`, med typer och serverkontrakt anpassade här. [Plan: Återanvändning från byggprojekten](../IMPLEMENTATION_PLAN.md#återanvändning-från-byggprojekten). | Dalux ger fryst plats/bilagor, Deta dirty-/sparrevisioner och Viewer generationsskydd/ytträff. Egen RGB-renderare, raycaster, plattformsvärdar, filtokenregister och lokal outbox stannar som referenser. Tester därifrån är inte godkända tester i BIM. Inga hårdkodade runtimeberoenden till byggmappen. T04–T11. |
| D-012 | Planeringsinriktning | Arbetsyta med dokument/modell till vänster och permanent högerchatt. Planen anger bifogad skiss som utseendestyrande; [DESIGN.md](../DESIGN.md) är en äldre landningssidereferens. [Planens inledning](../IMPLEMENTATION_PLAN.md). | Landningssidans struktur ska inte behandlas som aktuell produktspecifikation. Själva skissen är inte dokumenterad som lokal fil i detta underlag; exakt visuell granskning kräver den. T04. |

## Identiteter, underlag och koordinater

| ID | Status | Inriktning och källa | Konsekvens och verifiering |
| --- | --- | --- | --- |
| D-013 | Planeringsinriktning | Stabil Document/Model-identitet och separata oföränderliga versioner. Original och färdiga artefakter skrivs aldrig över. Ny bearbetning ger ny generation. [Plan: Datamodell och identiteter](../IMPLEMENTATION_PLAN.md#datamodell-och-identiteter). | Filnamn är visningstext. Hash, motorversion och konfiguration identifierar återanvändbara resultat inom rätt scope. Dokument, sidor, indexgenerationer, modellmanifest och källor knyts till uttryckliga versioner. R1.1–R1.3, R2.2–R2.3, R5.2, R6.1–R6.3; T01/T02/T03. |
| D-014 | Planeringsinriktning | Fyra identiteter hålls isär: `versionId/indexGenerationId` för underlag; `entityRevision` för serveruppdatering; `draftRevision` för lokal edit; `viewEpoch/requestId` för laddning/interaktion. Samma planavsnitt som D-013. | A → B → A och upprepade källklick får nya laddnings-/request-ID. `ViewerTarget`, flikar, filkälla, React-nycklar och cachar måste revisionsnycklas. Sena svar får inte återaktivera gammal vy. T02/T04/T10/T11. |
| D-015 | Planeringsinriktning | Citation har minst `documentId`, `versionId`, `indexGenerationId`, `page`, `chunkId`, `excerpt`. Backend fryser tillåtet versions-/indexscope vid svarstart. Samma planavsnitt som D-013. | A:s svar öppnar A även när B blir aktuell. Historiskt refererade generationer/chunks bevaras vid omindexering; synligt versionsbyte ändrar inte pågående svar. R2.2–R2.3, R4.2; T02/T03. |
| D-016 | Planeringsinriktning; koordinatdetaljer öppna | PDF-geometri i PDF-punkter med gemensam koordinatadapter; API-sidor 1-baserade. Origo, axlar, CropBox, UserUnit och rotationshantering ska låsas i schemas. PDF.js viewporttransform används och inverteras för pekare. Samma planavsnitt som D-013. | Kalibrering hör till exakt version/sida. Backend räknar slutlig längd/area/omkrets med sparad kalibreringsrevision. Ny kalibrering flaggar gamla mått för omräkning utan tyst historikändring. R5.1–R5.5, R6.2; T08/T09. |
| D-017 | Planeringsinriktning | Modellankare har `modelVersionId`, lokal punkt och IFC GlobalId när det finns. `modelToBuilding`, enheter, axlar, origo och koordinatram för kamera/snitt är uttryckliga. Samma planavsnitt som D-013. | Ingen dubbel enhets-/georeferensomräkning. Spara alla modellrevisioner och filter; BCF-vy ensam räcker inte. PDF–modell kräver egen inpassning. Utan sådan visas problemet där platsen är känd. Samma GUID i ny revision är kandidat, inte automatisk flytt. R1.2–R1.4, R3.2/R3.4, R4.3; T05–T07. |
| D-018 | Planeringsinriktning | Problemregistrering fryser plats, revisioner, kamera och filter före asynkront arbete. Eventuell platsbild ska motsvara samma vy. [Plan: Datamodell och identiteter](../IMPLEMENTATION_PLAN.md#datamodell-och-identiteter). | Kameraflytt under bildtagning får inte ändra ankare/bild. Bildfel behåller utkast och synligt fel. Schemas avvisar fel dimensioner, NaN och Infinity före commit. R3.2–R3.4; T07/T10. |
| D-019 | Planeringsinriktning | Bilagor är `documentVersionReference` eller `uploadedBlob`. Befintlig revision länkas; ny fil behöver färdig blobbindning och uppladdningsstatus. Samma planavsnitt som D-018. | Samma revisionsreferens dedupliceras, men A och B av samma dokument kan båda bifogas. Problemcreate har stabilt `createRequestId` för fryst payload, unikt inom projekt. Retry returnerar samma problem; ändrad payload med samma nyckel avvisas. R3.3, R4.1–R4.2; T07. |

## Sparning, interaktion och livscykel

| ID | Status | Inriktning och källa | Konsekvens och verifiering |
| --- | --- | --- | --- |
| D-020 | Planeringsinriktning | API äger projektdata. Lokal lagring endast panelinställningar och återställbara utkast. Spara/Kassera/Avbryt skyddar flikstängning, dokumentersättning och byggnadsbyte. [Plan: Ansvar mellan frontend och backend](../IMPLEMENTATION_PLAN.md#ansvar-mellan-frontend-och-backend). | Bevarad flik kräver ingen dialog. Visa Sparar/Sparad/Kunde inte spara; fel eller ny edit behåller utkast. `entityRevision` skyddar servern med 409; kvittens gäller exakt skickad `draftRevision`, payload, objekt och version. Sen edit/undo/redo och ångrahistorik bevaras. Webbläsarvarning är reserv. T04/T10. |
| D-021 | Planeringsinriktning | ModelAdapter förbereder ny källa med laddningsgeneration; byte sker kontrollerat. Samma planavsnitt som D-020. | Fel/avbrott behåller fungerande vy. Lyckat byggnads-/revisionsbyte rensar objekturval, snitt och objektspecifika filter. Kamera återställs bara med matchande revisioner/koordinatram. T04/T05/T06. |
| D-022 | Planeringsinriktning | Objekt och punkt ska komma från samma verkliga synliga ytträff. Dolda/snitta ytor får inte väljas. Samma planavsnitt som D-020. | Nytt urval tömmer gammal metadata; punkt kan sparas utan GUID. Nytt 2D-ankare behåller inte gammalt 3D-objekt. Bakgrundsklick behåller urval; Rensa val är uttryckligt. Drag, panorering och pointercancel skapar inga pins. Tangentbordsnavigation kräver modellfokus; text i chatt flyttar inte kameran. T06. |
| D-023 | Planeringsinriktning | Modellens viewport följer behållarens storlek; grafikförlust isoleras till modellvyn med återhämtningsväg. Samma planavsnitt som D-020. | Testa riktig picking vid DPR 1/1,5/2, ändrad chattbredd och återvisad flik. Dokument/chatt fortsätter fungera; nytt objektval fungerar efter återhämtning. T06. |
| D-024 | Planeringsinriktning | PDF-annotationer förblir separat redigerbart lager; original ändras inte. Revisionsinpassning binder två exakta versioner och sidor; transform går från overlay till bas. [Plan: Teknikval för hela kedjan](../IMPLEMENTATION_PLAN.md#teknikval-för-hela-kedjan), [Föreslagna API kontrakt](../IMPLEMENTATION_PLAN.md#föreslagna-api-kontrakt), etapp 5–6 i [Genomförande och grov arbetskalkyl](../IMPLEMENTATION_PLAN.md#genomförande-och-grov-arbetskalkyl). | Spara tömmer inte lager/undo. Börja med translation, rotation och enhetlig skala; sammanfallande referenspunkter avvisas. Ingen automatisk annotationsflytt mellan revisioner. R5.1–R6.3; T08–T10. |

## Jobb, chatt, AI och kontrakt

| ID | Status | Inriktning och källa | Konsekvens och verifiering |
| --- | --- | --- | --- |
| D-025 | Planeringsinriktning | PDF-/modellimport publicerar validerad generation efter oföränderlig originalfil, versionspost och jobb. Filstatus och indexstatus är separata. [Plan: Import och beständiga jobb](../IMPLEMENTATION_PLAN.md#import-och-beständiga-jobb). | Version och köläggning samordnas transaktionellt. `queued/running/succeeded/failed/cancelled`, steg/försök/felkod, tids-/minnesgränser och kontrollerad retry krävs. Publicering är atomisk/idempotent och versionsordnad: sen V2 får inte ersätta färdig V3. Halvfärdiga/avbrutna resultat publiceras inte; föregående färdiga version behålls. Workeromstart stäms av mot kö/generationer. Uppladdning strömmas med gräns och ger 202/versionId/jobId; status pollas initialt. T01/T05. |
| D-026 | Planeringsinriktning | Alla nya vägar under `/api`; Pydantic/OpenAPI genererar TypeScript-typer. Servern validerar projekt-/byggnadstillhörighet även vid direkta ID:n. [Plan: Föreslagna API kontrakt](../IMPLEMENTATION_PLAN.md#föreslagna-api-kontrakt). | Detta är föreslagna kontrakt, inte dagens routeinventering. Familjer: workspace, dokument/versioner/filer/sidor, annotationer/kalibrering/mått, inpassning, modeller/manifest, problem/bilagor, konversationer/meddelanden, jobb och AI-förslag. T03 och respektive domäntest. |
| D-027 | Planeringsinriktning | Servern sparar chatt, historik och fryst scope. SSE-händelser binds till `conversationId`, `messageId`, `requestId`. Idempotent `POST /messages/{id}/cancel` styr stopp. Samma planavsnitt som D-026. | Dokumentbyte stoppar inte chatt. Avbruten HTTP-läsning bevisar inte stoppat AI-arbete. Terminal status får inte återöppnas av sena token. Redan färdigt svar förblir completed; avbrutet svar får beständig interrupted-status. Gammal stream får inte skriva i annat meddelande/konversation. R2.1–R2.3; T11. |
| D-028 | Ändrat för första sökläget av D-045 | Hybrid text-/vektorsökning behålls. PostgreSQL-textsökning och explicita kodmatchningar ersätter FTS5; jämför svenska frågor/tekniska koder. NumPy kan användas inom begränsat servervalt scope; pgvector införs efter behovsmätning. [Plan: Sökning och AI](../IMPLEMENTATION_PLAN.md#sökning-och-ai). | Ingen separat vektordatabas initialt. Byggnad/version väljs före ranking. Parserns sidkoppling kontrolleras mot original, även tomma/skannade sidor. Svar ska ha stöd eller säga att underlaget saknas. Dokumenttext är underlag, inte appinstruktioner. Servern äger roller/historik; FFU-prompt anpassas utan separat AI-API-byte. T02/T03. |
| D-029 | Planeringsinriktning | Rapportanalys skapar beständiga granskningsförslag med beskrivning/källsida. Placering kräver verifierbar rums-/objekt-/ritningskoppling; annars Ej placerad. Samma planavsnitt som D-028 och API-kontrakten. | Flytta, komplettera, avvisa och godkänna. Godkänn exakt sparad förslagsrevision; gammal revision ger 409. Upprepat godkännande skapar ett problem. R2.4–R2.5; T13. |
| D-030 | Preliminärt/öppet | Modell från ritningar får separat prov, 3–5 persondagar, ett avgränsat plan, angiven skala, uttryckligt objektscope och korrigerbar förhandsvisning. Samma planavsnitt som D-028. | Exempelresultat/feltyper/nytt estimat avgör fortsatt metod och implementation. Dolda installationer får inte presenteras som belagda. Full modellgenerering har inte beslutad leveransmetod eller kalkyl. R2.4–R2.5; T14. |
| D-031 | Planeringsinriktning | PDF.js-worker och stödresurser paketeras med appens egna låsta beroenden i rätt version. [Plan: Föreslagna API kontrakt](../IMPLEMENTATION_PLAN.md#föreslagna-api-kontrakt). | Den dåvarande [historiska PdfViewer](frontend-audit.md) hämtar worker från unpkg. Referensprojektets vendor-katalog/maskinsökvägar ska inte bli runtimeberoenden. Verifiera egen produktionsbyggnad, worker/textlager och exakta källsidor; T02/T04. |

## Migration, leveransbevis och dokumentation

| ID | Status | Inriktning och källa | Konsekvens och verifiering |
| --- | --- | --- | --- |
| D-032 | Planeringsinriktning | Migrera stegvis: backup av `ffu.db` och filer, fasta regressionsexempel, moduler/schemas/migrationer, explicit projekt/byggnad och första importerade version med hash. [Plan: Migration från befintlig kod](../IMPLEMENTATION_PLAN.md#migration-från-befintlig-kod). | Återanvänd bara index som bevisat matchar filbyte; annars extrahera/indexera igen. Hitta inte på gamla revisionsdatum eller överskrivna filer. Behåll gammalt ID → importerad version. Slutimport/API-byte under skrivstopp; gammal installation läsbar för återställning tills upload/sök/källor/felvägar verifierats. T01/T02/T12. |
| D-033 | Planeringsinriktning; kostnader öppna | Etappberoenden och kalkyl finns i [Genomförande och grov arbetskalkyl](../IMPLEMENTATION_PLAN.md#genomförande-och-grov-arbetskalkyl). Kostnad mäts för hela kedjan enligt [Kostnader som ska in i beslutet](../IMPLEMENTATION_PLAN.md#kostnader-som-ska-in-i-beslutet). | Kärnflöde 21–36 persondagar före slutlig härdning; utökad pilot 39–67, med cirka 20 % reserv 47–81. Separat modellgenereringsprov tillkommer. Inte offert. Budgettak för jobb, filstorlek och samtidighet beslutas efter etapp 0; kronor kräver dagskostnad, licensbesked och mätdata. UI-skal/PDF-arbete kan parallelliseras när kontrakt låsts, integration kvarstår. |
| D-034 | Planeringsinriktning | Verifiera versionsbindning, scope, generationspublicering, koordinater/mått och utvalda browserflöden i appen. Deferred-svar/testklocka/adaptrar styr racefall. [Plan: Acceptansfall för leverans](../IMPLEMENTATION_PLAN.md#acceptansfall-för-leverans). | Synlig PDF, riktig ytträff, avkodad platsbild, lagrade objekt och återöppning är bevis. Ett testgränssnitt med kopierat tillstånd kompletterar detta. Riktiga IFC-filer behövs för kvalitet/resurser. [Testkatalogen](traceability.md#föreslagen-verifiering) är förslag, inte körresultat. |
| D-035 | Planeringsinriktning | Första batchen slutar först när A kan laddas upp, besvaras och få ett problem, B laddas upp, och A:s svar/problem återöppnas rätt efter omladdning. [Plan: Första arbetsbatchen](../IMPLEMENTATION_PLAN.md#första-arbetsbatchen). | Regressioner och teknikprov först, sedan versionslagring/jobb/sparad chatt/arbetsyta. Modellmotorn ansluts därefter till samma problem-/källmodell. T01/T02/T07/T11 är centrala. Ingen implementation av batchen utfördes i dokumentationsarbetet. |
| D-036 | Dagens dokumentationsbeslut, 2026-10-22 | Kort [AGENTS.md](../AGENTS.md), repoägda [docs](README.md) och skilltriggers efter granskning av `Projects/TC/AGENTS.md`: Caveman varje svar, Karpathy vid planering/design/granskning eller oklara krav, ponytail vid kodändring, RTK före shell. Källa: användarbeställningen denna dag och TC som instruktionsreferens. | Detta är dagens dokumentationsval, inte ett historiskt teknikbeslut. TC är inget runtimeberoende. D-ID bevaras över tid; [traceability.md](traceability.md) binder krav, faktisk kod, etapp och verifiering. Logga framtida beslut och uppdatera docs, relationer, beroenden och kravspårning i samma ändring. Ändrat vägval får nytt D-ID med länk till ersatt beslut; historik raderas inte. Föreslagna test får aldrig räknas som godkända resultat. |
| D-037 | Dagens dokumentationsbeslut, 2026-10-22 | Skriv [AGENTS.md](../AGENTS.md) på engelska efter användarens önskemål om engelska agentinstruktioner. Kompletterar D-036; ersätter inget tidigare teknikval. | Fem regler och samma skilltriggers bevaras. Lokala skills är redan skrivna på engelska. Svarsspråket följer fortsatt caveman-skillen och användarens språkval. Övrig projektdokumentation förblir på svenska. Ingen prestandaförbättring är uppmätt eller utlovad. Kontroll: översättningens innebörd, antal regler och lokala länkar. Inga appkrav eller beroenden ändras. |

## BIM-RAG-analys, 22 oktober 2026

**D-038 — Källbelagd BIM-RAG-analys och preliminär sökinriktning.**

- Status: dokumentationsleverans; teknikförslagen är **preliminära, inte beslutade för implementation**.
- Källa: användaren bad om Markdown med länkade påståenden för analys mot krav och implementation. [Analysen](bim-rag-analysis.md) länkar artikel, OpenAI Docs, IfcOpenShell, krav, plan och lokala kodfunktioner.
- Val och skäl: skilj artikelobservationer, officiella fakta, observerad kod och egna rekommendationer. Föreslå hybrid-RAG med IFC-objekt och versionsbundna källor, eftersom workspace har ordmatchning men ännu inte vektorer eller modellkällor i chattens sökkedja; se K02–K06. Återanvänd befintlig versions-/förslagsgrund. Inga prestanda- eller kvalitetsvinster är uppmätta.
- Konsekvens: föreslagna framtida ändringar berör indexlagring, worker, retrieval, källschemas, SSE/historik och klientens källöppning tillsammans. Semantisk IFC-extraktion hålls separat från geometri; inga paket, modeller eller tjänster installeras här. Se [beroendeguiden](dependencies.md#föreslagna-bim-rag-beroenden).
- Krav: R1.1–R1.4, R2.1–R2.5, P1–P3 och R3.2–R4.3; berörda delar och avgränsningar i [kravkopplingen](bim-rag-analysis.md#koppling-till-krav-och-implementationsplan). RAG levererar inte i sig navigation, ritverktyg, mätning eller revisionsinpassning.
- Kod: äldre `main.py` samt workspace `service.py`, `worker.py`, `db.py`, `schemas.py`, `main.py`, `model_conversion.py` och `intelligence.py` har lästs. Ingen applikationskod ändrad i denna leverans. Kodnärvaro är inte ett godkänt krav.
- Verifiering: källgranskning och dokumentationskontroller; T15/E01–E06 är föreslagna, ej körda. Inga AI-anrop med projektdata, importjobb eller drifttester.
- Ersätter: inget. Kompletterar D-028 med BIM-RAG-förslag och nyare kodbelägg; D-029/D-030:s krav på granskning/kvalitetsprov kvarstår. Äldre nulägesposter gäller sin granskade kodväg.
- Öppet: svenska frågefacit, representativa IFC-/PDF-filer, kvalitetsgränser, OCR-/parserval, indexlagring, relationsfullständighet och budget innan teknikval låses.

## UX-prioriteringar, 22 oktober 2026

**D-039 — Modell först och tydlig koppling mellan val och information.**

- Status och källa: användarbeställd UX-inriktning i analysen, 22 oktober 2026. Användaren angav ”Visa modellen först, detaljer vid behov” och ”Tydlig koppling mellan objekt och information”, båda med högt värde. Ingen UI-implementation beställd i denna ändring.
- Val och skäl: dokumentera båda med prioritet Hög som [P07/P08](bim-rag-analysis.md#ux-prioriteringar-för-huvudflödet). Objekt-/problemval föregår fler objektspecifika inställningar. Ett klick ska göra objekt, plats, problem och underlag begripliga; det följer kravens huvudflöde.
- Konsekvens och beroenden: modellvy, urval, informationskort, platsankare och källöppning måste dela rätt objekt-/versionsidentitet. Grundnavigation, högerchatt och underlagsval ska vara tillgängliga även före objektval. Saknad modell eller koppling behöver uttryckligt tillstånd.
- Krav och kod: P1–P3, R1.3, R4.1–R4.3. Befintlig grund finns i workspace `App.tsx`, `viewports/ModelViewport.tsx` och `IssuePanel.tsx`; se [frontendguiden](frontend.md#ux-inriktning-för-fortsatt-arbete). Inga kodändringar eller nya paket.
- Verifiering: dokumentlänkar, unika ID och kravkoppling kontrollerade. Nya länkar fungerar; en befintlig länk till den saknade filen `verification.md` rapporterades separat. T16 är föreslaget, ej kört; inget krav markeras godkänt. Ersätter inget; kompletterar D-012/D-038.

## Kvar att besluta

| Fråga | Koppling | Underlag som saknas |
| --- | --- | --- |
| Produktionskvalitet, konvertering och licensväg | D-042 | Representativa disciplinfiler, distributions-/licensbesked och resursmätning. Pilotkedja implementerad. |
| Kökapacitet i målmiljön | D-041 | Egen kö verifierad på PostgreSQL16/SQLite; hög last och containerdrift återstår. |
| Geodetisk samordning och våningsmappning | D-042/D-043 | Konventioner implementerade; verkliga olika CRS/IFC MapConversion och explicita byggnadsplan-mappningar återstår. |
| Budget, storleksgränser och samtidighet | D-025/D-033 | Resursmätning, prisunderlag, lagrings-/backupbehov och budgettak. |
| Modell från ritning | D-030 | Provresultat, feltyper, användbar kvalitetsnivå och separat fortsättningskalkyl. |
| Full behörighets-/organisationsmodell utanför teaminstallationen | D-006/D-026 | Egen etapp om scope utökas; serverns projekt-/byggnadsvalidering krävs redan i piloten. |
| Exakt visuell arbetsytereferens | D-012 | Lokal åtkomlig skiss och granskning mot den; äldre DESIGN.md är inte ersättare. |

## Borttagna b-symboler

**D-051 — Ta bort dekorativa b-symboler.**

- Status: implementerat, 22 oktober 2026. Källa: användarens uttryckliga begäran med bild på den röda b-symbolen.
- Val och skäl: ta bort symbolen i sidhuvudet och chattsvar; behåll varumärkestext och källetiketter.
- Konsekvens och krav: enbart presentation av D-050; inga data-, API- eller beroendeändringar.
- Kod: workspace `App.tsx` och `ChatPanel.tsx`. Verifiering: typkontroll och produktionsbygge redovisas i verifieringsprotokollet. Ersätter inget.

## Anteckningsöversikt i modellen

**D-052 — Visa sparade modellanteckningar som bubblor med röda ledlinjer.**

- Status: implementerat och riktat verifierat, 22 oktober 2026. Källa: användarens `Screenshot 2026-10-20 at 14.15.04.png` och förtydligandet att kommentarer ska kunna väljas per plan med mera.
- Val och skäl: knappen **Anteckningar** öppnar en rullbar lista med rundade bubblor, numrerade modellpins och böjda röda SVG-linjer. Listan håller anteckningarna läsbara utan överlapp; endast synliga pins och helt synliga bubblor får ledlinjer. Klick öppnar befintligt problemkort.
- Urval: sparade modellproblem för exakt laddade modellrevisioner. Plan hämtas från ankarets `ModelObject.levelId` och manifestets våning; lika manifesthöjd inom 0,05 m följer visarens befintliga samläsning. Okänt plan ingår i Alla men inte i ett visst plan. Disciplin hämtas från den ägande modellens metadata och status från problemet. Dolda objekt ingår inte. Ingen våning gissas från punktens höjd.
- Konsekvens: visning och filter hör till den monterade modellvyn och lagras inte beständigt. **Visa alla** rensar också ett kopplat byggnadsplanfilter genom App → ViewportHost → ModelViewport, så ett matchande externt plan inte blockerar återställningen. Alla gäller fortsatt visade modeller; bibliotekets modell-/disciplinurval ändras inte. PDF-kommentarer är fortsatt annotationer; ritningsproblem och Ej placerade finns kvar i biblioteket. Inga nya paket, API- eller datamodellsändringar. Kompletterar D-039/D-047/D-049.
- Krav och kod: P1–P3, R1.3, R3.2/R3.4, R4.1–R4.3; [modellvy](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx), [bubblor och linjer](../bim-main/frontend/src/workspace/viewports/ModelNotes.tsx), [viewportkoppling](../bim-main/frontend/src/workspace/viewports/WorkspaceTabHost.tsx). T04/T06/T07: [fokuserat browserprov](../bim-main/frontend/tests/e2e/model-notes.spec.ts), godkända körresultat och avgränsningar finns i [protokollet](verification.md#d-052--anteckningsöversikt-22-oktober-2026).
- Utseende och lagerordning förfinas av D-054; urval, metadata och beständighet från detta beslut gäller fortsatt.

## Utvecklingsdata och A/B-underlag

**D-053 — Versionslåst datakit och separat A/B-underlag.**

- Status: dataleverans genomförd 22 oktober 2026 med dokumenterade kvalitetsluckor; A/B-körning och variant B återstår.
- Källa: användaren beställde hämtning/organisering enligt [AGENT_BIM_DATA.md](../AGENT_BIM_DATA.md) och valde uttryckligen ”Nuvarande chatt mot förbättrad BIM-sökning”. Faktiska resultat: [README](../bim-data/README.md), [manifest](../bim-data/manifest.csv), [kontrollrapport](../bim-data/reports/validation-summary.md).
- Val och skäl: endast DigitalHub, Sixty5, Dental Clinic, Duplex och de namngivna svenska SKR/LTU/OVK-källorna. IFC-Bench låses till `9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa`; oförändrade original och bearbetningar hålls isär. Detta ger reproducerbara jämförelser utan falska byggnads-/revisionskopplingar. Rättigheter och parse-resultat hålls åtskilda från integritet.
- Eget testval: hela Duplex hålls utanför promptjustering/träning eftersom uppdraget kräver projektbaserad generalisering. Övriga 260 IFC-frågor och nio egna svenska frågor är utvecklingsdel. Utgivarens 159/170-split redovisas separat. Av 25 granskade IFC-referenser är 13 verified, 3 inconsistent, 7 assumption_required och 2 not_checked; bara berättigade referenser räknas i A/B:s sakmått. Inget svar eller resultat har uppfunnits.
- Konsekvens/beroenden: separat `bim-data/.venv`, [pinnade datapaket](../bim-data/requirements-data.txt), lokala rådata/IFC-/PDF-bearbetningar utanför Git. Ingen ändring i appens API, databas eller runtimeberoenden i denna dataleverans. Objektindexet är inte inkopplat i chattens retrieval; se [beroenden](dependencies.md) och [A/B-protokoll](../bim-data/docs/ab-test.md).
- Krav: underlag till P1–P3, R1–R6, T02/T05/T06/T07/T08/T09/T13/T14/T15/T16; [täckningstabellen](../bim-data/docs/mvp-coverage.md) visar stöd och luckor. Inga appkrav uppgraderas till godkända genom dataleveransen.
- Verifiering: 54 originalfiler/1 085 792 227 byte, publicerade modellhashar/LTU-MD5, 27 parsade IFC och ett reproducerat parserfel; 6 PDF/20 sidor, 7 godkända SKR-skalprov; 329 aktiva frågor med bevarade ID, 10/11 LTU-rader mappade. Offline skipkontroll och åtta scriptregressioner godkända. Visuell IFC-federation, OCR, appimport, liveAI och A/B-resultat saknas uttryckligen.
- Ersätter: inget; kompletterar D-038/D-042/D-045 med verkliga underlag. Öppet: parserfel, namnmappning, matchade ritning–modell-/revisions-/skadepar, B-implementation och gränser för framtida kvalitet/prestanda.

## Kompakta kommentarer efter ny referens

**D-054 — Mindre kommentarskort och ledlinjer bakom modellrenderingen.**

Trådlager ersatt av D-057; kortets kompakta utformning gäller fortsatt.

- Status: implementerat och riktat verifierat, 22 oktober 2026. Källa: användarens svenska förtydligande och tre bifogade skärmbilder samma datum.
- Val och skäl: mindre rundade bubblor med ljus bakgrund och mjuk skugga; tunnare dämpat röda linjer med mindre böj. SVG monteras via React-portal direkt i modellens stage under transparent WebGL-canvas, så täckande modellpixlar skymmer linjerna. Kort, pins och kontroller ligger ovanpå. Det minskar modellens visuella belastning enligt referensen utan nya 3D-objekt.
- Problemkort: smalare rundat kort med **Kommentar**, status uppe till höger, eventuell bildminiatyr och kompakt platsåtergång. Källor och bilagor visas under en **Underlag**-rubrik i kort och formulär; kortets tomma underlagsdel utelämnas. Motiv: samma stödjande material behöver inte två parallella rubriker.
- Konsekvens/beroenden: visuell komposition, inte djupberäknade 3D-ledlinjer. Canvasalpha och lagerordning måste bevaras. `sources` och `attachments` behåller skilda datatyper och öppnings-/sparvägar; dokumentversion, sida, filåtkomst, platsidentitet och utkastskydd ändras inte. Inga paket, API- eller schemamigreringar.
- Krav och kod: P1–P3, R3.3/R3.4, R4.1–R4.3; [ModelNotes.tsx](../bim-main/frontend/src/workspace/viewports/ModelNotes.tsx), [ModelViewport.tsx](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx), [viewports.css](../bim-main/frontend/src/workspace/styles/viewports.css), [IssuePanel.tsx](../bim-main/frontend/src/workspace/components/IssuePanel.tsx), [styles.css](../bim-main/frontend/src/styles.css).
- Verifiering: T04/T06/T07 i utökat [anteckningsprov](../bim-main/frontend/tests/e2e/model-notes.spec.ts). Faktiskt resultat och avgränsningar redovisas i [protokollet](verification.md#d-054--kompakta-kommentarer-22-oktober-2026); tidigare D-052-resultat uppgraderas inte automatiskt.
- Ersätter: inget; förfinar presentationen i D-049/D-052. Transparent modellgeometri och verkliga kundmodeller kräver särskild visuell bedömning.

## Anteckningar bredvid objektlistan

**D-055 — Flytta anteckningsbubblor när objektlistan är öppen.**

Bubblornas sidoplacering ersatt av D-057:s högerspalt.

- Status: implementerat och riktat verifierat, 22 oktober 2026. Källa: användarens skärmbild och uttryckliga önskemål att objektlistan inte ska täcka anteckningarna.
- Val och skäl: listans öppna läge flyttar bubblornas vänsterposition från 18 till 258 px, bredvid objektpanelens 230 px och med mellanrum. Vid högst 480 px viewportbredd ligger 148 px breda bubblor 10 px från högerkanten; objektlistan får bredd `calc(100% - 190px)`, högst 190 px, och radbrutna etiketter. Objektlistans maxhöjd minskar när anteckningar visas, så den rullar ovanför filterkortet. Båda förblir öppna och klickbara. Stängning återställer vanlig placering.
- Konsekvens/beroenden: `ModelViewport` skickar `objectsOpen` till `ModelNotes` så linjernas effekt räknar om ändpunkterna omedelbart vid öppning/stängning. En ren positionsändring ger ingen säker `ResizeObserver`-signal. SVG ligger fortsatt bakom canvas enligt D-054; filter, data och sparade ankare ändras inte. Inga nya paket, API- eller schemaändringar.
- Krav och kod: P1/P2, R4.1; [ModelViewport.tsx](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx), [ModelNotes.tsx](../bim-main/frontend/src/workspace/viewports/ModelNotes.tsx), [viewports.css](../bim-main/frontend/src/workspace/styles/viewports.css).
- Verifiering: T04/T06/T07 i utökat [anteckningsprov](../bim-main/frontend/tests/e2e/model-notes.spec.ts): ingen panelöverlappning på desktop/mobil, musklick, linjeändpunkter utan kamerarörelse och återställd placering. Faktiskt resultat redovisas i [protokollet](verification.md#d-055--anteckningar-bredvid-objektlistan-22-oktober-2026).
- Ersätter: inget; förfinar D-052/D-054:s panelplacering.

## En tråd till den öppna kommentaren

**D-056 — Koppla modellpricken till högerkortet utan dubbel bubbla.**

- Status: implementerat och riktat verifierat, 22 oktober 2026. Källa: användarens skärmbild och begäran om en tråd från pricken till kommentaren till höger, utan vänsterkopian.
- Val och skäl: när rätt Kommentar-kort är öppet ersätts dess vänsterbubbla av en linje till kortets nederkant. En kort tydlig början lämnar pricken uppåt och fortsätter som en mjuk, svagare kurva. Den valda tråden ligger över modellcanvasen så den förblir sammanhängande; övriga anteckningars linjer behåller D-054:s bakre lager. Stängning återställer bubblan.
- Beroenden: kortets data-issue-id måste matcha vald anteckning. ModelNotes mäter kort och modellprick vid kamera-, storleks- och kortändring; inga skärmkoordinater sparas. Underlag, filter och objektlistans placering behålls. Inga nya paket/API-/schemaändringar.
- Krav/kod: P1/P2, R4.1; ModelNotes.tsx, IssuePanel.tsx och viewports.css. Utökat model-notes.spec.ts kontrollerar borttagen kopia, korrekt kortankare och återställning. Resultat i verification.md. Förfinar D-054/D-055.

## Verkliga underlag i den lokala arbetsytan

**D-060 — Rensa demodata och öppna verkliga källprojekt.**

- Status: klart och verifierat 22 oktober 2026; 32/32 underlag färdigbearbetade, original-/artefakthashar och återställningskopia godkända. 24 uttryckliga geometri-/CRS-varningar kvarstår enligt appaudit; utvalt browserprov redovisas i [importrapporten](../bim-data/reports/workspace-import.json) och [verifieringen](verification.md).
- Källa: användaren bad att ta bort alla demodata och ladda allt användbart i webbläsaren för att lära känna materialet. Underlag: D-053:s validerade original.
- Val och skäl: `Database.migrate()` skapar inte längre en syntetisk byggnad. Testfixturer använder explicit `seed_demo=True`; vanlig omstart återskapar inte demodata. Lokala serverns dev-endpoints stängs av. Detta gör rensningen beständig utan att ta bort uttryckliga testhjälpare.
- Rensning: 50 byggnader med verifierat demo-/test-ID eller exakt testnamnsmönster, 83 dokument och relaterade poster togs bort efter kontrollerad backup. [Städprotokollet](../bim-data/reports/browser-cleanup.json) anger urval och återställningskopia. Nedladdade källoriginal ändrades inte; återställning sker till separat tom rot/databas.
- Import: 26 parsade visnings-IFC och 6 PDF till 19 källseparerade arbetsytor. Dental Clinic MEP med parserfel och LTU:s egenskapsdefinition importeras inte som fungerande modeller. Varje LTU-komponent får egen arbetsyta så lösa objekt inte samläses som en byggnad. Svenskt underlag kopplas inte till internationella modeller. Frågor/facit/metadataregister indexeras inte som chattkällor.
- UI/drift: första synliga modeller är arkitektur där sådan finns, annars första modellen; övriga finns i biblioteket. Stora Sixty5-discipliner ska inte laddas samtidigt vid första öppning. Lokal profil använder 512 MiB uppladdningsgräns och 1 800 sekunder per konvertering, sources-läge och ingen S3. Två tillfälliga extra workers hjälpte första importen och är avslutade; ordinarie profil/omkörning har en worker. `.env`-hemligheter ändras inte. Ersatt av D-069 endast för AI-lägets hårdkodning; importresultatet ovan är historik.
- Konvertering: de tre stora återstående Sixty5-modellerna avbröts med API-cancel och köades som nya jobb efter verifierat iteratorprov. Lokal geometri återanvänds med två trådar; varje instans placeras i gemensamma meter innan Y-up-rotation. Original och 29 färdiga versioner ändras inte. Saknade triangulerade produkter ger uttryckliga varningar. Manifest/Generation anger `ifcopenshell-iterator-mesh-v2`; mesh-kontraktet är oförändrat. Motivet är att tidigare world-coords/create_shape per produkt tog över 18 minuter utan färdigt resultat. Ett avgränsat geometritest gav 19 875 objekt på 28,63 s; detta är inte hela konverteringstiden. [IfcOpenShells iterator](https://docs.ifcopenshell.org/ifcopenshell-python/geometry_processing.html) och [world-coords/cachning](https://docs.ifcopenshell.org/ifcopenshell/geometry_settings.html#use-world-coords) beskriver återanvändning och placeringsmatris.
- Kod/beroenden: [db.py](../bim-main/backend/workspace/core/db.py), testfixturer, [App.tsx](../bim-main/frontend/src/workspace/App.tsx), tomvystext i ModelViewport samt [import-/rensningsskript](../bim-data/scripts/). Inga schema-, API- eller paketändringar. Objektvisning är skild från D-059:s grundläggande lexikala metadataåtkomst; full BIM-sökning och A/B-variant B återstår. Numpy används redan av IfcOpenShell; inga nya paket.
- Krav: R1.1–R1.3/R3.1/R4, T01/T04/T05/T06. 38 backendtester, typkontroll och 14 frontendtester godkända. Bygge godkänt; faktiskt browser-/importresultat redovisas separat; uppladdning räknas inte som färdig konvertering. [Användarguide](../bim-data/docs/browser-guide.md).
- Ersätter: D-040:s implicita demo-startdata och D-047:s automatiska synlighet för samtliga modeller vid byggnadsbyte. Versions-/käll-/historikgrunden kvarstår. Kompletterar D-053, inte en implementation av A/B-variant B.

## Valfri chattkontext från aktiv flik

**D-058 — Föreslå aktivt underlag som synligt och borttagbart sökurval.**

- Status: historiskt preliminärt UX-förslag, 22 oktober 2026; ersatt av användarbeställd implementation D-059 nedan.
- Källa: användarens fråga om aktivt dokument/flik automatiskt bör följa med som valfri chattkontext, med skärmbild av modellvyn. Detaljerna nedan är agentens rekommendation.
- Val och skäl: fyll ett tomt frågeutkast från aktiv dokumentflik och visa **Sök i: dokument · revision ×** ovanför skrivfältet. Visa aktuell sida som orientering utan att implicit begränsa sökningen till den sidan. Menyn erbjuder **Aktuell flik**, **Välj underlag** och **Alla aktuella underlag**. Synligt urval gör avgränsningen begriplig.
- Livscykel: frys utkastets revision när skrivningen börjar; flikbyte ändrar inte en redan skriven fråga. Manuella val vinner över automatik. × väljer tydligt **Alla aktuella underlag** och stänger av automatiken för samtalet tills **Aktuell flik** väljs igen. Ny konversation kan börja i automatiskt läge. Skickat sökurval fryses per fråga.
- Beteende vid förslaget och beroenden: `App` skickade `activeVersionId` till `ChatPanel`, där det endast styrde hjälptext. `scope` valde exakta dokumentrevisioner eller alla aktuella indexerade dokument. Modell-/jämförelseflikar gav ingen aktiv dokumentrevision. Backendens `service.retrieve` accepterade dokument, inte modeller. D-059 tillför grundkopplingen; D-038:s bredare semantiska sökförslag återstår.
- Krav och kod: R2.1–R2.3, R1.3 och T02/T04/T11/T16; [frontend](frontend.md#föreslagen-valfri-chattkontext-från-aktiv-flik), [kravspårning](traceability.md#föreslagen-chattkontext-enligt-d-058). Ingen appkod, API, lagring eller paketlista ändrad.
- Verifiering: befintlig kod läst och dokumentlänkar kontrollerade. Beteendeproven i kravspårningen är föreslagna, inte körda. Ersätter inget; kompletterar D-027/D-039/D-047.
- Öppet: användarens val av upplägg och modell-/jämförelsekontext innan implementation. **Sök i** avser avgränsning; att prioritera aktivt underlag men samtidigt söka i alla andra kräver annat sökbeteende.

## Problemlista till höger

**D-057 — Alla modellproblem i högerspalt med samma trådform.**

- Status: implementerat och riktat verifierat, 22 oktober 2026. Källa: användarens två skärmbilder och önskemål om problem till höger samt trådlogik som bild två.
- Val/skäl: den rullbara problemlistan ligger vid högerkanten. Alla trådar använder samma geometri: kort synlig början upp från pricken, mjuk kurva till kortets nederkant. Även översiktstrådarna ligger över canvasen så de inte kapas av modellen. Detta ersätter D-054:s bakre lager och D-055:s sidoflytt.
- Öppet kort: vald bubbla ersätts av Kommentar-kortet. Övriga kort staplas nedanför det; på smal vy döljs listan medan detaljkortet är öppet och återkommer vid stängning, för att undvika överlapp. Modellprick utanför bild får ingen tråd men duplicerar inte öppet kort.
- Beroenden/krav: P1/P2, R4.1; ModelNotes.tsx och viewports.css, befintliga objekt-/versions-ID och sparvägar behålls. Gemensam thread-funktion för kort och översikt; DOM-mått räknas om efter expansion. Inga nya paket eller backendändringar.
- Verifiering: utökat model-notes.spec.ts; resultat i verification.md. Förfinar D-056 och ersätter D-054/D-055 enbart för trådlager och listans placering.

## Chattkontext och sökbart projektinnehåll

**D-059 — Koppla aktiv/öppen vy och allt projektinnehåll till dokument- och modellsökning.**

- Kompletterat av D-076: sista borttagna kontextfilen lämnar nu tomt urval; generationsbunden GUID-källa kan fokuseras utan sparad punkt. Inget nytt problemankare skapas av källklick.

- Status: implementerat 22 oktober 2026; faktisk verifiering i [protokollet](verification.md#d-059--chattkontext-och-modellsökning-22-oktober-2026).
- Källa: användaren beställde implementation efter D-058 och förtydligade att öppna flikar, laddat underlag och allt i Projektinnehåll bör vara åtkomligt. Omfattning är vald byggnads/arbetsytas oarkiverade underlag.
- Val och skäl: automatisk **Aktuell flik** med borttagbara revisionsbrickor, samt **Öppna flikar**, **Allt projektinnehåll** och **Eget urval**. Allt betyder aktuella färdiga dokument-/modellrevisioner även när de inte visas. Tidig utkastfrysning och snapshot före asynkrona anrop hindrar tysta revisionsbyten. Ett eget tomt urval breddas inte. Sista × väljer synligt hela projektet; ny konversation återställer automatik.
- Modellåtkomst: återanvänd konverteringens befintliga manifest för lexikala utdrag om registrerade plan, konverterade objekttyper, namn, ID och egenskaper. Grundläggande åtkomst kräver därmed inga nya paket, tabeller, embeddings eller omimport. Modellcitation har `kind:model` och exakt version/valfritt objekt utan falsk PDF-sida. Källklick rensar gammal geometrisk plats/bild och fokuserar revision/objekt via visaren.
- Kontrakt och beroenden: `versionIds` kan blanda PDF/modeller. Utelämnad lista väljer alla aktuella färdiga underlag även med valt problem; explicit `[]` är tom. Arkiverat/främmande scope avvisas för nya frågor, medan avslutade identiska requests återspelar sparade citationer. UI-flikar → fryst urval → byggnadsvaliderad retrieval → SSE/historik → versionsbunden källöppning måste verifieras tillsammans. Modellens faktiskt inlästa revisioner styr aktiv/öppen vy.
- Krav och kod: R1.3, R2.1–R2.3, R4.2; workspace `App`, `ChatPanel`, `chatContext`, `types`, `api`, `ViewportHost`/`ModelViewport` samt backend `service`/`main`. T02/T03/T04/T11/T16 i [kravspårningen](traceability.md#chattkontext-och-modellsökning-enligt-d-059).
- Ersätter: D-058:s preliminära detaljupplägg och D-027:s tidigare implicita problemkäll-scope när versionslistan utelämnas. Kompletterar D-038/D-045/D-047; semantisk sökning/variant B är inte levererad.
- Gränser: sökning endast i PDF-text och konverterad modellmetadata, högst sex utdrag. Saknad OCR, icke-konverterade IFC-produkter, full relationssökning och sammanräkning av byggnadstal över discipliner återstår. Bounds-centrum är navigation, inte en belagd ny ytträff. LiveAI och representativa kvalitets-/lastprov återstår.

## BIM-sökning, anteckningar och utveckling

D-061–D-063 bevarar planeringsbesluten. B0/B1 är därefter implementerade enligt D-066–D-068; B2–B5 återstår.

**D-061 — Planera objektsökning med kopplade anteckningar och versionsbundna källor.**

- Status: föreslagen planeringsinriktning, 22 oktober 2026; inte implementerat eller slutgodkänt teknikval.
- Källa: användarens begäran att läsa BIM-RAG-analysen och planera med reviewer/planner/builder, främst för BIM, anteckningar, objekt och hur saker utvecklats, även PDF-ritningar/viktiga filer. Kodbelägg K10–K15 i [byggplanen](bim-rag-analysis.md#byggplan-för-objekt-anteckningar-och-utveckling).
- Val och skäl: BIM-objektet blir nav för synligt urval, egna data, anteckningar och belagda underlagslänkar. En gemensam scoped sökfunktion betjänar chatt och träfflista. Filversion, semantikgeneration, anteckningsrevision och användaruppgift hålls isär för att varje svar ska kunna granskas.
- Konsekvens: källunion/validering, sparade problem, issueContext, SSE, frontendtyper och källöppning ändras tillsammans. Objekt utan mesh behöver informationskälla utan falsk punkt. PDF/IFC stöds först; bilagors innehåll och andra format behöver uttryckliga extraktionsadaptrar/statusar. Inga nya paket eller externa tjänster väljs här.
- Krav/kod: RAG1/RAG2/RAG4, P1–P3, R2.1–R2.3/R4.2/R5.2; berör `schemas`, `service`, `main`, `processing`/worker och workspacefrontend enligt B1/B2/B4. Implementation saknas. Föreslagen verifiering: T17/N01/N03/N05/N06 samt T15.
- Ersätter: inget; preciserar D-038 och bygger vidare på D-059. Öppet: exakt kontrakt/tabellindelning och formatinventering i B0.

**D-062 — Bevara anteckningsrevisioner före sökbarhet och skilj förändring från orsak.**

- Status: föreslagen planeringsinriktning, 22 oktober 2026. Källa: samma användarprecisering, `Entity`, `service.mutate`, create/patch/delete/accept-routes och datakitets dokumenterade revisionsluckor; [P11](bim-rag-analysis.md#historik-och-dokumentformat).
- Val och skäl: oföränderliga snapshots och tombstones skrivs atomiskt med problem-/kommentar-/bilageändringen. Befintligt tillstånd får en ärligt daterad migrationsbaslinje. Tidigare överskrivna texter förblir okända. Registreringstid, källdatum och belagd händelsetid skiljs åt.
- Konsekvens: källor kan öppna sparad anteckningsrevision och dess dåvarande bilagor/länkar efter redigering/borttagning. Bilageändring höjer även problemrevision och skapar snapshot atomiskt. Explicit A/B inom deklarerad filsläkt jämförs deterministiskt, med enheter/täckning och båda källorna. GUID-byte/oklar identitet kräver granskad mappning. Orsak kräver eget källstöd; omindexering innebär ingen belagd byggnadsändring. Inget fullständigt event sourcing-system eller ny grafdatabas beslutas.
- Krav/kod: RAG2/RAG3, R2.3/R3.2/R4.2/R5.2; `db`, `service`, mutation-/bilageroutes, framtida jämförelse och historikvy. Implementation saknas. T17/N02/N04/N08 föreslås. Verkliga kronologiska revisionspar saknas; kontrollerade regressioner märks syntetiska.
- Ersätter: inget; utökar D-013/D-015/D-020 utan att påstå att deras filhistorik redan bevarar anteckningshistorik.

**D-063 — Inför sökutbyggnaden i granskade paket med migration och aktuell baslinje.**

- Status: föreslagen arbetsordning, 22 oktober 2026. Källa: kodgranskning av `Database.migrate`, `maintenance.restore/_referenced_blobs`, D-059 samt parallella reviewer-/planner-/builderrapporter i denna beställda analys.
- Val och skäl: B0 kontrakt/journal/migration/backup → B1 objekt+anteckningar → B2 IFC-semantik → B3 tidsfrågor; B4 dokument/OCR integreras efter B1 och kan då gå parallellt med B2. Separata extraktionsprov kan börja efter B0. B5 hybrid mäts när källkedjan är stabil. Det gör objekt-/anteckningsflödet granskbart tidigt och undviker nya historikluckor.
- Konsekvens: explicit schemauppgradering och äldre backup till separat mål provas före införande. Historiska semantik-/geometri-/OCR-artefakter och bilagor får beständiga backupreferenser. Dagens PDF+manifestretrieval fryses som A; facit och holdout hålls utanför sökindex. En integratör äger gemensamma kontrakt vid parallellt byggande. Ingen tid, kostnad eller kvalitetsvinst är uppmätt.
- Krav/kod: RAG1–RAG4/T17 och R2.1–R2.3/T15; berörda filer/tester listas i [B0–B5](bim-rag-analysis.md#byggpaket-och-agentansvar). Alla funktionsprov är föreslagna. Dokumentgranskning redovisas i analysen.
- Ersätter: analysens äldre rekommenderade arbetsordning som nästa batch, inte tidigare implementerade beslut eller den historiska pilotkalkylen. Öppet: kvalitetsgränser, kapacitetsmätning och representativa revisionspar.

## Röd pil i byggnadsvalet

**D-064 — Markera byggnadsvalets nedåtpil med befintlig röd accent.**

- Status: historiskt implementerat och riktat verifierat, 22 oktober 2026; ersatt av D-065 efter användarens visuella återkoppling. Källa: användarens skärmbild av Dental Clinic och uttryckliga önskemål om röd nedåtpil för tydlighet.
- Val och skäl: `.project-picker select+svg` använder befintlig `--accent` (#FF1E00), så pilen syns tydligare medan text och byggnadsikon behåller sin färg.
- Konsekvens/beroenden: en CSS-regel i [styles.css](../bim-main/frontend/src/styles.css), samma väljare och byggnadsbyte. Inga runtime-, API-, data- eller paketändringar. Kompletterar D-050; ersätter inget.
- Krav: presentation av D-050:s befintliga kravkopplingar i [kravspårningen](traceability.md); inget nytt funktionskrav.
- Verifiering: visuell kontroll i Chrome med Dental Clinic och produktionsbygge godkända. Befintliga byggvarningar om `use client`-direktiv och modellchunk över 500 kB kvarstår. Full testsvit inte omkörd för en CSS-färgändring.

## Tydligare byggnadsval

**D-065 — Rama in byggnadsvalet och återgå till neutral pil.**

- Status: implementerat, 22 oktober 2026. Källa: användaren bad ta bort den röda pilen, göra om och förtydliga väljaren.
- Val/skäl: diskret ram och beige bakgrund avgränsar hela fältet. En större grå pil och hovermarkering gör kontrollen tydligare inom befintlig palett.
- Kod/beroenden: [styles.css](../bim-main/frontend/src/styles.css), `.project-picker`. Samma native-select i App; ikoner placeras ovanpå med `pointer-events:none` så hela fältet når väljaren. Befintliga responsiva maxbredder gäller. Inga nya paket, API- eller datakontrakt.
- Krav: presentation av D-050:s kravkopplingar i [kravspårningen](traceability.md). Ersätter D-064; färgförsökets historik bevaras.
- Verifiering: visuell kontroll i Chrome på smal vy, öppning/stängning av byggnadsmenyn och produktionsbygge godkända. Befintliga byggvarningar om `use client` och modellchunk över 500 kB kvarstår. Full testsvit inte omkörd för denna avgränsade CSS-ändring.

## B0–B1: bevarade källor och objektsökning

**D-066 — Schema 2 med append-only anteckningsrevisioner och kompatibel backup.**

- Status: implementerat 22 oktober 2026. Källa: användarens ”kör på implementera” efter B0/B1-planen, D-062/D-063 och kodgranskning av gamla mutation-/backupflöden.
- Val/skäl: ny `EntityRevision` med oföränderliga problem-/annotationssnapshotar, tombstone och dåvarande bilageuppsättning. Bilageändring höjer parentrevision atomiskt; 409/rollback/retry ger ingen falsk journalhändelse. Retired create/upload återupplivar inte borttaget innehåll. Dokumentreferens kan få eget requestId; identiska aktiva referenser tillåts inte.
- Konsekvens: nya databaser får schema 2; schema 1 kräver explicit `maintenance upgrade` med skrivstopp. Migrationsbaslinje markerar endast känd aktuell revision. Historiska bilage-URL:er och backup refererar bevarade blobbar. Schema-1-backup kan återställas/uppgraderas i separat tomt mål; original ändras inte av restore. D-060:s engångsrensning vägrar schema 2.
- Kod/beroenden: [db.py](../bim-main/backend/workspace/core/db.py), [history.py](../bim-main/backend/workspace/core/history.py), `service.create_issue/mutate`, mutation-/historikroutes och [maintenance](../bim-main/backend/workspace/cli/maintenance.py). Befintlig SQLAlchemy/JSON/BlobStore; inga nya paket.
- Krav/verifiering: RAG2/RAG3, R3.2/R3.3/R4.2/R5.2, T17/N01/N02/N07/N08. Slutresultat och lokal uppgradering redovisas i [protokollet](verification.md#d-066d-068--b0b1-22-oktober-2026). Preciserar D-062/D-063; äldre förlorad historik återställs inte.

**D-067 — Gemensam lexikal sökning med objekturval och exakt källgeneration.**

- Status: implementerat 22 oktober 2026. Källa: samma beställning, D-061/D-063 och parallell builder/reviewer-granskning.
- Val/skäl: `search.freeze_scope/rank_frozen` används av läsbar träfflista och chatt. Filgenerationer, metadata, chunktext och anteckningsrevisioner fryses före ranking. D-075 ersätter den manuella antecknings-/objektaktiveringen med automatisk kontext. Valfritt objectRef validerar modell/version/generation/GUID och begränsar till verkliga länkar; linked/project-notescope och includeNotes är synliga. Explicit tom lista breddas inte.
- Konsekvens: dokument-/modell-/anteckningskällor kan sparas i problem. `Generation.config.manifest` och generationsmedvetna modellroutes bevarar omkonverteringar; nya modellplatser fryser validerad generation även från äldre klient. En gammal generationlös citation visar sparat utdrag/original och okänd generation. Objektval har separat callback, ingen falsk ytträff. UI stage:ar även samma versions generationsbyte och behåller fungerande scen vid fel; arkiverad källa kan öppnas skrivskyddat utan att föras in i nytt sökscope.
- Kod/beroenden: [search.py](../bim-main/backend/workspace/retrieval/search.py), [model_generations.py](../bim-main/backend/workspace/models/generations.py), schemas/service/main/worker/intelligence och workspacefrontendens typer, API, chatt, problemkort samt viewport. Ingen ny indexmotor eller extern tjänst.
- Krav/verifiering: RAG1/RAG2/RAG4, R2.1–R2.3/R4.2, T17/N01/N02/N03/N06/N08; [protokoll](verification.md#d-066d-068--b0b1-22-oktober-2026). Utökar D-059 och genomför B1. Full IFC-semantik, tidsjämförelse, OCR/bilageindex och hybrid är inte genomförda av B0/B1.

**D-068 — Tidigare assistentutdrag får inte kringgå nytt sökscope.**

- Status: implementerat 22 oktober 2026. Källa: reviewer reproducerade med fake OpenAI att en tidigare citerad A-text skickades i nästa prompt trots `versionIds:[]` och tomma nya citationer.
- Val/skäl: behåll tidigare användarfrågor som samtalskontext, men skicka inte äldre assistentsvar till ny generering. Fakta kommer från den aktuella frågans frysta källor och uttryckligt vald problemkontext. Äldre källnummer kan annars felaktigt hänvisa till den nya källistan.
- Konsekvens: full historik visas och lagras fortsatt; uppföljning som endast hänvisar till en tidigare assistentformulering kan behöva mer explicit fråga/aktuellt underlag. Inget leverantörsbyte eller liveAI-anrop. Legacy requesthashar för avslutade meddelanden kan återspelas; nya payloadändringar med samma ID ger 409.
- Kod/krav/verifiering: `main.stream_message`, [test_search_evidence.py](../bim-main/backend/tests/test_search_evidence.py), R2.1–R2.3/T03/T11/T17. Fake-leverantörsprov kontrollerar att tidigare källtext inte skickas utanför nytt scope. Se [protokollet](verification.md#d-066d-068--b0b1-22-oktober-2026). Preciserar D-027/D-059; ändrar inte sparade historiska svar.

## Lokalt AI-läge

**D-069 — Låt konfigurationen styra lokal AI-chatt.**

- Status: implementerat 22 oktober 2026; lokalt API visar `aiMode=openai`/schema 2. Verklig AI-chatt passerar både med isolerat syntetiskt underlag och versionsverifierat publikt DigitalHub-underlag. Första DigitalHub-provet avvisades före körning; nytt granskat prov godkändes efter verifierad publik proveniens. Se [protokollet](verification.md#d-069--ai-läge-från-konfiguration-22-oktober-2026).
- Källa: användaren lade API-nyckel men fick fortsatt ”Lokala källutdrag — inget AI-genererat svar”, även vid fråga om rören. Läsande kontroll före ändringen visade `capabilities.aiMode=sources`; [startscriptet](../bim-data/scripts/start_workspace.sh) exporterade uttryckligen `sources`.
- Val/skäl: ta bort scriptets AI-export och behåll befintlig dotenv-prioritet: processmiljö → `bim-main/.env` → backendens standard `sources`. Lokal `.env` får uttryckligt `WORKSPACE_AI_MODE=openai` för användarens AI-chatt; befintlig nyckel bevaras. Nyckel ensam ska inte aktivera externa anrop för andra profiler.
- Konsekvens/beroenden: API/worker måste startas om efter ändrad konfiguration. Explicit `WORKSPACE_AI_MODE=sources` i processmiljön fungerar fortsatt. Inga nya paket, databas-/API-scheman eller retrievaländringar. Chatten får textfråga/källutdrag, ingen modellvy, skärmbild eller geometri; rörfel/kollisioner blir inte automatiskt analyserade.
- Kod/krav: [start_workspace.sh](../bim-data/scripts/start_workspace.sh), befintlig `main.load_dotenv/stream_message`, `worker.main` och lokal konfiguration; R2.1/T02/T11. [Konfiguration](development.md#konfiguration), [beroenden](dependencies.md#sökning-och-ai).
- Ersätter: endast D-060:s hårdkodade lokala `sources`-val. Generiskt standardläge och D-044:s uttryckliga AI-aktivering består. Kvalitet, visuell modellförståelse, full IFC-semantik och A/B återstår.

**D-070 — Svenska rörfrågor ska hitta rörtyper utan pronomenbrus.**

- Status: implementerat 22 oktober 2026; 9/9 fokuserade sökprov, 64/64 backendprov på SQLite och läsande prov mot DigitalHub godkända enligt [protokollet](verification.md#d-070--svenska-rörfrågor-22-oktober-2026).
- Källa: användarens fråga ”ser du problemet med rören” gav sanitetsobjekt med egenskapen `Anschlusswert DU`. Kodläsning visar att alla frågeord tidigare poängsattes exakt, medan svenska rörord inte matchade modellens IFC-typer.
- Val/skäl: filtrera en uttrycklig lista svenska fråge-/funktionsord före befintlig ranking. Bevara explicit versalt `DU` som teknisk term. Behåll rörformerna `rör`, `röret`, `rören`, `rörledning`, `rörledningen`, `rörledningar`, `rörledningarna` och lägg till `IfcPipeSegment`/`IfcPipeFitting` när någon av dem förekommer. Detta rättar rapporterat ordbrus även i icke-svenska modellnamn utan ny sökmotor.
- Konsekvens/beroenden: gemensam normalisering för PDF, modellmetadata och anteckningar. Frysta källor, objekt-/versionsscope, ordpoäng och topp sex består. Ingen ny dependency, embedding, B2-IFC-semantik eller geometrisk feldiagnos. Andra språk/synonymer och representativ rankingkvalitet återstår.
- Kod/krav/verifiering: [`search._query_terms`](../bim-main/backend/workspace/retrieval/search.py), [sökprov](../bim-main/backend/tests/test_search_evidence.py); R2.1/RAG1/T02/T17. Syntetiska prov omfattar exakt användarfråga/rörformer, tekniskt `DU`, stoppordsfråga, objekturval samt bevarad PDF-/anteckningsträff. Kompletterar D-059/D-067; ändrar inte historiska svar eller källbindning.

## Lärdom från missade rapporterade problem

**D-071 — Föreslagen ärendeöversikt och kontrollerade källhänvisningar.**

- Status: ursprunglig förbättringsplan, 22 oktober 2026; genomförd enligt D-072 nedan efter användarens ”fixa och testa”. Källa: användarens fortsatta konversation efter D-069/D-070, läsande meddelande-/ärendeaudit och `search.freeze_scope/rank_frozen`, `main.stream_message`, `ChatPanel`.
- Observation: två ärenderevisioner ingick i scope för ”jag rapporterad ett problem ser du det”, men svaret hade noll citationer. Nästa fråga begränsades till Arkitektur med en ingående ärenderevision; även då noll citationer. LLM-texten hänvisade ändå till [1] och räknade dialogomnämnande som rapporterat problem. Snapshot i scope är inte samma sak som levererat källutdrag.
- Förslag/skäl: hämta en strukturerad lista över sparade ärenden inom uttryckligt valt scope, utan krav på ordträff i titel/beskrivning. Återanvänd schema 2:s ID, revision, status, plats och källöppning. Rapporterat ärende är användaruppgift, inte verifierad fysisk skada; dialogomnämnande skapar inget ärende.
- Urval: gör ärendeurval begripligt separat från dokumentfliken: aktuellt underlag, valt objekt eller byggnad. Ingen tyst breddning. Tomt urval betyder ”inga i detta urval”. Valt problem följer med som synligt ID/revision.
- Källkontroll: nummer/länkar måste motsvara serverns källista; okända nummer får ingen klickbar källstatus. Serverkontroll/fallback och streaminghantering behöver hindra att ett felaktigt källsvar godkänns som färdigt. Giltigt nummer bevisar inte innehållsstöd; detta måste granskas separat. Dialog får inte uppfinnas som källa [1].
- Beroenden/krav: befintlig Entity/EntityRevision → scoped ärendehämtning → fryst källista → AI/SSE → validerad källöppning; R2.1–R2.3/R4.2/RAG1/T02/T11/T17. Ingen ny databas/indexmotor föreslås. Se [kravspårning](traceability.md#föreslagen-förbättring-efter-missade-ärenden-d-071).
- Ursprunglig verifiering före D-072: endast [läsande felsökning](verification.md#d-071--läsande-ärendeaudit-22-oktober-2026) utförd. Föreslagna regressioner är inte körda. Kompletterar D-067/D-068/D-070; gröna anslutnings-/rörprov bevisar inte ärendeöversikt eller faktastöd.

## Ärendechatt med bevarade källor

**D-072 — Lista rapporterade ärenden strukturerat och kontrollera källnummer före visning.**

- Kompletterat av D-076: uttrycklig ärendestatus filtreras före totalantal och limit.

- Status: implementerat 22 oktober 2026. Källa: användarens ”fixa och testa”, D-071 och läsande audit av missade ärenden.
- UI-reglagen nedan ersatta av [D-075](#automatisk-kontext-i-chatten); strukturerad listning och källkontroll består.
- Val/skäl: igenkända frågor om rapporterade/sparade problem och knappen Visa rapporterade problem använder samma frysta ärendeheads, men utan krav på ordpoäng. Deterministiskt svar innehåller titel, status, plats och revisionskälla; dialogomnämnande blir inget ärende. Ingen AI behövs för listningen. Vanlig dokument-/anteckningssökning är fortsatt lexikal.
- Urval: separat synligt Ärenden i väljer valda underlag eller byggnaden; utkast fryser valet. Objektfilter begränsar fortsatt till explicit objekt, tom explicit fillista ger inga källor och avstängda Anteckningar stoppar listningen. Valt problem är separat explicit kontext och får en numrerad ärenderevisionskälla även utan ordträff. Allmänna listfrågor följer listurvalet, inte ett implicit valt problem.
- Källkontroll: AI-text buffras före första token tills numrerade hänvisningar är kontrollerade. Felaktiga nummer/länkar ger märkta lokala källutdrag (`sources`); tom evidens utan valt problem besvaras lokalt utan AI. Äldre ogiltiga källnummer renderas utan klickbar länk. Cancel kontrolleras även under buffring. Syntaktisk validering bevisar inte att varje AI-påstående stöds av källans innehåll.
- Konsekvens: senare första texttoken i AI-läge; källor visas direkt och stoppknapp fungerar. Listning visar högst 50 ärenden i chatt, totalantal och uttrycklig avkortning; sök-endpointens limit gäller fortsatt. Äldre historik skrivs inte om. Fria omformuleringar utanför avgränsad avsiktsigenkänning kan behöva listknappen; ingen generell språkmodellklassificering införs.
- Kod/beroenden: `chat_evidence.py`, `search.py`, `main.py`, ChatPanel och regressioner. Entity/EntityRevision → scoped snapshots → strukturerad lista eller källkontrollerat AI-svar → SSE → EvidenceDialog. Befintliga paket och schema 2; ingen ny databas/migrering eller visuell röranalys.
- Krav/verifiering: R2.1–R2.3/R4.2/RAG1/T02/T11/T17; [körbevis](verification.md#d-072--ärendechatt-och-källkontroll-22-oktober-2026). Genomför D-071:s listning, urval och syntaktiska källkontroll; generell semantisk faktagranskning och fysisk felanalys återstår.

## Automatisk kontext i chatten

**D-075 — Låt sammanhanget styra anteckningar och ärenden.**

- Kompletterat av D-076:s tomma sista filurval och statusfilter; övrig automatisk scope-logik bevaras.

- Status: implementerat 22 oktober 2026. Källa: användarens skärmbild och besked att valen känns oprofessionella och ska baseras på kontext.
- Val/skäl: ersätt anteckningskryssruta, separat ärendeurval och listknapp med en diskret Kontext-rad. Anteckningar ingår automatiskt; valt objekt inkluderas när dess version ingår. Källrevisioner förblir synliga och manuellt filurval finns i popover för uttrycklig avgränsning. Det minskar inställningar utan att dölja underlaget.
- Avgränsning: befintlig svensk ärendeavsikt återanvänds. Allmän listfråga söker byggnaden; lokal hänvisning eller valt objekt håller sökningen lokal. Vanlig textfråga, eget urval och öppna flikar använder länkade anteckningar. Reglerna är ingen generell språkförståelse; namngivna filer väljs fortsatt i filurvalet.
- Konsekvens/beroenden: `noteScope:auto` läggs till i sök-/chattinput och löses gemensamt i `search` före frysning. API-standard `linked`, explicit tomt urval och includeNotes:false bevaras. Inga nya paket, tabeller eller externa anrop. Objekt och filrevisioner fryses med utkastet; färdig frågetext avgör lokal/allmän ärendelista vid anropet.
- Kod/krav: ChatPanel.tsx, api.ts, schemas.py, chat_evidence.py och search.py; P1/P2, R2.1–R2.3/R4.2/RAG1/T02/T11/T17. [Kontrakt](data-and-api.md#automatisk-chattkontext-d-075), [spårning](traceability.md#automatisk-chattkontext-d-075), [verifiering](verification.md#d-075--automatisk-chattkontext).
- Ersätter: D-067:s manuella antecknings-/objektaktivering och D-072:s separata ärendereglage. Deras källor, historik och övriga skydd består; D-059:s uttryckliga filurval behålls.

## Verifiering på verkliga byggnader

**D-076 — Rätta fel funna i stora verkliga modeller och skilj provtyperna åt.**

- Status: implementerat 22 oktober 2026; verifiering och kvarvarande begränsningar i [protokollet](real-buildings-verification.md). Källa: användarens begäran om omfattande manuella prov och uttryckliga invändning mot gammalt demoprojekt.
- Val/skäl: använd DigitalHub/Sixty5 i faktisk browser och jämför 13 IFC-revisioner från DigitalHub/Dental Clinic/Sixty5 mot original. Håll manuella observationer, läsande API, AI-svar och syntetiska regressioner isär; hållna Duplex-facit används inte för ändringar.
- Rättningar: filtrera erkänd ärendestatus före antal/limit; mappa avgränsade svenska objektord till IFC-typer och normalisera rörformer; sista borttagna kontextfilen ger tomt eget urval. Generiska IFC-flödestyper omklassas inte till rör. PDF-träffar behåller hela sina block och får lägre rankad kontext från samma fysiska sida, efter att en verklig OVK-anmärkning tappats vid blockgräns. Samma totala limit gäller fortsatt.
- Stora filer: läs oförändrad mesh-JSON ett objekt i taget i frontend i stället för en enda JSON-sträng. Återanvänd converter-kontraktet metadata → avslutande objects-array, browserns TextDecoder/ReadableStream och befintligt atomiskt modellbyte. Avkortad fil avvisas; reader avslutas vid avbrott. Ingen ny databas, endpoint, filrevision eller dependency.
- Objektkällor: accepterad generation plus GUID räcker för kamerafokus på renderat objekt även när källan saknar punkt. Intern ModelViewTarget skiljs från ModelLocation; sparat problem kräver fortsatt en riktig yta. Avsaknad av punkt beskrivs inte som bevis för saknad geometri. Nya/isolerade samt verkliga skrivblockerade browserprov kontrollerar detta.
- Konsekvens: Sixty5 VS på 672 852 360 byte visas efter tidigare reproducerade laddningsfel. Geometrin lagras fortsatt för rendering/picking; hög minnesåtgång och lång laddning är inte lösta i allmänhet. Vanliga språkregler är ingen full semantisk sökmotor.
- Kod/beroenden: `chat_evidence.issue_statuses` → `search.rank_frozen` → records-svar; `search._query_terms` → manifestmetadata; `ChatPanel.removeContext`; `meshStream` → `ModelViewport` staging/commit. [Frontend](frontend.md), [API](data-and-api.md), [beroenden](dependencies.md).
- Krav/verifiering: R1.3/R2.1–R2.3/R4.2/RAG1/T02/T06/T11/T17; [spårning](traceability.md), [verkliga prov](real-buildings-verification.md), [regressioner](verification.md). Ingen generell fysisk felbedömning eller komplett geometri intygas.
- AI-prov: det sista konkreta paketet stoppades först av automatisk granskning; användaren godkände därefter uttryckligen 14 lokala verifieringsdialoger och offentliga IFC-/OVK-utdrag till appens OpenAI-anslutning. Omprov stoppades separat och kördes först efter uttryckligt godkännande av nödvändiga omprov efter rättningar. Befintlig nyckel och AI-konfiguration bevaras.
- Ersätter: D-072/D-075:s oavgränsade statuslistning och D-059:s breddning vid sista borttagna kontextfil. Deras övriga scopes, snapshots och historik bevaras.

## Walk mode med planöversikt

**D-077 — Utveckla befintlig förstapersonsvy till ett tydligt gångflöde.**

- Status: föreslagen planeringsinriktning, 22 oktober 2026; ingen ny gångfunktion implementerad eller körverifierad. Källa: användarens begäran om snyggt walk mode, reviewer och plan samt referensbild med planvy/3D. [Planen](walk-mode-plan.md) äger detalj och acceptans.
- Val/skäl: välj startyta med exakt golvträff, föreslagen ögonhöjd 1,65 m och gång i world XZ på fast höjd. En liten egen controller äger input under gång; SDK styr fortsatt orbit/placering. Det ger samma hastighet för rörelseriktningarna och tydligt stopp vid tappat fokus utan privata SDK-ingrepp.
- UX: befintlig dockstil, touchstyrspak/blickyta, hastighet, ny start och Avsluta. Modellbaserad infällbar plan med positionspil efter tekniskt förprov. Detta följer bildens plan/3D-relation och appens befintliga tema. PDF som karta kräver separat verifierad inpassning; D-017 består. V1 kan gå genom väggar; kollision/golvföljning/trappor är senare arbete.
- Teknik/beroenden: App:s aktiva flik → ViewportHost → ModelViewport/controller; laddad modellversion/generation/våningsobjekt → säker ortografisk snapshot → cachad karta + SVG-pil. Ingen andra WebGL-visare/geometrikopia, nytt paket, API eller schema föreslås. SDK:s StoreyViewsPlugin kräver metadatahierarki som mesh-JSON-vägen saknar; liten manifestadapter föreslås i stället. Explicit kamera-/projektionskopia och finally-återställning krävs; lokal SDK-memento ensam räcker inte.
- Kodgrund: [ModelViewport](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx), [picking](../bim-main/frontend/src/workspace/viewports/picking.ts), [ViewportHost](../bim-main/frontend/src/workspace/viewports/WorkspaceTabHost.tsx), [App](../bim-main/frontend/src/workspace/App.tsx), [IFC-konverterare](../bim-main/backend/workspace/models/conversion.py), installerad/låst xeokit 2.6.114 och [officiellt kamera-API](https://xeokit.github.io/xeokit-sdk/typedocs/classes/CameraControl.html). Kod finns för grundnavigation, inte W0–W4:s utökning.
- Review: oberoende källgranskning fann tappad-keyup-risk, fel Q/E-hjälp, reset/scenbyteskonflikt, golvklassificering och brister i SDK:s snapshot-/mementoåterställning. Dessa är acceptansgränser i planen, inte genomförda rättningar.
- Krav/verifiering: R3.1/R1.3/R3.2/R3.4/R4.3, föreslagen T18/W18-01–08 samt befintliga T06/T07. W0 måste belägga säker snapshot/input/golv innan W3 räknas som genomförbar. Dokumentationskontroll är inte funktionsprov.
- Ersätter: inget implementerat beslut. Preciserar framtida utökning av D-042/D-047/D-049. Öppet: W0:s verkliga golv-/kart-/touch-/felprov och därefter implementation med slutreview.

## Byggnadsöversikt med grupperade underlag

**D-078 — Samla BIM-filer och ritningar i en tydlig byggnadsöversikt.**

- Status: föreslagen implementationsplan, 22 oktober 2026. Källa: användarens begäran om snygg UX/UI och gemensam plan från planerare, byggare och reviewer, med Dalux-skärmbilden `Screenshot 2026-10-21 at 11.46.27.png` som visuell referens. [Planen](building-overview-plan.md) äger detalj, skiss, byggpaket och acceptans.
- Val/skäl: byggnaden är befintlig behållare. Visa BIM-filer, registrerade ritningar och övriga underlag med explicit våningskoppling, revision och status; samma gruppering i biblioteket. Det synliggör relationerna utan ny projekt-/mappmodell. Modell förblir startvy enligt D-039; Byggnadsöversikt är en separat synlig ingång i appskalet.
- UI/teknik: återanvänd D-050:s stil, befintligt Workspace, App:s öppning/dirty-grind och en enda modellvisare. Lokalt surface-state, inga nya tabtyper/router/paket/API/schema för första leveransen. Göm arbetsyta och chatt tillsammans men bevara montering/utkast; översikten inför inget chattscope. Utöka aktivstatus med översiktsytan och prova inputstopp. Aktuell parallell arbetskod för D-077/flikstatus är grund, inte bevis för denna övergång.
- Identitet/status: exakt publicerad `currentVersionId` med ready hålls isär från senaste filversions kända status. Explicit öppning får ingen tyst fallback; modellöppning binder känd generation utan uppfunnen plats. A ska fungera när B felar. Nuvarande svar saknar beständig versions→jobbkoppling; visa känd filstatus och byggnadens jobb, inte gissad per-fil avbrottsorsak.
- Avgränsning: Ritning är registrerad dokumenttyp, inte verifierad planritning. Null-våning betyder ingen registrerad koppling. Säker planritningsklassning per version/sida och byggnadsplan↔IFC-våning behöver senare uttryckliga kontrakt; likadant beständig jobbrelation om den behövs. Inga automatiska namn-/höjdgissningar, extra geometrier eller massändringar av filtyp. RVT-import/projektmappar/medlemsroller införs inte genom referensbilden.
- Kod/beroenden: föreslagen BuildingOverview, App, LibraryPanel, Dialogs, klienttyper, styles och ViewportHost/ModelViewport. [Frontend](frontend.md#föreslagen-byggnadsöversikt-d-078), [datakontrakt](data-and-api.md#föreslagen-registerpresentation-d-078), [beroenden](dependencies.md#föreslagen-byggnadsöversikt-d-078), [gotchas](gotchas.md), [kravspårning](traceability.md#föreslagen-byggnadsöversikt-och-t19-d-078).
- Krav/verifiering: R1.1–R1.3/P1–P3/R4.2 med regressionsskydd för revisioner/ankare/utkast; föreslagen T19/O19-01–08. Tre samordnade agenter har käll- och slutgranskat planen; dokumentationskontroller redovisas i planen. Inga app-/WebGL-/PDF-/prestandatester körs för dokumentationsleveransen.
- Ersätter: inget implementerat beslut. Preciserar nästa UI-steg och bevarar D-039/D-049/D-050:s grundinriktning. Öppet: O0–O4:s implementation och faktisk acceptans; senare kontrakt för säker sidklassning.
- Ersatt delvis av D-082: chatten ska förbli synlig i byggnadsöversikten; planens övriga avgränsningar består.

## Implementerad byggnadsöversikt

**D-079 — Genomför första leveransen av byggnadsöversikten.**

- Datum/status: 23 oktober 2026, implementerad första etapp; verifiering och gränser i [protokollet](verification.md#d-079--byggnadsöversikt). Källa: användarens ”kör på implmentera” efter D-078.
- Val/skäl: följ D-078 med en metadataöversikt, återanvänt appskal och grupperade biblioteksrader. Modell är fortsatt startvy. Ingen extra modellscen, ny route, dependency eller databasmigrering.
- Relationer: Workspace → BuildingOverview/buildingContent → exakt dokumentöppning eller generationsbunden ModelViewTarget. surface-state döljer monterad arbetsyta/chatt och avaktiverar modellinput; återgång bevarar flikar/utkast. Uppladdningssvar är byggnadsbundna och får inte öppna filer i nästa byggnad.
- Status: aktuell ready-version kräver exakt currentVersionId; senaste försöket visas separat. Jobborsak gissas inte. Generisk PDF-uppladdning kräver typval; grupp kan förvälja typ och registrerat plan. Filtyp/våning ändras inte automatiskt för gamla filer.
- Kod/krav: App, BuildingOverview, buildingContent, LibraryPanel, Dialogs, klienttyper och CSS. R1.1–R1.3/P1–P3/R4.2; regressioner för revisionskällor, utkast och ankare. [Spårning](traceability.md#byggnadsöversikt-d-079).
- Ersätter: genomför D-078:s första etapp. Säker sidbunden planritningsklassning och gemensam IFC-våningsmappning är fortsatt senare kontraktsarbete. Ingen full T19-acceptans påstås utan motsvarande prov.
- Ersatt delvis av D-082: arbetsytan döljs fortsatt, medan samma chatt och breddreglage förblir synliga.

## Implementerat gångläge

**D-080 — Bygg gångläge med en inputägare och en återanvänd modellplan.**

- Datum/status: 23 oktober 2026, implementerat; slutlig verifiering redovisas i [protokollet](verification.md#d-080--gångläge). Källa: användarens ”kör på implementera” efter [D-077:s plan](walk-mode-plan.md) och oberoende reviewer.
- Val/skäl: egen liten controller äger WASD/pilar, blickdrag och touch under gång. SDK styr orbit/placering. Publika bubblande keyup-event släpper registrerade SDK-tangenter/modifierare före avstängning; enbart active=false rensar inte SDK:s interna kartor. Rörelsen normaliseras i world XZ med deltatid/tak och fast Y. Ingen SDK-patch eller ny dependency.
- Startyta: exakt triangel/normal, uppåtvänd nära horisontell yta och uttrycklig golvbekräftelse även för IfcSlab/IfcCovering. IFC-klassen ensam skiljer inte golv från tak. Möbler, rumvolymer, väggar och undersidor avvisas. Starten är 1,65 m över träffen; v1 har ingen väggkollision eller trapp-/golvfysik.
- Modellplan: samma laddade referensmodell/våning ger en cachad, ortografisk bild med egen world→pixel-matris och positionspil i skärmstorlek. Höjdfiltrera bort tak och högre plattor/beklädnader men behåll väggtoppar. Ett exakt höjdsnitt gav tomma väggar utan synkrona snittytor och ersätts av denna modellöversikt. Ingen extra WebGL-visare eller geometriimport. PDF→modell-inpassning återstår enligt D-017.
- Kamera/livscykel: explicit publik kopia av kamera/projektion; synkron planbild med finally för canvas, synlighet, snitt, kamera och snapshotläge. Aktiv flik förs från App till monterad modellvy. Fokusförlust, avbrott och scenbyte samordnas; navigationsgester skapar aldrig problemankare. Planbild/kontroller ligger i viewportens lager så canvasens koordinater inte flyttas.
- Kod/beroenden: ModelViewport, ViewportHost, App:s aktivstatus, picking samt walk/useWalkNavigation/planImage/WalkControls/WalkMap och viewport-CSS. Inget API-, schema- eller backendbyte. Faktiskt laddade modellrevisioner fortsätter styra chattens källurval.
- Krav/verifiering: R1.3/R3.1/R3.2/R3.4/R4.3 och T06/T07/T18; fokuserade matematik-/browserprov och läsande verkliga modellprov beskrivs i verifieringen. Reviewerns konkreta fynd och rättningar redovisas där; källgranskning ensam är inget runtimebevis.
- Ersätter: genomför D-077:s grund, med höjdfiltrerad modellöversikt i stället för kapade väggtoppar och explicit golvbekräftelse när IFC-underlaget inte ger golvklass. Planens övriga avgränsningar består.

## Tydligt underlag och ofullständiga chattsvar

**D-081 — Visa vad chatten använder och skilj täckning från avslutat svar.**

- Datum/status: 23 oktober 2026, implementerat med godkända avgränsade chattprov; bredare regressionsfel redovisas i [verifieringen](verification.md#d-081--chattens-underlag-och-ofullständiga-svar). Källa: användarens begäran om tydligare chattförväntningar, synligt underlag och ofullständighet, med fortsatt avsaknad av bild från öppna 3D-vyn.
- Val/skäl: visa en beständig upplysning om textunderlag och att chatten inte ser den öppna 3D-vyn. Varje svar får sitt frysta sökurval och kända begränsningar, eftersom dagens flikar och filtitlar kan ha ändrats sedan frågan. Källutdrag, sparade användaruppgifter och AI-text behåller olika lägesetiketter.
- Täckning: `searchScope.files` fryser filtitel, revision, typ och versions-ID. `searchCoverage` redovisar resultatgräns, returnerat antal och faktisk avkortning samt befintliga text-/metadata-/bilagebegränsningar. Avsaknad av avkortning betyder inte fullständig rapport, modell eller faktagranskning; lexikal sökning får inget påhittat totalantal.
- Svarsslut: `completed` betyder normalt avslutad generering/transport, inte komplett kunskap. AI:s längdgräns, innehållsfilter eller strömslut utan normalt stopp ger `incomplete` med orsak. Giltig deltext behålls; stopp och fel märks tydligt. Äldre svar utan sparad metadata får en uttrycklig upplysning i stället för dagens urval som ersättning.
- Relationer: `search.freeze_scope/rank_frozen` → sparat meddelande → första citations-SSE, slutligt done och historik/retry → ChatPanel. Inga nya paket, endpoints eller databasmigreringar; tillägg i befintliga JSON-fält. Ingen viewportbild, modellgeometri, OCR eller geometrisk felanalys införs.
- Kod/krav: search.py, main.py, ChatPanel och klientens typer/API; P3/R2.1–R2.3/R4.2/RAG1/RAG4 samt T02/T03/T11/T17. [API](data-and-api.md#chattens-underlag-och-svarsslut-d-081), [frontend](frontend.md#chattens-underlag-och-ofullständiga-svar-d-081), [spårning](traceability.md#chattens-underlag-och-ofullständiga-svar-d-081).
- Ersätter: inget urvals-/historikbeslut. Kompletterar D-059/D-067/D-072/D-075/D-076 med synlig avgränsning och sanningsenlig slutstatus. Representativ svarskvalitet och full söktäckning kvarstår som separata prov.

## Chatt i byggnadsöversikten

**D-082 — Behåll samma chatt synlig i byggnadsöversikten.**

- Datum/status: 23 oktober 2026, implementerat; körresultat redovisas i [verifieringen](verification.md#d-082--chatt-i-byggnadsöversikten). Källa: användarens begäran ”i byggnad översikt bör chatten forfrande vara kvar som chatt versionen” med skärmbild av översikten.
- Val/skäl: behåll befintlig ChatPanel och breddreglage i App:s gemensamma skal, så att chatt finns tillgänglig både vid filöversikt och arbete. Ingen separat chatt eller nytt kontextläge behövs.
- Relationer: `workspace-shell` äger chatt och breddreglage; `workspace-workarea` döljer bibliotek, arbetsflikar och problemformulär. Samma monterade komponenter bevarar kamera, samtal, strömning och utkast. Modellens `active` inkluderar fortsatt arbetsytans synlighet.
- Urval/öppning: befintliga flikrevisioner och valt objekt fortsätter styra chatten; översiktens sök-/våningsfilter påverkar bara registret. PDF-/modellkälla som kan visas öppnar arbetsytan med exakt revision/generation. EvidenceDialog behåller sparad källa; öppning av aktuellt ärende går genom `chooseIssue` och befintlig utkastgrind.
- Mobil: sidans minsta bredd sänks från 360 till 320 px så att chattens skrivfält och skicka-knapp ryms även på smal vy.
- Kod/beroenden: App och workspace-CSS; samma ChatPanel, BuildingOverview, EvidenceDialog och visare. Inga nya paket, API-routes, databasmigreringar eller modellscener. [Frontend](frontend.md#chatt-i-byggnadsöversikten-d-082), [beroenden](dependencies.md#chatt-i-byggnadsöversikten-d-082).
- Krav/verifiering: R1.1–R1.3/R2.1–R2.3/R4.2/P1–P3 samt riktade T19/T02/T07/T17; [spårning](traceability.md#chatt-i-byggnadsöversikten-d-082). Inga tidigare öppna acceptansfall godkänns genom detta beslut.
- Ersätter: D-078/D-079:s krav att gömma chatten tillsammans med arbetsytan. Övriga öppnings-, urvals- och livscykelregler består.

## Strukturerad IFC-sökning och beräkningar

**D-083 — Beräkna över hela det frysta modellurvalet.**

- Datum/status: 23 oktober 2026, implementerat; körresultat och begränsningar i verifieringsprotokollet. Källa: användarens begäran att förbättra sökindex för objekt, egenskaper, enheter och relationer samt räkna/summera hela valt underlag, med flera agenter.
- Val/skäl: separat `semanticIndex` i generationsbundet manifest inventerar alla `IfcProduct`, även utan renderingsgeometri. Typade egenskaper, deklarerade enheter och stödda relationer ersätter beroendet av renderade objekt. Originalen och äldre generationer bevaras; inget nytt paket eller databasschema behövs.
- Beräkning: strukturerade filter och count/sum körs före källimit. Summor använder verifierade SI-konverteringar; okända enheter, saknade/tvetydiga värden och ofullständigt index redovisas. Identitet är version + generation + objekt, inte deduplicerat fysiskt byggnadsobjekt. PDF räknas inte som modellobjekt.
- Chatt: avgränsad svensk frågetolkning eller explicit API-fråga väljer beräkning. Otolkade kvalificerare ger förtydligande, aldrig tyst breddning. Resultat/scope sparas och besvaras lokalt utan AI; gammalt svar återspelas oförändrat. Objekt utan visningsgeometri öppnar utdrag/original, inte en uppfunnen modellpunkt.
- Drift: äldre index förblir märkt `manifest-only` tills uttrycklig semantisk omindexering av originalet. `workspace.index_models` inventerar som standard och publicerar med `--apply` en ny generation med återanvänd verifierad mesh; ingen massändring av användardata i denna kodleverans.
- Kod/beroenden: `model_conversion` → `model_index` → generationsmanifest → `search`/`structured_search` → `main`/`chat_evidence` → ChatPanel/EvidenceDialog. `index_models` återanvänder blobkontroll och generationer.
- Krav: RAG1/R2.1–R2.3/R4.2/T02/T11/T17, se [spårning](traceability.md#strukturerad-ifc-sökning-d-083). Verifiering och kända gränser dokumenteras i [protokollet](verification.md#d-083--strukturerad-ifc-sökning).
- Ersätter: D-059/D-067/D-070:s modellmetadata som enda sökunderlag och avsaknad av scope-beräkningar. Deras versionsurval, dokument-/anteckningssökning och källhistorik består. Full IFC-schemaförståelse, embeddings, geometrisk analys och generell språkförståelse ingår inte.

## D-090 — Lokal OCR med generationsbunden textkälla

- Datum/status: 23 oktober 2026; implementerat, riktade tester och verklig extraktion körda. Källa: användarens begäran att åtgärda saknad OCR, Dental MEP och kollisions-/röranalys, med flera agenter.
- Val/skäl: befintlig PyMuPDF/Tesseract läser helt textsaknade sidor med svenska/engelska språkdata. Lokal extraktion undviker ny molntjänst och bevarar original. Låst språkcommit/SHA och explicit motorstatus gör resultat reproducerbart.
- Konsekvens/relationer: `pdf_extract` → worker → `Generation.config.pages` och chunks → search/API → OCR-märkta källor och täckning i klienten. Sidkoordinater och äldre generationer bevaras; nya index ersätter inte historiska källor. Docker behöver Tesseract/språkpaket; lokalt används setup-scriptets språkfiler. Inga nya Python-paket eller tabeller.
- Gränser: OCR-text är inte verifierade mått eller tabellrelationer. Blandade sidor med befintlig text OCR-tolkas inte. Saknade språkdata/fel redovisas per sida; ready betyder inte full täckning.
- Kod/krav/prov: [OCR-guide](ocr.md), R2.1–R2.3/RAG4/T02/T17/N06. 16/16 tidigare textsaknade verkliga sidor fick OCR-text; fem originalhashar oförändrade. Drift- och slutprov i [verifieringen](verification.md#d-090d-092--ocr-dental-och-modellanalys).
- Ersätter: tidigare aktuell uppgift om helt saknad OCR; historiska D-053/D-060/D-076-resultat ändras inte.

## D-091 — Dental MEP: verifierade disciplinexporter, skadat original bevaras

- Datum/status: 23 oktober 2026; implementerat. Parserdiagnos, full konvertering och appimport av tre separata exporter verifierade. Källa: samma användaruppdrag som D-090 och byggnadens [publicerade buildingSMART-källor](https://github.com/buildingsmart-community/Community-Sample-Test-Files/tree/7ddf57a201f88a0c213d5322b02ed15e94a60a40/IFC%202.3.0.1%20%28IFC%202x3%29/Medical-Dental%20Clinic).
- Val/skäl: originalets SHA stämmer men 655 360 NUL-byte ersätter STEP-innehåll från offset 7 340 032. Att strippa blocket eller acceptera partiellt parserresultat skulle uppfinna fullständighet. Originalet sparas oförändrat; separata Electrical/HVAC/Plumbing-exporter från samma Dental-källa får egna identiteter, hashvärden och revisioner.
- Konsekvens: `ifc_parser.open_ifc` ger korruptionsdiagnos och parser-/hashprovenance; konvertering och geometrisk analys använder samma öppningsväg. `recover_dental_mep.py` låser upstream-commit, filstorlekar och SHA, kontrollerar metadata/enheter/provgeometri samt kan köra full meshkonvertering. Ingen generell automatisk geometri-reparation införs.
- Krav/prov: R1.2/R1.4/T05; [verifiering](verification.md#d-090d-092--ocr-dental-och-modellanalys). Annan export betyder inte identisk IFC-Bench-revision. Gemensamma koordinater är inte ensamt visuell eller geodetisk samordningsverifiering.
- Ersätter: parserblockeringen kringgås med separata belagda underlag; D-053:s korrupta original blir inte godkänt.

## D-092 — Geometrisk modellanalys som beständiga granskningsjobb

- Datum/status: 23 oktober 2026; implementerat med riktade motor-/jobbtester, verklig körning och browserprov redovisas i protokollet. Källa: samma användaruppdrag som D-090.
- Val/skäl: återanvänd analysis-jobs, IfcOpenShell triangle-BVH och befintliga förslag. Geometriska skärningar, osäkra ytträffar, deklarerade portkopplingar och mätbar rörlutning separeras så metadata/AABB inte påstås vara fysisk feldiagnos. Ingen ny analysmotor eller AI-tjänst behövs.
- Konsekvens/relationer: ReviewDialog → frysta versioner/generationer → beständig kö/barnprocess → validerade modellkällor → Job.result.analysis och förslag → användarens granskning/godkännande → sparat problem. Källklick öppnar exakt generation; mätpunkter blir aldrig automatiska problemankare. Backup bevarar rapporten i databasen och tidigare modellgenerationer.
- Gränser: gemensamma engineering-koordinater antas; ingen automatisk CRS-inpassning. Avsiktliga skärningar kräver granskning. Begränsningar för objekt/trianglar/fynd, saknad geometri och ofullständiga portdata redovisas. Flödesriktning, föreskrivet fall och hydraulisk funktion verifieras inte. Chatten startar inte analysen automatiskt.
- Kod/krav/prov: [modellanalys](model-analysis.md), R1.4/R2.4/R2.5/P3/R4.2/T05/T13/T17. Motorfall och jobsäkerhet provas separat från faktiskt kundunderlag; [slutresultat](verification.md#d-090d-092--ocr-dental-och-modellanalys).
- Ersätter: generell avsaknad av separat kollisions-/röranalys. Tidigare chattbegränsning om att öppna 3D-vyn inte skickas består.

## Mall för nästa beslut


```text
D-085 — Kort titel
Status: preliminärt/öppet | planeringsinriktning | befintligt beteende
Datum och beslutsfattare: endast om belagda; annars ej dokumenterat
Källa: fil och avsnitt, kodsymbol eller uttryckligt besked
Val och skäl: belagda skäl; märk nya antaganden
Konsekvens: data, UI, API, drift och beroenden som påverkas
Krav: R… / P… i traceability.md
Kod: berörda filer och symboler; ange om implementation saknas
Verifiering: T…; föreslagen/körd, datum och faktiskt resultat
Ersätter: D-… eller inget; uppdatera gamla posten med Ersatt av
Öppet: återstående fråga, nödvändigt underlag och nästa steg
```

## Säker sidkoppling för planritningar

**D-084 — Bekräfta planritning per exakt PDF-revision och sida.**

- Datum/status: 23 oktober 2026, implementerat och riktat verifierat; omkörningar och återstående kundacceptans redovisas i protokollet. Källa: användarens begäran om säker sidkoppling i byggnadsöversikt med flera agenter samt D-078/D-079:s fortsättning.
- Val/skäl: explicit mänsklig bekräftelse binder byggnad, dokument, PDF-version, fysisk sida och en eller flera registrerade våningar. Dokumenttyp/filvåning ändras inte; blandade PDF:er kan innehålla plansidor. Ny filrevision ärver aldrig kopplingar; omindexering av samma original behåller dem.
- Beständighet: schema 2:s Entity(kind=planPage) och EntityRevision räcker utan migrering. Dokumentlås och unik versions-/sidnyckel hindrar dubbla skapanden. entityRevision ger 409 vid gamla skrivningar. Borttagning behåller inaktiv head och historik, vilket hindrar sena anrop från att återuppliva kopplingen.
- UI: en gemensam editor hålls monterad vid PDF-öppning och filtrering. Byggnadsbyte använder befintlig Spara/Kassera/Avbryt-grind. Konflikt behåller egna val men kräver granskning och ny bekräftelse. Endast bekräftade kopplingar på aktuell version utökar våningsfiltret.
- Relationer: PlanPageEditor → byggnadsbundet API → plan_pages/history → document.planPages → översiktens urval och exakt PDF-öppning. Inga nya paket, AI-anrop eller ändringar i verkliga projektdata.
- Krav/verifiering: R1.3/P1–P3/R4.2/R6.1/T19; [spårning](traceability.md#säker-sidkoppling-för-planritningar-d-084), [körstatus](verification.md#d-084--säker-sidkoppling-för-planritningar). Tre subagenter byggde/granskade backend och förberedde frontend; huvudagenten slutförde integration och browserprov.
- Ersätter: D-078/D-079:s uppskjutna sidkoppling. Generell typkorrigering, personbehörigheter, IFC-mappning och PDF→modell-inpassning ingår inte.

## Aktiverat sökindex för DigitalHub

**D-093 — Omindexera DigitalHubs befintliga modeller semantiskt.**

- Datum/status: 23 oktober 2026, genomfört och verifierat i den lokala arbetsytan. Källa: användarens ”fixa digital hyb ksk” och uttryckliga val ”Uppdatera DigitalHubs sökindex”.
- Val/skäl: använd D-083:s befintliga `workspace.index_models --building 44bfa66c-bc7f-42a4-bbbb-b95e39b37a93 --apply` för endast DigitalHubs fyra aktuella modellrevisioner. Det aktiverar strukturerad sökning över originalens produkter utan ny geometrikonvertering eller ändring av andra byggnader.
- Konsekvens/beroenden: fyra nya ready-generationer i lokal PostgreSQL med samma filversioner, meshvägar och meshhashar. Tidigare generationer, original och geometri bevaras. Befintlig chatt behåller gamla källor; omladdat underlag använder nya indexet. Inget schema-, paket- eller kodbyte behövdes.
- Krav/verifiering: RAG1/R2.1–R2.3/T02/T11/T17. 13 677 produkter kontrollerade mot IFC-original, totalt även med limit=1. Levande sökendpoint returnerar samma antal; inga AI-anrop. [Uppdatering](../bim-data/reports/digitalhub-index-update.json), [kontroll](../bim-data/reports/digitalhub-index-verification.json), [körprotokoll](verification.md#d-093--digitalhub-index).
- Ersätter: endast DigitalHubs äldre manifest som aktuellt sökunderlag; D-083:s historik och avgränsningar består. Andra befintliga modeller omindexerades inte.


## Gå i trappor och följa golv

**D-094 — Följ verkliga stödytor vid gång i trappor.**

- Status/datum: implementerat 23 oktober 2026. Källa: användarens önskemål att kunna gå uppför trapporna efter D-080. Oberoende reviewer granskade kontrakt och kod.
- Val/skäl: behåll 1,65 m ögonhöjd över synligt triangulerat stöd i stället för fast world Y. Slab/Covering/Stair/StairFlight/Ramp/RampFlight och det uttryckligen bekräftade startobjektet kan ge stöd. Höjd tas aldrig från IFC Elevation. Högst 28 cm upp, 35 cm ned och 45 graders stödlutning; rörelsen delas i högst 4 cm för att inte hoppa över vanliga trappsteg.
- Hinder: exakt horisontellt triangelprov över maximal steghöjd hindrar passage genom höga trappkanter till golvet under. Downward-provet avvisar även för höga ovansidor inom ögonhöjd. Saknat/dolt golv och stora fall stoppar rörelsen med synlig hjälp. Detta är punktbaserad golv-/stegkontroll, inte generell kroppskollision, gravitation eller fysisk säkerhetsverifiering.
- Beroenden: ModelViewport bygger ett bounds-index vid gångstart på befintliga geometriereferenser. 2 m celler och separat lista för objekt över 4096 celler begränsar indexstorleken. useWalkNavigation → ground → picking delar exakt triangelmatematik; inga nya paket, API, schema, IFC-importer eller geometrikopior. Dolda objekt/våningar används inte; visa fler våningar för en dold avsats.
- Karta: fortsatt cachad startvåning. Vid mer än 0,5 m höjdskillnad döljs pilen och annan höjd visas; ingen ny kartbild per frame, automatisk våningsmappning eller problemplats skapas.
- Krav/prov: preciserar R3.1/R1.3 och bevarar R3.2/R3.4. T18:s trappdel enligt [körprotokollet](verification.md#d-094--trappor-och-golvföljning). Syntetisk trappa/avsats och ramper är körda; verkliga kundtrappor och stora modellers gångprestanda är inte godkända genom dessa prov.
- Ersätter: D-080:s fasta gånghöjd och avsaknad av trapp-/golvföljning. Dess övriga input-, kamera-, ankar- och fysikavgränsningar består.

## Toppfältets vyval

**D-095 — En Arbetsyta-knapp, avdelare mellan vyer och orange valkant.**

- Datum/status: 23 oktober 2026, implementerat. Källa: användarens skärmbild och uttryckliga begäran i denna ändring.
- Val/skäl: ta bort den dubblerade vänstra Arbetsyta-texten; placera en dekorativ avdelare mellan Byggnadsöversikt och högra Arbetsyta. Orange kant (`#f97316`) gör aktiv vy synlig enligt önskemålet. Avdelaren döljs för hjälpmedel och hålls synlig på smal skärm.
- Konsekvens/beroenden: App:s befintliga `surface`/`aria-pressed` styr fortsatt navigering och montering; ändringen är markup/CSS utan nya paket, API:er eller datakontrakt. [Frontend](frontend.md#toppfältets-vyval-d-095).
- Krav/verifiering: P1–P3/T19; [spårning](traceability.md#toppfältets-vyval-d-095), [körprotokoll](verification.md#d-095--toppfältets-vyval). Ersätter endast toppfältets tidigare visuella placering och svarta valkant.

## Gemensam indexuppdatering för samtliga aktiva underlag

**D-096 — Aktivera aktuella sökindex för alla befintliga modeller och dokument.**

- Datum/status: 23 oktober 2026, genomfört och verifierat: 29 modeller, sex PDF-källor; [körbevis](verification.md#d-095--index-för-alla-aktiva-underlag). Källa: användarens ”fixa det åt alla källor/modeler vi har”.
- Val/skäl: inventera samtliga aktuella oarkiverade underlag, 29 IFC-modeller och sex PDF-versioner. Publicera semantiska generationer för 22 återstående äldre modeller; sju har redan aktuella index. Uppdatera den enda PDF-versionen med äldre parser; fem har redan OCR-index. Detta använder befintliga D-083/D-090-flöden utan ny datamodell eller kodändring.
- Konsekvens/beroenden: lokal PostgreSQL, hashkontrollerade IFC-/PDF-original och generationsbunden sökning. Modellgeometri återanvänds; tidigare källgenerationer, original och historiska citationer bevaras. Aktuellt urval omfattar importerade underlag, inte nedladdade råfiler som aldrig importerats eller arkiverad historik.
- Krav/verifiering: RAG1/R2.1–R2.3/T02/T11/T17. Kontrollera varje modells produktantal mot original och levande sök-API med limit=1; varje PDF:s sidtäckning och textträff. [Inventering](../bim-data/reports/all-index-inventory.json), [modelluppdatering](../bim-data/reports/all-model-index-update.json), [PDF-uppdatering](../bim-data/reports/all-pdf-index-update.json). Faktiskt resultat dokumenteras separat.
- Ersätter: D-093:s kvarvarande äldre aktuella index i andra byggnader. Full IFC-schemaförståelse, fysisk deduplicering, generell språkförståelse och geometrisk bedömning följer fortsatt respektive funktions gränser.

## Föreslagen förenkling av modellnavigation

**D-099 — En modellväljare och separata underlagsfilter.**

- Datum/status: 23 oktober 2026; ursprungligen föreslagen inriktning. Genomförd senare genom D-101; dåvarande runtimebedömning nedan bevaras som historik. Källa: användarens fråga om dubbla våningsknappar och begäran om Dalux-utredare samt oberoende subagentbedömningar.
- Val/skäl: behåll nedre högra IFC-väljaren, ta bort övre registerväljaren och skilj bibliotekets vånings-/disciplinfilter från scenens urval. Anteckningar följer modellvåningen. Nuvarande olika ID-domäner, villkorad förtur och tomt DigitalHub-register gör reglagen missvisande. Detta är granskningsgruppens rekommendation, inte användarens godkännande av hela byggplanen.
- Konsekvens/beroenden: framtida ändring berör App → LibraryPanel/ViewportHost → ModelViewport, anteckningar, återställning och gång. Första paketet kräver inga nya paket/API:er; senare gemensam våningsmappning och PDF→3D kräver egna kontrakt. Bevara modellgenerationer, problemvyer och D-084:s revisionsbundna sidkoppling.
- Prioritering: först kontrollernas ansvar, återställning och helskärm; sedan säkra gemensamma våningar, modellplan/3D och fullständig objektgranskning. [Bedömning, källor och acceptans](viewer-usability-review.md).
- Krav/verifiering: R1.2/R1.3/R3.1/R3.4/P1–P3; T04/T06/T07/T16/T18/T19. Tre agentgranskningar, statiska Dalux-belägg, officiell desktopguide och läsande kontroll av DigitalHubs register/fyra manifest. Inga appändringar eller browser-/apptester.
- Ersätter vid granskningen: inget runtimebeslut. D-049:s dockplacering behålls. D-101 anger senare implementation och dess gränser; D-099:s provstatus avser endast ursprungsgranskningen.

## Genomförd förenkling av modellnavigation

**D-101 — Ett explicit modellvåningsurval och sammanhängande granskning/navigation.**

- Datum/status: 23 oktober 2026, implementerat; faktisk körstatus i [protokollet](verification.md). Källa: användarens begäran att genomföra samtliga sex förbättringsområden efter D-099:s Dalux-/kod-/UX-bedömning.
- Val/skäl: ta bort övre våningsväljaren; bibliotekets register-/disciplinfilter påverkar underlagslistan medan modellkryssrutorna väljer scenen. Dockan äger modellvåningen; anteckningar följer samma urval. Detta tar bort villkorad förtur och dubbla kontroller med olika ID-domäner.
- Identitet/beständighet: `storeys.ts` kodar exakta modellversioner, generationer och IFC-vånings-ID. Användaren kombinerar själv modellvåningar, med modellnamn synligt. Kombinationer är valfria lokala inställningar och fryses i problemets befintliga `filters.levelId`, inte nya projektgemensamma våningsobjekt. Äldre enskilt IFC-ID begränsas till ankarmodellen. Namn/Elevation används aldrig för automatisk likställning; ny generation ärver inte gamla grupper.
- Navigation: Visa hela modellen rensar lokala visningsfilter. Vid modellbyte bevaras giltig kamera, världssnitt, dolda objekt och kvarvarande våningsurval. Första laddning anpassar kameran; misslyckad staging behåller tidigare scen. Helskärm omfattar viewport och verktyg. Modellplan återanvänder befintlig bildtagning utan extra scen; planpunkt måste valideras mot verklig synlig stödyta och golvbekräftas före gångstart. Ingen navigationspunkt blir problemankare.
- Granskning: objektsökning omfattar alla laddade objekt med namn/typ/GUID, 100 per sida och synligt träffantal. Alla tillgängliga egenskapsgrupper och isolering nås. Sidfot och tomvyer skiljer faktiskt laddat urval från saknade modellfiler, inga val, laddning och fel.
- Relationer/beroenden: App/LibraryPanel → ViewportHost → ModelViewport/storeys/ModelNotes; ModelViewport → planImage/WalkMap → picking/gång; ModelObjectBrowser äger sökning/pagination/egenskapsvisning. Inga nya paket, tabeller eller endpoints. [Frontend](frontend.md#modellnavigation-och-våningsurval-d-101), [kravspårning](traceability.md#modellnavigation-och-våningsurval-d-101).
- Gränser: lokal kombination är ett uttryckligt användarurval, inte verifierad geodetisk eller projektgemensam mappning. Modellplan avser referensmodellen/våningen, inte PDF eller full federering. Ingen automatisk PDF→3D-inpassning, generell kroppskollision eller garanti om kompletta IFC-egenskaper tillkommer.
- Ersätter: D-099:s planstatus, D-052:s höjdlikställning och bibliotekets tidigare påverkan på modellfilter. Kompletterar D-049/D-080/D-094. Krav R1.2/R1.3/R3.1/R3.4/P1–P3; T04/T06/T07/T16/T18/T19. Original-Dalux har inte körts; dess statiska paketbelägg och officiella guide är jämförelseunderlag, inte prov av implementationen.

## Toppfältets projektåtkomstindikator

**D-098 — Ta bort text och punkt för gemensam projektåtkomst.**

- Datum/status: 23 oktober 2026, implementerat. Källa: användarens skärmbild och uttryckliga begäran ”ta bort detta och pricken”.
- Val/skäl: ta bort hela etiketten och den dekorativa punkten för ett renare toppfält enligt referensen.
- Konsekvens/beroenden: endast App-markup och CSS; autentisering, sessionshantering och serveråtkomst påverkas inte. Inga paket, API:er eller datakontrakt ändras. [Frontend](frontend.md#toppfältets-vyval-d-095).
- Krav/verifiering: användarstyrd UI-justering utan separat req.md-krav. Visuell browserkontroll efter omladdning.
- Ersätter: endast den befintliga presentationen av Gemensam projektåtkomst i toppfältet.

## Automatisk plats för analyserade IFC-fynd

**D-100 — Koppla rapportfyndets röda markör och öppning till mätpunktens objekt.**

- Datum/status: 23 oktober 2026, implementerat. Källa: användarens skärmbild och felrapport om oplacerade rapportförslag och markör vid fel objekt.
- Val/skäl: befintlig triangel-/portanalys har exakta objektkällor och mätpunkter men publicerade alltid `location=null`. Använd första mätpunkten och första källans renderade objekt i den frysta generationen. Behåll manuell plats och uttrycklig avplacering; text utan geometriskt underlag får ingen gissad plats.
- Konsekvens: ersätter endast D-092:s krav på manuell placering av dessa mätta IFC-fynd. Portursprung är inte nödvändigtvis en yta. Bara ankarmodellen öppnas; andra källan finns kvar under Underlag. Fokus utan sparad kamera får minst 0,5 m vyomfång för små rördelar; mätpunkten ändras inte. Ingen ny geometri, modellpassning, dependency eller databasmigrering.
- Relationer: modellanalys → analysis_placement → förslag/godkännande → problemplats → App/ViewportHost/ModelViewport. Äldre godkända fynd läses genom sitt accepterade förslag till separat `analysisLocation`; beständig historik ändras inte. Problemkort och redigeringsutkast delar platsvalet.
- Krav/verifiering: P1/R3.2/R3.4/R4.1/R6.1, [beteende](model-analysis.md#automatisk-öppning-och-äldre-fynd-d-100), [spårning](traceability.md#automatisk-fyndplacering-d-100), [körbevis](verification.md#d-100--automatisk-fyndplacering).


## Rapportanalysens faktiska täckning

**D-103 — Spara och visa ett kvitto på rapportanalysens texturval.**

Totalgränsen nedan ersätts av D-106. Täckningskvittot och äldre körningars uppgifter bevaras.

- Datum/status: 23 oktober 2026, implementerat; körstatus i [verifieringen](verification.md#d-103--rapportanalysens-täckning). Källa: användarens krav att visa granskat och utelämnat underlag samt hantera eller uttryckligen begränsa långa rapporter.
- Val/skäl: behåll ett avgränsat AI-anrop med högst 40 källblock och 1 800 tecken per block. Visa gränsen före start och spara faktiska block-/teckenräknare och sidstatus per fryst revision/generation. Det ger synligt bortfall utan fler seriella leverantörsanrop. Långa rapporter är uttryckligen begränsade, inte batchgranskade.
- Kvalitet: citat valideras mot faktiskt skickat prefix. Ofullständigt leverantörssvar får inte publiceras som lyckad analys. Noll fynd behåller täckningskvittot. Lokal ordmatchning märks utan AI och redovisar sina separata fyndgränser.
- Relationer/beroenden: worker läser frysta Chunk/Generation → intelligence returnerar faktisk inputlängd → report_coverage räknar kvittot → Job.result publiceras atomiskt med förslag → ReviewDialog/ReportAnalysisResults visar resultatet. Inga nya paket, tabeller eller endpoints. Äldre jobb får okänd täckning; dagens index används inte för att fylla historiska luckor.
- Gränser: överlappande blocktecken är inte unika originaltecken; full texttäckning bevisar varken fullständig extraktion, visuell granskning eller att alla fel hittats. Modellkonfigurationen ändras inte av detta beslut. [API-kontrakt](data-and-api.md#rapportanalysens-täckning-d-103), [kravspårning](traceability.md#rapportanalysens-täckning-d-103).


## Hela rapporter i parallella analysdelar

**D-106 — Granska all indexerad rapporttext utan totalgränsen 40 × 1 800.**

- Datum/status: 23 oktober 2026, implementerat; körstatus i [verifieringen](verification.md#d-106--hela-rapporter-i-delar). Källa: användarens uppföljning att utöka analysgränsen för en mer användbar produkt, med kvalitet och snabbhet före låg kostnad.
- Val/skäl: dela alla källblock i segment om högst 1 800 tecken med 200 teckens överlapp; samla högst 40 segment per anrop. Högst tre anrop schemaläggs samtidigt per jobb. Detta bevarar hanterliga anrop och granskar även senare filer/text utan att trycka hela rapporten i ett enda större sammanhang.
- Resultat: alla delar måste valideras före atomisk publicering. Exakta likadana fynd på samma revisions-/generationsbundna sida dedupliceras med citat, titel och beskrivning; olika brister med samma citat bevaras. 50 fynd gäller per del, inte totalt; nådd gräns redovisas.
- Avbrott/fel: progress sparas under lease-kontroll. Fel eller avbrott stoppar nya delar och publicering; redan pågående externa anrop kan avslutas senare. Återförsök granskar samma frysta urval från början, utan sparade delresultat. Detta håller samma atomiska jobbkontrakt.
- Konsekvens/beroenden: worker → intelligence/standardbibliotekets ThreadPoolExecutor → report_coverage → Job.result → ReportAnalysisResults. Arbetsyta/jobblista skickar bara kvittots sammanfattning; fulla textdetaljer hämtas först vid öppning via befintligt jobb-GET, så långa historiska rapporter inte skickas vid varje pollning. Inga nya paket, tabeller eller endpoints. Fler anrop ökar kostnad och total tid för stora rapporter; högst tre parallella anrop per jobb. Modellval/config ändras inte.
- Gränser: all indexerad text är inte allt originalinnehåll. Delarna jämförs inte i ett separat helrapportsteg. Extraktionsluckor och fyndgränser kvarstår synligt. Ersätter D-103:s avsiktliga totalgräns; bevarar dess kvitto och äldre jobb. [Kontrakt](data-and-api.md#hela-rapporter-i-delar-d-106), R2.4/R2.5/P3/T13 i [spårningen](traceability.md#rapportanalysens-täckning-d-103).

## Mittflikens vyvärd

**D-125 — Byt `ViewportHost` till `WorkspaceTabHost`.**

- Datum/status: 24 oktober 2026, implementerat. Källa: användarens fråga efter att ha sett 3D-mittfliken och PDF-delarna i samma hostfil; uttrycklig begäran om namnbyte.
- Val/skäl: namnet anger att komponenten väljer innehåll för arbetsytans aktiva mittflik. Den förgrenar på `WorkspaceTab.kind`: modell, dokument eller jämförelse. `getPages` och PDF-sparfunktionerna hör bara till dokument-/jämförelsegrenarna. Chatten, toppfältet och byggnadsöversikten hanteras utanför den.
- Konsekvens/beroenden: endast komponent-/filnamn, App:s lazy-laddare, E2E-mockvägar och aktuella dokumentreferenser ändras. Inga nya krav, beteenden, API:er, paket eller datakontrakt. Historiska beslut kan behålla dåtidens namn; länkar pekar på nuvarande fil.
- Krav/verifiering: terminologiändring utan kravstatusändring. Kod- och dokumentationssökning visade nya import-/mockvägar och inga gamla aktiva kodreferenser. `npm run typecheck` passerade; tester och bygge kördes inte. `git diff --check` flaggade befintligt blanksteg i en separat, redan ändrad rotfil; den lämnades orörd.
