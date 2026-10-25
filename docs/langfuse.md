# Langfuse, D-115

23 oktober 2026. Implementerad serverintegration för chatt och geometriska workerjobb. Export kräver egna projektnycklar. [Beslut](decisions.md#langfuse-integration), [krav](traceability.md#langfuse-d-115), [körbevis](verification.md#d-115--langfuse).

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
| Worker | `workspace-model-analysis` får eget trace med `parent_trace_id` till skapande chattrequest. Sambandet är metadata, inte samma trace-träd. Importjobb och rapportanalysens andra AI-anrop omfattas inte. |

Chattens stream-svar har `X-Trace-Id`, samma `trace_id` som strukturloggen på INFO-nivå. Startprofilens warningnivå kan dölja den loggen. `WORKSPACE_TRACE_FILE` väljer skrivbar JSONL-fil oberoende av loggnivå; containerexempel `/data/chat-traces.jsonl`. Ordna loggrotation vid lång drift.

D-117 använder Langfuses modellkatalog som standard. Prisvariabler ingår inte i .env.example eller Compose; lägg in en egen modelldefinition/priser i Langfuse om modellen saknas.

Avancerat, valfritt: lokal kostnadsberäkning är separat från Langfuses katalog. Den kräver exakt `WORKSPACE_TRACE_PRICE_MODEL`, `WORKSPACE_TRACE_PRICE_VERSION` och input-/outputpriser i USD per miljon token. Cacheanvändning kräver även `WORKSPACE_TRACE_PRICE_CACHED_INPUT_USD_PER_MILLION`. Saknat/ogiltigt pris ger `cost:null`. Andra prisnivåer och rabatter omfattas inte. För containerbruk kräver dessa avancerade överstyrningar ett uttryckligt miljötillägg i Compose.

## Kvalitetspoäng

Granska svaret i BIM-appen mot separat facit och frysta källor. Koppla bedömningen till trace-ID från stream-svaret eller strukturloggen:

```sh
.venv/bin/python -m workspace.core.observability score TRACE_ID --correctness 1 --source-support 0.5
```

Ersätt `TRACE_ID` med 32 gemena hextecken. Värdena är 0–1 och kan skickas var för sig: `1` = helt korrekt/fullt källstöd, `0` = underkänt. Mellanvärden kräver samma granskningsregel mellan körningar. Inga poäng sätts automatiskt. Samma trace/mått återanvänder score-ID för rättningar. CLI köar poäng och tömmer kön; kontrollera faktisk leverans i Langfuse.

Svarstext exporteras inte. Granskaren använder BIM-appens svar/källor och ID-kopplingen. Dataset, LLM-domare och representativt A/B-prov ingår inte. [Langfuses utvärderingsmodell](https://langfuse.com/docs/evaluation/overview).

## Drift och datagräns

SDK laddas först vid aktiverad export och skickar i bakgrundskö. Initierings-/uppdaterings-/exportfel får inte stoppa chatten; vår varning innehåller ingen SDK-feltext. API och separat worker tömmer kön vid normalt avslut. Tvingat processavslut kan förlora köade mätningar.

Payloaden innehåller tillåtna mått, hashade request-/konversations-/meddelande-/byggnads-/jobbidentiteter och genereringens konfigurerade modellnamn. Inga promptar, svarstexter, källtexter, bilder, API-nycklar eller autentiseringsheaders ingår. SDK får separat OpenTelemetry-provider och exporterar bara sina observationssteg. Ingen frontendnyckel eller ny utvecklarendpoint. Lagringstid och åtkomst styrs i Langfuse-projektet.

Relation: `main.py`/`model_analysis_jobs.py` → `RequestTrace` → Langfuse SDK/OpenTelemetry → projektet. API-/workerlivscykel → `shutdown_langfuse`. Operatörens CLI → projektkontroll eller granskade poäng.
