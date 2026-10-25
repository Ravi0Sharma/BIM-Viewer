# Mercell: möjligt värde för BIM-projektet

Status: källgranskad analys, 23 oktober 2026. Ingen Mercell-integration, prenumeration eller dataimport genomförd. Användaren saknar tillgång nu. Dokumentet beskriver ett senare dataspår; de första testerna ska kunna starta med andra källor.

## Bedömning

Mercells främsta möjliga värde är att hitta **sammanhörande handlingar från riktiga nordiska byggprojekt**: modeller, planritningar, tekniska beskrivningar och kompletteringar under samma upphandling. Basdatakitet saknade matchade plan-PDF för modellernas byggnader. Ett separat [Dental-urval](correlated-test-sources.md) ger nu ett första öppet testspår; Mercell skulle kunna bredda detta med nordiska projekt. Separata svenska ritningar/OVK-underlag får inte behandlas som dokumentation till DigitalHub eller andra orelaterade modeller. [Datakitets luckor](../bim-data/docs/data-gaps.md).

Detta är en projektspecifik slutsats, inte ett löfte om Mercells innehåll. En upphandling kan omfatta flera byggnader eller bara en entreprenaddel. Gemensamt upphandlings-ID bevisar därför inte samma byggnad, våning, koordinatsystem eller revision.

## Vad offentliga källor faktiskt visar

Mercell beskriver sig som en europeisk upphandlingsplattform för köpare och leverantörer. Tender Discovery marknadsför sökning, AI-matchning och daglig bevakning. Detta är leverantörens produktpåståenden, inte en verifierad komplett byggdatabas. [Mercell Sverige](https://info.mercell.com/sv-se/), [Tender Discovery](https://info.mercell.com/sv-se/leverantoerer/tender-discovery/).

Nordisk inriktning är belagd: Mercells aktuella support beskriver marknadspaket för bland annat Sverige, Danmark, Norge och Finland. En äldre norsk paketsida namnger samma fyra länder. Det styrker ett relevant nordiskt sökspår, men varken fullständig landstäckning, inkluderade bilagor, Islandstäckning eller vilka länder en framtida svensk licens skulle omfatta. [Support om marknadspaket](https://mercell.atlassian.net/wiki/spaces/MBTNO/pages/198338740305/Ofte%2Bstilte%2Bsp%2Brsm%2Bl%2Bom%2Bgratis%2Bpr%2Bveperioder), [äldre internationella paket](https://www.mercell.com/nb-no/69349934/internasjonale-pakkeloesninger.aspx).

Två offentliga fillistor visar att relevanta kombinationer förekommer:

| Exempel | Verifierat i annonsens fillista | Möjligt testvärde; ännu inte verifierat |
| --- | --- | --- |
| Trondheim kommune: Østmarkveien ROP, upphandling 186664293, publicerad 2022 | IFC, 26,12 MB; ARK-ritningar i ZIP; planritningar med utrustning; brandritningar/brandkoncept; funktionsbeskrivning; rums-/funktionsprogram; dokumentplan. | Stark kandidat för modell ↔ plan ↔ tekniskt krav. ZIP-innehåll, disciplinbredd och filernas inbördes revisioner är okända. |
| Helse Bergen: riggområde, lasterepos och bygghiss vid Haukeland, upphandling 165678585, 2021 | IFC, 80,60 MB; planritningar i PDF; fasader; schemaritningar; funktionsbeskrivning i DOCX; PDF med frågor, svar och ändringar. | Kandidat för samband mellan modell, plan och kompletteringar. Omfattningen gäller en entreprenad vid sjukhuset; inget belägg för komplett sjukhusmodell. |

Källor: [Østmarkveien, öppnad annons och fillista](https://www.mercell.com/sv-se/upphandling/186664293/oestmarkveien-rop---totalentreprise-upphandling.aspx), [Haukeland, sökindexerad annons och fillista](https://www.mercell.com/en/tender/165678585/anskaffelse-av-riggomraade-lasterepos-og-byggeheis-til-diverse-ombyggingsprosjekter-paa-haukeland-sykehus-helse-bergen-hf-tender.aspx). Haukelands fulla sida kunde inte hämtas vid öppning; fyndet har därför lägre kontrollnivå. Inga bilagebytes hämtades i denna granskning. Filnamn och filstorlek bevisar inte innehåll, parsbarhet, åtkomst eller återanvändningsrätt. Inget av exemplen är ett färdigt testpaket.

## Vad detta skulle bidra med

Följande är föreslagna användningar, inte nuvarande Mercell- eller appfunktioner:

| Bidrag | Konkret prov i projektet | Nödvändigt facit |
| --- | --- | --- |
| Samma projekt, flera representationer | Hitta samma rum, dörr eller installation i plan-PDF och IFC. | Mänskligt verifierad PDF-sida/position ↔ exakt modellrevision/objekt; minst några säkra negativa par. |
| Flera discipliner | Koppla arkitekturens rum/schakt till ventilation, VS och värme där dessa filer verkligen finns. | Disciplintäckning, enheter, koordinater och våningar kontrollerade per modell. |
| Ritning och övrigt underlag | Koppla en beteckning eller ett krav i teknisk beskrivning/brandhandling till rätt ritning och modellobjekt. | Verifierade hänvisningar med sida, objekt och giltig handling. Ett textkrav är inte bevis för byggt utförande. |
| Kompletteringar | Testa om svaret väljer rätt underlag när en ändring ersätter ett tidigare krav. | Daterad ändringskedja och granskad påverkan. En Q&A-fil eller två liknande filnamn är inte automatiskt ett revisionspar. |
| Nordisk variation | Jämföra svensk, norsk, dansk och finsk terminologi, ritningsnummer och dokumentstruktur i separata projekt. | Språk-/projektspecifikt facit. Nationella beteckningar och krav får inte blandas. |

Appens byggnads-, dokument- och versionsmodell ger en grund för att hålla projekten åtskilda och binda källor till originalhash och generation. PDF-sidkoppling är användarbekräftad; den verifierar inte geometrisk inpassning. Chatten får textutdrag, inte en bild av den öppna 3D-vyn. Mer data räcker därför inte ensamt för att bevisa visuell ritningsförståelse. [Datamodell](../bim-main/backend/workspace/core/db.py), [sökning](../bim-main/backend/workspace/retrieval/search.py), [sidkoppling och källkontrakt](data-and-api.md#säker-sidkoppling-för-planritningar-d-084), [gotchas](gotchas.md).

## Åtkomst, export och API

**Åtkomst varierar.** Mercells support anger att grundläggande sökning kan vara gratis. Dokument kan vara offentliga, kräva registrering/intresseanmälan eller relevant prenumeration beroende på upphandling och marknad. En direkt inbjudan behöver inte kräva betalabonnemang. Detta innebär inte att projektet har tillgång nu, och ingen registrering, intresseanmälan eller provperiod har startats. [Support om gratisversion och dokumentåtkomst](https://mercell.atlassian.net/wiki/spaces/MKB/pages/198312034305/Understanding%2Bthe%2BFree%2BVersion%2Bof%2BMercell%2BBidding).

**Filhämtning finns dokumenterad.** Supporten beskriver nedladdning av enskilda dokument samt alla/valda dokument som ZIP. Den varnar också för att affärsmöjlighetens samlingsvy bara kan visa ursprungliga handlingar; senare tillägg måste kontrolleras i ändringsloggen och originalkällan. Ett hämtat ZIP-paket får därför inte märkas komplett utan sådan kontroll. [Norsk dokumentguide](https://mercell.atlassian.net/wiki/spaces/MBTNO/pages/196739596711/Tilgang%2Btil%2Banbuds-dokumenter), [dansk dokumentguide](https://support.mercell.com/space/MBTDK/196741202319/F%2Badgang%2Btil%2Budbudsmaterialet).

**API finns, men det bevisar inte en BIM-dataleverans.** Mercells support beskriver ett betalt API-tillägg för Business Plus som levererar bevakningsprofilens upphandlingsträffar i XML/JSON. Svensk tillgänglighet och avtalsomfattning är inte fastställda. Artikeln beskriver inte bilagebytes, IFC-export, komplett historik, bulkarkiv, frekvensgränser eller radering. Dessa delar förblir okända. Bygg ingen integration utifrån antagandet att träff-API:t även levererar handlingarna. [API Integration Monitoring Profile Results](https://mercell.atlassian.net/wiki/spaces/MKB/pages/197582323753/API%2BIntegration%2BMonitoring%2BProfile%2BResults).

**Kostnad är inte beslutad.** Den svenska Business Plus-sidan visar vid granskningen 3 320 SEK/månad med årlig fakturering och en licens. API-, flerlands- och AI-rättigheter kan inte härledas ur detta pris; ingen offert har hämtats. Sidan marknadsför nationell täckning, inte ett särskilt licensierat forskningsdataset. [Business Plus Sweden](https://app.mercell.com/marketing/sweden-business-plus-se).

## Rättigheter och frågor före framtida användning

Mercells svenska användarvillkorssida hänvisar till Trust-portalen. Portalen listar abonnemangs- och användarvillkor, men deras fullständiga text kunde inte hämtas i denna granskning. Ingen generell rätt för projektet att masshämta, återpublicera, indexera, skicka bilagor till en extern AI-tjänst eller träna modeller är därmed fastställd. Detta är en redovisad kunskapslucka, inte ett påstående om ett uttryckligt förbud. [Användarvillkor](https://www.mercell.com/sv-se/82047091/anvandarvillkor.aspx), [Trust-portalen](https://trust.mercell.com/).

Inför ett senare avtal behövs konkreta svar om:

- Länder, datumintervall, upphandlingstyper och bilagor som ingår; åtkomst till äldre och kompletterade handlingar.
- Rättigheter per handling för intern lagring, OCR, sökindex/RAG, extern AI-bearbetning, utvärdering och eventuell modellträning. Dessa är separata användningar.
- Vem som kan ge rättigheterna till beställarens/konsultens IFC och ritningar; en plattformslicens ensam får inte antas lösa detta.
- Tillåten manuell/bulk/API-hämtning, kvoter, spårbar källidentitet, revisionshistorik och vad som gäller efter avslutad prenumeration.
- Om resultat, korta källutdrag och testfacit får delas; hur personuppgifter, skyddsvärda byggnadsuppgifter och sekretessmarkerade bilagor ska hanteras i det avtalade urvalet.

Listan är ett framtida underlag, inte en skickad förfrågan eller en juridisk bedömning.

## Rekommenderat senare pilotupplägg

Rekommendation: utvärdera Mercell som **källa för projekturval och sammanhörande underlag** när tillgång och användningsrätt kan styrkas. Avvakta integrationsbeslut tills ett litet manuellt prov visar verkligt värde.

1. Välj ett avgränsat projekt med minst en parsbar IFC, en matchande plan-PDF och en teknisk beskrivning/rapport. Önskas alla fyra discipliner i skärmbilden måste A, ventilation, VS och värme kontrolleras separat; exemplen ovan styrker inte detta.
2. Inventera faktisk byggnad, disciplin, våning, revisionsstatus och originalkälla. Spara filhashar, hämtningstid och rättighetsstatus. Bevara ZIP-original och kompletteringar utan att skriva över äldre filer.
3. Importera endast stödda IFC/PDF till en separat testbyggnad. Bevara DOCX/DWG/XLSX som original i datakitet; direktimport till appen är inte verifierad. PDF-konvertering får egen filidentitet och dokumenterad härledning.
4. Låt en människa märka ett litet facit med positiva och negativa samband. Förvara facit skilt från sökindexet. Mät korrekta kopplingar, felkopplingar, uteblivna svar och korrekta exakta källor.
5. Bedöm nyttan mot arbetstid, filkvalitet, licens och befintliga öppna källor. Godkänn inte bredare hämtning bara för att en fillista ser lovande ut.

Verifiering för denna leverans: offentliga produktsidor, support och två kandidatlistor granskade; lokal datamodell, sökning och dokumentation lästa. Bilagor, licensavtal, API-anrop, import och sambandsprov har inte verifierats. Inga app- eller kodtester körda eftersom leveransen endast är dokumentation.
