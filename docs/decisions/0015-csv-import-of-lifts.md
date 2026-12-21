# 0015. Import old lifts from CSV in the export's format, all or nothing, with undo

- **Status:** Accepted
- **Date:** 2026-12-21
- **Related:** issue [#8](https://github.com/jmmn96/klift/issues/8), branch `csv-import`, ADR 0004, 0005, 0014

## Context

People come to Klift with years of lifts in another app, a spreadsheet or a notebook. Records,
history and the muscle map only help once those lifts are in the log. Typing them in one by one
is not realistic, so we need a file import with a fixed set of fields.

Constraints that shaped the design:

- The API runs on Lambda behind API Gateway: 29 s per request, 6 MB request body.
- Aurora may be asleep and take up to ~15 s to wake (ADR 0001, review finding F5).
- Records are real rep maxes and ignore warm-ups (ADR 0005); muscle work counts working sets
  (ADR 0014). Imported lifts must follow the same rules, so they must be ordinary lift entries.
- The front end has no build step, and an iOS app will use the same API later.
- Klift already exports lifts as CSV: `date, exercise, set, weight_kg, reps, rpe, side, warmup, notes`.

## Decision

**Format.** The import reads the export's format, so an export imports as it is. One row per set,
a header row, columns in any order. Required: `date` (YYYY-MM-DD only), `exercise`, `weight_kg`,
`reps`. Optional: `set`, `rpe`, `side`, `warmup`, `notes`. An unknown column is an error, not
ignored, so a `weight_lb` column cannot be dropped without anyone noticing. kg only. The file
must be UTF-8; comma, semicolon and tab separators are accepted.

**Grouping.** Rows become lift entries in file order. A new entry starts when the date or the
exercise changes, or when `set` does not go up. This keeps two separate entries of the same
exercise on one day apart when an export is imported again.

**Matching exercises.** A name matches, ignoring case, spacing and `&`/`and`, the names of the
exercises the user can see (built-in and their own), then their aliases. Names that match
nothing are refused unless the request says `create_missing=true`. Klift then creates them as
custom exercises in the category `Imported`, with equipment `other` and no muscles.

**API.** `POST /api/v1/import/lifts.csv` takes the file as the request body (`text/csv`).
The server parses it, so a future iOS app gets the same rules. With `dry_run=true` it returns a
report (lifts, sets, date range, duplicates, unknown exercises, the first 50 errors with row and
column) and writes nothing. The web app always runs the dry run first. Without `dry_run`, the
import happens in one transaction: one bad row and nothing is written.

**Duplicates.** A lift already in the log (same date, exercise and sets) is skipped, one for one,
so importing the same file twice adds nothing.

**Undo.** Each import gets a UUID, stored in a new nullable `import_id` column on `lift_entries`
and on `exercises` (migration 003, additive only, per ADR 0004).
`DELETE /api/v1/imports/{id}` deletes the lifts of that import, edited since or not, and the
exercises it created unless other lifts use them now.

**Limits.** 2 MB and 20,000 sets per file, 60 sets per lift (the same as a lift entered by
hand). Locally, 20,000 sets import in 1.5 s.

## Options considered

| Option | For | Against |
|---|---|---|
| Server parses CSV, dry run then all-or-nothing (chosen) | One set of rules for web and iOS; tested in pytest; the user sees every problem before anything is saved | The file travels to the server twice (preview, then import) |
| Browser parses CSV, sends JSON to a bulk endpoint | Reuses `EntryIn` checks; no CSV code on the server | CSV parsing again in the iOS app; harder to test with no JS test setup |
| Import the good rows, report the bad ones | Fewer round trips | Half an import is hard to fix and hard to undo; re-importing the fixed file has to rely on duplicate detection |
| Our own format with more fields (equipment, category) | Could create exercises in full | Not the export's format, so no round trip; more for users to learn |
| Accept other apps' formats (Strong, Hevy) | Easier for those users | Every format needs its own mapping, units and exercise names; better added later, one at a time |
| Create unknown exercises without asking | One less step | Typos and other apps' names ("Squat (Barbell)") turn into duplicate exercises with split history |
| Undo by deleting the lifts in the date range | No schema change | Would also delete lifts entered by hand in that range |
| Accept lb with a unit column | Imports from US apps as they are | Breaks the kg-everywhere rule; lb can be converted in the spreadsheet first |

## Consequences

- An export is now also a backup format: export, then import on a new account.
- Exercises created by an import have equipment `other` and no muscles. They don't show on the
  muscle map until the user sets their muscles. The API has no way to change equipment yet.
- Weights converted from lb usually have many decimals; they are rounded to 0.01 kg.
- `/bootstrap` returns the latest 2,000 lift entries. After a large import that response can
  reach a few MB (2.3 MB locally for 2,000 entries with 8 sets each), against Lambda's 6 MB
  limit. If imports get bigger than this, `/bootstrap` should send less (a date window or
  pages) and History should load older lifts when it needs them.
- A first import after a long pause may wait for Aurora to wake. The dry run comes first and
  wakes it, so the import itself normally starts on a running database.
- Revisit if users ask to import from a specific app, to import WOD results or weigh-ins, or if
  files need to go past 20,000 sets (then: upload to S3 and import in the background).
