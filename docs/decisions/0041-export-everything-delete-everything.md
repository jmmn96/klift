# 0041. Let users take everything away, and delete everything

- **Status:** Accepted
- **Date:** 2026-12-23
- **Related:** issue #92, #51; deleting the sign-in is #95

## Context

Only lifts could be exported, and nothing could be deleted as a whole. Other people's training is theirs: they must be able to take all of
it with them and to remove all of it.

## Decision

- `GET /export/all.json` gives one JSON file with every row about the user. `klift_export` is the version of the format. Fields without a
  value are left out, and an exercise or a WOD has its name next to its id. Weights are in kg, distances in metres, times in seconds.
- `DELETE /me/data` deletes all of it in one transaction. In the app the user types DELETE first. The sign-in stays, so they can start
  again.
- Both follow the tables in `app/models.py` (`app/mydata.py`). A test compares them with the database, so a new table can't be forgotten.

The file is for people and other programs. Klift imports lifts from CSV (ADR 0015) and doesn't read this file back.

## Options considered

| Option | For | Against |
|---|---|---|
| One JSON file from the tables | Complete by construction, one request | The names are the ones in the database |
| A zip with a CSV per kind | Opens in a spreadsheet | Sets, steps and routines don't fit in flat rows; a new kind is easy to forget |
| Mark rows as deleted and clean up later | A mistake can be undone | Data someone asked to delete would still be there |

## Consequences

- The answer is compressed, because Lambda can send at most 6 MB. Twenty years with 30,000 lifts of six sets is 2.5 MB (tested).
- Backups keep the deleted rows for up to 7 days (ADR 0013). The app says so.
- Another device shows its copy of the log until it reaches the server again (ADR 0023).
