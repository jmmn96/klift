# 0078. Make run routes with Apple Maps on the phone, and keep them as corner points

- **Status:** Accepted
- **Date:** 2027-01-02
- **Related:** #198, klift-ios #157; ADRs 0026, 0033, 0043, 0045

## Context

A run, and a planned one, should be able to have a route, and Klift should suggest one for a planned run. A suggested route starts and ends where the user is, or at a start they choose.
A route can show where someone lives. The owner asked for a free service.

Found on 2 January 2027:

- Klift's Lambda has no internet access (no NAT), so a service can't be called from it without new AWS parts.
- openrouteservice is free for 2,000 directions a day and 40 a minute for one key, its results are CC BY-SA 4.0, it can prefer green and quiet streets and it makes round trips itself.
  It needs a secret key, which can't be in an app of a public repo.
- GraphHopper's free plan is for non-commercial use only.
- Apple Maps (MapKit) needs no key and no account. In a test from Madrid, Reading and Valencia, 17 of 18 loops of 5 to 10 km came within about 5% of the distance, and 3 of the 18 ran
  a noticeable part twice. It answers about 50 requests a minute and then refuses; Apple doesn't publish the limit.
- Apple's licence forbids keeping its map data, the line of a route included, other than temporarily.

## Decision

**The iPhone makes the routes, with the walking directions of Apple Maps.** Klift works out the corners of a loop with geometry and asks Apple for the way between them. The location goes from
the phone to Apple, never to Klift as such.

**Routes are kept in the Klift account**, in `runs.route` and `planned_workouts.route` (migration 021): `{"by", "source", "points"}`.

- `by: "corners"` (`source` `klift` or `drawn`): the corners Klift worked out, or the points the user tapped, 2 to 50. The app asks Apple for the line again each time it shows one.
  Apple's line, points taken from it and a distance worked out from it are never stored or sent.
- `by: "line"` (`source` `gpx` or `health`): the user's own line, 2 to 500 points.

Points are rounded to 5 decimals. In a run or a planned run that is sent, no `route` means it stays, and empty `points` takes it off. A planned run loses its route when its distance or kind of run
changes, because it no longer fits. Lists say `has_route`; the points are read only at `/runs/{id}/route` and `/planned/{id}/route`.

**Version 2 of the privacy notice names routes.** A route is kept only from someone who agreed to it (403 else, and nothing of that request is saved). Everything else works as before.

## Options considered

| Option | For | Against |
|---|---|---|
| **Apple Maps on the phone** | Free, no key, no account, nothing new in AWS, Klift never asks anyone with someone's location | Only corners may be kept; no way to prefer parks; the limit isn't published |
| openrouteservice | Green and quiet streets, round trips, the line may be kept | A secret key, so it must be called from the server: a Lambda with internet access, and one daily limit for everyone |
| GraphHopper | Round trips | The free plan is not for commercial use |
| Keep routes only on the phone | Klift learns nothing about where someone runs | Gone after a sign-out, and not on another phone |
| **Keep them in the account** (chosen by the owner) | They stay, and are in the export | Klift holds where someone may live |

## Consequences

- A suggested route can't be exported to a Garmin or a GPX file.
- Its line can change a little when Apple's map changes.
- There is nothing to prefer parks, and no turn-by-turn directions.
- Klift stores locations now: they are in the export, go with the account, and are not in the request log (0045).
- Everyone is asked to agree to the notice again. Installed apps that don't ask keep saving everything but routes.
- No new AWS resource and no extra cost.
- Would revisit openrouteservice if parks, export or directions matter.
