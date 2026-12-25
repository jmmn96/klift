"""Races per city, for the Run tab of the iPhone app (ADR 0053). A list kept by hand: no open source covers the UK and Spain.

The rules for this list:
- A date comes from the organiser's own site, or from the city council's. Listing sites are often wrong: they gave one day for the London
  Marathon of 2027, which has two. A race without a date there is not in the list yet.
- Only facts: name, day, start, place, distances and the link. No texts or pictures of others.
- After going through all of them, change CHECKED_ON. The app shows it. New years of a race are new lines; old lines can go.
"""
from __future__ import annotations

from datetime import date, time
from typing import NamedTuple

from .catalogue import slugify

CHECKED_ON = date(2026, 12, 25)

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


class Race(NamedTuple):
    city: str
    held_on: date
    name: str
    place: str
    distances_m: tuple[int, ...]
    url: str
    starts_at: time | None = None   # local time of the first start. None: the organiser doesn't say it, or not clearly

    @property
    def id(self) -> str:
        return f"{self.held_on}-{slugify(self.name)}"


def _r(city: str, day: str, name: str, place: str, distances_m: tuple[int, ...], url: str, start: str | None = None) -> Race:
    return Race(city, date.fromisoformat(day), name, place, distances_m, url, time.fromisoformat(start) if start else None)


_RUNTHROUGH = "https://www.runthrough.co.uk/event/"
_SCOTLAND = "https://www.upandrunningevents.co.uk/"
_VALENCIA = "https://www.valenciaciudaddelrunning.com/calendario/"

RACES: list[Race] = [
    # --- Barcelona
    _r("barcelona", "2026-12-31", "Cursa dels Nassos", "Carrer de Selva de Mar", (10_000,), "https://www.cursadenassos.barcelona/en", "17:15"),
    _r("barcelona", "2027-01-09", "Sant Silvestre CNCatalunya", "Barcelona", (5_000, 10_000), "https://curses.cat/santsilvestrecnc2027/"),
    _r("barcelona", "2027-01-17", "Cursa Mercabarna", "Mercabarna", (5_000, 10_000), "https://www.cursamercabarna.cat/"),
    _r("barcelona", "2027-01-31", "Cursa Moritz Sant Antoni", "Sant Antoni", (5_000, 10_000), "https://www.cursasantantoni.cat/"),
    _r("barcelona", "2027-02-14", "Mitja Marató de Barcelona", "Barcelona", (HALF,), "https://www.mitjamarato.barcelona/en/"),
    _r("barcelona", "2027-02-21", "Correblau", "Parc del Fòrum", (5_000, 10_000), "https://www.aprenemautisme.org/correblau/"),
    _r("barcelona", "2027-03-14", "Marató de Barcelona", "Barcelona", (MARATHON,), "https://zurichmaratobarcelona.es/en/"),
    _r("barcelona", "2027-04-10", "Salomon Run Barcelona", "Montjuïc", (5_000, 10_000), "https://www.salomonrunbarcelona.com/"),
    _r("barcelona", "2027-05-16", "Cursa Nou Barris", "Nou Barris", (5_000, 10_000), "https://cursanoubarris.cat/"),
    _r("barcelona", "2027-05-30", "Cursa Diagonal DiR", "Avinguda Diagonal", (5_000, 10_000), "https://public.dir.cat/en/cursa-diagonal"),
    # --- Edinburgh
    _r("edinburgh", "2027-01-10", "Holyrood Park 5K, 10K and Half", "Holyrood Park", (5_000, 10_000, HALF), _SCOTLAND),
    _r("edinburgh", "2027-01-17", "Cramond Promenade 5K, 10K and Half", "Cramond Promenade", (5_000, 10_000, HALF), _SCOTLAND),
    _r("edinburgh", "2027-01-23", "The Meadows 5K and 10K", "The Meadows", (5_000, 10_000), _SCOTLAND),
    _r("edinburgh", "2027-02-13", "The Love Run Edinburgh", "The Meadows", (5_000, 10_000), _SCOTLAND),
    _r("edinburgh", "2027-04-04", "Men's 10K Edinburgh", "Edinburgh", (10_000,), "https://www.mens10k.com/", "09:30"),
    _r("edinburgh", "2027-05-29", "Edinburgh Marathon Festival 5K and 10K", "Holyrood Park", (5_000, 10_000), "https://www.edinburghmarathon.com/", "09:00"),
    _r("edinburgh", "2027-05-30", "Edinburgh Half Marathon", "Potterrow", (HALF,), "https://www.edinburghmarathon.com/", "08:00"),
    _r("edinburgh", "2027-05-30", "Edinburgh Marathon", "Potterrow", (MARATHON,), "https://www.edinburghmarathon.com/", "10:00"),
    # --- Glasgow
    _r("glasgow", "2027-01-03", "Glasgow Green 5K, 10K and Half", "Glasgow Green", (5_000, 10_000, HALF), _SCOTLAND),
    _r("glasgow", "2027-01-09", "Alexandra Park 5K and 10K", "Alexandra Park", (5_000, 10_000), _SCOTLAND),
    _r("glasgow", "2027-01-16", "Bellahouston Park 5K, 10K and Half", "Bellahouston Park", (5_000, 10_000, HALF), _SCOTLAND),
    _r("glasgow", "2027-01-24", "Victoria Park 5K and 10K", "Victoria Park", (5_000, 10_000), _SCOTLAND),
    _r("glasgow", "2027-01-31", "Pollok Park 5K and 10K", "Pollok Country Park", (5_000, 10_000), _SCOTLAND),
    _r("glasgow", "2027-02-13", "The Love Run Glasgow", "Kelvingrove Park", (5_000, 10_000), _SCOTLAND),
    _r("glasgow", "2027-06-20", "Men's 10K Glasgow", "Glasgow", (10_000,), "https://www.mens10k.com/", "09:30"),
    _r("glasgow", "2027-10-03", "Great Scottish Run", "St Vincent Street", (10_000, HALF), "https://www.greatrun.org/events/great-scottish-run/"),
    # --- Leeds
    _r("leeds", "2027-03-28", "Leeds Running Festival, March", "Roundhay Park", (5_000, 10_000, HALF), _RUNTHROUGH + "leeds-running-festival-march-2027", "09:00"),
    _r("leeds", "2027-05-09", "Leeds Half Marathon", "Headingley Stadium", (HALF,), "https://www.runforall.com/events/half-marathon/leeds-half-marathon/"),
    _r("leeds", "2027-05-09", "Rob Burrow Leeds Marathon", "Headingley Stadium", (MARATHON,), "https://www.runforall.com/events/marathon/leeds-marathon/"),
    _r("leeds", "2027-05-30", "Leeds Running Festival, May", "Roundhay Park", (5_000, 10_000, HALF), _RUNTHROUGH + "leeds-running-festival-may-2027", "09:00"),
    _r("leeds", "2027-06-13", "Leeds 10K", "Leeds", (10_000,), "https://www.runforall.com/events/10k/leeds-10k/"),
    _r("leeds", "2027-08-29", "Leeds Running Festival, August", "Roundhay Park", (5_000, 10_000, HALF), _RUNTHROUGH + "leeds-running-festival-august-2027", "09:00"),
    _r("leeds", "2027-11-28", "Leeds Abbey Dash", "Wellington Street", (10_000,), "https://www.leedshospitalscharity.org.uk/Event/leeds-abbey-dash-2027"),
    # --- Liverpool
    _r("liverpool", "2027-01-03", "Run Aintree, January", "Aintree", (5_000, 10_000, HALF), _RUNTHROUGH + "run-aintree-half-marathon-10k-5k-january-2027", "10:00"),
    _r("liverpool", "2027-02-27", "Stanley Park 10K and Half, February", "Stanley Park", (10_000, HALF), _RUNTHROUGH + "stanley-park-10k-half-marathon-february-2027"),
    _r("liverpool", "2027-03-14", "Liverpool Half Marathon and 10K", "Hill Dickinson Stadium", (10_000, HALF), "https://www.btrliverpool.com/"),
    _r("liverpool", "2027-05-09", "Run Aintree, May", "Aintree", (5_000, 10_000, HALF), _RUNTHROUGH + "run-aintree-half-marathon-10k-5k-may-2027", "10:00"),
    _r("liverpool", "2027-06-19", "Stanley Park 10K and Half, June", "Stanley Park", (10_000, HALF), _RUNTHROUGH + "stanley-park-10k-half-marathon-june-2027", "09:00"),
    _r("liverpool", "2027-07-11", "Run Aintree, July", "Aintree", (5_000, 10_000, HALF), _RUNTHROUGH + "run-aintree-half-marathon-10k-5k-july-2027", "10:00"),
    _r("liverpool", "2027-10-03", "Everton 10K", "Hill Dickinson Stadium", (10_000,), _RUNTHROUGH + "everton-10k-october-2027"),
    _r("liverpool", "2027-10-31", "Run Aintree, October", "Aintree", (5_000, 10_000, HALF), _RUNTHROUGH + "run-aintree-half-marathon-10k-5k-october-2027", "10:00"),
    _r("liverpool", "2027-12-19", "Run Aintree, December", "Aintree", (5_000, 10_000, HALF), _RUNTHROUGH + "run-aintree-half-marathon-10k-5k-december-2027", "10:00"),
    # --- London. The marathon of 2027 is on two days
    _r("london", "2027-01-09", "Battersea Park 5K, 10K and Half", "Battersea Park", (5_000, 10_000, HALF), _RUNTHROUGH + "battersea-park-5k-10k-half-marathon-january-2027", "10:30"),
    _r("london", "2027-01-10", "Victoria Park Half, 10K and 5K, January", "Victoria Park", (5_000, 10_000, HALF), _RUNTHROUGH + "victoria-park-half-marathon-10k-5k-january-2027", "09:30"),
    _r("london", "2027-01-16", "Queen Elizabeth Olympic Park 5K and 10K", "Olympic Park", (5_000, 10_000), _RUNTHROUGH + "queen-elizabeth-olympic-park-5k-10k-january-2027", "09:30"),
    _r("london", "2027-01-17", "Regent's Park 5K and 10K", "Regent's Park", (5_000, 10_000), _RUNTHROUGH + "regents-park-5k-10k-january-2027"),
    _r("london", "2027-02-06", "Hyde Park 5K and 10K", "Hyde Park", (5_000, 10_000), _RUNTHROUGH + "hyde-park-5k-10k-february-2027", "09:30"),
    _r("london", "2027-02-14", "Richmond Park 10K and Half", "Richmond Park", (10_000, HALF), _RUNTHROUGH + "richmond-park-half-marathon-february-2027", "09:30"),
    _r("london", "2027-02-21", "London Winter Run", "Central London", (10_000,), "https://www.londonwinterrun.co.uk/"),
    _r("london", "2027-02-27", "Victoria Park Half, 10K and 5K, February", "Victoria Park", (5_000, 10_000, HALF), _RUNTHROUGH + "victoria-park-half-marathon-10k-5k-february-2027", "09:30"),
    _r("london", "2027-02-28", "London Half and 10K", "London Stadium", (10_000, HALF), _RUNTHROUGH + "london-half-10k-presented-by-trek-february-2027", "09:00"),
    _r("london", "2027-04-04", "London Landmarks Half Marathon", "Central London", (HALF,), "https://llhm.co.uk/"),
    _r("london", "2027-04-24", "London Marathon, Saturday", "Blackheath to The Mall", (MARATHON,), "https://www.londonmarathonevents.co.uk/london-marathon"),
    _r("london", "2027-04-25", "London Marathon, Sunday", "Blackheath to The Mall", (MARATHON,), "https://www.londonmarathonevents.co.uk/london-marathon"),
    _r("london", "2027-05-16", "Hackney Half", "Hackney Marshes", (HALF,), "https://hackneymoves.com/"),
    _r("london", "2027-09-05", "The Big Half", "Tower Bridge to Greenwich", (HALF,), "https://www.londonmarathonevents.co.uk/big-half"),
    _r("london", "2027-09-26", "London 10,000", "The Mall", (10_000,), "https://www.londonmarathonevents.co.uk/london-10000"),
    _r("london", "2027-10-10", "Royal Parks Half Marathon", "Hyde Park", (HALF,), "https://www.royalparkshalf.com/"),
    # --- Madrid
    _r("madrid", "2026-12-31", "San Silvestre Vallecana", "Santiago Bernabéu to Vallecas", (10_000,), "https://www.sansilvestrevallecana.com/", "16:50"),
    _r("madrid", "2027-01-31", "Media Maratón de Getafe", "Getafe", (HALF,), "https://www.mediadegetafe.com/", "10:30"),
    _r("madrid", "2027-02-14", "Carrera de la Primavera", "Puente del Rey", (5_000, 8_000, 16_000), "https://carreradelaprimavera.es/"),
    _r("madrid", "2027-02-28", "15 km Madrid", "Plaza de Castilla to Puente del Rey", (15_000,), "https://www.madrid15km.es/", "09:00"),
    _r("madrid", "2027-03-07", "La Carrera para Todos", "Ciudad Universitaria", (7_000, 14_000, HALF), "https://www.lacarreraparatodos.com/", "09:30"),
    _r("madrid", "2027-04-04", "Medio Maratón de Madrid", "Paseo de Recoletos", (HALF,), "https://www.mediomaratonmadrid.es/", "09:00"),
    _r("madrid", "2027-04-25", "Maratón de Madrid", "Madrid", (HALF, MARATHON), "https://rocknrollmadridrun.com/"),
    # --- Málaga
    _r("malaga", "2026-12-31", "San Silvestre Palma-Palmilla", "Calle Mark Twain", (2_000, 10_000), "https://deporte.malaga.eu/agenda-deportiva/detalle-de-la-agenda/15-San-Silvestre-Palma-Palmilla/"),
    _r("malaga", "2027-03-07", "Media Maratón de Málaga", "Paseo del Parque", (HALF,), "https://www.mediamaratonmalaga.com/", "08:15"),
    # --- Manchester
    _r("manchester", "2027-02-21", "Media City Half Marathon", "Salford", (HALF,), _RUNTHROUGH + "media-city-half-marathon-february-2027", "09:00"),
    _r("manchester", "2027-03-28", "Heaton Park 5K, 10K and Half, March", "Heaton Park", (5_000, 10_000, HALF), _RUNTHROUGH + "run-heaton-park-5k-10k-half-marathon-junior-race-march-2027", "09:30"),
    _r("manchester", "2027-04-18", "Manchester Marathon", "Old Trafford to Oxford Road", (MARATHON,), "https://www.manchestermarathon.co.uk/"),
    _r("manchester", "2027-05-02", "Heaton Park 5K, 10K and Half, May", "Heaton Park", (5_000, 10_000, HALF), _RUNTHROUGH + "run-heaton-park-5k-10k-half-marathon-junior-race-may-2027", "09:30"),
    _r("manchester", "2027-05-23", "Great Manchester Run", "Central Manchester", (10_000, HALF), "https://www.greatrun.org/events/great-manchester-run/"),
    _r("manchester", "2027-07-18", "Stockport 10K", "Edgeley Park, Stockport", (10_000,), _RUNTHROUGH + "stockport-10k-july-2027"),
    _r("manchester", "2027-09-05", "Altrincham 10K", "Altrincham", (10_000,), _RUNTHROUGH + "altrincham-10k-2027", "09:30"),
    _r("manchester", "2027-10-03", "Manchester Half Marathon", "Old Trafford", (HALF,), "https://www.manchesterhalfmarathon.com/"),
    _r("manchester", "2027-10-17", "Heaton Park 5K, 10K and Half, October", "Heaton Park", (5_000, 10_000, HALF), _RUNTHROUGH + "run-heaton-park-5k-10k-half-marathon-junior-race-october-2027", "09:30"),
    _r("manchester", "2027-12-12", "Heaton Park 5K, 10K and Half, December", "Heaton Park", (5_000, 10_000, HALF), _RUNTHROUGH + "run-heaton-park-5k-10k-half-marathon-junior-race-december-2027", "09:30"),
    # --- Reading
    _r("reading", "2027-01-10", "Woodcote 10K", "Woodcote", (10_000,), "https://www.woodcote10k.org.uk/", "10:15"),
    _r("reading", "2027-03-21", "Reading Half Marathon", "Green Park", (HALF,), "https://www.readinghalfmarathon.com/", "10:15"),
    _r("reading", "2027-05-30", "Green Park Reading 10K", "Green Park", (10_000,), "https://www.greenparkreading10k.co.uk/races/10k", "10:30"),
    # --- Valencia. All from the calendar of the city's own running programme
    _r("valencia", "2026-12-30", "San Silvestre Valencia", "Valencia", (5_000,), _VALENCIA, "20:00"),
    _r("valencia", "2027-01-10", "5K Valencia Ibercaja", "Valencia", (5_000,), "https://www.10kvalencia.com/", "08:15"),
    _r("valencia", "2027-01-10", "10K Valencia Ibercaja", "Valencia", (10_000,), "https://www.10kvalencia.com/", "09:30"),
    _r("valencia", "2027-02-21", "10KFem", "Valencia", (10_000,), _VALENCIA, "09:00"),
    _r("valencia", "2027-04-25", "15K Abierta al Mar", "Valencia", (7_500, 15_000), _VALENCIA, "09:00"),
    _r("valencia", "2027-06-06", "Ponle Freno Valencia", "Valencia", (5_000, 10_000), _VALENCIA, "09:00"),
    _r("valencia", "2027-09-25", "15K Nocturna Valencia", "Valencia", (15_000,), _VALENCIA, "22:30"),
    _r("valencia", "2027-10-24", "Medio Maratón Valencia", "Valencia", (HALF,), "https://www.valenciaciudaddelrunning.com/medio/medio-maraton/", "08:25"),
    _r("valencia", "2027-12-05", "Maratón Valencia", "Ciudad de las Artes y las Ciencias", (MARATHON,), "https://www.valenciaciudaddelrunning.com/maraton/maraton/", "08:15"),
    _r("valencia", "2027-12-12", "10K Pas Ras al Port de València", "Port de València", (10_000,), _VALENCIA, "09:00"),
]
