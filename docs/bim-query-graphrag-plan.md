# BIM-frågor och GraphRAG, D-118

23 oktober 2026. Förundersökning med tre subagenter; användaren valde **förundersökning och konkret byggplan**. Ingen appkod, driftkonfiguration eller indexering ändras. Etapperna nedan är förslag, inte implementerad funktion.

## Aktuell rättning, D-152

26 oktober 2026: [RAG-fortsättningen](backend.md#rag-vid-obesvarad-modellfråga-d-152) tar bort stoppet före AI för okända antalfrågor. Befintlig lexikal PDF-/IFC-/anteckningssökning och fryst bild används; inget statiskt exempel på enklare frågor visas. Detta genomför inte P0–P4 eller en separat grafdatabas. Nedanstående reproduktion och D-139-bedömning beskriver läget före D-152.

## Bedömning

### Separat bedömning efter U05, D-139

26 oktober 2026: [U05-rättningen](backend.md#chattrouting-d-139) löser dubblering och tappade text-/bilddelar i befintlig routing. Den gör inte ”delar i elmodellen” till ett definierat komponentantal. Originalfrasen och ”Hur många objekt finns i elmodellen?” ger fortsatt `unsupported` med `value=None`.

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

1. [structured_search.py](../bim-main/backend/workspace/retrieval/structured.py), `infer_query`: liten substantivtabell och helmatchning; saknar fri ordföljd och disciplinurval.
2. [search.py](../bim-main/backend/workspace/retrieval/search.py), `rank_frozen`: okänd antalfråga blir ett beräkningsresultat med `unsupported`. `freeze_scope` kopierar inte dokumentets `discipline`.
3. [api/chat.py](../bim-main/backend/workspace/api/chat.py), `generate`: beräkningsresultatet besvaras före AI-grenen. Bilden finns bland källorna men skickas inte till modellen i denna väg. Därav endast bildkälla och etiketten Modellberäkning.
4. [visualContext.ts](../bim-main/frontend/src/workspace/utils/visualContext.ts), `objectRefForQuestion`: separat språkregel kan behålla ett tidigare klickat objekt för samma fråga. Skärmbilden bevisar inte att ett sådant objekt var valt.

Tomma listpunkter i inklistrad text har inte reproducerats. ChatPanel har text/fallback för varje underlagsrad; skärmbilden visar hopfällda detaljer. Kontrollera i browser före eventuell UI-fix.

## Kontrollerat original och betydelsen av ”delar”

`Clinic_Electrical.ifc`, buildingSMART-revision `7ddf57a201f88a0c213d5322b02ed15e94a60a40`, öppnades direkt med IfcOpenShell. SHA-256: `70c436de1f1e8a860acfba61b68da1c9243d18dcbbddb98b88b550a642d95d32`.

| Inventering | Antal |
| --- | ---: |
| IfcElement, inklusive 29 generiska IfcBuildingElementProxy | 2 118 |
| IfcSpace | 266 |
| IfcSite + IfcBuilding + IfcBuildingStorey | 5 |
| Alla IfcProduct | 2 389 |

Detta är antal poster i originalet, inte verifierat antal fysiska elinstallationer. Nuvarande generella objekträkning omfattar IfcProduct. Föreslagen etikett för `delar/komponenter`: **modellkomponenter (IfcElement)**, med definition och faktiskt filurval synligt. Proxyobjekt kan behöva separat klassificering vid en mer specifik fråga om elutrustning. [Originalets proveniens och klasser](../bim-data/reports/dental-mep-recovery.json), [tidigare index/API-kontroll](../bim-data/reports/all-index-verification.json).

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

- Spara separat facit från IFC-original, källhashar och revisions-ID. Utgå från Dental El/V/VS, därefter minst en annan byggnad. Återanvänd [testplanen för sammanhörande underlag](cross-document-test-plan.md).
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
- Kör riktade backendprov, frontendtest/typkontroll/bygge och isolerat browserprov enligt [utvecklingsguiden](development.md). Prov måste täcka tomt urval, flera discipliner, gammalt klickat objekt, flera generationer, felaktig plan, providerfel, blandad fråga och separat bild-/beräkningsurval.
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
