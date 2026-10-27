# Funktioner att tänka över

[Samlad granskningslista](docs/TODO_GRANSKNING.md): anteckningarna nedan är omsatta till U01–U20 med nuläge, nästa kontroll, möjliga åtgärder och klart-kriterier. Önskemål om AI, parser, tidsgränser och drift behöver fortfarande konkreta kontrakt; de är inte genomförda ändringar.

Kort lista över öppna produktfrågor. Nuvarande beteende finns i [chattkartan](docs/chat-function-inventory.md); byggplanen för AI-frågor står i [D-118](docs/bim-query-graphrag-plan.md) och är ännu inte införd.

- **AI för fler frågor:** Lokal `.env` är inställd på OpenAI, men vissa frågor besvaras av fasta regler och okända antalfrågor kan stoppas innan AI-anropet. Överväg en AI-planerare för sådana frågor. Ge den ett litet register över modeller, våningar och egenskaper; låt servern validera urvalet och räkna direkt från IFC. Skicka inte hela modellen som chattkontext.
- **Våningsurval i chatten:** Modellvyn skiljer våningar åt med modellversion, `indexGenerationId` och IFC-vånings-ID. Utred om samma uttryckliga urval ska kunna begränsa en chattfråga. Nuvarande chattfilter kopplar inte automatiskt till modellvyns val; se [D-127](docs/decisions.md#generationsbundet-våningsurval-som-möjlig-chattkontext).
- **Ritning till modell:** Funktionen gör ett begränsat, granskningsbart modellförslag från en kalibrerad ritning. Bestäm vilka ritningar och objekt den ska stödja och hur användaren ser osäkerheten. Den skapar inte en komplett BIM-modell.
- **PDF-sida till våning:** `PlanPageEditor` kopplar PDF-sidan till en våning.
- **Jämförelsevy:** `CompareViewport` lägger två PDF-revisioner ovanpå varandra. Man kan justera passningen och spara den. Fundera över om jämförelsen och sparad inpassning är tydliga att hitta och förstå.
- **Analyser i chatten:** Rapportanalys söker i indexerad text. Modellanalys kör en separat geometrikontroll. Bestäm hur chatten ska hitta och förklara resultaten utan att ge intryck av att varje fråga startar en analys.
- **Lazy loading:** `LazyViewport` laddar visarkoden först när den behövs. Modellens geometri laddas separat. Fundera på om målet är att få allt laddat så snabbt som möjligt.


"""Receipts for the exact indexed text considered by a report analysis."""

REPORT_BATCH_BLOCKS = 40
REPORT_SEGMENT_CHARACTERS = 1800
REPORT_SEGMENT_OVERLAP = 200
REPORT_CONCURRENCY = 3
MAX_REPORT_FINDINGS = 50
MAX_LOCAL_FINDINGS = 100
MAX_LOCAL_FINDINGS_PER_BLOCK = 5

ligger i backend analysis tänk över detta

drawing.py tolkar en PDF-ritning med AI eller lokala ritningslinjer och bygger ett preliminärt 3D-förslag av väggsegment som behöver granska - lokala riktliljner så vi behöver 

model_jobs.py startar geometrisk IFC-analys av bestämda modellrevisioner i en separat process med tidsgräns. - tids gräns det kan vara en dålig sak 

provider.py kontrollerar om AI är aktiverad, skapar OpenAI-klienten och väljer analysmodell från miljöinställningarna. " den ska alltid vara aktiverad så detta behöver ändras om 

schemas.py bestämmer hur analysfynd och ritningsmodeller ska vara uppbyggda , vi behöver kika igenom vad rag behöver och etc

såklart chatt folder behövs det gå igenom

Kan vi öka antal tools för göra denna product mer useful :"I tools.py finns fyra delar:
- plan_tools: känner igen stödda frågor.
- _levels: räknar registrerade våningsplan.
- _geometry_job: skapar geometrikontrolljobb.
- search_with_tools: kör verktygen och skickar resten till vanlig sökning."

visual_context.py hanterar frysta bilder från modellvyn eller ritningen. kopplar den till rätt revision och gör den tillgänglig för chatten.

workflow.py håller ihop varje chattmeddelande: söker underlag, väljer svarsväg, sparar svaret och strömmar det till klienten.

workspace/cli innehåller hjälpprogram för IFC-indexering, äldre dataimport, backup/återställning och jobbhantering. Där finns också avgränsad filbearbetning och offlinechattutvärdering. Det är driftkommandoN "-- HÄR kan det säker effeiktiveras hur kan gör det till embedings oxå i graph databas så vi kan få dom där ist och då kan vi göra saker där 

evaluate_chat.py`:
något som kan behöver undersökas hur effektivt är den äntligen :" [`evaluate_chat.py`](/Users/rs/Desktop/bim/bim-main/backend/workspace/cli/evaluate_chat.py): _fixture skapar testdata; evaluate provar chattens frågetolkning offline." 

Behöver ubndersöka setupen 
[`index_models.py`](/Users/rs/Desktop/bim/bim-main/backend/workspace/cli/index_models.py): index_models inventerar IFC-modeller. Med --apply skapar index_version ett nytt semantiskt index.

ehöver detta finnas kkvar?? 
[`legacy_import.py`](/Users/rs/Desktop/bim/bim-main/backend/workspace/cli/legacy_import.py): inventory läser äldre data; import_legacy gör en torrkörning som standard, eller kopierar original med --apply." b


gillar inte att det är tids begränsat
[`processing.py`](/Users/rs/Desktop/bim/bim-main/backend/workspace/cli/processing.py): run_bounded kör filbearbetning i separat process med tidsgräns.

[`blobstore.py`](/Users/rs/Desktop/bim/bim-main/backend/workspace/core/blobstore.py): lagrar filer lokalt eller i S3. så s3 ahh det har vi inte så behöver implementera railway men behöver se vad som beh.ver renas

koppla till langfuse
[`observability.py`](/Users/rs/Desktop/bim/bim-main/backend/workspace/core/observability.py): mäter förlopp och kostnad utan att spara frågetext. Kan exportera spår till Langfuse.

här ska vi använda lambaparse 
[`pdf_extract.py`](/Users/rs/Desktop/bim/bim-main/backend/workspace/documents/pdf_extract.py): extract_pdf hämtar sidtext och kör OCR på sidor utan text.

vi korrigerar kordinaterna i geo vilket kanske inte är alls okej så vi behöver se över det och välja hellre kanske en tyngre load 

gå överstrukturen på vad som behövs och vad som ska gå till lambaparse
--
workspace/documents sköter dokumentversioner, PDF-text och sidkopplingar.
- `versions.py`: sparar uppladdningar och skapar dokumentversioner.
- `pdf_extract.py`: extract_pdf hämtar sidtext och kör OCR på sidor utan text.
- `pdf_engine.py`: ställer in PyMuPDF utan layouttolkning.
- `geometry.py`: validerar sidkoordinater och räknar mått.
- `plan_pages.py`: kopplar PDF-sidor till våningar och sparar ändringshistorik.
- __init__.py: markerar Python-paketet.

--------------
workspace/jobs sköter bakgrundsjobb:
- `queue.py`: lägger jobb i kö, tilldelar dem worker-processer och hanterar lease, heartbeat och återförsök.
- `runner.py`: hämtar jobb och skickar dem till rätt bearbetare.
- `indexing.py`: bearbetar PDF- och modellfiler och publicerar färdiga indexgenerationer.
- `status.py`: formar jobbstatus för API:t och gränssnittet.
finns det effekteivering arbete som behöver göeras

----------------

behöver djup dyka
workspace/retrieval hittar och formar underlag till chatten:
- `scope.py`: fryser vilka dokumentversioner, modellgenerationer och anteckningar som ingår.
- `search.py`: söker i det frysta urvalet och sammanställer träffar och täckning.
- `lexical.py`: matchar sökord mot text och modellmetadata.
- `structured.py`: tolkar stödda antal- och egenskapsfrågor och räknar på IFC-indexet.
- `notes.py`: väljer anteckningar och rapporterade problem.
- `answers.py`: formar svar för problem och beräkningar.
Mappen hämtar källor. Själva AI-svaret hanteras i chat/workflow.py.
---------
viktigt att djupa dyka här då 
workspace/models hanterar IFC-modeller från import till analys:
- `conversion.py`: convert_model skapar visningsgeometri och modellmanifest.
- `index.py`: build_ifc_index läser IFC-objekt, egenskaper och enheter för sökning.
- `generations.py`: hämtar och fryser exakta modellgenerationer.
- `analysis.py`: analyze_models kontrollerar geometri och möjliga modellproblem.
- `parser.py`: öppnar IFC-filer.
- `bounds.py`: räknar centrum från modellgränser.


