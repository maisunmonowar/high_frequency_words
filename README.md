# BJT Study App

An offline terminal study app for business Japanese. It includes a 1,500-card
study bank and stores the card database and append-only study events locally.

## Requirements

- Python 3.11+
- [uv](https://docs.astral.sh/uv/)
- A Japanese system text-to-speech voice for audio playback

The app uses [Textual](https://textual.textualize.io/) for its terminal UI and
`pyttsx3` to play speech using an installed offline system voice.

## Run

```powershell
uv sync
uv run bjt-study
```

The study queue shows due cards and up to 20 new cards per day by default.
Change the new-card limit with `--daily-new-limit`:

```powershell
uv run bjt-study --daily-new-limit 10
```

Study modes rotate through kanji reading, kana-to-romaji matching, meaning
recall, multiple choice, sentence comprehension, and listening. To leave
listening out of the rotation:

```powershell
uv run bjt-study --exclude-listening
```

Or run the module directly:

```powershell
uv run python -m bjt_study_app
```

## Controls

| Key | Action |
| --- | --- |
| `1`–`4` | Choose a meaning and reveal the answer |
| `Space` | Reveal the answer; after reveal, move to the next card without rating |
| `L` | Save or unsave the current card |
| `T` | Play the Japanese reading |
| `A` / `H` / `G` / `E` | Rate the card Again, Hard, Good, or Easy and continue |
| `K` | Mark the card known and remove it from study |
| `S` | Suspend the card until reactivated |
| `X` | Skip the card for this session |
| `R` | Show or hide the report card |
| `Q` | Quit |

Install a Japanese text-to-speech voice in your operating system's speech
settings if `T` reports that no Japanese voice is available.

## Local data

By default, the app stores its SQLite card database and append-only event log
in `~/.bjt-study-app/`. Set `BJT_STUDY_DATA_DIR` to use another directory.
The curated card database is immutable; review answers, ratings, and saved-card
changes are recorded in `events.jsonl`.
Cards are prioritized by how often they have been shown and by answer/rating
history, with equal-priority cards shuffled between app launches.

## Offline QR sync

Export study events from the last 30 days as numbered QR images. Set `--since`
to an ISO-8601 timestamp with a timezone to choose another cutoff:

```powershell
uv run bjt-study export-qr .\qr-export
uv run bjt-study export-qr .\qr-export --since 2025-01-01T00:00:00Z
```

Transfer the PNG frames to the other computer (or display them on a phone and
photograph the screen), then import the images. Imports can be resumed later by
adding more frames; incomplete batches report which frames are still missing.
Imported events keep their original IDs, so importing a batch again does not
duplicate progress.

```powershell
uv run bjt-study import-qr .\qr-photos\frame-001.png .\qr-photos\frame-002.png
```

The app validates the complete packet with SHA-256 before importing it.
Incomplete frames are stored under `qr-inbox` in the local data directory until
the packet is complete. QR packets are not encrypted; only transfer progress
you are comfortable sharing. Encryption is intentionally out of scope because
the packet format is designed for small, local, offline event transfers.

## Import and edit custom cards

CSV files need a header row and a `term` column. A word can be imported with
only its term; missing details stay in a draft and do not enter study sessions
until completed and confirmed.

```csv
term,reading,meaning
見積もり,,
```

Import the file, list custom cards and drafts, and fill in missing fields:

```powershell
uv run bjt-study import-csv .\words.csv
uv run bjt-study drafts
uv run bjt-study edit custom-<id>
```

The editor prompts for card details and asks you to confirm the reading and
meaning. Press Enter to keep existing values. Choices are entered as meanings
separated by `|`; the correct choice number is one-based. Once complete and
confirmed, the card is included the next time you start studying.

Back up or restore custom cards, including incomplete drafts, as JSON:

```powershell
uv run bjt-study export-json .\custom-cards.json
uv run bjt-study import-json .\custom-cards.json
```

CSV columns besides `term` are optional: `id`, `reading`, `meaning`,
`example_sentence`, `example_translation`, `domain`, `level`, `choices`,
`answer_index`, `reading_confirmed`, and `meaning_confirmed`. `choices` is a
JSON array in the CSV cell and `answer_index` is zero-based. Blank confirmation
columns default to false.

CSV and JSON imports reject terms that are already in the curated 1,500-card
deck; exact duplicate custom cards are skipped instead of imported twice.

Set or clear a personal note from the command line. Known and suspended cards
can be reactivated with the `active` state:

```powershell
uv run bjt-study note business-001 "Review the formal usage."
uv run bjt-study note business-001 --clear
uv run bjt-study state business-001 known
uv run bjt-study state business-001 active
```

`X` skips only for the current session; `K` and `S` persist until the card is
set back to `active`.

## Report card

Show a terminal summary of reviews, answer accuracy, study time, streak, and
card counts:

```powershell
uv run bjt-study report
```

Sort or filter the per-word section:

```powershell
uv run bjt-study report --sort reviews
uv run bjt-study report --sort accuracy
uv run bjt-study report --sort last-reviewed
uv run bjt-study report --sort state
uv run bjt-study report --filter-state due
```

Press `R` during study to open the report card and press `R` again to return.

Set daily review and study-time goals (defaults: 20 reviews and 30 minutes):

```powershell
uv run bjt-study goal
uv run bjt-study goal --reviews 30 --minutes 45
```

## Backup and restore

Show the stable local device ID:

```powershell
uv run bjt-study device
```

Export all events and custom cards as a conflict-safe snapshot:

```powershell
uv run bjt-study backup .\bjt-backup.json
```

Merge a snapshot into the current local data. Event IDs are de-duplicated and
custom-card conflicts are rejected rather than overwritten:

```powershell
uv run bjt-study restore .\bjt-backup.json
```

## Test

```powershell
uv run pytest
```
