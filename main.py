import os
import streamlit as st
import psycopg2
import pandas as pd
from datetime import datetime

# Конфигурация БД
PG_HOST = os.getenv("PG_HOST", "localhost")
PG_DATABASE = os.getenv("PG_DATABASE", "mydb")
PG_USER = os.getenv("PG_USER", "myuser")
PG_PASSWORD = os.getenv("PG_PASSWORD", "mypassword")


def connect_postgres():
    return psycopg2.connect(
        host=PG_HOST,
        database=PG_DATABASE,
        user=PG_USER,
        password=PG_PASSWORD,
    )


def init_postgres(conn):
    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS as_events (
                id SERIAL PRIMARY KEY,
                event_type TEXT,
                anv_choice TEXT,
                num_as TEXT,
                as_date TIMESTAMP,
                description TEXT,
                district TEXT,
                operator TEXT,
                airline TEXT,
                aircraft_type TEXT,
                cause TEXT,
                pso_performed BOOLEAN DEFAULT FALSE,
                reporter TEXT,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS pso_events (
                id SERIAL PRIMARY KEY,
                pso_status TEXT,
                engaged_means TEXT,
                sar TEXT,
                headquarters TEXT,
                time_created TIMESTAMP,
                time_ended TIMESTAMP,
                reporter TEXT,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """
        )

        cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name='as_events'")
        existing_as_columns = {row[0] for row in cur.fetchall()}
        for column_name, column_def in [
            ("description", "TEXT"),
            ("district", "TEXT"),
            ("operator", "TEXT"),
            ("airline", "TEXT"),
            ("aircraft_type", "TEXT"),
            ("cause", "TEXT"),
            ("pso_performed", "BOOLEAN DEFAULT FALSE"),
        ]:
            if column_name not in existing_as_columns:
                cur.execute(f"ALTER TABLE as_events ADD COLUMN {column_name} {column_def}")

        cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name='pso_events'")
        existing_pso_columns = {row[0] for row in cur.fetchall()}
        for column_name, column_def in [
            ("engaged_means", "TEXT"),
            ("sar", "TEXT"),
            ("headquarters", "TEXT"),
            ("time_created", "TIMESTAMP"),
            ("time_ended", "TIMESTAMP"),
        ]:
            if column_name not in existing_pso_columns:
                cur.execute(f"ALTER TABLE pso_events ADD COLUMN {column_name} {column_def}")

        conn.commit()


def run():
    st.set_page_config(page_title="Авиационное событие", page_icon="✈️", layout="wide")

    st.title("Авиационное событие")
    st.caption("Выберите тип события и заполните форму пошагово.")

    try:
        conn = connect_postgres()
        init_postgres(conn)
    except Exception as e:
        conn = None
        st.error(f"Ошибка подключения к PostgreSQL: {e}")

    if "step" not in st.session_state:
        st.session_state["step"] = 0
    if "mode" not in st.session_state:
        st.session_state["mode"] = ""
    if "as_submitted" not in st.session_state:
        st.session_state["as_submitted"] = False

    if st.session_state["step"] == 0:
        st.markdown("<h3 style='text-align:center;'>Выберите вариант</h3>", unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        with col1:
            if st.button("1. АНВ (Акт незаконного вмешательства)"):
                st.session_state["mode"] = "anv"
                st.session_state["step"] = 1
        with col2:
            if st.button("2. Другое"):
                st.session_state["mode"] = "other"
                st.session_state["step"] = 2
        return

    if st.session_state["step"] == 1:
        st.markdown("<h2 style='text-align:center;'>АНВ</h2>", unsafe_allow_html=True)
        st.caption("Заполните параметры АНВ и отправьте форму.")

        num_as = st.text_input("№")
        as_date = st.date_input("Дата АНВ")
        as_time = st.time_input("Время АНВ")
        description = st.text_area("Краткое описание")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("⬅️ Назад"):
                st.session_state["step"] = 0
                st.session_state["mode"] = ""
        with col2:
            if st.button("✅ Отправить АНВ"):
                if not num_as or not description:
                    st.error("Заполните № и краткое описание.")
                elif conn:
                    try:
                        event_datetime = datetime.combine(as_date, as_time)
                        with conn.cursor() as cur:
                            cur.execute(
                                """
                                INSERT INTO as_events (event_type, anv_choice, num_as, as_date, description, pso_performed)
                                VALUES (%s, %s, %s, %s, %s, %s)
                                """,
                                ("АНВ", "Да", num_as, event_datetime, description, False),
                            )
                            conn.commit()
                        st.success("✅ АНВ сохранено!")
                        st.session_state["as_submitted"] = True
                    except Exception as e:
                        st.error(f"Ошибка сохранения: {e}")
                else:
                    st.error("Ошибка подключения к БД.")
        return

    if st.session_state["step"] == 2:
        st.markdown("<h2 style='text-align:center;'>Описание</h2>", unsafe_allow_html=True)
        st.caption("Заполните данные события и, при необходимости, перейдите к форме ПСО.")

        district = st.text_input("Район")
        operator = st.text_input("Эксплуатант")
        airline = st.text_input("Авиакомпания")
        aircraft_type = st.text_input("Тип ВС")
        cause_options = ["тех. причина", "окружающая среда", "другое"]
        cause = st.selectbox("Причина", cause_options)
        if cause == "другое":
            cause = st.text_input("Укажите причину") or "другое"
        pso_required = st.checkbox("Проводилось ли ПСО?")
        description = st.text_area("Краткое описание")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("⬅️ Назад"):
                st.session_state["step"] = 0
                st.session_state["mode"] = ""
        with col2:
            if pso_required:
                if st.button("➡️ Перейти к ПСО"):
                    if not district or not operator or not aircraft_type or not description:
                        st.error("Заполните район, эксплуатант, тип ВС и описание.")
                    elif conn:
                        try:
                            with conn.cursor() as cur:
                                cur.execute(
                                    """
                                    INSERT INTO as_events (event_type, anv_choice, district, operator, airline, aircraft_type, cause, description, pso_performed)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                                    """,
                                    ("Другое", "Нет", district, operator, airline, aircraft_type, cause, description, True),
                                )
                                conn.commit()
                            st.session_state["step"] = 3
                            st.success("✅ Данные события сохранены. Заполните форму ПСО.")
                        except Exception as e:
                            st.error(f"Ошибка сохранения: {e}")
                    else:
                        st.error("Ошибка подключения к БД.")
            else:
                if st.button("✅ Отправить"):
                    if not district or not operator or not aircraft_type or not description:
                        st.error("Заполните район, эксплуатант, тип ВС и описание.")
                    elif conn:
                        try:
                            with conn.cursor() as cur:
                                cur.execute(
                                    """
                                    INSERT INTO as_events (event_type, anv_choice, district, operator, airline, aircraft_type, cause, description, pso_performed)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                                    """,
                                    ("Другое", "Нет", district, operator, airline, aircraft_type, cause, description, False),
                                )
                                conn.commit()
                            st.success("✅ Событие сохранено!")
                            st.session_state["as_submitted"] = True
                        except Exception as e:
                            st.error(f"Ошибка сохранения: {e}")
                    else:
                        st.error("Ошибка подключения к БД.")
        return

    if st.session_state["step"] == 3:
        st.markdown("<h2 style='text-align:center;'>Поисково-спасательная операция (ПСО)</h2>", unsafe_allow_html=True)
        st.caption("Укажите стадию, средства, SAR и штаб ПСО.")

        pso_status = st.selectbox("Стадия", ["Неопределенный", "Тревога", "Бедствие"])
        engaged_means = st.text_area("Задействованные средства")
        sar = st.text_input("SAR")
        headquarters = st.text_input("Штаб")
        time_created = st.datetime_input("Время создания штаба", value=datetime.now())
        time_ended = st.datetime_input("Время завершения ПСО", value=datetime.now())

        col1, col2 = st.columns(2)
        with col1:
            if st.button("⬅️ Назад к описанию"):
                st.session_state["step"] = 2
        with col2:
            if st.button("✅ Отправить ПСО"):
                if not engaged_means or not sar or not headquarters:
                    st.error("Заполните задействованные средства, SAR и штаб.")
                elif conn:
                    try:
                        with conn.cursor() as cur:
                            cur.execute(
                                """
                                INSERT INTO pso_events (pso_status, engaged_means, sar, headquarters, time_created, time_ended)
                                VALUES (%s, %s, %s, %s, %s, %s)
                                """,
                                (pso_status, engaged_means, sar, headquarters, time_created, time_ended),
                            )
                            conn.commit()
                        st.success("✅ ПСО сохранено!")
                        st.session_state["as_submitted"] = True
                    except Exception as e:
                        st.error(f"Ошибка сохранения: {e}")
                else:
                    st.error("Ошибка подключения к БД.")
        return


if __name__ == "__main__":
    run()
