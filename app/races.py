"""Races per city, for the Run tab of the iPhone app (ADR 0053). A list kept by hand: no open source covers the UK and Spain.

The rules for this list:
- A date comes from the organiser's own site, or from the city council's. Listing sites are often wrong: they gave one day for the London
  Marathon of 2027, which has two. A race without a date there is not in the list yet.
- Only facts: name, day, start, place, distances, entries and the link. No texts or pictures of others.
- The last day to enter comes from the organiser or their entry page (ADR 0054), either for this race (`closes`) or as their rule for all their
  races (`_rt`, `_up`). They don't say it = no day here, never a guess: the app reminds people of it. When a price goes up is not that day.
- `entries` is what their site said on CHECKED_ON: "open", "full" (nobody else can enter by themselves; also after a ballot), "later" (not
  open yet, or between two sales), or None when it isn't clear. Look at the ones that are "open" and close soon more often than at the rest.
- After going through all of them, change CHECKED_ON. The app shows it. New years of a race are new lines; old lines can go.
"""
from __future__ import annotations

from datetime import date, time, timedelta
from typing import Literal, NamedTuple

from .catalogue import slugify

CHECKED_ON = date(2026, 12, 26)

CITIES: dict[str, tuple[str, str]] = {   # key: (name, country). Add keys, never rename: the app remembers the one you chose
    "barcelona": ("Barcelona", "ES"),
    "edinburgh": ("Edinburgh", "GB"),
    "glasgow": ("Glasgow", "GB"),
    "leeds": ("Leeds", "GB"),
    "liverpool": ("Liverpool", "GB"),
    "london": ("London", "GB"),
    "madrid": ("Madrid", "ES"),
    "malaga": ("Málaga", "ES"),
    "manchester": ("Manchester", "GB"),
    "reading": ("Reading", "GB"),
    "valencia": ("Valencia", "ES"),
}

HALF, MARATHON = 21_097, 42_195
Entries = Literal["open", "full", "later"]
THURSDAY = 3


class Race(NamedTuple):
    city: str
    held_on: date
    name: str
    place: str
    distances_m: tuple[int, ...]
    url: str
    starts_at: time | None = None   # local time of the first start. None: the organiser doesn't say it, or not clearly
    closes_on: date | None = None   # the last day to enter. None: the organiser doesn't say it
    closes_usually: bool = False    # the organiser's usual rule, not a day they gave for this race
    entries: Entries | None = None  # on CHECKED_ON

    @property
    def id(self) -> str:
        return f"{self.held_on}-{slugify(self.name)}"


def _r(city: str, day: str, name: str, place: str, distances_m: tuple[int, ...], url: str, start: str | None = None, *,
       closes: str | None = None, entries: Entries | None = None) -> Race:
    return Race(city, date.fromisoformat(day), name, place, distances_m, url, time.fromisoformat(start) if start else None,
                date.fromisoformat(closes) if closes else None, False, entries)


def _rt(city: str, day: str, name: str, place: str, distances_m: tuple[int, ...], page: str, start: str | None = None, *, entries: Entries = "open") -> Race:
    """RunThrough: "Entries typically close either when the event reaches full capacity or on the Thursday preceding the event date", and none on the day.
    https://www.runthrough.co.uk/help/event-entry-deadlines-and-on-the-day-registration"""
    race = _r(city, day, name, place, distances_m, f"https://www.runthrough.co.uk/event/{page}", start, entries=entries)
    thursday = race.held_on - timedelta(days=(race.held_on.weekday() - THURSDAY - 1) % 7 + 1)   # a race on a Thursday: the one before
    return race._replace(closes_on=thursday, closes_usually=True)


def _up(city: str, day: str, name: str, place: str, distances_m: tuple[int, ...], start: str | None = None, *, entries: Entries = "open") -> Race:
    """Up and Running Events: "we typically close online entries 2 days ahead of event day". https://www.upandrunningevents.co.uk/info"""
    race = _r(city, day, name, place, distances_m, "https://www.upandrunningevents.co.uk/", start, entries=entries)
    return race._replace(closes_on=race.held_on - timedelta(days=2), closes_usually=True)


_BTR = "https://www.btrliverpool.com/events/"
_VALENCIA = "https://www.valenciaciudaddelrunning.com/calendario/"
_VALENCIA_RACE = "https://www.valenciaciudaddelrunning.com/evento/"

# Where a day to enter is not on the page of the link:
# - Great Run (Manchester, Scotland): 10:00 on the Friday before, https://www.greatrun.org/faqs/
# - Nou Barris: the Wednesday before at 23:59, https://cursanoubarris.cat/index.php/reglament/
# - Green Park 10K and Wokingham: https://www.entryhub.co.uk/. Maratón de Madrid: until 11 April at 0:00, https://www.rockthesport.com/
# - 10KFem: its rules say 14 February 2026, but the race of 2026 was in March: a typing mistake for 2027
# - Edinburgh Marathon Festival, Men's 10K, Scottish 10K and Half, Kilomathon: "as soon as the event reaches capacity", so no day
RACES: list[Race] = [
    # --- Barcelona
    _r("barcelona", "2026-12-31", "Cursa dels Nassos", "Carrer de Selva de Mar", (10_000,), "https://www.cursadenassos.barcelona/en", "17:15", entries="full"),
    _r("barcelona", "2027-01-09", "Sant Silvestre CNCatalunya", "Barcelona", (5_000, 10_000), "https://curses.cat/santsilvestrecnc2027/", entries="open"),
    _r("barcelona", "2027-01-17", "Cursa Mercabarna", "Mercabarna", (5_000, 10_000), "https://www.cursamercabarna.cat/", "11:00", entries="open"),
    _r("barcelona", "2027-01-31", "Cursa Moritz Sant Antoni", "Sant Antoni", (5_000, 10_000), "https://www.cursasantantoni.cat/", "09:00", closes="2027-01-27", entries="open"),
    _r("barcelona", "2027-02-14", "Mitja Marató de Barcelona", "Barcelona", (HALF,), "https://www.mitjamarato.barcelona/en/", "08:30", closes="2027-02-07", entries="full"),
    _r("barcelona", "2027-02-21", "Correblau", "Parc del Fòrum", (5_000, 10_000), "https://www.aprenemautisme.org/correblau/", closes="2027-02-18", entries="open"),
    _r("barcelona", "2027-03-14", "Marató de Barcelona", "Barcelona", (MARATHON,), "https://zurichmaratobarcelona.es/en/", entries="full"),
    _r("barcelona", "2027-04-10", "Salomon Run Barcelona", "Montjuïc", (5_000, 10_000), "https://www.salomonrunbarcelona.com/", closes="2027-04-10", entries="open"),
    _r("barcelona", "2027-05-16", "Cursa Nou Barris", "Nou Barris", (5_000, 10_000), "https://cursanoubarris.cat/", closes="2027-05-12"),
    _r("barcelona", "2027-05-30", "Cursa Diagonal DiR", "Avinguda Diagonal", (5_000, 10_000), "https://public.dir.cat/en/cursa-diagonal", entries="open"),
    # --- Edinburgh
    _up("edinburgh", "2027-01-10", "Holyrood Park 5K, 10K and Half", "Holyrood Park", (5_000, 10_000, HALF)),
    _up("edinburgh", "2027-01-17", "Cramond Promenade 5K, 10K and Half", "Cramond Promenade", (5_000, 10_000, HALF)),
    _up("edinburgh", "2027-01-23", "The Meadows 5K and 10K", "The Meadows", (5_000, 10_000)),
    _up("edinburgh", "2027-02-07", "Vogrie Country Park 5K, 10K and Half", "Gorebridge", (5_000, 10_000, HALF)),
    _up("edinburgh", "2027-02-13", "The Love Run Edinburgh", "The Meadows", (5_000, 10_000)),
    _r("edinburgh", "2027-04-04", "Men's 10K Edinburgh", "Edinburgh", (10_000,), "https://www.mens10k.com/", "09:30", entries="open"),
    _r("edinburgh", "2027-05-29", "Edinburgh Marathon Festival 5K and 10K", "Holyrood Park", (5_000, 10_000), "https://www.edinburghmarathon.com/", "09:00", entries="open"),
    _r("edinburgh", "2027-05-30", "Edinburgh Half Marathon", "Potterrow", (HALF,), "https://www.edinburghmarathon.com/", "08:00", entries="open"),
    _r("edinburgh", "2027-05-30", "Edinburgh Marathon", "Potterrow", (MARATHON,), "https://www.edinburghmarathon.com/", "10:00", entries="open"),
    _rt("edinburgh", "2027-08-01", "Edinburgh Running Festival", "Holyrood Park", (5_000, 10_000, HALF), "edinburgh-running-festival-august-2027", "10:00"),
    _r("edinburgh", "2027-08-15", "Scottish 10K", "East Lothian", (10_000,), "https://www.scottish10k.com/", "09:00", entries="open"),
    _r("edinburgh", "2027-08-15", "Scottish Half Marathon", "East Lothian", (HALF,), "https://www.scottishhalfmarathon.com/", "11:00", entries="open"),
    _r("edinburgh", "2027-09-19", "Kilomathon Scotland", "Edinburgh", (6_500, 13_100), "https://www.kilomathon.com/", "08:30", entries="open"),
    # --- Glasgow
    _up("glasgow", "2027-01-03", "Glasgow Green 5K, 10K and Half", "Glasgow Green", (5_000, 10_000, HALF)),
    _up("glasgow", "2027-01-09", "Alexandra Park 5K and 10K", "Alexandra Park", (5_000, 10_000)),
    _up("glasgow", "2027-01-16", "Bellahouston Park 5K, 10K and Half", "Bellahouston Park", (5_000, 10_000, HALF)),
    _up("glasgow", "2027-01-24", "Victoria Park 5K and 10K", "Victoria Park", (5_000, 10_000)),
    _up("glasgow", "2027-01-31", "Pollok Park 5K and 10K", "Pollok Country Park", (5_000, 10_000)),
    _up("glasgow", "2027-02-13", "The Love Run Glasgow", "Kelvingrove Park", (5_000, 10_000)),
    _r("glasgow", "2027-06-20", "Men's 10K Glasgow", "Glasgow", (10_000,), "https://www.mens10k.com/", "09:30", entries="open"),
    _r("glasgow", "2027-10-03", "Great Scottish Run", "St Vincent Street", (10_000, HALF), "https://www.greatrun.org/events/great-scottish-run/", closes="2027-10-01", entries="open"),
    # --- Leeds
    _rt("leeds", "2027-03-28", "Leeds Running Festival, March", "Roundhay Park", (5_000, 10_000, HALF), "leeds-running-festival-march-2027", "09:00"),
    _r("leeds", "2027-05-09", "Leeds Half Marathon", "Headingley Stadium", (HALF,), "https://www.runforall.com/events/half-marathon/leeds-half-marathon/", entries="later"),
    _r("leeds", "2027-05-09", "Rob Burrow Leeds Marathon", "Headingley Stadium", (MARATHON,), "https://www.runforall.com/events/marathon/leeds-marathon/", entries="open"),
    _rt("leeds", "2027-05-30", "Leeds Running Festival, May", "Roundhay Park", (5_000, 10_000, HALF), "leeds-running-festival-may-2027", "09:00"),
    _r("leeds", "2027-06-13", "Leeds 10K", "Leeds", (10_000,), "https://www.runforall.com/events/10k/leeds-10k/", "09:00", entries="open"),
    _rt("leeds", "2027-08-29", "Leeds Running Festival, August", "Roundhay Park", (5_000, 10_000, HALF), "leeds-running-festival-august-2027", "09:00"),
    _r("leeds", "2027-11-28", "Leeds Abbey Dash", "Wellington Street", (10_000,), "https://www.leedshospitalscharity.org.uk/Event/leeds-abbey-dash-2027", "09:00", entries="later"),
    # --- Liverpool
    _rt("liverpool", "2027-01-03", "Run Aintree, January", "Aintree", (5_000, 10_000, HALF), "run-aintree-half-marathon-10k-5k-january-2027", "10:00"),
    _rt("liverpool", "2027-02-27", "Stanley Park 10K and Half, February", "Stanley Park", (10_000, HALF), "stanley-park-10k-half-marathon-february-2027", "09:00"),
    _r("liverpool", "2027-03-14", "Liverpool 10K", "Canada Boulevard", (10_000,), _BTR + "liverpool-10k/", "08:45", entries="open"),
    _r("liverpool", "2027-03-14", "Liverpool Half Marathon", "Hill Dickinson Stadium", (HALF,), _BTR + "liverpool-half-marathon/", "09:30", entries="full"),
    _r("liverpool", "2027-04-11", "Mersey Tunnel 10K", "Blackstock Street to New Brighton", (10_000,), _BTR + "mersey-tunnel-10k/", "09:30", entries="open"),
    _rt("liverpool", "2027-05-09", "Run Aintree, May", "Aintree", (5_000, 10_000, HALF), "run-aintree-half-marathon-10k-5k-may-2027", "10:00"),
    _r("liverpool", "2027-05-29", "Run For The 97", "Stanley Park", (5_000,), _BTR + "run-for-97-5k/", "09:30"),
    _r("liverpool", "2027-06-06", "Port Sunlight 5K", "Port Sunlight", (5_000,), _BTR + "port-sunlight-5k/", "10:00", entries="open"),
    _r("liverpool", "2027-06-06", "Port Sunlight 10K", "Port Sunlight", (10_000,), _BTR + "port-sunlight-10k/", "11:00", entries="open"),
    _rt("liverpool", "2027-06-19", "Stanley Park 10K and Half, June", "Stanley Park", (10_000, HALF), "stanley-park-10k-half-marathon-june-2027", "09:00"),
    _rt("liverpool", "2027-07-11", "Run Aintree, July", "Aintree", (5_000, 10_000, HALF), "run-aintree-half-marathon-10k-5k-july-2027", "10:00"),
    _rt("liverpool", "2027-10-03", "Everton 10K", "Hill Dickinson Stadium", (10_000,), "everton-10k-october-2027", "09:30"),
    _rt("liverpool", "2027-10-31", "Run Aintree, October", "Aintree", (5_000, 10_000, HALF), "run-aintree-half-marathon-10k-5k-october-2027", "10:00"),
    _r("liverpool", "2027-12-05", "Liverpool Santa Dash", "Canada Boulevard", (5_000,), _BTR + "liverpool-santa-dash/", entries="later"),
    _rt("liverpool", "2027-12-19", "Run Aintree, December", "Aintree", (5_000, 10_000, HALF), "run-aintree-half-marathon-10k-5k-december-2027", "10:00"),
    # --- London. The marathon of 2027 is on two days
    _rt("london", "2027-01-09", "Battersea Park 5K, 10K and Half", "Battersea Park", (5_000, 10_000, HALF), "battersea-park-5k-10k-half-marathon-january-2027", "10:15"),
    _rt("london", "2027-01-10", "Victoria Park Half, 10K and 5K, January", "Victoria Park", (5_000, 10_000, HALF), "victoria-park-half-marathon-10k-5k-january-2027", "09:30"),
    _rt("london", "2027-01-16", "Queen Elizabeth Olympic Park 5K and 10K", "Olympic Park", (5_000, 10_000), "queen-elizabeth-olympic-park-5k-10k-january-2027", "09:30"),
    _rt("london", "2027-01-17", "Regent's Park 5K and 10K", "Regent's Park", (5_000, 10_000), "regents-park-5k-10k-january-2027", "09:00"),
    _rt("london", "2027-01-24", "Finsbury Park 5K, 10K and Half", "Finsbury Park", (5_000, 10_000, HALF), "finsbury-park-5k-10k-half-marathon-junior-run-january-2027", "09:30"),
    _rt("london", "2027-01-27", "Chase the Moon, Battersea Park", "Battersea Park", (5_000, 10_000), "chase-the-moon-battersea-park-5k-10k-january-2027", "19:00"),
    _rt("london", "2027-01-30", "Lee Valley VeloPark", "Lee Valley VeloPark", (1_609, 5_000, 10_000, 16_093, HALF), "lee-valley-velo-park-january-2027", "09:30"),
    _rt("london", "2027-01-31", "Crystal Palace 5K, 10K and Half", "Crystal Palace Park", (5_000, 10_000, HALF), "crystal-palace-5k-10k-half-marathon-juniors-january-2027", "10:00"),
    _rt("london", "2027-02-03", "Chase the Moon, Olympic Park", "Olympic Park", (5_000, 10_000), "chase-the-moon-queen-elizabeth-olympic-park-5k-10k-february-2027", "19:00"),
    _rt("london", "2027-02-06", "Hyde Park 5K and 10K", "Hyde Park", (5_000, 10_000), "hyde-park-5k-10k-february-2027", "09:30"),
    _rt("london", "2027-02-07", "Queen Elizabeth Olympic Park 5K and 10K", "Olympic Park", (5_000, 10_000), "queen-elizabeth-olympic-park-5k-10k-february-2027", "09:30"),
    _rt("london", "2027-02-13", "Battersea Park 5K, 10K and Half", "Battersea Park", (5_000, 10_000, HALF), "battersea-park-5k-10k--half-marathon-february-2027", "10:30"),
    _rt("london", "2027-02-14", "Richmond Park 10K and Half", "Richmond Park", (10_000, HALF), "richmond-park-half-marathon-february-2027", "09:30"),
    _rt("london", "2027-02-20", "Battersea Park 5K, 10K and Half", "Battersea Park", (5_000, 10_000, HALF), "battersea-park-5k-10k-half-marathon-february-2027", "10:30"),
    _r("london", "2027-02-21", "London Winter Run", "Central London", (10_000,), "https://www.londonwinterrun.co.uk/", entries="later"),
    _rt("london", "2027-02-24", "Chase the Moon, Battersea Park", "Battersea Park", (5_000, 10_000), "chase-the-moon-battersea-park-5k-10k-february-2027", "19:00"),
    _rt("london", "2027-02-27", "Victoria Park Half, 10K and 5K, February", "Victoria Park", (5_000, 10_000, HALF), "victoria-park-half-marathon-10k-5k-february-2027", "09:30"),
    _rt("london", "2027-02-28", "London Half and 10K", "London Stadium", (10_000, HALF), "london-half-10k-presented-by-trek-february-2027", "09:00"),
    _rt("london", "2027-02-28", "Regent's Park 5K and 10K", "Regent's Park", (5_000, 10_000), "regents-park-5k-10k-february-2027", "09:00"),
    _rt("london", "2027-03-06", "Hyde Park 5K and 10K", "Hyde Park", (5_000, 10_000), "hyde-park-5k-10k-march-2027", "09:30"),
    _rt("london", "2027-03-10", "Chase the Moon, Battersea Park", "Battersea Park", (5_000, 10_000), "chase-the-moon-battersea-park-5k-10k-march-2027", "19:00"),
    _rt("london", "2027-03-13", "Hampton Court Palace 10K", "Hampton Court Palace", (10_000,), "hampton-court-palace-10k-march-2027", "09:00"),
    _rt("london", "2027-03-14", "Hampton Court Palace Half Marathon", "Hampton Court Palace", (HALF,), "hampton-court-palace-half-marathon-march-2027", "09:00"),
    _rt("london", "2027-03-14", "Women's Run Series London", "Olympic Park", (5_000, 10_000), "womens-run-series-london-5k-10k-march-2027", "10:00"),
    _rt("london", "2027-03-21", "Regent's Park 5K and 10K", "Regent's Park", (5_000, 10_000), "regents-park-5k-10k-march-2027", "09:00"),
    _rt("london", "2027-03-24", "Chase the Moon, Olympic Park", "Olympic Park", (5_000, 10_000), "chase-the-moon-queen-elizabeth-olympic-park-5k-10k-march-2027", "19:00"),
    _rt("london", "2027-03-26", "Victoria Park Half, 10K and 5K, March", "Victoria Park", (5_000, 10_000, HALF), "victoria-park-half-marathon-10k-5k-march-2027", "09:30"),
    _rt("london", "2027-03-27", "Battersea Park 5K, 10K and Half", "Battersea Park", (5_000, 10_000, HALF), "battersea-park-5k-10k-half-marathon-march-2027", "10:30"),
    _rt("london", "2027-03-28", "Richmond Park 10K and Half", "Richmond Park", (10_000, HALF), "richmond-park-half-marathon-march-2027", "09:30"),
    _rt("london", "2027-04-03", "Battersea Park 5K, 10K and Half", "Battersea Park", (5_000, 10_000, HALF), "battersea-park-half-marathon-10k-april-2027", "10:30"),
    _r("london", "2027-04-04", "London Landmarks Half Marathon", "Central London", (HALF,), "https://llhm.co.uk/", entries="full"),
    _rt("london", "2027-04-04", "Wimbledon Common 10K and Half", "Wimbledon Common", (10_000, HALF), "wimbledon-common-10k-half-marathon-april-2027", "09:30"),
    _rt("london", "2027-04-07", "Chase the Sun, Olympic Park", "Olympic Park", (5_000, 10_000), "chase-the-sun-qe-olympic-park-5k-10k-april-2027", "19:00"),
    _rt("london", "2027-04-10", "Victoria Park Half, 10K and 5K, April", "Victoria Park", (5_000, 10_000, HALF), "victoria-park-half-marathon-10k-5k-april-2027", "09:30"),
    _rt("london", "2027-04-11", "Finsbury Park 5K, 10K and Half", "Finsbury Park", (5_000, 10_000, HALF), "finsbury-park-5k-10k-half-marathon-junior-run-april-2027", "09:30"),
    _rt("london", "2027-04-17", "Regent's Park 5K and 10K", "Regent's Park", (5_000, 10_000), "regents-park-5k-10k-april-2027", "10:00"),
    _rt("london", "2027-04-18", "Dulwich Park 5K, 10K and Half", "Dulwich Park", (5_000, 10_000, HALF), "dulwich-april-2027", "09:30"),
    _rt("london", "2027-04-21", "Chase the Sun, Battersea Park", "Battersea Park", (5_000, 10_000), "chase-the-sun-battersea-park-5k-10k-april--2027", "19:00"),
    _r("london", "2027-04-24", "London Marathon, Saturday", "Blackheath to The Mall", (MARATHON,), "https://www.londonmarathonevents.co.uk/london-marathon", entries="full"),
    _rt("london", "2027-04-24", "Lee Valley VeloPark", "Lee Valley VeloPark", (1_609, 5_000, 10_000, 16_093, HALF), "lee-valley-velo-park-april-2027", "09:30"),
    _r("london", "2027-04-25", "London Marathon, Sunday", "Blackheath to The Mall", (MARATHON,), "https://www.londonmarathonevents.co.uk/london-marathon", entries="full"),
    _rt("london", "2027-04-28", "Chase the Sun, Hyde Park", "Hyde Park", (5_000, 10_000), "chase-the-sun-hyde-park-5k-10k-april-2027", "19:00"),
    _rt("london", "2027-05-01", "Victoria Park Half, 10K and 5K, May", "Victoria Park", (5_000, 10_000, HALF), "victoria-park-half-marathon-10k-5k-may-2027", "09:30"),
    _rt("london", "2027-05-02", "Crystal Palace 5K, 10K and Half", "Crystal Palace Park", (5_000, 10_000, HALF), "crystal-palace-5k-10k-half-marathon-juniors-may-2027", "10:00"),
    _rt("london", "2027-05-08", "Battersea Park 5K, 10K and Half", "Battersea Park", (5_000, 10_000, HALF), "battersea-park-5k-10k-half-marathon-may-2027", "10:30"),
    _rt("london", "2027-05-09", "Hampton Court Palace 10K", "Hampton Court Palace", (10_000,), "hampton-court-palace-10k-may-2027", "09:00"),
    _rt("london", "2027-05-15", "Queen Elizabeth Olympic Park 5K and 10K", "Olympic Park", (5_000, 10_000), "qe-olympic-park-5k-10k-may-2027", "09:30"),
    _r("london", "2027-05-16", "Hackney Half", "Hackney Marshes", (HALF,), "https://hackneymoves.com/", entries="full"),
    _rt("london", "2027-05-19", "Chase the Sun, Battersea Park", "Battersea Park", (5_000, 10_000), "chase-the-sun-battersea-park-5k-10k-may--2027", "19:00"),
    _rt("london", "2027-05-22", "Hyde Park 5K and 10K", "Hyde Park", (5_000, 10_000), "hyde-park-5k-10k-may-2027", "09:30"),
    _rt("london", "2027-05-29", "Regent's Park 5K and 10K", "Regent's Park", (5_000, 10_000), "regents-park-5k-10k-may-2027", "10:00"),
    _rt("london", "2027-06-05", "Hyde Park 5K and 10K", "Hyde Park", (5_000, 10_000), "hyde-park-5k-10k-june-2027", "09:30"),
    _rt("london", "2027-06-06", "Victoria Park Half, 10K and 5K, June", "Victoria Park", (5_000, 10_000, HALF), "victoria-park-half-marathon-10k-5k-june-2027", "09:30"),
    _rt("london", "2027-06-09", "Chase the Sun, Olympic Park", "Olympic Park", (5_000, 10_000), "chase-the-sun-qe-olympic-park-5k-10k-june-2027", "19:00"),
    _rt("london", "2027-06-16", "Chase the Sun, Battersea Park", "Battersea Park", (5_000, 10_000), "chase-the-sun-battersea-park-5k-10k-june--2027", "19:00"),
    _rt("london", "2027-06-19", "Greenwich Park 5K and 10K", "Greenwich Park", (5_000, 10_000), "greenwich-park-5k-10k-juniors-june-2027", "09:30"),
    _rt("london", "2027-06-20", "Finsbury Park 5K, 10K and Half", "Finsbury Park", (5_000, 10_000, HALF), "finsbury-park-5k-10k-half-marathon-junior-run-june-2027", "09:30"),
    _rt("london", "2027-06-20", "Wimbledon Common 10K and Half", "Wimbledon Common", (10_000, HALF), "wimbledon-common-june-2027", "09:30"),
    _rt("london", "2027-06-26", "Lee Valley VeloPark", "Lee Valley VeloPark", (1_609, 5_000, 10_000, 16_093, HALF), "lee-valley-velo-park-june-2027", "09:30"),
    _rt("london", "2027-06-26", "Regent's Park 5K and 10K", "Regent's Park", (5_000, 10_000), "regents-park-5k-10k-june-2027", "10:00"),
    _rt("london", "2027-06-27", "Richmond Park 10K and Half", "Richmond Park", (10_000, HALF), "richmond-park-half-marathon-june-2027", "09:30"),
    _rt("london", "2027-07-04", "Battersea Park 5K, 10K and Half", "Battersea Park", (5_000, 10_000, HALF), "battersea-park-half-marathon-10k-july-2027"),
    _rt("london", "2027-07-17", "Battersea Park 5K, 10K and Half", "Battersea Park", (5_000, 10_000, HALF), "battersea-park-5k-10k-half-marathon-july-2027", "10:30"),
    _rt("london", "2027-07-17", "Queen Elizabeth Olympic Park 5K and 10K", "Olympic Park", (5_000, 10_000), "qe-olympic-park-5k-10k-july-2027", "09:30"),
    _rt("london", "2027-07-21", "Chase the Sun, Victoria Park", "Victoria Park", (5_000, 10_000, 16_093), "chase-the-sun-victoria-park-5k-10k-10-mile-july-2027", "18:30"),
    _rt("london", "2027-07-28", "Chase the Sun, Battersea Park", "Battersea Park", (5_000, 10_000), "chase-the-sun-battersea-park-5k-10k-july--2027", "19:00"),
    _rt("london", "2027-07-31", "Victoria Park Half, 10K and 5K, July", "Victoria Park", (5_000, 10_000, HALF), "victoria-park-half-marathon-10k-5k-july-2027", "09:30"),
    _rt("london", "2027-08-08", "Battersea Park 5K, 10K and Half", "Battersea Park", (5_000, 10_000, HALF), "battersea-park-5k-10k-half-marathon-august-2027", "10:30"),
    _rt("london", "2027-08-11", "Chase the Sun, Olympic Park", "Olympic Park", (5_000, 10_000), "chase-the-sun-qe-olympic-park-5k-10k-august-2027", "19:00"),
    _rt("london", "2027-08-15", "Richmond Park 10K and Half", "Richmond Park", (10_000, HALF), "richmond-park-half-marathon-august-2027", "09:30"),
    _rt("london", "2027-08-18", "Chase the Sun, Battersea Park", "Battersea Park", (5_000, 10_000), "chase-the-sun-battersea-park-5k-10k-august--2027", "19:00"),
    _rt("london", "2027-08-28", "Lee Valley VeloPark", "Lee Valley VeloPark", (1_609, 5_000, 10_000, 16_093, HALF), "lee-valley-velo-park-august-2027", "09:30"),
    _rt("london", "2027-08-29", "Regent's Park 5K and 10K", "Regent's Park", (5_000, 10_000), "regents-park-5k-10k-august-2027", "10:00"),
    _rt("london", "2027-09-04", "Queen Elizabeth Olympic Park 5K and 10K", "Olympic Park", (5_000, 10_000), "qe-olympic-park-5k-10k-september-2027", "09:30"),
    _r("london", "2027-09-05", "The Big Half", "Tower Bridge to Greenwich", (HALF,), "https://www.londonmarathonevents.co.uk/big-half", entries="later"),
    _rt("london", "2027-09-05", "Wimbledon Common 10K and Half", "Wimbledon Common", (10_000, HALF), "wimbledon-common-september-2027", "09:30"),
    _rt("london", "2027-09-08", "Chase the Sun, Battersea Park", "Battersea Park", (5_000, 10_000), "chase-the-sun-battersea-park-5k-10k-september--2027", "19:00"),
    _rt("london", "2027-09-18", "Hyde Park 5K and 10K", "Hyde Park", (5_000, 10_000), "hyde-park-5k-10k-september-2027", "09:30"),
    _rt("london", "2027-09-19", "Richmond Park 10K and Half", "Richmond Park", (10_000, HALF), "richmond-park-half-marathon-september-2027", "09:30"),
    _rt("london", "2027-09-25", "Battersea Park 5K, 10K and Half", "Battersea Park", (5_000, 10_000, HALF), "battersea-park-5k-10k-half-marathon-september--2027", "10:30"),
    _r("london", "2027-09-26", "London 10,000", "The Mall", (10_000,), "https://www.londonmarathonevents.co.uk/london-10000", entries="open"),
    _rt("london", "2027-09-26", "Clapham Common 5K, 10K and Half", "Clapham Common", (5_000, 10_000, HALF), "clapham-common-10k-september-2027", "09:00"),
    _rt("london", "2027-09-26", "Greenwich Park 5K and 10K", "Greenwich Park", (5_000, 10_000), "greenwich-park-5k-10k-juniors-september-2027", "09:30"),
    _rt("london", "2027-10-06", "Chase the Moon, Battersea Park", "Battersea Park", (5_000, 10_000), "chase-the-moon-battersea-park-5k-10k-october-2027", "19:00"),
    _rt("london", "2027-10-09", "Victoria Park Half, 10K and 5K, October", "Victoria Park", (5_000, 10_000, HALF), "victoria-park-half-marathon-10k-5k-october-2027", "09:30"),
    _r("london", "2027-10-10", "Royal Parks Half Marathon", "Hyde Park", (HALF,), "https://www.royalparkshalf.com/", entries="later"),
    _rt("london", "2027-10-17", "Hampton Court Palace Running Festival", "Hampton Court Palace", (10_000, HALF), "hampton-court-palace-running-festival-presented-by-voltarol-october-2027", "09:00"),
    _rt("london", "2027-10-23", "Battersea Running Festival", "Battersea Park", (HALF, MARATHON), "battersea-park-running-festival-october-2027", "09:00"),
    _rt("london", "2027-10-27", "Chase the Moon, Olympic Park", "Olympic Park", (5_000, 10_000), "chase-the-moon-qe-olympic-park-5k-10k-october-2027", "19:00"),
    _rt("london", "2027-10-30", "Lee Valley VeloPark", "Lee Valley VeloPark", (1_609, 5_000, 10_000, 16_093, HALF), "lee-valley-velo-park-october-2027", "09:30"),
    _rt("london", "2027-10-31", "Richmond Park 10K and Half", "Richmond Park", (10_000, HALF), "richmond-park-half-marathon-october-2027", "09:30"),
    _rt("london", "2027-11-06", "Greenwich Park 5K and 10K", "Greenwich Park", (5_000, 10_000), "greenwich-park-5k-10k-juniors-november-2027", "09:30"),
    _rt("london", "2027-11-13", "Victoria Park Half, 10K and 5K, November", "Victoria Park", (5_000, 10_000, HALF), "victoria-park-5k-10k-half-marathon-november-2027", "09:30"),
    _rt("london", "2027-11-14", "Richmond Park 10K and Half", "Richmond Park", (10_000, HALF), "richmond-park-half-marathon-november-2027", "09:30"),
    _rt("london", "2027-11-17", "Chase the Moon, Battersea Park", "Battersea Park", (5_000, 10_000), "chase-the-moon-battersea-park-5k-10k-november-2027", "19:00"),
    _rt("london", "2027-11-20", "Battersea Park 5K, 10K and Half", "Battersea Park", (5_000, 10_000, HALF), "battersea-park-5k-10k-half-marathon-november-2027", "10:30"),
    _rt("london", "2027-11-21", "Wimbledon Common 10K and Half", "Wimbledon Common", (10_000, HALF), "wimbledon-common-november-2027", "09:30"),
    _rt("london", "2027-11-28", "Finsbury Park 5K, 10K and Half", "Finsbury Park", (5_000, 10_000, HALF), "finsbury-park-5k-10k-half-marathon-junior-run-november-2027", "09:30"),
    _rt("london", "2027-12-04", "Battersea Park 5K, 10K and Half", "Battersea Park", (5_000, 10_000, HALF), "battersea-park-half-marathon-december-2027", "10:30"),
    _rt("london", "2027-12-05", "Crystal Palace 5K, 10K and Half", "Crystal Palace Park", (5_000, 10_000, HALF), "crystal-palace-5k-10k-half-marathon-juniors-december-2027", "10:00"),
    _rt("london", "2027-12-08", "Chase the Moon, Olympic Park", "Olympic Park", (5_000, 10_000), "chase-the-moon-qe-olympic-park-5k-10k-december-2027", "19:00"),
    _rt("london", "2027-12-11", "Victoria Park Half, 10K and 5K, December", "Victoria Park", (5_000, 10_000, HALF), "victoria-park-half-marathon-10k-5k-december-2027", "09:30"),
    _rt("london", "2027-12-12", "Richmond Park 10K and Half", "Richmond Park", (10_000, HALF), "richmond-park-half-marathon-december-2027", "09:30"),
    _rt("london", "2027-12-15", "Chase the Moon, Battersea Park", "Battersea Park", (5_000, 10_000), "chase-the-moon-battersea-park-5k-10k-december-2027", "19:00"),
    _rt("london", "2027-12-18", "Lee Valley VeloPark", "Lee Valley VeloPark", (1_609, 5_000, 10_000, 16_093, HALF), "lee-valley-velo-park-december-2027", "09:30"),
    _rt("london", "2027-12-19", "Wimbledon Common Christmas Run", "Wimbledon Common", (5_000, 10_000), "wimbledon-common-5k-10k-christmas-run-december-2027", "09:30"),
    # --- Madrid
    _r("madrid", "2026-12-31", "San Silvestre Vallecana", "Santiago Bernabéu to Vallecas", (10_000,), "https://www.sansilvestrevallecana.com/", "16:50", closes="2026-12-23"),
    _r("madrid", "2027-01-31", "Media Maratón de Getafe", "Getafe", (HALF,), "https://www.mediadegetafe.com/", "10:30", closes="2027-01-25", entries="open"),
    _r("madrid", "2027-02-14", "Carrera de la Primavera", "Puente del Rey", (5_000, 8_000, 16_000), "https://carreradelaprimavera.es/"),
    _r("madrid", "2027-02-28", "15 km Madrid", "Plaza de Castilla to Puente del Rey", (15_000,), "https://www.madrid15km.es/", "09:00", closes="2027-02-25", entries="open"),
    _r("madrid", "2027-03-07", "La Carrera para Todos", "Ciudad Universitaria", (7_000, 14_000, HALF), "https://www.lacarreraparatodos.com/", "09:30", closes="2027-03-06", entries="open"),
    _r("madrid", "2027-04-04", "Medio Maratón de Madrid", "Paseo de Recoletos", (HALF,), "https://www.mediomaratonmadrid.es/", "09:00", closes="2027-02-15", entries="open"),
    _r("madrid", "2027-04-25", "Maratón de Madrid", "Madrid", (HALF, MARATHON), "https://rocknrollmadridrun.com/", closes="2027-04-10", entries="open"),
    # --- Málaga
    _r("malaga", "2026-12-31", "San Silvestre Palma-Palmilla", "Calle Mark Twain", (2_000, 10_000), "https://deporte.malaga.eu/agenda-deportiva/detalle-de-la-agenda/15-San-Silvestre-Palma-Palmilla/"),
    _r("malaga", "2027-03-07", "Media Maratón de Málaga", "Paseo del Parque", (HALF,), "https://www.mediamaratonmalaga.com/", "08:15", closes="2027-03-01", entries="full"),
    # --- Manchester
    _rt("manchester", "2027-01-17", "Heaton Park 5K, 10K and Half, January", "Heaton Park", (5_000, 10_000, HALF), "run-heaton-park-5k-10k-half-marathon-junior-race-january-2027", "09:30"),
    _rt("manchester", "2027-02-21", "Media City Half Marathon", "Salford", (HALF,), "media-city-half-marathon-february-2027", "09:00"),
    _rt("manchester", "2027-03-28", "Heaton Park 5K, 10K and Half, March", "Heaton Park", (5_000, 10_000, HALF), "run-heaton-park-5k-10k-half-marathon-junior-race-march-2027", "09:30"),
    _r("manchester", "2027-04-18", "Manchester Marathon", "Old Trafford to Oxford Road", (MARATHON,), "https://www.manchestermarathon.co.uk/", entries="full"),
    _rt("manchester", "2027-04-29", "Run Media City 5K and 10K", "Media City, Salford", (5_000, 10_000), "run-media-city-5k-10k-april-2027", "19:00"),
    _rt("manchester", "2027-05-02", "Heaton Park 5K, 10K and Half, May", "Heaton Park", (5_000, 10_000, HALF), "run-heaton-park-5k-10k-half-marathon-junior-race-may-2027", "09:30"),
    _rt("manchester", "2027-05-16", "Women's Run Series Manchester", "Media City, Salford", (5_000, 10_000), "womens-run-series-manchester-5k-10k-may-2027", "10:00"),
    _r("manchester", "2027-05-23", "Great Manchester Run", "Central Manchester", (10_000, HALF), "https://www.greatrun.org/events/great-manchester-run/", closes="2027-05-21", entries="open"),
    _rt("manchester", "2027-05-27", "Run Media City 5K and 10K", "Media City, Salford", (5_000, 10_000), "run-media-city-5k-10k-may-2027", "19:00"),
    _rt("manchester", "2027-06-24", "Run Media City 5K and 10K", "Media City, Salford", (5_000, 10_000), "run-media-city-5k-10k-june-2027", "19:00"),
    _rt("manchester", "2027-07-18", "Stockport 10K", "Edgeley Park, Stockport", (10_000,), "stockport-10k-july-2027", "09:00"),
    _rt("manchester", "2027-07-29", "Run Media City 5K and 10K", "Media City, Salford", (5_000, 10_000), "run-media-city-5k-10k-july-2027", "19:00"),
    _rt("manchester", "2027-08-26", "Run Media City 5K and 10K", "Media City, Salford", (5_000, 10_000), "run-media-city-5k-10k-august-2027", "19:00"),
    _rt("manchester", "2027-09-05", "Altrincham 10K", "Altrincham", (10_000,), "altrincham-10k-2027", "09:30"),
    _rt("manchester", "2027-09-30", "Run Media City 5K and 10K", "Media City, Salford", (5_000, 10_000), "run-media-city-5k-10k-september-2027", "19:00"),
    _r("manchester", "2027-10-03", "Manchester Half Marathon", "Old Trafford", (HALF,), "https://www.manchesterhalfmarathon.com/", entries="later"),
    _rt("manchester", "2027-10-17", "Heaton Park 5K, 10K and Half, October", "Heaton Park", (5_000, 10_000, HALF), "run-heaton-park-5k-10k-half-marathon-junior-race-october-2027", "09:30"),
    _rt("manchester", "2027-12-12", "Heaton Park 5K, 10K and Half, December", "Heaton Park", (5_000, 10_000, HALF), "run-heaton-park-5k-10k-half-marathon-junior-race-december-2027", "09:30"),
    _rt("manchester", "2027-12-18", "Media City Christmas 5K and 10K", "Media City, Salford", (5_000, 10_000), "run-media-city-christmas-5k-10k-december-2027", "09:30"),
    # --- Reading
    _r("reading", "2027-01-10", "Woodcote 10K", "Woodcote", (10_000,), "https://www.woodcote10k.org.uk/", "10:15"),
    _r("reading", "2027-02-21", "Wokingham Half Marathon", "Cantley Park, Wokingham", (HALF,), "https://www.wokinghamhalfmarathon.com/", "09:30", closes="2026-12-31", entries="open"),
    _r("reading", "2027-03-21", "Reading Half Marathon", "Green Park", (HALF,), "https://www.readinghalfmarathon.com/", "10:15", entries="open"),
    _r("reading", "2027-05-30", "Green Park Reading 10K", "Green Park", (10_000,), "https://www.greenparkreading10k.co.uk/races/10k", "10:30", closes="2027-05-23", entries="open"),
    # --- Valencia. All from the calendar of the city's own running programme
    _r("valencia", "2026-12-30", "San Silvestre Valencia", "Valencia", (5_000,), _VALENCIA, "20:00"),
    _r("valencia", "2027-01-10", "5K Valencia Ibercaja", "Valencia", (5_000,), "https://www.10kvalencia.com/", "08:15", closes="2027-01-03", entries="full"),
    _r("valencia", "2027-01-10", "10K Valencia Ibercaja", "Valencia", (10_000,), "https://www.10kvalencia.com/", "09:30", closes="2027-01-03", entries="full"),
    _r("valencia", "2027-01-17", "Carrera Popular Galápagos 3F", "Avinguda de les Tres Creus", (5_000,), _VALENCIA_RACE + "carrera-popular-galapagos-3f/"),
    _r("valencia", "2027-01-31", "Carrera Never Stop Running", "Avinguda de França", (5_000,), _VALENCIA_RACE + "carrera-never-stop-running-nunca-te-rindas/"),
    _r("valencia", "2027-02-14", "Volta a Peu Runners Ciutat de València", "Avinguda d'Aragó", (5_000,), _VALENCIA_RACE + "volta-runners-ciutat-de-valencia/", "08:30"),
    _r("valencia", "2027-02-21", "10KFem", "Valencia", (10_000,), _VALENCIA, "09:00", closes="2027-02-14"),
    _r("valencia", "2027-04-10", "Volta a Peu per la Discapacitat", "Avinguda del Mestre Rodrigo", (5_000,), _VALENCIA_RACE + "volta-a-peu-per-la-discapacitat/", "18:00"),
    _r("valencia", "2027-04-25", "15K Abierta al Mar", "Valencia", (7_500, 15_000), _VALENCIA, "09:00", entries="open"),
    _r("valencia", "2027-05-02", "Carrera de Empresas Valencia", "Avinguda del Mestre Rodrigo", (5_000, 10_000), "https://carreradeempresasvalencia.com/", "09:00"),
    _r("valencia", "2027-05-09", "Carrera José Antonio Redolat", "Avinguda del Mestre Rodrigo", (5_000,), _VALENCIA_RACE + "carrera-jose-antonio-redolat/", "09:00"),
    _r("valencia", "2027-05-16", "Volta a Peu València", "Passeig de l'Albereda", (6_200,), "https://www.voltaapeuvalencia.org/es/"),
    _r("valencia", "2027-05-30", "Carrera Marta Fernández de Castro", "Passeig de l'Albereda", (5_000,), _VALENCIA_RACE + "carrera-marta-fernandez-de-castro/", "09:00"),
    _r("valencia", "2027-06-06", "Ponle Freno Valencia", "Valencia", (5_000, 10_000), _VALENCIA, "09:00"),
    _r("valencia", "2027-09-19", "Volta a Peu als Barris de Sant Marcel·lí i Sant Isidre", "Avinguda de les Tres Creus", (5_000,), _VALENCIA_RACE + "volta-a-peu-als-barris-de-sant-marcelli-i-sant-isidre/"),
    _r("valencia", "2027-09-25", "15K Nocturna Valencia", "Valencia", (15_000,), _VALENCIA, "22:30"),
    _r("valencia", "2027-10-03", "Volta a Peu de les Falles", "Carrer del Marqués de Sotelo", (5_000,), _VALENCIA_RACE + "volta-de-les-falles/", "09:00"),
    _r("valencia", "2027-10-17", "Valencia Contra el Cáncer", "Passeig de l'Albereda", (6_000,), "https://runcancer.com/valencia-contra-el-cancer/", "08:30"),
    _r("valencia", "2027-10-24", "Medio Maratón Valencia", "Valencia", (HALF,), "https://www.valenciaciudaddelrunning.com/medio/medio-maraton/", "08:25", entries="full"),
    _r("valencia", "2027-11-07", "Carrera por la Solidaridad Valencia", "Passeig de l'Albereda", (5_000,), _VALENCIA_RACE + "carrera-por-la-solidaridad-valencia/", "09:00"),
    _r("valencia", "2027-12-05", "Maratón Valencia", "Ciudad de las Artes y las Ciencias", (MARATHON,), "https://www.valenciaciudaddelrunning.com/maraton/maraton/", "08:15", entries="full"),
    _r("valencia", "2027-12-12", "10K Pas Ras al Port de València", "Port de València", (10_000,), _VALENCIA, "09:00"),
]
