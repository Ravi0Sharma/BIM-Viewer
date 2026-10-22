# BIM arbetsyta · Byggblick

GitHub: [Ravi0Sharma/Byggblick](https://github.com/Ravi0Sharma/Byggblick). Frontend, backend och datakitets kod ingår. [Git-omfattning och importhistorik](docs/development.md#git-och-importhistorik).

Körbar arbetsyta med dokument och 3D i mitten, bibliotek till vänster och chatt till höger. PDF/IFC får oföränderliga revisioner. Problem, bilagor, kamera, källor, ritmarkeringar, mått, revisionsjämförelser och granskningsförslag sparas på servern.

Appkod: `bim-main/frontend/src/workspace` och `bim-main/backend/workspace`. Standardläget fungerar lokalt utan AI-nyckel och visar uttryckligen källutdrag. OpenAI aktiveras separat. Modell från ritning är ett kalibrerat schematiskt genomförbarhetsprov med korrigerbara segment.

- [Starta och verifiera](docs/development.md)
- [Dokumentationsindex](docs/README.md)
- [Körda tester och begränsningar](docs/verification.md)
- [Kravspårning](docs/traceability.md) och [beslut](docs/decisions.md)
- [Implementationsplan](IMPLEMENTATION_PLAN.md) och [krav](req.md)

Ny API-startpunkt är `workspace.main:app`; äldre backend, databas och original finns kvar. Ingen automatisk migration eller extern driftsättning har gjorts. Representativa kundmodeller, liveAI/S3 och containerdrift kräver fortsatt verifiering. [AGENTS.md](AGENTS.md) beskriver arbetsreglerna.
