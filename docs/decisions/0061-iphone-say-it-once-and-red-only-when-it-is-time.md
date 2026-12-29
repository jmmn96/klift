# 0061. On the iPhone, explain a rule once, keep red for the moment to act, and put buttons next to their number

- **Status:** Accepted
- **Date:** 2026-12-29
- **Related:** [klift-ios #96](https://github.com/jmmn96/klift-ios/issues/96) to [#101](https://github.com/jmmn96/klift-ios/issues/101), [#171](https://github.com/jmmn96/klift/issues/171).
  For the iPhone app this adds to [0014](0014-muscle-targets-and-muscle-map.md), [0031](0031-iphone-log-one-set-at-a-time-start-from-the-body.md) and [0037](0037-iphone-four-tabs-planned-first-one-meaning-for-red.md)

## Context

The app grew by one feature at a time, and each feature brought a sentence that defends its rule. On 2026-12-28 there were 50 notes
under lists in 21 files. "Fixed rules, not AI" stood on two screens, and the rule for counting sets on three. The owner asked what
makes the app look written by an AI, and chose from a proposal with drawings.

Three things also worked against 0037. A whole rest was red, while red means "do this now" and there is nothing to do. On a new record,
sharing was the red button. In "Your week" the busiest muscle group always had a full red bar, so 4 sets looked like 20.

## Decision

For the iPhone app only:

- **A note stays only if it changes what you would do on that screen.** How things are counted is on one page, "How Klift counts". Always
  kept: privacy, that Apple's model can be wrong, advice about injury and illness, race dates, what signing out deletes, and the credits.
- **Klift talks to you:** a button never says "my". No wand and no sparkles, because suggestions follow fixed rules.
- **A rest is grey and turns red in its last ten seconds.** Then the whole screen fills again, because the little that is left of two minutes can't be seen. On the lock screen it stays grey: iOS redraws there up to two minutes late.
- **One main button:** on a new record that is Done. "Suggest a routine" stays on Today, as text.
- **− and + are on both sides of the number they change.** More sets, notes and how the lift is done are under "All sets".
- **Motion shows what changed:** plates slide onto the bar and the weight rolls. A new record loads once. Nothing moves with Reduce Motion.
- **Red bars of the week are full at 15 sets,** the same as on the body (0014).
- **"Coming up" holds plans.** What you can do about them is in a menu next to its title, unless nothing is planned yet.

## Options considered

| Option | For | Against |
|---|---|---|
| **One page with the rules** | Each rule is said once; screens are shorter | One tap away from the number it explains |
| Keep the notes, but shorter | Nothing to look for | Still a sentence under every list |
| No explanation at all | Shortest | "Why does Back have 11.5 sets?" has no answer in the app |
| **Grey rest, red at the end** | Red means one thing; the end is easy to see from a distance | Less of Klift's colour while you rest |
| Keep the red rest | The owner is used to it | Red says "now" for two minutes |
| **Bars out of 15 sets** | Two weeks can be compared, and the bar agrees with the body | Small groups have short bars in every week |
| Bars out of the busiest group | Shows the order of the groups | A quiet week looks like a hard one |

## Consequences

- A new rule for counting goes on "How Klift counts", and a changed one is changed there too.
- A test in `klift-ios` (`LookTests`) refuses "my" on buttons and titles, wands and sparkles. Whether a note is needed stays a question for the review.
- Logging another set or reading how a lift is done takes one more tap. Look again if that is in the way at the gym.
- The web app doesn't change.
