# Gotchas

**Ärenden, D-072:** rapporterade/sparade problem kan nu listas utan ordmatchning via listfråga eller Visa rapporterade problem. Ärenden i är ett separat, synligt scope; objektfilter och explicit tom fillista begränsar fortfarande. Avstängda Anteckningar stoppar listning; uttryckligt Valt problem är separat kontext. AI-text buffras för källnummerkontroll; ogiltiga nummer ger lokala utdrag, inte ett godkänt AI-svar. Det kontrollerar referensernas identitet, inte varje påståendes sanningshalt. [Kontrakt](data-and-api.md#ärendelista-och-källkontroll-d-072).

För sökning och föreslagna BIM-RAG-ändringar, se även [analysens kodinventering](bim-rag-analysis.md#nuvarande-implementation-och-konkreta-gap).

**Workspace och RAG:** `WORKSPACE_AI_MODE=openai` aktiverar svarsgenerering. D-059:s `retrieve` ordmatchar PDF-text och befintlig modellmetadata; det är inte hybrid-/vektorsökning. Modellcitationer har `kind:model` och exakt modellrevision, aldrig en påhittad PDF-sida. Modellsökningen täcker endast konverterade manifestobjekt; ett IFC-våningsantal är inte en deduplicerad summa för hela byggnaden. D-038:s bredare [BIM-RAG-förslag](bim-rag-analysis.md#föreslagen-datakedja) återstår.

**AI-konfiguration, D-069:** startscriptet tvingar inte längre `sources`. Processmiljön vinner över `bim-main/.env`; backendens standard är fortsatt `sources`. Nyckel ensam aktiverar inte AI, och `.env` läses först vid processstart. Se [konfiguration och omstart](development.md#konfiguration). `capabilities.aiMode=openai` intygar inte att leverantörsanrop lyckas.

**Rörfrågor, D-070:** vanliga svenska frågeord filtreras; gemener `du` matchar inte längre sanitetsobjektens `DU`-egenskap. Explicit versalt `DU` bevaras som teknisk sökning. Utvalda rörformer matchar även `IfcPipeSegment`/`IfcPipeFitting`; övriga synonymer/IFC-relationer kräver fortsatt sökarbete. Högst sex träffar är inget fullständigt objektinventarium.

**Anteckningar:** schema 2 bevarar problem-/annotationssnapshotar separat från aktuell `Entity`. Bilageändring höjer även problemrevision; klienten behöver läsa ny head före nästa sparning. Aktuell sökning tar aldrig borttagna heads; gamla källor öppnar sparad revision och dåvarande bilagor. Migrationsbaslinjen är känt tillstånd vid uppgradering, inte rekonstruerad äldre historik. Full tidslinje/revisionsdiff återstår i B3.

**Modellkällor och schema:** både chatt och problem accepterar generationsbundna modellkällor. Manifest/artefakt och nya modellplatser binder generation, även vid omkonvertering av samma filversion. Äldre modellcitation utan generation öppnar sparat utdrag/original med okänd konverteringsgeneration. Schema 1 kräver explicit uppgradering; backup inkluderar historiska generationer och snapshotbilagor. [Uppgraderingsordning](development.md#uppgradering-till-schema-2).

**Sökurval och samtal:** objektref begränsar till valt objekt och uttryckliga länkar. Anteckningar har eget linked/project-urval; endast projektscope inkluderar Ej placerade. Explicit tom fillista breddas aldrig. Tidigare assistentutdrag skickas inte in i nytt AI-svar eftersom deras källor/nummer kan tillhöra ett annat scope. Tidigare användarfrågor och full läsbar historik bevaras. PDF utan text och filbilagor blir inte sökbara genom anteckningssökningen.

**Chatturval:** Aktiv flik, öppna flikar och allt projektinnehåll är olika urval. Ett påbörjat utkast behåller exakta revisioner vid flikbyte. Manuellt val styr tills användaren återväljer automatik; tomt eget urval får inte tyst bli hela projektet. Modellkällklick rensar tidigare geometriskt platsval/bild och visar källans exakta modellrevision. Källans bounds-centrum är ingen ny verifierad ytträff för ett problem.

Aktuellt för den nya arbetsytan. Äldre `backend/main.py` har fortfarande filnamnsbaserad lagring och utbytbara index; starta `workspace.main:app` enligt [utveckling](development.md).

| Fälla | Konsekvens och hantering |
| --- | --- |
| Källutdrag är inte ett AI-svar. | Lokalt standardläge är lexikalt och märks Källutdrag. Semantisk sökning, OCR och skannad ritningsförståelse är inte verifierade. |
| Chatten ser inte den öppna 3D-vyn. | AI-chatten får textfrågan och frysta källutdrag, ingen skärmbild eller modellgeometri. Rörantal/objektmetadata bevisar inte kollision, lutning eller felkoppling; sådana fel kräver eget underlag/analys. |
| Filstatus, indexstatus och aktuell revision är skilda. | En felaktig ny fil kan finnas som misslyckad revision samtidigt som tidigare färdig version fortsätter vara aktuell. Retry återanvänder källversion men skapar ny generation. |
| Omindexering får inte radera gamla chunks. | Sparade citations binder generation/chunk/version/sida. Behåll gamla generationer och blobbar vid städning/backup. |
| PDF UserUnit, CropBox och rotation påverkar olika transformsteg. | Läs serverns fulla matris från minnesdokument med rotation noll. Applicera inte UserUnit två gånger. Alla ritverktyg använder oroterad sidrymd. |
| Ny kalibrering gör gamla mått inaktuella. | Tidigare värden behåller sin kalibreringsrevision och markeras för omräkning. Modellförslag behåller den skala som frystes när jobbet skapades. |
| Byggnadens plan-ID är inte automatiskt IFC:s vånings-GUID. | Modellens egen våningsväljare används när en uttrycklig ID-match saknas. Ingen gissad planmappning. |
| IFC koordinatsystem kan skilja mellan discipliner. | World placements/meter bevaras utan individuell centrering. MapConversion/CRS och extern inpassning behöver särskilt prov; samläsning garanterar inte geodetisk överensstämmelse. |
| Rendering och exakt ytträff är skilda frågor. | SDK:s valt objekt förfinas mot verkliga trianglar. Ingen säker geometrisk träff innebär ingen ny problemplats. Testa riktiga små/avlägsna objekt och snitt. |
| En ritning bevisar inte en fullständig BIM-modell. | Vektorspår kan innehålla måttlinjer. Föreslagen höjd/bredd/segment måste granskas; dolda installationer genereras inte som fakta. Förslagsversioner är preliminära. |
| En sparad modellplats binder exakt revision och kamera. | Byt inte till senaste modellrevision vid återöppning. Ett modellproblem blir inte en PDF-position utan verifierad inpassning. |
| Anteckningsöversiktens plan är objektmetadata, inte punktens höjd. | Använd ankarets objektvåning och manifest; okänd våning visas i Alla men utesluts från ett visst plan. Disciplin hör till modellrevisionens ägande modell. Dolda objekt och andra revisioner får inga bubblor. PDF-annotationer är ett separat lager. D-052. |
| En rullad bubbla kan lämna synlig yta medan dess modellpin finns kvar. | Rita ledlinje endast mellan en synlig pin och helt synlig bubbla. Uppdatera vid kamera, scroll och storleksändring; spara inte dessa skärmkoordinater som modellplats. D-052. |
| Objektlistans öppning flyttar bubblor utan att kameran eller viewportmåtten ändras. | D-055 håller anteckningar bredvid listan, med separat smal layout och objektrullning ovanför anteckningsfiltren. Bevara `objectsOpen`-kopplingen till linjeeffekten: `ResizeObserver` upptäcker inte en ren positionsändring. Prova öppning/stängning, klick och nya linjeändpunkter utan kamerarörelse. |
| Ledlinjerna ligger bakom canvasen, inte i modellens 3D-djup. | D-054 använder SVG under transparent WebGL. Täckande modellpixlar skymmer linjen; en opak canvasbakgrund skulle dölja hela linjen. Bevara portalens lagerordning och prova med verklig modellrendering. |
| Gemensam Underlag-rubrik slår inte ihop datatyperna. | D-054 visar källor och bilagor tillsammans. Behåll dokumentets exakta version/sida, bilagans fil-/versionslänk och respektive sparväg; en bildminiatyr ersätter inte länken. |
| Gamla kvittenser kan komma efter nya ändringar. | Behåll klientens nya utkast och använd serverns entityRevision. Ett 409 kräver att aktuell data hämtas; idempotensnycklar får inte återanvändas för annan payload. |
| HTTP-abort är inte beständigt stopp. | Använd cancel-endpoint. Terminalt meddelande/jobb får inte återöppnas av sen worker/token. Lease och claim-token kontrolleras vid publicering. |
| SQLite ignorerar FOR UPDATE. | Lokala kö-/beslutslås använder skrivlås; delad drift använder PostgreSQL. Testerna kör båda databaserna men stora skrivlaster är inte prestandamätta. |
| S3 utan gemensam databas räcker inte. | API och worker delar databas och prefix/bucket. Filcachen kan vara separat. Orefererade blobbar kan bli kvar efter rollback; inget automatiskt destruktivt städjobb infördes. |
| Lokal subprocess har tidsgräns men ingen minneskvot. | Compose begränsar hela worker. Kör stora/okända IFC-filer i resursbegränsad worker och mät minne/tid. |
| SITE_PASSWORD är gemensam åtkomst. | Ingen person-/organisations-RBAC eller säker användarisolering. Lokal testserver är bunden till loopback. Extern drift kräver separat driftgranskning. |
| Demo och testbyggnader är syntetiska. | Demo kräver explicit devflag och är märkt. Behandla inte exempelobjekt som kundens modell. |
| Dockerfilen är ingen bevisad driftsättning. | Daemon saknades vid verifieringen. Kontrollera containerbygge, TLS/cookies/SSE, volymer och restore i målmiljön. |
| Legacyimport återställer inte förlorad historia. | Inventera read-only och kopiera till separat workspace. Saknade original redovisas; gamla embeddings återanvänds inte. |
| Modellvisaren lazy-laddas. | Vänta på färdig geometri/PDF före godkännande. Ett grönt Vitebygge bevisar inte WebGL eller PDF-koordinater. |

Verifieringsstatus och återstående kvalitetsprov finns i [protokollet](verification.md), beslut i [loggen](decisions.md).

Native ONNX/MuPDF kan fastna vid processavslut efter färdigt resultat. Konverteringsbarnet stänger filer, fsync:ar resultat och avslutar uttryckligen; lägg inte nödvändig commit-/filhantering i dess atexit-hook. Se D-048.

Flytande dockor (D-049) ska positioneras mot visaren, inte fönstret eller PDF-sidan. Lägg inte tillbaka aktiva verktygsfält i dokumentflödet: det kan flytta ritningen under kalibreringsdrag. Biblioteket är infällt som ny standard; browserflöden som behöver det måste öppna det uttryckligen.

**Verkliga data (D-053):** hämtad fil och matchad källhash betyder inte läsbar IFC. Dental Clinic MEP har reproducerat parserfel. SKR:s ritningar har vektorkonturer utan sökbar text; Malung-Sälens OVK är raster. [Datakitets luckor](../bim-data/docs/data-gaps.md) beskriver även millimeter-/meterfel i referenssvar, LTU:s namn-/materialkonflikter, stora filer över uppladdningsgränsen och saknade riktiga revisions-/skadepar. Indexera aldrig frågor eller facit som sökkällor för A/B-testet. Datakitets objektindex är inte redan inkopplad BIM-retrieval i appen.


D-056:s valda tråd behöver ett synligt Kommentar-kort med matchande issue-id. Enbart urvals-ID räcker inte: redigeraren och andra flikar är inga mål. Bevara återställning av vänsterbubblan när kortet stängs och räkna om övriga linjer när listans innehåll flyttas.

**Demostädning och verklig import (D-060):** vanlig migrering ska inte anropa seed_demo=True; parametern är explicit för testfixturer. Rensningsskriptet använder verifierade testnamn/ID och backup, inte ett generellt databastömmande. Arkitektur visas först; en importerad disciplin kan vara avstängd i biblioteket utan att saknas. LTU är fristående objekt och har separata arbetsytor. Modellens ready-status kan innehålla form-/CRS-varningar; kontrollera appaudit innan geometrin används som facit.

**Iteratorplacering (D-060):** local geometry återanvänder representationer. Tillämpa `get_shape_matrix` på varje instans, sedan Y-up; både vertikaler och matrisens translation är redan meter. Applicera inte millimeterskalan två gånger. Prov med delad geometri, 90° rotation och miljonmeters-offset jämförs mot separat world-coords-konvertering. Exkludera inte öppningar/rum tyst med iteratorns standardurval; det explicita urvalet är alla representerade IfcProduct.


D-057 ersätter tidigare bakre trådlager: även översiktens trådar ska vara sammanhängande över canvasen. Listan ligger till höger och följer öppet detaljkort vertikalt. På smal vy döljs listan medan detaljkortet är öppet; stängning måste återställa alla matchande problem.
