"""Adapter to python-zmanim (KosherJava port).
No zman is returned when the engine cannot calculate it for a date/location.
"""
from datetime import date
from zoneinfo import ZoneInfo

METHODS = {"gra", "mga72", "mga90", "mga120", "degrees16_1", "degrees18", "degrees19_8"}


def _fmt(value):
    return value.strftime("%H:%M") if value is not None else None


def calculate_for_location(day: date, lat: float, lon: float, elevation: float = 0,
                           timezone: str = "Asia/Jerusalem", method: str = "gra"):
    if method not in METHODS:
        raise ValueError(f"שיטת חישוב לא מוכרת: {method}")
    try:
        from zmanim.zmanim_calendar import ZmanimCalendar
        from zmanim.util.geo_location import GeoLocation
    except ImportError as exc:
        raise RuntimeError("ספריית zmanim לא הותקנה") from exc

    ZoneInfo(timezone)
    location = GeoLocation("Selected settlement", lat, lon, timezone, elevation=elevation)
    cal = ZmanimCalendar(geo_location=location, date=day)
    sunrise = cal.sunrise()
    sunset = cal.sunset()
    chatzos = cal.chatzos()
    tzais = cal.tzais()
    alos72 = cal.alos_72()

    if method == "gra":
        shma = cal.sof_zman_shma_gra()
        tefila = cal.sof_zman_tfila_gra()
        mincha_gedola = cal.mincha_gedola()
        mincha_ketana = cal.mincha_ketana()
        plag = cal.plag_hamincha()
    else:
        opts = {
            "mga72": {"offset": 72},
            "mga90": {"offset": 90},
            "mga120": {"offset": 120},
            "degrees16_1": {"degrees": 16.1},
            "degrees18": {"degrees": 18.0},
            "degrees19_8": {"degrees": 19.8},
        }[method]
        start = cal.alos(opts)
        end = cal.tzais(opts)
        shma = cal.sof_zman_shma(start, end)
        tefila = cal.sof_zman_tfila(start, end)
        mincha_gedola = cal.mincha_gedola(start, end)
        mincha_ketana = cal.mincha_ketana(start, end)
        plag = cal.plag_hamincha(start, end)

    values = {
        "עלות השחר 72 דקות": alos72,
        "עלות השחר 16.1 מעלות": cal.alos({"degrees": 16.1}),
        "משיכיר": None,
        "הנץ החמה": sunrise,
        "סוף זמן קריאת שמע": shma,
        "סוף זמן תפילה": tefila,
        "חצות היום": chatzos,
        "מנחה גדולה": mincha_gedola,
        "מנחה קטנה": mincha_ketana,
        "פלג המנחה": plag,
        "שקיעה": sunset,
        "צאת הכוכבים 8.5 מעלות": tzais,
    }
    return {name: _fmt(value) for name, value in values.items()}
