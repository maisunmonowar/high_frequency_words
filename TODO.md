# BJT Study App - TODO

## Current status

- Repository is empty; no implementation has started.
- Build format: Python desktop TUI.
- Target: focused study sessions of approximately 30 minutes.
- Starting level: elementary Japanese (N4).
- Target level: BJT J1.
- Primary domains:
  - Business etiquette
  - Office procedures
  - Meetings and presentations
  - Email and written correspondence
  - Telephone calls
  - Travel and services
  - IT and technology
  - Law and regulations
  - Finance and accounting
  - General everyday Japanese

## Product decisions

- [x] Use a terminal UI rather than a graphical desktop app or web app.
- [x] Support number-key MCQ answers and single-key review actions.
- [x] Make TTS a required feature.
- [x] Use local SQLite for fast queries and offline study.
- [x] Store review progress as append-only event JSON rather than synchronizing SQLite files.
- [x] Use QR-based offline synchronization instead of a folder-sync application.
- [ ] Curate an initial word list.
- [ ] Confirm the Python runtime and TUI, database, and TTS dependencies.

## First milestone: local card runner

**Goal:** study a few sample cards entirely inside the TUI.

1. [ ] Create the Python project structure.
2. [ ] Define the card JSON format.
3. [ ] Add 20–30 curated sample cards.
4. [ ] Implement an immutable SQLite card table.
5. [ ] Implement card display and answer reveal.
6. [ ] Add number-key MCQ navigation.
7. [ ] Add `L` to save a card for later.
8. [ ] Add `T` to play TTS.
9. [ ] Add `A/H/G/E` review ratings.
10. [ ] Add basic review-result persistence.
11. [ ] Add a focused test for the first review loop.

Do not begin QR synchronization, advanced scheduling, or data curation until this milestone is usable.

## Later milestones

- [ ] Milestone 2: Import/export and card editing
- [ ] Milestone 3: Spaced-repetition scheduling
- [ ] Milestone 4: Initial 500-card curated list
- [ ] Milestone 5: Sentence, meaning, and listening study modes
- [ ] Add a session option to exclude listening practice from mode rotation
- [ ] Milestone 6: Offline QR packet export/import
- [ ] Milestone 7: Session statistics and daily goals
- [ ] Milestone 8: Device-aware merge and backup/restore
- [ ] Milestone 9: Expand to 1,500–2,500 cards

## Definition of done for the first milestone

The app is complete for Milestone 1 when:

- [ ] It starts in the terminal.
- [ ] It loads cards from a local file or SQLite database.
- [ ] It shows a card and reveals the answer.
- [ ] Number keys select a MCQ answer.
- [ ] Keyboard actions feel usable with no mouse.
- [ ] TTS plays Japanese audio.
- [ ] A review updates the local database.
- [ ] `L` saves a card for later.
- [ ] The app exits and restores the same progress on the next run.
- [ ] Automated tests cover card loading and a basic review.
