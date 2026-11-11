# Verifiering av workspace-piloten

## D-162 — LlamaIndex för chatt

10 november 2026. Planerare, byggare och oberoende granskare; [avbockade kontrollpunkter och avgränsning](../graphdatabase.md#llamaindex-för-chatt-d-162).

- **Backend, slutlig fullsvit:** `.venv/bin/python -m pytest -q`: **449 godkända**, 89,62 s. Åtta befintliga SWIG/PyMuPDF-varningar. Inga levande provideranrop i sviten; planner testas med SDK-dubblar och verklig retrieval.
- **Efter sista diagnostikrättning:** 26/26 context-chat/retrieval-prov godkända på 5,39 s. Slutkontextens tokenBasis anger renderad evidens/täckning, dess budget-/källgränsflaggor följer avkortningen och planerarkatalogens avkortning/avvisningar sparas. Fullsviten ovan kördes före denna avgränsade metadatarättning.
- **Kontrakt:** fler än sex relevanta källor och verkliga FireRating-värden i slutprompt, alla objektfält som rankningsunderlag, fokus över flera filer/PDF/anteckningar, strikt legacy objectRef, explicit tomt/ogiltigt scope, byte av aktiv indexgeneration under planering, ändrad/raderad anteckning efter snapshot, replay utan nytt planneranrop, avbrott utan sen provider/publicering, bevarade bild-/ärendekällor och lokala kontra generella ärendefrågor. Separata tester täcker budget, källidentitet, grafhubb och tokenizer utan nät.
- **Granskningsfynd rättade:** gamla utdrag blev felaktigt fasta genom jämförelse mellan två saknade entityId; valda ärende-/bildkällor följde inte enrichment; lokala ärendefrågor tappade fokus; explicit structuredQuery-lista fick oönskad enrichment. Regressioner godkända. Oberoende granskare har inga kvarvarande blockerande fynd.
- **Browser:** `tests/e2e/chat-context.spec.ts` mot isolerad Vite på port 5188: **17/17 godkända**, 3,2 min. Verklig browser med mockat API, inte livechatt. Nya fokusrequest innehåller focusRef utan strikt objectRef, äldre retries och filurval bevaras.
- **Frontend:** slutlig typkontroll godkänd, **85 tester i 17 filer** godkända, produktionsbygge godkänt på 3,79 s. Befintliga varningar om use client-direktiv och chunks över 500 kB kvarstår. Efter browserkörningen tillkom skydd som döljer objektgranskningsknappen för sammanslagna LlamaIndex-svar; typkontroll/test/bygge återkörda, browser ej återkörd för just knappskyddet.
- **Riktig AI-planering:** [script](../bim-data/experiments/graph/verify_context.py), [rårapport](../bim-data/reports/context-d162.json). **3/3 godkända**, exakt tre anrop, svarande modell `gpt-5.5-2026-04-23`. Svensk brandklassfråga expanderar till FireRating och återhämtar **12/12 EI60-dörrar**; grafomskrivning ger `voids→fills` och två fönster; okänt X-99-intyg ger unresolved utan fabricerat antal. 4 286 tokens (3 391 input, 895 output), kostnad okänd. Bara syntetiska data; ingen appdatabas, traceexport eller svarsmodell. Ingen generell språk-/svarskvalitetsgaranti.
- **Dental-original:** läsande retrieverprov över ARC-vägg `3LbNSBzHHBSuzhUUvuwAbw`: **11/11 fönster**, samtliga med exakt voids→fills-kedja. 31 källor inom retrieverns 16 000 cl100k-tokens. Ursprungligt prov tappade direktanknutna fönster bakom lexikalt lika våningsgrannar; normaliserad kanalscore, mindre vikt på höggradiga nav och frågerelevanta fältutdrag rättade detta. Syntetisk hubbregression ingår i fullsviten. Detta prov avser retrieverns serialiserade källbudget, inte hela chattsammansättningens budget eller ett AI-svar.
- **Installation:** `llama-index-core==0.14.25` installerat i befintlig backendmiljö; pip check godkänt. Inga embeddings, ny grafdatabas eller LlamaParse införda.
- **Dental-reproducerbarhet:** [separat script](../bim-data/experiments/graph/verify_dental_context.py), [faktisk rårapport](../bim-data/reports/context-d162-dental.json). Omkörning gav samma 11/11, 31 källor och 16 000 retrievertokens; rapporten innehåller original-/kodhashar, paketversioner, källor och varje kedjas kontroll mot IFC-originalet.
- **Dokumentation:** 31 nya lokala D-162-länkar/ankare kontrollerade utan fel; git diff --check godkänd. Befintliga orelaterade arbetsändringar bevarade.
- **Ej kört:** full representativ A/B-utvärdering, live slutsvar över riktiga projektfiler, Langfuse-mottagning av det nya planeringssteget, lastprov, driftomindexering eller omstart av ordinarie API/worker. Befintliga original och historik bevarade.

## D-161 — IFC-relationsgraf

10 november 2026. Implementerat med separat planerare, byggare och oberoende granskare. [Avbockade kontrollpunkter](../graphdatabase.md#ifc-relationsgraf-d-161), [kontrakt](data-and-api.md#ifc-relationsgraf-d-161).

- **Backend, slutlig fullsvit:** `PYTHON_DOTENV_DISABLED=1 .venv/bin/python -m pytest -q tests`: **400 godkända, 1 hoppat**, 78,16 s. Åtta befintliga SWIG/PyMuPDF-deprecationsvarningar. Första fullsviten hade 399 godkända/1 hoppat före det sista regressionsfallet.
- **Riktade prov:** först 143 godkända för graf/index/API/sök/chatt. Efter slutlig scope-rättning: 47 godkända i graph_search/chat_tools/chat_routing/object_reviews. Oberoende granskare körde dessutom 42 graf-/chattprov efter rättningen; inga kvarvarande kodfynd.
- **Frontend:** typkontroll godkänd; hela Vitest **84 tester i 17 filer** godkända. Efter sista fallback-grinden: riktade 4/4 och typkontroll godkända. Slutligt produktionsbygge godkänt, 7,09 s; befintliga varningar om use client-direktiv och chunks över 500 kB kvarstår.
- **Kontrakt:** syntetiska IFC2X3/IFC4, 12 relationsfamiljer, direkta käll-ID:n, omvända vägar, dubbletter/cykler, saknade ändpunkter, arbetsgränser, kontextnoder utan mesh, strikt schema, count före källgräns, historisk generation, modellseparering, legacy utan falsk nolla samt sparad chatt/replay. Blandade frågor bevarar lyckat grafantal, avstår från oklart helmodellantal och förmedlar felet till provider. Providerprov använder testdubbel, inte verklig AI-kvalitetsmätning.
- **Rättade granskningsfynd:** vald icke-vägg gav först säkert nollantal; misslyckad graf tappade diagnos i blandad prompt; granskningsknapp kunde skicka ogiltig grafplan. Efter ny mixed-scope-grind hittade regressionstestet en andra beräkning via rank_frozen som åter gav noll; remainder går nu direkt till passage-sökning för just detta fall. Omprov och slutlig fullsvit passerar.
- **Riktiga original:** [rårapport](../bim-data/reports/graph-d161.json), [återkörbart script](../bim-data/experiments/graph/verify_original.py). Dental ARC-vägg #94 (`3LbNSBzHHBSuzhUUvuwAbw`): **11 fönster** från direkt originaljoin och executor, alla slut-ID:n och visad kedja matchar; limit=1 ändrar inte antal. HVAC-port #78494: **1 ägarobjekt**, samma facit och exekverat resultat. SHA-256 matchar D-160 för båda originalen. Bara filläsning och nytt minnesindex, ingen appdatabas eller AI.
- **Extraktionskontroll på original:** ARC 3 796 noder/11 868 kanter; HVAC 12 189/18 762. Ändpunkter och originalrelationernas STEP/GlobalId kontrollerade. ARC:s boundsSpace är partiell: 209 av 3 124 relationer saknar målelement. voids/fills är kompletta relativt de exporterade relationerna. Ingen garanti om verklig fysisk fullständighet, fler exporter eller generell prestanda.
- **Ej kört:** browser/E2E, live-AI, Langfuse-leveransprov, driftomindexering och ordinarie API-/workeromstart. UI-skydden är enhetstestade och typkontrollerade; faktisk browserinteraktion är inte verifierad här. Inga nya paket, databasändringar eller dokumentimporter.
- **Dokumentation:** 31 nya grafhänvisningar och lokala ankare kontrollerade utan fel; git diff --check godkänd. Befintliga orelaterade arbetsändringar bevarade.

## D-160 — Research och direkt IFC-inventering

[Metod, resultat och gränser](../graphdatabase.md#egen-kontroll-av-två-ifc-original): två IFC2X3-original lästa med IfcOpenShell 0.9.0.post1, 17 klass-/relationsinventeringar per fil, portägare/riktningsvärden och ny SHA-256-kontroll. Ingen appdatabas, ny geometri, adapterinstallation eller AI-körning. Kod-/primärkällereview genomförd; app-/browsertester och prestandaprov ej körda för dokumentationsändringen.

Dokumentkontroll: 19 lokala länkar/ankare i det nya avsnittet och dess hänvisningar godkända; 33 unika källposter. Inga avslutande blanksteg i D-160-avsnittet. `git diff --check` för de sex berörda docs-filerna godkänd.

## D-155 — Plan för dokumentparsning och grafdatabas

D-155: se [samlad grafplan](../graphdatabase.md#verifiering-d-155).

## D-154 — Byggnadsgraf, förundersökning

D-154: se [samlad grafplan](../graphdatabase.md#verifiering-d-154).

## D-153 — Chatt utan screenshot

27 oktober 2026. Frontendens automatiska modell-/PDF-capture, förhandsbild och bildrad borttagna. Verifiering mot isolerade fixturer; ingen ändring av projektdata.

- Typkontroll: godkänd.
- Vitest: 17 filer, 82 tester godkända. Objekturval och retry av historisk bildreferens ingår.
- Produktionsbygge: godkänt. Vite varnar om ignorerade use client-direktiv i beroenden och chunkstorlek över 500 kB.
- Browser: 19/19 godkända i chat-context.spec.ts och model-priority.spec.ts mot separat Vite på port 5186 (186,8 sekunder). Modell-/PDF-fråga, retry efter kamerarörelse, översikt, omladdning och mobilbredd skickar inga screenshots. Objekt-/filurval och modellernas bakgrundsladdning/cache fungerar fortsatt. Befintliga text-, käll- och avbrottsprov passerar.
- Dokumentation: nya lokala länkar/ankare kontrollerade utan fel; git diff --check godkänd. Testets desktopvy visuellt granskad.
- Testmiljö: första Vite-starten nekades av sandboxens portbindning (EPERM); godkänd eskalering gav fungerande server och browserkörning.
- Gränser: backend/AI ändras inte och har inte körts om. Ingen verifiering av verkliga AI-svar, vägg–fönster-räkning eller fullständig modellkontroll genom denna ändring. [Fortsatt arbete](visual-chat.md#serververifierat-antal-och-fullständig-modellkontroll).

## D-152 — RAG vid obesvarad modellfråga

26 oktober 2026. Hela backendsviten: **357 godkända, 1 hoppat**, befintliga SWIG/PyMuPDF-varningar. Körning: PYTHON_DOTENV_DISABLED=1 .venv/bin/python -m pytest -q tests. Riktad första körning gav 113 godkända och ett äldre test som krävde stopp före AI; full första körning hittade ytterligare två gamla antaganden om samma stopp. Testkontrakten uppdaterades med SDK-dubbel i kraschprocessen och kontroll att tidigare källtext inte skickas i nytt tomt scope; slutlig fullsvit godkänd. RTK:s pytest-wrapper kunde inte starta lokal pytest; exakt venv-kommando kördes därefter via rtk proxy.

Nya/regressionsprov täcker skärmbildens exakta stavade fråga med fryst bild, explicit objekturval, generationer, replay utan nytt AI-anrop, PDF-antal med och utan känd frågegrammatik, bortvalda filer, blandade frågor, ogiltiga källnummer, tomma träffar, saknad nyckel och bevarade exakta beräkningar. Testdubblar verifierar anropsdata och kontrakt, inte AI-kvalitet.

Två riktiga AI-anrop med gpt-5.5 mot tillfällig SQLite-installation och **syntetiskt** underlag, [rårapport](../bim-data/reports/rag-chat-d152.json):

- ”hur många fönster ha vägen” + väggbild med tre fönster → ”Väggen har 3 synliga fönster i bildutsnittet [2].” Svaret skiljer synligt antal från verifierad modelltotal. 4,92 s.
- ”Hur många fönster har norra väggen?” + PDF med angivet antal → tre fönster med korrekt sida/källnummer. 1,47 s.

Första liveförsöket gav Connection error för båda fallen genom sandboxens nätbegränsning. Omkörningen med godkänd nätåtkomst lyckades; ingen leverantörsnyckel loggades, inga användarprojekt ändrades och Langfuse-export var avstängd i proven. Tiderna är två enskilda API-prov, ingen prestandagaranti eller bred kvalitetsutvärdering.

Lokal API-process startades om med befintligt startskript efter kontroll av noll körande jobb och noll strömmande chattar; /status verifierar API, databas och worker. Frontendkod är oförändrad: inget frontendbygge eller browserprov kördes. Ingen generell graf, omindexering, full IFC/PDF-täckning eller test mot användarens faktiska modell påstås.

## D-151 — Större bildmetadata

26 oktober 2026: **23 godkända** i `tests/test_visual_chat.py tests/test_chat_routing.py`, körda med `PYTHON_DOTENV_DISABLED=1 .venv/bin/python -m pytest -q` från backend. Isolerad SQLite, syntetiska bilder/modeller och mockad AI; inga externa AI-anrop eller ändringar i driftdata.

Nytt prov sparar och återläser 100 000 dolda ID:n (över 4 MiB metadata), skickar bildfrågan genom chattflödet, kontrollerar prompt under 10 000 byte med korrekt antal och bekräftar att originalets ID-lista består. Metadata över 32 MiB avvisas med svensk feltext. Befintliga prov täcker bildvalidering, generationer, scope, retry, historik och backup/restore. PyMuPDF/SWIG gav deprecationsvarningar.

Full backend-/frontend-/browsersvit, verklig storprojektslatens och liveAI kördes inte. Befintlig API-process startades inte om; den behöver omstart för nya gränsen. [Kontrakt](visual-chat.md#större-bildmetadata-d-151), [beslut](decisions.md#större-metadata-för-frysta-modellvyer).

## D-147-D-149 — Dalux-inspiration

26 oktober 2026. [Omfattning och kontrakt](dalux-improvements.md), [beslut](decisions.md#dalux-inspiration-punkt-3-5).

- **Frontend:** typkontroll och Vitebygge passerar; 85 enhetstester i 17 filer passerar. Befintliga varningar om `use client` i beroenden och chunkstorlek kvarstår. Slutlig kod kontrollerad i en fryst temporär kopia; [SHA-256 för berörda runtimefiler](../bim-data/reports/dalux-frontend-source-hashes.json) var identisk med arbetsmappen vid kontrollen. Samtidig objektisoleringsändring D-150 är bevarad.
- **Backend:** full körning gav 351 godkända och ett fel i en exakt testförväntan: analysplatsen har nu även `modelGenerations`. Förväntan uppdaterades till det nya kontraktet. Omprov av `test_model_analysis_jobs.py` + `test_saved_view_generations.py`: 22 godkända. Tidigare riktat `test_saved_view_generations.py` + `test_workspace.py`: 25 godkända. Inget känt kvarvarande backendfel; hela sviten återkördes inte efter den rena testjusteringen. MuPDF/SWIG-deprecationsvarningar kvarstår.
- **Browser:** native IndexedDB och riktig WebGL med isolerade HTTP-fixturer. Provar omladdning efter tappad create-/upload-kvittens, samma requestnycklar och bildbytes, exakt PDF-plats, postfel före frisk post, manuell rättning, fullt lagringsutrymme, kvarvarande skickat-kvitto vid appstart, historiska modellgenerationer och retry som bevarar aktiv scen. 14 unika fall passerar: 13 i den frysta huvudkörningen och det återstående arkiverade PDF-fallet efter rättad/omstartad testserver. Ingen produktionskod ändrades för PDF-omprovet.
- **Fel under verifieringen:** första backendprovet innehöll också ett test som ändrade sin egen förväntansdict; fixturen rättades med deepcopy. En äldre browserförväntan krävde manifest-URL utan `view=viewer`; den jämför nu exakt version/generation oberoende av frågeparametrarnas ordning. Ny köåterläsning fick egen GET-fixtur. Körningar i den aktiva frontendmappen stördes av HMR och delad Playwright-resultatkatalog (`ENOENT` i tracefiler). Därför användes fryst källa, separat port och egen outputkatalog. I den frysta kopian blockerades först PDF-workern av Vites filåtkomst till länkad node_modules; endast kopians testserverkonfiguration rättades.
- **Modellprov:** ett varv vardera DigitalHub VS och Sixty5 VS, riktiga lokala publika artefakter. 1 034 respektive 22 703 objekt, exakt packningsparitet, surface-pick och oförändrade källhashar passerar. [Rå rapport](../bim-data/reports/dalux-format-gpu.json) och [tolkning](dalux-improvements.md#format-och-gpu-anrop-d-149). Ingen ny produktionsloader, komprimeringsjämförelse, SDK-instansrendering, faktisk GPU-exekveringstid eller generell hastighetsgaranti.
- **Dokumentkontroll:** 1 186 lokala länkmål i berörda guider/inspo/experimentguide finns; nya D-147–D-149 och samtidig D-150 förekommer vardera en gång som beslutsdefinition. `git diff --check` passerar.

Ej kört: full live-API-browserkedja med verkliga offlineväxlingar, Safari/Firefox/mobil, service-worker/offlineinloggning, stor mängd köbilder, samtidiga riktiga användare/flikar, PostgreSQL-fullsvit, produktionsdriftsättning. Köns HTTP-prov kompletterar befintliga backendtester av serverdeduplicering; ingen Dalux-server eller originalapp användes.

## D-150 — Objektisolering

Kameraförtydligande, samma datum: `reset(false)` bevarar hela kameraposen och avbryter eventuell pågående kameraförflyttning. Typkontroll, bygge och båda riktade browserproven godkända; browserproven kompletterade med exakt jämförelse av position, riktning och projektion/zoom före och efter återvisning. Enhetstester och full E2E-svit kördes inte om för denna följdändring.

26 oktober 2026. Godkänt: `npm run typecheck`, 84 enhetstester i 17 filer, `npm run build` och två riktade Playwright-fall i `viewer-usability.spec.ts` (`-g 'isolation toggles'`). Browserproven använder riktig WebGL med syntetiska modeller via befintlig `walkHarness`, separat Vite på 5175 och ingen backenddata. Täcker en/två objekt, knapptext, faktisk objektsynlighet, omval av samma objekt, rensat våningsfilter/snitt, ny isolering efter återställning och **Visa dolda objekt**.

Första lokala serverstarten blockerades av sandboxens `listen EPERM`; tillåten omkörning lyckades. Bygget gav varningar om ignorerade `use client`-direktiv och stora paketdelar. Full E2E-svit, backendtester och verkliga stora byggnader kördes inte för denna avgränsade frontendändring. [Beteende](frontend.md#objektisolering-d-150), [beslut](decisions.md#växla-objektisolering).

## D-146 — Återkontroll mellan modellrevisioner

26 oktober 2026. Implementerat och verifierat med isolerad SQLite, syntetiska IFC-modeller i verklig IfcOpenShell-motor och browserprov. Ingen driftdata ändrad, inga externa AI-anrop för återkontroll.

- **Backend:** full `pytest -q tests`: **349 godkända** före sista avgränsade härdningen. Därefter **83 godkända** i `test_issue_rechecks.py`, `test_model_analysis.py`, `test_model_analysis_jobs.py`, `test_chat_routing.py`, `test_visual_chat.py` och `test_issue_chat.py`, inklusive ett nytt äldre-port-fall. Fullsviten kördes inte om efter dessa sista ändringar.
- **Innehåll:** samma ärende-ID, oförändrad arbetsstatus/plats/journal, nya källor i revision B, fyra kontrollstatusar, ändrat mått/tolerans, saknat explicit parkvitto, fel/avbrott, ny generation medan gammalt jobb kör, inga dubbla förslag, chattens sparade svar och replay samt äldre portfynd utan entydig identitet. Verklig IFC-motor provar korrigerad kollision, objekt som saknas i visningsindex, målträff trots avkortad allmän fyndlista, rättad portposition och borttagen portrelation. Borttagen relation ger ingen godkänd kontroll.
- **Frontend:** `npm run typecheck`, **79 enhetstester** i 15 filer och `npm run build` godkända. Bygget ger befintliga tredjepartsvarningar om `use client` och stora chunks. Python ger SWIG-/PyMuPDF-deprecationsvarningar.
- **Browser:** **4/4 godkända** i `issue-rechecks.spec.ts` och `model-analysis.spec.ts` mot isolerad Vite på 5198. Återkontrollprovet mockar API och vyvärd; provar start, tidigare/nya belägg, oförändrad arbetsstatus, gammal exakt generation och mobilkort utan horisontellt överflöde. Två äldre placeringsprov använder riktig WebGL med mockade modellunderlag. Desktop-/mobilskärmbilder granskade visuellt.
- **Fel under arbetet:** sandboxen blockerade först lokal server/Chrome-start; omkörning med tillåten lokal processåtkomst lyckades. Nytt browserprov försökte läsa problemkortet efter källklick, som avsiktligt stänger kortet; testordningen rättades. Två äldre prov krävde en URL utan befintligt `view=viewer`; kontrollen jämför nu sökväg och exakt generation. Samtidiga första omkörningar kolliderade även om Playwrights artefaktkatalog; slutkörningen var sekventiell och godkänd.
- **Dokument:** 155 lokala länkar kontrollerade i berörda inledande avsnitt; D-146:s målrubriker och unikt besluts-ID verifierade. `git diff --check` passerade för berörda spårade kod-/dokumentfiler.

**Inte kört/inte utlovat:** ny PostgreSQL-körning, full E2E-svit, driftsättning/omstart av användarens app, verkliga kundrevisioner, stora ärende-/jobbhistorikers prestanda, automatisk GUID-mappning eller återkontroll av manuella/PDF-ärenden. Testet med IFC är verklig geometri på syntetiskt underlag, inte ett bevis på fysisk åtgärd eller allmän projekteringsriktighet. [Beteende och gränser](model-analysis.md#återkontroll-mellan-modellrevisioner-d-146), [beslut](decisions.md#återkontroll-mellan-modellrevisioner).

## D-145 — Gemensamt objekturval

26 oktober 2026. [Beslut](decisions.md#gemensamt-objekturval-för-granskning), [återkörning](development.md#objektgranskningar-d-145).

- Backend: 73 godkända tester i `test_object_reviews.py`, `test_structured_search.py`, `test_structured_api.py`, `test_chat_tools.py`, `test_chat_routing.py` och `test_api_routing.py`. Isolerad SQLite och syntetiska index; inga riktiga AI-anrop. Fem nya granskningsprov täcker 207 träffar över tre sidor, identiskt medlemskap, saknat/null/blankt kontra dubbla egenskaper, namngivning/409, generation/historik, tvetydiga våningar, byggnadsgränser, tomt scope och oförändrat gammalt resultat efter filterändring.
- Frontend: `npm run typecheck`, samtliga 79 enhetstester och `npm run build` godkända. Bygget har varningar om tredjepakets `use client` och stora chunks; backend rapporterar befintliga SWIG-deprecationsvarningar.
- Browser: 29/29 godkända i `object-review.spec.ts`, `viewer-usability.spec.ts` och `chat-context.spec.ts`, mot separat Vite på loopback 5184. Chatt → 107 objekt/två sidor → fokus/egenskaper → sparning → omladdning → ändrat filter → återöppnat sparat urval provat. Separat WebGL-prov kontrollerar faktisk `highlighted`-status och avvisar samma objektreferens med fel generation. Första försöket hade fel förväntat internt ID i testet; implementationens ID inkluderade korrekt generation. Förväntningen rättades före godkänd återkörning.
- Slutkontroll: de två granskningsfallen åter godkända efter rensning av gammalt objektval vid filterbyte. Ett tillagt tredje fall avslöjade att knappen under färdigt chattsvar använde retry-hjälpen, som avsiktligt avvisar färdiga svar. Knappen läser nu originalfrågan från sparad input eller matchande användarmeddelande; dess frysta generationer följer med. Riktat omprov godkänt. Totalt 30 unika browserfall godkända. Slutlig typkontroll/bygge och `git diff --check` godkända; 28 nya dokumentlänkar/ankare och unika D-144/D-145 kontrollerade.
- Visuell kontroll: skrivbordsskärmbild granskad; filterredigeraren gjordes infällbar med synlig filtersammanfattning för att ge tabellen mer plats bredvid 3D-arbetet.
- Ej kört: riktiga stora kundmodeller, PostgreSQL-prov, live-AI, full backend-/E2E-svit och omstart av ordinarie API. Browserprov använder kompletta API-fixturer och riktig xeokit/WebGL; de ersätter inte ett end-to-end-prov mot verkligt IFC-original. Ingen prestandagaranti för stora snapshots.
- U21/D-144: endast checklistan och inriktningen ändrade. Ingen offlinekö borttagen; registrering på bygget och backendens bearbetningskö består.

## D-142 — Langfuse U17

26 oktober 2026. [Beslut](decisions.md#sammanhängande-langfuse-spårning), [drift](langfuse.md), [maskinläsbart körkvitto](../bim-data/reports/langfuse-u17.json).

- Befintlig privat `.env`: aktivering, EU-adress och projektnycklar finns. Inga nyckelvärden visades eller ändrades. Autentisering godkänd. Första nätförsöket stoppades av automatisk säkerhetsgranskning; efter verifiering av EU-adressen mot officiell dokumentation godkändes samma destination.
- Riktigt OpenAI-prov via appens API och worker i separat temporär SQLite-installation: nyskapad ensidig rapport om spricka i vägg i rum 101. Chatt `completed`; rapportjobb `succeeded` med ett källbelagt förslag. Ordinarie projektdata användes inte.
- **Faktisk Langfuse-mottagning via Observations v2:** chatt `766cb6eec636417da32edbb090d45694`, 6 observationer, 343 input/64 output token, katalogkostnad **0,003635 USD**. Analys `148d65e2414848b7ac4e1e3f03ab16de`, 8 observationer, 265 input/98 output token, katalogkostnad **0,004265 USD**. Cachetoken 0 i båda. Lokal kostnad förblir `null` utan lokala prisöverstyrningar; katalogkostnaden är inte leverantörsfaktura.
- Svar och förslag jämfördes med det syntetiska facit under Codexkörningen. `correctness=1` och `source_support=1` skickades och lästes tillbaka via Scores v3 för båda. Analysens poäng sitter på försökets observation `46155fddf98c90f4`, chattens på dess trace. Detta är ett avgränsat kopplingsprov, inte generell AI-kvalitet eller U06:s representativa utvärdering. Den parallellt tillkomna U06-köraren binder redan lokala trace-ID:n till fall/resultathash men stänger av extern export; dess baslinje har inte publicerats retroaktivt här.
- Första återläsningen använde ett legacy-API som gav **410** för projektets organisation; upprepade diagnostiska läsningar nådde **429**. Slutkodens `verify` använder Observations v2, explicit tidsfönster/paginering och inga automatiska retries. Inga nya AI-anrop behövdes för rättad återläsning.
- Full backend: `PYTHON_DOTENV_DISABLED=1 WORKSPACE_TRACE_LANGFUSE=0 .venv/bin/python -m pytest -q tests` → **329 godkända, 1 överhoppat**, 55,47 s. Efter sista mindre ändringarna: `test_analysis_observability`, `test_observability`, `test_observability_api`, `test_intelligence`, `test_report_coverage` → **49 godkända**. Befintliga SWIG-/fitz-varningar kvarstår. Ett tidigare testkommando hade fel relativ sökväg och körde inga tester; korrigerat kommando ingår i resultaten ovan.
- `test_analysis_observability` täcker tre samtidiga rapportdelar med verklig SDK/in-memory-exporter, separata usagevärden och korrekt parent-span, API→fel→retry→publicering, ritningsusage/ofullständigt svar, okänd kontra noll kostnad och poäng per försök. Övriga befintliga tester täcker avbrott, källkontroll och isolerade exportfel.
- Lokal API-process var avstängd. `sh bim-data/scripts/start_workspace.sh` startade aktuell kod; `/status` gav `status:ok`, `database:ok`, `worker:ok`. Inga befintliga API-processer behövde stoppas.
- Ej kört: frontend-/browserprov, separat PostgreSQL-testsuite, live ritnings-/IFC-analys eller representativ U06-utvärdering. Import/indexering och enskilda automatiska HTTP-retries ingår inte i nya spårsteg. `git diff --check` godkänd; 47 lokala länkar/ankare i berörd U17-dokumentation kontrollerade utan fel. Inga dubbla besluts-ID:n.

## D-140 — Gemensam utvärderingsbaslinje

26 oktober 2026. [U06](cross-document-test-plan.md#u06--körbar-gemensam-baslinje-d-140) genomförd med verkliga låsta original i separat SQLite-installation. Ordinarie data och produktionsrouting/parser/sökning ändrades inte av detta arbete.

- **Original:** SHA-256 för IFC/PDF och två PNG-bilder kontrollerade. Direkt IfcOpenShell-läsning gav 254 IfcDoor, 269 IfcSpace, 2A12:s höjd 2,8 m och aggregationsrelation till Second Floor. PDF-sidor 2/3 renderades med installerad PyMuPDF (Poppler saknades) och granskades visuellt före första körningen. [Belägg](../bim-data/evaluation/u06/v1/original-review.json).
- **Snabbprov:** 6/6 godkända, [råresultat](../bim-data/evaluation/u06/baseline-2026-10-26/smoke.json). Dessa tider avser fortfarande bara lokala funktioner.
- **Livebaslinje:** 12/12 slutförda, åtta AI-anrop och två verkliga PDF-bildfall efter användarens uttryckliga godkännande. 9/12 helt uppfyllda enligt Codex-granskning; P01/R01 missade originalets höjd/våningsrelation och M01 gav generellt parsersvar. [Svar](../bim-data/evaluation/u06/baseline-2026-10-26/results.json), [motiverad granskning](../bim-data/evaluation/u06/baseline-2026-10-26/review.json), [separata mått](../bim-data/evaluation/u06/baseline-2026-10-26/summary.json).
- **Mätning:** median 2,17 s, p95 10,65 s för in-process ASGI-tid; 14 298 token över åtta provideranrop. Kostnad okänd, inga gissade priser. Båda bilderna hade `image_sent:true` och enbart visual-citationer. Importtid, serverns first-token och total tid ligger separat.
- **Skydd/regression:** 63 tester godkända för ny runner, visual chat, structured API, chat tools och observability. Sju befintliga SWIG-varningar. Tester täcker ändrade original/facit, läckagegräns, tomma/dubbla ID, hashbunden granskning, saknade/felaktiga betyg, fall som saknas på båda A/B-sidor, bibehållna misslyckanden, okänd kostnad, A/B med olika studier, överskrivningsskydd, ofullständig SSE och isolerad miljö. [Logg](../bim-data/evaluation/u06/baseline-2026-10-26/tests-final.log).
- **Identiteter/dokumentation:** samtliga svar kontrollerade mot explicit scope och rätt generation; modell-GUID verifierade i originalet och bildhashar mot frysta filer. [Källaudit och kodarkivkontroll](../bim-data/evaluation/u06/baseline-2026-10-26/source-audit.json). Lokala länkmål och `git diff --check` godkända. Samma A-data på båda sidor prövade jämförelseformatet; detta var inget B-produktprov.

Första försöket i sandlådan fick `Connection error` för åtta AI-fall; fyra deterministiska svar fungerade. Försöket bevaras lokalt i `.runtime/u06-baseline-a`. Automatisk säkerhetsgranskning stoppade därefter nätåtkomst tills användaren uttryckligen godkände mottagare/data/kostnad; den efterföljande körningen lyckades. Ett rent retrieval-prov finns separat i `.runtime/u06-retrieval`, aldrig märkt AI-kvalitetsresultat. En första testloggomdirigering använde fel relativ katalog; rättades och testerna kördes därefter.

Kodarkivets hashkontroll visar att produktens chatt-/parser-/sökfiler är oförändrade efter baslinjen. Parallellt arbete ändrade senare observability:s separata Langfuse-kommandon; baslinjen hade export avstängd och behåller sin exakta kodsnapshot. Runnern fick därefter sammanställningskommando, striktare facit-ID-kontroll och exitkod för misslyckade livefall. Inga nya AI-anrop krävdes för de ändringarna.

**Ej verifierat:** oberoende mänsklig granskning, B-variant/vinst, browserlatens/källklick, separat helrapportjobb, 3D/geometrisk analys, korsdokumentsamband, större holdout eller exakt leverantörskostnad. Full backendsvit/frontend/build/E2E kördes inte för denna CLI-ändring. Sammanställningen ger inga generella kvalitets- eller prestandagarantier.

## D-138 — CPU-skanning

26 oktober 2026. Användaren avgränsade U01 till CPU-/SDK-prestanda och godkände experiment med subagenter. [Ändringen](model-switching.md#cpu-skanning-d-138) är nio rader i `meshStream`; två regressionstester tillkom. Baslinje: Git `2d62e62c63b93958da05d929da481587f4d86956`. Original och modellgenerationer ändras inte.

### Nätfri laddning av verkliga VS-modeller

Isolerad Vite/Chrome, Apple M4/16 GiB, 1512 × 982, ordinarie grafikbackend. Artefakten förhämtas som Blob före tidtagning. Samma ModelLoading, geometri och xeokit i båda varianterna; en fristående viewer ersätter React-publiceringen. Tre alternerade varv, nya contexts; ingen CPU-sampling i A/B-serien. [Separata sampleprofiler](../bim-data/reports/viewer-cpu-profile-summary.json) pekade ut cirka 8,72 s självskanning i Sixty5-baslinjen, medan geometriberedningen bara tog cirka 0,19 s. Dessa profilerade tider ska inte jämföras direkt med A/B-tiderna. [Sixty5:s råprofil](../bim-data/reports/viewer-cpu-baseline-sixty5.cpuprofile) kan öppnas i Chrome DevTools.

| VS-modell | Objekt | Baslinje median (min–max) | Native-skanning median (min–max) | Medianvinst |
| --- | ---: | ---: | ---: | ---: |
| DigitalHub | 1 034 | 4,55 s (3,88–5,07) | 2,59 s (2,58–2,60) | 43,2 % |
| Sixty5 | 22 703 | 25,90 s (22,89–27,07) | 16,33 s (14,75–19,66) | 37,0 % |

Samtliga sex par snabbare; **12/12** loaderprov med förväntat objektantal och fungerande ytträff. [Full A/B-rapport med råvärden och hashkontroller](../bim-data/reports/viewer-cpu-parser-ab.json). Källhashar oförändrade under serien. Samma bounds/vertex-/triangelantal. Heap+backing efter GC i stort oförändrat: cirka 53,4 MB respektive 308,4 MB. Median samplad renderer-RSS-topp: DigitalHub 722,8 → 738,6 MiB, Sixty5 867,6 → 869,7 MiB. Enstaka RSS-toppar varierar; detta är ingen minnesvinst eller full GPU-mätning.

Ingen generell FPS-/responsvinst påstås. Ursprunglig A/B hade oförändrad median frame-p95 för Sixty5 men ett parserprov med 308,2 ms största heartbeatgap. DigitalHubs frame-p95 ökade medan total laddtid minskade. Heartbeat är inte input-to-paint, och den första orbitkontrollen roterade per frame, vilket försvagar dess FPS-jämförelse. Kompletterande klick-/batchprov redovisas separat. Tiderna ovan är loaderns nätfria bygge, inte hela appens första öppning.

### SDK-screening

[Separat matris](../bim-data/reports/viewer-cpu-matrix.json): ett varv per variant och modell, **8/8** kontrollfall godkända. Sixty5: 250k-batch 22,63 s/57 lager; 125k 22,50 s/105 lager; 62,5k 23,42 s med ännu fler lager. Ingen tydlig ladd-/responsvinst motiverar batchändring. DigitalHub: 3,97 / 3,75 / 4,12 s i samma ordning. Enstaka varv är screening, inte säker rangordning.

Utan kantbygge: Sixty5 15,49 s, `createMesh` cirka 10,94 → 3,64 s och största anrop cirka 100 → 32 ms; DigitalHub 2,25 s. Varianten skickar tomma kantindex och ändrar bilden. **Inte införd**; kanter och batch250k består. En eventuell framtida worker måste bevara SDK:s kantalgoritm/RTC och provas separat. Screeningen använde tidsbaserad orbit med återställd kamera före bild/pick, till skillnad från den första A/B-serien.

### Klick under laddning

[Separat slutserie](../bim-data/reports/viewer-cpu-input.json): tre alternerade par per modell, **12/12 godkända** och 2 894 hanterade CDP-klick på en knapp som byter färg. Samma SDK-batch/kanter. Event Timing grupperas per interactionId; duration under 16 ms saknas och tider kvantiseras. Injektorn försöker var 50 ms men håller högst ett klick väntande; överhoppade tickar redovisas. Detta är observerad, censurerad input-till-paint i harness, **inte appens INP eller alla användarinteraktioners p95**.

| Modell | Hanterade klick före/efter | Observerade interaktioner före/efter | Observerad duration p95 före/efter | Processing delay p95 före/efter |
| --- | ---: | ---: | ---: | ---: |
| Sixty5 | 1 513 / 1 042 | 833 / 622 | 40 / 40 ms | 39,9 / 43,4 ms |
| DigitalHub | 211 / 128 | 133 / 97 | 72 / 72 ms | 74,6 / 71,4 ms |

Största observerade eventduration var 288 → 216 ms respektive 88 → 80 ms. Kortare laddning ger färre klickförsök; måtten bevisar ingen generell responsförbättring. Jämförbar tidsbaserad orbit: median av tre p95-värden 21,4 → 20,4 ms för Sixty5 och 17,2 → 17,2 ms för DigitalHub. Baslinje-/kandidatbilder med återställd kamera granskades visuellt. Laddtider med klick är ett eget försök; procentvinsterna ovan kommer från serien utan inputinjektion.

En [tidigare inputserie](../bim-data/reports/viewer-cpu-input-interrupted.json) avbröts efter cirka tre timmars värdtidssteg/misstänkt vila; den används inte som slutresultat. Ny stabil serie kördes med processbunden `caffeinate` och jämförelse av vägg-/monotontid; största klockskillnad 1,22 ms. Detta ändrar inga permanenta systeminställningar.

### Korrekthet och appregression

- Parserkandidaten fick 320 adversarial kontroller och 203 oberoende jämförelsefall utan fel. Full SHA-256-paritet över alla avkodade objekt, inklusive metadata/positions/index, godkänd för DigitalHub och Sixty5. Det permanenta [paritetsprovet](../bim-data/experiments/viewer-cpu/parity.mjs) återkördes på slutlig appkod; [rapporten](../bim-data/reports/viewer-cpu-parity.json) binder exakta käll-/artefakthashar. 1 034 respektive 22 703 objekt, totalt 5 342 298 vertex, identiska med originalparsern.
- `npm run typecheck`, **15 filer/79 enhetstester** och `npm run build` godkända. Byggvarningar om `use client` och stora chunks består. Loggar: `/private/tmp/bim-cpu-typecheck.log`, `/private/tmp/bim-cpu-unit.log`, `/private/tmp/bim-cpu-build.log`.
- Isolerad Vite 5187: `viewer-loading.spec.ts`, `model-priority.spec.ts` och `viewer-usability.spec.ts`: **9/9 godkända på 1,8 minuter**. Avbrott under inläsning/CPU-arbete, generationsbyte, cache/prioritet utan ny fetch, 30 s expiry, grafikåterstart, filter, bounds, kamera/snitt, objektlista, helskärm och planklick ingår. Logg `/private/tmp/bim-cpu-e2e.log`; artefakter `/private/tmp/bim-cpu-e2e`. Första serverstarten blockerades av sandlådans loopbackbegränsning; godkänd eskalering startade testservern.
- Slutligt [app-prov med verkliga modeller](../bim-data/reports/viewer-cpu-app.json): befintligt D-122-script mot skrivskyddad API 8023, **18/18 mätta faser godkända**, inga pageerrors eller skrivförsök och oförändrade JS-/CSS-hashar. En VS-hämtning per projekt trots av/på/prioritering; tre cachepåslag 78–84 ms för DigitalHub och 142–193 ms för Sixty5. Sixty5 nådde **51 497 objekt i tre discipliner**, ventilation över cachebudgeten kastades ut och omförsök avbröts korrekt. Största 50 ms-heartbeatgap **146,8 ms**. Heap+backing mellan första/tredje cacheåtergång ökade cirka 0,22 respektive 0,11 MB. Detta är funktions-/stabilitetsprov, inte ny rättvis A/B av appens totala laddtid. [DigitalHub-bild](../bim-data/reports/viewer-cpu-app-digital_hub.png) och [Sixty5-bild](../bim-data/reports/viewer-cpu-app-sixty5.png) visuellt granskade. Testprofilens chatt-GET gav känt 500-fel när återhämtning försökte skriva till read-only-DB; inget livechatt-/AI-godkännande. Egna testservrar, browsers och processbunden caffeinate avslutade; ordinarie server/original/driftdata bevarade.
- Ett tidigt mikrotest visade snabbare tripletloop men långsammare direkt indexloop. Geometriberedningen är en liten del av totalen; ingen sådan appändring gjordes. Ett tidigt parsertest jämförde `-0` med JSON:s serialiserade `0`; fixturen rättades. DigitalHubs första profileringsprov missade rören med för gles pick-grid och rapporterar därför underkänt kontrollfall; tätare grid passerade efteråt. Inget produktionsfel dolt genom omproven.

Slutlig dokumentkontroll: **1 159 lokala länkar/ankare**, unik D-138-definition och `git diff --check` godkända. Experimentets genererade Vite-cache rensad och ignorerad; mätunderlag bevarade. Andra samtidiga ändringar i arbetsytan bevarade.

[Återkörning och mätgränser](development.md#cpu-prov-d-138), [beslut](decisions.md#cpu-skanning-vid-modellladdning). Kvar: generellt input-to-paint-/mobil-/GPU-godkännande, godtyckligt stora enskilda objekt och samtliga discipliner. Synkron JSON.parse och SDK:s kant-/meshbygge består.

## D-139 — Chattrouting

26 oktober 2026. U05 verifierad genom riktiga HTTP/SSE-anrop mot isolerad SQLite och SDK-dubblar. Ingen extern AI eller ordinarie databas användes.

- Före fix: geometrikontroll + textfråga med `versionIds: []` gav samma verktygstext två gånger, även i sparat svar. Separata regressionsfall reproducerade att okänd el-/antalfråga slukade efterföljande text-/bildfråga.
- Slutkontroll: **120 godkända, 7 SWIG/PyMuPDF-varningar**, 20,08 s. Från `bim-main/backend`: `PYTHON_DOTENV_DISABLED=1 WORKSPACE_TEST_DATABASE_URL='' WORKSPACE_S3_BUCKET='' WORKSPACE_TRACE_LANGFUSE=0 rtk proxy .venv/bin/python -m pytest -q tests/test_chat_routing.py tests/test_chat_tools.py tests/test_structured_search.py tests/test_structured_api.py tests/test_visual_chat.py tests/test_issue_chat.py tests/test_search_evidence.py tests/test_chat_recovery.py tests/test_always_on_ai.py`.
- Nya HTTP-prov täcker dubblering, tomt scope, ursprunglig felstavade elfras, kvalificerad antalfråga, bevarad text-/bildfråga, källnummerfallback, ärendeantal, beständighet och återspelning. Verktygsprov täcker två separata unsupported-delar, partiellt modellindex och bevarad delfråga. Befintliga scope-, generations-, avbrotts- och AI-konfigurationsprov ingår.
- En oberoende subagent reproducerade tappad delfråga och hittade en följdregression för ärendeantal. Den fick eget rött test, rättades med ärenderouting före antalsdetektion och ingår i den gröna slutkörningen. Under testbygget rättades även ett lokalt testnamnfel och ett felaktigt krav på identiska SSE-chunkgränser; återspelning jämför nu hela sparade svaret och innehållet.
- 26 lokala länkar/ankare i D-139/U05-texten och unika beslutsdefinitioner kontrollerade. Riktad `git diff --check` godkänd. Whitespacekontroll av hela den redan oversionerade TODO-filen flaggade två befintliga rader utanför U05; de lämnades orörda. Ny testfil och ändrad U05-text har ingen sådan avvikelse. [Beteende](backend.md#chattrouting-d-139), [beslut](decisions.md#bevarade-delfrågor-och-enkla-verktygssvar), [spårning](traceability.md#chattrouting-d-139).

Ej kört: full backendsvit, frontend/browser-E2E, PostgreSQL, externa AI-anrop eller driftomstart. Serverns sammansättning provas; en verklig språkmodells fria återupprepningar eller svarskvalitet är inte bevisade. Högst fyra explicita frågedelar stöds av befintlig router. D-118:s planerare och ny el-/komponenträkning är inte implementerade. API behöver startas om för att använda ny kod.

## D-137 — AI alltid aktiv

26 oktober 2026. `WORKSPACE_AI_MODE`, `cloud_enabled`, lokalt chattläge, lokal rapportordmatchning och ritningens vektorspår som ersättning borttagna. Capabilities saknar `aiMode`; frontend beskriver alltid AI för nya analyser och bevarar historiska metodetiketter. U04 borttagen med övriga todo-ID kvar.

- Backend, `PYTHON_DOTENV_DISABLED=1 .venv/bin/python -m pytest -q tests`: **298 godkända, 1 hoppat över** (native OCR saknade språkdata i denna isolerade miljö), 81,86 s. SDK-dubblar, isolerad SQLite. Ny regression provar utelämnad/äldre/ogiltig lägesflagga, saknad nyckel, återförsök och utebliven lokal ritningsersättning. Rapportproven provar misslyckat jobb utan nyckel eller leverantör, utan publicerade förslag. Befintliga käll-, historik-, avbrotts- och verktygsprov ingår.
- Första riktade körningen: 114 godkända, fyra gamla förväntningar på lokal presentation/metod föll. Förväntningarna anpassades till AI-vägen före den godkända fullsviten.
- Frontend: **77 tester godkända**, typkontroll och produktionsbygge godkända. Bygget har varningar om tredjepakets `use client` och stor chunk. Ett omprov startades först från repo-roten och fick ENOENT för package.json; omkört från frontendkatalogen och godkänt.
- Webbläsare: **21 chattprov godkända** mot tillfällig preview på 8031; **2 rapportprov godkända** mot Vite dev på 8032. Alla API-anrop simulerades. Sandboxen stoppade först server-/Chromestart; proven kördes sedan med tillåten lokal processstart. Första rapportförsöket fick HTTP-fel på startsidan; nästa visade att dess källmodulsmock kräver dev-server, där båda proven passerade. Inga produktändringar gjordes för dessa miljöfel. Tillfälliga servrar stoppade.
- Dokument: U04-rubrik borttagen, exakt övriga 19 ID bevarade, D-137 definierad en gång. 1 298 lokala länkar/ankare löstes i kontrollen; sex återstående hänvisningar till parallell D-138 var ännu inte färdigskrivna och lämnades orörda. Ett eget ändrat AI-rubrikankare rättades och omkontrollerades. `git diff --check` godkänd.

Ej kört: verkliga externa AI-anrop, full E2E-svit, PostgreSQL, Docker-start eller omstart av ordinarie API/worker. Befintlig privat `.env`, data och parallella laddningsändringar bevaras. Aktivera kodändringen genom omstart av API/worker; frontendbygget är färdigt.

## D-136 — Förundersökning av U01

26 oktober 2026. [U01](TODO_GRANSKNING.md#u01--första-3d-laddningen-och-respons) preciserad efter läsning av LoadWork, ModelLoading, meshStream, meshGeometry, ModelViewport, konvertering, generations-/artefakt-API och appfabrik. Jämförd med D-102/D-122:s dokumenterade prov och gzip-rårapport samt primärkällor för xeokit, IfcOpenShell, workers, gzip och browsermätning.

Dokumentationsändring. **945 lokala länkar/ankare**, unik D-136-definition och `git diff --check` godkända. Inga nya laddtider, inputmått eller optimeringar verifierade. Inga apptester, typecheck, bygge, E2E, stora-modellprov eller driftändringar körda; de krävs först för kommande implementation/mätning. Befintliga ocommittade dokumentändringar bevaras.

## D-135 — Samlad granskningslista

26 oktober 2026. Dokumentationsgranskning av plansammanfattningen, rotens 3D-/funktionsanteckningar och berörda kodkedjor → [U01–U20](TODO_GRANSKNING.md). Inga runtimeändringar eller nya tester skrivna.

- Frontend, `npm test -- src/workspace/tests/viewports/loadWork.test.ts src/workspace/tests/viewports/meshStream.test.ts src/workspace/tests/viewports/meshGeometry.test.ts src/workspace/tests/viewports/storeys.test.ts`: **4 filer, 14 tester godkända**, 529 ms.
- Backend, `.venv/bin/python -m pytest -q tests/test_chat_tools.py tests/test_report_coverage.py tests/test_model_conversion.py tests/test_evaluate_chat.py`: **23 godkända**, 2,93 s. Sju SWIG-deprecationsvarningar samt motsvarande avslutsvarning. `WORKSPACE_TEST_DATABASE_URL` avlägsnades för körningen; isolerade SQLite-/filfixturer. Traceexport avstängd, inga liveAI-anrop.
- Statisk granskning visar dubblerad `toolAnswer`-prefixering i workflow-grenen med openai, tom källista och inget valt ärende. **Inte körreproducerat eller rättat**; U05 beskriver nästa prov. AI-lägesbedömning skiljer också mellan capabilities/provider och chatt; U04 anger utredningen.
- **85 lokala länkar/rubrikankare** i den nya listan och tillagda dokumentavsnitt kontrollerade utan fel; 20 unika U-ID:n och en D-135-definition. Första `git diff --check` flaggade befintligt avslutande blanksteg på 3D-anteckningens sista rad när slutradbrytning tillkom; blanksteget rättat. Slutkontrollen godkänd. Befintliga ändringar i plansammanfattningens index/besluts-/spårningsposter bevaras.
- Inte kört: full svit, typecheck/bygge, E2E/browser, ny verklig modell-/GPU-mätning, liveAI, LlamaParse, Langfuse-export, Railway/containerdrift eller produktionskonfiguration. Tidigare D-122-mätningar återges med deras ursprungliga begränsningar; de är inte nya resultat.

## D-133 — Tydligt workerval

25 oktober 2026. [Beslut](decisions.md#tydligt-workerval), [drift](development.md#workerval-d-133), [spårning](traceability.md#workerval-d-133).

- **49 godkända, 7 SWIG/PyMuPDF-varningar**, 28,30 s. Från `bim-main/backend`: `PYTHON_DOTENV_DISABLED=1 WORKSPACE_TEST_DATABASE_URL='' WORKSPACE_AI_MODE=sources WORKSPACE_S3_BUCKET='' WORKSPACE_TRACE_LANGFUSE=0 .venv/bin/python -m pytest -q tests/test_worker_recovery.py tests/test_api_routing.py tests/test_workspace.py tests/test_chat_recovery.py`.
- Fyra nya startprov avvisar `5`, `true`, tom sträng och ` 1 ` innan databaskonstruktorn anropas. Två nya prov verifierar att `0` och saknat värde ger extern workerstatus utan inbyggd tråd. Befintligt livscykelprov verifierar start/stopp med `1`; övriga fall täcker workeråterhämtning, appseparerade databaser, workspace och chattåterhämtning.
- 21 tillagda dokumentationslänkar/ankare och unika besluts-ID kontrollerade. `git diff --check` godkänd.
- Isolerad SQLite och avstängd privat dotenv/traceexport. Ingen driftomstart, PostgreSQL-/full backendsvit, browser-E2E eller containerkörning utförd. `.env`, lokal startprofil och Compose ändrades inte.

## D-132 — Mappar för rotmoduler

24 oktober 2026. [Kodkarta](backend.md#mappar-för-rotmoduler-d-132), [beslut](decisions.md#mappar-även-för-backendens-rotmoduler), [beroenden](dependencies.md#rotmodulernas-beroenden-d-132), [spårning](traceability.md#mappar-för-rotmoduler-d-132). Äldre körprotokoll nedan behåller sina dåvarande modulnamn; dagens manuella startvägar finns i [utveckling](development.md#mappar-för-rotmoduler-d-132).

- Slutkod: **287 godkända, 0 överhoppade, 8 befintliga varningar** på SQLite, 57,02 s. Samma fulla svit med delad klientfixtur mot separat PostgreSQL-testdatabas: **287 godkända, 0 överhoppade, 8 varningar**, 64,89 s. Egen SQLite används fortsatt av fall som uttryckligen skapar den. Native swe/eng-OCR kördes i båda omgångarna; varningarna gäller SWIG/PyMuPDF/fitz.
- Kommandobas från `bim-main/backend`: `PYTHON_DOTENV_DISABLED=1 TESSDATA_PREFIX=/Users/rs/Desktop/bim/bim-main/.runtime/tessdata WORKSPACE_AI_MODE=sources WORKSPACE_S3_BUCKET='' WORKSPACE_TRACE_LANGFUSE=0 .venv/bin/python -m pytest -q tests`. SQLite satte `WORKSPACE_TEST_DATABASE_URL=''`; PostgreSQL pekade på en ny isolerad `bim_folders_<unik>_test`, som raderades efter provet. Testsuiten använde inte appdatabasen eller privat dotenv. Råloggar: `/private/tmp/bim-root-folders-sqlite-final.log`, `/private/tmp/bim-root-folders-postgres-final.log`.
- Första flyttkörningen gav **285 godkända, 1 fel**: ett hårt processavbrottstest hade gamla importer inuti en Python-scriptsträng. De tre importerna uppdaterades. Det nya [default-datarottestet](../bim-main/backend/tests/test_database.py) använder temporär filbas och minnesdatabas för att skydda samma backendrot efter flytten. Slutomgångarna ovan provar båda fallen.
- Oberoende reviewer: **282 toppfunktioner/klasser** jämförda mot före-flytt efter normalisering av importer/modulnamn. Endast avsiktliga sökvägs-/CLI-namnsändringar; processing behåller fsync och båda explicita os._exit-vägarna. **62 rena subprocess-importer**, **282 annotations-/globalkontroller**, sex nya CLI `--help`, `.env`-/dist-/defaultdatabaser samt samma identitet för samtliga **10 ORM-klasser** godkända. Inga gamla rootmoduler/alias eller dubbla ORM-definitioner. Repositorys aktiva kod/konfiguration har inga gamla modulreferenser utöver oförändrat loggernamn och filnamnet `workspace.db`.
- Exakt oförändrad OpenAPI och dependency-identitet kontrollerades. De **69 HTTP-registreringarna** behåller ordning och kontrakt. Docker, Compose, datakitskript, subprocessstart och monkeypatchmål följer `app/`, `core/`, `cli/`.
- Lokal utvecklingsdrift: frisk API/worker, noll köade/pågående jobb och noll streamingmeddelanden före SIGTERM av PID 81760. Samma startskript/profil startade `workspace.app.main:app`, PID **83972**. Läsande smoke gav DB/worker ok, exakt oförändrad levande OpenAPI, 19 byggnader, läsbar befintlig arbetsyta och frontend `/` 200. Radantal i sex centrala tabeller var oförändrade. Rapport `/private/tmp/bim-root-folders/live-after.json`; serverlogg `/private/tmp/bim-root-folders-server.log`. Servern lämnas igång; inga databasfiler, original eller privat konfiguration flyttades.

Slutkontroll: **1 471 lokala länkar/ankare**, **326 interna importmål**, **124 kompilerade Pythonfiler**, unika besluts-ID och `git diff --check` godkända. Shellsyntax för båda startskripten och `docker compose --env-file /dev/null config --quiet` godkända utan privat dotenv. Inget frontendbygge, browser-E2E, containerbygge eller verifieringsanrop mot live-AI/S3/Langfuse kördes. Samma testutfall och bevarade kroppar ger avgränsat regressionsbevis, ingen garanti för varje extern installation.

## D-131 — Hela backendens organisation

24 oktober 2026. [Aktuell ägarkarta](backend.md#ansvarsfördelning-d-131), [beslut](decisions.md#hela-backendens-ansvarsfördelning), [beroenden](dependencies.md#backendens-ansvar-d-131).

- Slutkod med installerade svenska/engelska OCR-data: **286 godkända, 0 överhoppade, 8 befintliga varningar** på SQLite, 56,38 s. Samma fulla svit med gemensamma klientfixturer mot en ny isolerad PostgreSQL-databas: **286 godkända, 0 överhoppade, 8 varningar**, 62,53 s. Tester som uttryckligen skapar egen SQLite använder fortsatt den; PostgreSQL-körningen provar den delade klientens PostgreSQL-väg, inklusive dess race-/lease-/historikfall. Native OCR kördes i båda omgångarna.
- Kommandobas från `bim-main/backend`: `PYTHON_DOTENV_DISABLED=1 TESSDATA_PREFIX=/Users/rs/Desktop/bim/bim-main/.runtime/tessdata WORKSPACE_AI_MODE=sources WORKSPACE_S3_BUCKET='' WORKSPACE_TRACE_LANGFUSE=0 .venv/bin/python -m pytest -q tests`. SQLite satte `WORKSPACE_TEST_DATABASE_URL=''`; PostgreSQL satte URL till en separat ny `bim_reorg_<unik>_test`. Ingen privat `.env` lästes av testerna. Testdatabasen raderades efter godkända prov; ordinarie appdatabas användes inte av testsuiten. Råloggar: `/private/tmp/bim-backend-reorg-sqlite-ocr.log` och `/private/tmp/bim-backend-reorg-postgres-ocr.log`.
- Etapper: domän-/serviceflytt **284 godkända, 1 överhoppat**. Första queue/intelligence-delningen fick **4 fel, 280 godkända, 1 överhoppat**: saknad `Literal` gjorde DrawingDefinition ofullständig. Reviewern upptäckte också borttagen `Path` för future-annotations. Båda importerna återställdes; berörda flöden omprovades **60/60**. Utan explicit OCR-datakatalog gav därefter slutstrukturen **285 godkända, 1 överhoppat** på både SQLite och PostgreSQL; sista körningarna ovan stänger OCR-luckan. Varningarna gäller oförändrade SWIG/PyMuPDF-/fitz-deprecations.
- Reviewern hittade en namnkonflikt som den gamla sviten inte nådde: en bevarad metadatafunktion använde lokal `score` samtidigt som dess hjälpare döpts till `score`. Hjälparen heter nu `lexical_score`; [ett nytt regressionsfall](../bim-main/backend/tests/test_retrieval_lexical.py) kontrollerar objekt- och sammanfattningskällor med exakt version/generation. Ingen äldre hjälpfunktion raderades för att den saknade anrop i dagens app.
- Oberoende review: **281 ursprungliga toppfunktioner/klasser** jämfördes mot före-flytt efter normalisering av import-/ägarreferenser; chattflödets kropp bevarades när route/default flyttades till adaptern. **42 modulkonstanter** kontrollerades. Avsiktliga skillnader är worker-CLI:ns extra `.env`-mappnivå, bevarat loggernamn och borttagen onödig självimport. Sex testfixtur-/byggarfunktioner flyttades med samma beteende. En gemensam LostLease-klass och korrekt monkeypatchägare kontrollerades.
- **62 moduler** importerades var för sig i ren subprocess: inga importordningsfel. Globala referenser och `typing.get_type_hints` för **282 egna funktioner/klasser** kontrollerades utan fel efter annotationsrättningen. Fem argparse-CLI:er (`worker`, `maintenance`, `index_models`, `legacy_import`, `evaluate_chat`) gav exit 0 för `--help`. Worker-/processing-/maintenance-/schema-/blobgränser och Dockerfilens kopiering av hela paketet granskades.
- Samtliga **69 HTTP-registreringar i ursprunglig ordning** och hela OpenAPI är exakt lika D-130:s sparade före-baslinje. CLI-/import-/annotations-/algoritmkontrollerna kördes av en oberoende reviewer-subagent; inga kvarstående konkreta regressionsfel hittades. Interna Pythonmodulvägar har avsiktligt ändrats; kända repo-/datakitanrop och testpatchar är uppdaterade.
- Lokal utvecklingsdrift uppdaterad: före stopp var API/worker friska, inga köade/pågående jobb och inga streamingmeddelanden. Gammal Uvicorn PID 75679 avslutades med SIGTERM; befintlig `bim-data/scripts/start_workspace.sh` startade ny PID 81760 med samma profil och inbyggd worker. Efter start gav `/status` ok för DB/worker, levande `/openapi.json` var exakt oförändrad, 19 byggnader och en befintlig arbetsyta kunde läsas och frontendens `/` gav 200. Antal dokument, versioner, generationer, chunks, entiteter och revisionssnapshotar var identiska före/efter. Detta är läsande smoke och radantalskontroll, inte en ny fullständig data-/hashrevision. Rapport `/private/tmp/bim-backend-reorg/live-after.json`; serverlogg `/private/tmp/bim-backend-reorg-server.log`.

Slutkontroll: **1 401 lokala länkar/ankare**, **209 interna importmål**, kompilering, unika besluts-ID och `git diff --check` godkända. En felaktigt omskriven testlänk och äldre frontendankare rättades vid länkkontrollen. Inget frontendbygge eller browser-E2E, containerbygge, verifieringsanrop mot live-AI/S3/Langfuse eller ny import/omindexering kördes. Den uppdaterade lokala utvecklingsservern lämnas igång; privat konfiguration och originalblobbar ändrades inte.

## D-130 — Försiktig API-flytt

24 oktober 2026. [Filkarta och avgränsning](backend.md#api-mappar-d-130), [beslut](decisions.md#försiktig-api-flytt-med-oberoende-review), [regressionsfall](../bim-main/backend/tests/test_api_routing.py).

- Före flytten: full backend enligt utvecklingsguiden, **282 godkända, 1 överhoppat, 8 varningar**, 65,37 s. Efter extraktion: samma **282/1/8**, 60,86 s. Med de två nya regressionsfallen: **284 godkända, 1 överhoppat, 8 varningar**, 61,39 s. Nytt riktat prov passerade också 2/2. Det överhoppade testet kräver installerade swe/eng-data för native Tesseract; varningarna gäller befintliga SWIG/PyMuPDF-importer och `fitz`-deprecation.
- Körning från `bim-main/backend`: `PYTHON_DOTENV_DISABLED=1 WORKSPACE_TEST_DATABASE_URL='' WORKSPACE_AI_MODE=sources WORKSPACE_S3_BUCKET='' WORKSPACE_TRACE_LANGFUSE=0 .venv/bin/python -m pytest -q tests`. Isolerade SQLite-fixturer och syntetiska underlag; privata `.env` lästes inte. Råloggar: `/private/tmp/bim-backend-before.log`, `/private/tmp/bim-backend-after.log`, `/private/tmp/bim-backend-final.log` och `/private/tmp/bim-backend-routing.log`.
- Sparad före-/efterjämförelse: samtliga **69 HTTP-registreringar i samma ordning** med samma verb/namn/status/schemaflagga och **exakt identiskt OpenAPI**. Alias ingår. FastAPI:s inkluderade routers följdes rekursivt. Snapshotar finns i `/private/tmp/bim-backend-api-move/contract.before.json` och `contract.after.json`.
- Alla **62 flyttade funktioners AST** är identiska efter normalisering av enbart relativ importnivå. Chattens nästlade generator, lokala importer, lås och transaktionsblock är bevarade. Den kvarvarande appkoden har samma beteende; env-/frontendbaser ligger kvar i `main`.
- En oberoende reviewer-subagent jämförde själv kroppar/kontrakt, kontrollerade globala namn, samma dependency-identitet i 65 `/api/v1`-registreringar, appseparerad cache/overrides, oförändrade worker-/subprocess-/databasmoduler och att Docker kopierar hela nya paketet. Inget konkret regressionsfel hittat. De nya testfallen verifierar separata appdatabaser och att befintlig `main.get_database`-override når flyttade endpoints.
- Lokala dokumentlänkar/ankare, unika besluts-ID och `git diff --check` kontrollerade. Flytten tillför inga paket, schema-/dataändringar eller nya API-funktioner.

Inte kört: separat PostgreSQL-svit, frontend-/browserprov, containerbygge/drift eller live-AI/S3/Langfuse. Ordinarie server har inte startats om; en redan körande process behöver omstart för att läsa den nya filstrukturen. Native OCR är fortsatt overifierad i denna körmiljö. Samma testutfall och oförändrade kroppar är avgränsat regressionsbevis, inte en garanti för alla driftmiljöer.

## D-124 — Projektinnehållspanelens namn

Frontendens `npm run typecheck`, `npm test` (15 filer, 77 tester) och `npm run build` passerade 24 oktober 2026. Bygget rapporterade varningar om ignorerade `use client`-direktiv i beroenden samt stora chunks. Playwrights testlista hittade 27 fall i de fyra berörda E2E-filerna. E2E-fallen kördes inte: de kräver separat testinstallation och skapar byggnader; aktiva lokala portar kunde inte bekräftas som isolerad testmiljö. Fyra berörda E2E-selektorer har uppdaterats till regionnamnet `Project content`. [Beslut](decisions.md#projektinnehållspanelens-namn), [spårning](traceability.md#projektinnehållspanelens-namn-d-124).

## D-122 — Små laddningspass och prioritet vid påslag

23–24 oktober 2026. [Funktion/gränser](model-switching.md#aktuellt-beteende-d-122), [beslut](decisions.md#små-laddningspass-och-prioritet-vid-påslag), [reproducerbart prov](../bim-data/scripts/benchmark_model_switching.mjs), [slutrapport](../bim-data/reports/model-switching.json).

- Slutkod: `npm run typecheck`, **15 filer/77 enhetstester** och `npm run build` godkända. Bygglogg `/private/tmp/bim-priority-final-build.log`; befintliga `use client`-/chunkstorleksvarningar kvarstår. Enhetstesterna omfattar native prioriterad väntan, timerfallback med omedelbar väckning vid påslag, avbrott och exakt geometri/32-bitarsindex efter uppdelad omvandling.
- Isolerad Vite 5186, headless Chrome, ingen backend i harnessproven. Slutomgång `model-priority.spec.ts viewer-loading.spec.ts viewer-usability.spec.ts walk-mode.spec.ts` gav först **9 godkända, 9 timeout-/launchfel, 2 överhoppade**, med rapporterad totaltid 5,1 timmar och enskilda tidsluckor på 13 minuter–1,4 timmar. Exakt orsak till körmiljöavbrottet är inte fastställd. Oförändrad appkod fick därefter separat omprov av `walk-mode.spec.ts`: **9 godkända, 2 överhoppade på 1,4 minuter**. Sammanlagt är samtliga 18 avsedda syntetiska fall godkända över dessa körningar; inte en enda gemensam felfri 20-fallskörning. Logg `/private/tmp/bim-priority-walk-rerun.log`, artefakter `/private/tmp/bim-priority-all-final` och `/private/tmp/bim-priority-walk-rerun`.
- Browserfallen verifierar bakgrundsfortsättning och prioritetshöjning under samma dataström utan ny fetch, tre cachevarv, aktiv modellista/bildkontext, dold geometri och scenbounds, högst en cachepost, faktisk 30-sekunders expiry med ny fetch efteråt, avbrott, generation, scenstädning och grafikåterstart. Navigation/filter/plan/gång kontrolleras inklusive kvarvarande gångläge efter dolt/visat viewport. De två överhoppade fallen kräver opt-in för verkliga gångytor, som inte kördes här.
- Tidiga riktade prov passerade också: 2/2 laddnings-/prioritetsfall och 15/15 syntetiska navigation-/gångfall. En första äldre laddningsassertion förväntade destroy i stället för ny cache och uppdaterades med generationsbyte/cachesynlighet. Expiry-testets första URL-glob matchade inte fixturen; korrigerad regex passerade. Dessa fel var inte godkända körningar och har inte dolts i slutstatusen.

### Verkliga modeller på slutbygget

Isolerad skrivskyddad API på 8023 med PostgreSQL-transaktioner i read-only, inga startupmigreringar/workers eller AI-/traceexport; ordinarie appserver startades inte om. Separat Chrome 155 med standardgrafikbackend, 1512 × 982 px och orörda dist-hashar under mätningen. Externa och skrivande HTTP-anrop blockerades. [Slutrapport](../bim-data/reports/model-switching.json): **godkänd**, inga pageerrors eller skrivförsök. Båda [DigitalHub-](../bim-data/reports/model-switching-digital_hub.png) och [Sixty5-bilderna](../bim-data/reports/model-switching-sixty5.png) granskades visuellt; rätt byggnad och aktiva discipliner syns.

Förutbestämda provgränser: cacheväxling högst 2 000 ms, största gap i 50 ms-timer högst 300 ms och högst 64 MiB tillväxt i heap+backing från första till tredje cacheåtergången. Mättider inkluderar checkboxhandling och väntan på publicerad modellstatus. Bakgrund/påslag-fasen inkluderar avsiktlig väntan 250 + 800 ms. Manifest-/OS-/databascache är inte kallkontrollerad. Inget direkt prestandaförhållande mot D-102:s andra urval/metod påstås.

| Urval | Första VS-fas med bakgrund/påslag | Cachepåslag, tre varv | VS-artefakthämtningar | Heap+backing-tillväxt mellan återgångar |
| --- | ---: | ---: | ---: | ---: |
| DigitalHub A+VS, 2 047 objekt | 3,779 s | 94 / 74 / 78 ms | 1 | 222 987 byte |
| Sixty5 A+VS, 39 463 objekt | 20,473 s | 169 / 151 / 180 ms | 1 | 107 112 byte |

Största timergap i hela slutprovet: **156,6 ms**. Native background- och user-visible-pass observerades, och återvalet fortsatte samma hämtning. Sixty5:s tre discipliner nådde **51 497 objekt**; ventilationstillägget tog 42,961 s med största gap 138,3 ms. Efter bortval översteg ventilationens räknade CPU-geometri cachebudgeten: återval skapade en ny artefakthämtning, som avbröts; tidigare tvådisciplinvy återställdes. Heap+backing efter GC minskade från cirka **875,46 MB** med tre discipliner till **472,11 MB** efter bortval. Detta provar evictionsgränsen med verklig stor geometri.

Ett tidigare prov före sista livscykelförenklingen gav Sixty5-cachepåslag 161–187 ms och första VS-fas 24,015 s; rårapport `/private/tmp/bim-model-switching-real-second.json`. Den första benchmarkstarten nådde inte modellkryssrutan eftersom biblioteket var stängt; testscriptet öppnar nu biblioteket. Slutrapporten ovan gäller senaste frysta bygget.

Mätgränser: 50 ms-heartbeat är inte FPS eller verklig input-to-paint. Memory är GC-kontrollerad JS-heap/backing och samplad renderer-RSS efter faser, inte GPU-minne eller fångad topp. Cachen behåller avsiktligt minne mellan av/på; tre stabila varv är ett avgränsat prov, ingen generell läckagegaranti. Läsprofilens chatt-GET kan ge 500 när D-105:s återhämtning försöker skriva; det syns i bilderna och ger inget livechattgodkännande. Modellurvalens fullständiga objektantal är kontrollerade.

Slutkontroll: 1 207 lokala dokumentlänkar/ankare utan fel, D-122 unikt, `node --check` för benchmarkscriptet och `git diff --check` godkända. Den egna Vite-servern och skrivskyddade API-processen stoppades efter proven; ordinarie appserver, privat konfiguration och driftdata lämnades orörda. Frontendens produktionsbygge är uppdaterat; öppna browsersidor behöver laddas om.

Inte kört: full backend-/browsersvit, XKT-import/prestanda, verklig Safari/Firefox/mobil, live-AI, faktiska användarprojekt med annan geometri, ändrad backendkonvertering eller containerdrift. Syntetisk fallbackkontroll ersätter inte browsermatris. Enskild JSON.parse och SDK-/GPU-anrop är fortsatt synkrona.

## D-121 — Mjukare VS-växling

23 oktober 2026. [Utredning](model-switching.md), [beslut](decisions.md#förundersökning-av-mjukare-vs-växling). Appkod, privat konfiguration och driftdata ändrades inte.

- Kod-/SDK-granskning bekräftar dold staging, cirka 12 ms yield, synkron finalize och destroy av bortvalda modeller. Exakt modell i användarens bild har inte identifierats.
- Första isolerade Vite-starten blockerades av sandboxens `listen EPERM`; godkänd körning utanför sandboxen startade port 5186. Ordinarie server behövde inte startas om.
- `WORKSPACE_E2E_URL=http://127.0.0.1:5186 npx playwright test tests/e2e/viewer-loading.spec.ts --output /private/tmp/bim-vs-loading-check`: **1 godkänt**, 15,2 s. Syntetisk harness, ingen backend. Befintlig NO_COLOR/FORCE_COLOR-varning.
- `node /private/tmp/bim-vs-investigation.mjs`: A → A+VS → A → A+VS gav A:1/VS:2 artefakthämtningar. Därefter tre direkta SDK-dölj/visa-cykler av 2 048 VS-objekt: samma modell-/objektinstanser, inga extra hämtningar, inga pageerrors. Synkront arbete inklusive render: 7,8/6,2/5,8 ms. Rårapport `/private/tmp/bim-vs-investigation.json`; tillfälligt provscript och rapport är lokala körartefakter. Externa anrop samt API/auth blockerades. Ingen appcache implementerades; React-state, filter och verklig inputlatens provades inte av flaggprovet.

- Slutkontroll: 639 lokala länkar/ankare i de sex berörda dokumenten utan fel, D-121 unikt och `git diff --check` godkänt. Den egna Vite-servern stoppades efter proven; ordinarie appserver lämnades orörd.

Inte kört: ny verklig VS-mätning, cacheeviction/minnesbudget, worker, schemaläggningsjämförelse, dold modells AABB-/filter-/bildkontextregression, full backend/frontendsvit, typkontroll eller produktionsbygge. Inga produktionskodändringar kräver nytt bygge i denna förundersökning.

## D-119 — Repogranskning och en appversion

23 oktober 2026. Tre GPT‑6.0 (`gpt-6-sol`)-subagenter granskade backend/säkerhet, frontend/rensning och runtime/dokumentation. Huvudagenten kontrollerade startkedja, importer, rensningsgräns och körresultat. [Repokarta och raderingsjournal](repo-audit.md), [backendfynd](backend-audit.md), [frontendjournal](frontend-audit.md), [beslut](decisions.md#en-aktiv-app-och-bevarad-historik).

- Före ändring lästes `git status` och diff. Befintliga ändringar kring env, Langfuse och D-118 sparades som baslinje; `.env.workspace.example` var redan borttagen och ingår inte i D-119:s 19 raderade appfiler. Ingen privat konfiguration skrevs om. Borttagna källfiler var oförändrade jämfört med basrevision `6774ec8`.
- Full backend med isolerad SQLite, `PYTHON_DOTENV_DISABLED=1`, `WORKSPACE_TEST_DATABASE_URL` borttagen och AI/S3/traceexport av: **282 passerade, 1 överhoppat, 8 befintliga SWIG/fitz-varningar**, 63,38 s. Kommandot var `.venv/bin/python -m pytest -q tests`; full logg `/private/tmp/bim-audit-backend.log`. Befintliga prov omfattar legacyimport, versions-/byggnadsscope, workeråterhämtning, historiska källor samt backup/restore.
- Det överhoppade native OCR-provet saknade explicit språkdataväg när dotenv var avstängt. Med `TESSDATA_PREFIX` satt till den befintliga lokala språkdatakatalogen passerade `tests/test_pdf_ocr.py::test_real_local_ocr_indexes_raster_pdf`: **1 passerat**, 2,02 s. Logg `/private/tmp/bim-audit-ocr.log`. Detta är ett riktat omprov, inte en ny gemensam 283-testkörning.
- Frontend efter rensning: typkontroll, **14 testfiler/74 tester** och produktionsbygge godkända. Loggar `/private/tmp/bim-audit-front-{typecheck,test,build}.log`. Den parallella D-120-flytten upptäcktes under verifieringen och bevarades; senaste strukturen fick ny godkänd typkontroll, samma 74 tester och bygge i `/private/tmp/bim-audit-final-{typecheck,test,build}.log`. Befintliga `use client`- och stora-chunk-varningar kvarstår.
- Browser använder egen SQLite/blobrot under `/private/tmp/bim-audit-e2e.*`, sources-läge och loopback 8031. Privat `.env`, vanlig dataprofil och externa AI-/traceanrop används inte. Första försöket stoppades av sandboxen vid Chrome-start: sex launch-fel, inga utförda testflöden. Körningen utanför sandboxen gav **4 passerade och 2 misslyckade**. Trace visade två befintliga testhjälparfel: stängd källgrupp efter reload och ett krympande `:not([open])`-urval med dynamiska listindex. Hjälparna i `evidence-live.spec.ts` och `issue-chat-live.spec.ts` korrigerades utan appändring. Slutomprov redovisas nedan.
- Isolerade TestClient-prov bekräftade återspelning av cookie efter logout, sidoändrande POST trots främmande Origin och HTML/SVG-bilagors MIME/disposition. Browserns SameSite-beteende eller faktisk skriptkörning testades inte; riskernas förutsättningar finns i backendrapporten.
- Slutligt browseromprov efter hjälparrättning och nytt bygge av D-120-strukturen: **6/6 passerade på 1,5 minuter**. Kommando: `WORKSPACE_E2E_URL=http://127.0.0.1:8031 ./node_modules/.bin/playwright test tests/e2e/viewport.spec.ts tests/e2e/issue-chat-live.spec.ts tests/e2e/evidence-live.spec.ts --output=/private/tmp/bim-audit-playwright-final`. Logg `/private/tmp/bim-audit-e2e-final.log`. Täcker faktisk PDF-/WebGL-visning, exakt ytval, snitt, anteckningar, kalibrerade mått, sparad kamera/PNG, revisionsinpassning, sökning/SSE och bevarade källrevisioner efter ändring/radering/omladdning. Syntetiska underlag, ingen kvalitetskontroll av kundmodeller.
- `docker compose --env-file /dev/null config --quiet`, shellsyntax för båda startskripten och `git diff --check` godkända. Compose hälsokollar nu API-port 8000. Docker-daemon saknas; inget containerbygge eller Compose-/Railway-start har körts.
- Slutkontroll: **1 201 lokala dokumentlänkar/ankare utan fel**. Hashsnapshot av 109 aktiva käll-/testfiler var oförändrad mellan slutbyggets start och avslutade browserprov. Den egna testservern stoppades efter proven; ordinarie app-/databasprocesser lämnades igång.

Bevarande: hashkontroll visar oförändrad privat `.env` och oförändrad backend/workspace-kod. Original-/blob-/datasetfiler kontrollerades med storlek och ändringstid mot inventeringsbaslinjen; inga sådana ändringar upptäcktes. Den redan körande lokala PostgreSQL-processens WAL/checkpoint och en databasfil ändrades under arbetet, så någon byteidentisk drift-DB påstås inte. Våra API-/browserprov använde en separat SQLite-rot. Ingen driftdatamigrering, rensning eller restore mot originalmiljön utfördes.

Inte kört: separat PostgreSQL-testdatabas, full browsersvit, verkliga stora användarmodeller, live-OpenAI/Langfuse/S3, säkerhetsprov i extern TLS/proxy eller en faktisk driftsättning. Säkerhetsfynden är en kodgranskning med avgränsade syntetiska prov, inte ett fullständigt penetrationstest.

## D-120 — Workspace-mappar

23 oktober 2026. [Beslut](decisions.md#workspace-mappar-efter-ansvar), [aktuell filkarta](frontend.md#mappstruktur-d-120), [kravspårning](traceability.md#workspace-mappar-d-120).

- Baslinje före flytt: `npm run typecheck` och `npm test` godkända; 14 filer, 74 tester.
- Efter flytt: `npm run typecheck`, `npm test` och `npm run build` godkända; samma 14 filer/74 tester upptäcks. Vites befintliga `use client`- och chunkstorleksvarningar kvarstår.
- 33 filflyttar kontrollerade mot en innehållssnapshot av frontendens käll- och testfiler. 34 filer har enbart ändrade relativa sökvägssträngar; CSS-filerna är byteidentiska. Samtliga 139 relativa käll-/testreferenser pekar på samma mål efter flytt, inklusive dynamiska importer och PDF-testets lokala worker.
- `WORKSPACE_E2E_URL=http://127.0.0.1:8026 npx playwright test tests/e2e/building-overview.spec.ts`: **7 godkända**. Tillfällig Vite-server, mockade API-svar och visarmodul; inga anslutningar till projektdatabasen. Proven täcker översiktsnavigation, bevarat chattutkast, exakt historisk revision/modellgeneration, uppladdningsdialog och layout vid 1512/960/390/320 px.
- Alla 1 203 lokala Markdown-länkmål i rotens dokument och `docs/` finns efter länkflyttarna; gamla flyttade kodvägar saknas i dessa dokument. `git diff --check` godkänd.

Inte kört i denna strukturändring: full backend-/browsersvit, verklig PDF-/WebGL-rendering, live-AI eller containerdrift. Backend och global CSS har inte flyttats. Tidigare pågående ändringar i arbetskopian bevaras.

## D-118 — BIM-frågor och GraphRAG

23 oktober 2026. Förundersökning och byggplan, ingen appändring. Tre subagenter granskade frågerouting, frontend och grafteknik. [Plan, källor och förslag](../graphdatabase.md), [beslut](decisions.md#förundersökning-av-bim-frågor-och-graphrag).

- Direkt reproduktion: `hur många delar har alla el sektion totlat` och `Hur många objekt finns i elmodellen?` ger clarification/ingen ToolPlan. Enkla objekt-/dörrfrågor känns igen. Kodgranskning visar att calculation-grenen svarar före AI och därför inte analyserar den bifogade bilden.
- Verkligt IFC-original öppnat på nytt: Clinic_Electrical.ifc, SHA-256 `70c436de1f1e8a860acfba61b68da1c9243d18dcbbddb98b88b550a642d95d32`; 2 389 IfcProduct och 2 118 IfcElement. Direkt `by_type`-räkning, oberoende av retrieval. [Klasser/proveniens](../bim-data/reports/dental-mep-recovery.json).
- Från backend: `.venv/bin/python -m pytest -q tests/test_structured_search.py tests/test_chat_tools.py tests/test_visual_chat.py` — 47 godkända, 7 befintliga SWIG-deprecationsvarningar.
- Frontendgranskaren körde visualContext.test.ts och chatContext.test.ts — 10 godkända. Tomma underlagspunkter har inte reproducerats.
- Planen granskades separat av frontend- och grafutredarna; preciseringar om ärenderevisioner, dokument–systemlänkar och parserpublicering infördes. 40 lokala länkar/ankare i nya/tillagda dokumentdelar godkända; D-118 är unikt och `git diff --check` passerade.

Inga nya funktioner, installationer, indexgenerationer, dataändringar, serveromstarter eller externa AI-/traceanrop. Browserprov, full backend/frontendsvit, typkontroll/bygge och GraphRAG-A/B har inte körts i denna dokumentationsleverans. De godkända befintliga testen verifierar nuläget, inte föreslagen språkförståelse eller grafkvalitet.

## D-117 — Samlad env-mall

23 oktober 2026. [Beslut](decisions.md#en-env-mall-och-automatisk-langfuse-prissättning), [drift](development.md#env-filer-d-116), [kravspårning](traceability.md#samlad-env-mall-d-117).

- Workspace-konfigurationen finns nu i enda mallen bim-main/.env.example; .env.workspace.example och dess Git-ignore-undantag borttagna. Inga manuella prisfält i mallen eller Compose. Backendens avancerade prisstöd bevarat.
- Privat .env fick TESSDATA_PREFIX till befintlig absolut .runtime/tessdata med swe/eng.traineddata. Övriga konfigurations- och nyckelvärden jämfördes före/efter och var oförändrade.
- Riktade tester: test_pdf_ocr.py, test_observability.py och test_observability_api.py: **25 passerade, inga överhoppade, 7 befintliga SWIG/PyMuPDF-varningar**, 3,62 s. Detta inkluderar verklig raster-OCR genom indexering och sökning; motortestet som tidigare hoppades över kördes nu. Ingen live-AI eller extern traceexport. Logg: `/private/tmp/bim-env-consolidation-tests.log`.
- docker compose config --quiet godkänd. Mall-/ignore-/nyckelbevarandekontroller, 24 berörda dokumentlänkar/ankare och git diff --check godkända.
- Inte kört: full backend-/frontend-/browsersvit, containerbygge eller ny driftsättning. Ingen runtimekod ändrad. Inställningen används vid nästa backendstart; inga befintliga PDF-index omindexerades.

## D-116 — Env-aktivering

23 oktober 2026. Aktiv .env fick WORKSPACE_TRACE_LANGFUSE=1 och development-miljö. Befintliga Langfuse-nycklar, serveradress och övriga inställningar bevarades och jämfördes programmatiskt utan att värden skrevs ut. git check-ignore bekräftar att .env inte versionshanteras.

- Verklig `.venv/bin/python -m workspace.observability check`: **autentisering godkänd**. Nätverksåtkomst behövde godkänd sandboxeskalering.
- **Liveexport och återläsning bekräftade** för ett nytt syntetiskt trace utan källtext, prompt eller bild. Återläsning använde endast exakt skapat trace-ID och core-fält i observations-API. Inga användarsvar bedömdes eller poängsattes.
- Första återläsningsförsöket via äldre trace-API kunde inte bekräfta leverans. Förslag om bredare observationssökning avvisades av automatisk granskning eftersom andra projekts privata metadata kunde följa med. Det kördes inte. Det godkända, snävare provet ovan läste bara sitt eget nya test-ID.
- Efter isolering av testexport: hela backend **282 passerade, 1 överhoppat, 8 befintliga varningar**, 64,56 s; logg `/private/tmp/bim-langfuse-env-backend.log`. .env var aktiverad under körningen men testfixturen stängde av extern export och lokal tracefil per test.
- Ingen backend lyssnade på lokal port 8000 vid kontrollen. Miljöändringen används vid nästa start; ingen driftprocess startades eller stoppades. Docker-/browserprov och produktionsfråga inte körda för denna ändring.

[Beslut](decisions.md#aktiv-env-och-isolerad-testspårning), [env-guide](development.md#env-filer-d-116), [kravspårning](traceability.md#env-aktivering-d-116).

## D-115 — Langfuse

23 oktober 2026. [Implementation och aktivering](langfuse.md), [beslut](decisions.md#langfuse-integration), [kravspårning](traceability.md#langfuse-d-115).

- SDK 4.18.0 installerat i backendens befintliga venv; pip check godkänd. Vid kodleveransen ändrades ingen privat .env och projektnycklar saknades då; efterföljande aktivering redovisas i D-116 ovan.
- Hela backend: `.venv/bin/python -m pytest -q tests` från backendkatalogen: **282 passerade, 1 överhoppat, 8 varningar**, 65,12 s. OCR-provet kräver swe+eng-språkdata. Logg: `/private/tmp/bim-langfuse-backend.log`.
- Efter skärpt kontroll av SDK-fabriken/filter: test_observability.py och test_observability_api.py: **18 passerade, 7 varningar**, 2,94 s. Logg: `/private/tmp/bim-langfuse-sdk.log`. Riktiga SDK:t med minnesexportör verifierar trace-ID, förälder/barn, modell, usage, tokentid, felstatus, separat provider och att andra bibliotekssteg filtreras bort. Inga externa anrop.
- Appproven verifierar identiskt sparat svar med trasig export, eget trace-ID för cacheåterspelning och ingen ny generation. Enhetsprov täcker okänd usage/kostnad, separata cachetoken, explicita priser, sekretessfilter, fel vid metadata/avslut samt validerade, stabila kvalitetspoäng.
- CLI-hjälp verifierad. Avstängd anslutningskontroll ger förväntad exitkod 1 med neutral feltext. Autentisering/poängflöde provas med stubbar. `docker compose config --quiet` och `git diff --check` godkända. Varningarna gäller befintliga PyMuPDF/Swig/fitz-API:er.
- Första riktade körningen hade ett fel i testets antagande om SDK-metadataformat. Förväntan rättades till SDK:ts fält per metadatanyckel; efterföljande riktad körning och fullsvit godkända. Inledande pakethämtning blockerades av nätverkssandbox; installationen genomfördes därefter med godkänd nätverksåtkomst.
- Inte kört: liveexport, verklig kontoautentisering, leverans av kvalitetspoäng eller verifiering av Langfuses priskatalog, eftersom projektnycklar saknas. Dockerbild/Compose-start, PostgreSQL-prov, frontend-/browserprov och representativt kvalitets-/A/B-prov ingår inte i denna backendändring.

## D-114 — Visuell chatt

23 oktober 2026. Tre implementerande subagenter med hög resonemangsnivå och separat reviewer. [Levererad funktion, konfiguration och gränser](visual-chat.md).

- Full isolerad backend: **274 passerade, 1 överhoppat, 8 befintliga beroendevarningar**, 99,67 s. `WORKSPACE_TEST_DATABASE_URL` borttagen ur testprocessen; fixturer använder egen SQLite. Full logg `/private/tmp/bim-d114-backend-final.log`.
- Nya bildprov verifierar avkodad PNG i providerinput även utan textträff, flera historiska modellgenerationer, scope/byggnadsvalidering, felaktig bild/NaN, PDF-sidområde, idempotens, retry och hashkontrollerad backup/restore. Provider är testdubbel.
- Spårnings-/verktygsprov täcker providerfel vid start/ström, generationens slut före validering, exporterfel, verkligt rapporterad usage och konfigurerad kostnad samt worker-föräldrakorrelation. Offlineverktygsutvärdering **6/6**: `/private/tmp/bim-visual-chat-eval-tools.json`.
- Första fullkörningen avbröts av ett integrationsindrag; rättat. Nästa körning gav 269 passerade/1 överhoppat/1 fel i gammal requesthash-fixtur. Fixturen återskapar nu det faktiska äldre schemat utan senare bildfält; reviewer granskade rättningen. Slutkörningen ovan är grön.

Frontend: typkontroll, **74 enhetstester** och produktionsbygge godkända. Browser: 19 godkända i första 20-fallskörningen; en gammal rubrikförväntan rättad. Slutligt riktat omprov **3/3 godkänt**, inklusive rättat fall och nytt lokalt/blandat objekturval. Tillsammans 21 unika fall godkända; ingen gemensam 21/21-körning påstås. Alla API-anrop interceptades på egen Vite-server, utan produktionsskrivningar. Modell-/PDF-capture, scope, historik, retry och dold översikt ingår. Desktop/390 px-bilder visuellt granskade: `/private/tmp/bim-visual-chat-desktop.png`, `/private/tmp/bim-visual-chat-mobile.png`, `/private/tmp/bim-visual-chat-history.png`. Befintliga byggevarningar om beroendedirektiv och chunkstorlek kvarstår.

Separat reviewer hittade och följde rättning av generationsspan, missvisande fryst bildindikator och objektfilter vid lokala/blandade frågor. Slutlig avgränsad review godkänd, fem riktade scopeprov gröna. Ett extra omprov godkände bildhistorik och äldre objektkällöppning, **2/2**, varav ett ytterligare unikt objekt-evidensfall; logg `/private/tmp/bim-source-compat-browser.log`. Tidigare parallell Playwright-kollision i artefaktutdata hanterades genom egna utdatamappar. Egen testserver stoppad. Dokumentationsguide: 22 lokala länkar/ankare och `git diff --check` godkända. LiveAI, verklig Langfuse-export, full PostgreSQL-/containersvit och representativ visuell A/B-utvärdering har inte körts. Ingen förbättrad AI-korrekthet eller kostnadsbesparing påstås från stubbarna.

## D-112 — Källor och testplan

23 oktober 2026. Tre subagenter har granskat [sammanhörande källor](correlated-test-sources.md), [Mercells möjliga värde](mercell-value.md) och [ett avgränsat testupplägg](cross-document-test-plan.md). Detta är research och planering, inte ett godkänt sambandsprov i appen.

- Dental: sju PDF-original extraherade med HTTP Range 206 ur utgivarens låsta ClinicOM-arkiv. Separat omkontroll godkänner filsignatur, storlek, SHA-256 och CRC32 för samtliga sju: **1 529 987 byte, 42 PDF-sidor**. Två befintliga IFC-original matchar hashvärdena i identitetskontrollen. [Hämtning](../bim-data/research/correlated-sources/dental-clinic/download-evidence.json), [IFC-identitet](../bim-data/research/correlated-sources/dental-clinic/ifc-identity-check.json).
- PDF: 42 sidor renderade med befintlig PyMuPDF eftersom Poppler saknades; tre sidor visuellt granskade. Huvudagenten har även granskat detaljritningens 1E15-beteckning och provrapportens första sida. Rumsbelägg stöder samma byggnad; gemensam revision, geometrisk inpassning och direkt AHU-1-objektidentitet är inte bevisade. [Visuellt granskat urval](../bim-data/research/correlated-sources/dental-clinic/visual-qa.json).
- Extraktion: gles text på planbladen och skannade installations-/rapportsidor kräver fortsatt kontroll. Ingen ny OCR körd. Befintlig OCR för helt textsaknade sidor garanterar inte rumskoder på blandade sidor. [Sid-/textinventarium](../bim-data/research/correlated-sources/dental-clinic/pdf-inventory.json).
- Externa källor: Mercells produktsidor/support och Østmarkveiens fillista granskade. Haukeland är ett sökindexerat exempel med lägre kontrollnivå; bilagor ej hämtade. Nordic BIM4LCA:s utgivarsida/förteckning kontrollerad, paket ej hämtade. S1:s tre provade Trimble-länkar gav HTTP 404 vid HEAD; GET och eventuell alternativ åtkomst är inte kontrollerade.
- Dokument: 698 lokala länkmål och 286 rubrikankare kontrollerade i 11 dokument, utan fel. Källpåståenden och aktuell kod hålls åtskilda från planer; D-112 har en beslutsdefinition. Whitespacekontroll godkänd och rådatans ignore-regel provad. D-053:s manifest och appdata är oförändrade.

Hela ClinicOM-arkivet har inte hämtats eller SHA-verifierats; CRC-kontrollen gäller utvalda poster. Ingen Mercell-registrering, kontakt, betalning, API-körning, ny appimport, chatt-/AI-utvärdering, OCR-körning eller appregression utförd. Backend-/frontendtester och bygge har inte körts för denna dokumentationsleverans. Pilotgränserna i testplanen är föreslagna och har inga körresultat.

## D-111 — Visuell chatt och utvecklarspårning

23 oktober 2026. Dokumentations-/planeringsleverans efter tre read-only-delgranskningar: frontendkontext/UX, backendens IFC-/bild-/geometrivägar och `Desktop/bygg`/Dalux-referenser. [Fynd, belägg, rekommendation och kommande acceptans](visual-chat-plan.md). Ingen appkod ändrad av denna leverans; befintliga ändringar i arbetskopian bevaras.

Riktade befintliga backendprov enligt utvecklingsguiden: `test_structured_search.py`, `test_issue_chat.py`, `test_intelligence.py` — **63 passerade, 8 varningar, 5,52 s**. `WORKSPACE_TEST_DATABASE_URL` togs bort ur testprocessens miljö så fixturerna använde isolerad SQLite; AI-klienter är lokala testdubblar. Varningarna gäller befintliga beroende-/API-deprecations. Full logg `/private/tmp/bim-chat-investigation-tests.log`.

Dokumentationskontroll godkänd: 29 nya lokala länkar/ankare, sex externa lokala referensfiler, unikt D-111-ID och whitespace inklusive `git diff --check`. Snapshotjämförelse visar endast tillägg i de fem befintliga dokumentationsfilerna; tidigare innehåll bevarat. Dessa prov godkänner inte den föreslagna bildchatten. Inga nya frontend-/browserprov, full backend-/PostgreSQL-svit, liveAI, telemetryexport, verklig modellbenchmark eller A/B-utvärdering har körts i denna leverans.

## D-110 — Våningsfilter

23 oktober 2026. Typkontroll, **69/69 frontendtester**, produktionsbygge och **7/7 befintliga isolerade browserprov** i `building-overview.spec.ts` godkända. Browserproven verifierar filtrering, exakta revisionsöppningar, uppladdningsförval och 1512/960/390/320 px. Befintliga `use client`-/chunkvarningar kvarstår.

Separat engångsprov med tom våningslista godkänner båda dropdownvalen, borttagna stödtexter, tangentbordsval, synlig fokus, 44 px minsta höjd och mobil utan sidscroll. Skärmbilder visuellt granskade: `/private/tmp/bim-overview-d110-filter.png` och `/private/tmp/bim-overview-d110-empty-mobile.png`. Inga backendanrop skrivs; API/visare ersätts av syntetiska fixtures.

Första browserförsöket stoppades av sandboxens Chrome-start, nästa av stängd devserver på 5173. Slutprovet kördes utanför sandboxen mot egen loopbackserver på 5186. Engångsskriptets tangentbords-/fokussekvens korrigerades före godkänt slutprov. Diffens whitespacekontroll godkänd. Backendfullsvit och verklig WebGL/PDF-regression inte körda; ändringen gäller endast register-UI, inga backend-/datakontrakt.

## D-108 — Fragments-prototyp

23 oktober 2026. [Metod, resultat, versionsval och gränser](fragments-experiment.md). Fem verkliga IFC-filer konverterade till ett separat låst paket; inga ändringar i produktionspaket, appdatabas eller original. Tre Sol-agenter arbetade med import, oberoende verifiering och käll-/API-granskning.

- Browser: 108/108 steg, 12 avbrott, sex varv per byggnad inom deklarerade tid-/heartbeat-/endpoint-RSS-gränser. Samtliga rotationer genomförda; Sixty5 cirka 39–41 FPS. Källa/lås oförändrade, inga pageerrors. [Rårapport](../bim-data/reports/fragments-browser.json).
- Minne: 2,34 GiB topp renderer-RSS. Första trevarvsprovet underkände retention, slutprovets sex varv klarade vald 128 MiB-gräns men visade fortsatt tillväxt/variation. Ingen belagd minnesplatå eller minnesvinst.
- Geometrilikhet **underkänd**: 39/40 bounds inom 1 cm; sanitär 24,3 mm avvikelse och åtta GUID-skillnader i Sixty5 arkitektur. Fem väggskillnader lokaliserade till IFC-motorernas boolean-hantering; fysisk korrekthet inte fastställd. Fem original och fem artefakter omhashade. [Verifiering](../bim-data/reports/fragments-geometry-verification.json).
- Alternativ IfcOpenShell-mesh→Fragments: 6/6 verkliga objekt; 3 484 trianglar och samtliga hörn återlästa med max 0,000741 mm avvikelse. Browserprov godkänner GUID/bounds/triangelantal, ytträff och tömning. Detta är sexobjektsbevis, inte full adapter.
- Vektorsnitt: hela DigitalHub-arkitekturen, 11 012 linjesegment på 48,9 ms; planet och ändliga koordinater kontrollerade. Exporterad SVG renderad och visuellt granskad, liksom båda modellbilderna och bryggbilden.

Scriptens syntax, konverterarens överskrivningsskydd och verifierarens riktade negativa kontroller provade. Produktionsfrontend-/backendfullsvit inte körd i detta experiment: produktkod ändras inte. Ingen mobil, WAN, tusenmodellsdemo, full arkitekturmigration, långvarigt FPS-/minnesprov eller komplett ritningsmiljö verifierad.

## D-102 — Stora modeller och avbrytbar laddning

23 oktober 2026. [Implementation, komprimeringsutredning, målmaskin och mätgränser](large-models.md). Typkontroll, produktionsbygge och **69 frontend-enhetsprov** godkända; befintliga beroendevarningar om `use client` och stora chunks kvarstår. **19/19 generations-/projektions-/cacheprov** passerar på slutlig backendkod. Tidigare riktat workspace-/generationspaket gav 35 godkända före sista projektionen/cachen; senare 19-provssvit täcker de ändrade vägarna. Fem skrivskyddade PostgreSQL-projektionsfixturer och faktiska Sixty5-projektions-/cacheanrop godkända.

**16 syntetiska browserprov godkända**, två verkliga opt-in-gångprov överhoppade. Livscykelprovet kör tre avbrott/byten, återladdar samma generation, kontrollerar scenregister och att destroy sker exakt en gång. Buffrade 4 096 mesh avbryts efter minst 64 skapade men före hela strömmen. Simulerad DOM-webglcontextlost med efterföljande återstart är grön; det bevisar inte återhämtning från varje fysisk GPU-/drivrutinskrasch. Det första provet hittade SDK:s automatiska destroy följt av appens dubbla destroy; implementationen rättades. En testtimer behövde invänta React-knappen och ett modelplanprov hade samtidigt ändrad yttext; riktade omprov är gröna. Artefakter: `/private/tmp/bim-builder-e2e-final` och `/private/tmp/bim-builder-e2e-recheck`.

Den första avsedda före-mätningen blev **ogiltig** när dist byttes före lazy-chunkens hämtning. Timeouten räknas inte som tidigare produktprestanda. Ett mellanprov hittade två separata serverväntor på Sixty5: visningsmanifest cirka 36,7 s och artefaktens metadatakontroll cirka 37,4 s. Slutimplementationen delar den begränsade generationscachen mellan vägarna. Historiska D-076-observationer och nya renderer-RSS-mått är olika mätmetoder; ingen exakt minskningsfaktor mellan dem hävdas.

Verkligt slutprov: **32/32 steg, 6/6 orbit-/zoomprov och sex avbrott/återhämtningar godkända**, tre varv vardera i DigitalHub och Sixty5 på M4/16 GiB. Sixty5 tre discipliner: 51 497 objekt/2,15 GB mesh-JSON; 71–73 s tilläggsladdning, högsta samplade renderer-RSS 2,21 GiB, heap+backing efter återgång ökade 0,97 MB från första till tredje varvet. Största heartbeatgap 276,3 ms. [Detaljer, stödprofil och mätgränser](large-models.md#mätning-och-stödd-omfattning), [rårapport](../bim-data/reports/viewer-stability.json). Projektdata, original, generationer och ärenden ändras inte av benchmarken. Testserverns PostgreSQL-sessioner är read-only, utan ordinarie lifespan/worker. Chattens D-105-återhämtning skriver normalt även vid GET och gav därför 500 i denna isolerade profil; detta är inget chattgodkännande. Inga AI-anrop görs. [Återkörbar read-only-start](development.md#stora-modellprov-d-102).

Ordinarie lokalapp på port 8000 omstartad efter kontroll av inaktiva jobb/chattsvar: hälsa, databas, worker och sju generationsbundna visningsmanifest godkända; [aktiveringsbevis](../bim-data/reports/viewer-activation.json). Den incheckningsbara read-only-bootstrappen startad separat: `/status` 200, POST blockerad med 405 och PostgreSQL `transaction_read_only=on`; testservern därefter stoppad.

Backendfullsvit/PostgreSQL-fullsvit, fysisk mobil, alla sju Sixty5-discipliner samtidigt, fjärrnät/S3/container och uthållig FPS har inte provats genom D-102. Lokala docs-länkar och whitespace kontrolleras separat. Parallellt arbete i repot bevaras.

## D-107 — Startplatspanel

23 oktober 2026. Isolerade browserharness med syntetisk modell; inga projektdata eller externa AI-anrop. [Beslut och källor](decisions.md#kompakt-startplatspanel), [beteende](frontend.md#gångläge-d-080).

- Slutlig `npm run typecheck` och `npm run build`: godkända. `npm test`: **68 godkända i 13 filer**. Byggets befintliga `use client`-/chunkstorleksvarningar kvarstår.
- `walk-mode.spec.ts` och `viewer-usability.spec.ts`: **14 godkända, 1 fel, 2 överhoppade** i första startade browserkörningen. Felet var en assertion mot det borttagna framgångsmeddelandet från modellplanen; förväntan uppdaterades till den nu gemensamma valda-ytans namn. Riktat omprov med `--grep 'model plan keyboard'`: **1 godkänt**. Sammanlagt är samtliga **15 körda fall godkända**; hela sviten kördes inte om efter assertionsändringen.
- Nytt panelprov verifierar dold startknapp före ytträff, inaktiv start före golvbekräftelse, vald yta, 390 px bredd och avbryt med återställd kamera utan problemankare. Visuellt granskade screenshots: `/private/tmp/bim-walk-placement-desktop.png`, `bim-walk-placement-selected.png` och `bim-walk-placement-mobile.png`. Övriga gångprov täcker start, återgång, fokus/input, syntetisk trappa, låg 320 px viewport och touch.
- Det första browserförsöket stoppades före testbeteendet: Chrome avslutades med SIGABRT i sandboxen. Ovanstående körning startades utanför sandboxen i isolerad browserprofil. Inga Dalux-original, verkliga DigitalHub/Sixty5-modeller, backendtester eller fullständig E2E-svit körda för denna UI-ändring; de två verkliga modellproven kräver opt-in och hoppades över.

## D-105 — Återställning och chattomstart

23 oktober 2026. Isolerade syntetiska data; inga driftdata, ursprungsfiler eller miljöhemligheter ändrade. Två implementerande subagenter och en oberoende granskare. [Beslut](decisions.md#säker-återställning-och-avbruten-chatt), [drift](development.md#återställning-och-chattomstart-d-105).

- Före restore-fixen: två regressioner (absolut/relativ rot) visade tom byggnadslista vid normal `create_app()`-start. Efter fix: **18/18** maintenance/historik/plan-pages godkända, inklusive bytes och äldre schema-1-restore.
- Separata processer: `workspace.maintenance backup` → `restore` → vanlig `uvicorn workspace.main:app` med samma `PERSIST_DIR` och `DATABASE_URL=''`. Byggnaden återfanns via GET; originalets 56 byte hade identisk SHA-256. Källans miljö-URL under restore påverkade inte målet. Testserver och temporär datarot städade.
- Backend: `.venv/bin/python -m pytest -q tests` → **228 godkända, 1 överhoppat**, 8 varningar. Native OCR-provet hoppades över eftersom Tesseract-språkdata saknas. Sex nya `test_chat_recovery.py` godkända: verkligt `os._exit` efter första sparade token, omstart/direkt cancel+retry, expired/legacy recovery, samma-ID replay, två API-instanser, sen producent, förnyelse och uteblivet kontra tomt filurval. Första testversionens uppslag av FastAPI:s lazy router rättades innan slutkörningen.
- Frontend: **57/57** Vitest, typkontroll och produktionsbygge godkända. Vites befintliga varningar gäller ignorerade `use client`-direktiv och stora chunks. `chatRetry.test.ts` provar exakta äldre revisioner, objekt/ärendeurval, structuredQuery, explicit tomt scope och konservativ legacyhantering.
- Browser: **15/15** i `chat-context.spec.ts` godkända mot fryst produktionsbygge på isolerad port 5185, med egen resultatmapp. Alla API-anrop mockade. Fyra nya fall provar bevarat delsvar/utkast, nytt request-ID, ursprungsrevision trots annat aktuellt urval, äldre okänt scope och dialogbyte under väntande cancel. Befintlig kontext, stopp, källöppning och översiktschatt passerar också.
- Första breda browserkörningen gav 12 godkända/3 fel: gammal checkboxetikett, automatisk omladdning under samtidigt repoarbete samt borttagen Playwright-trace i delad resultatmapp. Etiketten uppdaterades till faktisk tillgänglighetstext; därefter isolerades bygge och resultatmapp. Slutkörningen ovan passerade utan dessa fel.

Gränser: automatisk statusåterhämtning sker efter utgången lease vid nästa relevant kontroll; explicit stopp/retry fungerar direkt. Ny sökning är inte fortsatt generering med identiska index/anteckningar. Äldre tvetydiga scopes kräver ny fråga. PostgreSQL, liveAI, S3, produktionsproxy och faktisk driftåterställning har inte körts i denna ändring. Sandbox nekade först lokal testserver-bindning (`EPERM`); isolerade loopbackprov kördes därefter med godkänd eskalering. `git diff --check`, 732 lokala dokumentlänkar och nya D-105-ankare kontrollerade utan fel.

## D-104 — Självläkande worker

23 oktober 2026. Slutlig riktad körning från `bim-main/backend`: `.venv/bin/python -m pytest -q tests/test_worker_recovery.py tests/test_workspace.py` — **35 godkända**, sju befintliga SWIG-deprecationsvarningar. Tolv nya workerfall täcker:

- Verklig syntetisk PDF-import efter injicerat SQLAlchemy OperationalError i claim, bearbetning, publicering respektive registrering av ett bearbetningsfel. Samma workertråd lever genom avbrottet, `/status` ger 503→200, version/index blir ready och chunks publiceras. Lease tidigareläggs i testet; verklig 120-sekunders väntan mäts inte.
- Tappat svar efter lyckad commit utan dubbelpublicering; capped/reset backoff och avbrytbar stoppväntan; heartbeat efter databasfel; avvisad utgången lease även när tiden går under låsväntan; bevarad cancel.
- DB unavailable, död/stale inbyggd worker, återställd hälsa och start/stopp genom API-lifespan. Extern worker märks uttryckligen `external`.

Full backendkörning före slutlig heartbeat-låsjustering: **202 godkända, 1 överhoppat**. Full omkörning efter justeringen och nya regressioner: **205 godkända, 1 fel, 1 överhoppat**. Felet var `test_report_requires_literal_source_evidence`: parallellt ändrad `intelligence.py` importerade då saknade `workspace.report_coverage`. När den andra ändringens modul fanns kördes exakt det testet om: **1 godkänt**. Det är inget påstående om en sammanhängande grön fullsvit på all parallellt ändrad kod.

Överhoppat: native OCR saknade swe+eng-språkdata i testmiljön. Fullsviten gav även befintlig fitz-deprecationsvarning. PostgreSQL-serveravbrott, Docker, frontend och produktionsimport kördes inte i denna ändring. Inga driftdata eller processer ändrades. Oberoende agentgranskning fann låsväntans lease-risk, som rättades och fick regression. Whitespace, nya dokumentankare och unikt D-104 kontrollerade. Lokala råloggar: `/private/tmp/bim-worker-focused-tests.log`, `/private/tmp/bim-worker-backend-tests.log`.

[Beteende](backend.md#jobb-lease-och-publicering), [statuskontrakt](data-and-api.md#workerhälsa-d-104), [krav](traceability.md#självläkande-worker-d-104). Separat worker kör samma retryloop men dess processhälsa övervakas inte av API:t; tre jobbclaims och 120-sekunders lease gäller fortsatt.

## D-101 — Modellnavigation och våningsurval

23 oktober 2026. Implementationen kontrollerad med tre medverkande agenter, typkontroll, produktionsbygge och frontendens fulla Vitest-svit: **10 filer, 44/44 tester godkända**. Bygget ger befintliga varningar om ignorerade `use client`-direktiv och stora chunks.

Isolerad Vite på `127.0.0.1:5176`, Playwright med mockade modellfiler och befintlig walkHarness, inga skrivningar till projektdata:

- `viewer-usability.spec.ts`: **6/6 godkända**. Disciplinbyte bevarar kamera/våning/snitt; 161 objekt nås via pagination/GUID; fem egenskapsgrupper visas; en modellväljare för anteckningar/geometri; plan utan gång; riktig helskärm med verktyg/utgång; explicit gemensamt urval och borttagen gruppmedlem; tangentbordsval i modellplan med avvisad tom yta och bekräftad gångstart utan problemankare.
- `walk-mode.spec.ts`: **8 godkända, 2 överhoppade**. Snapshotåterställning även vid fel, trappor, input/fokus, snitt och sparad källkamera samt touch/smala vyer. De två opt-in-proven mot verkliga DigitalHub-/Sixty5-modeller kördes inte.
- Efter slutlig visuell justering av orbitplanens etikett kördes plan-/gångstartprovet igen: **1/1 godkänt**. Slutlig typkontroll, 44/44 enhetstester och bygge godkända.

Skärmbild `/private/tmp/bim-viewer-final.png` granskad visuellt. Lokala dokumentlänkar och whitespace kontrollerade. Det äldre backendberoende `model-notes.spec.ts` har uppdaterats för den gemensamma modellväljaren men inte körts om. Backendtester, kundmodellers prestanda och geometrisk PDF→3D-inpassning ingår inte i denna frontendleverans. [Aktuellt beteende](frontend.md#modellnavigation-och-våningsurval-d-101), [krav](traceability.md#modellnavigation-och-våningsurval-d-101).

## D-081 — Chattens underlag och ofullständiga svar

23 oktober 2026. Backend, frontend och dokumentation fördelades på separata agenter. Implementationen visar fryst underlag/täckning och skiljer begränsningar från ofullständigt genereringsslut. Befintliga parallella modell-/översikts-/sökändringar hålls utanför D-081:s funktionsanspråk. Tre avgränsade browserprov är godkända; bredare regressionsfel redovisas nedan.

**Backend, riktade delprov:** [test_issue_chat.py](../bim-main/backend/tests/test_issue_chat.py) och [test_search_evidence.py](../bim-main/backend/tests/test_search_evidence.py) gav **30 godkända, 1 bortvalt, 17,80 s** före sista tomsvarsskyddet. Efter det skyddet gav provider-/cancel-/prompturvalet i dessa chatt- och [workspaceprov](../bim-main/backend/tests/test_workspace.py) **8 godkända, 32 bortvalda, 13,93 s**; separat `test_chat_model_metadata_reaches_openai_without_pdf_pages` gav **1 godkänt, 8,75 s**. Externa AI-klienter är fake. Fallen täcker fryst titel/revision/täckning i citations/done/historik/retry, avkortning inklusive vald problemkälla, normalt stopp, längdgräns, filter, saknat/oväntat stopp, tomt AI-svar och fortsatt cancel-skydd.

**Backend, bredare regression inte godkänd:** hela `test_workspace.py` gav **20 godkända, 3 fel, 7 varningar, 101,53 s**. `test_publication_finishes_before_waiting_cancel_without_terminal_regression` nådde timeout i `publication_locked.wait(5)`; orsaken är inte fastställd av denna körning. `test_chat_all_content_and_explicit_mixed_scopes` väntar äldre modellöversiktstext om konverterad geometri; parallell indexkod ger ny text om indexerade objekt. `test_chat_model_floor_question_foreign_scope_and_exact_revision_replay` väntar en modellöversiktskälla för våningsantal, medan parallell strukturerad frågetolkning ger tom källista. Det bortvalda `test_swedish_building_words_find_non_swedish_ifc_objects` i sökpaketet har också en konstaterad skillnad mellan äldre modellöversikt och nya strukturerade objektkällor. Dessa resultat ger inget godkännande av hela regressionssviten.

**Frontend:** `npm test` gav **32/32 godkända** i sju filer, 1,05 s. Produktionsbygget godkänt, 7,00 s; tidigare varningar om ignorerade use-client-direktiv och modellchunk över 500 kB kvarstår. Slutlig `npm run typecheck` godkänd. Ett senare produktionsbygge passerade på 9,96 s. Ett tillfälligt typfel under samtidiga ändringar i BuildingOverview försvann när den implementationen landade.

**Browser:** de tre nya fallen i [chat-context.spec.ts](../bim-main/frontend/tests/e2e/chat-context.spec.ts) gav **3/3 godkända, 1,7 min**. De provar fryst underlag före första svarstexten, flikbyte och återöppning, stopp med kvarvarande källor samt sparade fel/längdgräns/filter/okänd täckning. Alla API-anrop mockas. De nya chattfallen använder dokumenturval utan att kräva geometriladdning; äldre modellprov är kvar. Tidigare försök med modellfixturen gav 1 godkänt/2 fel vid väntan på 3D-laddning, både på Vite och preview; detta är inget godkännande av modellflödet. Sandboxförsöket kunde inte starta Chrome; browserproven kördes utanför sandboxen. Desktopbild och mobilbild (390 × 844) granskade: fast 3D-besked, underlagsvarningar och rullbar historik synliga. Bilder: `/private/tmp/bim-chat-expectations-desktop.png` och `/private/tmp/bim-chat-expectations-mobile.png`.

**Dokument:** 477 lokala länkmål kontrollerade utan saknade filer; alla nya D-081-ankare finns och `git diff --check` passerade. PostgreSQL, live-AI, komplett browser-/backendpaket, verklig kundkvalitet och produktionsdrift har inte godkänts genom denna ändring. Ingen bild-/geometrianalys av den öppna 3D-vyn införs.

## Miljö och isolering

Lokal Python 3.11, Node, installerad Google Chrome/Playwright och egen PostgreSQL 16-kluster på loopbackport 55432. Backendtests använder särskild `*_test`-databas och tillfälliga lagringsrötter. Browserproven använder separat lokal workspace-databas och skapar syntetiska byggnader/filer. Äldre `ffu.db`, PDF-original, `.env` och externa driftmiljöer har inte ändrats eller migrerats.

Ny API och worker körs på `127.0.0.1:8000`, Vite på `127.0.0.1:5173`, uttryckligt `sources`-läge. Inga privata underlag skickades till OpenAI eller S3. API och frontend har startats och använts tillsammans mot PostgreSQL.

## Körda kontroller

| Kontroll | Resultat och verkligt bevis |
| --- | --- |
| Backendintegration, SQLite och PostgreSQL | 32/32 godkända på SQLite och 32/32 på PostgreSQL efter rättningen av native shutdown. [test_workspace.py](../bim-main/backend/tests/test_workspace.py), [test_model_conversion.py](../bim-main/backend/tests/test_model_conversion.py), [test_intelligence.py](../bim-main/backend/tests/test_intelligence.py), [test_maintenance.py](../bim-main/backend/tests/test_maintenance.py), [test_legacy_import.py](../bim-main/backend/tests/test_legacy_import.py). |
| Frontend typkontroll och produktionsbygge | `npm run typecheck` och `npm run build` passerade. PDF-worker är lokal byggartefakt; modell/PDF-kod lazy-laddas. Modellchunk ger storleksvarning. |
| Vitest | API/SSE/idempotens, triangelytträff och verklig PDF.js-transform testas med `npm test`. 9/9 godkända. |
| Browser A→B→A | [workspace.spec.ts](../bim-main/frontend/tests/e2e/workspace.spec.ts): verklig UI-uppladdning A, PDF-render, rektangel, kalibrering, känt 10 m-mått, problem med PNG, chatt/källa, uppladdning B, reload och synlig källtext från A. Serverns sparade versioner och citations jämförs. PASS. |
| Browser xeokit/PDF | [viewport.spec.ts](../bim-main/frontend/tests/e2e/viewport.spec.ts): faktisk mesh-rendering, objekt-/ytträff, fokus, snitt/dölj, annotations-undo/redo, serverns 2 m/4 m²/8 m samt zoom/rotation. PASS i separata prov; slutlig kombinerad körning nedan. |
| Lokal PostgreSQL-backup/restore | Verklig lokal workspace-snapshot återställd till ny isolerad SQLite-rot: **9 tabeller och 59 checksumverifierade blobbar**, radantal jämförda för varje tabell. Syntetiska browserdata, inte produktionsmigration. |
| Fryst kamerabild | Verklig PNG hämtas från serverbilaga, bytes jämförs med bild fångad vid ytträffen och avkodas. Kameran flyttas före spara; lagrad ursprunglig kamera återger bilden inom testets pixelmarginal. PASS i separat browserprov. |
| Desktop/mobil | Granskat vid desktop och 390 px bredd; ingen horisontell sidscroll eller sidexception i valda flöden. Bibliotek fälls ihop på smal vy. Inte ett fullständigt mobilacceptansprov. |
| Paketgranskning | `npm audit` körd, sju transitiva träffar via SDK:s verktygsberoenden. Ingen okontrollerad force-uppgradering/nedgradering utförd; se [beroenden](dependencies.md#paketgranskning-vid-implementation). |

Kommandon: backend `.venv/bin/python -m pytest -q tests`; PostgreSQL via `WORKSPACE_TEST_DATABASE_URL` till separat databas. Frontend `npm run typecheck`, `npm test`, `npm run build` och `npm run test:e2e`. [Utvecklingsguiden](development.md) innehåller full startkonfiguration.

## Konkreta fel som regressionerna fångade

- En senare färdig V3 får inte ersättas av en sent avslutad V2. Misslyckad import bevarar föregående användbara original och aktuella pekare.
- Förlorad lease, cancel och sen publicering/token får inte återöppna terminal status. SQLite behöver skrivlås eftersom FOR UPDATE ignoreras.
- Samma createRequestId/requestId med samma innehåll får ingen ny problem-/bilageidentitet; annan payload ger konflikt. Gamla entityRevision ger 409.
- Roterad PDF med CropBox och UserUnit 2 tappade skala/offset i PyMuPDF:s matris. Rotation nollställs enbart i minnesdokumentet för rätt metadata; originalbyte jämförs.
- Mätverktygets kontrollrad flyttade PDF:en efter första pointerdown. Kontrollraden reserveras före drag; kända mått verifieras efter rättningen.
- SDK:s typdeklaration angav ett exportnamn som saknades i runtime. SceneModel-importen verifierades med Vitebygge och verklig browserrendering.
- SDK:s ytpunkt hade mätbar avvikelse. Objektet väljs av SDK, sedan förfinas punkten mot verkliga trianglar och snittplan.
- Ritningsförslag måste behålla källversion, sida och fryst kalibrering. Geometriredigering skapar ny preview; dubbel accept publicerar ett resultat.
- Native ONNX shutdown kunde blockera efter färdigt PDF-resultat. Den isolerade processen fsync:ar resultat och avslutas uttryckligen; oanvänd layout/telemetri stängs av. Båda databassviterna kördes om med snävare tidsgräns.
- Backup får inte lyckas på checksumskadat original eller utelämna en refererad blob. Restore validerar mot databasens egna referenser och mål måste vara tomt.

## Inte verifierat / kvarvarande kvalitetsprov

Representativa kund-IFC:er för ARK/HVAC/VS/VA och ledningar, olika CRS/MapConversion, mycket stora filer, tids-/minnesbudget och licensväg för faktisk distribution. Egna genererade IFC-fixturer är riktiga filer men bevisar inte kundmodellernas kvalitet.

Liveanrop till OpenAI och verkligt S3-lager är inte utförda; mock-/adaptertester verifierar kontrakt, källa och cachebeteende. Ritningsmodellen är schematisk, granskningsbar och kalibrerad, inte generell färdig BIM-rekonstruktion. Rapportförslag utan belagd plats förblir Ej placerade. Lexikal sökning har ingen verifierad semantisk kvalitetsparitet; OCR/IFC-objektsretrieval i chatten ingår inte.

Docker-daemon saknades. Dockerfile/Compose är förberedda men containerbygge/start, extern TLS/cookie/SSE-proxy, fjärrbackup och produktionsdrift har inte körts. Lokal restore/import med syntetiska data ersätter inte slutmigration under skrivstopp. Ingen person-RBAC, full offlinefunktion eller fullständig mobilredigering verifieras här.

## Slutkörning

- Backend: **32/32 SQLite** (29,72 s) och **32/32 PostgreSQL 16** (33,45 s), med `WORKSPACE_JOB_TIMEOUT_SECONDS=15`. Processerna avslutades normalt. Sju/åtta native-/fitz-deprecationsvarningar, inga testfel.
- Efter sista fsync-förstärkningen i BlobStore: **6/6 fokuserade lagrings-/import-/modellförslagstester** godkända (10,12 s).
- Frontend: typkontroll och produktionsbygge godkända; **9/9 Vitest** godkända. Bygget rapporterar förväntade ignorerade use-client-direktiv och stor separat modellchunk.
- Markdown: **14 filer**, inga saknade lokala fil-/rubriklänkar i sista kontrollen; besluts-ID:n bevarades och parallella dokumentationsbeslut D-038/D-039 fick ingen kollision.
- Samlad Chrome/Playwright: **7/7 godkända** (1,5 min): utkast/sidbyte, renderfel/återstart, xeokit/förstaperson/fokus, PDF-mått/undo, fryst PNG/kamera, jämförelse/inpassning och A→B→A.
- Produktionsbygget serverat direkt av FastAPI på port 8000: **1/1 utökat revisionsflöde godkänt** (20,1 s i sista körningen), inklusive lokal PDF-worker, verkligt renderad källrevision efter omladdning och felaktig C som lämnar B aktuell.

En tidigare full PG-körning avbröts vid 28 tester eftersom en färdig PDF-process fastnade i ONNX native shutdown. Detta användes för felsökning och räknas inte som godkänd körning. D-048 beskriver den verifierade rättningen; de två 32/32-resultaten ovan kommer från omkörningen.

Sista riktade UI-rättningen visar misslyckad PDF-import som fel i stället för väntetext. A→B→felaktig C bevarar B som aktuell, och A:s chattkälla går fortfarande att öppna. Det utökade browserflödet passerade 1/1 efter ändringen; typkontroll och bygge passerade igen.

## UI-uppdatering efter referensbilden, 22 oktober 2026

D-049 genomfördes med en skalbyggare och en separat visuell granskare. Modell-, PDF- och jämförelseverktyg flyttades till centrerade flytande dockor i nederkant. Kontextkort, kompakt fönsterram, infällbart bibliotek och neutralare chatt granskades i verklig Chrome vid 1512×982, 960×800 och 390×844, även med bibliotek/problemformulär. Samtliga mobilverktyg och våningsval ryms utan horisontell dockscroll. Dubblerad statuscaption togs bort.

Slutlig fryst kod: **typkontroll PASS, 9/9 Vitest, produktionsbygge PASS och 7/7 Playwright** (1,6 min). Browserproven verifierar fortfarande kalibrerade mått, markeringar, exakt ytträff, kamera/PNG, revisionsinpassning, osparat-skydd och A→B→felaktig C→återöppnad källa A. En tidigare körning under pågående UI-redigering fick en sidomladdning i revisionsprovet; separat omkörning och hela slutkörningen passerade. Backendtester kördes inte om: backend, datamodell och API ändrades inte.

Skärmbilder sparades lokalt i `bim-main/.runtime/ui-redesign-model.png` och `ui-redesign-document.png`. Fjorton Markdownfiler kontrollerades utan trasiga lokala länkar; beslutsloggen har 49 unika ID:n.

## DESIGN.md-palett och Tektur, 22 oktober 2026

D-050: varmvit/beige, marinblå text och sparsam röd accent ersätter den gröna temapaletten. Tektur Variable 5.3.0 paketeras lokalt; fontlicensen följer med bygget. Flytande dockor och arbetsflöden från D-049 är kvar.

Verifierat på färdig kod: typkontroll PASS, **9/9 Vitest**, produktionsbygge PASS och **7/7 Playwright** (1,6 min). Visuellt granskade skärmbilder vid 1512×982 och 390×844; rätt typsnitt laddat, ingen horisontell sidscroll och modellens docka ryms helt (683/683 respektive 341/341 px). Lokala dokumentlänkar finns. Oförändrade tidigare byggvarningar om modellchunk/use-client samt tidigare npm-auditfynd. Backend och data ändrades inte.

Skärmbilder: `bim-main/.runtime/design-palette-1512.png` och `design-palette-390.png`.

## D-051 — B-symboler borttagna, 22 oktober 2026

Typkontroll och produktionsbygge godkända efter att symbolerna tagits bort från sidhuvud och chattsvar. Befintliga byggvarningar om chunkstorlek och ignorerade `use client` kvarstår. Full browser-svit kördes inte om för denna begränsade presentationsändring.

## D-052 — Anteckningsöversikt, 22 oktober 2026

Ny kod visar sparade modellproblem som rullbara bubblor med numrerade pins och röda SVG-ledlinjer. Filter gäller plan från objektmetadata, modellens disciplin och problemstatus. [model-notes.spec.ts](../bim-main/frontend/tests/e2e/model-notes.spec.ts) är det fokuserade browserprovet för T04/T06/T07.

Verifierat: **typkontroll PASS, 9/9 Vitest och produktionsbygge PASS**. Det förstärkta anteckningsprovet passerade **1/1 (20,8 s)**: synliga pins/linjer, kameraföljning, syntetiskt tvåplansurval, disciplin/status/reset, tomt läge, dölj/visa objekt, tangentbordsklick till informationskort och mobilvy utan horisontell sidscroll. Desktop 1512×982 och mobil 390×844 granskades visuellt. Testets andra våning är injicerad metadata på demoobjekt; provet ersätter inte kundmodell med flera discipliner.

Samtliga fyra befintliga viewportflöden passerade i riktade körningar: modellnavigation/fokus, fryst kamera/PNG, revisionsinpassning och PDF-annotationer/mått. PDF-provet kördes sist mot produktionsbygget direkt via FastAPI på port 8001 och passerade **1/1 (23,3 s)**. Tidiga parallella körningar fick krockande Playwright-loggfiler; en senare PDF-körning avbröts av utvecklingsserverns omladdning under kodändring. Separata outputmappar och färdigt bygge gav godkända omkörningar.

All testdata skapades i separat SQLite-/blobrot under `/private/tmp/bim-model-notes-verification`, med API på 8001 och Vite på 5174. Tidigare byggvarningar om stor modellchunk och ignorerade `use client` kvarstår. Backend/API är oförändrade; backendtester och hela browser-sviten utöver dessa fem flöden kördes inte om. Skärmbilder: `/private/tmp/bim-model-notes-desktop.png` och `/private/tmp/bim-model-notes-mobile.png`.

## D-054 — Kompakta kommentarer, 22 oktober 2026

Mindre bubblor och diskretare SVG-ledlinjer bakom transparent modellcanvas, samt smalare rundat **Kommentar**-kort med status i hörnet, bildminiatyr och samlad **Underlag**-del i kort/formulär. Dokumentrevision/sida, bilagelänkar och sparvägar är oförändrade.

Verifierat på färdig kod: **typkontroll PASS, 9/9 Vitest, produktionsbygge PASS**. Det utökade [anteckningsprovet](../bim-main/frontend/tests/e2e/model-notes.spec.ts) passerade **1/1 (24,0 s)** mot produktionsbygget via FastAPI på port 8001: SVG under canvas, tunna linjer, mindre bubblor, kort 240 px/220 px på mobil, rundning/skugga, status i hörnet och en Underlag-sektion med både källa och PNG. Källklick öppnade exakt dokumentrevision/sida och sparade problem var oförändrade. Filter, tangentbord, dölj/visa och kameraföljning passerade fortsatt.

Platsbild-/kameraprovet passerade **1/1 (20,2 s)** efter att modellens initiala laddningsväntan ökats från 15 till 45 s, samma som anteckningsprovet. Första körningen nådde 15-sekundersgränsen trots att modellen syntes i felbilden. Ingen produktkod ändrades för detta testfel.

Visuell kontroll: 1512×982 och 390×844; linjer skyms av täckande modellgeometri, kompakt kort och ingen horisontell sidscroll. Bilder finns i `/private/tmp/bim-compact-overview.png`, `/private/tmp/bim-compact-inspector.png` och `/private/tmp/bim-compact-mobile.png`. Separat SQLite/blobrot: `/private/tmp/bim-compact-notes-verification`; inga vanliga projektdata användes. Sex ändrade docs har kontrollerade lokala länkar; D-001–D-054 är unika. Befintliga byggvarningar om modellchunk och `use client` kvarstår. Backendtester och hela browser-sviten kördes inte om.

## D-053 — Utvecklingsdata, 22 oktober 2026

[Dataleveransen](../bim-data/README.md) hämtade 54 originalfiler, 1 085 792 227 byte. Samtliga hämtningar kompletta; 27 av 28 IFC-filer parsas. Dental Clinic MEP har matchad källhash men reproducerat IfcOpenShell-parserfel, redovisat i [kontrollrapporten](../bim-data/reports/validation-summary.md). Validatorns exitkod är därför 1, inte ett helt grönt parserresultat.

Godkänt: åtta fokuserade scriptregressioner enligt [testlogg](../bim-data/reports/script-tests.log), offline återkörning med 54 hashverifierade skippar, sju SKR-skalprov och nio oberoende längdenhetsstickprov. [Leveranskontrollerna](../bim-data/reports/delivery-checks.json) granskar originalhashar, urval, registrerade källor, bevarade fråge-ID/fält, holdout, A/B-låsning och dokumentlänkar. Ingen extra projektmodell hämtades.

329 aktiva IFC-frågor; 25 granskade med 13 verified, 3 inconsistent, 7 assumption_required och 2 not_checked. LTU: 10/11 CSV-rader mappade; namn-/materialskillnader bevarade. Sex PDF/20 sidor renderade; 16 sidor saknar extraherbar text. Alla SKR-sidor och Ekerö fysisk sida 2/3 visuellt lästa. OCR, visuell IFC-federation, full geometri/prestanda, appimport, liveAI och A/B-jämförelse är inte körda. Dataleveransen ändrade ingen appkod och körde inte om appens backend-/frontend-/browsertester. [A/B-protokollet](../bim-data/docs/ab-test.md) är förberett; förbättrad BIM-sökning/variant B återstår.

## D-055 — Anteckningar bredvid objektlistan, 22 oktober 2026

Anteckningsbubblorna flyttas bredvid öppen objektlista på desktop och smal vy; objektlistan rullar ovanför filterkortet. Stängning återställer placeringen; SVG-ändpunkterna räknas om även utan kamera- eller storleksändring. Modellankare, filter och D-054:s lagerordning behålls.

Verifierat på färdig kod: **typkontroll PASS, 9/9 Vitest och produktionsbygge PASS**. Utökat [anteckningsprov](../bim-main/frontend/tests/e2e/model-notes.spec.ts) för T04/T06/T07 passerade **1/1 (26,4 s)** mot byggd frontend via FastAPI på port 8001. Geometriska kontroller bekräftar att objektpanelen varken överlappar bubblorna eller filterkortet på desktop 1512×982 och mobil 390×844. Musklick öppnar rätt anteckning, linjer följer öppning/stängning utan kamerarörelse och normal placering återställs. Sparade problem är oförändrade.

Båda skärmbilder visuellt granskade: `/private/tmp/bim-object-notes-desktop.png` och `/private/tmp/bim-object-notes-mobile.png`. Första provet frigjorde bubblorna men visade mobil överlappning vid filterrubriken; objektlistans höjd begränsades och den utökade kontrollen passerade därefter. Separat SQLite/blobrot: `/private/tmp/bim-object-notes-verification`. Sex docs har 207 kontrollerade lokala länkar utan fel. Tidigare byggvarningar om modellchunk/use-client kvarstår. Backendtester och hela browser-sviten kördes inte om.


## D-056 — Tråd till högerkortet, 22 oktober 2026

Typkontroll, 9/9 Vitest och produktionsbygge passerar. Utökat browserprov kontrollerar tråd från prick till högerkortets nederkant, borttagen vänsterkopia och återställning vid stängning. Browserprovet passerade **1/1 (33,5 s)** mot produktionsbygget via isolerad FastAPI/SQLite på port 8001, rot `/private/tmp/bim-right-thread-verification`. Kontroll av kortets exakta ändpunkt, borttagen vänsterkopia, återställning, övriga filter-/objekt-/källflöden samt mobil passerade. Desktopbilden `/private/tmp/bim-compact-inspector.png` granskades: sammanhängande tråd från prick till högerkort. En initial typkontroll hittade en nullable DOM-referens; den rättades och typkontroll/bygge passerade igen. Befintliga byggvarningar kvarstår. Backendtester och full browser-svit kördes inte om för denna UI-ändring.


## D-057 — Högerställd problemlista, 22 oktober 2026

Typkontroll, 9/9 Vitest och produktionsbygge passerar. Utökat browserprov passerade **1/1 (37,0 s)** mot produktionsbygget på isolerad port 8001 och SQLite/blobrot `/private/tmp/bim-right-column-verification`. Högerplacering, trådlager över canvas, gemensam trådstart, detaljkort utan dubblett, återställning, objektlista och tidigare filter-/källflöden passerade på desktop och mobil. Skärmbilder vid 1512×982 och 390×844 granskades. Befintliga byggvarningar kvarstår. Backendtester och hela browser-sviten kördes inte om.

## D-059 — Chattkontext och modellsökning, 22 oktober 2026

**Godkänt på slutkod:** `npm run typecheck`, `npm test` (14/14 i fyra filer, varav fem nya urvalsprov), `npm run build` samt `.venv/bin/python -m pytest -q tests` (37/37). Backendens nya prov täcker blandat PDF-/modellscope, tom/explicit lista, främmande och arkiverat underlag, sparad modellrevision/återspelning och modell-/PDF-prompt med mockad OpenAI. Åtta befintliga Swig/PyMuPDF-varningar och byggvarningar om `use client`/stor modellchunk kvarstår.

[chat-context.spec.ts](../bim-main/frontend/tests/e2e/chat-context.spec.ts) använder helt avgränsade API-fixturer och verklig PDF/WebGL. Slutkörning på färdig kod: `rtk playwright test tests/e2e/chat-context.spec.ts --workers=1` → **5/5 godkända, 87,3 s**. Proven omfattar aktiv äldre PDF-revision, utkastfrysning, öppna flikar, hela projektinnehållet inklusive oladdade modeller/oöppnade dokument, eget/tomt urval och mobilgränser. Historikprovet gör en verklig geometrisk träff i B, öppnar modellkälla A, väljer rätt objekt och skickar A i nästa fråga; nytt problem ärver ingen gammal plats/bild. Femte provets 503 vid A-hämtning behåller faktisk B-modell och skickar B-kontext.

Browserproven ändrar inga vanliga projektdata. Första försökets Chrome-start blockerades av OS-sandboxen; eskalerad lokal körning fungerade. En 15-sekundersväntan räckte inte för software-WebGL; modellväntan följer nu projektets befintliga 45-sekundersmönster. Desktopbilder av projektväljaren och modellväljaren granskades: `/private/tmp/bim-chat-context-project-picker.png` och `/private/tmp/bim-chat-context-model-picker.png`. Mobilprovet kontrollerar 390 px utan horisontellt overflow eller utanförliggande brickor.

**Verkliga data, endast läsning:** `service.retrieve` mot lokal PostgreSQL/DigitalHub hittade arkitekturens 3 registrerade IFC-våningsplan och 1 013 konverterade objekt. Hela projektets fråga hittade alla fyra disciplinmodeller utan att ladda deras geometri. Två läsningar tog tillsammans cirka 4,34 s i detta enskilda prov; det är ingen lastmätning. Ingen ny chatt eller testprodukt skapades i den vanliga arbetsytan. LiveAI, semantisk sökning, OCR, full IFC-semantik och A/B-kvalitet är inte verifierade här.

**Lokal drift:** uppdaterat API kör på port 8001 med samma lokala PostgreSQL/blobrot och `WORKSPACE_RUN_WORKER=0`. Befintligt API/worker på 8000 lämnas igång eftersom tre modellkonverteringar pågår. Vite på den befintliga adressen `http://127.0.0.1:5173` startades om med `BACKEND_URL=http://127.0.0.1:8001`; hämtning av DigitalHub-workspace via nya API:t verifierar fyra modeller. Normal start enligt utvecklingsguiden är fortsatt port 8000. Hela äldre browser-sviten, containerdrift och nya produktions-/lastprov kördes inte.

Slutlig Chrome-kontroll mot den vanliga lokala appen verifierade automatisk arkitekturbricka, fyra valbara färdiga modeller i **Allt projektinnehåll** och inga `pageerror`. Skärmbilden `/private/tmp/bim-chat-context-digitalhub-live.png` granskades visuellt. Ingen fråga skickades; tidigare sparad chatthistorik återlästes som den var.

Dokumentkontroll: nio ändrade guider, 309 lokala länkar utan fel och unika D-058/D-059. Ingen databas-/API-schemamigrering, omimport eller ny paketinstallation krävdes.


## D-060 — Demostädning och verkliga browserunderlag, 22 oktober 2026

50 verifierade demo-/testbyggnader med 83 dokument rensades efter full backup och kopia av lagringsroten. En verklig restore till separat tom rot jämförde alla tabellantal och 119 refererade filer; [återställningsprovet](../bim-data/reports/cleanup-restore-check.json) passerade. Senare användarskapade kommentarer i DigitalHub behölls. Normal migrering återskapar inte demo; dev-endpoints är avstängda.

**Kodkontroller:** 38/38 backendtester passerade på SQLite (31,55 s; åtta native/fitz-varningar), [logg](../bim-data/reports/workspace-tests.log). Ny seed-regression verifierar tom databas efter migrering/omstart och explicit idempotent testseed. Fem geometritester inkluderar millimeter, gemensamt origo, delad representation med 90° roterad instans och miljonmeters-offset jämförd med separat world-coords-referens. Frontend: typkontroll PASS, 14/14 Vitest PASS och produktionsbygge PASS; vanliga use-client-/chunkvarningar kvar. [Typkontroll](../bim-data/reports/workspace-typecheck.log), [Vitest](../bim-data/reports/workspace-frontend-tests.log), [bygge](../bim-data/reports/workspace-build.log). Pythonkompilering passerade med backendens Python 3.11 och cache i /tmp; första försök med systemets Python 3.9 stoppades av skrivskyddet för dess standardcache. Ingen kodändring behövdes för detta.

**Import:** 26 modeller och sex PDF-original har importerats genom vanlig multipart-API till 19 källseparerade arbetsytor. [Importstatus](../bim-data/reports/workspace-import.md) och [appaudit](../bim-data/reports/workspace-audit.md) anger faktiskt slutläge, versions-/originalhashar, artefakthashar och objektvarningar. Dental Clinic MEP:s kända parserfel och LTU:s egenskapsdefinitions-IFC är uttryckligt överhoppade. Frågor/facit har inte importerats som källtext.

**Konvertering:** två tillfälliga extra workers hjälpte den första importen. De tre återstående stora Sixty5-jobben avbröts kontrollerat via API, egna subprocess-ID:n verifierades innan de stoppades och nya jobb köades på samma oföränderliga versioner. Den nya iteratorn återanvänder lokal geometri, tillämpar varje meterbaserad placeringsmatris och roterar en gång till Y-up. Ett avgränsat geometri-only-prov för el gav 19 875 objekt/12 426 434 trianglar på 28,63 s, [provrapport](../bim-data/reports/iterator-probe.json); det inkluderar inte egenskaper, normaler, JSON eller publicering. Tidigare create_shape/world-coords-körning hade inte slutfört el efter över 18 minuter. Ordinarie profil och omkörning använder en worker med 1 800 s jobbtak.

**Faktiskt browserprov:** native Chrome på 127.0.0.1:5173 visar DigitalHubs verkliga arkitektur med 1 013 objekt och arkitektur som enda initialt synliga modell. Projektlistan innehåller de numrerade källprojekten. Källversioner och disciplinval är synliga; användarens egna problem/aktivitet stördes inte för ytterligare UI-prov. Detta intygar inte visuell samordning av samtliga discipliner, PDF-interaktion, mobilminne/FPS eller full A/B-kvalitet. D-059:s separata metadataåtkomst är inte samma sak som full semantisk BIM-sökning.

**Kvarstående gränser:** 20 PDF-sidor, varav 16 saknar sökbar text; ingen OCR tillförd. Form-/CRS-varningar ska läsas per objekt i appauditen. Stora Sixty5-artefakter kan kräva mycket browserminne; aktivera extra discipliner en i taget. Ingen full browser-svit kördes mot den rensade vanliga arbetsytan, eftersom den skulle skapa nya syntetiska testbyggnader. Ingen ny PostgreSQL-testsvit, liveAI, S3, container- eller mobil-/lastkörning gjordes i detta steg. A/B-frågorna är förberedda; jämförelsen är inte körd.

**Slututfall:** 32/32 ready, samtliga index ready, 32 originalhashar och 26 artefakthashar godkända; 19 arbetsytor och inga gamla demo-/testbyggnader återfunna. 24 geometri-/CRS-varningar: DigitalHub 4, Sixty5 arkitektur 1 och konstruktion 19. Omkörningen gav Sixty5 el 19 875, ventilation 12 034 och rör/VS 22 703 objekt utan extra varningar. Alla sju appauditkontroller passerade. Leveransens 19/19 relations-/hash-/dokumentlänkkontroller passerade. Ingen pågående import återstår; vanlig worker är kvar för nya uppladdningar.

## D-066–D-068 — B0–B1, 22 oktober 2026

**Backend:** `WORKSPACE_TEST_DATABASE_URL='' .venv/bin/python -m pytest -q tests` → **62/62 PASS, 78,88 s**. Samma fullsvit med separat lokal PostgreSQL-databas `bim_b0b1_20261022_test` → **62/62 PASS, 79,59 s**. SQLite och PostgreSQL kördes parallellt mot isolerade testmål. Därefter preciserades söktäckningen med explicit `index-unavailable/indexStatus` för felat PDF-index; samtliga sju sökprov passerade på sista backendkoden, 9,05 s. Åtta befintliga Swig/PyMuPDF/fitz-varningar kvarstår; inget liveAI/S3-anrop gjordes. Initialt fanns ingen global pytest-binär; körning via projektets venv fungerade.

Nya [sökprov](../bim-main/backend/tests/test_search_evidence.py), [historikprov](../bim-main/backend/tests/test_workspace_history.py) och [generationsprov](../bim-main/backend/tests/test_model_generations.py) verifierar objekt-/projektscope, Ej placerad, explicit tom lista, falskt PDF-objekt, frysta metadata/anteckningar före ranking, PDF-kommentar/textstatus, generationsbunden källa/plats efter omkonvertering, sena/felade/avbrutna publiceringar, old-answer replay efter radering, 409/idempotens/samtidighet, historiska bilagebyte samt explicit schema1→2 och gammal backup→uppgraderad kopia. Fake OpenAI bekräftar att tidigare assistentutdrag inte kringgår nytt tomt scope. Resultaten bevisar B0/B1-mekanik, inte full IFC-semantik, revisionsdiff, OCR eller rankingkvalitet.

Två fel hittades under integrationen och rättades: ett äldre test använde revision 1 efter en bilageändring som nu korrekt höjer parentrevisionen; samtidig create kunde feltolka en ny aktiv snapshot som retired request. Skapande serialiseras och retired issue/annotation kontrolleras mot tombstones. Dokumentreferenser med olika requestId får fortsatt inte bli identiska aktiva dubbletter. De berörda proven och slutliga fullsviterna passerade därefter.

**Frontend på slutkod:** `npm run typecheck` PASS, `npm test` **15/15 PASS**, `npm run build` PASS. Tio isolerade Playwright-regressioner **10/10 PASS, 1,7 minuter**, med verklig PDF/WebGL och fullständigt interceptade HTTP-fixturer: aktivt/öppet/projekt/tomt scope, gammal modellkälla och felad hämtning, objekt→anteckning→ändring→sparad källa→reload, fryst/borttagbart objekturval och anteckningsval, legacy-generation, G2→G1→verklig capture med generationsbunden plats/källa, arkiverad PDF/modell utan aktivt register samt sent söksvar efter konversationsbyte. Output `/private/tmp/bim-b1-mocked-playwright`. Ett tidigt browserprov hittade saknad objektcallback genom lazy-hosten och felad staging vid byte inom samma version; båda rättades före slutkörningen. Befintliga byggvarningar om `use client` och stor modellchunk kvarstår. Testpreview 4188 stoppades efter körningen.

**Verkligt browser–API-prov:** [evidence-live.spec.ts](../bim-main/frontend/tests/e2e/evidence-live.spec.ts) → **1/1 PASS, 37,0 s totalt** mot sista produktionsbygget, isolerad FastAPI/SQLite på port 8012 och `/private/tmp/bim-b0b1-live-e2e`. Alla API-anrop är verkliga; endast tydligt syntetiskt demounderlag används. Objektlistval → Sök om objektet med exakt version/generation → Sök utan AI → sparat källutdrag → ändra/radera anteckning → aktuell sökning utesluter den → reload → gammal källa visar ursprunglig låst revision. Inga pageerrors. Browseroutput separeras i `/private/tmp/bim-b1-live-playwright-final` efter en första kollision mellan parallella Playwright-körningars tracekatalog. Desktopbild `/private/tmp/bim-b1-live-api.png` och isolerade desktop-/mobilbilder `/private/tmp/bim-b1-evidence-desktop.png` respektive `...mobile.png` granskades visuellt.

**Lokal schemaövergång:** full schema-1-backup med 60 refererade filer återställdes till separat tom SQLite-rot och uppgraderades där först. Samtliga 32 versioners originalhash/lagringsreferens och alla 11 befintliga Entity-data jämfördes lika. Den vanliga PostgreSQL-installationen kontrollerades mot exakt samma tabellsnapshot före och efter stopp av gamla API/worker; inga jobb pågick och inga data hade tillkommit. Explicit uppgradering till schema 2 skapade två kända anteckningsbaslinjer. Originalversioner, entitydata och antal bevarades. Backup och JSON-kontroller finns under `bim-main/.runtime/backups/b0b1-before-upgrade-wadt26nf/` (`workspace.zip`, `restore-check.json`, `upgrade-check.json`); återställd kopia under `/private/tmp/bim-b0b1-restore-a215c0e437/workspace`.

Nya API/worker kör på vanliga port 8000 med samma dataprofil, sources-läge och dev-endpoints av. Port 5173:s API-proxy verifierades. Läsande sökprov hittade båda befintliga anteckningarna med rätt revisionskälla (2,25/2,31 s i dessa två enskilda läsningar; ingen lastmätning). Inga testbyggnader eller nya chattmeddelanden skapades i vanliga projekt. Inga gamla separata workers återfanns.

**Återstående:** B2–B5, full T15/A/B-kvalitet, full N04/N05, OCR/nya filformat, faktisk kronologisk modelljämförelse, liveAI/S3, container- och lastprov. D-059 är protokollets avsedda A; någon A/B-körning eller påstådd förbättring skapas inte av denna leverans. De kompletta äldre browserfallen utöver riktade regressionsprov kördes inte om.

**Dokumentkontroll:** 443 lokala länkar, ankare och källradreferenser i 14 ändrade guider passerade; D-066/D-067/D-068 definieras exakt en gång. Rensningsskriptets schema-1-spärr Pythonkompilerades utan fel; själva rensningen kördes inte. Den isolerade API-testservern 8012 stoppades efter godkänt liveprov; vanliga appen 8000 lämnades igång.

## D-069 — AI-läge från konfiguration, 22 oktober 2026

**Före ändringen:** läsande API-kontroll gav `/status` 200 med workspace/schema 2 och `/api/v1/capabilities` 200 med `aiMode=sources`. Startscriptet tvingade `sources` trots befintlig API-nyckel i rätt `.env`. Installerad dotenv och backendkod bekräftar att processmiljön vinner över `.env`, som läses vid processstart. Inget nyckelvärde dokumenteras.

**Ändring:** scriptets AI-export tas bort; uttryckligt lokalt `openai` väljs i konfigurationen. Generiskt standardläge är fortsatt `sources`. Befintlig API-nyckel bevaras. Inga nya paket, schema-/retrievaländringar eller modellbilder införs.

**Efter omstart:** samma lokala dataprofil svarar med `/status` 200, schema 2, och `/api/v1/capabilities` 200, `aiMode=openai`. Samma kapacitet verifierades genom frontendproxyn på port 5173. Detta verifierar aktiverad konfiguration.

**Verklig AI-chatt med syntetiskt underlag PASS:** isolerad tillfällig SQLite och två uttryckligt syntetiska rör-/kopplingsobjekt kördes genom appens verkliga SSE-väg med TestClient. HTTP 200, `completed`, `mode=openai`, tre citationer; genererat svar anger en `IfcPipeSegment` och en `IfcPipeFitting` med hänvisning [1]. Körning 3,24 s. Nyckel/autentisering och kodens modellreserv `gpt-5.5` fungerade i detta prov. Rapport `/private/tmp/bim-ai-chat-smoke-report.json`, harness `/private/tmp/bim-ai-chat-smoke.py`. Inga vanliga projektdata/databasändringar eller DigitalHub-underlag användes i det externa anropet.

**DigitalHub: första provet avvisat, senare granskat omprov PASS.** Automatisk godkännandegranskning avvisade det första försöket före körning eftersom det skulle skapa chatthistorik och skicka BIM-härledd projekttext till OpenAI utan belagd tillåtelse för innehåll/mottagare. Ingen chatt skapades eller skickades i det avvisade anropet; detta var ingen API-/nyckelfunktionstörning.

Inför omprovet verifierades att den aktuella VA-versionens SHA-256 var byteidentisk med versionslåst publik MIT-licensierad IFC-Bench-källa i [källregistret](https://huggingface.co/api/datasets/sylvainHellin/ifc-bench/tree/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/digital_hub?recursive=false): `0b1d6b0abd8d4cc3f5f798c7581bed2b39b40110ba6348d5470bbef646cfed79`. Ny automatisk granskning godkände omprovet med denna belagda publika proveniens. Endast detta publika modellunderlag användes; `includeNotes=false`, inget valt problem och ny historik. Inga privata anteckningar eller tidigare samtal skickades.

En tydligt märkt konversation ”Verifiering: publik Digital Hub · rör”, ID `75016f66-f038-40a5-a720-1b51e9de6c64`, skapades. Verklig lokal chatt gav HTTP 200, `completed`, `mode=openai`, sex citationer på 2 253 ms. Svaret anger **504 IfcPipeSegment och 411 IfcPipeFitting**, uttryckligen konverterade objekt i modellen, med källa [1]. Rapport `/private/tmp/bim-public-digitalhub-ai-report.json`. Detta verifierar avgränsad verklig modellåtkomst och generering; ingen blockerad teståtgärd återstår för detta omprov.

**Exakt ursprungsfråga PASS:** samma publika modell och märkta provkonversation fick ”ser du problemet med rören”, fortsatt utan anteckningar/valt problem och med endast föregående neutrala antalfråga som samtalskontext. `completed`, `mode=openai`, sex citationer på 4 865 ms. Svaret anger att något specifikt rörproblem inte kan beläggas av underlaget; källorna visar metadata/antal utan stöd för kollisioner, fel lutning eller avvikelser. Rapport `/private/tmp/bim-public-pipe-question-ai-report.json`. Ingen huvudprompt eller chattkod behövde ändras. Totalt verifierades två publika DigitalHub-anrop och ett isolerat syntetiskt AI-anrop; resultaten intygar inte generell geometrisk feldiagnos.

Återläsning av provkonversationen bekräftade att båda assistentsvaren var sparade med `completed`, `mode=openai`, sex citationer och utan den lokala råkällutdragsfallbacken.

Inga nya resultat för full backend-/frontend-/browser-svit anges för D-069. Skannad ritningsförståelse, visuell rörbedömning, kollisionsanalys, liveS3, container-/lastprov och A/B-kvalitet återstår.

## D-070 — Svenska rörfrågor, 22 oktober 2026

`search._query_terms` filtrerar vanliga svenska frågeord och utökar sju uttryckliga rörformer med `IfcPipeSegment`/`IfcPipeFitting`. Gemener `du` slutar ge poäng på sanitetsobjektens tekniska `DU`-egenskap; versalt `DU` är fortsatt sökbart. Scope, frysta underlag, befintliga ordpoäng och högst sex träffar består.

**Fokuserade sökprov PASS:** `rtk proxy .venv/bin/python -m pytest -q tests/test_search_evidence.py` → **9/9 PASS, 7,92 s**, sju befintliga SWIG-deprecationsvarningar. Två nya tester kontrollerar exakt användarfråga/rörformer utan WC-/handfatsbrus samt bevarad PDF-/anteckningssökning; befintligt objektscope-prov utökades med stoppordsfråga. Explicit tekniskt `DU` och fråga med enbart stoppord kontrolleras. Första körningen hade ett felaktigt testantagande om att bara WC hade `DU`; även handfatet har egenskapen. Assertionen rättades och slutkörningen passerade.

**Läsande DigitalHub-prov PASS:** vanliga lokala API:t gav HTTP 200 för exakt ”ser du problemet med rören” inom VA-revision `0d09d08c-a2be-4c77-883b-9f2f076ffc7e`. Sex träffar: modellöversikt, en `IfcPipeFitting` och fyra `IfcPipeSegment`; inga sanitetsobjekt. Rapport `/private/tmp/bim-pipe-search-report.json`. Sök-endpointen läser fryst databasunderlag; ingen chatthistorik skapades och inget externt AI-anrop gjordes.

**Full backendregression PASS:** `WORKSPACE_TEST_DATABASE_URL='' rtk proxy .venv/bin/python -m pytest -q tests` → **64/64 PASS, 37,46 s**, åtta befintliga varningar (SWIG-deprecations och fitz FutureWarning i ritningsprovet). Isolerad SQLite; PostgreSQL-, frontend- och browser-sviter kördes inte om för denna avgränsade backendrättning. Rättningen verifierar avgränsad termmatchning, inte full IFC-semantik, generell frågeförståelse, fysiska rörfel eller representativ A/B-kvalitet.

**Dokumentkontroll D-069/D-070:** 298 lokala länkar/ankare i åtta ändrade guider utan fel; besluten definieras en gång vardera och nästa mall-ID är D-071. Historiska körresultat och deras avgränsningar bevaras.

## D-071 — Läsande ärendeaudit, 22 oktober 2026

Lokal workspace-/meddelande-API lästes utan ändring eller externt AI-anrop. Byggnaden hade två ärenden: ett på Arkitektur (pågår), ett på Ventilation (öppet). För ”jag rapporterad ett problem ser du det” innehöll sparat scope båda revisionerna men citationerna var tomma. För ”vilka raporterad problem ser du?” innehöll Arkitektur-scope en revision men citationerna var också tomma. Användarens sparade svarstext angav ändå [1] och dialogen som källa.

Kodläsning: `rank_frozen` kräver ordpoäng även för ingående ärenden. `main.stream_message` skickar bara rankade utdrag och tidigare användarfrågor, inte hela ärendelistan; uppmaningen att använda [1] saknar uttrycklig tomkällehantering. `ChatPanel` kan göra okända nummer till vanliga ankarlänkar. Detta belägger saknade ärendekällor och syntaktiskt ostyrkta hänvisningar; det bevisar inte något fysiskt rörfel.

Auditrapport: `/private/tmp/bim-issue-chat-audit.json`. D-071:s förbättringar är planerade, ingen appkod ändrad. Inga nya backend-, frontend-, browser-, PostgreSQL- eller liveAI-prov körda. Tidigare godkända prover behåller sin ursprungliga omfattning.

## D-072 — Ärendechatt och källkontroll, 22 oktober 2026

**Backend slutkod PASS:** full `WORKSPACE_TEST_DATABASE_URL='' rtk proxy .venv/bin/python -m pytest -q tests` → **71/71, 56,47 s** på isolerad SQLite. Samma fullsvit med separat PostgreSQL `bim_d072_20261022_test` → **71/71, 62,12 s**. Åtta befintliga SWIG-/fitz-varningar. Sju nya fall i [test_issue_chat.py](../bim-main/backend/tests/test_issue_chat.py) provar båda ursprungsfrågorna, titel utan ordträff, fil-/projekt-/objektscope, tomt scope, avstängda anteckningar, totalantal/limit, explicit valt ärendes revisionskälla, historik efter ändring/radering, påhittat källnummer och falsk numerisk URL samt cancel under providerbuffring. Alla externa AI-klienter är fake i dessa tester.

En första riktad körning hade två äldre förväntningar som nu ändrats uttryckligt: tom evidens ska inte längre göra ett AI-anrop; valt problem får en egen ärenderevisionskälla utöver filtrerade dokumentkällor. Tester preciserades utan att ta bort dokument-/historikskyddet. Efter tillagt buffert-cancelprov passerade båda fullsviterna ovan.

**Frontend PASS:** `npm run typecheck`, **15/15 Vitest**, `npm run build`. Byggvarningar om ignorerat use-client och stor modellchunk kvarstår. Sista justeringen visar även totalantal/visat antal vid Sök utan AI; typkontroll/produktionsbygge passerade och byggd entry `index-BymqTyyM.js` kontrollerades innehålla fältet.

**Chrome PASS:** sju [chat-context-fall](../bim-main/frontend/tests/e2e/chat-context.spec.ts), fem [object-evidence-fall](../bim-main/frontend/tests/e2e/object-evidence.spec.ts) och ett nytt [verkligt ärendeflöde](../bim-main/frontend/tests/e2e/issue-chat-live.spec.ts): **13/13 unika fall**. Chat-context + nytt liveflöde 8/8 på 1,2 min; objektregressioner 5/5 på 1,4 min. De befintliga HTTP-fixturerna är helt mockade. Nya liveflödet använder verklig API/worker/SQLite/PDF.js med två syntetiska dokument och ärenden på separat port 8014: skapa → lista utan ordträff → byt ärendescope → klicka revisionskälla → ändra/radera → reload → öppna gammal revision → byt dokumentflik → tomt scope. Inga pageerrors eller mobiloverflow. Efter sista totalantalsjusteringen passerade samma livefall igen 1/1, 17,8 s, inklusive Sök utan AI:s antal. Output under `/private/tmp/bim-d071-playwright`, `/private/tmp/bim-d072-object-playwright` och `/private/tmp/bim-d072-final-live`. Mobilbild `/private/tmp/bim-d071-issue-chat-mobile.png` visuellt granskad; ärendeurval och knapp ryms.

**Vanliga lokala appen uppdaterad:** API/worker startades om med samma dataprofil efter kontroll att inga jobb eller DigitalHub-svar pågick. Schema 2 och frontendproxy 5173 fungerar, AI-konfigurationen kvar som openai. Läsande search-prov på exakt ”vilka raporterad problem ser du?” ger queryKind=issues: Arkitektur/linked hittar ett ärende; project hittar två, med rätt titel/status/plats/revision. Ärendeobjekt och antal konversationer var identiska före/efter. Rapport `/private/tmp/bim-d072-live-read-report.json`. Inga vanliga projektanteckningar skickades externt och ingen testchatt skapades i vanliga projekt i detta steg.

**Gränser:** nummerkontrollen intygar referensidentitet, inte semantisk korrekthet hos varje AI-påstående. AI:s första token väntar på buffertkontrollen; avbrott bevaras. Fri avsiktsigenkänning, generell visuell/geometrisk feldiagnos, rapport-/ritnings-AI, liveS3, containerdrift och full övrig browser-svit kördes inte här. D-069:s tidigare liveAI-prov är separat historik. Ingen ny schemamigrering eller hemlighetsändring.

**Slutkontroll:** 395 lokala dokumentlänkar/ankare godkända och D-072 definieras en gång. Isolerade testservern 8014 stoppad; vanliga API/worker på 8000 lämnas igång med rättningen.


## D-075 — Automatisk chattkontext

22 oktober 2026. Typkontroll, 15/15 Vitest och produktionsbygge godkända. Full backend på isolerad SQLite: **72/72**, 62,09 s; därav åtta ärendechattfall inklusive automatiskt byggnads-/fil-/objektscope, explicit tomt urval och bevarade revisionskällor. Efter sista språkregeljusteringen passerade de åtta ärendechattfallen igen (3,41 s); efter sista objektborttagningsjusteringen passerade typkontroll och produktionsbygge igen. Befintliga SWIG/fitz-varningar och frontendens use-client-/chunkvarningar kvarstår.

Isolerat liveflöde i Chrome mot separat SQLite/API/worker på 8015: **1/1**, 35,17 s. Två PDF-underlag och ärenden; lokal fråga → Sök utan AI → chatt → historisk källa → allmän byggnadsfråga utan reglage → ändring/radering → reload av sparad revision → lokal fråga på annat underlag → tomt lokalt resultat. Inga pageerrors eller mobiloverflow. Artifakter: `/private/tmp/bim-d075-live-browser`.

Lokala appen startades om med befintligt startscript efter kontroll av 19 byggnader: inga aktiva jobb eller strömmande svar. Läsande sökprov med `noteScope:auto` gav project/två ärenden för allmän fråga och linked/noll för lokal fråga i provets aktuella underlag. Ärenden och konversationer identiska före/efter; aiMode fortsatt openai. Rapport: `/private/tmp/bim-d075-live-read.json`. Inga externa AI-anrop eller vanliga testchattar skapades.

En första browserregression mot Vite gav 11/12: en pågående källändring utlöste sidomladdning under filurvalsprovet (detached element/timeout). Omkörning mot färdigbyggd app utan HMR: **12/12 godkända**, 2,6 min (sju chat-context och fem object-evidence). Automatisk objektkontext, borttagning, fryst utkast, manuellt/tomt filurval, historiska/arkiverade källor och ogiltiga källnummer verifierades. Desktop- och mobilbild granskades visuellt; inga extra antecknings-/ärendereglage och ingen mobiloverflow. Artifakter: `/private/tmp/bim-d075-static-browser`, `/private/tmp/bim-context-auto-desktop.png` och `/private/tmp/bim-context-auto-mobile.png`. Tillsammans med liveflödet: **13/13 unika browserfall**.

Första browser-/serverförsöket blockerades av sandboxens process-/socketbegränsning; samma isolerade prov kördes därefter med godkänd utökad åtkomst. Ingen applikationsassertion hann köras i den blockerade omgången. Separat PostgreSQL-fullsvit, liveAI, full övrig browsersvit och containerdrift har inte körts om för denna ändring. Generell språkförståelse och visuell analys ingår inte.

Slutkontroll: 359 lokala dokumentlänkar/ankare och `git diff --check` godkända. Isolerade testservern 8015 stoppad efter proverna; vanliga API/worker 8000 kvar med slutversionen.

## D-076 — Verkliga byggnader och omfattande omprov, 22 oktober 2026

[Detaljerat protokoll](real-buildings-verification.md) skiljer 18 manuella observationer i DigitalHub/Sixty5 från läsande original-/API-prov i tre byggnader och två OVK-protokoll. Sex reproducerade fel rättades: ärendestatus, svenska objektord, sista kontextfilen, stor mesh-JSON, PDF-blockgränser och GUID-källa utan punkt. Befintlig databas/schema, original och ärenderevisioner bevarades; nya provdialoger är märkta. Ingen ny databas behövdes.

**Slutkod, backend PASS:** fullsviten **76/76 på isolerad SQLite, 44,82 s**, och **76/76 på separat PostgreSQL `bim_d076_20261022_test`, 47,02 s**. Åtta befintliga SWIG-/fitz-varningar. Nya regressioner täcker status före antal/limit, kombination/negation, svenska IFC-ord, IFC2x3-rörtitel utan falsk typklassning samt anmärkningsfortsättning på samma fysiska PDF-sida.

**Slutkod, frontend PASS:** typkontroll, **18/18 Vitest** och produktionsbygge. Tre nya strömläsarfall täcker UTF-8-/objektgränser och nästlad/escapad JSON, felaktig/avkortad fil och avbruten reader. Befintliga use-client-/chunkvarningar kvarstår. Hela Sixty5 VS-filen, **672 852 360 byte**, gav **22 703 objekt och 13 869 729 positionsvärden** i komponentprovet (11,36 s, cirka 514 560 KiB peak RSS). Manuell browserrendering efter fix visade samma objektantal; fliken använde cirka 2,7–3,0 GB och laddning tog minuter. Parsermåttet är inte browserprestanda.

**Chrome PASS:** slutlig isolerad körning på 8017 gav **18/18, 3,7 min**: sju chat-context, sex object-evidence, ett live-ärendeflöde och fyra viewportfall. De mockade fallen och det verkliga syntetiska API-flödet hålls skilda från manuella riktiga modellprov. En tidigare körning gav 16/17 då en bred testselektor även matchade en kontextbricka; selektorn avgränsades till projektbiblioteket, passerade separat och ingår i slutkörningen. Ett ytterligare skrivblockerat browserprov på verkliga DigitalHub gav **1/1, 33,3 s**: sparad generationsbunden dörrkälla utan punkt öppnar rätt GUID, medan nytt problem saknar plats och PNG. Bild `/private/tmp/bim-d076-real-object-source.png` granskad visuellt. Totalt **19/19 slutliga browserfall** i dessa två körningar; inte hela projektets browsersvit.

**Oberoende original/API PASS:** [13 modeller, 87 668 konverterade objekt](../bim-data/reports/chat-real-models.json), alla med originalhash mot importregister/API, konverterade GUID/typer och IFC-plan-GUID mot separat öppnat original. **26 frågor och sex urvalsgränser** godkända. [Två verkliga PDF:er, 13 fysiska sidor](../bim-data/reports/chat-real-pdfs.json): OVK-textutdrag matchar original, raster utan text ger inga textkällor. Dessa prov intygar identiteter/metadata och valda frågor, inte alla trianglar eller fullständig konvertering.

**Godkänt AI-paket genomfört:** [14 märkta fall](../bim-data/reports/chat-real-ai.json), åtta OpenAI-svar, fyra strukturerade ärendesvar och två lokala källsvar. Samtliga avslutade, alla visade källnummer motsvarar sparade källor. Första OVK-svaret missade fortsättningen vid textblocksgränsen; efter rättning och uttryckligt godkänt omprov i samma dialog återges alla fyra positioner, inklusive 3.5 och 3.7 med utfall 2. Saknad Dental MEP omprovades också. Automatisk godkännandegranskning stoppade först paketet och sedan omprovet; användaren godkände respektive omfattning innan körning. Samma offentliga IFC-/OVK-underlag och befintliga OpenAI-anslutning användes. Inget godkännande återstår.

**Gränser:** valda svar är granskade scenarier, inte generell semantisk korrekthet. Sju Sixty5-modeller ryms inte alla i sexkällorsresultatet. Stora modeller är fortsatt minnestunga och sökning kan ta tiotals sekunder. Dental MEP-parserfelet, OCR, fysisk rördiagnos, kollisions-/anslutningsanalys, samtidig rendering av alla sju discipliner, verkligt mobilminne, S3, container och produktion är inte lösta/verifierade här. Äldre protokoll ovan behåller sin historiska omfattning; D-076 tillför uttryckligen verkliga modeller och godkända liveAI-anrop.

**Avslut:** 508 lokala dokumentfilslänkar finns, D-076 definieras en gång och `git diff --check` passerar. Kontrollscriptets första två försök hade fel antagande om beslutens rubrikformat respektive PDF-rapportens listformat; detta var kontrollscriptfel, inte appfel. Korrigerade kontroller passerade. Lokal socketläsning och stopp av testprocess krävde utökad sandboxåtkomst och genomfördes därefter. Isolerade servern 8017 är stoppad. Vanliga appen 8000 svarar fortsatt med openai-läge; DigitalHubs ursprungliga två ärenden har oförändrad status och revision 1. Samtidigt tillkomna D-077-filer och tidigare D-075-arbete bevaras.

## D-079 — Byggnadsöversikt

23 oktober 2026. Första etappen av D-078 är implementerad; inga backendkontrakt eller databasscheman har ändrats. Tre agenter delade komponentbygge, bibliotek/dialoger och oberoende browsergranskning; App och dokumentation integrerades separat.

- `npm run typecheck`: godkänd. `npm test`: 32/32, varav 9 register-/statusprov. `npm run build`: godkänd med befintliga varningar om modulernas use-client-direktiv och stor modellchunk.
- Route-mockade översiktsprov kontrollerar riktiga App/översikt, grupper, A/B-status, våningsfilter, exakt historik-/generationsöppning, chattutkast och inaktiv dold viewer. De bevisar inte verklig WebGL-kamera eller PDF-rendering.
- Befintligt walk-mode-harness: 4/4 med riktig WebGL och syntetisk modell. Detta ersätter inte kundmodellprov eller full T19-acceptans.
- Mobilbild 390 px granskad: långt byggnads-/filnamn radbryts, status läsbar och ingen horisontell overflow.

Miljöfel under verifieringen: första sandboxade server-/Chrome-start tilläts inte; isolerade lokala prov kunde därefter startas. Samtidiga Playwright-körningar krockade i gemensam artifacts-katalog, och ett ombyggt dist under PDF-prov gav tappad worker-asset. Omprov använder separata resultatmappar och färdigbyggda assets. Ingen vanlig dataprofil används för skrivande tester.

Kvar: verklig Sixty5 och geometri-/minnes-/prestandamätning, full T19-matris (inklusive alla A→B→A-uppladdningsrace och osparade problemutkast över översiktsbyte). Säker planritningsklassning per version/sida och gemensam IFC-våningsmappning kvarstår enligt planen. Ingen ny AI-/extern dataöverföring testades.

Slutliga isolerade PDF-prov på port 8017: `workspace.spec.ts` 1/1 och `draft-navigation.spec.ts` 1/1. Det senare utökades med riktig osparad PDF-kommentar och sida 2 över översikt→arbetsyta. Helprovet verifierar uppladdning/kalibrering/mått/markering/problem/bilaga/chatt samt exakt A-källa efter B och misslyckad C. Äldre testantaganden om förvald ritning och att första chattkällan alltid är PDF ersattes med uttryckligt typ- och dokumentkällval; anteckningskällor kan komma först. Isolerad testserver avslutad efter proven.

Dokumentationskontroll: 550 lokala länkmål utan saknade filer, `git diff --check` utan fel samt whitespacekontroll av nya komponent-/testfiler. Full backend-/PostgreSQL-/containersvit kördes inte om; implementationen ändrar endast frontend.

Oberoende slutreview godkänd. `building-overview.spec.ts`: fyra godkända fall (stabil körning 3/3 och slutligt uppladdningsfall 1/1), utan oväntade API-/filanrop eller pageerrors. Fjärde fallet verifierar generiskt tomt typval och gruppstyrd Ritning/Plan 1. Desktop och 390 px visuellt granskade. Verklig DigitalHub läsande: fyra BIM-filer, noll registrerade ritningar/övriga underlag och samtliga fyra faktiska titlar matchade Workspace. Alla mutationer och initial modellhämtning blockerade; översikt/filter gav noll extra filanrop. Detta är metadata-/UI-bevis, inte verklig geometriverifiering. Inga blockerare kvar i granskad App/översikt/bibliotek/dialoger.


## D-080 — Gångläge

23 oktober 2026. [Beteende](frontend.md#gångläge-d-080), [beslut](decisions.md#implementerat-gångläge), [ursprunglig plan/T18](walk-mode-plan.md). Ingen ny backendroute, schemamigrering eller dependency. Förstapersonsknappen har blivit startval → golvbekräftelse → egen gångcontroller, touchdocka och modellplan från samma geometri.

| Kontroll | Faktiskt resultat |
| --- | --- |
| Enhetstester | 33 tester i sju filer godkända vid sista körningen. Gångproven täcker 30/60/120 FPS, diagonal hastighet, fast Y, lång frame, stor koordinat, golvnormal/klass, karttransform och kopierade kameravektorer. |
| Typkontroll och produktionsbygge | Godkända efter gångändringarna. Samtidiga appändringar gav tillfälliga typfel i BuildingOverview-kontrakt/testfixturer; senaste fulla typkontroll är åter godkänd. Bygget har fortsatt stora xeokit-chunks och ignorerade use-client-direktiv från beroenden. |
| Isolerad WebGL | Sex gångprov godkända: intern snapshot-fault via putImageData och lyckad återhämtning, synliga väggtoppar i kartbild, blickdrag tillbaka till start utan ankare, tappad keyup/fokus, monterad inaktiv flik, snittåtergång/källkamera och tvåfingerstyrning/layout. Separat prov med 320 px hög modellvy är också godkänt: placeringskort och åtgärder ryms, nytt snitt under placering återaktiveras efter gång och kartan pausar touch i låg vy. Totalt sju isolerade gångprov godkända. |
| Befintlig viewport/källa | Åtta av tio prov godkända. Två PDF-prov nådde först inte dokumentet eftersom biblioteksnamnet ändrats samtidigt; stabil titel används nu. Sista återkörningen stoppades före PDF-flödet av modellförberedelsen: 0 modeller/0 objekt inom 45 sekunder i båda fallen. Detta är kvarstående timeout, inte ett godkänt PDF-prov; orsaken är inte isolerad. Dessa två är inte godkända genom gångleveransen. |
| DigitalHub, läsande | Faktisk arkitektur, 1 013 objekt: exakt vald yta, golvbekräftelse, 1,65 m gånghöjd, modellplan med synlig rumsindelning och positionspil samt fast höjd under gång godkända. Skärmbild granskad lokalt. |
| Sixty5 | Slutligt läsande prov nådde inte färdig staging av arkitekturens 16 760 objekt inom 240 sekunder; den gamla fungerande scenen låg kvar och ingen gångstart/karta på Sixty5 kunde godkännas. Detta inträffade före gångstart. Ingen generell prestandaförbättring av den stora importen påstås. Första harnessförsöket serialiserade ett manifest på 106 848 706 JSON-tecken genom CDP och stängde Chrome. Testet hämtar nu manifest inne i browsern, som appen; inga produktdata förenklas eller ersätts av demo. |

Skrivande äldre E2E kördes mot separat SQLite/server på port 8018 med AI av. Den vanliga arbetsytan användes bara för läsande realmodellprov. Nya [walk-mode.spec.ts](../bim-main/frontend/tests/e2e/walk-mode.spec.ts) använder [browserharness](../bim-main/frontend/tests/e2e/walkHarness.tsx) via Vite, inga produktdiagnostik-hookar eller sparade användardata. Kör dem mot en Vite-server, inte enbart statisk dist. Verkliga prov är uttryckligen gated med WORKSPACE_WALK_REAL=1 och förutsätter de importerade lokala originalen.

Tidigare omtag: första sandboxstarten av Chrome tilläts inte; senare isolerade browserkörningar kördes med särskild processåtkomst. Delade standardmappar för Playwright-traces gav ENOENT vid parallella körningar; egna /private/tmp-mappar används nu. En felaktig ASI i realtestharnessen och klick på en överlagrad snittdocka rättades i testet. Automatisk godkännandegranskning kunde tillfälligt inte slutföras på grund av en användningsgräns; återupptagen körning efter användarens fortsätt-besked godkändes.

Oberoende reviewer granskade plan och kod. Fynd om IFC-golvklass, kapade väggtoppar, pointer-ID/rörelsehistorik, tappad capture, joystickpekare, snitt skapat under placering och kort placeringsvy rättades. Slutreview: inga kvarvarande materiella kodfel. Review ersätter inte ovanstående körresultat.

Gränser: fast world-höjd, passage genom väggar, ingen trapp-/ramp-/golvfysik eller PDF→modell-inpassning. Modellplanen är höjdfiltrerad topdown med väggtoppar, inte ett exakt snitt med nybildade snittytor. Ingen generell prestandagaranti eller full T18-acceptans för alla discipliner, DPR, avbrott och modellgenerationer påstås. Backendfullsvit, live-AI, containerdrift och fysisk iPad har inte körts av denna ändring.

## D-082 — Chatt i byggnadsöversikten

23 oktober 2026. Samma ChatPanel och breddreglage används i båda vyerna. Arbetsflikar/problemformulär hålls monterade i dold `workspace-workarea`; modellinput är inaktiv i översikten. Källöppning visar arbetsytan med befintlig exakt revision/generation.

Verifiering använder `building-overview.spec.ts` och `chat-context.spec.ts` mot lokal Vite på port 5175. Alla API-anrop fångas av fixturer; inga projektdata skrivs och ingen extern AI anropas. Översiktsprovet använder stubvisare; chattprovet använder riktig PDF-/WebGL-rendering med syntetiska underlag.

- Typkontroll passerade. Vitest: 32/32 godkända även vid omkörning. Produktionsbygget passerade; befintliga varningar om `use client` och stora JS-paket kvarstår.
- Ett tidigt browserförsök stördes av samtidiga app-/teständringar: timeout, ändrad testtitel och översikt som ännu saknade `active`-hantering. Typkontrollen fångade också den tillfälligt ofärdiga komponentkopplingen. Slutkörning redovisas separat nedan.
- Slutprov mot fryst frontendkopia på port 5176: 9/9 fokuserade browserprov passerade (sju översiktsprov och två chattprov). Samma textarea-nod, samtal och utkast består över vybyte; skickad payload behåller exakt fryst PDF-revision trots översiktsfilter. Modellkällan öppnar synlig arbetsyta med historisk revision och utan återanvänt problemankare. 1512, 960, 390 och 320 px saknar sidscroll och har hela skrivfältet/skicka-knappen inom viewport. Skärmbilder på dator och mobil granskades. 320 px-provet hittade sidans äldre minbredd 360 px; den är rättad till 320 px. Kopians initiala typsnitts-403 rättades i dess lokala Vite-konfiguration före godkänd omkörning.
- Granskning: prefixad React-key skiljer översikt från chatt i det gemensamma skalet. Befintliga chattprops och modellens `active`-villkor bevaras.

Full browser-/backendsvit, externa AI-svar och manuell mobiltest med skärmtangentbord ingår inte i denna ändring.

## D-083 — Strukturerad IFC-sökning

23 oktober 2026. Fyra agenter arbetade med plan/granskning, IFC-extraktion, frågemotor och integration. Inga AI-anrop, driftomindexeringar eller ändringar av IFC-original gjordes.

- Full backendkörning: 183 godkända, 1 överhoppat, 2 fel. Felen gällde gammal översiktstext och en våningsfråga som nu avvisas som osäkert byggnadstal. Geometriantalet behölls i översikten; revisionsprovet använder nu en begäran om modellens våningsmetadata. Därefter **62 godkända** riktade prov, inklusive båda felen och samtliga nya index-/fråge-/API-/omindexeringsprov. Full svit kördes inte ännu en gång. Loggar: `/private/tmp/bim-structured-full-backend.log`, `/private/tmp/bim-structured-final.log`.
- Frontend: 32 tester godkända, typkontroll och produktionsbygge godkända. Under samtidiga ändringar sågs ett tillfälligt `BuildingOverview.active`-typfel; efter att komponentens prop landat blev omprovet godkänt. Bygget visar befintliga bibliotek-/chunkstorleksvarningar.
- Verkliga original, enbart läsning: LTU 4 produkter, Duplex arkitektur 295 produkter/14 dörrar, DigitalHub värme 5 560 produkter/914 IfcPipeSegment. Varje resultat jämfördes mot separat IFC-produktinventering med `limit=1`: totalerna förblev exakta. DigitalHub har 3 765 produkter utan representation. Inga indexvarningar för dessa tre filer. Rapport: [verkliga IFC-antal](../bim-data/reports/structured-search-real.json); extraktionsrapport: `/private/tmp/bim-model-index-real.json`. Första kontrollscriptet använde en klass som inte finns i IFC2X3; det rättades till exakt typjämförelse över produkter och kördes om.
- Granskningen rättade null-generation i objekturval, överflödande summor, okända/felaktiga enheter, tvetydiga egenskaper, ofullständig inventering, schema-/artefaktkontroll vid omindexering, citatvalidering för objekt utan geometri och dispatch mellan explicit modellfråga och ärendefråga.

Begränsningar: PostgreSQL, Docker och extern AI kördes inte för denna ändring. Befintliga driftmodeller använder fortsatt äldre manifest tills det dokumenterade omindexeringskommandot körs. Inga generella prestandagarantier eller fullt IFC-schema/hybridrankning påstås. Samtidiga andra kodändringar i arbetsmappen har bevarats.

Browserstatus: de första två proven kunde inte starta Chrome i sandboxen. Efter tillåten körning utanför sandboxen startade Chrome, men den äldre WebGL-fixturen stannade på `0 modeller · 0 objekt`; samtidiga Playwright-körningar gav även artefaktkonflikter. Det nya semantiska källprovet frikopplades därför från geometriladdning och fick separat resultatmapp. Slutresultat nedan. Dessa försök är inte ett godkänt generellt WebGL-regressionsprov.

Dokumentationskontroll: gångleveransens lokala fil-/ankarlänkar finns och git diff --check gav inga whitespacefel. Pågående D-082/D-083-dokumentation hade separata ännu saknade ankare vid den gemensamma länkkontrollen; de ändrades inte av gångleveransen.

## D-084 — Säker sidkoppling för planritningar

23 oktober 2026. Isolerad SQLite och syntetiska PDF:er; verkliga byggnader, original och .env ändrades inte. Backend/frontend/review delades mellan tre agenter; huvudagenten slutförde efter agenternas användningsgräns.

- `tests/test_plan_pages.py`: **5/5 passerade** (48,21 s). Ägarskap, strikt bekräftelse/revision, fysisk sida, flera våningar, samtidiga create/edit, ny PDF-revision utan arv, omindexering, tombstone, atomär rollback och backup/restore.
- Frontend: **33/33 Vitest**, typkontroll och produktionsbygge passerade. Befintliga varningar om use-client och stor modellchunk kvar.
- Full SQLite-backend: **185 passerade, 1 överhoppat**, 8 varningar (204,54 s). Logg: `/private/tmp/bim-plan-pages-backend.log`. Produktionsbrowserprov **1/1 passerade** (39,4 s), se nedan. Första browseromgången fick Playwright-spårfilskollision samt 320 px chattknapp delvis utanför viewport. Separat planprov i Vite fick dubbla React-kopior vid PDF-rendering; körs om med produktionsbygge och egen resultatmapp. Dessa körningar räknas inte som godkända.

PostgreSQL, externa tjänster, verkliga kundplaner och full browser-svit ingår inte i denna verifiering. Användarbekräftelse är ingen automatisk geometrisk kontroll eller IFC-inpassning.

Slutstatus: full typkontroll och produktionsbygge godkända; sju isolerade gångprov och DigitalHub godkända. Sixty5-staging och två äldre PDF-prov har kvarstående timeout. Testserver 8018 används endast för denna leverans och stängs efter körningarna.

Slutligt browserprov: **1 godkänt** (`object-evidence.spec.ts`, IFC-objekt utan visningsgeometri, 28,1 s). Dialogen innehöll redan korrekt utdrag/originallänk i felögonblickets snapshot; testet använde en generisk `getByLabel`-locator som inte hittade innehållet. Korrigerat till `getByRole('dialog')` och körverifierat med tom aktiv modelllista och separat artefaktmapp. Logg: `/private/tmp/bim-semantic-dialog-final.log`. Befintligt GUID/WebGL-prov är fortfarande inte godkänt av denna körning. Lokala dokumentlänkar och `git diff --check` godkända.

Slutligt riktat browserprov `plan-pages.spec.ts` kördes mot isolerad FastAPI på 8016 med produktionsbygget: verklig PDF sida 2, bevarat utkast vid PDF-öppning, avbrutet byggnadsbyte, explicit bekräftelse, samtidig ändring med 409 och bevarade val, ny bekräftelse, ny filrevision utan arv, exakt historisk PDF-öppning samt borttagning passerade. 390 px gav ingen sidscroll; skärmbilden `/private/tmp/bim-plan-pages-mobile.png` granskades. Resultat `/private/tmp/bim-plan-pages-production-results`. Första produktionsprovet hade felaktig testselektor för dialogens namn; korrigerad selektor verifierar den befintliga synliga dialogen.

Bredare översiktssvit behövde omprov: gruppering och exakt revisions-/modellöppning passerade, men Vite-körningar fick spårfilskollision, delvis skymd chattknapp vid 320 px samt timeout vid browserstängning. Den isolerade omkörningen avslutades med **6/7 passerade**: även 960/390/320 px och uppladdningskontext passerade. Endast 1512 px fick timeout vid browserstängning; separat omprov **1/1 passerade** (12,7 s). Alla sju fall har därmed passerat, men ingen gemensam 7/7-körning påstås. Detta ersätter inte full acceptans med verkliga kundunderlag. Diffkontroll och lokala dokumentlänkar passerade.

Efter sista fokusförbättringen i sidkopplingseditorn passerade typkontroll och produktionsbygge igen (12,80 s). Tidigare byggvarningar kvar.

## D-093 — DigitalHub-index

23 oktober 2026: inventering visade fyra `eligible` modeller. Semantisk omindexering lyckades för samtliga fyra i den befintliga lokala PostgreSQL-arbetsytan: värme 5 560 produkter, ventilation 3 971, vatten/avlopp 3 120, arkitektur 1 026; totalt 13 677 versionsbundna produkter. Tidigare renderingslistor omfattade 5 152 objekt totalt. Antalet är inte deduplicerad fysisk byggnad.

Varje modellantal jämfördes med `IfcProduct` i det hashverifierade originalet. Inga extraktionsvarningar. Tidigare/ny ready-generation har identiska renderingsobjekt, meshvägar och meshhashar. Samlat sökprov med `limit=1` ger 13 677, både direkt från aktuell kod och via levande `/api/v1/buildings/{id}/search` på port 8000. [Publicerade generationer](../bim-data/reports/digitalhub-index-update.json), [verifieringsrapport](../bim-data/reports/digitalhub-index-verification.json).

Inga original/geometrier, andra byggnader eller gamla chattkällor ändrades. Inga AI-anrop eller nya chattmeddelanden skapades. Apptestsuiten kördes inte om för denna dataåtgärd; D-083:s tidigare tester kompletteras här med verkliga data- och API-kontroller.

## D-090–D-092 — OCR, Dental och modellanalys

Kört 23 oktober 2026. Tre agenter byggde OCR, parser/källdata och geometri parallellt; integratören kopplade kö/API/UI, omindexering/import och slutprov. Andra samtidiga arbetsändringar har bevarats.

### Kodprov

- Backend: `TESSDATA_PREFIX=…/bim-main/.runtime/tessdata .venv/bin/python -m pytest -q tests` — **186 passerade**, inga överhoppade, 109,06 s. Native SWIG/PyMuPDF-deprecationsvarningar kvar. Detta inkluderar OCR med faktisk motor, strikt parser, modellanalys, scope/cancel/publicering, befintliga koordinater/historik/backup samt övriga aktuella tester. [Körlogg](../bim-data/reports/gaps-backend-tests.log).
- Riktad modellanalys: **11 motortester** med verkliga syntetiska IFC-kroppar. Positiv skärning, negativ AABB-överlappning utan faktisk kollision, mm/m, stor placering, flera filer med samma STEP-ID/GUID, geometri-/resultatgränser och portar/lutning.
- Kö/API: **12 tester** för exakta generationer efter reindex, granskning/godkännande, ogiltigt scope/parametrar, avbruten publicering och felaktiga källor.
- Datakit: **8 scriptregressioner** godkända; befintlig ResourceWarning för en ostängd manifestläsning kvar. **657 lokala dokumentationslänkar** kontrollerade utan saknade mål; `git diff --check` godkänd.
- Frontend: **32 Vitest-tester i 7 filer**, typkontroll och produktionsbygge godkända. Befintliga `use client`-/chunkstorleksvarningar kvar.
- Browser: modellanalysens formulär, tömt urval vid typbyte, mm→m, täckning/avkortning, rörmätning, 390 px och källöppning i exakt generation passerade i isolerat API-fixturprov. Desktopbild visuellt granskad. Inledande Chrome-start i sandbox avvisades och senare skärmbildsanrop nådde timeout under samtidig browserlast; slutprovet utan blockerande bildtagning passerade; sista körningen tog 8,9 s. Ingen visuell federation av nya Dental-discipliner påstås.

Två första fullsvitsfel i modellchatt sammanföll med parallella B2-ändringar; slutlig fullsvit ovan passerade. Testsiffrorna avser filerna vid körningen, inte en separat Git-commit.

### Verkliga PDF-original och appindex

[Extraktionsrapport](../bim-data/reports/pdf-ocr.json): 16/16 textsaknade sidor i Malung och fyra SKR-filer gav OCR-text, 27 textblock. Samtliga fem originalhashar oförändrade. Malung tog 92,75 s; SKR 6,69–34,89 s per fil. Läsfel/radordning finns; ingen transkriberad kvalitetsmätning eller verifiering av OCR-mått har gjorts.

[Appbevis](../bim-data/reports/data-gaps-workspace.json): fem befintliga versioner omindexerade via API/kö. Alla jobb succeeded; sidlistor och sökning visar OCR-provenance, 16 OCR-sidor och noll textsaknade sidor. VITSIPPAN ger träff i varje SKR-fil; VENTILATION ger träff i Malung. Källorna binder faktiska versioner, generationer och fysiska sidor. Malungs missvisande titel OCR saknas har korrigerats efter färdig extraktion.

### Dental: bytekorruption och separata källexporter

[Rapport](../bim-data/reports/dental-mep-recovery.json): 655 360 NUL-byte i det ursprungliga hashverifierade MEP-originalet, mellan byteoffset 7 340 032 och 7 995 391. Originalet är oförändrat och fortsatt underkänt. El/HVAC/Plumbing hämtades som oförändrade exporter från buildingSMART-commit `7ddf57a201f88a0c213d5322b02ed15e94a60a40`, med verifierad storlek/SHA och CC BY 4.0-attribution.

Full konvertering gav **2 384 elobjekt, 3 967 ventilationsobjekt och 6 587 VS-objekt**, utan konverteringsvarningar. IFC2X3-enheter är meter respektive millimeter och appliceras i world-geometri. Stickprovsbounds jämfördes med befintlig A/K; visuell/geodetisk samordning och as-built-kvalitet är inte verifierade. Utgivaren beskriver installationsmodellerna som simulerade konsultmodeller för exempelprojektet.

Tre egna modellversioner är färdigimporterade till befintlig Dental-byggnad; originalens versionshashar matchar källorna. [Modell-/versions-/jobb-ID, bounds och parserproveniens](../bim-data/reports/data-gaps-workspace.json). Det innebär 35 importerade original i samma 19 arbetsytor; den äldre D-060-rapporten med 32 original är historik.

### Verklig DigitalHub-analys genom appens jobbflöde

[Jobbrapport](../bim-data/reports/model-analysis-digitalhub.json): arkitektur + VS, 2 mm tolerans. **1 715 analyserade objekt, 1 728 592 trianglar, 504 mätbara rörsegment av 915 rör-/fittingobjekt**. Motorn gav 840 geometriska skärningar, 31 osäkra ytträffar och en avvikelse mellan deklarerat kopplade portursprung. Detta är observationer, inte 872 verifierade byggfel. Avsiktliga anslutningar/överlapp måste granskas.

Täckningen är uttryckligen ofullständig: åtta fysiska arkitekturobjekt saknas i visningsgenerationen. Fyndlista och rörmätlista är avkortade till 100; totala räknare och flaggor bevaras. 1 025 portrelationer kontrollerades. Flödesriktning, föreskrivet fall, hydraulik och CRS-inpassning är inte verifierade.

Appjobbet succeeded och publicerade **100 pending-förslag**, inga godkända problem eller automatiska problemankare. Källorna binder båda objekten och rätt generation. En ny databasbackup i lokal runtime togs före ändringarna; PostgreSQL-arkivets innehållsförteckning validerades. Denna backup har inte provåterställts till en separat PostgreSQL-databas; de ordinarie återställningstesterna ingår i fullsviten. Original och tidigare generationer bevarades. [Slutlig integritetskontroll](../bim-data/reports/data-gaps-integrity.json) godkände åtta originalhashar, tre mesh-hashar, samtliga fem ursprungliga PDF-generationer och att alla 100 förslag är pending/utan automatisk plats.

### Ej körda prov

Docker/Compose-bygge, full PostgreSQL-testsuite mot separat testdatabas, live-S3, OCR-kvalitetsfacit, visuell federation av Dental, alla 872 DigitalHub-fynd mot projekteringsfacit, full hydraulisk analys och A/B-utvärdering är inte körda. Inga externa AI-anrop behövdes för denna leverans.

## D-095 — Toppfältets vyval

23 oktober 2026: `npm run typecheck`, `npm test` (38/38) och `npm run build` godkända. Bygget rapporterar ignorerade paketdirektiv (`use client`) och chunk över 500 kB. Befintliga `tests/e2e/building-overview.spec.ts`: 7/7 godkända med mockat API och stubbad visare, inklusive 1512/960/390/320 px. Första försöket stoppades före appstart av Chrome-launch/SIGABRT i sandboxen; omkörning med tillåten browserstart godkänd.

Skärmbilder på 1512 och 320 px granskade: vänstra Arbetsyta-texten borta, avdelare mellan vyknapparna och orange kant på vald Byggnadsöversikt. Samma `aria-pressed`-regel gäller Arbetsyta. Proven verifierar layout och befintliga vybyten, inte verklig WebGL/PDF-rendering. Backendtester och full skrivande E2E-svit kördes inte för denna markup-/CSS-ändring. Beslut och krav: [D-095](decisions.md#toppfältets-vyval), [spårning](traceability.md#toppfältets-vyval-d-095).

## D-094 — Trappor och golvföljning

23 oktober 2026. [Beteende](frontend.md#trappor-och-golvföljning-d-094), [beslut](decisions.md#gå-i-trappor-och-följa-golv), [kravspårning](traceability.md#trappor-och-golvföljning-d-094). Ersätter endast D-080:s fasta gånghöjd.

| Kontroll | Faktiskt resultat |
| --- | --- |
| Enhetstester | 38 tester i åtta filer godkända. Fem nya ground.test.ts-prov täcker tio steg upp/ned vid 30/60/120 FPS, ramper, uppåtnormal, höga risers med golv under, dolt/saknat stöd, stora fall samt bounds-index vid stor koordinat. |
| Typkontroll och build | npm run typecheck och npm run build godkända. Befintliga Vite-varningar om use client och stora paket kvarstår. |
| Gånglägets browserregression | walk-mode.spec.ts: åtta godkända, två uttryckligt gated realmodellprov överhoppade. Riktig WebGL med syntetiska modeller; upp/ned för tio triangulerade trappsteg, ögonhöjd 1,65 m, kartans annan-höjd-status och inga problemankare. Även befintlig snapshot/felåterställning, fokus/key-up, dold flik, källkamera, snitt, två fingrar och låg layout godkända. |
| Review | Oberoende reviewer godkände slutkoden. Downward-only-fel med hög trappkant och golv under åtgärdat med horisontellt triangelprov och regression för 0,5/2,5 m hinder. |
| Diff | git diff --check godkänd. |

Browserproven använder Vite-harness utan skrivning till arbetsytans backend. Skärmbilden av den syntetiska övre avsatsen granskad; kartan visar startvåningen med tydlig annan-höjd-text. Detta är funktionella syntetiska prov, inte godkännande av verkliga kundtrappor eller stora modellers gångprestanda. Stora kandidatmesh kan ge många triangelprov. Ingen generell kroppskollision eller gravitation. Backendprov/full PDF-svit och gated DigitalHub/Sixty5 kördes inte om för denna frontendändring.

## D-095 — Index för alla aktiva underlag

23 oktober 2026. Samtliga **29 aktuella, oarkiverade IFC-modeller och sex PDF-versioner** är indexerade med aktuella flöden. 22 äldre modeller fick nya semantiska generationer; sju var redan indexerade. Stenhamraskolans PDF fick ny text-/OCR-parsergeneration; övriga fem hade redan aktuell OCR-generation. Ingen ny geometrikonvertering behövdes.

- Varje modellantal jämfördes med `IfcProduct` i sitt hashverifierade original och mot den levande lokala sökendpointen med `limit=1`. **241 101 versionsbundna produkter** totalt; alla 29 kontroller godkända. Detta är inte ett deduplicerat fysiskt byggnadsantal.
- Varje uppdaterad modells gamla/nya generation jämfördes: samma renderingsobjekt, meshväg och meshhash. Tidigare generationer, filversioner och original bevarade.
- Alla sex PDF-källor har aktuell `pymupdf-text-ocr-v2`, ready-generation och verifierad textträff via sök-API. **20/20 sidor har text**, varav 16 OCR-sidor. Originalhashar kontrollerade.
- Sex modeller har totalt 3 460 egenskaps-/extraktionsvarningar: Dental ventilation 38, arkitektur 94, konstruktion 1 och VS 3 283; Sixty5 konstruktion 42; Duplex installationer 2. Produktinventeringen är komplett för antal; varningarna kvarstår som begränsningar för egenskapsfilter/summor. Ingen saknad semantik uppfinns.

[Inventering](../bim-data/reports/all-index-inventory.json), [modelluppdatering](../bim-data/reports/all-model-index-update.json), [PDF-uppdatering](../bim-data/reports/all-pdf-index-update.json), [slutkontroll](../bim-data/reports/all-index-verification.json). Inga AI-anrop eller nya chattmeddelanden skapades. Kod-/apptsuiten kördes inte om för dataåtgärden; verkliga original-/historik-/API-kontroller ovan kördes. Omfattningen gäller importerade aktuella underlag, inte arkiverad historik eller ännu oimporterade råfiler.

## D-100 — Automatisk fyndplacering

23 oktober 2026. Backend: `pytest -q tests` gav **193 godkända, 1 överhoppat**; native OCR-provet kräver swe+eng-språkdata. Riktad modellanalys/jobbsuit: **31 godkända**. Frontend: **38 godkända** enhetstester, typkontroll och produktionsbygge godkända. Befintliga beroendevarningar om use-client, stora chunks och Python-deprecations kvarstår. PostgreSQL-fullsviten och hela browser-sviten kördes inte i denna ändring.

`model-analysis.spec.ts`: **3 godkända** på separat Vite-port 5189 utan HMR, resultat i `/private/tmp/bim-placement-e2e-final`. Prov täcker godkännande, äldre analysplats, exakt gammal generation trots ny aktuell generation, 20 mm objekt, synlig markör med beräknad skärmposition inom canvas och rätt objektfokus. Första nya testfixturen hade metadata efter objects-arrayen och rättades till konverterarens strömformat. Ett omprov mot den delade utvecklingsservern stördes av samtidiga omladdningar/resultatkatalogskrivningar; isolerad server och separat resultatkatalog gav slutligt godkänt resultat.

Lokala backendservern startades om via befintligt startskript. Läsande kontroll av DigitalHub blockerade alla skrivande API-anrop. De två redan godkända fynden har fortsatt sparad `location=null`, men rätt `analysisLocation` från sina ursprungsförslag i generation `043204c0-555f-4c8a-bc02-2f6ccea1c160`. Portfyndet fokuserar `37fQjlRFnBxAG9S0ji8Dss`, skärningsfyndet `1UpJeJrVD4fuuztpHsZjwb`. Båda mätpunkterna jämfördes med dessa objekts faktiska mesh-bounds. Browsern visade rätt valda GUID, synliga röda markörer inom canvas och inga pageerrors. Skärmbilder granskade: `/private/tmp/bim-real-placement-0.png` och `/private/tmp/bim-real-placement-1.png`. Manuella problem och historiska snapshotar skrevs inte om.

Ett 21,5 mm rörsegment motiverade minsta fokusomfång 0,5 m för kamera utan sparad vy. Markörpunkten ändras inte. Detta verifierar de två befintliga fyndens placering; det fastställer inte att fynden är projekteringsfel eller att alla verkliga modeller är samordnade. `git diff --check` och lokala dokumentlänkar godkända.


## D-103 — Rapportanalysens täckning

23 oktober 2026. Isolerade syntetiska data; ingen ändring av verkliga underlag och inga externa AI-anrop.

- `tests/test_report_coverage.py tests/test_intelligence.py`: **17 godkända** efter slutlig backendändring. Faktiskt skickad text jämförs med kvittot: 42 block över två dokument, 1 800-teckengräns, helt utelämnad senare fil, textsaknad sida/OCR, noll fynd, fryst generation efter omindexering, okänd äldre metadata, lokal fyndgräns, providerfel och avbrott. Citat i bortklippt text och ofullständigt leverantörssvar avvisas.
- Frontend: **64 godkända tester i 13 filer**, varav **10 rapporttester**. Slutlig typkontroll godkänd. Ett tidigare typkontrollförsök träffade samtidiga ModelViewport-ändringar (`TS2454`, loadedId/errorId); senare kontroll passerade utan ändring av dessa filer i rapportuppdraget.
- `tests/e2e/report-analysis.spec.ts`: **1 godkänt browserprov** med mockat API och visare. Gränser före start, kvitto utan fynd, exakt AI-utdrag, bortfallsförhandsvisning, OCR-lucka, mobilbredd 390 px och sparad revision A trots aktuell B kontrollerade. Detta är inget prov av extern AI eller verklig PDF-rendering.
- Backendens fullsvit: **226 godkända, 1 överhoppat, 1 fel**. Felet gäller `test_chat_recovery.py::test_hard_process_exit_preserves_partial_answer_and_restart_can_retry`: testets routeinventering får `AttributeError: '_IncludedRouter' object has no attribute 'path'` i en barnprocess. Filen tillhör samtidiga chattändringar och ändrades inte av rapportuppdraget. Fullsviten är därför inte helt godkänd.
- Ett första utökat testkommando angav den obefintliga `tests/test_worker.py` och körde inga tester; det ersattes av fullsviten ovan. Befintliga MuPDF/Swig-varningar kvarstår.
- Ingen PostgreSQL-körning, verklig leverantörsgranskning eller driftsättning. AI-längdgränsen kvarstår uttryckligen; full indexerad texttäckning garanterar inte fullständig extraktion eller att alla fel hittats.
- Slutligt produktionsbygge godkänt; befintliga `use client`-/chunkstorleksvarningar kvarstår. `git diff --check`, tio D-103-dokumentationslänkar och beslutets unika ID kontrollerade.


## D-106 — Hela rapporter i delar

23 oktober 2026. D-103:s tidigare totalgräns ersatt i koden; äldre körprotokoll ovan beskriver dåvarande implementation.

- Backend `test_intelligence.py test_report_coverage.py`: **26 godkända** efter slutändring. Alla block och tecken når modellen även efter gamla 40/1800-gränsen; en 5 000-teckensträng rekonstrueras exakt ur segment med 200 teckens överlapp. Prov av fynd i senare del, fler än 50 fynd totalt, rätt batchlokalt källindex/citat, högst tre samtidiga anrop, progress i anropartråden, stoppad schemaläggning efter avbrott, deterministisk deduplicering och bevarade skilda fynd. Misslyckad del publicerar inget; retry efter omindexering använder fryst generation. HTTP-prov säkrar lätta arbetsyte-/jobblistesvar och oförändrat fullständigt jobb-GET.
- Backend `test_workspace.py test_worker_recovery.py`: **35 godkända** för arbetsyta, beständiga jobb, publicering/återförsök och workerhälsa. Körningen slutfördes före den sista serialiseringsändringen; den ändringen täcks av HTTP-provet ovan.
- Frontendens fulla enhetssvit: **69 godkända i 13 filer** efter slutlig detaljhämtning och testuppdatering (15 rapporttester). Typkontroll och produktionsbygge godkända. Befintliga `use client`-/chunkstorleksvarningar kvarstår.
- Inga externa AI-anrop, ingen PostgreSQL-körning, ingen full backend-/browserregression eller driftsättning i denna uppföljning. Leverantörstester använder kontrollerade svar; faktisk kostnad, hastighet och granskningskvalitet på långa verkliga rapporter är inte mätta. Delarna granskas separat utan helrapportssyntes.
- `tests/e2e/report-analysis.spec.ts`: **2 godkända browserprov** med mockade API-/visarsvar. Senare block, full text över 1 800 tecken, delstatus/fel, äldre kvitto, fryst revision och mobilbredd verifierade. Detalj-GET sker först efter klick; ett 503-fel visar nytt försök; lyckad hämtning cachas genom nästa arbetsyteuppdatering utan nytt GET. Ett tidigt försök fick trace-ENOENT i delad `test-results`; isolerade artefaktrötter gav gröna omprov. Egen devserver stoppad.
- `git diff --check`, fem D-106-dokumentationslänkar och unikt besluts-ID godkända.

## D-113 — Rensad standardkonfiguration

23 oktober 2026: `docker compose --file bim-main/compose.yaml config --quiet` godkänd utan daemonstart. Statisk kontroll godkänd: inga `AWS_`-/`WORKSPACE_S3_`-rader i Compose eller `.env.workspace.example`; timeout, uppladdningsgräns, worker-/devflaggor, delad API-/workermiljö och båda monteringarna av `workspace-data:/data` finns kvar. Dockerfile, `.dockerignore` och `railway.toml` finns kvar.

Endast standardkonfiguration och dokumentation ändras. Backend-/frontendtester, containerbygge/start och S3-anrop har inte körts. Den tidigare ändrade Compose-hälsokontrollens port 5173 lämnas orörd; API:s Docker-standard är 8000, så lyckad konfigurationsvalidering bevisar inte fungerande containerstart. [Beslut](decisions.md#rensad-standardkonfiguration), [drift](development.md#rensad-standardkonfiguration-d-113).
