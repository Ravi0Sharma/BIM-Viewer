# Funktioner att tänka över

Kort lista över öppna produktfrågor. Nuvarande beteende finns i [chattkartan](docs/chat-function-inventory.md); byggplanen för AI-frågor står i [D-118](docs/bim-query-graphrag-plan.md) och är ännu inte införd.

- **AI för fler frågor:** Lokal `.env` är inställd på OpenAI, men vissa frågor besvaras av fasta regler och okända antalfrågor kan stoppas innan AI-anropet. Överväg en AI-planerare för sådana frågor. Ge den ett litet register över modeller, våningar och egenskaper; låt servern validera urvalet och räkna direkt från IFC. Skicka inte hela modellen som chattkontext.
- **Ritning till modell:** Funktionen gör ett begränsat, granskningsbart modellförslag från en kalibrerad ritning. Bestäm vilka ritningar och objekt den ska stödja och hur användaren ser osäkerheten. Den skapar inte en komplett BIM-modell.
- **PDF-sida till våning:** `PlanPageEditor` kopplar PDF-sidan till en våning.
- **Analyser i chatten:** Rapportanalys söker i indexerad text. Modellanalys kör en separat geometrikontroll. Bestäm hur chatten ska hitta och förklara resultaten utan att ge intryck av att varje fråga startar en analys.
- **Lazy loading:** `LazyViewport` laddar visarkoden först när den behövs. Modellens geometri laddas separat. Håll de två laddningarna isär när ni bedömer väntetid och vad som ska visas.
