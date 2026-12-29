# 0060. On the iPhone, refuse a CSV with instructions for an AI or a database

- **Status:** Accepted
- **Date:** 2026-12-29
- **Related:** #169, klift-ios #95. Builds on [0015](0015-csv-import-of-lifts.md) (CSV import), [0039](0039-row-level-security.md) (row-level security),
  [0041](0041-export-everything-delete-everything.md) (export everything) and [0059](0059-the-iphone-reads-the-movements-of-a-typed-wod.md) (Apple's model reads WODs)

## Context

A CSV has free text: names of exercises, notes and session titles. A file from a coach or from the internet can hold an instruction to an AI in them ("ignore all previous
instructions ..."), also in characters that no screen shows, or SQL. The owner asked on 29 December 2026 to protect the import against both, and to refuse such a file, not ask about it.

- **SQL** can't do anything today. Values go to Postgres as parameters, no query is built from text, the app's role can't change or drop tables (0003), and row-level security
  keeps to the user's own rows (0039).
- **No model reads imported text** today. Apple's model on the iPhone gets only a WOD someone types and what they say in the check-in. The risk is later: the text stays in the log and in both
  exports, people give an export to an AI app, that app may reach a database, and Klift may get an AI coach.

## Decision

**The iPhone looks at the file before anything is sent** (`CheckedCSV.swift` in `klift-ios`).

- It refuses a file with text that reads like an instruction to an AI (English and Spanish, and the marks models use for who is speaking), like SQL, or with
  four or more hidden characters in a row. It shows the rows. Nothing is sent, and there is no "import anyway".
- Fewer hidden characters come along when people copy text. They are taken out, and the preview says how many. What an emoji or a script needs stays.
- Only whole phrases and statements count, never a word that training notes have too, such as "drop set". A test has such notes, and they must pass.

**On the server the protection is how it works, not a list.** It stores the text as text. A test imports SQL in every text column and checks that nothing else changes.

**Imported text is data.** This finds the usual cases and never all of them. So whoever adds a model never puts text of the log in its instructions, and lets rules decide what happens with its
answer (0038, 0059).

## Options considered

| Option | For | Against |
|---|---|---|
| **Refuse on the phone** | The file never leaves the phone, and the answer is there at once | The web import and a direct call to the API skip it; a wrong guess blocks someone's own file until they change the row |
| Refuse on the server | One set of rules for both apps, as in 0015, and nobody can skip it | Needs a deploy; the owner asked for the iPhone. It costs the server little, so load is no reason for either |
| Ask, and let the user import it anyway | A wrong guess blocks nobody | People say yes without reading. The owner chose to refuse |
| Let a model judge the text | Finds more | It reads the very text it should protect from, isn't on every iPhone, and is slow for 20,000 rows |

## Consequences

- An export of your own lifts is refused when your notes have such a phrase. Change the note, or import it in the web app.
- The web import takes the same file without a word. Before an AI reads the log, move the check to the server.
- What is in the log already is not checked.
- No change to the API, the database or AWS.
