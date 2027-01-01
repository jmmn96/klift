# 0076. Use Xcode Cloud to check the iPhone app's pull requests

- **Status:** Accepted
- **Date:** 2027-01-01
- **Related:** [#192](https://github.com/jmmn96/klift/issues/192), [klift-ios #146](https://github.com/jmmn96/klift-ios/issues/146),
  [klift-ios #147](https://github.com/jmmn96/klift-ios/pull/147), [0026](0026-iphone-app-in-swiftui.md)

## Context

A PR in `klift-ios` could only merge after GitHub's `check`: the KliftKit tests and a build of the app. GitHub often has no free Mac. It then drops the run
after 15 minutes, and a second workflow starts it again, up to eight times. With a Mac it took 7 to 9 minutes (four runs, 30 December and 1 January).

The Apple Developer membership includes 25 hours of Xcode Cloud a month. The first PR there took 1 minute 36 seconds for the same work.

## Decision

**Xcode Cloud is the check a PR needs to merge.** The rule on `main` accepts it from Apple's GitHub app only. Its workflow runs for PRs into `main`, and has one
action: build the scheme `Klift` for a simulator. Before that, `ci_scripts/ci_post_clone.sh` runs the KliftKit tests, and a failing test stops the build.

**TestFlight builds stay on the Mac**, with `Scripts/testflight.sh`. **The UI tests too**: they need a local Klift server with new data before each test.

GitHub's `check` still runs, and is no longer required.

## Options considered

| Option | For | Against |
|---|---|---|
| Xcode Cloud, tests in a script (chosen) | Minutes, no waiting for a Mac; no test had to change | The workflow is set in Xcode, not in the repo |
| Xcode Cloud, tests in a Test action | A list of the tests in Xcode | That action has no source code, and five test files read files of the repo; needs simulators |
| Only GitHub Actions | Free without a limit, all in the repo | Up to about two hours of waiting when there is no Mac |
| TestFlight builds on Xcode Cloud too | Works without the Mac | Takes from the same 25 hours; on the Mac it takes 3 minutes |

## Consequences

The rule knows the check by its name. When the workflow or its action gets another name, no PR can merge until the rule is changed too.

When the 25 hours are used up, PRs can't merge until the next month, or until the rule asks for GitHub's `check` again. At the speed of the first PR that is
about 900 runs. Look at this again when runs get much longer, or when the UI tests can run there.
