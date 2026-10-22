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
