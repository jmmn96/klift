"""Lists of races to complete, such as the SuperHalfs (ADR 0057). Kept by hand by the rules of `app/races.py`: a date only from the organiser.

- EVENTS has every race once, with a key that a run keeps (`runs.race_key`). Add keys; never rename one or take one away, or someone loses a race.
- A race that is in the list per city too takes its day from there (`_listed`), so the two can't disagree.
- No day here means that Klift hasn't read one on the organiser's site: not published yet, or the site can't be read.
- Klift has nothing to do with these series. It says so in the app, uses no logos, and only facts about them.
"""
from __future__ import annotations

from datetime import date
from typing import NamedTuple

from . import races
from .races import HALF, MARATHON, Entries


class Event(NamedTuple):
    key: str
    name: str
    city: str
    country: str                    # ISO 3166
    distance_m: int
    url: str
    held_on: date | None = None     # the next one
    last_day: date | None = None    # when it is on more days than one
    entries: Entries | None = None  # on races.CHECKED_ON


class Series(NamedTuple):
    key: str
    name: str
    organiser: str                  # empty: Klift chose the races
    needed: int                     # how many different ones complete it
    events: tuple[str, ...]         # keys of EVENTS
    url: str | None = None
    note: str = ""
    counts_from: date | None = None               # an earlier run doesn't count
    counts_from_for: dict[str, date] = {}         # when one race joined later


def _e(key: str, name: str, city: str, country: str, distance_m: int, url: str, held_on: str | None = None, entries: Entries | None = None, *,
       last_day: str | None = None) -> Event:
    return Event(key, name, city, country, distance_m, url, date.fromisoformat(held_on) if held_on else None, date.fromisoformat(last_day) if last_day else None, entries)


def _listed(key: str, city: str, distance_m: int, name: str, *, first: str | None = None, last: str | None = None) -> Event:
    """A race of the list per city. `first` and `last`: its names there when it is on two days."""
    here = [r for r in races.RACES if r.name in (first or name, last or name)]
    if not here:
        raise LookupError(f"{first or name} is not in the list per city any more")
    town, country = races.CITIES[city]
    start, end = min(r.held_on for r in here), max(r.held_on for r in here)
    return Event(key, name, town, country, distance_m, here[0].url, start, end if end > start else None, here[0].entries)


EVENTS: dict[str, Event] = {e.key: e for e in (
    # --- Half marathons
    _listed("barcelona-half", "barcelona", HALF, "Mitja Marató de Barcelona"),
    _e("belgrade-half", "Belgrade Half Marathon", "Belgrade", "RS", HALF, "https://bgdmarathon.org/superhalfs-europa/?lang=en", "2027-04-17"),
    _e("berlin-half", "Berlin Half Marathon", "Berlin", "DE", HALF, "https://www.generali-berliner-halbmarathon.de/en/", "2027-04-04", "full"),
    _listed("big-half", "london", HALF, "The Big Half"),
    _e("cardiff-half", "Cardiff Half Marathon", "Cardiff", "GB", HALF, "https://www.cardiffhalfmarathon.co.uk/", "2027-10-03", "open"),
    _e("copenhagen-half", "Copenhagen Half Marathon", "Copenhagen", "DK", HALF, "https://cphhalf.dk/en/", "2027-09-19", "full"),
    _listed("edinburgh-half", "edinburgh", HALF, "Edinburgh Half Marathon"),
    _e("gothenburg-half", "Göteborgsvarvet", "Gothenburg", "SE", HALF, "https://goteborgsvarvet.se/", "2027-05-22", "full"),
    _e("great-north-run", "Great North Run", "Newcastle", "GB", HALF, "https://www.greatrun.org/events/great-north-run/", "2027-09-12", "later"),
    _e("lisbon-half", "Lisbon Half Marathon", "Lisbon", "PT", HALF, "https://maratonaclubedeportugal.com/corrida-marco/edp-meia-maratona-de-lisboa/", "2027-03-07"),
    _listed("madrid-half", "madrid", HALF, "Medio Maratón de Madrid"),
    _e("naples-half", "Napoli City Half Marathon", "Naples", "IT", HALF, "https://www.napolirunning.com/cnchm/?lang=en", "2027-02-21", "full"),
    _e("paris-half", "Semi de Paris", "Paris", "FR", HALF, "https://www.hokasemimarathondeparis.com/en", "2027-03-07", "full"),
    _e("prague-half", "Prague Half Marathon", "Prague", "CZ", HALF, "https://www.runczech.com/en", "2027-04-03", "full"),
    _e("riga-half", "Riga Half Marathon", "Riga", "LV", HALF, "https://rimirigamarathon.com/en/riga-half/", "2027-05-16", "open"),
    _e("rome-ostia-half", "RomaOstia Half Marathon", "Rome", "IT", HALF, "https://romaostia.it/", "2027-02-28", "open"),
    _e("stockholm-half", "Stockholm Half Marathon", "Stockholm", "SE", HALF, "https://stockholmhalfmarathon.se/", "2027-08-21", "full"),
    _e("the-hague-half", "CPC Loop Den Haag", "The Hague", "NL", HALF, "https://nncpcloopdenhaag.nl/", "2027-03-14", "full"),
    _listed("valencia-half", "valencia", HALF, "Medio Maratón Valencia"),
    _e("vienna-half", "Vienna Half Marathon", "Vienna", "AT", HALF, "https://www.vienna-marathon.com/?go=halfmarathon&lang=en", "2027-04-18", "full"),
    _e("warsaw-half", "Warsaw Half Marathon", "Warsaw", "PL", HALF, "https://polmaratonwarszawski.com/en/", "2027-03-14", "full"),
    # --- Marathons
    _e("amsterdam-marathon", "Amsterdam Marathon", "Amsterdam", "NL", MARATHON, "https://www.tcsamsterdammarathon.nl/en/", "2027-10-30", "open", last_day="2027-10-31"),
    _e("athens-marathon", "Athens Marathon", "Athens", "GR", MARATHON, "https://www.athensauthenticmarathon.gr/"),
    _listed("barcelona-marathon", "barcelona", MARATHON, "Marató de Barcelona"),
    _e("berlin-marathon", "Berlin Marathon", "Berlin", "DE", MARATHON, "https://www.generali-berlin-marathon.com/", "2027-09-26", "full"),
    _e("copenhagen-marathon", "Copenhagen Marathon", "Copenhagen", "DK", MARATHON, "https://copenhagenmarathon.dk/", "2027-05-09"),
    _e("dublin-marathon", "Dublin Marathon", "Dublin", "IE", MARATHON, "https://irishlifedublinmarathon.ie/2027-event-dates-entry-information/", "2027-10-24", "full"),
    _listed("edinburgh-marathon", "edinburgh", MARATHON, "Edinburgh Marathon"),
    _e("frankfurt-marathon", "Frankfurt Marathon", "Frankfurt", "DE", MARATHON, "https://www.frankfurt-marathon.com/", "2027-10-31"),
    _e("hamburg-marathon", "Hamburg Marathon", "Hamburg", "DE", MARATHON, "https://haspa-marathon-hamburg.de/", "2027-04-25", "full"),
    _e("lisbon-marathon", "Lisbon Marathon", "Lisbon", "PT", MARATHON, "https://maratonaclubedeportugal.com/prova/edp-maratona-de-lisboa-2027/", "2027-10-09", "open"),
    _listed("london-marathon", "london", MARATHON, "London Marathon", first="London Marathon, Saturday", last="London Marathon, Sunday"),
    _listed("madrid-marathon", "madrid", MARATHON, "Maratón de Madrid"),
    _listed("manchester-marathon", "manchester", MARATHON, "Manchester Marathon"),
    _e("milan-marathon", "Milano Marathon", "Milan", "IT", MARATHON, "https://www.milanomarathon.it/en/", "2027-04-04"),
    _e("paris-marathon", "Marathon de Paris", "Paris", "FR", MARATHON, "https://www.asicsmarathondeparis.com/en", "2027-04-04", "full"),
    _e("prague-marathon", "Prague Marathon", "Prague", "CZ", MARATHON, "https://www.runczech.com/", "2027-05-02", "full"),
    _e("rome-marathon", "Run Rome The Marathon", "Rome", "IT", MARATHON, "https://www.runromethemarathon.com/", "2027-03-14", "full"),
    _e("rotterdam-marathon", "Rotterdam Marathon", "Rotterdam", "NL", MARATHON, "https://www.nnmarathonrotterdam.nl/", "2027-04-11", "full"),
    _e("seville-marathon", "Maratón de Sevilla", "Seville", "ES", MARATHON, "https://www.zurichmaratonsevilla.es/", "2027-02-21", "full"),
    _e("stockholm-marathon", "Stockholm Marathon", "Stockholm", "SE", MARATHON, "https://www.stockholmmarathon.se/", "2027-05-29", "full"),
    _listed("valencia-marathon", "valencia", MARATHON, "Maratón Valencia"),
    _e("vienna-marathon", "Vienna City Marathon", "Vienna", "AT", MARATHON, "https://www.vienna-marathon.com/", "2027-04-18"),
    _e("warsaw-marathon", "Warsaw Marathon", "Warsaw", "PL", MARATHON, "https://maratonwarszawski.com/", "2027-09-26", "open"),
)}

SERIES: tuple[Series, ...] = (
    Series("superhalfs-originals", "SuperHalfs Originals", "SuperHalfs", 6,
           ("lisbon-half", "prague-half", "berlin-half", "copenhagen-half", "cardiff-half", "valencia-half"), "https://superhalfs.com/",
           "Six half marathons, each run in person, in as many years as you like. Races count from the Prague half of April 2022, and Berlin from 2024.",
           date(2022, 4, 2), {"berlin-half": date(2024, 1, 1)}),
    Series("superhalfs-europa", "SuperHalfs Europa", "SuperHalfs", 6,
           ("naples-half", "warsaw-half", "belgrade-half", "vienna-half", "riga-half", "stockholm-half"), "https://superhalfs.com/",
           "Six other half marathons, with a medal of their own. Races count from 2027.", date(2027, 1, 1)),
    Series("european-marathon-classics", "European Marathon Classics", "European Marathon Classics", 5,
           ("rome-marathon", "vienna-marathon", "london-marathon", "madrid-marathon", "copenhagen-marathon", "warsaw-marathon", "lisbon-marathon", "frankfurt-marathon"),
           "https://europeanmarathonclassics.eu/", "Five of these eight marathons complete it, in as many years as you like. Races of any year count."),
    Series("european-marathons", "Big European marathons", "", 23, tuple(sorted(k for k, e in EVENTS.items() if e.distance_m == MARATHON)),
           note="Well-known marathons, chosen by Klift. There is no medal for this list."),
    Series("european-halves", "Big European half marathons", "", 18,
           tuple(sorted(k for k, e in EVENTS.items() if e.distance_m == HALF and k not in ("belgrade-half", "naples-half", "riga-half"))),
           note="Well-known half marathons, chosen by Klift. There is no medal for this list."),
)
