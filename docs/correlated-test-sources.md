# Källor för samband mellan IFC, ritningar och andra handlingar

Kontrollerat 2026-10-23. **Börja med Dental Clinic.** Sju tillhörande PDF-original är nu hämtade och kontrollerade. Två är planritningar; övriga innehåller installationsritningar, utrustningslista och provrapport. Befintliga IFC-original bevaras. Ingen appimport eller AI-utvärdering har körts.

Tidigare svenska SKR-/OVK-underlag hör till andra byggnader. De får inte användas som Dental-/DigitalHub-handlingar. [Tidigare dataluckor](../bim-data/docs/data-gaps.md) beskriver utgångsläget.

[Testplanen](cross-document-test-plan.md) anger datagrind, positiva/negativa kontroller och mätetal. [Mercellanalysen](mercell-value.md) beskriver ett senare spår för riktiga nordiska projektunderlag.

## Rangordning och faktisk åtkomst

| Prioritet | Källa | Belagt innehåll från samma projekt | Status och begränsning |
| --- | --- | --- | --- |
| 1 | [buildingSMART Medical-Dental Clinic](https://github.com/buildingsmart-community/Community-Sample-Test-Files/tree/7ddf57a201f88a0c213d5322b02ed15e94a60a40/IFC%202.3.0.1%20%28IFC%202x3%29/Medical-Dental%20Clinic) | A/K/el/HVAC/VS-IFC, COBie design/handover, O&M-arkiv med planritningar och driftunderlag | **Sju PDF hämtade.** Befintliga lokala modeller kan användas. Samma byggnad styrks även av rums-ID; gemensam revision återstår. |
| 2 | [Nordic Innovation BIM4LCA](https://www.nordicsustainableconstruction.com/knowledge/2024/august/bim4lca-files) | Nordiska exempelbyggnader med A/K/HVAC/el, specifikationer och material-/produktlistor | **Utgivarsida och filförteckning verifierade.** Inga paket hämtade. Plan-PDF/DWG inte belagda. |
| 3 | [RWTH DigitalHub](https://publications.rwth-aachen.de/record/809124/) | Befintliga fyra disciplin-IFC plus [teknisk rapport, 17 sidor](https://publications.rwth-aachen.de/record/807912/files/807912.pdf) | **Rapport läst via webben**, inte hämtad lokalt. Passar rapport→modell, men rapporten innehåller modellbilder/tabeller, inga belagda planritningsblad. |
| 4 | [Sixty5/S1, utgivarens förteckning](https://github.com/buildingsmart-community/Community-Sample-Test-Files/blob/7ddf57a201f88a0c213d5322b02ed15e94a60a40/IFC%202.3.0.1%20%28IFC%202x3%29/SDK%20-%20S1/README.md) | IFC, A-/K-/HVAC-ritningar, BIM-avtal, skanning och 4D-planering | **Blockerad kandidat.** Tre prövade ritnings-/avtalslänkar gav HTTP 404. Filinnehåll och revision kan inte verifieras. |

Ingen källa är här godkänd som komplett, samordnad och revisionsmatchad leverans. Rangordningen avser användbarhet för nästa avgränsade test.

## 1. Dental Clinic: verkligt litet startpaket

Utgivarens [projektbeskrivning och licens](https://github.com/buildingsmart-community/Community-Sample-Test-Files/blob/7ddf57a201f88a0c213d5322b02ed15e94a60a40/IFC%202.3.0.1%20%28IFC%202x3%29/Medical-Dental%20Clinic/README.md) beskriver en anonymiserad verklig klinik med simulerade konsultmodeller. Det är därför lämpligt som testdata, men inte ett verifierat relationshandlingspaket. Utgivaren anger CC BY 4.0 för filerna i projektmappen och attribution: **BSI (2020), “Medical-Dental Test Files,” buildingSMART International**, med källänk och ändringsuppgift vid bearbetning. Ingen separat rättighetsgranskning av varje tillverkares manual i ZIP-arkivet har gjorts.

PDF-filerna ligger i det publika [2013-10-09-ClinicOM.zip](https://media.githubusercontent.com/media/buildingsmart-community/Community-Sample-Test-Files/7ddf57a201f88a0c213d5322b02ed15e94a60a40/IFC%202.3.0.1%20%28IFC%202x3%29/Medical-Dental%20Clinic/2013-10-09-ClinicOM.zip), publicerat i samma projektmapp som IFC-filerna. Arkivet är 146 599 757 byte; publicerad LFS-SHA-256 är `b11d6fe844bc7120968ff7831f420819ad6d9bdbfd0e2f345e7f30c7f6a72cb1`. **Hela arkivet hämtades inte.** Katalog och utvalda komprimerade poster lästes genom HTTP Range med status 206.

| Oförändrat lokalt original | Byte | Sidor | Möjligt samband |
| --- | ---: | ---: | --- |
| [FirstFloorPlan](../bim-data/raw/correlated-sources/dental-clinic/V1-SD-01-FirstFloorPlan.pdf) | 80 830 | 1 | Planlayout, rumsnamn/-nummer, utsatta mått |
| [SecondFloorPlan](../bim-data/raw/correlated-sources/dental-clinic/V1-SD-01-SecondFloorPlan.pdf) | 53 746 | 1 | Andra våningens layout och rum |
| [HVACPiping1stFloor](../bim-data/raw/correlated-sources/dental-clinic/V2-SD-05-HVACPiping1stFloor.pdf) | 135 421 | 1 | Installationsritning mot plan och HVAC-modell |
| [HVACPiping2ndFloor](../bim-data/raw/correlated-sources/dental-clinic/V2-SD-05-HVACPiping2ndFloor.pdf) | 134 745 | 1 | Installationsritning på andra våningen |
| [MechanicalRoom1E15](../bim-data/raw/correlated-sources/dental-clinic/V2-SD-05-MechanicalRoom1E15.pdf) | 32 203 | 1 | Detaljritning→rum 1E15; apparatbeteckningar |
| [EquipmentList-OCR](../bim-data/raw/correlated-sources/dental-clinic/V1-SD-10-EquipmentList-OCR.pdf) | 173 934 | 11 | Beteckning, placering och fabrikat; OCR-text finns redan i originalet |
| [FieldTestReport-AHU1](../bim-data/raw/correlated-sources/dental-clinic/V2-SD-09-FieldTestReport-AHU1.pdf) | 919 108 | 26 | Aggregatbeteckning, provvärden och plats; skannad rapport |
| **Totalt** | **1 529 987** | **42** | |

Originalposterna ligger under `doc/` i ZIP-arkivet och behåller samma filnamn lokalt. Varje hämtad PDF matchar arkivets storlek och CRC32; SHA-256 finns i [hämtningsbeviset](../bim-data/research/correlated-sources/dental-clinic/download-evidence.json). Detta verifierar posterna mot den lästa katalogen, **inte hela arkivets SHA-256**, eftersom hela ZIP-filen inte hämtades. [Katalogen](../bim-data/research/correlated-sources/dental-clinic/archive-entries.json) innehåller 497 poster.

### Konkret identitetsbevis och revisionsgräns

- Den visuellt granskade detaljritningen visar **CENTRAL MECH. RM. 1E15**, angränsande **GAS STORAGE 1E15A** och rubriken **MECHANICAL ROOM 1E15 PLAN**. Befintlig `arc.ifc` har `IfcSpace` **1E15 / CENTRAL MECH. RM.**, GUID `0ztdC3L1HAzhbhMHypqc7F`, samt **1E15-A / GAS STORAGE**. Kombinationen styrker samma byggnad bättre än gemensamt filnamn.
- Provrapportens sida 1 anger **Medical/Dental**, **AHU-1**, **RAF-1** och plats **2D-05**. IFC har **2D05 / MAIN MECHANICAL ROOM**, GUID `0ClPCUC7jCQRnj1dhupHXo`. Bindning mellan `2D-05` och `2D05` är ett granskningsbart förslag. Direkt AHU-1-träff i HVAC-modellens `Name`/`Tag` saknas; en specifik aggregatkoppling är inte bevisad.
- Rapportens tryckta testdatum är `6/3/02`. Arkivnamnets datum 2013 och repo-commit är distributionsmetadata. De bevisar inte samma byggnadsrevision som IFC. Ritningshuvud med gemensam revisionsbeteckning har inte belagts.

[IFC-kontrollen](../bim-data/research/correlated-sources/dental-clinic/ifc-identity-check.json) innehåller originalhashar och rumsidentiteter. [Visuell QA](../bim-data/research/correlated-sources/dental-clinic/visual-qa.json) skiljer de tre faktiskt granskade sidorna från de 42 renderade. Poppler saknades; befintlig PyMuPDF användes. Ingen OCR kördes. Planbladen gav endast 134 respektive 243 texttecken; rumskoder kan därför saknas trots ett befintligt textlager. OCR som enbart aktiveras för textsaknade sidor löser inte säkert den luckan. Utrustningslistan gav 13 521 texttecken. Installationsbladen och provrapporten behöver bildläsning/OCR. Tillgängliga filer är således inte ett färdigt positivt chattprov: kontrollera extraktion och bygg manuellt facit först.

### Använd tillsammans med rätt befintliga IFC

Arkitektur: [Dental Clinic i nuvarande datakit](../bim-data/docs/datasets/dental_clinic.md). Ventilation/VS/el: **de separata buildingSMART-exporterna från D-091**, med egna revisioner enligt [återhämtningsrapporten](../bim-data/reports/dental-mep-recovery.json). Använd inte den korrupta äldre samlingsfilen `mep.ifc`. Både PDF och disciplinexporter kommer från samma låsta buildingSMART-commit, men det är fortfarande inget revisionsbevis mellan handlingarna.

Rekommenderat första prov: importera endast de två planbladen och detaljbladet 1E15 i en separat Dental-testbyggnad med befintlig A-modell. Granska våning, rumsnummer och minst tre lägesankare manuellt. Frys sedan godkända samband som facit. Lägg därefter till HVAC-blad, utrustningslista och sist provrapporten. Första frågan kan vara: **Vilket IFC-rum motsvarar CENTRAL MECH. RM. 1E15 på detaljritningen?** Svaret ska redovisa både PDF-sida och IFC-GUID samt osäker revision. Testplanen och facit ska hållas utanför sökindexet.

## 2. Nordiskt nästa steg: BIM4LCA

[Nedladdningssidan](https://www.nordicsustainableconstruction.com/knowledge/2024/august/bim4lca-files) erbjuder `ARCH.zip`, `STRUCTURAL.zip` och `HVAC.zip` under CC BY-SA 4.0. El ligger i HVAC/MagiCAD-mappen. Det är två modellerade exempelbyggnader, bostad och kontor, vardera i trä-/betongvariant enligt finska regler. Samma planlayout mellan materialalternativ gör dem användbara för kontrollerade jämförelser, men alternativen är inte kronologiska revisioner av en verklig byggnad.

[Rapportens bilaga C–D](https://pub.norden.org/us2024-439/appendix.html) förtecknar exempelvis `ARK_NordicLCA_Housing_Timber_BuildingPermit_Revit.ifc`, `HVAC_NordicLCA_Housing_Timber_BuildingPermit.ifc` och `ELE_NordicLCA_Housing_Timber_BuildingPermit.ifc`. BIM-specifikationer beskriver bland annat program, koordinater, plan och relaterade materiallistor. Välj en byggnad, materialvariant och fas konsekvent. Nästa kontroll: selektiv arkivförteckning och rättighetsmetadata före hämtning. Plan-PDF/DWG och enskilda paketfiler är ännu inte kontrollerade här.

## 3–4. Rapportkomplement och blockerad komplett kandidat

**DigitalHub:** [rapporten](https://publications.rwth-aachen.de/record/807912/files/807912.pdf) beskriver samma fyra discipliner och innehåller klass-/antalstabeller. Den kan ge ett enkelt kompletterande dokumentprov med redan lokala IFC. Ingen planritningskälla hittades i de granskade primärsidorna.

**Sixty5/S1:** projektutgivaren publicerar en bredare materialförteckning under CC BY 4.0. Men [A-ritningar](https://app21.connect.trimble.com/tc/api/2.0/s/PT5D5vzIcOTxVFVv6IZvsarAgIgfh34HBcmKnUUkdYX3Q3gPv5aOkFhsPbs8CAPf/download), [HVAC-ritningar](https://app21.connect.trimble.com/tc/api/2.0/s/o04jx93za5otnwU7NkRTynzIg4sYTw0xOTQioRfeVPlVn-c_F6Mek1cE9qX-6sdb/download) och [BIM-avtal](https://app21.connect.trimble.com/tc/api/2.0/s/mASAYbqdwDLtV6erjJcCY2uXCdVhcBoPI_PEkHamzVRXPSvQDRTy8jaei-bG_2Aj/download) gav alla **HTTP 404 vid HEAD-kontroll**. Ingen paketnedladdning eller GET-kontroll gjordes. Begär reparerade publika länkar från utgivaren innan detta blir testpaket; någon kontakt har inte skickats.

Duplex har också [COBie och produktdokument](https://github.com/buildingsmart-community/Community-Sample-Test-Files/tree/7ddf57a201f88a0c213d5322b02ed15e94a60a40/IFC%202.3.0.1%20%28IFC%202x3%29/Duplex%20Apartment), men matchade planblad belades inte där. Projektet är dessutom befintlig holdout. Använd det inte för promptjustering; Dental ger ett friare första utvecklingsprov.

## Leveransens gräns

Detta är källresearch med ett verifierat lokalt PDF-urval. Inga gamla manifest, original eller appdata har ändrats. Ingen automatisk sidkoppling, geometrisk inpassning, AI-korrekthet eller revisionsjämförelse är godkänd genom leveransen. Metadata ligger separat i `bim-data/research/correlated-sources/`; original och renderat läsunderlag i den redan ignorerade `bim-data/raw/correlated-sources/`.
