# 0080. Have the iPhone app in English and Spanish, translated on the phone

- **Status:** Accepted
- **Date:** 2027-01-02
- **Related:** [klift-ios #158](https://github.com/jmmn96/klift-ios/issues/158), [0029](0029-iphone-app-does-what-the-web-app-does.md)

## Context

Klift is being opened to people in the UK and Spain. The iPhone app was in English only. The server
sends some English text (exercise names, planned runs, refusals), and stores names that the app
compares, so translating must not change any data.

## Decision

The iPhone app is in English and Spanish (Spain, informal "tú"), following the iPhone's language
setting for the app. English text in the code is the key, and Spanish is in String Catalogs. Built-in
exercise names are shown in Spanish, but keep the words lifters use (Snatch, Clean, WOD, benchmark
names); search finds both. What is stored, sent or compared stays English, and the app translates it
only when it shows it. Text the person typed is never changed. A test fails when a text has no Spanish.
The web app and the server stay in English for now.

## Options considered

| Option | For | Against |
|---|---|---|
| Translate on the phone when shown | No change to the server or to data; works offline | New server text shows in English until the app has it |
| Translate on the server | One place for the web app too | Changes the API, and stored names are compared by installed apps |
| A language switch in the app | Independent of the iPhone | iOS has this setting per app already |
| XLIFF and a translation service | Suits many languages | More work than one language needs; exercise names need a lifter's words |

## Consequences

Every new text needs its Spanish. A new planner title, refusal or activity title on the server needs
a line in `ServerText.swift`, and a new built-in exercise one in `SpanishNames.swift`. Benchmark WOD
descriptions and the sign-in page stay English. Widgets and alerts already written change language
when the app is opened. Revisit when the web app gets Spanish.
