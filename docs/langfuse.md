# Langfuse, D-115 och D-142

26 oktober 2026. Aktiverad serverintegration för chatt, rapport-, ritnings- och modellanalys. Befintliga projektnycklar är kontrollerade; riktig chatt och rapportanalys på syntetiskt underlag har levererats till Langfuse. [D-142:s körbevis och gränser](verification.md#d-142--langfuse-u17). [Beslut](decisions.md#langfuse-integration), [krav](traceability.md#langfuse-d-115), [körbevis](verification.md#d-115--langfuse).

## Aktivering

SDK `langfuse==4.18.0` är installerat i befintlig backendmiljö. Vid ny installation, från `bim-main/backend`:

```sh
.venv/bin/python -m pip install -r requirements-workspace-observability.txt
```

Skapa ett Langfuse-projekt och projektets API-nycklar. Lägg följande i befintlig `bim-main/.env` eller processmiljön. Ersätt platshållarna; bevara övriga inställningar:

```dotenv
WORKSPACE_TRACE_LANGFUSE=1
LANGFUSE_PUBLIC_KEY=pk-lf-REPLACE
LANGFUSE_SECRET_KEY=sk-lf-REPLACE
LANGFUSE_BASE_URL=https://cloud.langfuse.com
LANGFUSE_TRACING_ENVIRONMENT=development
```

URL ovan är Langfuse Cloud EU. Använd projektets faktiska region eller egen server. SDK v4 stöder egen Langfuse v3 från 3.63.0; uppgradera inte SDK-major utan [kompatibilitetskontroll](https://langfuse.com/docs/observability/sdk/overview).

Från backendkatalogen:

```sh
.venv/bin/python -m workspace.core.observability check
```

Starta om API och eventuell separat worker. Skicka en chattfråga och öppna `workspace-chat` i Langfuse. Sources-läget ger också spårning, utan LLM-token. Dockerbilden inkluderar SDK:t och Compose skickar konfiguration till API/worker; bygg om bilden efter kodändring. `.env.example` listar valfria inställningar. Aktiv konfiguration finns i `.env`; `.env.example` är en delbar mall och laddas inte vid körning. Lokal aktivering och liveprov redovisas i [D-116](verification.md#d-116--env-aktivering).

## Mätning

| Mått | Registrering och gräns |
| --- | --- |
| Request/steg | Slumpat trace-ID; capture-/scopekontroll vid bild, retrieval/tool, generation, citation-validation och persist där steget körs. Cacheåterspelning markeras utan ny generation. |
| Tid | Total requesttid och första provider-/användartoken från requeststart. Genereringen har modellnamn och första tokentid. Användartiden avser SSE-utskick, inte browserrendering. |
| Token | Faktisk rapporterad användning. Cacheträffar och övrig input har separata, icke överlappande fält. Saknad usage förblir okänd, även vid avbrott. |
| Kostnad | Langfuse beräknar från modell/token när modellen matchar priskatalogen. Okänd modell kräver egen modelldefinition där. Beräknad kostnad är ingen leverantörsfaktura. |
| Fel | Slutstatus, allvarlighetsnivå och källnummerfallback. Referensidentitet bevisar inte påståendenas riktighet. |
| Worker | Nya analysjobb bär API-/chattens trace- och parent-span-ID. `workspace-report-analysis`, `workspace-drawing-to-model` och `workspace-model-analysis` får egna observationer per försök i samma träd. Varje parallell rapportdel har egen `workspace-report-batch` och generation. Import/indexering omfattas inte. Äldre jobb utan kontext får separat trace. |

Chattens stream-svar har `X-Trace-Id`, samma `trace_id` som strukturloggen på INFO-nivå. Startprofilens warningnivå kan dölja den loggen. `WORKSPACE_TRACE_FILE` väljer skrivbar JSONL-fil oberoende av loggnivå; containerexempel `/data/chat-traces.jsonl`. Ordna loggrotation vid lång drift.

D-117 använder Langfuses modellkatalog som standard. Prisvariabler ingår inte i .env.example eller Compose; lägg in en egen modelldefinition/priser i Langfuse om modellen saknas.

Avancerat, valfritt: lokal kostnadsberäkning är separat från Langfuses katalog. Den kräver exakt `WORKSPACE_TRACE_PRICE_MODEL`, `WORKSPACE_TRACE_PRICE_VERSION` och input-/outputpriser i USD per miljon token. Cacheanvändning kräver även `WORKSPACE_TRACE_PRICE_CACHED_INPUT_USD_PER_MILLION`. Saknat/ogiltigt pris ger `cost:null`. Andra prisnivåer och rabatter omfattas inte. För containerbruk kräver dessa avancerade överstyrningar ett uttryckligt miljötillägg i Compose.

## Kvalitetspoäng

Granska svaret i BIM-appen mot separat facit och frysta källor. U06:s körprotokoll ska spara fall-ID, facitversion, `traceId` och eventuell försöksobservation tillsammans med bedömningen. Chattmeddelandet sparar ursprungligt `traceId`; cacheheadern avser återspelningen. Analysjobbet sparar `result.traceId` och `traceAttempts`. Koppla bedömningen till dessa ID:n:

```sh
.venv/bin/python -m workspace.core.observability score TRACE_ID --correctness 1 --source-support 0.5
```

Ersätt `TRACE_ID` med 32 gemena hextecken. Värdena är 0–1 och kan skickas var för sig: `1` = helt korrekt/fullt källstöd, `0` = underkänt. Mellanvärden kräver samma granskningsregel mellan körningar. Inga poäng sätts automatiskt. Samma trace/mått återanvänder score-ID för rättningar. CLI köar poäng och tömmer kön; kontrollera faktisk leverans i Langfuse. Använd `--observation-id HEX16` med försökets `parent_span_id` från `traceAttempts` när flera försök delar trace; olika försök får skilda poäng-ID:n.

U06-köraren `evaluate_baseline` sparar redan `case_id` → `trace_id` → lokal trace och validerar granskningen mot resultatfilens SHA-256. Den stänger av extern export uttryckligen; den befintliga U06-baslinjen har därför inte retroaktivt publicerats i Langfuse. Använd inte dess lokala ID som bevis på ett mottaget fjärrspår. D-142:s livebetyg gäller endast de två separat verifierade syntetiska körningarna.

Svarstext exporteras inte. Granskaren använder BIM-appens svar/källor och ID-kopplingen. Dataset, LLM-domare och representativt A/B-prov ingår inte. [Langfuses utvärderingsmodell](https://langfuse.com/docs/evaluation/overview).

## Drift och datagräns

SDK laddas först vid aktiverad export och skickar i bakgrundskö. Initierings-/uppdaterings-/exportfel får inte stoppa chatten; vår varning innehåller ingen SDK-feltext. API och separat worker tömmer kön vid normalt avslut. Tvingat processavslut kan förlora köade mätningar.

Payloaden innehåller tillåtna mått, hashade request-/konversations-/meddelande-/byggnads-/jobbidentiteter och genereringens konfigurerade modellnamn. Inga promptar, svarstexter, källtexter, bilder, API-nycklar eller autentiseringsheaders ingår. SDK får separat OpenTelemetry-provider och exporterar bara sina observationssteg. Ingen frontendnyckel eller ny utvecklarendpoint. Lagringstid och åtkomst styrs i Langfuse-projektet.

Relation: `chat/workflow.py`/`api/jobs.py` → sparad kontext → `analysis/tracing.py`/rapport/ritning/modelljobb → `RequestTrace` → Langfuse SDK/OpenTelemetry → projektet. API-/workerlivscykel → `shutdown_langfuse`. Operatörens CLI → projektkontroll eller granskade poäng.

## Faktisk mottagning, D-142

`check` bevisar autentisering, inte levererade spår. Efter fråga eller analys, kör från backend:

```sh
.venv/bin/python -m workspace.core.observability verify TRACE_ID
.venv/bin/python -m workspace.core.observability verify TRACE_ID --since 2026-10-26
```

Kommandot läser Observations v2 med explicit tidsfönster (senaste dygnet som standard) och följer alla resultatsidor. Det skriver observationsantal, generationernas token/kostnad och projektlänk. Inga promptar/svar läses in. Ett ännu ej mottaget spår ger fel; vänta före nytt prov. `cost_known:false`/`cost:null` betyder okänd, medan `cost.total:0` i ett faktiskt kostnadsfält betyder rapporterad nollkostnad. Ett ofullständigt providersvar kan sakna slutlig usage. Summera inte lokala rotposter som om de vore generationskostnader.

Alla tre nuvarande SDK-anropsställen är täckta: chattström, rapportdel och ritningsanalys. Chat SDK:s automatiska HTTP-retries ligger inom samma generations tid; `provider_calls:1` räknar SDK-anrop, inte kända HTTP-försök. Rapport och ritning har inga automatiska SDK-retries. Token/katalogkostnad avser rapporterad usage, inte okända debiteringar efter timeout. Batchers lokala JSONL-poster delar trace-ID men har eget batchindex och, när export fungerar, observations-ID/förälder.

Korrekthet och källstöd sätts endast efter separat granskning. D-142:s syntetiska kontroll verifierar kopplingen; den ersätter inte U06:s representativa facit eller generell bedömning av ritning/3D. [Officiell API-dokumentation](https://langfuse.com/docs/api-and-data-platform/features/public-api) beskriver Observations v2 och Scores v3; befintlig SDK-version behålls.
