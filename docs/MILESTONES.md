# Milestone Plan

## Milestone 1 - Local card runner

**Build one narrow vertical slice before expanding the feature set.**

Deliver:

- Terminal app entry point
- SQLite card storage
- 20–30 sample cards
- One flashcard and one MCQ screen
- TTS playback
- Keyboard review actions
- Basic persistence

Out of scope:

- Full word curation
- Advanced spaced repetition
- QR synchronization
- Statistics
- Import/export

Exit criteria:

- A user can launch the app.
- A user can reveal answers, answer an MCQ, save a card, play TTS, and rate a review.
- Progress survives an application restart.

## Milestone 2 - Import, export, and card editing

Deliver:

- Text and CSV import
- JSON export
- Reading and meaning confirmation
- Personal notes
- Known/suspend/skip states
- Validation for missing readings or ambiguous cards

Exit criteria:

- A static list can be imported without duplicate card data.
- Card data can be exported and restored.

## Milestone 3 - Spaced repetition

Deliver:

- SM-2 review scheduling
- Due, learning, review, and saved states
- Daily new-card limits
- Review-history queries

Exit criteria:

- Due cards appear correctly.
- Again, Hard, Good, and Easy produce meaningful intervals.

## Milestone 4 - Initial 500-card study bank

Deliver:

- 300 essential cards
- 150 domain cards
- 50 sentence-pattern cards
- Tiering and domain tags
- Natural examples
- Verified readings or explicit confirmation markers

The list will be curated from frequency-ranked Japanese vocabulary and public, licensed, or original material. It will not copy copyrighted BJT test material.

## Milestone 5 - Study modes

Deliver:

- Kanji recognition
- Kana/romaji matching
- Meaning recall
- MCQ questions
- Sentence comprehension
- TTS listening
- A session option to exclude listening practice from mode rotation

Exit criteria:

- The app can rotate through useful study modes for a 30-minute session.
- A user can disable listening practice for a session and ensure it is not selected.

## Milestone 6 - QR synchronization

Deliver:

- Immutable review event JSON
- Gzip or similar compression
- Chunked QR export
- Camera-based QR import
- Frame de-duplication
- Missing-frame detection
- SHA-256 batch verification
- Optional encrypted packets

The first usable packet should contain only a recent delta, not the full SQLite database.

Exit criteria:

- A review session can be exported to QR frames.
- A phone photo or live phone display can carry those frames to another PC.
- Importing the frames preserves every event exactly once.

## Milestone 7 - Statistics

Deliver:

- Daily and weekly review counts
- Accuracy
- Time studied
- Saved-card counts
- Due counts
- Cards learned
- Streaks

## Milestone 8 - Merge, backup, and restore

Deliver:

- Event-ID de-duplication
- Lamport clock ordering
- Conflict-safe card reconstruction
- Snapshot export
- Backup and restore
- Device identification

## Milestone 9 - Expanded J1-oriented bank

Deliver:

- 1,500–2,500 candidate cards
- J1-style formal expressions
- Honorific and keigo patterns
- Legal, financial, IT, and sector-specific vocabulary
- Rare-word tagging
- Similar-word and confusing-pair sets

# Architecture at a Glance

```text
TUI
├── card repository
├── study scheduler
├── TTS provider
├── importer/exporter
├── QR packet codec
└── event log

event JSON -> SQLite derived state
```

The local SQLite database is a queryable cache. Event JSON is the source of truth for review progress.

## Naming Convention for Future Tasks

Use small task names in this form:

```text
M1.1 Add project scaffold
M1.2 Add card JSON schema
M1.3 Add 20 sample cards
M1.4 Add card terminal screen
M1.5 Add TTS playback
M1.6 Add persisted review event
```
