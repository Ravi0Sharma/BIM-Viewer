# A/B: nuvarande chatt mot förbättrad BIM-sökning

**Status: underlag förberett, jämförelsen inte körd.** Användaren valde denna jämförelse 22 oktober 2026. Uppdraget gäller data/testunderlag; variant B har inte implementerats genom dataleveransen. Inga svar, vinster eller tidsmätningar har skapats som låtsasresultat.

Senare samma dag implementerar D-066–D-068 B0/B1: anteckningssökning, revisionsjournal och generationsbundna källor. Detta är en del av utbyggnaden, inte en körd A/B-variant eller full IFC-/hybridimplementation. A nedan avser D-059:s beteende; frys en reproducerbar A-installation/kodidentitet före jämförelsen. Aktuell app med anteckningssökning ska inte felmärkas som oförändrad A.

## Vad jämförs?

| Variant | Beteende | Nuvarande status |
| --- | --- | --- |
| A | D-059: nuvarande chatt med lexikal PDF-/modellmanifest-sökning, högst sex utdrag och oförändrat svarsläge | Implementerad app; full semantik, anteckningshistorik och hybrid saknas |
| B | Samma chatt med förbättrad BIM-retrieval, fullare objekt-/relationsuppgifter, normaliserade enheter och generationsbundna modellkällor | Inte implementerad; fortsatt arbete enligt BIM-RAG-analysen |

Belägg för A: [service.py](../../docs/backend.md#ansvarsfördelning-d-131), `chat_scope`, `_model_results` och `retrieve`, enligt D-059. Den äldre PDF-only-baslinjen är ersatt. [BIM-RAG-analysen](../../docs/bim-rag-analysis.md#byggplan-för-objekt-anteckningar-och-utveckling) beskriver nästa byggbatch. Datakitets IFC-objektindex är läsunderlag, inte redan inkopplad sökning i appen. Ändra inte modell, prompt, parser, UI och retrieval samtidigt om syftet är att isolera retrievaleffekten. Om B även ändrar extraktion eller källkontrakt ska det anges som ett eget jämförelsesteg, inte en isolerad rankingvinst.

Frys appversion/kodhash, modellidentifierare om generering används, prompt, svarsläge, temperatur där den stöds, tokenbudget, källversioner, indexversion, top-k och maskin. Spara detta med varje `run_id`. Använd samma inställningar i A och B, förutom den uttryckligt jämförda sökvägen. Håll ett fast tak för svarstid/kostnad innan livekörning; inga externa AI-anrop gjordes i denna leverans.

## Frågor, facit och läckage

- **338 frågor:** 329 oförändrade engelska IFC-Bench-frågor och 9 egna svenska dokumentfrågor baserade på Ekerö-PDF. Svenska frågor är bearbetat testunderlag, inte frågor från kommunen. Originaltext och datum bevaras i rådata.
- **Vår split:** 269 utvecklingsfrågor (260 IFC + 9 svenska), 69 slutfrågor från hela Duplex. Duplex får inte användas för promptjustering/träning. Den utförda källdatagranskningen är inte en modell-/promptutvärdering.
- **Utgivarens split:** 159 train/170 test inom urvalet. Detta är en separat publicerad ID-split, inte vår projektbaserade holdout.
- **Korrekthet:** endast 13 verifierade IFC-referenser och 9 sidbelagda svenska frågor ingår från start. Av dessa gäller två IFC-frågor Duplex. Övriga 304 ogranskade IFC-frågor, tre felaktiga referenser och två ännu ej kontrollerade i granskningsurvalet får inte användas som säkert facit.
- **Osäkerhet:** sju granskade IFC-frågor kräver antaganden; svenska frågan om dagens status kräver att rapportens datum respekteras. Bedöm dessa separat. Kategori 4 är inte en tillåtelse att gissa.
- **Facit får inte indexeras:** `ground_truth`, reviewed_answers, answer_corrections, grading-rubric och svenska reference_answer är endast för bedömning. Körfilen [questions.jsonl](../processed/qa/ab/questions.jsonl) innehåller inga svar. Håll modeller/PDF-original i retrieval, bedömningsfiler separat.

## Genomförande när B finns

1. Skapa isolerade testinstallationer enligt projektets [utvecklingsguide](../../docs/development.md). Börja med Duplex/DigitalHub och Ekerö-PDF. Några stora filer överskrider appens 100 MB-standard; behandla dem som eget kapacitetsprov. Dental Clinic MEP är parserblockerad och ska inte gömmas som tomt lyckat index.
2. Importera samma oförändrade original i A och B. Spara manifesthash och importresultat. Varje frågas `project` och `source_files` anger tillåtet scope. Svenska rapporter är separata byggnadsunderlag.
3. Frys konfigurationen. Kör först utvecklingsdelen; ställ exakt samma fråga med tom motsvarande historik i A och B. Balansera A/B-ordning för att minska cacheeffekt. Redovisa kalla och varma körningar separat.
4. Exportera faktiska svar, hämtade källor, käll-ID/version, total svarstid, token/kostnad om tillgängligt och fel. `evaluation-template.csv` har tomma fält och är en mall, ingen utförd körning.
5. Dölj variantetiketten för granskaren och blanda svarens ordning. Granska mot original, review-metod och angivet scope. En andra granskning behövs vid tvist; dokumentera skälet. Ett innehållsmässigt rätt tal med fel enhet är fel.
6. Lås efter utveckling. Kör de 69 Duplex-frågorna en gång som separat slutprov. Gör inte nya promptändringar på dessa resultat och kalla sedan samma frågor orörd holdout.
7. Rapportera resultat per projekt/kategori, lika frågepar och feltyp. Sätt eventuella godkännandegränser före resultatgranskning; inga sådana gränser har godkänts här.

## Vad mäts?

| Mått | Bedömning |
| --- | --- |
| Saklig korrekthet | Stämmer samtliga relevanta uppgifter inom kontrollerat scope? Rätt enhet, objekt och byggnad krävs. Bara granskade referenser ingår i aggregeringen. |
| Källprecision | PDF: rätt fil/version och fysisk sida. IFC: rätt fil/version, GlobalId eller avgränsat objekturval/egenskap och reproducerbar beräkning. Att bara nämna filnamnet räcker inte. |
| Korrekt osäkerhet | Frånvarande information och antaganden framgår; inget uppskattat tal presenteras som säkert modellfaktum. |
| Svarstid | Verklig total tid i ms, p50/p95. Dokumentera fel/timeout, cacheläge och samtidighet. |
| Kostnad/resurser | Token/kr, index/importtid, toppminne och mobilprestanda sparas separat när de faktiskt mäts. Inte uppskattade från filstorlek. |

Ett svar kan ha rätt sakuppgift och fel källa. Rapportera båda. A:s begränsning till konverterad manifestmetadata ska synas; IFC-facit får inte smygas in i dokumentindex. Korrekt avstående från ett obelagt påstående är ett eget utfall, inte ett bevis att en sakuppgift har hämtats.

D-061–D-063 tillför ett separat behov av anteckningar och utveckling över tid. De 338 frågorna täcker inte detta. T17/N01–N08 får ett separat märkt scenario-set; syntetiska revisionspar verifierar teknik, inte verklig byggnadshistorik. De befintliga fråge-/facit-/splitfilerna ändras inte genom denna planering.

## Körformat och sammanställning

[study.json](../processed/qa/ab/study.json) låser fråga-/manifest-/granskningshash. [grading-rubric.json](../processed/qa/ab/grading-rubric.json) anger vilka frågor som får ingå i respektive mått. [Svenska källfrågor](../processed/qa/swedish_document_questions.csv) anger fysisk sida, sidindex och tryckt sidnummer.

Efter verklig körning och granskning: skapa en JSONL-fil per variant och split. Varje rad ska ha:

```text
case_id, run_id, answer, latency_ms, correct, citation_correct, abstention_correct, grading_evidence
```

`correct`, `citation_correct`, `abstention_correct` är JSON-booleska värden eller `null` när måttet inte gäller. `grading_evidence` anger det faktiskt kontrollerade belägget. Spara även faktisk citationspayload och körkonfiguration som extra fält eller separat körmetadata. Lägg aldrig ett exempelsvar i filerna som om en app svarat.

Från projektroten, när dessa filer finns:

```sh
bim-data/.venv/bin/python bim-data/scripts/compare_ab.py --a /sökväg/A-development.jsonl --b /sökväg/B-development.jsonl --split development --output bim-data/reports/ab-development.json
bim-data/.venv/bin/python bim-data/scripts/compare_ab.py --a /sökväg/A-holdout.jsonl --b /sökväg/B-holdout.jsonl --split holdout --output bim-data/reports/ab-holdout.json
```

Skriptet kräver samtliga frågor i vald split, samma ID i båda varianter och bedömning på berättigade mått. Det avvisar okända/dubbla ID och ogiltiga svarstider. Ogranskade facit räknas inte in i korrekthet. Utdata visar parade medel, B−A och svarstidskvantiler per projekt/kategori. Resultatet är beskrivande; skriptet gör inget påstående om statistisk signifikans eller att hela MVP:n är godkänd.
