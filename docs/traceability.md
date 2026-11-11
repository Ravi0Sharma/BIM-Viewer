# Kravspårbarhet

## LlamaIndex för chatt, D-162

RAG1/R2.1–R2.3/T02/T11/T17: `retrieval.planner/context` → `chat.context/workflow` → sparade citationer och frontendens `focusRef`. Bredare retrieval inom uttryckligt scope, alla objektfält som rankningsunderlag, tydliga budget-/täckningsgränser och verifierade beräkningsplaner. Befintliga PDF/OCR-/anteckningskällor ingår; inga nya dokument–objektkanter påstås.

`test_retrieval_planner.py`, `test_context_retrieval.py`, `test_context_chat.py`, historiska replay-/bild-/ärendeprov och browserns chat-context verifierar kontraktet. Tre riktiga syntetiska planneranrop och Dental-originalet ger avgränsade kvalitetsbelägg; [resultat och ej körda kontroller](verification.md#d-162--llamaindex-för-chatt). Full semantisk/vektorbaserad sökning, hela frågekorpusets precision och garanti att allt relevant underlag hämtas är fortsatt overifierade.

## IFC-relationsgraf, D-161

RAG1/R2.1–R2.3 får konkret stöd för källbundna IFC-relationsvägar och distinkta slutobjekt. `models.graph` → `retrieval.graph`/structured → search/chat bevarar seed, version/generation och originalrelationer. Snäv vägg–öppning–fönster/dörr-grammatik använder valt objekt. Graf saknas eller är ofullständig ⇒ okänt totalantal, aldrig verifierad nolla.

Verifieras genom `test_model_graph.py`, `test_graph_api.py`, `test_graph_search.py`, CLI-/chattregression och direkt originalfacit. [Körstatus](verification.md#d-161--ifc-relationsgraf). D-158:s byggnadsvida dokument-/ärendekopplingar, fysisk identitet mellan discipliner, PDF, bred naturlig språkförståelse och full IFC-mappning är fortsatt plan; ingen generell höjning av deras leveransstatus.

**D-160:** användarens kombinerade grafmål → [föreslagen IFC-mappning, källkrav och öppna val](../graphdatabase.md#kombinerad-bim-graf-research-d-160). Originalinventeringen belägger relationsfamiljer i Dental ARC/HVAC, ingen grafimplementation. R2.1–R2.3/RAG1–RAG4 behåller leveransstatus.

**D-159:** användarens fokusändring → [BIM-objekt, relationer, graf och frågekontext](../graphdatabase.md#bim-grafen-först-d-159). PDF-spåret är parkerat; R2.1–R2.3/RAG1–RAG4 får ingen ändrad leveransstatus.

## Objektfrågan över byggnaden, D-158

Användarens val av objektscenario, automatiskt byggnadsomfång och synliga möjliga samband → [D-158:s produktbeteende, kodgap och provunderlag](../graphdatabase.md#objektfrågan-och-sökområdet-d-158). Preciserar R2.1–R2.3/RAG1–RAG4. Manuell begränsning och skäl/osäkerhet ska ingå i framtida verifiering; ingen implementation eller höjd kravstatus genom detta val.

## Gemensam grafutforskning, D-157

Användarens krav på delaktighet i implementationsval → [öppna frågor och researchunderlag](../graphdatabase.md#gemensam-utforskning-d-157) → senare gemensamma val. R2.1–R2.3/RAG1–RAG4 behåller aktuell status; denna läsgranskning godkänner ingen ny funktion.

## Dokumentparsning och grafdatabas, D-155

D-155: se [samlad grafplan](../graphdatabase.md#kravspårning-d-155).

## Byggnadsgraf, D-154

D-154: se [samlad grafplan](../graphdatabase.md#kravspårning-d-154).

## Chatt utan screenshot, D-153

Användarens borttagningskrav → App/ChatPanel/WorkspaceTabHost/ModelViewport/PdfViewport → chat-context.spec.ts samt uppdaterade scope-/retry- och modellprioritetsprov. R2.1–R2.3/T02 preciseras: nya modell-/PDF-frågor och deras retry skickar inga screenshots; fil-/objekturval bevaras. Historiska bildreferenser består. Ingen höjd kravstatus för fullständig modellkontroll eller väggens fönsterantal; [fortsatt arbete](visual-chat.md#serververifierat-antal-och-fullständig-modellkontroll), [körstatus](verification.md#d-153--chatt-utan-screenshot).

## RAG i chatten, D-152

Användarens skärmbild/krav → chat/tools.py, retrieval/search.py och chat/workflow.py → tests/test_chat_routing.py samt befintliga verktygs-/sök-/bild-/källprov. Preciserar R2.1–R2.3/RAG1–RAG4: okänd antalfråga når AI med bild eller PDF/IFC-utdrag, tomma träffar stoppas inte, explicita scope och gamla generationer bevaras. Modellens svarskvalitet, full IFC/PDF-täckning och generell graftraversering godkänns inte genom stubbar. [Beslut](decisions.md#rag-när-modellfrågan-inte-kan-beräknas), [körstatus](verification.md#d-152--rag-vid-obesvarad-modellfråga).

## Bildmetadata, D-151

Användarens storleksfel → `chat/visual_context.py` och `chat/workflow.py` → `tests/test_visual_chat.py`: 100 000 dolda ID:n accepteras och återläses exakt, prompten innehåller antal i stället för ID-lista och metadata över 32 MiB avvisas. Preciserar visuell chatt inom R2.1–R2.3/T02; ingen höjd status för geometrisk mätning eller AI-svarskvalitet. [Beslut](decisions.md#större-metadata-för-frysta-modellvyer), [körstatus](verification.md#d-151--större-bildmetadata).

## Dalux-inspiration, D-147–D-149

- R3.2–R3.4, registrering/plats/bilagor: användarens nya köbeslut → `IssueEditor`/`issueOutbox`/`IssueOutbox` → befintlig serverdeduplicering. Native IndexedDB, tappad create-/upload-kvittens, postfel och fullt lagringsutrymme provas i `issue-outbox.spec.ts` och `issueOutbox.test.ts`. Ingen generell offline- eller mobilcertifiering.
- R3.4/R4.1:s beständig plats/källidentitet: `core/schemas`/`references` → `modelViewSources`/`WorkspaceTabHost` → `ModelViewport`. `test_saved_view_generations.py`, `modelViewSources.test.ts` och `viewer-loading.spec.ts` provar frysta generationer och bibehållen vy vid retry.
- Punkt 5 är mätarbete, inte höjd kravstatus för stora modeller: `viewer-cpu/format-audit.mjs`, WebGL-instrumentering och [rå rapport](../bim-data/reports/dalux-format-gpu.json). [Körstatus och gränser](verification.md#d-147-d-149--dalux-inspiration), [beslut](decisions.md#dalux-inspiration-punkt-3-5).

## Objektisolering, D-150

Användarens uttryckliga knappkrav → `ModelViewport` → `viewer-usability.spec.ts`: isolera, byt knapptext, återställ synlighet/våningsfilter/snitt, bevara kamerans position/riktning/zoom och tillåt ny isolering. Två riktade browserfall täcker en respektive två objekt samt befintlig **Visa dolda objekt**. Preciserar modellnavigationens T06/T18 utan att höja andra kravstatusar. [Körresultat](verification.md#d-150--objektisolering), [beslut](decisions.md#växla-objektisolering).

## Återkontroll, D-146

Användarens uttryckliga krav samt inspo punkt 2 → `models/finding_identity.py`/`models/analysis.py` → `jobs/queue.py`/`analysis/model_jobs.py` → `issues/rechecks.py` → ärende-API, `IssueRechecks` och `chat/workflow.py`. Befintliga R3.2/R3.4/R4.1/R6.1:s ärende-/källhistorik och R2.1–R2.3:s frågor berörs. Fyra kontrollstatusar, bestående ärende, frysta belägg, försiktig negativ slutsats och gammal generations sena publicering provas i `test_issue_rechecks.py`; faktisk IFC-kontroll i `test_model_analysis.py`. [Körda prov och gränser](verification.md#d-146--återkontroll-mellan-modellrevisioner), [beslut](decisions.md#återkontroll-mellan-modellrevisioner). Ingen generell statusökning för R5:s revisionsdiff, automatisk geometrisk projekteringsbedömning eller manuella/PDF-ärenden.

## Gemensamt objekturval, D-145

[Granskningsunderlag](../anteckingar.md#granskningsanteckningar-gemensamt-objekturval) samlar filkarta, utförda kontroller och en separat ogjord manuell checklista. Anteckningsleveransen ändrar inga krav- eller verifieringsstatusar.

Användarens implementeringsbegäran → `ChatPanel`/`ObjectReviewPanel` → `api/reviews.py`/`retrieval/reviews.py`/`structured.execute` → `WorkspaceTabHost`/`ModelViewport`. Berör R2.1–R2.3:s chatt-/källspårning och R1.2–R1.3:s modellurval; tillför uttryckligt användarkrav på gemensam objektmängd och sparad granskning. Ingen höjd status för automatisk revisionsjämförelse eller PDF-räkning i R5. [Verifiering](verification.md#d-145--gemensamt-objekturval) skiljer API-prov, mockade browserflöden med riktig WebGL och ej körda verkliga storprojekt. [Beslut](decisions.md#gemensamt-objekturval-för-granskning).

## Registrering och offlinekö, D-144

Historik, ersatt av D-147 ovan. R3.2–R3.4:s registrering/plats/bilagor består. [U21](TODO_GRANSKNING.md#u21--ta-bort-offlinekö-senare) dokumenterar senare borttagning av offlinekö; inget runtimearbete eller kravstatusbyte genom checklistan. [Beslut](decisions.md#registrering-på-bygget-och-senare-borttagning-av-offlinekö).

## Produktfokus: granskning vid datorn, D-143

Historik: D-144 preciserar registrering/offlinekö och D-145 genomför objekturvalet. Stycket nedan beskriver det ursprungliga inriktningsbeslutet.

Användarens val av primärt arbetsflöde → [inriktning i inspo.md](../inspo.md#produktinriktning) → [D-143](decisions.md#produktfokus-granskning-vid-datorn). Detta styr fortsatt prioriteringsdiskussion, inte ett nytt implementerat krav. Föreslaget gemensamt urval berör befintlig strukturerad sökning, modellnavigation och källidentitet; omfattning och acceptans återstår att besluta. Samtliga befintliga krav- och verifieringsstatusar består. Dokumentlänkar och besluts-ID kontrolleras; apptester körs inte för denna dokumentationsändring.

## Langfuse U17, D-142

U17 samt R2.1–R2.5/RAG1–RAG4:s mätstöd → `core/observability.py`, `api/jobs.py`, `chat/workflow.py`, `analysis/tracing.py`, `analysis/report.py`, `analysis/drawing.py` och `analysis/model_jobs.py`. Chatt/analys kan följas till providersteg och sparat resultat; token/cache/kostnad och granskade betyg knyts till rätt spår/försök. `test_analysis_observability.py` provar samtidighet, API→jobb, fel/retry, ritningstoken, okänd kostnad och poängidentitet. [Faktiskt liveprov](verification.md#d-142--langfuse-u17) bekräftar mottagning och katalogkostnad för syntetisk chatt/rapport. Detta höjer inte generell svarskvalitet eller U06:s facitstatus. [Drift och begränsningar](langfuse.md).

## Gemensam utvärderingsbaslinje, D-140

U06 → [tolv låsta frågor och originalfacit](cross-document-test-plan.md#u06--körbar-gemensam-baslinje-d-140) → [kör- och jämförelse-CLI](../bim-main/backend/workspace/cli/evaluate_baseline.py) → [faktiska svar och separata bedömningar](../bim-data/evaluation/u06/baseline-2026-10-26/summary.json). R2.1–R2.3/R4.2/RAG1–RAG4 samt T02/T03/T11/T17 berörs. Rapportfrågorna berör källtolkning men verifierar inte R2.4:s separata rapportanalysjobb. Inga kravstatusar höjs; P01/R01/M01 visar kvarstående luckor. [Tester och ej körda prov](verification.md#d-140--gemensam-utvärderingsbaslinje), [beslut](decisions.md#gemensam-utvärderingsbaslinje). B-jämförelse, oberoende mänsklig granskning, större holdout och browserlatens återstår.

## Chattrouting, D-139

U05:s krav på tydliga delfrågor, ett verktygssvar och inga säkra antal från ofullständigt stöd → `chat.tools`/`chat.workflow` → R2.1–R2.3/RAG1–RAG4 och T02/T03/T11/T17. [Regressionsproven](../bim-main/backend/tests/test_chat_routing.py) täcker tomt urval, okända antal, kvarvarande text/bild, källskydd, sparat svar och återspelning; [verktygsproven](../bim-main/backend/tests/test_chat_tools.py) täcker separata antal och partiellt index. Godkänt inom befintlig uppdelning i högst fyra explicita delar; ingen höjd status för generell elfrågetolkning eller AI-kvalitet. [Beteende](backend.md#chattrouting-d-139), [faktiska körresultat](verification.md#d-139--chattrouting).

## CPU-skanning, D-138

Användarens CPU-avgränsning av U01 → `meshStream` med begränsad native-sökning → befintlig geometri/SDK/publicering. R1.2–R1.4/R3.1/R3.2/R3.4 och T05/T06/T07 berörs enligt U01:s tidigare koppling. [Verifieringen](verification.md#d-138--cpu-skanning) skiljer nätfri faktisk loaderprestanda, parserparitet och appregression från omätt direkt input-to-paint och full första öppning. Ingen generell prestanda-/GPU-garanti följer. [Beslut](decisions.md#cpu-skanning-vid-modellladdning).

## AI alltid aktiv, D-137

Användarens önskemål om alltid aktiv chatt/AI och borttagen U04 → `chat.workflow`, `analysis.provider/report/drawing/jobs/coverage`, capabilities och frontend → R2.1–R2.5/RAG4, T03/T13/T14. Vanlig chatt och nya analysjobb använder AI; saknad nyckel och leverantörsfel blir tydliga fel utan lokal analysersättning. Källskydd, deterministiska verktyg och historiska metoder bevaras. Inga nya krav eller högre kvalitetsanspråk. [Beslut](decisions.md#ai-alltid-aktiv), [körda prov och gränser](verification.md#d-137--ai-alltid-aktiv).

## Första laddningen, D-136

Användarens önskemål om snabb och säker förbättring → [U01:s kandidater, mätprotokoll och acceptans](TODO_GRANSKNING.md#u01--första-3d-laddningen-och-respons) → R1.2–R1.4/R3.1/R3.2/R3.4 och T05/T06/T07 enligt D-135:s koppling. Kodgranskning och historiska mått ger en försöksordning; ingen kravstatus höjs. U01 och genomförande/A/B återstår. [Beslut](decisions.md#avgränsad-förundersökning-för-u01), [kontroller](verification.md#d-136--förundersökning-av-u01).

## Samlad granskningslista, D-135

Användarens granskningsuppdrag → [U01–U20 med nuläge och acceptans](TODO_GRANSKNING.md). Detta är undersökningsarbete; befintliga kravstatusar består.

| Undersökningar | Berörda krav och prov |
| --- | --- |
| U01–U03, U13–U14: laddning, minne, geometri, konvertering och analys | R1.2–R1.4/R3.1/R3.2/R3.4; T05/T06/T07/T18. U03:s PDF-del även R5/T08. |
| U05–U06, U09–U11, U17 samt genomförd D-137: AI-kontrakt, routing, facit, sökning, verktyg, scope och mätning | R2.1–R2.3/R4.2/RAG1–RAG4; T02/T03/T11/T17. |
| U07, U12, U15: rapport, PDF-extraktion och ritningsförslag | R2.4/R2.5/RAG4; T13/T14/T17 och bevarat R5/T08-koordinatkontrakt. |
| U08, U16, U18: kö, processer, drift, import och restore | W1/W4/W5; T01/T11/T12. |
| U19: modellplan, våningskoppling och jämförelse | R1.3/R3.1/R3.4/R4.3/R6.1–R6.3; T07/T09/T18/T19. |
| U20: dokumentens nuläge/historik | Dokumentationskvalitet, inget nytt produktkrav. |

[D-135](decisions.md#samlad-granskningslista), [relationer](dependencies.md#samlad-granskningslista-d-135) och [faktiska kontroller](verification.md#d-135--samlad-granskningslista) skiljer granskning från implementation. 37 riktade godkända tester ersätter inte verkliga prestanda-, kvalitets- eller driftprov.

## Plansammanfattning, D-134

Användarens begäran om en subagent som sammanfattar hela planen → [sammanfattningen](IMPLEMENTATION_PLAN_SUMMARY.md), med [originalplanen](../IMPLEMENTATION_PLAN.md) som källa. Leveranser, teknikval, ansvar, data/identiteter, jobb/API, sökning/AI, etapper, kostnader, migration och acceptansfall återges som planinnehåll. Planens statusnoteringar hålls skilda från aktuell verifiering. Ingen produktfunktion eller kravstatus ändras. Filen flyttades från repo-roten till `docs` på användarens begäran 26 oktober 2026. [Beslut och dokumentrelationer](decisions.md#separat-sammanfattning-av-implementationsplanen).

## Workerval, D-133

Användarens önskemål om tydligare `if`/konfiguration → `app/main.py` validerar `WORKSPACE_RUN_WORKER` före databasinitiering och använder booleska `run_worker`. Befintlig drift/jobbsäkerhet preciseras utan nytt produktkrav eller höjd funktionsstatus. [Regressionsprov](../bim-main/backend/tests/test_worker_recovery.py) täcker felvärden utan databasåtkomst, `0`/saknat värde och inbyggd workers livscykel. [Drift](development.md#workerval-d-133), [beroenden](dependencies.md#workerval-d-133), [beslut](decisions.md#tydligt-workerval), [faktisk körstatus](verification.md#d-133--tydligt-workerval).

## Mappar för rotmoduler, D-132

Användarens skärmbild/fråga om återstående rotfiler → `core/`, `app/` och `cli/`, med endast `__init__.py` kvar i roten. W1/W3/W4/W5 behåller HTTP/SSE, jobbsäkerhet, historik, databas och original; manuella Pythonstartvägar ändras enligt [kodkartan](backend.md#mappar-för-rotmoduler-d-132). Repoimporter, subprocesser, testpatchar och driftkonfiguration följer samma ägare. [Default-datarotregression](../bim-main/backend/tests/test_database.py) skyddar samma lagringsbas trots extra mappnivå. Full backendverifiering och reviewer enligt [körprotokollet](verification.md#d-132--mappar-för-rotmoduler); inga nya produktkrav eller höjda funktionsstatusar. [Beslut](decisions.md#mappar-även-för-backendens-rotmoduler), [beroenden](dependencies.md#rotmodulernas-beroenden-d-132). D-129–D-131:s bevarade CLI-vägar nedan gäller historiken före denna flytt.

## Hela backendens organisation, D-131

Användarens förtydligande om hela backend → paket för dokument, modeller, problem, retrieval, chatt, analys och jobb samt delade entities/references. W1/W3/W4:s befintliga funktioner får nya kodhem; produktkrav och tidigare kvalitetsgränser består. [Ägarkarta](backend.md#ansvarsfördelning-d-131) binder gammalt ansvar till faktisk ny kod; [beroenden](dependencies.md#backendens-ansvar-d-131) anger anropsriktning. Gamla interna import-/patchvägar ersätts; HTTP/SSE, CLI, schema, original, historik och transaktionsgränser bevaras. Gemensamma testfixturer finns i conftest/helpers; ett nytt lexical-regressionsfall skyddar det namnbyte reviewern fann. [Körprotokoll](verification.md#d-131--hela-backendens-organisation), [beslut](decisions.md#hela-backendens-ansvarsfördelning). D-129:s organisationsarbete är genomfört; framtida sök-/AI-funktioner är inte implementerade genom flytten.

## API-flytt, D-130

Användarens genomförandebegäran med reviewer → `workspace/api` och dåvarande `workspace.main:app`, före D-132:s nya startväg. Befintliga W1-/HTTP-/SSE-kontrakt bevaras: versions-/generationskällor, historik, idempotens, mått, chattavbrott och jobbens publiceringsskydd. Inga produktkrav eller kravstatusar höjs. [Två nya regressionsfall](../bim-main/backend/tests/test_api_routing.py) provar appseparerade databaser och kompatibilitet med `main.get_database`-override. Exakt route-/OpenAPI-/AST-jämförelse och backendsvit redovisas i [körprotokollet](verification.md#d-130--försiktig-api-flytt). [Beslut](decisions.md#försiktig-api-flytt-med-oberoende-review), [beroenden](dependencies.md#api-flytt-d-130). D-131 genomför senare även resten av D-129:s organisationsarbete.

## Föreslagen backendorganisation, D-129

Användarens begäran om genomgång och organisationsförslag → [backendguidens dåvarande nuläge, målbild och etapper](backend.md#föreslagen-organisation-d-129). Ursprunglig leverans var statisk granskning/dokumentationskontroll utan backendtester eller driftprov; API-etappen genomfördes genom D-130 och resterande organisation genom D-131 ovan. Inga nya produktkrav eller höjda funktionsstatusar. HTTP/SSE, idempotens, exakta källor, historik, mått och lease/publicering ska bestå. [Beslut](decisions.md#föreslagen-organisation-av-workspace-backend), [beroenden](dependencies.md#föreslagen-backendorganisation-d-129).

## Valt modellobjekt i chatten, D-128

Användarens önskemål om att välja ett modellobjekt och fråga om det → dokumentation av befintlig D-075-kedja: `ModelViewport`/`ModelObjectBrowser` → `App` → `ChatPanel.objectRef` → exakt modellversion/generation/objekt i fryst sökscope. Användaren kan ta bort objektkontexten; vissa kompletta antal-/summefrågor släpper objektbegränsningen. Ingen ny funktion, kravstatus eller verifieringsstatus tillkommer. [3D-granskningsanteckning](../GRANSKA_3D_LADDNING.md#valt-modellobjekt-som-chattkontext-d-128), [inventering](chat-function-inventory.md#valt-modellobjekt-i-chatten-d-128), [D-075](frontend.md#chatt-och-exakta-källor), [beslut](decisions.md#valt-modellobjekt-som-chattkontext-i-3d-granskningsanteckningen).

## Möjligt generationsbundet våningsfilter i chatten, D-127

Användarens idé om att återanvända modellvyns våningsidentitet i chatten → dokumenterat förslag i [3D-granskningsanteckningen](../GRANSKA_3D_LADDNING.md#våningsidentitet-och-möjlig-chattkoppling-d-127), [chattinventeringen](chat-function-inventory.md#möjlig-chattkoppling-till-modellvåning-d-127) och [öppna produktfrågor](../FUNKTIONER_ATT_TANKA_PA.md). Nuläget skiljer mellan `storeys.ts`: modellversion + `indexGenerationId` + IFC-vånings-ID, och chattens frysta modellscope samt befintliga våningsverktyg/filter. Modellvyns flervåningsurval kopplas inte automatiskt till chatten. Ingen implementation, nytt krav, kravstatus eller verifieringsstatus tillkommer; scopeformat och UI-val återstår att utreda. [Beslut](decisions.md#generationsbundet-våningsurval-som-möjlig-chattkontext), [beroenden](dependencies.md#möjlig-modellvåning-som-chattfilter-d-127).

## Mittflikens vyvärdsnamn, D-125

Användarens begäran om tydligare namn efter genomgång av 3D-mittfliken → `App` laddar `WorkspaceTabHost`, som väljer `ModelViewport`, `PdfViewport` eller `CompareViewport` efter aktiv fliktyp. Beteende, API och produktkrav ändras inte. PDF-sidmetadata hämtas bara för dokument-/jämförelseflikar; chatten och hela appskalet är separata. Komponent, E2E-mockvägar och aktuella dokumentreferenser uppdaterades. Ingen kravstatus ändras. `npm run typecheck` passerade; tester och bygge kördes inte. [Beslut](decisions.md#mittflikens-vyvärd), [frontend](frontend.md#mittflikens-vyvärd-d-125).

## Projektinnehållspanelens namn, D-124

Terminologiändring, inget nytt produktkrav: `LibraryPanel` visas som **Project content** och behåller flikarna Underlag, Problem och Jobb. Uppdaterade regionselektorer i `workspace.spec.ts`, `viewport.spec.ts`, `chat-context.spec.ts` och `error-boundary.spec.ts` följer det tillgängliga namnet. [Beslut](decisions.md#projektinnehållspanelens-namn), [verifiering](verification.md#d-124--projektinnehållspanelens-namn).

## Chattkarta, D-123

Användarens önskemål om en kort rotfil och en aktuell funktionsöversikt → [öppna frågor](../FUNKTIONER_ATT_TANKA_PA.md) och [chattinventering](chat-function-inventory.md). Kartan binder ChatPanel/API/urval till backendens sökning och verktyg samt skiljer separata analysjobb och kod-/modell-laddning. Den anger också PDF-sidans våningskoppling och jämförelsevyns revisionsinpassning. D-118:s AI-planerare och full ritning-till-BIM förblir förslag. Ingen kod, kravstatus eller verifieringsstatus ändras; det här är dokumentation av nuläget.

## Små laddningspass och prioriterat påslag, D-122

Användarens genomförandebegäran efter D-121 → [ModelLoading](../bim-main/frontend/src/workspace/viewports/modelLoading.ts)/[LoadWork](../bim-main/frontend/src/workspace/viewports/loadWork.ts), meshStream/meshGeometry samt ModelViewport. R1.2/R1.3/R3.1/R3.2/R3.4/P1–P3 och T05/T06/T07/T18 får stöd för små klientpass, prioritetshöjning utan ny hämtning, generationsbunden återanvändning och begränsad cache. Aktivt urval styr fortsatt exakt geometri, kamera/snitts bounds, våningar, anteckningar och bildkontext; cache breddar inget underlag. [Kort granskningsanteckning](../GRANSKA_3D_LADDNING.md) pekar ut mätfrågor; den ändrar inte krav- eller verifieringsstatus.

loadWork.test/meshGeometry.test/meshStream.test provar schemaläggning, fallback, avbrott och precision. model-priority.spec/viewer-loading.spec provar återval under strömning, synligt urval, bounds/bildkontext, cachelivstid, generationsbyte och grafikåterstart. viewer-usability.spec/walk-mode.spec provar kamera, filter, snitt och gång. [Funktion och gränser](model-switching.md#aktuellt-beteende-d-122), [faktiska körresultat](verification.md#d-122--små-laddningspass-och-prioritet-vid-påslag). Ingen höjd status för backendkonvertering, PDF-laddning, mobil, XKT-prestanda eller generell 60 FPS-garanti.

## Mjukare VS-växling, D-121

Användarens önskemål om lugn bakgrundsladdning → [utredning och föreslagen cache/schemaläggning](model-switching.md) → App/WorkspaceTabHost/ModelViewport/meshStream/meshGeometry. R1.2/R1.3/R3.1/R3.2/R3.4/P1–P3 och T05/T06/T07/T18 berörs av responstid och bevarande av aktivt urval, kamera, snitt och exakta ankare. Ingen appändring eller höjd kravstatus. Syntetisk omladdning och direkt SDK-återanvändning samt befintligt laddningsprov är verifierade; verklig VS med cache, minnesbudget och filter-/bildkontextregression återstår. [Beslut](decisions.md#förundersökning-av-mjukare-vs-växling), [faktiska prov](verification.md#d-121--mjukare-vs-växling).

## Workspace-mappar, D-120

Användarens önskemål om försiktig strukturering → `frontend/src/workspace/components`, `tests`/`tests/viewports`, `styles` och `utils`. `App.tsx`, `api.ts`, `types.ts` samt visarnas funktionsgrupp ligger kvar. R1–R6 får ingen ny funktionsstatus; ändringen ska bevara befintliga flöden. Godkänd typkontroll, 14 testfiler/74 enhetstester och produktionsbygge samt jämförelse av källinnehåll verifierar flytten. [Beslut](decisions.md#workspace-mappar-efter-ansvar), [filkarta och relationer](frontend.md#mappstruktur-d-120), [faktiska körresultat](verification.md#d-120--workspace-mappar).

## En appversion och historisk kod, D-119

Användarens krav på en aktiv appversion och säker rensning kopplas till [startkedjan och filjournalen](repo-audit.md), `workspace.app.main:app`, `src/main.tsx`, Docker/Compose/Railway samt [bevarad import](../bim-main/backend/workspace/cli/legacy_import.py). R1/R2/R5 och T01/T02/T11/T12 påverkas av tydligare kod- och datagräns men får ingen höjd funktionsstatus. `test_legacy_import.py` och ordinarie API-/frontendprov ska visa att gammal appkod inte behövs för nuvarande funktion; [faktiska körresultat](verification.md) är separat från denna statiska kartläggning.

Historiska K1–K4-/D-001–D-004-belägg beskriver borttagen äldre appkod. Gammal hybridretrieval, referenslista, DOM-highlights och visionsbaserad datum-/tidslinjeberikning är inte krav som automatiskt uppfylls av workspace. Återinförande kräver nya versionsbundna belägg och acceptansprov. `bim-data`-original, facit, scripts och experiment är självständiga databevis och bevaras.

## BIM-frågor och GraphRAG, D-118

R2.1–R2.3/P3/R4.2/RAG1/RAG4 samt T02/T03/T11/T17 får en [konkret byggplan P0–P4](../graphdatabase.md): självständigt IFC-facit, validerad språkplan, disciplin-/komponenturval, relationssökning och dokumentkopplingar. Nuvarande kodväg är structured_search/search/chat_tools/main samt frontendens visualContext; planerade ändringar är inte införda. Befintliga funktionsstatusar höjs inte.

Originalfrasens stopp och skillnaden mellan 2 118 IfcElement och 2 389 IfcProduct är verifierade. Föreslagna acceptansfall omfattar vardagssvenska/stavfel, exakt revision, tomt urval, flera discipliner, äldre objektval, blandad bildfråga och avkortad graf. [Beslut](decisions.md#förundersökning-av-bim-frågor-och-graphrag), [faktiska kontroller och återstående prov](verification.md#d-118--bim-frågor-och-graphrag).

## Samlad env-mall, D-117

Användarens env-beslut samt R2.1–R2.3/RAG4/T02/T17 och D-115:s utvecklarmått: .env.example blir enda mallen; .env.workspace.example tas bort. Privat .env bevarar nycklar och får verifierad lokal TESSDATA_PREFIX. Compose/mall använder Langfuses modellkatalog utan manuella prisfält; backendens valfria överstyrningar finns kvar. OCR- och spårningsproven kontrollerar språkdata och oförändrad kostnads-/felhantering. [Beslut](decisions.md#en-env-mall-och-automatisk-langfuse-prissättning), [drift](development.md#env-filer-d-116), [faktiska prov](verification.md#d-117--samlad-env-mall).

## Env-aktivering, D-116

Användarens env-begäran kompletterar D-115:s utvecklarmätning: befintliga hemligheter i aktiv .env → exportflagga/miljö → backendens redan befintliga dotenv-laddning. Den samlade `.env.example` är installationsmall enligt D-117. tests/conftest.py isolerar alla tester från extern traceexport och den vanliga tracefilen; SDK-provens explicita testkonfiguration beror på den fixturen. [Beslut](decisions.md#aktiv-env-och-isolerad-testspårning), [env-guide](development.md#env-filer-d-116), [verifiering](verification.md#d-116--env-aktivering).

## Langfuse, D-115

Utvecklarmätning och R2.1–R2.5/P3/R4.2/RAG1/RAG4/T02/T03/T11/T13/T17: chatt/geometry-worker → observability.py → Langfuse. Modell, cachetoken, latens, fel och valfria versionerade kostnader kopplas till trace-ID. CLI kopplar granskad korrekthet/källstöd till samma ID. SDK/livscykel, Docker, Compose och miljöexempel ingår. test_observability.py och test_observability_api.py provar datagräns, SDK-kontrakt, token/kostnad och fel. [Drift](langfuse.md), [körresultat](verification.md#d-115--langfuse). Inget automatiskt kvalitetsgodkännande, extern kontoaktivering eller nytt representativt A/B-resultat.

## Visuell chatt, D-114

R2.1–R2.3/P3/R4.2/RAG1/RAG4: generationsbunden modellbild eller exakt PDF-sida kopplas till chatt, historik, retry och backup. R2.4–R2.5 får åtkomst till uttrycklig helmodellkontroll via befintligt granskningsjobb; bilden ensam godkänner inget fysiskt fel. [Aktuell funktion och gränser](visual-chat.md). T02/T03/T06/T07/T11/T17 täcks av nya kontrakts-/browserprov; utvärderings-CLI provar bara syntetisk deterministisk routing. [Faktiska körresultat](verification.md#d-114--visuell-chatt). Representativ bildförståelse och förbättring mot verkligt A/B-facit är fortsatt ej verifierade.

D-114 tillför frysta modell-/PDF-bilder i chatten; se [aktuellt bildkontrakt](visual-chat.md). Äldre beskrivningar av text-only-chatten nedan gäller flödet utan bifogad bild.

## Samband mellan underlag, D-112

R1.1–R1.3/R2.1–R2.3/R4.2/RAG1/RAG4 och T02/T05/T11/T17/T19 får [prioriterade källor](correlated-test-sources.md) och en [föreslagen testplan](cross-document-test-plan.md) för IFC, planritningar och övriga handlingar från samma byggnad. Kraven behåller sina befintliga funktionsstatusar. Nytt prov ska visa att flera oberoende källor stödjer samma svar och att fel byggnad/revision, saknat underlag och manuellt objektscope hanteras korrekt. Fullständiga källhänvisningar bedöms separat från svarsriktighet.

Text-/metadatarelationer kan provas med nuvarande sökning och OCR. Automatisk visuell/geometrisk ritningsmatchning förutsätts inte; D-084:s bekräftade sidkoppling är en manuell registerrelation. [Mercellanalysen](mercell-value.md) är ett datakälleunderlag, ingen ny produktfunktion eller bekräftad åtkomst. [Beslut](decisions.md#sammanhörande-testunderlag-och-mercell), [faktiskt kontrollerat och kvarstående](verification.md#d-112--källor-och-testplan).

## Standardkonfiguration, D-113

Användarens begäran att rensa oanvänd konfiguration kopplas till `compose.yaml` och `.env.workspace.example`: AWS-/S3-rader tas bort, medan använda jobb-/uppladdnings-/worker-/devvariabler och Dockerpaketering behålls. API och worker delar lokal datavolym; backendens valfria S3-stöd är oförändrat. Inget nytt req.md-krav eller höjd funktionsstatus. [Beslut](decisions.md#rensad-standardkonfiguration), [drift](development.md#rensad-standardkonfiguration-d-113), [kontroller och gränser](verification.md#d-113--rensad-standardkonfiguration).

## Föreslagen visuell chatt, D-111

R2.1–R2.5/P3/R4.2/RAG1/RAG4 preciseras av användarens krav på renare svar, verkligt visuellt ritnings-/modellunderlag och mätbar effektivitet. [Plan V0–V3 och acceptansfall](visual-chat-plan.md) binder W2/W3:s capture till W1/W4:s bildkälla, typade IFC-frågor, befintlig geometrikontroll och requestspårning. T02/T03/T05/T06/T07/T11/T13/T17 får föreslagna prov för synlig vy, scope, historik, källstöd, fel och kvalitet/tid/kostnad.

**Planerad, inte implementerad.** D-081:s frysta evidens och D-105:s retry ska bevaras; rutinvarningarnas presentation föreslås ändrad. Kravmatrisens funktionsstatus höjs inte. Tre delgranskningar och 63 befintliga backendprov styrker kodinventeringen, inte multimodal funktion eller förbättrad svarskvalitet. [Beslut](decisions.md#föreslagen-visuell-chatt-och-utvecklarspårning), [faktisk verifiering](verification.md#d-111--visuell-chatt-och-utvecklarspårning).

## Våningsfilter, D-110

R1.1–R1.3/P1–P3/T19: användarens UI-önskemål genomförs i BuildingOverview.tsx/CSS med tydligare native dropdown, **Alla underlag** och borttagna stödtexter. `levelId`, exakta registerkopplingar och uppladdningens förval återanvänds. Befintligt `building-overview.spec.ts` täcker filtrering och 1512/960/390/320 px. [Beslut](decisions.md#renare-våningsfilter-i-byggnadsöversikten), [faktisk verifiering](verification.md#d-110--våningsfilter).

## Startplatspanel, D-107

R3.1/P1–P3/T18: ModelViewport och viewports.css ger kompakt instruktion, vald yta och startknapp efter ytträff. Befintlig golvbekräftelse och kameraåterställning bevaras. `walk-mode.spec.ts` provar inledande panel, bekräftelsegrind, 390 px bredd och avbryt utan kamera-/problemändring; befintliga gång-/modellplansprov täcker fortsatt start och återgång. [Beteende](frontend.md#gångläge-d-080), [körresultat och gränser](verification.md#d-107--startplatspanel).

## Stora modeller, D-102

R1.2/R1.3/R3.1/R3.2/R3.4 och användarens acceptans ”upprepade modellbyten, flera discipliner och avbruten laddning utan låsning eller växande minne” kopplas till ModelViewport/meshGeometry/meshStream och backendens visningsmanifest/metadatafrågor. T05/T06/T07/T18 kompletteras med [läsande målmaskinbenchmark](../bim-data/scripts/benchmark_viewer.mjs), exakta stora-koordinat-/indexprov, abortprov och generationsbundna API-regressioner. [Aktuell mätning och stödd omfattning](large-models.md), [beslut](decisions.md#stora-modeller-och-avbrytbar-laddning). Ändlig repetition, renderer-RSS och JS-heap får inte beskrivas som obegränsat stöd eller totalt GPU-minne.

## Återställning och chattomstart, D-105

Användarens acceptans: backup → restore → vanlig start öppnar rätt data; avbrutna svar kan försöka igen. Implementerat i `maintenance.py`, `chat_recovery.py`, `main.py` samt ChatPanel/`chatRetry`. R2.1–R2.3/T11/T12 kopplas till normalstart med samma `PERSIST_DIR`, bevarade original/källor, hårt processavslut, annan levande API-instans, sen token och nytt request-ID med bevarat utkast. [Körresultat och gränser](verification.md#d-105--återställning-och-chattomstart), [beslut](decisions.md#säker-återställning-och-avbruten-chatt). Återförsök gör ny sökning; det fortsätter inte leverantörens gamla generering. Produktionsrestore/PostgreSQL/S3 och liveAI/proxyavbrott godkänns inte av dessa isolerade prov.

## Självläkande worker, D-104

Användarens felrapport den 23 oktober 2026 preciserar importens driftskrav: tillfälligt databasavbrott får inte kräva manuell workeromstart. R1.1/R1.2/R2.1–R2.3 stöds av W1:s worker/main och befintliga beständiga jobb. `test_worker_recovery.py` provar samma tråds fortsatta PDF-import efter fel i claim, bearbetning, publicering och felregistrering; dessutom commit-osäkerhet, backoff/stopp, heartbeat, lease-utgång efter låsväntan, cancel och status 503→200. [Beslut](decisions.md#självläkande-bakgrundsjobb), [körbevis](verification.md#d-104--självläkande-worker). Separat workerhälsa och verkligt PostgreSQL-avbrott ingår inte i dessa isolerade prov.

## Toppfältets vyval, D-095

P1–P3/T19: användarens bild och begäran den 23 oktober 2026 preciserar W2:s toppfält: ta bort vänstra Arbetsyta-texten, flytta avdelaren mellan vyknapparna och ge vald vy orange kant. [App](../bim-main/frontend/src/workspace/App.tsx) och [CSS](../bim-main/frontend/src/styles.css) återanvänder befintligt surface/aria-pressed. [Beteende och relationer](frontend.md#toppfältets-vyval-d-095), [körresultat](verification.md#d-095--toppfältets-vyval).

## Föreslagen viewerförenkling, D-099

Historisk bedömning, ersatt för aktuellt runtimebeteende av D-101 nedan. R1.2/R1.3/R3.1/R3.4/P1–P3: [viewerbedömningen](viewer-usability-review.md) kopplade användarens fråga om dubbla våningsval till dåvarande App/LibraryPanel/WorkspaceTabHost/ModelViewport och en föreslagen byggordning. Ingen kravstatus höjdes av granskningen. [Ursprungligt beslut](decisions.md#föreslagen-förenkling-av-modellnavigation).

## Modellnavigation och våningsurval, D-101

R1.2/R1.3/R3.1/R3.4/P1–P3: App/LibraryPanel skiljer underlagsfilter från explicit modellval. ModelViewport/storeys tillför ett generationsbundet våningsurval för geometri och anteckningar, lokal återanvändning av uttryckliga kombinationer och frysning i problemets `filters.levelId`. Visa hela modellen rensar visningsfilter; modellbyte bevarar giltigt tillstånd. Helskärm inkluderar docka och snitt. ModelViewport/planImage/WalkMap ger fristående modellplan och ytkontrollerad, bekräftad gångstart. ModelObjectBrowser söker namn/typ/GUID, paginerar samtliga laddade objekt och visar alla tillgängliga egenskapsgrupper. [Beteende och beroenden](frontend.md#modellnavigation-och-våningsurval-d-101), [beslut](decisions.md#genomförd-förenkling-av-modellnavigation).

T04/T06/T07/T16/T18/T19: kontrollera separata register-/modellfilter, samma våningsnamn i olika modeller, nytt generations-ID, gamla problemfilter, återställning, tillägg/borttagning av disciplin under snitt/gång, helskärm, planklick utan giltigt golv och tangentbordsval. WalkMap.test.ts täcker invers world-transform, bildmarginaler och ogiltigt underlag; storeys- och browserprov kompletterar integrationen. Faktiska körresultat ägs av [verifieringsprotokollet](verification.md); dokumentation eller testkod betyder inte godkänd körning. PDF→3D-inpassning, projektgemensam våningsmappning, generell fysisk gångbarhet och prestanda i stora modeller är fortsatt avgränsningar.

## Toppfältets projektåtkomstindikator, D-098

Användarens begäran 23 oktober 2026 tar bort texten Gemensam projektåtkomst och punktindikatorn från toppfältet. Detta ändrar endast presentationen; åtkomst- och sessionsbeteende påverkas inte. [Beslut](decisions.md#toppfältets-projektåtkomstindikator), [frontend](frontend.md#toppfältets-vyval-d-095), [App](../bim-main/frontend/src/workspace/App.tsx) och [CSS](../bim-main/frontend/src/styles.css).

## Chatt i byggnadsöversikten, D-082

R1.1–R1.3/R2.1–R2.3/R4.2/P1–P3: användarens begäran den 23 oktober 2026 att behålla chattversionen i byggnadsöversikten genomförs i W2:s App och layout. Samma synliga ChatPanel bevarar samtal, utkast och befintligt urval vid ytbyte. Översiktsfilter ändrar bara registret. Källor och aktuella ärenden öppnar arbetsytan genom befintlig revisionsöppning och utkastgrind; dolda modellvyer förblir inaktiva.

Riktade T19/T02/T07/T17-prov ska täcka synlig chatt och bevarat utkast/urval över ytbyte, sök-/våningsfiltrering utan scopebyte samt PDF-/modellkälla och aktuellt ärende från översikten. Faktiska körresultat redovisas i [protokollet](verification.md#d-082--chatt-i-byggnadsöversikten); nya prov räknas inte som godkända genom dokumentationen.

Verifierat: 9/9 fokuserade browserprov, 32/32 enhetstester, typkontroll och produktionsbygge. Se protokollet för omkörningar och avgränsningar.

## Chattens underlag och ofullständiga svar, D-081

P3/R2.1–R2.3/R4.2/RAG1/RAG4: användarens förtydligande den 23 oktober 2026 konkretiserar krav på synligt underlag och osäkerhet. W1 fryser filmetadata och täckning samt bevarar ofullständig genereringsstatus; W2 visar detta för respektive svar och förklarar att öppna 3D-vyn inte skickas som bild. Nuvarande urval får inte ersätta ett äldre svars metadata. Normal slutstatus ger inget nytt löfte om söktäckning eller svarskvalitet.

Riktade T02/T03/T11/T17-prov ska täcka fryst fil/revision/objekt/anteckningsurval efter namn-/flikbyte och reload, samma metadata före första texten och vid återspelning, avkortad lista kontra heltäckande svar, PDF utan text, vald problemkälla, äldre meddelanden utan metadata samt längdgräns/filter/tappat normalt stopp. Avbrutna/felade deltexter ska fortsatt vara synligt ofullständiga. Faktiska körresultat förs in [protokollet](verification.md#d-081--chattens-underlag-och-ofullständiga-svar); inga nya kvalitetsprov räknas som godkända genom dokumentationen.

## Byggnadsöversikt, D-079

R1.1–R1.3/P1–P3/R4.2: första D-078-etappen är implementerad i BuildingOverview/buildingContent, App, LibraryPanel och Dialogs. Registergrupper, strikt revisionsstatus, exakt öppning och byggnadsbunden uppladdning återanvänder befintligt Workspace. T19:s körda delprov redovisas i [verifieringen](verification.md#d-079--byggnadsöversikt); övriga acceptansfall förblir öppna. Ingen verifierad sidklassning eller IFC-våningsmappning tillkommer.

Uppdaterat 22 oktober 2026 efter implementation. Stabila P/R-ID följer [req.md](../req.md). **Implementerat** betyder kod finns och relevanta utvalda beteenden är körda; det betyder inte att varje kombination/produktionsmiljö är godkänd. **Delvis** och avgränsat prov anger konkreta gränser. Test-ID nedan grupperar acceptansfall, inte en garanti att hela det ursprungliga T-fallet körts.

## Kodbelägg

| Kod | Aktuell implementation |
| --- | --- |
| W1 | [API](../bim-main/backend/workspace/app/main.py), [schema](../bim-main/backend/workspace/core/db.py), [service](backend.md#ansvarsfördelning-d-131), [worker](../bim-main/backend/workspace/cli/worker.py), [schemas](../bim-main/backend/workspace/core/schemas.py). |
| W2 | [Arbetsyta](../bim-main/frontend/src/workspace/App.tsx), [chatt](../bim-main/frontend/src/workspace/components/ChatPanel.tsx), [problem](../bim-main/frontend/src/workspace/components/IssuePanel.tsx), [dialoger](../bim-main/frontend/src/workspace/components/Dialogs.tsx), [API-klient](../bim-main/frontend/src/workspace/api.ts). |
| W3 | [PDF](../bim-main/frontend/src/workspace/viewports/PdfViewport.tsx), [jämförelse](../bim-main/frontend/src/workspace/viewports/CompareViewport.tsx), [modell](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx), [IFC-konverterare](../bim-main/backend/workspace/models/conversion.py). |
| W4 | [Analys/ritningsprov](backend.md#ansvarsfördelning-d-131), worker och förslagsdialogerna. |
| W5 | [BlobStore](../bim-main/backend/workspace/core/blobstore.py), [backup/restore](../bim-main/backend/workspace/cli/maintenance.py), [legacyimport](../bim-main/backend/workspace/cli/legacy_import.py). |

Äldre K1–K4-belägg avsåg legacyappen i `backend/main.py` och `frontend/src/components`, inte nuvarande startpunkt. Historiska teknikval finns kvar i [beslutsloggen](decisions.md); D-040–D-047 beskriver implementationen.

## Kravmatris

D-071 identifierade en brist i R2.1/R2.2: ärenden kan ingå i scope utan att nå svaret, och LLM-text kan ange källnummer trots tom källista. D-072 rättar ärendelista och referensidentitet med nya regressioner; semantiskt stöd för alla AI-påståenden är fortsatt inte garanterat. Se [förbättringen](#föreslagen-förbättring-efter-missade-ärenden-d-071).

| ID | Krav | Status | Funktion och gräns | Kod | Verifieringsgrupp |
| --- | --- | --- | --- | --- | --- |
| P1 | Klick på problem visar plats. | Implementerat | PDF-/modellankare, exakt revision och kamera återöppnas. | W1/W2/W3 | T06/T07 |
| P2 | Klick på problem visar vad det gäller. | Implementerat | Sparad beskrivning/status och informationskort. | W1/W2 | T07 |
| P3 | Klick visar stödjande underlag. | Implementerat | Problemkällor och versionsbundna dokumentreferenser. | W1/W2 | T02/T07 |
| R1.1 | Flera PDF-ritningar/våningsplan i en byggnad. | Implementerat | Byggnad, levelId, flera dokument och revisioner. | W1/W2 | T01/T03/T04 |
| R1.2 | Flera BIM-filer/discipliner per byggnad. | Implementerat; kundprov kvar | IFC-import, world placements och samläsning; ingen gissad CRS-inpassning. | W1/W3 | T05 |
| R1.3 | Växla plan, ritningar och disciplinmodeller. | Implementerat; D-101:s aktuella provstatus separat | Bibliotek/flikar, separata registerfilter, explicit generationsbundet modellvåningsurval och modellplan. Ingen automatisk byggnadsplan→IFC-mappning. | W2/W3 | T04/T06 |
| R1.4 | Visa byggnad, avlopp och dränering. | Delvis verifierat | Visaren återger tillgänglig IFC-geometri; faktisk kundgeometri för ledningar saknas i verifieringen. | W3 | T05 |
| R2.1 | Högerchatt besvarar dokument-/ritningsfrågor. | Delvis verifierat | Sparad högerchatt, lexikala källutdrag och OpenAI-chatt. D-069: [verkliga AI-anrop med syntetiskt och publikt DigitalHub-underlag godkända](verification.md#d-069--ai-läge-från-konfiguration-22-oktober-2026). D-070 rättar [svenska rörträffar](verification.md#d-070--svenska-rörfrågor-22-oktober-2026). Chatten får text, ingen modellvy/geometrisk felanalys. Skannad ritningsförståelse och representativ svarskvalitet ej verifierade. | W1/W2/W4 | T02/T03/T11 |
| R2.2 | Svar har dokumentversion och sida. | Implementerat | Citations binder chunk, generation, version och verklig sida. | W1/W2 | T02 |
| R2.3 | Visa version även efter dokumentuppdateringar. | Implementerat | A:s historik/källor bevaras efter B och omindexering. | W1/W2 | T01/T02/T11 |
| R2.4 | AI skapar modell och placerar rapportfel. | Avgränsat prov; delvis | Kalibrerat schematiskt segment-/höjdförslag med lokal eller visionmetod; källbundna rapportfel. Automatisk säker felplacering saknas: Ej placerad tills användaren anger plats. | W1/W4 | T13/T14 |
| R2.5 | Granska/korrigera AI-modeller och felplaceringar. | Implementerat för pilotförslag | Review, korrigera beskrivning/plats, höjd/segment, 3D-preview, avvisa/godkänn exakt revision. Kundkvalitet ej bedömd. | W1/W2/W4 | T13/T14 |
| R3.1 | Förstapersonsvy i 3D. | Implementerat; representativa gränser kvar | D-080/D-094: exakt ytträff + golvbekräftelse, golv-/trappstöd, egen inputcontroller, touch och modellplan. Fokus-/flikbyte och saknat stöd stoppar; ingen generell kroppskollision/gravitation. | W2/W3 | T06/T18, se körprotokoll |
| R3.2 | Problem på vald plats/objekt. | Implementerat | PDF-punkt eller exakt modelltriangel/GUID inom modellrevision. | W1/W2/W3 | T06/T07 |
| R3.3 | Beskrivning och bild-/dokumentbilagor. | Implementerat | Uppladdade blobbar och dokumentversionsreferenser med retry-idempotens. | W1/W2 | T07 |
| R3.4 | Spara position/kameravy för återgång. | Implementerat | Fryst modellrevision/punkt/kamera/filter och separat platsbild; PDF-sida/punkt. | W1/W2/W3 | T07 |
| R4.1 | Informationsruta med beskrivning/plats/bilagor. | Implementerat | Sparat problemkort och redigering. | W1/W2 | T07 |
| R4.2 | Informationsruta länkar relevant underlag. | Implementerat | Exakt dokumentversion/sida och bilagefiler. | W1/W2 | T02/T07 |
| R4.3 | Klick återgår till problemplats. | Implementerat | Rätt PDF-revision eller historiska modellversioner/kamera. | W2/W3 | T07 |
| R5.1 | Rita, markera och kommentera PDF. | Implementerat | Rektangel/frihand/kommentar/räknemarkörer, undo/redo och serverlagring. | W1/W3 | T08/T10 |
| R5.2 | Spara markeringar på rätt sida/version. | Implementerat | Separata annotationsaggregat och full sidtransform. | W1/W3 | T08/T10 |
| R5.3 | Kalibrera skala per sida. | Implementerat | Kända ändpunkter/längd, metresPerPoint och revisionskontroll. | W1/W3 | T08 |
| R5.4 | Mät längd, area och omkrets. | Implementerat | Serverberäkning, finita punkter och kalibreringsrevision. | W1/W3 | T08/T10 |
| R5.5 | Räkna och markera objekt. | Implementerat | Versionsbundna räknemarkörer och antal. | W1/W3 | T08 |
| R6.1 | Överlagra två ritningsversioner. | Implementerat | Två verkliga PDF-filer med versionsetiketter och sidval. | W1/W3 | T09 |
| R6.2 | Justera inpassning och transparens. | Implementerat | Translation/rotation/enhetlig skala, referenspunkter och sparad opacitet. | W1/W3 | T09 |
| R6.3 | Visa jämförda versioner. | Implementerat | Bas-/overlay-ID och synliga revisions-/sidetiketter. | W2/W3 | T09 |

## Körda bevis och återstående delar av acceptansfallen

Exakta körresultat/kommandon finns i [verifieringsprotokollet](verification.md). Backendtesterna använder syntetiska data och externa tjänsteadaptrar; browserproven kör verklig lokal API/PostgreSQL, PDF.js och xeokit.

| Test-ID | Körda utvalda bevis | Ytterligare prov som krävs |
| --- | --- | --- |
| T01 | Immutable A/B, felimport behåller A, omvänd V2/V3-publicering, generationer, lease/cancel/retry/attemptlimit och sena publikationer. | Processdöd/omstart under stor konvertering och produktionslast. |
| T02 | Verklig PDF A→fråga→B→reload→källklick öppnar synlig A; gammal generation/chunk finns kvar. Tom sida behåller sidordning. | Svensk frågekorpus, liveAI, skannade sidor/OCR. |
| T03 | Byggnadsscope och direkta relationer valideras; annat scope avvisas. | Roll-/organisationssäkerhet ingår inte i teammodellen. |
| T04 | Desktop/mobil utan horisontellt overflow, flikar och beständig chatt; PDF-worker i byggd asset. | Fler deferred-laddningar, alla dirty/save-fel och full mobilredigering. |
| T05 | Riktiga genererade IFC-fixturer för meter/mm, placements, GlobalId, våning/psets och stora koordinater; browser visar faktisk geometri. | Kundens A/HVAC/VS/VA, ledningskvalitet, licensväg, CRS samt tid/toppminne/storlek i container. |
| T06 | Synlig xeokit-geometri, triangelförfinad ytträff inom objektets bounds, dölj/snitt och chattfokus. | Alla DPR, pointercancel, grafikförlust och komplicerade snitt/riktiga kundmodeller. |
| T07 | API-retry/stale/scope, bild- och dokumentbilagor; browser skapar/sparar PDF-problem och visar kort. Modellens platsbild/kamera implementerade. | Browser bekräftar också frysta PNG-byte efter kameraflytt och sparad kameraåtergång; fler omstartskombinationer kvar. |
| T08 | Serverns kända längd/area/omkrets, nykalibrering, CropBox+Rotate+UserUnit-regression; browser 2 m/4 m²/8 m och zoom/rotation. | Fler verkliga ritningsformat och skalor. |
| T09 | Backend inpassning/referenspunkter, icke-finita/degenererade punkter och negativ translation. Browser inpassning sparas/återöppnas med manuella värden och referenspunkter. | Godkänt i samlad körning; flera sidformat/plotterfel behöver kvalitetsprov. |
| T10 | Revision409, NaN/Infinity, dimensioner, samtidig idempotent create; undo/redo på verklig PDF. | Alla sena annotationskvittens-/nyeditsekvenser. |
| T11 | SSE byte-delad UTF8/CRLF, tappad done, historik, terminal cancel och sen tokenrace. | Lång liveAI-stream, proxybuffring och nätavbrott i målmiljön. |
| T12 | Syntetisk read-only import/hash/ID-mappning, backup→restore och skadade/saknade blobbar avvisas. S3 separat cache via adapter. | Faktisk slutmigration under skrivstopp, produktionsrestore, remoteS3. |
| T13 | Källvaliderad mockAI/lokala förslag, fryst generation, korrigera/stale/dubbel/samtidig accept. | Representativ besiktningsrapport och eventuell verifierbar automatisk platskoppling. |
| T14 | Kalibrerad vektoritning→segment→riktig mesh; redigering skapar ny immutable preview, godkännande publicerar en modell, gammal källa/skala bevaras. | Livevision och mänsklig bedömning av verkliga ritningar; inget generellt BIM-rekonstruktionslöfte. |

## Beroenden och underhåll

Versions-/blob-/jobbgrunden bär alla källor, problem och verktyg. PDF-rymd och kalibrering bär mått och ritningsprov. IFC:s koordinater/identiteter bär modellplatser och kameraåtergång. Externa AI-/driftprov kan inte ersättas med ett lyckat frontendbygge. Se [arkitektur](architecture.md), [gotchas](gotchas.md) och [beslut](decisions.md).

Behåll krav-ID vid senare ändringar. Uppdatera verkligt bevis, funktionens gränser och berörda beslut tillsammans. Markera inte representativ kvalitet som godkänd från ett syntetiskt test.

## Föreslagen BIM-RAG-verifiering T15

Den parallella [BIM-RAG-analysen](bim-rag-analysis.md#verifiering-att-besluta-och-köra) och D-038 beskriver föreslagna E01–E06, inte godkänd semantisk sökning. D-059 ger grundläggande lexikal PDF-/manifestretrieval och modellkällor; full semantisk IFC-extraktion och A/B-utvärdering återstår. Frågefacit, källprecision och representativ kvalitet har inte godkänts genom denna grundkoppling.

## Föreslaget UX-prov T16

D-039 och [P07/P08](bim-rag-analysis.md#ux-prioriteringar-för-huvudflödet) anger högt prioriterad inriktning: modell först, detaljer vid objekt-/problemval och tydlig koppling till plats/problem/underlag. Utvalda modell-/problem-/källflöden har körts enligt protokollet, men detta är inte en full användbarhetsutvärdering av T16. Ingen sådan utvärdering har körts.

## Objekt, anteckningar och utveckling enligt D-061–D-063

Användarens precisering den 22 oktober 2026 tillför följande sökbehov utöver req.md:s ursprungliga versionskrav. **B0–B1 är implementerade enligt D-066–D-068; B2–B5 återstår.** [Byggplan och acceptans N01–N08](bim-rag-analysis.md#byggplan-för-objekt-anteckningar-och-utveckling) äger målbilden; [verifieringen](verification.md#d-066d-068--b0b1-22-oktober-2026) skiljer körda delprov från kvarstående kvalitet.

| ID | Preciserat behov | Befintlig grund och lucka | Paket/prov |
| --- | --- | --- | --- |
| RAG1 | Söka främst BIM-objekt, egenskaper och kopplad information. | D-083: strukturerat IFC-produktindex, typade egenskaper/enheter och stödda relationer; count/sum över hela frysta scope. Äldre modeller kräver uttrycklig omindexering. Generell semantik/hybrid återstår. | `model_index`, `structured_search`, `search`, `index_models`, chatt; [verifiering](verification.md#d-083--strukturerad-ifc-sökning), T17/N03/N05 |
| RAG2 | Söka anteckningar om objekt och återöppna exakt källrevision. | Implementerat B0/B1: aktuella problem/kommentarer söks; snapshots och dåvarande bilagor öppnas efter ändring/radering. | `history.py`, `EntityRevision`, `search.py`, källunion/revisionsvy; T17/N01/N02/N03/N08 |
| RAG3 | Förstå hur information om objekt/problem utvecklats. | Delvis: revisionsjournal och läs-API bevarar kända förändringar framåt. Tidslinje/revisionsdiff saknas; förlorad äldre historik förblir okänd. | B0 genomfört, B3 återstår; T17/N02/N04/N07 |
| RAG4 | Söka PDF-ritningar och viktiga filer med källstöd. | Delvis: PDF-text och PDF-kommentarer; textsaknade sidor och oindexerat bilageinnehåll visas i söktäckning. D-090 tillför lokal OCR på textsaknade sidor; nya format och blandade bild/text-sidor återstår. | B1 genomfört, B4 återstår; T17/N06/N07 |

**T17 har körda B0/B1-delprov**, inte fullständigt godkännande av B2–B5. [test_search_evidence.py](../bim-main/backend/tests/test_search_evidence.py), [test_workspace_history.py](../bim-main/backend/tests/test_workspace_history.py) och [test_model_generations.py](../bim-main/backend/tests/test_model_generations.py) täcker antecknings-/objektscope, fryst källa, generation/omindexering, delete/409/retry/race, PDF-kommentar/textstatus samt schema1→2/backup/restore. Fullt revisionspar/N04, IFC-semantik/enheter/antal/N05 återstår utanför B0/B1; OCR/N06 har senare D-090-prov. Tester enligt [utvecklingsguiden](development.md#verifiering); exakta slutresultat och browserbevis i verifieringen.

T15:s befintliga 338 frågor täcker inte detta historikbehov. Lägg separat märkt scenario-set; behandla syntetiska ändringspar som regression och begär representativa källpar för verklig kvalitet. [A/B-protokollet](../bim-data/docs/ab-test.md) korrigeras till dagens D-059-baslinje; inga A/B-svar eller kvalitetsmått har körts genom denna planering.

## Föreslagen chattkontext enligt D-058

[D-058](decisions.md#valfri-chattkontext-från-aktiv-flik) var det preliminära UX-förslaget för R2.1–R2.3 och R1.3. Dess observationer av hjälptext/dokumentsökning gäller koden före D-059. Förslaget ersätts av implementationen nedan.

## Chattkontext och modellsökning enligt D-059

R1.3/R2.1–R2.3/R4.2 kopplas till W2:s `App`, `ChatPanel`, [urvalshelper](../bim-main/frontend/src/workspace/utils/chatContext.ts) och modellvisare samt W1:s `service.chat_scope/retrieve` och `main.stream_message`. Aktiv/öppen/jämförelseflik binder exakta revisioner; hela projektinnehållet omfattar även oöppnade dokument och oladdade modeller. Modellcitation återöppnar rätt revision/objekt utan PDF-sida. Grundläggande lexikal manifeståtkomst är implementerad; semantisk sökning och representativ svarskvalitet återstår.

Verifiering till T02/T03/T04/T11/T16: fem [urvalsprov](../bim-main/frontend/src/workspace/tests/chatContext.test.ts), fem [browserflöden](../bim-main/frontend/tests/e2e/chat-context.spec.ts) och blandade scope-/revisions-/återspelnings-/mockAI-prov i [backendtesterna](../bim-main/backend/tests/test_workspace.py). Testerna skiljer aktivt, öppet, hela projektet och tomt eget urval; ett skrivet utkast behåller revisionen vid flikbyte. Misslyckad modellhämtning behåller faktiskt visad revision, och modellcitation återanvänder inte gammalt geometriskt platsval. Faktiska körresultat, lokalt DigitalHub-prov och avgränsningar redovisas i [protokollet](verification.md#d-059--chattkontext-och-modellsökning-22-oktober-2026). Detta ersätter ingen full användbarhetsstudie eller T15:s A/B-kvalitetsprov.

## Föreslagen verifiering

Historiska länkar till testkatalogen leder hit. T01–T14 finns nu i tabellen ”Körda bevis och återstående delar av acceptansfallen” ovan; den skiljer utförda delprov från kvarstående acceptansarbete. T15/T16 är fortsatt föreslagna BIM-RAG-/UX-utvärderingar. Fullständiga slutkörningar finns i [verifieringsprotokollet](verification.md).

## UI-referens och verktygsdockor

D-049 kompletterar P1–P3, R1.3, R2.1, R3.1, R4.1 och R5–R6 med en luftigare arbetsyta och flytande verktyg centrerade längst ned i visaren. Biblioteket öppnas vid behov, högerchatten är permanent och kontext/problem visas i flytande kort. Visuell granskning på desktop/tablet/mobil och relevanta T04/T06/T08/T09-flöden redovisas i verifieringsprotokollet. Inga projektdata eller backendkontrakt ändrades. Detta är en genomförd UI-uppdatering, inte en full användbarhetsstudie av T16.

D-050 överför DESIGN.md:s färg-/typsnittsspråk till samma UI: cream/beige, marinblå text och röd accent med lokalt Tektur. Detta ändrar presentationen av D-049:s kravkopplingar; projektdata, vyidentiteter och verktygens koordinater ändras inte.

D-051 tar bort dekorativa b-symboler från header och chattsvar. Enbart presentation; samma kravkopplingar och funktioner som D-050.

[D-065](decisions.md#tydligare-byggnadsval) ersätter D-064:s röda pil med inramat byggnadsval och större grå pil. Enbart presentation av D-050:s kravkopplingar; samma native-väljare och byggnadsbyte. Visuell kontroll och menyöppning i Chrome godkända 22 oktober 2026; bygge och avgränsning redovisas i beslutet.

## Modellanteckningar enligt D-052

Användarens referens och förtydligande den 22 oktober 2026 konkretiserar P1–P3, R1.3, R3.2/R3.4 och R4.1–R4.3. Knappen Anteckningar visar rullbara bubblor, numrerade pins och röda ledlinjer för sparade problem i laddade modellrevisioner. Filter använder verklig objektvåning, modellens disciplin och problemstatus; klick öppnar befintligt problemkort. Okänd våning ingår endast i Alla. PDF-annotationer, ritningsproblem och Ej placerade behåller sina tidigare flöden.

Kodbelägg W2/W3 kompletteras av [ModelNotes.tsx](../bim-main/frontend/src/workspace/viewports/ModelNotes.tsx). [model-notes.spec.ts](../bim-main/frontend/tests/e2e/model-notes.spec.ts) hör till T04/T06/T07 och passerade 1/1 med översikt, verkliga geometriankare, syntetiskt tvåplansurval, disciplin/status/reset, döljning, kameraföljning, tangentbord och mobilvy. Typkontroll, 9/9 Vitest och produktionsbygge passerade; samtliga fyra tidigare viewportflöden passerade i riktade körningar. Begränsningar och omkörningar finns i [verifieringsprotokollet](verification.md#d-052--anteckningsöversikt-22-oktober-2026). Flera riktiga kunddiscipliner och hela browser-sviten återstår.

## Kompakta kommentarer enligt D-054

Användarens tre referensbilder och förtydligande den 22 oktober 2026 förfinar P1–P3, R3.3/R3.4 och R4.1–R4.3: mindre bubblor, diskretare röda linjer bakom modellrenderingen och ett smalare rundat **Kommentar**-kort med status i hörnet. Källor och bilagor visas under en gemensam **Underlag**-rubrik i kort och formulär, med bevarad dokumentrevision/sida och filöppning. Lagringsschema och platsidentiteter ändras inte.

W2/W3: [ModelNotes.tsx](../bim-main/frontend/src/workspace/viewports/ModelNotes.tsx), [modellvy](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx), [viewportstil](../bim-main/frontend/src/workspace/styles/viewports.css), [problemkort/formulär](../bim-main/frontend/src/workspace/components/IssuePanel.tsx) och [arbetsytestil](../bim-main/frontend/src/styles.css). T04/T06/T07: det utökade [anteckningsprovet](../bim-main/frontend/tests/e2e/model-notes.spec.ts) och platsbild-/kameraprovet passerade 1/1 vardera. Typkontroll, 9/9 Vitest och bygge passerade. Lagerordning, kortmått, gemensamt Underlag, exakt källrevision/sida och oförändrade sparade problem verifierades; resultat och gränser finns i [protokollet](verification.md#d-054--kompakta-kommentarer-22-oktober-2026).

## Anteckningar bredvid objektlistan enligt D-055

Användarens skärmbild den 22 oktober 2026 preciserar P1/P2 och R4.1: en öppen objektlista får inte täcka anteckningsbubblorna. Bubblorna flyttas bredvid listan, båda förblir klickbara och vanlig placering återkommer när listan stängs. Smal vy använder högerkant för bubblorna och smalare objektlista. Objektlistan rullar ovanför anteckningsfiltren. Ledlinjer följer flytten även med stillastående kamera; sparade ankare och filter ändras inte.

W2/W3: [ModelViewport.tsx](../bim-main/frontend/src/workspace/viewports/ModelViewport.tsx), [ModelNotes.tsx](../bim-main/frontend/src/workspace/viewports/ModelNotes.tsx) och [viewports.css](../bim-main/frontend/src/workspace/styles/viewports.css). T04/T06/T07 passerade 1/1 i det utökade [anteckningsprovet](../bim-main/frontend/tests/e2e/model-notes.spec.ts) med överlappskontroll på desktop/mobil, musklick, linjeändpunkter utan kamerarörelse och återställd placering. Typkontroll, 9/9 Vitest och produktionsbygge passerade. Körresultat och gränser redovisas i [D-055-protokollet](verification.md#d-055--anteckningar-bredvid-objektlistan-22-oktober-2026).

## Verkliga datakällor och förberedd A/B-utvärdering

D-053 levererar [datakit](../bim-data/README.md) enligt [datauppdraget](../AGENT_BIM_DATA.md). [MVP-täckningen](../bim-data/docs/mvp-coverage.md) kopplar samtliga funktionsgrupper till lokala original, facitstatus och lucka. Detta är tillgängligt testunderlag, inte körda appacceptansfall; matrisens funktionsstatus ändras inte.

| Krav/prov | Nytt faktiskt underlag | Vad som ännu inte är verifierat |
| --- | --- | --- |
| R1.1–R1.4/T05 | Fyra huvudprojekt, 16 IFC; 15 parsas. DigitalHub har namngivet spill-/regnvatten. Enheter, plan, typer, GUID och geometristickprov sparade. | Dental Clinic MEP har parserfel. Visuell federation, CRS, markdränering och full lutningskontroll kvar. |
| R2.1–R2.3/T02/T15 | 329 IFC-frågor, 25 granskningar, 9 egna svenska dokumentfrågor med fysisk PDF-sida. Versionslåsta original. | IFC-retrieval/variant B saknas; 304 IFC-referenser ogranskade. LiveAI och A/B ej körda. |
| R2.4–R2.5/T13–T14 | Äkta OVK-rapporter och svenska ritningar som separata underlag. | Ingen verifierad koppling rapportfel→modell eller matchad ritning→modell. |
| P1–P3/R3/R4/T06–T07/T16 | IFC-objekt och 10/11 LTU-mappningar till bedömningar. | Appflöden ej körda med datakitet; verkliga skadefoton/positioner och BCF saknas. |
| R5/T08 | Sju SKR-sidor med godkänt utsatt mått per sida; PDF-/sidregister och PNG. | OCR saknas på 16 av 20 PDF-sidor; dörr-/areafacit och verktygsprov återstår. |
| R6/T09 | Oföränderliga identiteter/hashes och dokumenterade revisionsluckor. | Inget verifierat kronologiskt ritningspar. |
| Mobil/T04/T05 | Faktiska bytes, objektantal, geometriantal och stickprovstrianglar. | Ingen mobil-, minnes-, konverterings- eller FPS-mätning utförd. |

[A/B-protokollet](../bim-data/docs/ab-test.md) jämför nuvarande chatt med förbättrad BIM-sökning när B finns. 338 frågor exporterade utan facit i körfilen; 269 utveckling/69 Duplex-holdout. Korrekthet, källprecision och osäkerhet bedöms separat. Åtta scriptregressioner och offline hash-/skipprov är dataverifiering; de ersätter inte T01–T16 eller apptesterna i utvecklingsguiden.


D-056 förfinar P1/P2 och R4.1: en vald anteckning får en sammanhängande tråd till högerkortet och visar ingen dubbel vänsterbubbla. Stängning återställer listan. Kod: ModelNotes.tsx, IssuePanel.tsx, viewports.css. Riktat prov i model-notes.spec.ts passerade 1/1; typkontroll, 9/9 Vitest och bygge passerade. Resultat i verifieringsprotokollet.

## Riktiga original inlästa i appen, D-060

R1.1–R1.3/T05 får nu en faktisk importkedja för 26 modeller och 6 PDF, fördelade på 19 källarbetsytor. [Importstatus](../bim-data/reports/workspace-import.md) och senare [appaudit](../bim-data/reports/workspace-audit.md) skiljer uppladdning, färdigkonvertering, hash och geometrivarningar. 50 gamla testbyggnader/83 dokument rensades med provad backup. Normala migrationer återskapar inte demo. 38 backendtester, typkontroll, 14 frontendtester och bygge godkända; utvalda browserobservationer redovisas i verifieringsprotokollet.

R3.1/R4/T06 har verklig DigitalHub-geometri synlig i desktopbrowsern. Detta är inte ett godkännande av samtliga discipliner, geodetisk samordning eller mobilprestanda. PDF-filer utan text kan visas men kräver OCR för retrieval. R2.1/T15 förbättras inte automatiskt av IFC-import: full BIM-sökning/variant B återstår; D-059 har separat tillfört lexikal modellmetadataåtkomst. [Guide](../bim-data/docs/browser-guide.md).


D-057/P1/P2/R4.1: alla modellproblem listas till höger och delar samma mjuka tråd från pricken. Öppnat problem visas en gång, andra kort ordnas nedanför; mobil visar detaljen separat. ModelNotes.tsx och viewports.css; utökat model-notes.spec.ts verifierar högerplacering, trådlager och tidigare urvalsflöden. Typkontroll, 9/9 Vitest, bygge och riktat browserprov 1/1 passerade; resultat i verification.md.

## Föreslagen förbättring efter missade ärenden, D-071

R2.1–R2.3/R4.2/RAG1/T02/T11/T17: [D-071](decisions.md#lärdom-från-missade-rapporterade-problem) genomförs av D-072 i W1:s sökning/chatt och W2:s ChatPanel. Acceptansfall kopplade till test_issue_chat.py och issue-chat-live.spec.ts:

- Två sparade ärenden utan ordträff på frågan listas med rätt ID/revision/status inom byggnadsscope, även vid ”vilka raporterad problem ser du?”.
- Aktuellt underlag ger bara länkade ärenden. Byte till byggnadsscope är uttryckligt och synligt; tomt scope och avstängt anteckningsval respekteras.
- Valt ärende och ”ser du det?” binder samma synliga ID/revision. Dialogomnämnande utan sparat ärende räknas inte som rapporterat ärende.
- Tom källista plus genererat [1], eller nummer utanför listan, ger ingen giltig källänk eller godkänt källsvar. Existerande nummer ska även stödja påståendet.
- Källklick öppnar rätt ärenderevision efter ändring/radering. Ingen fysisk rördiagnos utan eget underlag.

Den [ursprungliga auditen](verification.md#d-071--läsande-ärendeaudit-22-oktober-2026) kompletteras av [D-072:s körbevis](verification.md#d-072--ärendechatt-och-källkontroll-22-oktober-2026). Syntaktisk källvalidering ersätter inte semantisk faktagranskning.


## Automatisk chattkontext, D-075

P1/P2, R2.1–R2.3/R4.2/RAG1/T02/T11/T17: användarens begäran om kontextstyrt innehåll ersätter D-072:s separata reglage. ChatPanel inkluderar anteckningar och verkligt valt objekt automatiskt. `chat_evidence.contextual_note_scope` löser allmän ärendelista till byggnaden och lokal hänvisning/objekt till länkat underlag, före samma frysta sök-/chattkedja. Eget filurval begränsar fortfarande; tomt urval och källrevisioner bevaras.

Verifiering: test_issue_chat.py provar automatik via både HTTP-sök och sparat chattsvar, lokal formulering, objekt och tomt urval. chat-context.spec.ts och object-evidence.spec.ts provar borttagna reglage, automatiskt objekt, frysta utkast, explicit filurval och revisionskällor. issue-chat-live.spec.ts provar två underlag och sparad historisk källa i isolerad databas. Faktiskt körresultat i [protokollet](verification.md#d-075--automatisk-chattkontext). Generell språkförståelse, semantisk faktagranskning och visuell röranalys återstår.

## Verkliga komplexa byggnader, D-076

R1.3/R2.1–R2.3/R4.2/RAG1/RAG4/T02/T06/T11/T17: [protokollet](real-buildings-verification.md) skiljer manuella DigitalHub/Sixty5-fall från 13 original-/API-modeller, två PDF-original och separat AI-/regressionspaket. Statusfilter före antal/limit, svenska IFC-ord, tomt sista filurval och PDF-fortsättning vid textblocksgräns har riktade regressioner. `meshStream.test.ts` provar UTF-8/gränser/fel/avbrott; hela verkliga VS-filen och den färdiga 3D-vyn har också provats.

GUID-/typ- och våningsjämförelsen omfattar 87 668 konverterade objekt; den godkänner inte komplett geometri, fysiska fel, helmodellmängdning eller B2–B5. Högt minne, söktid, OCR och parserblockerad Dental MEP redovisas som kvarvarande. Det läsande provet kan återköras med `bim-data/scripts/verify_chat_real_models.py`; maskinrapporter och faktiskt körresultat länkas från protokollet.

T02/T06/R4.2 kompletteras av generationsbunden GUID-fokusering utan sparad punkt: ModelViewTarget är internt, medan IssueLocation kräver fysisk plats. Både mockad regression och skrivblockerat browserprov med verklig DigitalHub-dörr kontrollerar exakt objekt samt tomt nytt problemankare. Ingen API-/databasmigrering krävs.

## Gångläge och T18, D-080

R3.1:s [walk mode-plan](walk-mode-plan.md) genomförs enligt [aktuellt frontendbeteende](frontend.md#gångläge-d-080). R1.3 berör modellplan/våningsval; R3.2/R3.4/R4.3 och T06/T07 bevarar exakta ankare, frysta bilder och kameraåtergång. Gång-/kartkontroller skapar inte problemplats eller byter objekturval genom navigation.

**T18 har körda delprov, inte fullständigt godkännande av alla kombinationer.** [W18-01–08](walk-mode-plan.md#föreslagen-verifiering-t18) är ursprunglig acceptanskatalog. [walk.test.ts](../bim-main/frontend/src/workspace/tests/viewports/walk.test.ts), [walk-mode.spec.ts](../bim-main/frontend/tests/e2e/walk-mode.spec.ts) och [protokollet](verification.md#d-080--gångläge) redovisar faktiskt provad rörelse, golvvalidator, tappad keyup, flikpaus, exit/källkamera, två fingrar, låg layout och snapshotåterställning efter internt fel. Verklig modellkontroll skiljs från syntetiska regressioner; full fysisk gångbarhet och prestandagarantier ingår inte.

Kodrelationer: W2:s App → aktivstatus via WorkspaceTabHost → W3:s ModelViewport/controller; W3:s exakt ytträff och laddade version/generation/våning → startyta/planbild. Inga nya paket, API-/databaskontrakt. PDF→modell-inpassning, kollision, trappor och golvfysik ingår inte. Oberoende reviewer har granskat både plan och kod; runtimebevis finns separat i protokollet.

## Föreslagen byggnadsöversikt och T19, D-078

R1.1–R1.3/P1–P3/R4.2 samt regressionsskydd för R2.2–R2.3/R3.2–R3.4/R5.2 preciseras i [byggnadsöversiktens plan](building-overview-plan.md). Användarens referens styr gruppering per byggnad: BIM-filer, registrerade ritningar och övriga underlag, med sanningsenlig våningskoppling/revision/status. Modell förblir startvy. Ingen ny projektmapphierarki eller verifierad planritnings-/IFC-mappning påstås finnas.

W1:s befintliga Workspace → W2:s föreslagna BuildingOverview och delade biblioteksrader → App:s exakta öppning → W3:s befintliga visare. Översiktsnavigation måste bevara utkast och fryst chattkontext, pausa dold input och skydda byggnadsbyte mot sena svar. Aktivstatus/inputstopp delas med D-077; befintlig arbetskod för flikstatus måste utökas och provas för översiktsytan. Inga nya paket/API/schema föreslås för första leveransen.

**T19/O19-01–08 är föreslagna, inte körda:** behållare/grupper, sökning/våning, A/B-status/indexfel, exakt öppning, bevarat arbete/input, byggnadsbyte/uppladdning, tillgänglighet/responsivitet samt resurser/verkliga data. [Acceptans och byggpaket O0–O4](building-overview-plan.md#föreslagen-verifiering-t19). Planeringsleveransen ändrar ingen funktionsstatus i kravmatrisen; dokumentationskontroll och agentreview är inte appacceptans.

## Strukturerad IFC-sökning, D-083

RAG1/R2.1–R2.3/R4.2/T02/T11/T17: `model_index` inventerar IFC-produkter inklusive objekt utan geometri, typade egenskaper, deklarerade enheter och stödda relationer. `structured_search` filtrerar och beräknar hela frysta urvalet före källimit. `index_models` ger äldre modeller en ny semantisk generation utan att ersätta historisk geometri. Sökning/chatt sparar resultatet; geometryless-källor öppnar utdrag/original, inte ett nytt geometriskt ankare.

Verifiering: `test_model_index`, `test_structured_search`, `test_structured_api`, `test_index_models` samt metadata-/versionsregressioner och browserprov i `object-evidence.spec.ts`. Fallen täcker fler objekt än källimit, flera revisioner, historisk återspelning, tomt scope, typade filter, SI-konvertering, okända/motstridiga enheter, saknade/tvetydiga egenskaper, null-generation, kvarvarande kvalificerare och samtidig omindexering. [Körresultat](verification.md#d-083--strukturerad-ifc-sökning). Generell språkförståelse, fullständigt IFC-schema, hybridrankning och deduplicering av fysisk byggnad återstår.

## Säker sidkoppling för planritningar, D-084

R1.3/P1–P3/R4.2/R6.1 och T19 preciseras med explicit koppling mellan byggnadsvåning och fysisk PDF-sida i exakt version. Kod: plan_pages.py, history.py, schemas.py, service.py/main.py, PlanPageEditor, BuildingOverview/buildingContent och App. Backendprov test_plan_pages.py täcker validering, samtidighet, ny revision, omindexering, tombstone, rollback och backup/restore. Browserprov plan-pages.spec.ts täcker verklig PDF, bevarat utkast, konflikt och historisk öppning. [Faktiska resultat och gränser](verification.md#d-084--säker-sidkoppling-för-planritningar). Ingen IFC-mappning eller generell planigenkänning påstås.

## OCR, Dental och modellanalys, D-090–D-092

| Krav/prov | Aktuell förändring | Kod och gräns |
| --- | --- | --- |
| R2.1–R2.3/RAG4/T02/T17/N06 | Lokal OCR på textsaknade sidor, oförändrat original, fysiskt sidnummer och bevarade generationer. | pdf_extract/worker/search/main + OCR-märkning i källor. OCR-språkfel, tabellrelationer, blandade bild/text-sidor och bilageindex kvar. |
| R1.2/R1.4/T05 | Dental får separata källbelagda E/V/VS-exporter, strikt parserdiagnos och hashprovenance. | ifc_parser/model_conversion och recover_dental_mep/apply_data_gaps. Korrupt original förblir underkänt; annan export är inte samma revision. |
| R1.4/R2.4/R2.5/P3/R4.2/T05/T13/T17 | IFC-kroppsskärning, osäkra ytträffar, portavvikelser och explicit geometrisk rörlutning via frysta analysjobb. | model_analysis/model_analysis_jobs/ReviewDialog/ModelAnalysisResults. Granskningsförslag; ingen automatisk fysisk feldiagnos, CRS-inpassning eller hydraulik. |

Riktade motor-, jobb-, PDF-/generations- och browserprov finns i [slutprotokollet](verification.md#d-090d-092--ocr-dental-och-modellanalys). Verkliga underlag särredovisas från syntetiska tester. Detta godkänner inte full skannad ritningsförståelse, samtliga projekt/discipliner eller full B2–B5.

## DigitalHub-index, D-093

RAG1/R2.1–R2.3/T02/T11/T17: D-083:s semantiska index är nu aktiverat för DigitalHubs fyra befintliga modellrevisioner. Kontrollerat produktantal från original och levande sök-API: 13 677 med källimit 1. Exakta tidigare generationer och mesh bevaras. [Körbevis](verification.md#d-093--digitalhub-index). Det godkänner inte övriga äldre modellindex eller generella geometriska bedömningar.

## Trappor och golvföljning, D-094

R3.1/R1.3: verkligt synligt triangelstöd håller ögonhöjden vid gång upp/ned för trappor och på ramper. Höjd-/lutningsgränser, saknat stöd och dold avsats stoppar gång. R3.2/R3.4: navigation skapar inga problemankare; kartan märker annan höjd utan att byta startvåningsbild. ground.test.ts och walk-mode.spec.ts verifierar syntetiska trappor, hinder och oförändrade ankare. Detta godkänner inte verkliga kundtrappor, generell kroppskollision eller stora modellers gångprestanda. [Beslut](decisions.md#gå-i-trappor-och-följa-golv), [beteende](frontend.md#trappor-och-golvföljning-d-094), [körprotokoll](verification.md#d-094--trappor-och-golvföljning).

## Alla aktiva index, D-095

RAG1/R2.1–R2.3/T02/T11/T17: 29 aktuella IFC-modeller har strukturerat produktindex, sex PDF-källor aktuell text-/OCR-generation. 241 101 modellprodukter kontrollerade per original och levande sök-API med limit=1; 20/20 PDF-sidor har text och verifierade textträffar. Gamla generationer/geometri bevarade. Egenskapsvarningar i sex modeller begränsar fortfarande filter/summor. [Faktiskt körresultat](verification.md#d-095--index-för-alla-aktiva-underlag).

## Automatisk fyndplacering, D-100

P1/R3.2/R3.4/R4.1/R6.1: geometriska IFC-fynd får mätpunkt, objekt-ID och fryst generation via `analysis_placement`, modelljobb och accept. App öppnar problemet direkt; WorkspaceTabHost, bibliotek och kort använder samma plats. Äldre accepterade fynd får läsberäknad `analysisLocation`, manuell ändring vinner. Textförslag utan säker geometri förblir oplacerade. Backendprov: koordinater, generation efter omindexering, accept/retry, äldre null-plats, avplacering och otillräckligt underlag. Browserprov: nya/äldre fynd, synlig röd markör och exakt generation. [Körresultat](verification.md#d-100--automatisk-fyndplacering).


## Rapportanalysens täckning, D-103

R2.4/R2.5/P3/T13 och användarens uttryckliga täckningskrav: `intelligence.py`, `report_coverage.py`, `worker.py` och `ReportAnalysisResults` visar granskat/utelämnat underlag per fryst revision, sida och block. D-106 ersätter totalgränsen: all indexerad text granskas i delar, utan anspråk på full visuell granskning eller alla upptäckta fel. `test_report_coverage.py`/`test_intelligence.py` täcker faktisk providerinput, sena filer/block, långa block med överlapp, textsaknade sidor, frysta generationer, begränsad parallellism, deduplicering, lokal metod, noll fynd och fel/avbrott. Frontendprov täcker presentation, äldre jobb och källöppning. [Körstatus](verification.md#d-103--rapportanalysens-täckning).

D-106 verifierar även begränsad parallellism, sena fynd, överlapp, deduplicering, atomiskt fel/återförsök och detaljhämtning först vid öppning. [Aktuellt körresultat](verification.md#d-106--hela-rapporter-i-delar).
## Fragments-prov, D-108

R1.2/R1.3/R3.1/R3.2/R3.4 och T05/T06/T07/T18 får ett separat teknikprov: [konvertering och browserharness](../bim-data/experiments/fragments), [oberoende IFC-kontroll](../bim-data/experiments/fragments/verify_ifc.py), [resultat](fragments-experiment.md). Tid, minne och fungerande rendering är skilda från full GUID-/geometrimatchning. Provet innebär inget nytt godkännande av produktens gångläge, historiska källor eller sparade problemplatser med Fragments.

## Modellplaner i filregistret, D-109

Användaren återtog önskemålet att visa BIM-genererade modellplaner i ritningslistorna efter förtydligandet att bilden inte är en separat fil. Tillägget borttaget; R3.1/T18:s befintliga modellnavigation och D-079/D-084:s filregister behålls. Inget nytt produktkrav eller datakontrakt. [Beslut och källa](decisions.md#modellplaner-i-filregistret).
