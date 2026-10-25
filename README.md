# BIM arbetsyta · Byggblick

GitHub: [Ravi0Sharma/Byggblick](https://github.com/Ravi0Sharma/Byggblick). Frontend, backend och datakitets kod ingår. [Git-omfattning och importhistorik](docs/development.md#git-och-importhistorik).

Körbar arbetsyta med dokument och 3D i mitten, bibliotek till vänster och chatt till höger. PDF/IFC får oföränderliga revisioner. Problem, bilagor, kamera, källor, ritmarkeringar, mått, revisionsjämförelser och granskningsförslag sparas på servern.

Aktiv appkod: `bim-main/frontend/src/main.tsx` och `workspace`, samt `bim-main/backend/workspace`. Standardläget fungerar lokalt utan AI-nyckel och visar uttryckligen källutdrag. OpenAI aktiveras separat. Modell från ritning är ett kalibrerat schematiskt genomförbarhetsprov med korrigerbara segment. [Repoinventeringen](docs/repo-audit.md) visar startkedja, fristående dataverktyg och historisk kod.

- [Starta och verifiera](docs/development.md)
- [Dokumentationsindex](docs/README.md)
- [Körda tester och begränsningar](docs/verification.md)
- [Kravspårning](docs/traceability.md) och [beslut](docs/decisions.md)
- [Granska 3D-laddningen](GRANSKA_3D_LADDNING.md)
- [Implementationsplan](IMPLEMENTATION_PLAN.md) och [krav](req.md)

API-startpunkt är `workspace.app.main:app`. Äldre databas och original migreras bara med uttryckligt `workspace.cli.legacy_import`; ingen automatisk migration eller extern driftsättning har gjorts. Den äldre appkodens status finns i [raderingsjournalen](docs/repo-audit.md#raderingsjournal-äldre-backend). Representativa kundmodeller, liveAI/S3 och containerdrift kräver fortsatt verifiering. [AGENTS.md](AGENTS.md) beskriver arbetsreglerna.
