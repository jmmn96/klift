# 0040. Give each account a ceiling on what it can store

- **Status:** Accepted
- **Date:** 2026-12-23
- **Related:** issue #91, #51

## Context

With more than one user, one account must not be able to fill the database for everyone. The API limits the size of one request, but not
how many there are.

## Decision

`app/limits.py` holds the most rows of each kind that one account can have. A request that would go over it gets a 409 that says what is
full. A CSV import counts as well, and its preview says so. Changing or deleting is always possible.

The numbers are a judgement, far above real use: 60,000 lifts is eight a day for 20 years, 20,000 sessions is two a day for 27 years.
Raising one is one line.

Names of exercises and WODs may use any script. `slugify` keeps the letters of all of them, and refuses a name without letters or digits.
A value Postgres can't store (an id out of range, a zero byte in a text) gives a 422.

## Options considered

| Option | For | Against |
|---|---|---|
| Count the rows before adding one | Simple, exact enough, no migration | One small count for each new row, over an index |
| A trigger or a counter table in Postgres | Can't be passed by two requests at once | More to maintain; a few rows over the ceiling do no harm |
| A limit on requests per user | Also protects the CPU | HTTP APIs can't do it per user; it belongs to the AWS side (#97) |

## Consequences

- Two requests at the same moment can pass the ceiling by a row or two. That is fine.
- A new table with a user's rows needs a line in `CEILING`.
- Custom exercises with accents made before this keep their old slug. The same name could be made once more; nothing else reads it.
