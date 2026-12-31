from datetime import date
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from .db import init_db, connect, get_caller, save_caller, search_settlements, placeholder
from .schemas import ZmanimRequest, CallerSettings
from .calculator import calculate_for_location

app = FastAPI(title="זמני היום – מערכת טלפונית", version="0.1.2")


@app.on_event("startup")
def startup():
    init_db()


@app.get("/health")
def health():
    # Verify the configured database is reachable, not merely that FastAPI started.
    with connect() as db:
        db.execute("SELECT 1")
    return {"status": "ok", "service": "zmanim-ivr", "version": "0.1.2"}


@app.get("/api/settlements")
def settlements(q: str = Query(min_length=1), limit: int = 20):
    return {"items": search_settlements(q, min(max(limit, 1), 100))}


@app.post("/api/settings")
def update_settings(payload: CallerSettings):
    save_caller(payload.phone, settlement_code=payload.settlement_code,
                settlement_name=payload.settlement_name, calculation_method=payload.calculation_method)
    return {"status": "saved"}


@app.get("/api/settings/{phone}")
def read_settings(phone: str):
    return get_caller(phone) or {"phone": phone, "settlement_code": None, "calculation_method": "gra"}


@app.post("/api/zmanim")
def zmanim(payload: ZmanimRequest):
    with connect() as db:
        row = db.execute(
            f"SELECT * FROM settlements WHERE code={placeholder()}",
            (payload.settlement_code,),
        ).fetchone()
    if not row:
        raise HTTPException(404, "היישוב לא נמצא במאגר. יש לטעון את קובץ היישובים.")
    if row["latitude"] is None or row["longitude"] is None or not row["coordinates_verified"]:
        raise HTTPException(409, "ליישוב עדיין אין קואורדינטות מאומתות.")
    try:
        result = calculate_for_location(payload.date, row["latitude"], row["longitude"],
                                        timezone=row["timezone"], method=payload.method)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(422, str(exc))
    return {"settlement": row["name_he"], "date": payload.date.isoformat(),
            "method": payload.method, "zmanim": result}


@app.get("/api/calendar/{settlement_code}/{year}")
def annual_calendar(settlement_code: str, year: int, month: int | None = None):
    if year < 1 or year > 9999:
        raise HTTPException(400, "שנה לא תקינה")
    if month is not None and not 1 <= month <= 12:
        raise HTTPException(400, "חודש לא תקין")
    return {"settlement_code": settlement_code, "year": year, "month": month,
            "status": "calendar_index_ready", "note": "חישוב לוח מלא יתווסף בשלב הבא"}


@app.get("/yemot", response_class=PlainTextResponse)
async def yemot(request: Request):
    """
    Yemot API module response.
    The IVR API expects command-style response fields such as id_list_message.
    Returning a generic 'read=' line here is not a valid substitute for that field.
    """
    greeting = "ברוכים הבאים למערכת זמני היום. ממשק התפריטים והחישוב הקולי נמצא בהשלמה."
    params = request.query_params
    phone = params.get("ApiPhone") or params.get("api_phone") or params.get("phone") or params.get("Phone")

    # Personalization is optional: never let a database lookup failure produce an empty call.
    if phone:
        try:
            prefs = get_caller(phone)
            if prefs and prefs.get("settlement_code"):
                greeting = "ברוכים הבאים למערכת זמני היום. זיהינו הגדרות שמורות עבורכם."
        except Exception:
            pass

    return PlainTextResponse(
        content=f"id_list_message=t-{greeting}&",
        media_type="text/plain; charset=utf-8",
    )
