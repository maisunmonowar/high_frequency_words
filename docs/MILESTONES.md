# Milestone Plan

## Milestone 1 - Local card runner

**Build one narrow vertical slice before expanding the feature set.**

Deliver:

- Terminal app entry point
- SQLite card storage
- 20–30 sample cards
- One flashcard and one MCQ screen
- TTS playback
- Prefer a local/offline TTS engine where feasible
- Keyboard review actions
- Adaptive card ordering from review history
- Append-only event-log persistence

Implementation choices: Textual for the terminal UI and pyttsx3 for offline
speech via an installed Japanese system voice. The app reports an audio error
when no Japanese voice is available.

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

- CSV import, including incomplete custom-card drafts
- JSON export and restore for custom cards
- Editing custom cards to complete missing fields
- Reading and meaning confirmation
- Personal notes and known/suspend/skip states
- Validation for missing readings or ambiguous cards

Exit criteria:

- A static list can be imported without duplicate card data.
- Card data can be exported and restored.

## Milestone 3 - Spaced repetition

Deliver:

- SM-2 review scheduling (Again retries in 10 minutes; successful reviews start at 1 day, then 6 days)
- Due, learning, review, and saved states
- A configurable daily new-card limit (default: 20)
- Review-history queries

Exit criteria:

- Due cards appear correctly.
- Again, Hard, Good, and Easy produce meaningful intervals.

## Milestone 4 - Initial 500-card study bank

Deliver:

- [x] 300 essential cards
- [x] 150 domain cards
- [x] 50 sentence-pattern cards
- Tiering and domain tags
- Natural examples
- Verified readings or explicit confirmation markers

The list will be curated from frequency-ranked Japanese vocabulary and public, licensed, or original material. It will not copy copyrighted BJT test material.

## Milestone 5 - Study modes

Deliver:

- Kanji recognition
- Kana/romaji matching (offline conversion with pykakasi)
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

- [x] Immutable review event JSON
- [x] Gzip compression
- [x] Chunked QR export as PNG images
- [x] QR image import using the local ZXing decoder
- [x] Frame de-duplication and resumable partial batches
- [x] Missing-frame detection
- [x] SHA-256 batch verification

Encryption is intentionally out of scope for QR packets. These packets contain
only reversible, gzip-compressed JSON event data and are not confidential
storage.

The first usable packet should contain only a recent delta, not the full SQLite database.

Exit criteria:

- [x] A review session can be exported to QR frames; the default export window
  is the most recent 30 days, configurable with `--since`.
- [x] A phone photo or live phone display can carry those frames to another PC.
- [x] Importing the frames preserves every event exactly once.

Packets are gzip-compressed JSON containing event records only. Frames include
batch metadata and a SHA-256 digest of the uncompressed packet. The importer
retains incomplete frames locally so additional images can complete a batch
later. QR packet encryption is intentionally not provided.

## Milestone 7 - Report card and statistics

Deliver:

- A report-card page with summary and per-word progress
- Daily and weekly review counts
- Accuracy
- Time studied
- Saved-card counts
- Due counts
- Cards learned
- New and struggling-card counts
- Difficult-word and mastered-word lists
- Per-word review count, recent accuracy, rating history, and last-reviewed date
- Sorting and filtering by review count, accuracy, last reviewed, and study state
- Streaks

## Milestone 8 - Merge, backup, and restore

Deliver:

- [x] Event-ID de-duplication
- [x] Lamport clock ordering
- [x] Conflict-safe card reconstruction
- [x] Snapshot export
- [x] Backup and restore
- [x] Device identification

## Milestone 9 - Expanded J1-oriented bank

Deliver:

- [x] 1,500–2,500 candidate cards
- [x] J1-style formal expressions
- [x] Honorific and keigo patterns
- [x] Legal, financial, IT, and sector-specific vocabulary
- [x] Rare-word tagging
- [x] Similar-word and confusing-pair sets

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
