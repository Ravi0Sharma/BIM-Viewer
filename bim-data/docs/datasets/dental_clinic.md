# dental_clinic

Rum, dörrar och komplexa installationer. Hämtat 2026-10-22T13:19:14.473562+00:00 från IFC-Bench som distributionsspegel, commit `9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa`. Utgivare: BSI (2020) Medical-Dental Test Files. [Originalkälla](https://github.com/buildingsmart-community/Community-Sample-Test-Files/tree/main/IFC%202.3.0.1%20(IFC%202x3)/Medical-Dental%20Clinic).

## Innehåll och kontroller

| Fil | Byte | Disciplin | Kontroll |
| --- | ---: | --- | --- |
| [arc.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/dental_clinic/arc.ifc) | 13,208,096 | Architecture | parsed_inventory_sample_geometry |
| [license.txt](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/dental_clinic/license.txt) | 404 | Metadata/förhandsbild | hash_signature_ok |
| [mep.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/dental_clinic/mep.ifc) | 125,780,663 | MEP | failed |
| [model_card.md](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/dental_clinic/model_card.md) | 931 | Metadata/förhandsbild | hash_signature_ok |
| [snapshot.png](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/dental_clinic/snapshot.png) | 135,719 | Metadata/förhandsbild | hash_signature_ok |
| [str.ifc](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/dental_clinic/str.ifc) | 19,375,987 | Structural | parsed_inventory_sample_geometry |

## Konkret användning

Fråga om antal rum och dörrar: 269 IfcSpace och 254 IfcDoor i arc.ifc. Kontrollera rum 2A12:s lagrade höjd 2,80 m. Röntgenrum kräver räknedefinition eftersom X-RAY ALCOVE är separat IfcSpace. MEP-filen är blockerad för import i denna parsermiljö.

## Enheter, plan och samordning

| Fil | Schema | Längdenhet till meter | Plan | Geometristickprov | Fel i stickprov/placering |
| --- | --- | ---: | ---: | ---: | ---: |
| arc.ifc | IFC2X3 | 1.0 | 4 | 24 | 0 |
| str.ifc | IFC2X3 | 1.0 | 4 | 24 | 0 |

Fullständigt [inventarium](../../processed/ifc/dental_clinic/inventory.json) och objektrader (`*.objects.jsonl`) innehåller GlobalId, typ, ärvda/egna psets, placering i meter, system och plan. IFC2x3:s generiska flödesklasser kompletteras med `type_entity_class` och `predefined_type`; lita inte enbart på `IfcPipeSegment`. Högst 24 geometriobjekt per fil har triangulerats; triangelantal/bounds gäller stickprov. IfcProduct omfattar även rum, portar och öppningar, och är inte antal unika fysiska delar.

Visuell samordning, fullständig geometri, verklig mobilprestanda och appimport är inte godkända av denna inventering. Ingen matchad svensk ritning, besiktningsrapport, skadebild eller kronologisk revision har belagts för byggnaden.

## Rättigheter

Modell: **CC BY 4.0**, kontrollerat mot hämtad [license.txt](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/dental_clinic/license.txt) och [modellkort](../../raw/ifc-bench/9ba471a3e38b353a81a1dc9ecb4aa56d2ce0a7fa/projects/dental_clinic/model_card.md). Frågor/kort från IFC-Bench: CC BY 4.0. Bevara attribution och licens vid användning. Modellkort och spegel är inte två olika byggnader. Se [attribution](../../ATTRIBUTION.md).

## Kompletterande MEP-exporter, D-091 (23 oktober 2026)

Det äldre `mep.ifc` innehåller ett block med 655 360 NUL-byte, offset 7 340 032–7 995 391, och saknad geometri kan inte härledas. Originalets SHA är oförändrad. Separata **Clinic_Electrical**, **Clinic_HVAC** och **Clinic_Plumbing** från buildingSMART-commit `7ddf57a201f88a0c213d5322b02ed15e94a60a40` tillför användbara discipliner för samma byggnad, med egna versionsidentiteter.

| Export | Originalbyte | IfcProduct | Konverterade visningsobjekt | Längdenhet till meter |
| --- | ---: | ---: | ---: | ---: |
| Electrical | 6 800 204 | 2 389 | 2 384 | 1 |
| HVAC | 26 914 597 | 11 363 | 3 967 | 0,001 |
| Plumbing | 55 834 520 | 19 650 | 6 587 | 0,001 |

Samtliga representerade produkter konverterades utan formvarningar. Numeriska world-bounds ligger i samma storleksordning/område som befintlig A/K; detta är inte en visuell eller geodetisk samordningsgaranti. IFC2X3-portar, rum och öppningar räknas separat från fysiska delar. Utgivaren beskriver disciplinerna som simulerade konsultmodeller kring en verklig anonymiserad klinik; de är inte verifierade relationshandlingar.

[Full käll-/konverteringsrapport](../../reports/dental-mep-recovery.json) har ursprungs-URL, SHA, revision, metadata och geometristickprov. [Appstatus](../../reports/data-gaps-workspace.json) visar separata modell-/versions-/jobb-ID. Originalen ligger i `raw/buildingsmart-dental/<commit>/` och återhämtas med `recover_dental_mep.py --download --convert`; detta supplement ändrar inte D-053:s låsta manifest/facit. Attribution: **BSI (2020) “Medical-Dental Test Files,” buildingSMART International**, CC BY 4.0, med [utgivarens källa/licens](https://github.com/buildingsmart-community/Community-Sample-Test-Files/blob/7ddf57a201f88a0c213d5322b02ed15e94a60a40/IFC%202.3.0.1%20%28IFC%202x3%29/Medical-Dental%20Clinic/README.md). Filerna har inte ändrats.
