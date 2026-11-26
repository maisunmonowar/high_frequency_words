# Card JSON format

The starter deck is a UTF-8 JSON array in `src/bjt_study_app/data/cards.json`.
Every object represents one immutable study card:

| Field | Type | Purpose |
| --- | --- | --- |
| `id` | string | Stable, unique card identifier |
| `term` | string | Japanese word or expression shown to the learner |
| `reading` | string | Kana reading, used for reveal and speech |
| `meaning` | string | Correct English meaning |
| `example_sentence` | string | Japanese example |
| `example_translation` | string | English translation of the example |
| `domain` | string | Business or everyday context |
| `level` | string | Study level, initially `N4` |
| `tier` | string | `essential`, `domain`, or `sentence_pattern` |
| `choices` | array of strings | Multiple-choice meanings |
| `answer_index` | integer | Zero-based index of the correct meaning in `choices` |

Card IDs are unique within a deck. The correct choice must match `meaning`.
The bundled deck contains 300 essential, 150 domain, and 50 sentence-pattern cards.
J1 cards may include `rare: true` and symmetric `confusing_pair_ids`.
SQLite seeding is idempotent: an existing ID with different content is rejected,
not overwritten. The model and loader in `bjt_study_app.cards` validate the data
without requiring a JSON Schema package.

## Custom-card drafts

CSV imports may contain only a `term`; incomplete custom cards are saved as
drafts and excluded from study sessions. The editor can fill in missing fields
later. A custom card becomes studyable after all card fields are valid and its
reading and meaning have been explicitly confirmed. Curated cards remain
immutable.
