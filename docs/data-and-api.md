# Data och API: workspace

## LlamaIndex för chatt, D-162

`MessageInput.focusRef` har samma versions-/generations-/objektidentitet som `ObjectRef`, men behåller hela uttryckligt valt fil- och anteckningsscope. Referensen måste finnas i en vald modellgeneration; utelämnad generation binds vid frysningen. `focusRef` får inte kombineras med `objectRef` eller `visualContextId`. Äldre `objectRef` fortsätter vara ett strikt filter, även vid retry. `SearchInput` och objektgransknings-API får inget nytt fokusfält. Explicit tomt filurval breddas aldrig.

För vanlig AI-RAG fryses filer, generationer och anteckningsrevisioner före commit; planeringen startar därefter utan att frysa om. Planen har ursprungsfrågan plus högst tre textutökningar och högst fyra validerade `StructuredQuery`. Grafstarter och filter kontrolleras mot just snapshotens katalog. Ingen fri SQL/Cypher eller egen scopeändring tillåts. Explicit `structuredQuery`, kompletta deterministiska svar och återspelade requests anropar inte planeraren.

`searchScope.retrievalPlan` sparar utförbara text- och strukturerade frågor. Kontextens `searchCoverage` anger `queryKind:context`, `retrievalEngine:llamaindex`, `fusion:normalized-score`, planerardiagnostik, planerade beräkningsresultat, arbetsgränser och faktiskt källbortfall. `complete:false` betyder att rankade belägg inte intygar fullständighet. Tidigare beräkningsdiagnostik behålls; D-152:s äldre `rag`-beskrivning nedan är inte slutkontextens nya queryKind. Grafbevis binder fortfarande version/generation/kantväg och OCR-källor behåller sidproveniens.

Källkontexten har standardbudget 16 000 `cl100k_base`-token (`WORKSPACE_CHAT_CONTEXT_TOKENS`, 1 024–64 000) och normalt högst 80 källor. Låsta verktygsbelägg kan överskrida antalsgränsen. Tokenbudgeten omfattar belägg, kompakt täckning, verktygssvar och valt problem, men inte full systemprompt, historik eller genererat svar. Sammansatt chattcoverage anger `tokenBasis:rendered-evidence-and-coverage`; retrieverns interna källbudget anger `serialized-sources`. Om låsta belägg inte ryms avbryts svaret med fel; bevis klipps inte bort bakom redan numrerade hänvisningar.

Citations-event, sparat meddelande och replay använder samma slutliga källista och scope. Cancel-/terminalskydd hindrar sen publicering. Telemetrin skiljer `planning_usage` från slutgenereringens `usage` och kostnad; slutkostnaden är inte total kostnad för båda anropen. Ingen ny tabell/migrering, embeddingtjänst, LlamaParse eller grafdatabas tillkommer. [Kanoniskt kontrakt](../graphdatabase.md#llamaindex-för-chatt-d-162), [verifiering](verification.md#d-162--llamaindex-för-chatt).

## IFC-relationsgraf, D-161

Sök- och meddelande-API accepterar `structuredQuery.graph` tillsammans med `objectTypes` och valfri `aggregate:{operation:"count"}`. Utelämnad aggregate listar slutnoder. Exempel:

```json
{"structuredQuery":{"graph":{"startRef":{"versionId":"VERSION","indexGenerationId":"GENERATION","objectId":"WALL_GUID"},"steps":[{"kind":"voids","direction":"out"},{"kind":"fills","direction":"out"}]},"objectTypes":["IfcWindow","IfcWindowStandardCase"],"aggregate":{"operation":"count"}}}
```

Startgeneration krävs. Steg: 1–4, direction `out` eller `in`. Tillåtna kind: containedIn, aggregatedIn, nestedIn, referencedIn, type, group, material, voids, fills, portOf, connectedTo, boundsSpace. Egenskaps-/vånings-/äldre relationsfilter och summa kombineras inte med grafplanen (422). Explicit tomt filurval breddas inte. Främmande/konflikterande urval avvisas; okänd seed ger 404, tvetydig seed 422. Ett samtidigt objectRef måste ange samma start.

Grafnoder har id, ifcId, globalId, name, type och för entydiga produkter objectId. Kanter har id, kind, sourceId, targetId, origin=ifc samt sourceRelation med ifcId/globalId/type; IFC4-nesting bevarar ordinal. Grafens coverage redovisar varje familjs status/relationCount/edgeCount. Typ-, grupp- och materialmål är egna noder; associerat materialset/usage bevaras som mål, ingen full lagerextraktion utlovas.

Resultatkällor har `graphNodeId` och `graphPath` med exakt version/generation och kanter. Icke-produktmål får modellkälla utan falskt objectId och renderable=false. Coverage har paths, complete, workLimitReached, traversedEdges och matchedCount. `truncated` avser källistan; count beräknas före den. Ofullständigt underlag ger calculation.value=null även om några slutnoder hittats. Sparade chattkällor, sökscope och täckning bevarar kedjan för replay.

Grafplaner avvisas av objektgransknings-API tills det kan representera även kontextnoder; grafresultatens granskningsknapp visas inte. Ingen ny tabell eller migrering. [Drift/uppgradering](development.md#ifc-relationsgraf-d-161), [verifiering](verification.md#d-161--ifc-relationsgraf).

## Chatt utan screenshot, D-153

Nya frågor från klienten skapar inte visual-context och skickar inget visualContextId. Fil-/objekturval, serverns frysta generationer och täckningsuppgifter består. API-fälten, äldre meddelanden, bildkällornas GET och retry av äldre bildsvar behåller sitt kontrakt; inga blobs raderas. [Aktuellt beteende](visual-chat.md#chatt-utan-screenshot-d-153).

## RAG i chatten, D-152

En implicit beräkning med value=null ersätts i chattens svarsväg av källsökning. Message.calculation blir null, mode blir openai och searchCoverage får queryKind=rag samt calculationFallback med den misslyckade beräkningens frysta diagnostik. I blandade frågor är queryKind fortsatt mixed; toolResults bevarar varje beräkningsutfall medan endast lyckade beräkningssvar visas direkt.

Vanlig chatt utan träffar gör nu AI-anrop med tom källista och faktisk söktäckning. Inga källnummer får uppfinnas. Provider-/konfigurationsfel ger failed; ogiltiga hänvisningar ger fortsatt sources/fallback. API-/SSE-format, validerat fil-/objekturval, generationsbindning, cancel och request-replay består. Explicit structuredQuery samt /search utan AI behåller sina deterministiska kontrakt. Äldre sparade svar skrivs inte om. Ingen migration krävs. [Beteende](backend.md#rag-vid-obesvarad-modellfråga-d-152).

## Lokal sändkö och modellgenerationer, D-147–D-148

`issueOutbox.ts` lagrar fryst `IssueDraft`, `File`-bilagor, stabila request-ID:n, kvitterad serverpost och tillstånd i IndexedDB. Befintliga create/upload/get-endpoints och deras deduplicering återanvänds. Redigering ligger fortsatt utanför kön. `Location.modelGenerations` binder version → generation för hela sparade modellvyn; backend validerar byggnad, ägande och ankargeneration. Ingen tabellmigration. [Detaljer, felvägar och äldre data](dalux-improvements.md).

## Ärendets återkontroller, D-146

`POST /api/v1/issues/{issue_id}/rechecks` köar en modellanalys med aktuella, färdiga revisioner av ursprungsfyndets modeller och ursprungliga parametrar. 202 ger vanligt jobb och trace-ID; 409 betyder saknad spårbar analys eller aktuellt underlag. Anropet är en ny kontroll varje gång; retry av ett felande jobb använder befintlig jobbroute och samma frysta urval.

`jobs.queue_job` fryser `payload.recheckTargets` även för ordinarie modellanalys och chattens geometrikontroll. Målen innehåller issue-ID, baseline-jobb, fyndnyckel, ursprungsfynd och kontrollkontrakt. `analysis/model_jobs` publicerar `result.issueRechecks` under samma lease och transaktion som resultat/förslag. Varje jämförelse har status, label, reason, aktuella exakta modellkällor och fynd/mått. Parkontroller finns även i `result.analysis.rechecks`. Identiska följdfynd kopplas till befintliga ärenden och skapar inga nya förslag.

Ärende-GET, listning och workspace ger ett läsberäknat `recheck` eller null: status/label/reason, `canRecheck`, `currentVersions` och tidsordnad `history`. Historiken inkluderar baslinje, jobb-ID, skapandetid, jobbstatus, frysta sourceSnapshots, källor och mått. Fel/avbrott och väntan har uttrycklig orsak. Sammanfattningen jämför senast beställda körnings underlag mot aktuella modellpekare; historiska belägg behålls oförändrade. Arbetsstatus, ursprunglig plats och EntityRevision ändras inte av kontrollen.

Ingen tabell/migration: Job/Entity/Generation och deras befintliga backup används. Historisk analys används bara när originalförslagets jobb/index går att identifiera. Ingen retroaktiv slutsats från äldre tomma fyndlistor. Historik läses från byggnadens jobb vid ärendeläsning; stora ärende-/jobbmängders latens är inte uppmätt. [Statusregler](model-analysis.md#återkontroll-mellan-modellrevisioner-d-146).

## Objektgranskningar, D-145

Alla routes nedan ligger under `/api/v1/buildings/{building_id}/object-reviews` och kontrollerar byggnadstillhörighet.

| Metod/suffix | Kontrakt |
| --- | --- |
| `POST /` | Fråga, `versionIds`, valfri fullständig `generations`-karta, `objectRef` och explicit `query`. Skapar namnlös snapshot; returnerar metadata och första 100 raderna. Ingen källimit på medlemskapet. |
| `GET /` | ID, namn och datum för namngivna granskningar; hämtar inte stora resultatrader. |
| `GET /{id}?offset=0` | Metadata och högst 100 rader från den sparade träffmängden. |
| `GET /{id}/members` | Alla identiteter: version + generation + objekt. Samma ordning och medlemskap som tabellen. |
| `GET /{id}/objects/{index}` | Egenskaper/relationer för den sparade resultatradens objekt i originalgenerationen. |
| `PATCH /{id}` | `title` och `entityRevision`; namnger granskningen. 409 vid inaktuell revision. Oklara frågor kan inte namnges före tillämpade filter. |

`query` återanvänder strukturerade egenskaps-/relationsfilter och tillför `modelLevels` med exakta version-/generation-/våningsreferenser. Flera val kombineras med ELLER inom typ/våning och OCH mellan egenskapsvillkor. Utelämnat våningsfilter betyder alla; explicit tom `modelLevels` betyder inga. UI tar bort fältet när våningsvalet töms. En gammal fryst generation får inte falla tillbaka till dagens. PDF ingår inte i modellgranskningen; explicit tomt filurval förblir tomt.

`Entity.data` sparar fråga, tillämpad query, scope, filteralternativ, täckning och kompakta rader. Tabell/markeringsmängd räknas inte om vid läsning eller namnändring; filterändring skapar nytt ID. Själva egenskaperna läses från bevarad generation. Ingen ny tabell/migration; namnlösa snapshots bevaras också. `missing` betyder saknat eller entydigt null/blankt indexvärde. Ofullständiga index/extraktionsvarningar märks **Ej avgörbart**; ingen fysisk byggnadsdeduplicering eller automatisk återkontroll införs. [Frontend](frontend.md#gemensamt-objekturval-d-145), [verifiering](verification.md#d-145--gemensamt-objekturval).

## Sparade spår-ID:n, D-142

Nya assistentmeddelanden sparar `traceId` för körningen som skapade svaret. Cacheåterspelning får fortsatt eget `X-Trace-Id`, medan meddelandets ID pekar på originalkörningen. `POST /buildings/{id}/analysis-jobs` ger `traceId` och `X-Trace-Id`; payloadens interna `traceContext` följer med till workern. Jobbets `result.traceId` och `result.traceAttempts` bevaras genom fel/retry/publicering. Varje försök har `attempt`, `trace_id` och, vid fungerande export, `parent_span_id` som identifierar försökets observation. Dessa tillägg kräver ingen databas- eller frontendmigration. [Mätkontrakt](langfuse.md).

## Langfuse, D-115

Chattens SSE-svar har X-Trace-Id, samma slumpade ID som serverns requesttrace och Langfuse-spår. Cacheåterspelning får eget trace utan ny generation. API-payload och databas ändras inte av D-115. [Mått, datagräns och kvalitetspoäng](langfuse.md). Nycklar och poängsättning ligger i backend; ingen ny HTTP-endpoint.

D-114 tillför frysta modell-/PDF-bilder i chatten; se [aktuellt bildkontrakt](visual-chat.md). Äldre beskrivningar av text-only-chatten nedan gäller flödet utan bifogad bild.

## Visningsmanifest, D-102

`GET /api/v1/model-versions/{id}/manifest` accepterar `view=full|viewer`, standard `full`. `viewer` utelämnar `semanticIndex`; mesh-json returnerar dessutom `objects:[]` eftersom geometriströmmen innehåller objekten. XKT behåller objektmetadata. `generationId`, generationsvalidering, bounds, våningar, revisionsidentitet och generationsbunden `artifactUrl` är oförändrade. `artifactPath` skickas aldrig. Okänt view ger 422; gammal sparad generation ersätts aldrig av aktuell. Projektionen sker före djupkopiering utan att ändra beständigt manifest. [Bakgrund](large-models.md).

Databasen gör projektionen före driveravkodning. API-processens begränsade cache återanvänder endast små, frysta ready-mesh-manifest efter samma identitets-/statuskontroller; även artefaktendpointen använder resultatet. Legacyfallback och XKT cachas inte. Standard `full` använder ingen sådan projektion/cache. Första läsning efter processomstart kan fortsatt vara långsam för stora index.

## Modellvåningsurval i sparad vy, D-101

Det befintliga fria `IssueLocation.filters`-objektet behåller `levelId` som sträng. Nya modellvåningsurval använder `levels:` följt av en JSON-array med strängnycklar; varje nyckel kodar `[modelVersionId,indexGenerationId,ifcStoreyId]`. Klienten validerar arrayens typ och binder urvalet till exakt laddad generation. Äldre enkla IFC-ID tolkas mot ankarmodellen. Detta är ett klientägt vyfilter, inte byggnadsregistrets `levelId` eller en serverbekräftad gemensam våning. Inga routes/schema eller äldre sparade poster ändras. Lokala grupppreferenser får inte ersätta ett fryst problemurval. [Frontend och beroenden](frontend.md#modellnavigation-och-våningsurval-d-101).

## Säker sidkoppling för planritningar, D-084

En planritningskoppling gäller exakt `buildingId + documentId + versionId + page` och en eller flera registrerade byggnadsvåningar. Dokumentets `kind` och filövergripande `levelId` ändras inte. Ny filrevision får inga kopplingar automatiskt; tidigare versioners kopplingar förblir historiska. Omindexering av samma originalversion behåller sididentiteten.

`/api/v1/buildings/{buildingId}/documents/{documentId}/versions/{versionId}/plan-pages/{page}`:

| Metod | Kontrakt |
| --- | --- |
| GET | Aktuellt kopplingstillstånd eller `null` om sidan aldrig kopplats. |
| PUT | `{levelIds:[...], confirmed:true, entityRevision:N}`. `N=0` vid första skapande; annars senast lästa revision. Kräver uttrycklig bekräftelse och minst en giltig våning. |
| DELETE | `?entityRevision=N`. Sparar borttaget tillstånd med `confirmed:false`, tom `levelIds` och höjd revision. Raderar inte historiken. |

Svaret innehåller `id, buildingId, documentId, versionId, page, levelIds, confirmed, entityRevision, confirmedAt`. Dokumentens `planPages[]` i workspace innehåller samtliga versioners aktuella kopplingstillstånd, även borttagna heads. UI använder endast bekräftade kopplingar som planritningar och skiljer exakt aktuell version från historiska.

Vid skrivning kontrollerar servern byggnadsägarskap, att dokumentet är en oarkiverad PDF, att revisionen är färdig, sidgräns och existerande sidmetadata samt giltiga vånings-ID:n. Skrivning låser dokumentet och jämför revisionsnumret. Samtidiga första skapanden kan inte ge dubbla kopplingar. Gammal revision eller fördröjd omsändning ger 409; klienten måste läsa aktuellt tillstånd och bekräfta igen. En unik intern nyckel `versionId:page` identifierar kopplingsplatsen, inte en användaroperation.

Lagring återanvänder schema 2: `Entity(kind='planPage')` och oföränderliga `EntityRevision`-snapshotar. Befintligt byggnadsbundet revisions-API läser historiken. Backup/restore omfattar båda tabellerna. Ingen automatisk klassificering, namngissning, IFC-våningskoppling eller ny personbehörighet ingår. [Verifiering](verification.md#d-084--säker-sidkoppling-för-planritningar).

## Strukturerad modellsökning, D-083

`POST /buildings/{id}/search` och `POST /conversations/{id}/messages/stream` accepterar valfritt `structuredQuery`. Befintligt `versionIds`, tomt urval, `objectRef` och exakta generationer gäller fortsatt. Utelämnad query använder avgränsad svensk beräkningsavsikt eller vanlig sökning; explicit `{}` väljer alla indexerade objekt inom scope. Filter kombineras med OCH, flera `objectTypes` med ELLER. Typ-/egenskapsnamn jämförs utan skiftlägeskrav; objekt-, vånings- och relationens target-ID är exakta.

```json
{
  "question": "Summera rörlängd",
  "versionIds": ["vald-modellrevision"],
  "limit": 6,
  "structuredQuery": {
    "objectTypes": ["IfcPipeSegment"],
    "properties": [{"path": "Qto_PipeSegmentBaseQuantities.Length", "operator": "gte", "value": 1000, "unit": "mm"}],
    "aggregate": {"operation": "sum", "propertyPath": "Qto_PipeSegmentBaseQuantities.Length"}
  }
}
```

Övriga filter: `levelId`; `relations:[{kind,targetId?,targetName?,targetType?}]` med `containedIn`, `aggregatedIn`, `type`, `group`, `material`. Egenskapsoperatorer är `eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `exists`; exakta kompletta property paths används. Numeriska trösklar utan enhet avser verifierade SI-värden, aldrig gissade råvärden. Med enhet krävs stödd konvertering och samma dimension. Enhetssymboler skiljer skiftläge, exempelvis `MPa`. Sträng/boolean behåller sin typ; `true` är inte talet 1. Enhet på text/boolean eller `exists` avvisas med 422.

Svar har `scope.structuredQuery`, begränsad `results`, `coverage` och vid beräkning `calculation` samt sökendpointens `calculationAnswer`. `calculation` innehåller operation, status, value, unit, matchedCount, includedCount, missingCount, incompatibleCount, ambiguousCount, fryst scope och per-fil-täckning. Status skiljer `complete`, `partial`, `unsupported`, `empty-scope`, `no-models`. `complete` avser indexets valda modellobjekt och stödda filter, aldrig verklig fysisk byggnad. Källimit påverkar bara `results`, inte beräkningen. Samma GUID i två valda filversioner räknas två gånger. PDF ingår inte i modellantal/-summa och gör ett blandat underlag ofullständigt.

`Hur många dörrar finns?` och `Summera Qto_PipeSegmentBaseQuantities.Length för rör` kan lösas utan explicit query. Okända kvalificerare eller tvetydig beräkningsavsikt ger lokal begäran om förtydligande, inte ett breddat totalantal. `mode:calculation` skickas utan AI-anrop; beräkning, urval och svar bevaras i meddelandet för idempotent återspelning. Äldre request-hashar stöds när det nya query-fältet saknas.

Modellcitationer får `renderable:false` när GUID finns i semantiskt index men saknar konverterad geometri. Klienten visar då sparat utdrag och exakt original. Servern bestämmer flaggan när källan sparas. Sådana objekt accepteras som källor/sökurval men inte som geometriskt problemankare.

## Registerpresentation, D-079

Första översikten använder befintligt Workspace/API/schema. Klientens versionstyper anger redan returnerade indexStatus/indexGenerationId/sequence där de behövs. Ingen versions→jobbkoppling har införts; UI visar känd fil-/indexstatus och byggnadens jobb. Dokumenttyp är fortsatt registrerad typ, inte verifierad planritning. [Implementation och gränser](verification.md#d-079--byggnadsöversikt).

## Föreslagen registerpresentation, D-078

[Byggnadsöversikten](building-overview-plan.md#innehåll-och-tillstånd) kan använda befintligt Workspace utan schema/API-ändring: `models`, dokumentens `kind`, valfritt `levelId`, `currentVersionId`, revisioner och jobb. Aktuell publicerad revision och senaste filversions kända status hålls isär; null-våning betyder ingen registrerad koppling. Registrerad Ritning är inte verifierad Planritning. Versions→jobbkoppling saknas i serialiseringen; första UI:t får visa filstatus och byggnadens jobblista, inte gissa rätt jobbfel/avbrott per fil.

Sidbunden planritningsklassning genomförs av D-084 ovan. Generell typkorrigering återstår; dagens metadata-PATCH saknar `kind`. D-078-avsnittet är planeringshistorik.

Aktuellt kontrakt: [workspace/api/router.py](../bim-main/backend/workspace/api/router.py) och dess routegrupper; [workspace/main.py](../bim-main/backend/workspace/app/main.py) äger appstart/auth/status, [schemas.py](../bim-main/backend/workspace/core/schemas.py), [db.py](../bim-main/backend/workspace/core/db.py). Den tidigare appen hade numeriska dokument-ID:n, rot-routes och andra SSE-payloads; dess kontrakt kan inte användas mot workspace. Se [D-119:s raderingsjournal](repo-audit.md#raderingsjournal-äldre-backend).

[Backend](backend.md) beskriver bearbetning och begränsningar. [Utveckling](development.md) beskriver start, miljö och verifiering.

## Identiteter och databas

Nya objekt får UUID-strängar. De uttryckliga testseed-ID:na är `demo-building`, `plan1` och `plan2`; vanlig migrering skapar dem inte (D-060). Filnamn är presentation. API-fält använder camelCase; databasens kolumnnamn använder snake_case.

| Tabell | Innehåll och relationer |
| --- | --- |
| `workspace_schema_version` | Schema 2 för nya databaser; explicit 1→2 via maintenance upgrade. |
| `workspace_buildings` | Byggnadsnamn och nivålista. |
| `workspace_documents` | Stabil dokument-/modellidentitet, byggnads-FK, typ, disciplin, valfri nivå, arkivflagga, `entity_revision` och aktuell färdig versionssekvens. |
| `workspace_versions` | Dokument-FK, unik sekvens inom dokument, revision, filnamn, SHA-256, blobnyckel, status, aktuell generation, aktivt bearbetningsjobb och valfritt modellmanifest. |
| `workspace_pages` | Versions-FK och unikt sidnummer inom version; sidmått, rotation, transform och textstatus i JSON. |
| `workspace_generations` | Versions-FK, parserkonfiguration, status och skapandetid. |
| `workspace_chunks` | Versions-/generations-FK, verklig sida och text. Ingen embeddingkolumn. |
| `workspace_entities` | Byggnads-FK, typ, parent-ID, JSON-data, ändringsrevision och unik requestnyckel per byggnad/typ. Används för problem, bilaga, annotation, kalibrering, mått, inpassning, konversation, meddelande, förslag, planPage och importmapping. |
| `workspace_entity_revisions` | Byggnads-FK, entity-ID utan FK till raderbar head, unik entity/revision, typ, operation, snapshot och registreringstid. Problem/annotationer samt dåvarande bilagor och planPage-snapshotar bevaras. |
| `workspace_jobs` | Byggnads-FK, typ, payload, status, steg, försök, resultat/fel, claimtoken och lease. |

`parent_id` är en applikationsvaliderad relation, inte en generell databas-FK. PDF-sidans barn använder parentnyckeln `versionId:page`. En problemfil har problemets ID som parent; ett meddelande har konversationens ID. SQLite aktiverar främmande nycklar. Relationskontroll mellan byggnad, dokument, version och källa ligger även i service-lagret.

`entityRevision` skyddar samtidiga redigeringar. En gammal revision ger 409. `versionId` och `indexGenerationId` identifierar underlaget; `requestId`, `createRequestId` och valfritt annotations-`clientId` skyddar konkreta inskickade operationer. Dessa identiteter har olika roller.

**D-066/D-067, implementerat:** `Entity` är aktuell head; `EntityRevision` bevarar problem-/annotationssnapshotar även efter radering. Filgenerationers `config.manifest` bevarar modellmanifest/artefakt. `Generation.version_id` kräver fortsatt filversion; anteckningar använder egen revisionsidentitet. Separat full IFC-semantik, revisionsdiff och nya dokumentformat är kvarvarande delar av [byggplanen](bim-rag-analysis.md#minsta-data-och-källkontrakt).

## Huvudsakliga svar

`GET /api/v1/buildings/{id}/workspace` ger:

```text
{building:{id,name}, levels:[{id,name,elevation?}],
 documents:Document[], models:Document[], issues:Issue[],
 conversations:Conversation[], jobs:Job[]}
```

| Typ | Fält |
| --- | --- |
| `Document` | `id,title,kind,discipline,levelId,currentVersionId,entityRevision,versions[]`. `kind`: `drawing`, `report`, `document` eller `model`. |
| `Version` | `id,documentId,revision,sequence,filename,sha256,pageCount,status,indexStatus,indexGenerationId,createdAt`. |
| `Issue` | `id,title,description,status,location,sources[],attachments[],createRequestId,entityRevision,createdAt`. Status: `open`, `in_progress`, `resolved`. |
| `Job` | `id,type,status,step,attempts,error,result,createdAt`. Status: `queued`, `running`, `succeeded`, `failed`, `cancelled`. |
| `Message` | `id,role,content,status,citations[],requestId,entityRevision,createdAt`; assistenten sparar även `searchScope,searchCoverage,mode` och vid ofullständig generering `incompleteReason`. Äldre meddelanden kan sakna dessa tillägg. |
| `Proposal` | `id,title,description,status,sources[],location,placementStatus,method,proposalType,entityRevision,createdAt` samt eventuell problem-/modellkoppling. |

Versionsstatus är `uploaded`, `processing`, `ready` eller `failed`. Indexstatus är `queued`, `running`, `ready` eller `failed`. Ett omindexeringsfel kan lämna `status:ready` med äldre giltig generation och `indexStatus:failed`. Aktuell version är null tills en version har publicerats. Filåtkomst kräver inte att textindexet är färdigt.

**Chatt och sparade problem** använder samma källunion enligt D-067: dokumentkälla, `{kind:"model",documentId,versionId,indexGenerationId,objectId?,point?,excerpt?}` eller `{kind:"entityRevision",buildingId,entityId,entityRevision,entityKind:"issue"|"annotation",excerpt?}`. Modellkälla har ingen PDF-sida. `point` kommer från verkliga bounds och är navigation, ingen verifierad ytträff. Nya modellkällor kräver generation; äldre saknat generations-ID uppfinns inte. Resultatmetadata (`index,title,revision,filename,sourceVersionId,sourceObjectId,provenance`) är inte skrivbara källfält.

En sparad källa innehåller `documentId,versionId,page` och valfritt `excerpt,chunkId,indexGenerationId`. Sökresultat/citationer innehåller dessutom `index,filename,title,revision`. `index` är 1-baserad position i svarets källista; sida är alltid 1-baserad. Historiska källor binder till sina ursprungliga versioner och generationer.

## URL och transport

Alla domän-routes nedan ligger under **`/api/v1`**. Klienten använder samma prefix i utveckling och byggd app. [Vite](../bim-main/frontend/vite.config.js) skickar `/api/v1` vidare utan att ta bort prefixet; äldre `/api`-rewrite gäller endast legacy. In- och utdata är JSON om inte multipart, fil eller SSE anges.

### Byggnader, dokument och modeller

| Metod och väg | Kontrakt |
| --- | --- |
| `GET /capabilities` | Faktiskt käll-/AI-läge, analysmetod, modellformat, koordinatram och devflagga. `drawingToModel:true` avser det begränsade modellprovet. |
| `GET /buildings` | Byggnadslista med nivåer. |
| `POST /buildings` | `{name,levels?}` → ny byggnad, 201. Ingen motsvarande rename-/delete-route finns. |
| `GET /buildings/{id}/workspace` | Arbetsytans register enligt ovan; arkiverade dokument/förhandsvisningar utelämnas. |
| `POST /buildings/{id}/documents` | Multipart `file`, valfria `title,kind,discipline,levelId,revision`. Endast PDF. |
| `POST /buildings/{id}/models` | Multipart `file`, valfria `title,discipline,levelId,revision`. Endast IFC. |
| `POST /documents/{id}/versions` och `/models/{id}/versions` | Multipart `file,revision?`; dokumentets typ och byggnad bevaras. |
| `GET /documents/{id}/versions` och `/models/{id}/versions` | Hela versionshistoriken i sekvensordning. |
| `PATCH /documents/{id}` | `{entityRevision,title?,discipline?,levelId?}`. |
| `DELETE /documents/{id}?entityRevision=N` | Arkiverar registerposten; historiska original och versioner bevaras. |
| `GET /document-versions/{id}/file` och `/model-versions/{id}/file` | Exakta hashkontrollerade originalbyte. Demo-/förslagsversioner har uttrycklig meshfil i stället för påhittat IFC-original. |
| `GET /document-versions/{id}/pages` | Sidmetadata: `page,width,height,rotation,cropBox,userUnit,pdfToPage,coordinateSpace,textStatus`. |
| `GET /document-versions/{id}/pages/{page}/text` | Text från versionens aktuella indexgeneration, med versions-/generations-ID. |
| `GET /model-versions/{id}/manifest?generationId=…` | Valfri exakt generation; annars aktuell. Metadata, `indexGenerationId` och generationsbunden `artifactUrl`; ingen intern lagringsnyckel. Okänd/fel generation avvisas. |
| `GET /model-versions/{id}/artifact?generationId=…` | Hashkontrollerad `mesh-json` för vald generation; tidigare artefakter bevaras. |
| `POST /document-versions/{id}/reindex` | Nytt bearbetningsjobb och ny generation, 202; gamla chunks bevaras. |

Filuppladdningar svarar **202** med `{document,version,versionId,jobId}`. Det betyder kölagt, inte färdig indexering. Nytt filnamn ersätter aldrig tidigare versionsbyte.

### Problem och bilagor

| Metod och väg | Kontrakt |
| --- | --- |
| `GET /buildings/{id}/issues` | Problem inklusive aktuella bilagor. |
| `POST /buildings/{id}/issues` | `{title,description?,status?,location?,sources?,createRequestId}` → 201. Samma nyckel och innehåll ger samma problem; ändrat innehåll ger 409. |
| `GET /issues/{id}` | Ett problem. |
| `GET /buildings/{bid}/entities/{id}/revisions` | Kronologiska revisionssnapshotar, inklusive tombstone och eventuell migrationsbaslinje. |
| `GET /buildings/{bid}/entities/{id}/revisions/{revision}` | Exakt sparad problem-/annotationsrevision även när aktuell post raderats; `{buildingId,entityId,entityRevision,entityKind,operation,recordedAt,snapshot}`. |
| `GET /buildings/{bid}/entities/{id}/revisions/{revision}/attachments/{aid}/file` | Snapshotens hashkontrollerade historiska bilaga. Genereras som bilagans `url` i revisionssvaret. |
| `PATCH /issues/{id}` | `{entityRevision,title?,description?,status?,location?,sources?}`. `location:null` är tillåtet; titel/status/källista får inte sättas till null. |
| `DELETE /issues/{id}?entityRevision=N` | Tar bort aktuell problempost/bilagekopplingar; sparar tombstone och tidigare snapshots. |
| `POST /issues/{id}/document-attachments` | `{kind:"document"\|"documentVersionReference",versionId,page?,requestId?}` → revisionsreferens, 201. Samma request/innehåll återspelas; identisk aktiv referens eller ändrat requestinnehåll ger 409. Ny avsikt efter unlink kräver nytt ID. |
| `POST /issues/{id}/attachments` | Multipart `file,requestId?` → `uploadedBlob`, 201. Stabilt request-ID ger idempotent retry; ändrad fil/namn med samma ID ger 409. Utan ID finns inget retrylöfte. |
| `GET /attachments/{id}/file` | Hashkontrollerad uppladdad fil eller exakt refererad dokumentrevision. |
| `DELETE /attachments/{id}?entityRevision=N` | Tar bort kopplingen. |

En ritningsplats är `{kind:"drawing",versionId,page,point:[x,y]}`. En modellplats är `{kind:"model",modelVersionId,indexGenerationId?,objectId?,point:[x,y,z],camera?,visibleModelVersionIds?,filters?}`. Servern fryser den validerade modellgenerationen när en ny plats skickas utan ID. Kamera är `{eye:[x,y,z],look:[x,y,z],up:[x,y,z]}`. Modellgenerationen måste vara färdig, valfritt objekt-ID finnas där och refererade versioner höra till samma byggnad.

### Ritningsarbete

Prefixet `P` i tabellen är `/document-versions/{versionId}/pages/{page}`.

| Metod och väg | Kontrakt |
| --- | --- |
| `GET P/annotations` | Separata annotationer för exakt version/sida. |
| `POST P/annotations` | `{clientId?,type,geometry,text?,color?}` → 201. `clientId` binder identiskt retry-innehåll; annat innehåll ger 409. |
| `PATCH /annotations/{id}` | Samma annotationsfält och obligatorisk `entityRevision`. |
| `DELETE /annotations/{id}?entityRevision=N` | Tar bort annotationen. |
| `GET P/calibration` | Kalibrering eller null. |
| `PUT P/calibration` | `{points:[[x,y],[x,y]],realLength,unit:"mm"\|"cm"\|"m",entityRevision?}`. Ersättning kräver aktuell revision; returnerar `metresPerPoint`. |
| `GET P/measurements` | Sparade mått med värde, enhet, kalibreringsrevision och `needsRecalculation`. |
| `POST P/measurements` | `{type:"length"\|"area"\|"perimeter"\|"count",points,label?,calibrationRevision?}` → slutligt serverberäknat resultat, 201. |
| `DELETE /measurements/{id}?entityRevision=N` | Tar bort ett mått. |
| `POST /revision-alignments` | Se inpassning nedan, 201. |
| `GET /revision-alignments` | Query `baseVersionId,basePage?`, valfria `overlayVersionId,overlayPage`. Returnerar matchande sparade inpassningar. |

Annotationstyp är `pen,line,rectangle,polygon,comment,highlight,freehand,text,count`. Geometri har `points`, `point` eller `x,y,width,height`. Punkter valideras i sidans oroterade punktkoordinater. `pdfToPage:[a,b,c,d,e,f]` mappar råa PDF-koordinater till dessa punkter; UserUnit ska inte multipliceras igen. Zoom och visningsrotation är klienttransformationer.

Inpassning skickar `baseVersionId,basePage,overlayVersionId,overlayPage,opacity?` och antingen `basePoints` plus `overlayPoints` med två olika punktpar, **eller** `transform:{translation:[x,y],rotation,scale}`. Rotation anges i radianer och skala måste vara positiv. Transformen mappar överlagring till bas. Ersättning av ett tidigare sparat par kräver dess `entityRevision`. Sammanfallande referenspunkter, icke-finita tal och blandning av transform/punktpar avvisas.

### Konversationer och SSE

`POST /buildings/{id}/search` tar `{question,versionIds?,objectRef?,includeNotes?,noteScope?,limit?}` och ger `{scope,results,coverage}` utan AI-anrop. `objectRef` är `{versionId,objectId,indexGenerationId?}` och måste finnas i valt filscope. `noteScope` är `linked` (standard), `project` eller `auto` (D-075); `includeNotes` är true som standard och `limit` 1–50 (standard 6). `scope` fryser filgenerationer och anteckningsrevisioner före ranking. `coverage` skiljer manifestmetadata, PDF-sidor utan text och oindexerat bilageinnehåll. Sökningen är lexikal utom D-072:s strukturerade ärendelista.

| Metod och väg | Kontrakt |
| --- | --- |
| `POST /buildings/{id}/conversations` | `{title?}` → sparad konversation, 201. |
| `GET /conversations/{id}/messages` | Sparad historik och exakta citationer. |
| `POST /conversations/{id}/messages/stream` | `{message,requestId,versionIds?,issueId?,objectRef?,includeNotes?,noteScope?}` → SSE. Samma sökfunktion som search; fryst `searchScope/searchCoverage` sparas med svaret. Tidigare användarfrågor ger samtalskontext; äldre assistentutdrag förs inte in i nytt källscope. |
| `POST /messages/{id}/cancel` | Idempotent stopp för assistentmeddelande. Returnerar sparat meddelande. |

Utelämnad `versionIds` väljer byggnadens aktuella färdiga PDF- och modellversioner i oarkiverat projektinnehåll, oberoende av öppna flikar, laddad 3D-geometri och valt problem. Samma lista kan innehålla exakta PDF- och modellrevisioner. En explicit lista vinner; främmande byggnadsrelation eller arkiverat underlag avvisas för nya frågor. **En tom lista väljer inga källversioner**. Scope, historik och vald problemrevision fryses före streaming. Problemkontexten sparar titel, beskrivning, status, plats och källreferenser som användaruppgifter; bilagors text eller källutdrag utanför explicit scope läses inte in. Ett redan terminalt request-ID med identiskt innehåll kan återspelas med sina sparade citationer; ändrat innehåll eller en redan pågående request ger 409. Requestskapandet serialiseras per konversation så samtidiga retry inte skapar dubbla meddelandepar.

SSE skickas med Fetch POST, `Content-Type:text/event-stream`, `Cache-Control:no-cache` och `X-Accel-Buffering:no`. Varje `data` är ett JSON-objekt med `conversationId,messageId,requestId` plus fälten nedan.

| Event | Ytterligare payload |
| --- | --- |
| `citations` | `{citations:Source[],searchScope?,searchCoverage?,mode?,issueContext?}`; först, kan vara tom. Frysta metadata följer även återspelning av sparad request enligt D-081. |
| `token` | `{token:string}`; noll eller flera textdelar. |
| `error` | `{error:string}` vid fångat genereringsfel. |
| `done` | `{status,message}` med det slutligt lagrade meddelandet. |

Meddelandestatus är `streaming`, `completed`, `incomplete`, `interrupted` eller `failed`. Stoppa sparar terminal status; ett tidigare färdigt svar blir inte avbrutet i efterhand. Sena token får inte återöppna terminalt tillstånd. Transport-/HTTP-fel före SSE behöver hanteras separat. Nätfrånkoppling kan innebära att inget sista `done` når klienten; återöppnad historik är serverns lagrade tillstånd. `completed` är ett normalt svarsslut, ingen garanti om komplett underlag.

D-137 tar bort konfigurerbara AI-lägen. Vanlig chatt använder OpenAI; nyckel krävs vid anrop. Capabilities saknar `aiMode` och anger `reportAnalysis:openai-structured-review`. Fel ger misslyckat svar/jobb utan lokal analysersättning. Sparat `mode` beskriver fortfarande beräkning, ärendelista, AI eller källskydd; historiska svar bevaras. Live-leverantören verifieras separat från isolerade SDK-prov.

### Jobb och granskning

| Metod och väg | Kontrakt |
| --- | --- |
| `GET /buildings/{id}/jobs` | Senaste högst 100 jobb. |
| `GET /jobs/{id}` | Ett beständigt jobb. |
| `POST /jobs/{id}/retry` | Misslyckat jobb under gränsen tre försök; 409 annars. |
| `POST /jobs/{id}/cancel` | Idempotent avbryt; redan terminal status bevaras. |
| `POST /buildings/{id}/analysis-jobs` | `{versionIds,type:"report"\|"drawing-to-model"\|"model-analysis",parameters?:{page?,heightMetres?,toleranceMetres?,maxFindings?}}` → 202 med Job och `jobId`. |
| `GET /analysis-jobs/{id}/proposals` | Förslag skapade av jobbet. |
| `GET /buildings/{id}/proposals` | Byggnadens beständiga förslag. |
| `PATCH /proposals/{id}` | `{entityRevision,title?,description?,location?,modelDefinition?}`; endast pending förslag. |
| `POST /proposals/{id}/accept` | `{entityRevision}`; godkänner exakt sparad revision. Identiskt retry av beslutet returnerar samma problem/modell. |
| `POST /proposals/{id}/reject` | `{entityRevision}`; avvisar pending förslag. |
| `POST /jobs/process-pending` | Lokal explicit jobbkörning; endast med `WORKSPACE_ENABLE_DEV_ENDPOINTS=1`. |
| `POST /buildings/{id}/demo-seed` | Uttrycklig märkt demo-PDF och mesh; samma devflagga krävs. |

Analys fryser källgenerationerna vid enqueue. Ritningsprovet kräver exakt en indexerad revision och kalibrerad vald sida; kalibreringen fryses också. Rapportförslag har initialt `location:null` och kan godkännas utan påhittad placering.

Modellförslag innehåller `modelDefinition,previewModelDocumentId,previewModelVersionId,calibrationSnapshot`. Definitionen anger `versionId,page,width,height,metresPerPoint,heightMetres,segments,method,observations`; varje segment har `start,end,widthMetres`. Källbindning och proveniens är låsta. Höjd/segment kan korrigeras; varje korrigering skapar en ny meshversion. Förhandsvisningsdokumentet är arkiverat tills godkännande. Modellförslagets godkännande returnerar `modelVersionId`; rapportförslagets returnerar `issueId`.

## Inloggning och fel

Utanför API-prefixet finns `GET /status`, `GET /auth/session`, `POST /auth/login` och `POST /auth/logout`. Status kontrollerar databas och inbyggd worker enligt [D-104](#workerhälsa-d-104); det testar inte AI, S3 eller filintegritet. Session ger `{required,authenticated}`. Login tar `{password}` och sätter `workspace_auth`; logout tar bort cookien.

### Workerhälsa, D-104

`GET /status` behåller `application:"workspace"` och `schemaVersion:2`, tillför `database` och `worker`. HTTP 200/`status:"ok"` kräver lyckad databasfråga och frisk inbyggd worker. Annars HTTP 503/`status:"degraded"`. Databasfältet är `ok|unavailable`; workerfältet är `starting|ok|retrying|stale|stopped|external`. Tråden måste leva och köpoll eller aktiv jobbheartbeat ha uppdaterat hälsan inom 90 sekunder. Databasfeltext lämnas inte ut.

Med `WORKSPACE_RUN_WORKER=0` betyder `worker:"external"` att API:t inte övervakar separat worker. HTTP 200 intygar då bara API/databas; det är inget intyg om importförmåga. Det bevarar Compose-ordningen API healthy → separat workerstart. Långa importer hålls friska av heartbeat, inte av att själva jobbet redan är klart. [Återhämtning och drift](development.md#återhämtning-och-hälsa-d-104).

Tom `SITE_PASSWORD` betyder öppen installation. Annars skyddas `/api/v1` av en gemensam HMAC-cookie: 30 dagar, `HttpOnly`, `SameSite=Lax`, `Path=/`, `Secure` vid HTTPS. Ingen individuell identitet, RBAC eller byggnadsbehörighet finns. Alla inloggade delar installationens åtkomst. `/docs`, `/redoc`, `/openapi.json`, status, auth och statiska frontendfiler omfattas inte av denna API-grind. Workspace har inte legacy-appens särskilda login-rate-limit.

Normala fel använder `{detail}`: 401 för auth, 404 för okänd/fel byggnadskoppling, 409 för stale revision eller tillståndskonflikt, 413 för för stor uppladdning, 422 för ogiltig indata. Valideringsfel ekar inte privata indata eller icke-finita tal. Bakgrundsfel läses i jobbets `status,error`; ett lyckat 202-svar innebär inte att jobbet senare lyckas. Saknade eller korrupta lagringsobjekt kan fortfarande ge serverfel; det finns ingen generell reparationsendpoint.

CORS tillåter cookies från `http://localhost:5173` och `http://127.0.0.1:5173`. Produktion använder normalt samma origin. Legacy-cookie, legacy-SSE, datumtaggar och regexreferens-routes överförs inte automatiskt till nya workspace-API:t.

## Chattens underlag och svarsslut, D-081

D-105 utökar `interrupted` med återhämtade processavbrott; se [återförsök](#avbruten-chatt-och-återförsök-d-105). Övriga status- och täckningsregler nedan består.

Sökningens `scope.files` innehåller frysta `{versionId,title,revision,kind}`. `versionIds`, `generations`, `objectRef`, `includeNotes`, löst `noteScope` och anteckningsrevisioner behåller tidigare innebörd. Filraderna beskriver sökurvalet; `citations` beskriver utdragen som faktiskt valdes till svaret. Ett separat valt problem kan också ge egen revisionskälla enligt D-072.

`coverage` kompletteras med `returnedCount`, `resultLimit` och `truncated`. Dessa beskriver antalet returnerade sökträffar, den valda gränsen och om fler kandidater utelämnades. Lexikal sökning lämnar inget totalantal; `truncated:false` intygar inte heltäckande förståelse. Ärendelistan behåller sitt exakta `issueCount` efter statusfilter och före limit. Befintliga `files`, `noteCount`, `noteContent` och `attachmentContent` redovisar metadata-/text-/bilagegränser. Filradens sparade status/begränsning avgör metadataomfattningen; PDF-rader kan ange `pagesWithoutText`. D-081 tillför ingen ny extraktion eller sökmetod.

Chattmeddelandet sparar dessa som `searchScope` och `searchCoverage`; samma frysta värden skickas i `citations`, `done.message`, GET-historik och idempotent återspelning. Gamla meddelanden kompletteras inte med nuvarande filtitlar eller urval. Metadata beskriver textunderlaget; ingen bild av öppen 3D-vy eller geometri skickas till chatten.

AI-svar som avslutas utan normalt leverantörsstopp får `status:incomplete` och `incompleteReason:length|content_filter|stream-ended|unexpected-finish`. Normalt stopp utan svarstext ger `empty-response`. Giltig deltext bevaras; referenskontrollen kan fortfarande ersätta ogiltig AI-text med lokala utdrag. `interrupted` är avbrott och `failed` ett fångat fel. Täckningsbegränsningar gäller separat från dessa transport-/genereringsstatusar. Ingen route, databasversion eller ny extern tjänst tillkommer. [Körstatus](verification.md#d-081--chattens-underlag-och-ofullständiga-svar).

## Avbruten chatt och återförsök, D-105

Nya assistentmeddelanden sparar `streamLeaseUntil` (UTC) och `retryInput`: ursprunglig validerad fråga inklusive scope/objekt/ärende/strukturerad fråga, utan `requestId` och nullfält. Utebliven `versionIds` skiljs från explicit `[]`. Underlagen för det gamla svaret förblir dess frysta `searchScope`, `searchCoverage` och citationer.

Leasen sätts 300 sekunder framåt och förnyas av aktiv producent när högst 150 sekunder återstår. Det är ingen garanti om 300 sekunder från senaste token. När leasen gått ut kan start, GET-historik eller samma request återställa `streaming` till `interrupted` med `incompleteReason:stream-abandoned`. Äldre leaselösa strömmar återställs direkt. Text/källor och terminala svar bevaras; sen producent får inte återöppna dem. Giltig pågående request ger fortsatt 409; identiskt terminalt request-ID återspelar sparat svar.

UI:s återförsök läser serverhistoriken och använder befintlig cancel-route om det tidigare svaret fortfarande strömmar. Därefter skickas nytt request-ID med ursprungsfrågan och kända exakta filrevisioner. Utkastet och det gamla svaret bevaras. Ny sökning kan använda ändrade anteckningar, ärenderevisioner och index; objektets uttryckliga generation bevaras. Äldre svar utan säkert rekonstruerbart urval kräver att frågan skrivs på nytt. Ingen ny endpoint eller schemamigrering. [Drift](development.md#återställning-och-chattomstart-d-105).

## Ärendelista och källkontroll, D-072

D-072 införde inga nya indataparametrar eller tabeller. Dess separata ärendeväljare har ersatts av D-075:s automatik; `noteScope` bevarar explicit API-styrning. `linked` begränsar till valda versioner; `project` väljer byggnadens aktuella anteckningar. `objectRef`, explicit `versionIds:[]` och `includeNotes:false` har fortsatt företräde. Ett explicit `issueId` är separat vald problemkontext, inte en tyst breddning av listurvalet.

Igenkända listfrågor (t.ex. ”vilka raporterad problem ser du?” eller ”jag rapporterad ett problem ser du det”) ger en strukturerad issue-lista, inte rankad modellmetadata. `coverage.queryKind:issues` och `coverage.issueCount` anger operation och totalt antal i scope. Search använder angivet limit; chatt använder 50, uppger totalantal och avkortning. Källorna har `kind:entityRevision` med befintligt buildingId/entityId/entityRevision/entityKind samt title/excerpt/statusLabel/locationLabel. Listan skrivs från frysta snapshots utan AI; assistentmeddelandet har `mode:records`.

Vanliga frågor med explicit valt problem får dess revisionskälla numrerad, även utan ordträff eller vid tomt filscope. Problemets egna dokumentlänkar breddar inte automatiskt dokumenttexturvalet. Äldre chattsvar behåller tidigare källor/revisioner vid återspelning.

För AI-svar skickas `citations` direkt; providertext buffras före `token` så ogiltiga numeriska hänvisningar aldrig publiceras som AI-text. Fallback använder lokala utdrag med `mode:sources,citationValidation:fallback`. Efter D-152 görs AI-anrop även utan evidens eller valt problem; `citationValidation:no-support` förekommer bara i äldre sparade svar. Frontend renderar okända nummer/icke-kanoniska källänkar som text även i äldre svar. Cancel/terminalstatus kontrolleras under buffringen. Kontrollen verifierar nummer/länkidentitet; semantiskt stöd för varje påstående kräver fortsatt granskning.


## Automatisk chattkontext, D-075

`SearchInput.noteScope` och `MessageInput.noteScope` accepterar även `auto`. Standard för befintliga API-klienter är fortsatt `linked`. ChatPanel skickar `includeNotes:true`; automatiskt filurval skickar `auto`, eget/öppna-flikar-urval `linked` och allt projektinnehåll `project`. Ett verkligt valt objekt inkluderas automatiskt när dess version ingår. Objekt och revisioner fryses med utkastet; frågetextens avgränsning bedöms vid anropet.

`search` löser `auto` före `freeze_scope`, gemensamt för sök och chatt. Befintlig `issue_request` känner igen avgränsade svenska listfrågor. Allmän ärendelista använder byggnadens aktuella anteckningar, även Ej placerade. Hänvisningar som ”här”, ”denna ritning”, ”aktuellt underlag” eller ”i modellen” använder `linked`; `objectRef` har alltid företräde. Vanliga textfrågor använder `linked`. Detta är regelbaserad avgränsning, ingen generell språkförståelse eller tolkning av namngivna filer. Exakt frågescope sparas som löst `linked/project`, aldrig som `auto`.

Explicit `versionIds:[]`, `includeNotes:false` och giltighetskontroll av `objectRef` består. Manuellt filurval övertrumfar frågeautomatiken; ingen ny endpoint, tabell, migrering eller extern AI-klassificering. Nuvarande käll- och begränsningsflöden är oförändrade.

## Status och textblock, D-076

Igenkänd ärendelistning läser explicit status från frågan: öppna/öppet, pågående/pågår och åtgärdade/lösta/avslutade. Enkel `inte/ej`-negation och kombinationer stöds; utan statusord listas alla statusar. `coverage.issueStatuses` är null eller en lista med API-statusar. `issueCount` räknas efter statusfiltret och före limit. Records-svaret visar valt statusurval. Fil-, byggnads-, objekt- och tomscope ändras inte.

PDF-resultat kan även innehålla lägre rankade textblock på samma fysiska sida som en ordträff. Utdraget är hela det bevarade blocket, inte ytterligare avklippt till 1 200 tecken; chunk/version/generation/sida förblir exakta. Limit gäller fortsatt hela resultatlistan, vilket inte garanterar fullständig rapporttäckning. Inga nya endpoints eller databasfält tillkommer. [Verifiering](real-buildings-verification.md).

Modellkällans befintliga valfria `point` krävs inte för GUID-fokus om `indexGenerationId` och `objectId` finns. Klienten hittar objektet i exakt laddad generation. Ett härlett bounds-centrum är endast visningsmål; problemets platskontrakt kräver fortsatt en verklig punkt och ändras inte.

## OCR och modellanalys, D-090–D-092

PDF-sidlistan läser aktuell generations `config.pages`, med äldre Page-rader som reserv. Textkällor har valfritt `textSource:native|ocr|none`; söktäckning har `ocrPages` och `ocrGaps` (sida, motorstatus, språk/dpi/orsak), samt befintliga `pagesWithoutText`. OCR-källans filversion, fysisk sida, chunk och generation ändras inte när en ny generation publiceras. [Detaljer](ocr.md).

`capabilities.modelAnalysis=true` exponerar granskningsvalet. `analysis-jobs` accepterar `type:model-analysis`, 1–20 unika färdiga IFC-versioner i samma byggnad, `toleranceMetres` 0–0,1 (standard 0,002) och `maxFindings` 1–100 (standard 100). Servern fryser varje `generationId` i `sourceSnapshots`; preliminära ritningsmodeller avvisas. Befintliga rapport-/ritningsjobb behåller sina kontroller.

Jobbets `result.analysis` innehåller metod/motorversion, parametrar, enheter/axlar, `coverage.models`, sammanräknad täckning, `summary`, `findings`, `pipeMeasurements`, avkortningsflaggor och begränsningar. `clashCount` skiljs från `surfaceContactCount`; `pipeCount` och `portGapCount` är separata. Fynden har båda objektens modellkällor och `location:null`. Förslag hämtas/godkänns via befintliga routes. Resultat och historiska generationskällor ingår i databasbackup; arbetsfiler innehåller inga nya beständiga blobreferenser. [Analyskontrakt och avsiktliga gränser](model-analysis.md).

## Analysens problemplats, D-100

Aktuella problem-GET kan ha `analysisLocation: ModelLocation | null`, beräknad från ett accepterat IFC-förslag vars `issueId` och byggnad matchar problemet. Den är separat från sparad `location` och ändrar inte revisionssnapshotar. PATCH av problemets `location` stänger av reserven, även vid null. Förslag-GET visar beräknad plats för äldre IFC-fynd; accept sparar platsen atomiskt med problemet. PATCH av förslagets plats prioriteras framför automatiken. [Beräkning och beroenden](model-analysis.md#automatisk-öppning-och-äldre-fynd-d-100).


## Rapportanalysens täckning, D-103

Lyckade `report-analysis`-jobb sparar `result.reportAnalysis` jämte befintliga `proposalIds/method/note`, även vid noll förslag. Nya jobb använder efter D-137 `openai-structured-review`; historiska `local-keyword-review`-kvitton bevaras. `limits` anger block-, tecken- och fyndgränser; `findingsTruncated` varnar efter D-106 när någon AI-del når 50 fynd (äldre lokala kvitton kan ange fem per block/100 totalt). Nya AI-kvitton har ingen total block-/tecken-/fyndgräns: `limits.maxBlocks/maxCharactersPerBlock/maxFindings` är null. `maxBlocksPerBatch:40,maxCharactersPerSegment:1800,maxFindingsPerBatch:50,maxConcurrentBatches:3` beskriver gränser per del. Äldre kvittons gamla gränser bevaras.

`coverage` innehåller `totalBlocks,reviewedBlocks,omittedBlocks,truncatedBlocks,totalCharacters,reviewedCharacters,omittedCharacters,complete,documents`. Ett granskat block har minst ett granskat tecken; avkortade block ingår i `reviewedBlocks`. Tecken räknas i överlappande utdrag, inte unikt i originalfilen. Efter D-106 granskar AI alla block i valt revisionsurval, sorterat sida och sparat block-ID inom revision. Långa block delas i segment med högst 1 800 tecken och 200 teckens överlapp. Täckningen räknar varje ursprungsblocks tecken en gång; det extra segmentöverlappet ökar inte räknaren. Block-ID är ingen läsordning inom sidan.

Varje dokument fryser `documentId,versionId,indexGenerationId,title,revision,totalPages,extractionMetadataKnown`, räknare och `pages`. Varje sida har räknare, `status:reviewed|partial|omitted|no-text`, exakt PDF-källa, blockkällor med teckenräknare samt generationens `textSource/ocr`. `no-text` betyder ingen indexerad text, inte en verifierat tom sida. `complete` kräver hela det indexerade texturvalet, text på alla sidor och känd generationsmetadata. Det är inget intyg om fullständig originalextraktion eller alla funna fel; `limitations` följer alltid med.

Kvittot räknas från den text som faktiskt skickas, och citat måste finnas i det refererade segmentet i samma anrop. Resultat och förslag publiceras i samma transaktion efter lease-/cancelkontroll. Fel/ofullständigt leverantörssvar publicerar ingen lyckad granskning. Äldre jobb utan `reportAnalysis` har okänd täckning. Ingen ändring av HTTP-routes eller databasschema.

Varje block sparar dessutom `reviewedExcerpt` (efter D-106 hela ursprungsblocket skickat till AI, vid behov i flera segment; null för lokal sökning), `omittedPreview` (högst 160 tecken från början av bortfallet) och ett identifierande källutdrag på högst 160 tecken. Användaren kan läsa den faktiskt skickade texten och se teckenintervallet för resten. Förhandsvisningen av bortfallet är uttryckligen inte hela den utelämnade texten.

### Hela rapporter i delar, D-106

`result.reportProgress:{completedBatches,totalBatches}` sparas under körning, med beständig lease-/avbrottskontroll. `reportAnalysis.batches:{completed,total}` följer det lyckade slutresultatet. Högst tre delar är schemalagda samtidigt. En misslyckad del stoppar fortsatt schemaläggning, behåller förloppet och ger ett misslyckat jobb utan förslag eller lyckat täckningskvitto. Redan pågående anrop kan avslutas senare men får inte publicera. Återförsök använder samma frysta generationer men kör alla delar igen; delresultat återupptas inte.

Identiska fynd normaliseras och dedupliceras via revision, generation, sida, citat, titel och beskrivning. Olika fynd med samma citat bevaras. Delarna granskas separat; ingen efterföljande helrapportjämförelse görs. Fyndgräns per del och extraktionsluckor redovisas fortsatt. Inga nya endpoints, tabeller eller paket.

Arbetsytan och byggnadens jobblista returnerar rapportkvittons totaler/begränsningar med `detailsOmitted:true` och `coverage.documents:[]`. Den tomma detaljlistan betyder att detaljer ännu inte hämtats. Granskningsvyn hämtar det fullständiga kvittot via befintligt `GET /jobs/{id}` först när användaren väljer Visa granskat underlag. Detta undviker att alla historiska rapporttexter skickas till klienten vid varje pollning; lagrat resultat och detalj-GET är oförändrade. Servern läser fortfarande Job.result ur databasen före sammanfattning.
