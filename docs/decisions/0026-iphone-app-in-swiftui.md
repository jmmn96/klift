# 0026. Build the iPhone app in SwiftUI, in its own repo; sign in with the same client at `klift://auth`

- **Status:** Accepted; the first-version scope is replaced by [0029](0029-iphone-app-does-what-the-web-app-does.md)
- **Date:** 2026-12-22
- **Related:** issue #46, `infra/app/auth.tf`, ADR 0002, ADR 0006, ADR 0017, ADR 0019, ADR 0023

## Context

Klift is a web app on the iPhone home screen. It works well for logging, but a web page cannot
alert at the end of a rest once the phone is locked (ADR 0019). That is the main gap in the gym.
Widgets, Apple Health and an Apple Watch app are also closed to a web page.

The API was built for a second client: `/api/v1/config` says how to sign in, `/api/v1/bootstrap`
loads everything in one call, and a public Cognito client with PKCE suits a native app (ADR 0002).
Cognito only returns to addresses on the client's list, and a native app needs one of its own.

## Decision

- The iPhone app is native, in **SwiftUI**. The web app stays and keeps every feature.
- It lives in its own repo, `klift-ios`, the name ADR 0006 set aside. The API, its database and
  the AWS infrastructure stay in `klift`.
- The first version does four things: sign in, log a session (lifts and sets, filled in from last
  time), run the rest timer with an alert on a locked phone, and show past sessions read-only.
  WODs, routines, records and the muscle map stay on the web until that works well in the gym.
- The app signs in through `ASWebAuthenticationSession` with PKCE, on the **same Cognito client**
  as the web. `klift://auth` is added to the client's sign-in and sign-out addresses.
- It follows the rules the web app follows: it sends only the access token, revokes the refresh
  token at sign-out (ADR 0017) and deletes its copy of the log at sign-out (ADR 0023). Tokens go
  in the Keychain, never in `UserDefaults` or a file.

## Options considered

| Option | For | Against |
|---|---|---|
| **SwiftUI** | Local notifications and Live Activities for the rest timer; Watch, Health and widgets later; feels like an iPhone app | Screens are built twice, and a feature wanted in both places costs twice the work |
| Capacitor around `web/` | One front end; quick to start; a plugin can send local notifications | Little new over the home-screen app; a Live Activity still needs Swift; adds a build step and Node; App Review can reject a wrapped website |
| Stay on the web, add Web Push | No second app | Needs a push service, keys and a scheduler (rejected in ADR 0019) |
| **Own repo `klift-ios`** | An iOS change never deploys AWS; its CI needs macOS, not Postgres and Terraform | An API change and the app change that uses it are two PRs |
| A folder in `klift` | One PR across both | Every merge to `main` deploys; all iOS work would run the AWS pipeline |
| **Same Cognito client** | No API change: the API accepts one `client_id` | Web and iOS share token lifetimes and cannot be switched off separately |
| A second Cognito client | Separate lifetimes and an off switch per app | The API must accept a list of clients; no gain for one user |
| **Custom scheme `klift://auth`** | Works with a free Apple ID and without our own domain | Another app could claim the scheme (see below) |
| Universal link (`https://`) | Only our app can claim it | Needs the paid Apple programme and a file served from our domain |

## Consequences

- `klift://auth` widens the sign-in setup by one address. Another app on the phone could register
  the same scheme, but `ASWebAuthenticationSession` returns the answer only to the app that started
  the sign-in, and a stolen code is useless without the PKCE verifier. The app must also check `state`.
- The API now has a client that is not deployed with it. A phone can run an old version for weeks,
  so `/api/v1` changes must only add things, as migrations do (ADR 0004).
- The rules in `web/` that are not in the API (such as filling in the last sets, ADR 0021) must be
  written again in Swift. If the two drift apart, move the rule to the API.
- With a free Apple ID the app runs on the owner's phone and must be installed again every 7 days.
  TestFlight and the App Store need the paid programme ($99 a year). Before a public release, check
  the name risk in ADR 0006 and open self sign-up, which is off today.
- Revisit if keeping two front ends takes more time than the native features are worth, or move to
  a universal link and a second client if Klift gets its own domain and other users.
