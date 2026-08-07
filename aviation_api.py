import os
import io
import psycopg2
from fastapi import FastAPI, HTTPException, Request, Response, Depends
from fastapi.responses import HTMLResponse, StreamingResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from datetime import datetime, timedelta
from dotenv import load_dotenv
from typing import Optional
from jose import JWTError, jwt
import bcrypt
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "aviation-secret-key-change-in-production")
ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 8

FONT_PATH = os.path.join(os.path.dirname(__file__), "fonts", "Arial.ttf")
FONT_BOLD_PATH = os.path.join(os.path.dirname(__file__), "fonts", "Arial Bold.ttf")
pdfmetrics.registerFont(TTFont("Arial", FONT_PATH))
pdfmetrics.registerFont(TTFont("Arial-Bold", FONT_BOLD_PATH))

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")


# --- Auth helpers ---

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def create_token(username: str) -> str:
    expire = datetime.utcnow() + timedelta(hours=TOKEN_EXPIRE_HOURS)
    return jwt.encode({"sub": username, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(request: Request) -> Optional[str]:
    token = request.cookies.get("access_token")
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None


def require_auth(request: Request) -> str:
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user

PG_HOST = os.getenv("PG_HOST", "localhost")
PG_DATABASE = os.getenv("PG_DATABASE", "mydb")
PG_USER = os.getenv("PG_USER", "myuser")
PG_PASSWORD = os.getenv("PG_PASSWORD", "mypassword")


def get_conn():
    return psycopg2.connect(
        host=PG_HOST, database=PG_DATABASE,
        user=PG_USER, password=PG_PASSWORD,
    )


def init_db(conn):
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS as_events (
                id SERIAL PRIMARY KEY,
                event_type TEXT, anv_choice TEXT, num_as TEXT,
                as_date TIMESTAMP, description TEXT, district TEXT,
                operator TEXT, airline TEXT, aircraft_type TEXT,
                cause TEXT, pso_performed BOOLEAN DEFAULT FALSE,
                reporter TEXT, created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS pso_events (
                id SERIAL PRIMARY KEY,
                as_event_id INTEGER REFERENCES as_events(id),
                pso_status TEXT, engaged_means TEXT, sar TEXT,
                headquarters TEXT, time_created TIMESTAMP,
                time_ended TIMESTAMP, created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        conn.commit()


class ANVEvent(BaseModel):
    as_date: str
    as_time: str
    place: Optional[str] = ""
    description: str


class OtherEvent(BaseModel):
    district: str
    operator: str
    airline: Optional[str] = ""
    aircraft_type: str
    cause: str
    pso_required: bool
    description: str


class PSOEvent(BaseModel):
    as_event_id: int
    pso_status: str
    engaged_means: str
    sar: str
    headquarters: str
    time_created: str
    time_ended: str


@app.get("/login", response_class=HTMLResponse)
async def login_page():
    with open("static/login.html", encoding="utf-8") as f:
        return f.read()


@app.post("/login")
async def login(request: Request, response: Response):
    data = await request.json()
    username = data.get("username", "").strip()
    password = data.get("password", "")
    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT password_hash, full_name FROM users WHERE username=%s", (username,))
        row = cur.fetchone()
    conn.close()
    if not row or not verify_password(password, row[0]):
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")
    token = create_token(username)
    resp = Response(content='{"success": true}', media_type="application/json")
    resp.set_cookie("access_token", token, httponly=True, max_age=TOKEN_EXPIRE_HOURS * 3600)
    return resp


@app.get("/logout")
async def logout():
    resp = RedirectResponse(url="/login")
    resp.delete_cookie("access_token")
    return resp


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")
    with open("static/aviation.html", encoding="utf-8") as f:
        return f.read()


def next_anv_number(conn) -> str:
    with conn.cursor() as cur:
        cur.execute("SELECT num_as FROM as_events WHERE event_type='АНВ' ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
        if row and row[0] and row[0].isdigit():
            return str(int(row[0]) + 1).zfill(4)
        return "0001"


@app.post("/submit/anv")
async def submit_anv(data: ANVEvent, request: Request):
    require_auth(request)
    try:
        conn = get_conn()
        init_db(conn)
        num_as = next_anv_number(conn)
        event_datetime = datetime.strptime(f"{data.as_date} {data.as_time}", "%Y-%m-%d %H:%M")
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO as_events (event_type, anv_choice, num_as, as_date, place, description, pso_performed)
                   VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id""",
                ("АНВ", "Да", num_as, event_datetime, data.place, data.description, False),
            )
            event_id = cur.fetchone()[0]
            conn.commit()
        conn.close()
        return {"success": True, "event_id": event_id, "num_as": num_as}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/submit/other")
async def submit_other(data: OtherEvent, request: Request):
    require_auth(request)
    try:
        conn = get_conn()
        init_db(conn)
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO as_events (event_type, anv_choice, district, operator, airline,
                   aircraft_type, cause, description, pso_performed)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
                ("Другое", "Нет", data.district, data.operator, data.airline,
                 data.aircraft_type, data.cause, data.description, data.pso_required),
            )
            event_id = cur.fetchone()[0]
            conn.commit()
        conn.close()
        return {"success": True, "event_id": event_id, "pso_required": data.pso_required}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/submit/pso")
async def submit_pso(data: PSOEvent, request: Request):
    require_auth(request)
    try:
        conn = get_conn()
        time_created = datetime.strptime(data.time_created, "%Y-%m-%dT%H:%M")
        time_ended = datetime.strptime(data.time_ended, "%Y-%m-%dT%H:%M")
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO pso_events (as_event_id, pso_status, engaged_means, sar, headquarters, time_created, time_ended)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (data.as_event_id, data.pso_status, data.engaged_means,
                 data.sar, data.headquarters, time_created, time_ended),
            )
            conn.commit()
        conn.close()
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def get_event_data(event_id: int):
    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM as_events WHERE id = %s", (event_id,))
        cols = [d[0] for d in cur.description]
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Событие не найдено")
        event = dict(zip(cols, row))

        cur.execute("SELECT * FROM pso_events WHERE as_event_id = %s", (event_id,))
        pso_cols = [d[0] for d in cur.description]
        pso_row = cur.fetchone()
        pso = dict(zip(pso_cols, pso_row)) if pso_row else None
    conn.close()
    return event, pso


@app.get("/export/pdf/{event_id}")
async def export_pdf(event_id: int):
    event, pso = get_event_data(event_id)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=2*cm, rightMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    story = []

    title_style = ParagraphStyle('title', fontName='Arial-Bold',
                                  fontSize=16, spaceAfter=6,
                                  textColor=colors.HexColor('#0b3d91'))
    sub_style = ParagraphStyle('sub', fontName='Arial',
                                fontSize=10, textColor=colors.grey, spaceAfter=20)
    section_style = ParagraphStyle('section', fontName='Arial-Bold',
                                    fontSize=12, textColor=colors.HexColor('#0b3d91'),
                                    spaceBefore=14, spaceAfter=8)

    story.append(Paragraph("Авиационное событие", title_style))
    story.append(Paragraph(f"Сформировано: {datetime.now().strftime('%d.%m.%Y %H:%M')}", sub_style))

    def make_table(data):
        t = Table(data, colWidths=[5.5*cm, 11*cm])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#eef2ff')),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#0b3d91')),
            ('FONTNAME', (0, 0), (0, -1), 'Arial-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Arial'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ROWBACKGROUNDS', (1, 0), (1, -1), [colors.white, colors.HexColor('#f8f9fc')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dde3f0')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('PADDING', (0, 0), (-1, -1), 8),
        ]))
        return t

    story.append(Paragraph("Основные данные", section_style))
    main_data = [
        ["Тип события", event.get("event_type") or "—"],
        ["Номер", event.get("num_as") or "—"],
        ["Дата", str(event.get("as_date") or "—")],
        ["Место", event.get("place") or "—"],
        ["Район", event.get("district") or "—"],
        ["Эксплуатант", event.get("operator") or "—"],
        ["Авиакомпания", event.get("airline") or "—"],
        ["Тип ВС", event.get("aircraft_type") or "—"],
        ["Причина", event.get("cause") or "—"],
        ["Описание", event.get("description") or "—"],
        ["ПСО проводилось", "Да" if event.get("pso_performed") else "Нет"],
    ]
    story.append(make_table(main_data))

    if pso:
        story.append(Paragraph("ПСО", section_style))
        pso_data = [
            ["Стадия", pso.get("pso_status") or "—"],
            ["Средства", pso.get("engaged_means") or "—"],
            ["SAR", pso.get("sar") or "—"],
            ["Штаб", pso.get("headquarters") or "—"],
            ["Время создания", str(pso.get("time_created") or "—")],
            ["Время завершения", str(pso.get("time_ended") or "—")],
        ]
        story.append(make_table(pso_data))

    doc.build(story)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/pdf",
                             headers={"Content-Disposition": f"attachment; filename=event_{event_id}.pdf"})


@app.get("/export/word/{event_id}")
async def export_word(event_id: int):
    event, pso = get_event_data(event_id)

    doc = Document()
    style = doc.styles['Normal']
    style.font.name = 'Arial'
    style.font.size = Pt(11)

    title = doc.add_heading('Авиационное событие', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.runs[0].font.color.rgb = RGBColor(11, 61, 145)

    doc.add_paragraph(f"Сформировано: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
    doc.add_paragraph("")

    doc.add_heading('Основные данные', level=1)
    table = doc.add_table(rows=0, cols=2)
    table.style = 'Table Grid'

    def add_row(t, label, value):
        row = t.add_row()
        row.cells[0].text = label
        row.cells[0].paragraphs[0].runs[0].bold = True
        row.cells[1].text = str(value) if value else "—"

    fields = [
        ("Тип события", event.get("event_type")),
        ("Номер", event.get("num_as")),
        ("Дата", event.get("as_date")),
        ("Район", event.get("district")),
        ("Эксплуатант", event.get("operator")),
        ("Авиакомпания", event.get("airline")),
        ("Тип ВС", event.get("aircraft_type")),
        ("Причина", event.get("cause")),
        ("Описание", event.get("description")),
        ("ПСО проводилось", "Да" if event.get("pso_performed") else "Нет"),
    ]
    for label, value in fields:
        add_row(table, label, value)

    if pso:
        doc.add_paragraph("")
        doc.add_heading('ПСО', level=1)
        pso_table = doc.add_table(rows=0, cols=2)
        pso_table.style = 'Table Grid'
        for label, value in [
            ("Стадия", pso.get("pso_status")),
            ("Средства", pso.get("engaged_means")),
            ("SAR", pso.get("sar")),
            ("Штаб", pso.get("headquarters")),
            ("Время создания", pso.get("time_created")),
            ("Время завершения", pso.get("time_ended")),
        ]:
            add_row(pso_table, label, value)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return StreamingResponse(buf,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename=event_{event_id}.docx"})


# ===================== PSO REPORT =====================

class PSOReport(BaseModel):
    # Шапка
    region: Optional[str] = ""
    identification_number: Optional[str] = ""
    pso_date: Optional[str] = ""
    # Часть 1
    aircraft_type: Optional[str] = ""
    aircraft_tail: Optional[str] = ""
    flight_number: Optional[str] = ""
    operator: Optional[str] = ""
    onboard_equipment: Optional[str] = ""
    location_coordinates: Optional[str] = ""
    location_district: Optional[str] = ""
    planned_route: Optional[str] = ""
    emergency_incerfa: bool = False
    emergency_alerfa: bool = False
    emergency_detresfa: bool = False
    weather_conditions: Optional[str] = ""
    notification_method: Optional[str] = ""
    # Часть 2.1
    initial_actions: Optional[str] = ""
    sar_forces_1: Optional[str] = ""
    main_assumptions: Optional[str] = ""
    # Часть 2.2
    search_plan_justification: Optional[str] = ""
    search_plan_changes: Optional[str] = ""
    daily_operations: Optional[str] = ""
    object_found_info: Optional[str] = ""
    object_not_found_reason: Optional[str] = ""
    # Часть 2.3
    survivors_condition: Optional[str] = ""
    sar_forces_rescue: Optional[str] = ""
    evacuation_details: Optional[str] = ""
    problems: Optional[str] = ""
    # Часть 3
    object_found_details: Optional[str] = ""
    search_suspended_details: Optional[str] = ""
    # Часть 4
    conclusions: Optional[str] = ""
    recommendations: Optional[str] = ""
    center_remarks: Optional[str] = ""
    sar_remarks: Optional[str] = ""
    # Приложения
    app_meteo: int = 0
    app_observers: int = 0
    app_maps: int = 0
    app_equipment: int = 0
    app_items: int = 0
    app_photos: int = 0
    app_distribution: int = 0
    # Подписи
    sig_position: Optional[str] = ""
    sig_full_name: Optional[str] = ""
    sig_date: Optional[str] = ""


@app.get("/pso", response_class=HTMLResponse)
async def pso_page(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login")
    with open("static/pso.html", encoding="utf-8") as f:
        return f.read()


@app.post("/submit/pso-report")
async def submit_pso_report(data: PSOReport, request: Request):
    require_auth(request)
    try:
        conn = get_conn()
        pso_date = datetime.strptime(data.pso_date, "%Y-%m-%d").date() if data.pso_date else None
        sig_date = datetime.strptime(data.sig_date, "%Y-%m-%d").date() if data.sig_date else None
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO pso_reports (
                    region, identification_number, pso_date,
                    aircraft_type, aircraft_tail, flight_number, operator, onboard_equipment,
                    location_coordinates, location_district, planned_route,
                    emergency_incerfa, emergency_alerfa, emergency_detresfa,
                    weather_conditions, notification_method,
                    initial_actions, sar_forces_1, main_assumptions,
                    search_plan_justification, search_plan_changes, daily_operations,
                    object_found_info, object_not_found_reason,
                    survivors_condition, sar_forces_rescue, evacuation_details, problems,
                    object_found_details, search_suspended_details,
                    conclusions, recommendations, center_remarks, sar_remarks,
                    app_meteo, app_observers, app_maps, app_equipment,
                    app_items, app_photos, app_distribution,
                    sig_position, sig_full_name, sig_date
                ) VALUES (
                    %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                    %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                    %s,%s,%s,%s,%s,%s,%s,%s,%s,%s
                ) RETURNING id""",
                (data.region, data.identification_number, pso_date,
                 data.aircraft_type, data.aircraft_tail, data.flight_number,
                 data.operator, data.onboard_equipment,
                 data.location_coordinates, data.location_district, data.planned_route,
                 data.emergency_incerfa, data.emergency_alerfa, data.emergency_detresfa,
                 data.weather_conditions, data.notification_method,
                 data.initial_actions, data.sar_forces_1, data.main_assumptions,
                 data.search_plan_justification, data.search_plan_changes,
                 data.daily_operations, data.object_found_info, data.object_not_found_reason,
                 data.survivors_condition, data.sar_forces_rescue,
                 data.evacuation_details, data.problems,
                 data.object_found_details, data.search_suspended_details,
                 data.conclusions, data.recommendations,
                 data.center_remarks, data.sar_remarks,
                 data.app_meteo, data.app_observers, data.app_maps,
                 data.app_equipment, data.app_items, data.app_photos, data.app_distribution,
                 data.sig_position, data.sig_full_name, sig_date)
            )
            report_id = cur.fetchone()[0]
            conn.commit()
        conn.close()
        return {"success": True, "report_id": report_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/export/pso-pdf/{report_id}")
async def export_pso_pdf(report_id: int, request: Request):
    require_auth(request)
    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM pso_reports WHERE id=%s", (report_id,))
        cols = [d[0] for d in cur.description]
        row = cur.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Отчёт не найден")
    r = dict(zip(cols, row))

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=2*cm, rightMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    story = []

    def style(name, font='Arial', size=10, bold=False, color='#000000', space_before=0, space_after=6, align=0):
        return ParagraphStyle(name, fontName='Arial-Bold' if bold else 'Arial',
                              fontSize=size, textColor=colors.HexColor(color),
                              spaceBefore=space_before, spaceAfter=space_after, alignment=align)

    title_s = style('t', bold=True, size=16, color='#0b3d91', space_after=4, align=1)
    sub_s = style('s', size=10, color='#666666', space_after=16, align=1)
    part_s = style('p', bold=True, size=13, color='#0b3d91', space_before=14, space_after=8)
    sub_part_s = style('sp', bold=True, size=11, color='#1a4a8a', space_before=10, space_after=6)
    label_s = style('l', bold=True, size=10, color='#333333', space_before=6, space_after=2)
    body_s = style('b', size=10, space_after=4)

    def tbl(data, col_widths=None):
        if col_widths is None:
            col_widths = [5*cm, 11.5*cm]
        t = Table(data, colWidths=col_widths)
        t.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Arial-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Arial'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#eef2ff')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d0d8ea')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('PADDING', (0, 0), (-1, -1), 7),
            ('ROWBACKGROUNDS', (1, 0), (1, -1), [colors.white, colors.HexColor('#f8f9fc')]),
        ]))
        return t

    def val(v): return str(v) if v else "—"
    def yes_no(v): return "Да" if v else "Нет"

    # Заголовок
    story.append(Paragraph("ОТЧЁТ О ПОИСКОВО-СПАСАТЕЛЬНОЙ ОПЕРАЦИИ", title_s))
    story.append(Paragraph(f"Сформировано: {datetime.now().strftime('%d.%m.%Y %H:%M')}", sub_s))
    story.append(tbl([
        ["Регион/Место", val(r.get('region'))],
        ["Идентификационный номер", val(r.get('identification_number'))],
        ["Дата проведения ПСО", val(r.get('pso_date'))],
    ]))
    story.append(Spacer(1, 10))

    # Часть 1
    story.append(Paragraph("ЧАСТЬ 1. ИНФОРМАЦИЯ ОБ ОБЪЕКТЕ ПОИСКА", part_s))
    emergency = ", ".join(filter(None, [
        "INCERFA" if r.get('emergency_incerfa') else "",
        "ALERFA" if r.get('emergency_alerfa') else "",
        "DETRESFA" if r.get('emergency_detresfa') else "",
    ])) or "—"
    story.append(tbl([
        ["Тип ВС", val(r.get('aircraft_type'))],
        ["Бортовой номер", val(r.get('aircraft_tail'))],
        ["Номер рейса", val(r.get('flight_number'))],
        ["Эксплуатант", val(r.get('operator'))],
        ["Бортовое оборудование", val(r.get('onboard_equipment'))],
        ["Координаты", val(r.get('location_coordinates'))],
        ["Район", val(r.get('location_district'))],
        ["Намеченный маршрут", val(r.get('planned_route'))],
        ["Характер аварийной ситуации", emergency],
        ["Метеоусловия", val(r.get('weather_conditions'))],
        ["Донесение об оповещении", val(r.get('notification_method'))],
    ]))

    # Часть 2
    story.append(Paragraph("ЧАСТЬ 2. ИНФОРМАЦИЯ О ПРОВЕДЕНИИ ПСО", part_s))
    story.append(Paragraph("2.1. Действия координационного центра", sub_part_s))
    story.append(tbl([
        ["Начальные действия", val(r.get('initial_actions'))],
        ["ПСС и средства / время реагирования", val(r.get('sar_forces_1'))],
        ["Основные предположения", val(r.get('main_assumptions'))],
    ]))
    story.append(Paragraph("2.2. План поиска", sub_part_s))
    story.append(tbl([
        ["Обоснование плана поиска", val(r.get('search_plan_justification'))],
        ["Изменения в плане поиска", val(r.get('search_plan_changes'))],
        ["Ежедневные операции", val(r.get('daily_operations'))],
        ["Объект обнаружен", val(r.get('object_found_info'))],
        ["Объект не обнаружен (причина)", val(r.get('object_not_found_reason'))],
    ]))
    story.append(Paragraph("2.3. Спасание", sub_part_s))
    story.append(tbl([
        ["Состояние выживших", val(r.get('survivors_condition'))],
        ["ПСС и средства", val(r.get('sar_forces_rescue'))],
        ["Информация об эвакуации", val(r.get('evacuation_details'))],
        ["Возникшие проблемы", val(r.get('problems'))],
    ]))

    # Часть 3
    story.append(Paragraph("ЧАСТЬ 3. ПРЕКРАЩЕНИЕ / ПРИОСТАНОВЛЕНИЕ ПСО", part_s))
    story.append(tbl([
        ["Объект обнаружен", val(r.get('object_found_details'))],
        ["Поиск приостановлен", val(r.get('search_suspended_details'))],
    ]))

    # Часть 4
    story.append(Paragraph("ЧАСТЬ 4. ВЫВОДЫ / РЕКОМЕНДАЦИИ", part_s))
    story.append(tbl([
        ["Выводы координатора ПСО", val(r.get('conclusions'))],
        ["Рекомендации координатора ПСО", val(r.get('recommendations'))],
        ["Замечания руководителя КЦ", val(r.get('center_remarks'))],
        ["Замечания координатора ПСО", val(r.get('sar_remarks'))],
    ]))

    # Приложения
    story.append(Paragraph("ПРИЛОЖЕНИЯ", part_s))
    app_data = [
        ["№", "Наименование", "Кол-во листов"],
        ["1", "Метеорологические сводки", val(r.get('app_meteo'))],
        ["2", "Донесения лиц визуального наблюдения", val(r.get('app_observers'))],
        ["3", "Карты ПСО", val(r.get('app_maps'))],
        ["4", "Использование ПСС (часы налёта)", val(r.get('app_equipment'))],
        ["5", "Перечень извлечённых предметов", val(r.get('app_items'))],
        ["6", "Фотографии", val(r.get('app_photos'))],
        ["7", "Список рассылки", val(r.get('app_distribution'))],
    ]
    app_t = Table(app_data, colWidths=[1*cm, 10*cm, 5.5*cm])
    app_t.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, 0), 'Arial-Bold'),
        ('FONTNAME', (0, 1), (-1, -1), 'Arial'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0b3d91')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d0d8ea')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fc')]),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('PADDING', (0, 0), (-1, -1), 7),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('ALIGN', (2, 0), (2, -1), 'CENTER'),
    ]))
    story.append(app_t)

    # Подписи
    story.append(Paragraph("ПОДПИСИ", part_s))
    sig_data = [
        ["Должность / Роль", "ФИО", "Подпись", "Дата"],
        [val(r.get('sig_position')), val(r.get('sig_full_name')), "", val(r.get('sig_date'))],
    ]
    sig_t = Table(sig_data, colWidths=[4*cm, 4.5*cm, 4*cm, 4*cm])
    sig_t.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, 0), 'Arial-Bold'),
        ('FONTNAME', (0, 1), (-1, -1), 'Arial'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0b3d91')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d0d8ea')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('PADDING', (0, 0), (-1, -1), 10),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ROWHEIGHT', (0, 1), (-1, 1), 40),
    ]))
    story.append(sig_t)

    doc.build(story)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/pdf",
                             headers={"Content-Disposition": f"attachment; filename=pso_report_{report_id}.pdf"})
