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
        # Таблица для АНВ (Акт незаконного вмешательства)
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS as_events (
                id SERIAL PRIMARY KEY,
                event_type TEXT,
                anv_choice TEXT,
                num_as TEXT,
                as_date TIMESTAMP,
                reporter TEXT,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """
        )
        
        # Таблица для ПСО (Поисково-спасательная операция)
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS pso_events (
                id SERIAL PRIMARY KEY,
                pso_status TEXT,
                reason TEXT,
                headquarters TEXT,
                engaged_means TEXT,
                time_created TIMESTAMP,
                time_ended TIMESTAMP,
                sar TEXT,
                reporter TEXT,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """
        )
        conn.commit()


def run():
    st.set_page_config(page_title="АС - Привет Галия", page_icon="✈️", layout="wide")

    st.title("АС - Авиационное Событие")
    
    try:
        conn = connect_postgres()
        init_postgres(conn)
    except Exception as e:
        conn = None
        st.error(f"Ошибка подключения к PostgreSQL: {e}")

    # Инициализация состояния сессии
    if "as_submitted" not in st.session_state:
        st.session_state["as_submitted"] = False

    # Выборка Докладчика (будет во всех формах)
    st.subheader("Информация о докладчике")
    reporter_options = ["КНБ", "МЧС", "СГО", "Диспетчер ОВД", "Другое"]
    reporter = st.selectbox("Докладчик*", reporter_options)
    if reporter == "Другое":
        reporter_custom = st.text_input("Укажите докладчика")
        reporter = reporter_custom if reporter_custom else reporter

    # Выборка АНВ
    st.subheader("АНВ - Акт незаконного вмешательства")
    anv_choice = st.radio("АНВ*", ["Да", "Нет"])

    if anv_choice == "Да":
        st.subheader("Форма АНВ")
        num_as = st.text_input("№АС (номер авиационной ситуации)*")
        as_date = st.date_input("Дата события*")
        as_time = st.time_input("Время события*")
        
        if st.button("✅ Отправить АНВ"):
            if st.session_state["as_submitted"]:
                st.info("Форма уже отправлена. Обновите страницу для нового ввода.")
            elif not num_as or not reporter:
                st.error("❌ Заполните все обязательные поля (№АС, Докладчик).")
            else:
                if conn:
                    try:
                        event_datetime = datetime.combine(as_date, as_time)
                        with conn.cursor() as cur:
                            cur.execute(
                                """
                                INSERT INTO as_events (event_type, anv_choice, num_as, as_date, reporter)
                                VALUES (%s, %s, %s, %s, %s)
                                """,
                                ("АНВ", "Да", num_as, event_datetime, reporter),
                            )
                            conn.commit()
                        st.success("✅ АНВ событие сохранено!")
                        st.session_state["as_submitted"] = True
                    except Exception as e:
                        st.error(f"Ошибка сохранения: {e}")
                else:
                    st.error("Ошибка подключения к БД.")

    elif anv_choice == "Нет":
        st.subheader("ПСО - Поисково-спасательная операция")
        
        # Статус ПСО
        pso_status = st.selectbox(
            "Статус ПСО*",
            ["Неопределенный", "Тревога", "Бедствие"]
        )
        
        # Причина
        reason_options = ["Техническая причина", "Человеческий фактор (ЧФ)", "Окружающая среда", "Другое"]
        reason = st.selectbox("Причина*", reason_options)
        if reason == "Другое":
            reason_custom = st.text_input("Укажите причину")
            reason = reason_custom if reason_custom else reason
        
        # Штаб
        headquarters = st.text_input("Штаб*")

        # Задействованные средства
        engaged_means = st.text_area("Задействованные средства*")
        
        # Время создания штаба
        time_created_date = st.date_input("Дата создания штаба*")
        time_created_time = st.time_input("Время создания штаба*")
        
        # Время окончания ПСО
        time_ended_date = st.date_input("Дата окончания ПСО*")
        time_ended_time = st.time_input("Время окончания ПСО*")
        
        # SAR
        sar = st.text_input("SAR")
        
        if st.button("✅ Отправить ПСО"):
            if st.session_state["as_submitted"]:
                st.info("Форма уже отправлена. Обновите страницу для нового ввода.")
            elif not headquarters or not reporter:
                st.error("❌ Заполните все обязательные поля (Штаб, Докладчик, Статус, Причина).")
            else:
                if conn:
                    try:
                        time_created = datetime.combine(time_created_date, time_created_time)
                        time_ended = datetime.combine(time_ended_date, time_ended_time)
                        with conn.cursor() as cur:
                            cur.execute(
                                """
                                INSERT INTO pso_events (pso_status, reason, headquarters, engaged_means, time_created, time_ended, sar, reporter)
                                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                                """,
                                (pso_status, reason, headquarters, engaged_means, time_created, time_ended, sar, reporter),
                            )
                            conn.commit()
                        st.success("✅ ПСО событие сохранено!")
                        st.session_state["as_submitted"] = True
                    except Exception as e:
                        st.error(f"Ошибка сохранения: {e}")
                else:
                    st.error("Ошибка подключения к БД.")


if __name__ == "__main__":
    run()
