# BJT Study App - TODO

## Current status

- Initial card model, JSON deck, and SQLite card store are in place.
- The Textual study loop, append-only review log, and offline system-voice TTS are implemented.
- Build format: Python desktop TUI.
- Runtime baseline: Python 3.11+; SQLite uses the Python standard library.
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
- [x] Keep QR packets readable and unencrypted; encryption is out of scope.
- [x] Curate an initial word list.
- [x] Confirm the TUI and TTS dependencies (Textual and pyttsx3).

## First milestone: local card runner

**Goal:** study a few sample cards entirely inside the TUI.

1. [x] Create the Python project structure.
2. [x] Define the card JSON format.
3. [x] Add 20–30 curated sample cards.
4. [x] Implement an immutable SQLite card table.
5. [x] Implement card display and answer reveal.
6. [x] Add number-key MCQ navigation.
7. [x] Add `L` to save a card for later.
8. [x] Add `T` to play TTS through an installed Japanese system voice.
9. [x] Add `A/H/G/E` review ratings.
10. [x] Add basic review-result persistence in an append-only event log.
11. [x] Add focused tests for the first review loop.

Do not begin QR synchronization, advanced scheduling, or data curation until this milestone is usable.

## Later milestones

- [x] Milestone 2: Import/export and card editing
  - [x] Import CSV rows as complete cards or incomplete custom-card drafts.
  - [x] Edit drafts later; confirm readings and meanings before study.
  - [x] Export and restore custom cards as JSON.
  - [x] Add personal notes and known/suspend/skip states.
  - [x] Improve validation for missing readings and ambiguous cards.
- [x] Milestone 3: Spaced-repetition scheduling
  - [x] Derive SM-2 ease, repetitions, intervals, phases, and due timestamps from review events.
  - [x] Queue due cards and enforce the configurable daily new-card limit.
  - [x] End each session after its due-card queue is complete.
  - [x] Expose per-card schedule state for review-history queries.
- [x] Milestone 4: Initial 500-card curated list
  - [x] 300 essential cards
  - [x] 150 domain cards
  - [x] 50 sentence-pattern cards
  - [x] Tier metadata and SQLite persistence
- [x] Milestone 5: Sentence, meaning, and listening study modes
  - [x] Rotate kanji, kana/romaji, meaning recall, MCQ, sentence, and listening modes.
  - [x] Add a session option to exclude listening practice from mode rotation.
- [x] Milestone 6: Offline QR packet export/import
  - [x] Use gzip-compressed, unencrypted JSON packets.
- [x] Milestone 7: Report card, statistics, and daily goals
- [x] Milestone 8: Device-aware merge and backup/restore
  - [x] Event-ID de-duplication
  - [x] Lamport clock ordering
  - [x] Conflict-safe custom-card reconstruction
  - [x] Snapshot export
  - [x] Backup and restore commands
  - [x] Device identification
- [x] Milestone 9: Expand to 1,500–2,500 cards
  - [x] Reach a 1,500-card J1 candidate bank
  - [x] Add J1 formal expressions and keigo patterns
  - [x] Add legal, financial, IT, and sector vocabulary
  - [x] Add rare-word and confusing-pair metadata

## Study-flow follow-ups

- [x] When an answer is wrong, show the selected answer in red and the correct answer in green.
- [x] Allow `Space` to advance to the next question after the answer is revealed, without requiring a review rating.
- [x] Prioritize unseen, least-reviewed, and low-mastery words; vary ties so each launch does not repeat the same sequence.

## Milestone 7 report card

- [x] Add a report-card page with daily/weekly reviews, answer accuracy, study time, due/saved/new/mastered/struggling counts, and study streak.
- [x] Show per-word review count, recent accuracy, rating history, and last-reviewed date.
- [x] Provide difficult-word and aced-word lists, ranked by recent mistakes/Again-Hard ratings and sustained correct/Good-Easy reviews.
- [x] Allow the per-word report to be sorted or filtered by review count, accuracy, last reviewed, and study state.
- [x] Support configurable daily review and study-time goals with report progress.

## Definition of done for the first milestone

The app is complete for Milestone 1 when:

- [x] It starts in the terminal with `uv run bjt-study`.
- [x] It loads cards from the bundled JSON deck into local SQLite.
- [x] It shows a card and reveals the answer.
- [x] Number keys select a MCQ answer.
- [x] Keyboard actions work without a mouse.
- [x] TTS plays Japanese audio when a Japanese system voice is installed.
- [x] Reviews, answers, and saved-card changes are recorded in the local event log.
- [x] `L` saves a card for later.
- [x] Saved and reviewed progress is restored from the event log on the next run.
- [x] Automated tests cover card loading and a basic review.
