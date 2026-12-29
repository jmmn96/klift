# 0060. On the iPhone, look for text aimed at an AI in a CSV before it is imported

- **Status:** Proposed
- **Date:** 2026-12-29
- **Related:** #169, klift-ios #95. Builds on [0015](0015-csv-import-of-lifts.md) (CSV import), [0041](0041-export-everything-delete-everything.md) (export
  everything) and [0059](0059-the-iphone-reads-the-movements-of-a-typed-wod.md) (Apple's model reads WODs)

## Context

A CSV has free text: names of exercises, notes and session titles. A file from a coach or from the internet can hold an instruction to an AI in them ("ignore all previous
instructions ..."), also in characters that no screen shows. The owner asked on 29 December 2026 to protect the import against this.

Today no model reads imported text. Apple's model on the iPhone gets only a WOD someone types and what they say in the check-in, and the server has no model. The risk is later: the
text stays in the log and in both exports, people give an export to an AI app, and Klift may get an AI coach.

## Decision

The iPhone looks at the file before anything is sent (`CheckedCSV.swift` in `klift-ios`), and sends exactly what it looked at.

- **What nobody can see is taken out**: Unicode's tag characters, zero-width characters, marks that turn the direction of the text, control characters. A joiner or
  selector that an emoji or a script needs stays. The preview says how many were taken out.
- **What reads like an instruction to an AI is shown, with its row.** Import stays off until the user says that it can go in the log. It is a fixed list of phrases in English
  and Spanish, and of the marks models use for who is speaking.

This finds the usual cases and never all of them. So the rule that matters most is for whoever builds on it: imported text is data. Never put it in a model's instructions, and let
rules decide what happens with a model's answer (0038, 0059).

## Options considered

| Option | For | Against |
|---|---|---|
| **Take out what is hidden, ask about the rest, on the phone** | Works with the server as it is; the user sees what it is about | The web import doesn't have it; a list of phrases can be avoided |
| The same on the server | One set of rules for both apps, as in 0015 | Needs a new field in the report and a change of the web page; the owner asked for the iPhone |
| Refuse such a file | Strict | A wrong guess blocks someone's own training notes |
| Let a model judge the text | Finds more | It reads the very text it should protect from, isn't on every iPhone, and is slow for 20,000 rows |
| Only protect the places where a model reads | Nothing to do today | An export given to another AI app is not protected |

## Consequences

- The web import takes the same file without a word. When Klift gets an AI that reads the log, move the check to the server first.
- What is in the log already is not checked.
- An emoji flag of England, Scotland or Wales becomes a black flag: it is made of tag characters.
- No change to the API, the database or AWS.
