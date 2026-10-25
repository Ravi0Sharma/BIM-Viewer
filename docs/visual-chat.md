# Visuell chatt, D-114

23 oktober 2026. Aktuell implementation av [D-111:s plan](visual-chat-plan.md). Separat granskning och prov redovisas i [verifieringen](verification.md). Bildtolkning är inte ett intyg om geometriska eller projekteringsmässiga fel.

## Användning

Chatten kan bifoga aktuell modellvy eller hela aktuella PDF-sidan. Förhandsbilden är märkt; en ny bild tas när frågan skickas. Bilden kan väljas bort. Byggnadsöversikten skickar ingen dold modellvy. Kamera och modellfilter sparas med modellbilden; PDF-sidan sparar fysisk sida, rotation och sidområde. Bilden skapar ingen problemplats.

Svaret kommer före underlagsdetaljerna. Källkort och rutinmetadata är hopfällda. Avbrutna svar och relevanta luckor visas fortfarande. Den skickade bilden kan öppnas från historiken och bildkällan. En bildtolkning använder `WORKSPACE_AI_MODE=openai` och konfigurerad bildkapabel `CHAT_MODEL`; sources-läget gör ingen AI-bildanalys.

Starta om backend efter koduppdateringen och ladda om klienten. Denna leverans ändrar inga befintliga AI-nycklar eller Langfuse-konton och startar inte om en befintlig produktionsprocess.

## Kontrakt och beständighet

- `POST /api/v1/buildings/{id}/visual-context` tar `kind`, `captureId`, `capturedAt`, `imageDataUrl` samt modell-/ritningsmetadata. Svaret ger beständig identitet och liten metadata.
- `GET /api/v1/visual-context/{id}` och `/image` läser det sparade underlaget. Bildhash kontrolleras mot bloblagret.
- Chattens `MessageInput.visualContextId` binder bilden till requesten. `kind:visual` är en egen källtyp med `visualContextId`; den är ingen modellpunkt eller PDF-textchunk.
- PNG: högst 6 MiB, 8192 pixlar per axel och 16 miljoner pixlar. Servern kontrollerar avkodning, ändliga metadata, tillhörighet och exakta modellgenerationer. Klientens pixlar är klientunderlag, inte en serverattest av scenens innehåll.
- Faktiskt laddade modeller används. Scen-/flikbyte under capture eller bildfiler utanför sökurvalet avvisas. Varje avbildad modells index binds till bildens generation även efter omindexering.
- Identisk request återspelar tidigare svar utan nytt AI-anrop. Retry behåller bildreferensen; nya sökningar för avbildade modeller använder samma generation. Äldre textmeddelanden stöds.
- `maintenance._referenced_blobs` inkluderar capturebilder i hashkontrollerad backup/restore. Historik/listor innehåller referenser och metadata, inte base64-bilder.

Kodkedja: `visualContext.ts` och visarna → App/WorkspaceTabHost → ChatPanel/api → schemas/visual_context/main → generationsbunden search → multimodalt provideranrop → sparade meddelanden/källöppning. Befintliga BlobStore/Entity används; ingen ny databastabell.

## Verktyg och omfattning

`chat_tools.py` ger en avgränsad deterministisk frågeplan: stödda antalfrågor, IFC-våningsplan per modell och uttrycklig helmodellkontroll kan kombineras med återstående fråga. Den genererar inte fri SQL/Python. Antal beräknas över deklarerat indexurval före källgräns. Våningsantal per modell är inte deduplicerade byggnadsvåningar.

Frontend behåller objektfilter för lokala och kvalificerade frågor. En stödd generell inventeringsfras, även som del av en blandad fråga, använder modellurvalet i stället för ett gammalt klickat objekt. Backend respekterar alltid uttryckligt skickat `objectRef`. Filurvalet breddas inte. En lokal objektfråga med bild från flera modeller kräver anpassad vy eller borttagen bild.

En uttrycklig geometrikontroll kan skapa ett beständigt modellanalysjobb från frysta revisioner. Befintlig jobblista äger progress, avbrott, fynd och granskning. Requestidentitet motverkar dubbla jobb. Ett markerat objektpar stöds inte av helmodellkontrollen och får inte beskrivas som kontrollerat. Automatisk godkänning av problem införs inte.

## Mätning

Aktuell Langfuse-integration och operatörsflöde: [D-115](langfuse.md). SDK ingår i Dockerbilden; modellnamn, separata cachetoken och granskade kvalitetspoäng stöds. Export är fortsatt valfri och kräver egna projektnycklar.

`observability.py` mäter request, sökning/verktyg, generering, källvalidering, sparning samt första provider-/användartoken. Lokala strukturloggar innehåller tillåtna mått och hashade identiteter. `WORKSPACE_TRACE_FILE` kan ange separat JSONL-fil. Saknad tokenförbrukning eller prisinformation förblir okänd.

Valfri Langfuse-export aktiveras med `WORKSPACE_TRACE_LANGFUSE=1`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` och vald `LANGFUSE_BASE_URL`. Installera tilläggsberoendet i `backend/requirements-workspace-observability.txt` i backendmiljön. Nycklar stannar i servermiljön. Inga konton eller externa exporter aktiveras av kodleveransen. SDK-/exportfel får inte stoppa chatten; råa promptar, dokument och bilder exporteras inte genom denna integration.

För lokalt beräknad USD-kostnad krävs `WORKSPACE_TRACE_PRICE_MODEL` (exakt modellnamn), `WORKSPACE_TRACE_PRICE_VERSION`, `WORKSPACE_TRACE_PRICE_INPUT_USD_PER_MILLION` och `WORKSPACE_TRACE_PRICE_OUTPUT_USD_PER_MILLION`. Cacheanvändning kräver även `WORKSPACE_TRACE_PRICE_CACHED_INPUT_USD_PER_MILLION`. Langfuses egen katalogberäkning kräver inte dessa lokala prisvariabler. Kodleveransen gissar inga leverantörspriser; belopp är beräkningar, inte fakturor. Workerjobb loggar eget trace med förälderns trace-ID för korrelation.

Offlinekontroll från `bim-main/backend`: `.venv/bin/python -m workspace.cli.evaluate_chat --output /ny/sokvag/resultat.json`. Sex syntetiska fall provar antal före källimit, tomt urval, kvalificerade/blandade frågor och geometrirouting. Rapportfil får inte redan finnas. Ingen databas, nätverkstrafik eller AI används. Detta ersätter inte [A/B-protokollet](../bim-data/docs/ab-test.md) eller verklig visuell kvalitetsutvärdering.

## Kvarstående gränser

Antalsfrågor som inte matchar den lokala grammatiken besvaras med ett statiskt förtydligande före AI-grenen. Bilden kan därför finnas som sparad källa utan att analyseras. [D-118](bim-query-graphrag-plan.md) belägger detta och föreslår ny frågeplanering; förändringen är inte implementerad.

Full aktuell PDF-sida används, inte en godtycklig skärmbeskärning. Små symboler kan kräva bättre upplösning. Bilden visar synligt innehåll; exakt kollisions-/lutningsbedömning kräver geometriskt underlag och rätt förutsättningar. Verktygsplaneraren känner ett begränsat svenskt uttrycksurval. Ny representativ A/B-utvärdering och verifiering av externa AI-svar måste redovisas separat; tester med providerstubbar bevisar kontrakt, inte modellens svarskvalitet.
