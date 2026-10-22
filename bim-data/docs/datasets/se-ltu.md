# LTU: återbrukade byggnadsdelar med skick

Spett, Max; Gamez, Oscar; Luciani, Andrea, Luleå tekniska universitet. [Zenodo-post 15829603](https://zenodo.org/records/15829603), DOI 10.5281/zenodo.15829603. Version/publicering 2025-07-07, hämtat 22 oktober 2026. Svensk forskningskälla; objektbeskrivningar på engelska.

Hämtat **11 objekt-IFC**, en IFC-egenskapsdefinition, `Object Assessments.csv` och postens JSON-metadata: [original](../../raw/se-ltu/15829603). Samtliga 13 publicerade filers MD5 har jämförts med Zenodos API och matchar. Metadatafilens SHA-256 är lokal; kalla den inte extern källverifiering.

Varför: testa objektval, informationsruta, bedömningsdatum, skick och källkoppling. Det är lösa dörrar/fönster, inte en hel byggnad. Exempel: `Door s00 o01.ifc` har GlobalId `1vSrPEo31DsOCmAbf0urkH`; CSV och IFC anger Good, 2023-07-12 och bland annat saknat dörrhandtag/flagad färg. Visa bedömningen som dokumenterad uppgift; placera inte objektets skada i någon huvudbyggnad.

**10/11 CSV-rader** kan mappas genom exakt filnamn och en enda IfcDoor/IfcWindow i filen. IFC Name är ofta generiskt och kan inte ensamt identifiera objektet. CSV har `Window s01 o06`; hämtad IFC heter `Window s02 o06.ifc`. Sambandet lämnas olöst. För `Door s00 o01` anger CSV material Fir medan IFC anger Pine. Värdena bevaras, inget väljs som sant utan granskning. Alla jämförda skillnader finns i [mappningstabellen](../../processed/qa/ltu_object_mapping.csv) och [sammanställningen](../../reports/ltu-mapping-summary.json).

Första test: välj nämnda dörr via GlobalId; informationsrutan visar originalets skick och datum, länkar rätt underlag och redovisar materialkonflikten. Inga verkliga skadebilder eller placering i en byggnadsmodell ingår. IFC-egenskapsdefinitionen har inga IfcProduct och är avsiktligt inget visningsobjekt.

Licens: **CC BY-SA 4.0**, verifierat i [postens metadata](../../raw/se-ltu/15829603/record.json), `metadata.license.id=cc-by-sa-4.0`. Bevara attribution och delningsvillkor. [Inventarium](../../processed/ifc/se-ltu/inventory.json).
