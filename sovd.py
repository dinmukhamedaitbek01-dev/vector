import streamlit as st
import psycopg2
import pandas as pd
from datetime import datetime

conn = psycopg2.connect(
    host="localhost",
    database="mydb",
    user="myuser",
    password="mypassword"
)

def create_table():
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sovd (
            id SERIAL PRIMARY KEY,
            event_date TIMESTAMP,
            event_type VARCHAR(100),
            ...
        )
    """)
    conn.commit()
def run():
    create_table()  # вот эту строку добавь
    st.title("📋 СОВД — Сообщение о событии")
    # остальной код остаётся как есть
    st.title("📋 СОВД — Сообщение о событии")

    tab1, tab2 = st.tabs(["📝 Заполнить форму", "📊 Статистика"])

    with tab1:
        st.subheader("Обязательное сообщение о событии СОВД (2024)")

        col1, col2 = st.columns(2)
        with col1:
            event_date = st.date_input("Дата события*")
            event_time = st.time_input("Время (UTC)*")
        with col2:
            event_type = st.selectbox("Тип события*", ["Категория А (до 1 часа)", "Категория B (до 3 часов)"])

        location = st.text_input("Место события (ПОД, координаты)")
        
        col3, col4 = st.columns(2)
        with col3:
            atm_point = st.text_input("Пункт ОВД*")
            sector = st.text_input("Сектор")
        with col4:
            service_type = st.text_input("Вид обслуживания")
            branch = st.text_input("Филиал/УП*")

        runway = st.text_input("ИВПП/ГВПП")
        atm_id = st.text_input("ID ATM")

        st.subheader("Срабатывание средств предупреждения")
        col5, col6, col7, col8 = st.columns(4)
        stca = col5.checkbox("STCA")
        msaw = col6.checkbox("MSAW")
        tcas = col7.checkbox("TCAS")
        apw = col8.checkbox("APW")

        separation_violation = st.checkbox("Нарушение минимального эшелонирования")
        weather_info = st.text_area("Метео информация")
        event_cause = st.text_area("Причина события")
        description = st.text_area("Краткое описание события и предпринятых мер*")

        st.subheader("Информация об отправителе")
        col9, col10, col11 = st.columns(3)
        with col9:
            sender_name = st.text_input("Ф.И.О. отправителя")
        with col10:
            sender_position = st.text_input("Должность")
        with col11:
            sender_phone = st.text_input("Телефон")
        sender_branch = st.text_input("Филиал отправителя*")

        if st.button("✅ Отправить сообщение"):
            if description and atm_point and branch:
                event_datetime = datetime.combine(event_date, event_time)
                cur = conn.cursor()
                cur.execute("""
                    INSERT INTO sovd (event_date, event_type, location, atm_point, sector,
                    service_type, branch, runway, atm_id, separation_violation,
                    stca, msaw, tcas, apw, weather_info, event_cause, description,
                    sender_name, sender_position, sender_phone, sender_branch)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (event_datetime, event_type, location, atm_point, sector,
                      service_type, branch, runway, atm_id, separation_violation,
                      stca, msaw, tcas, apw, weather_info, event_cause, description,
                      sender_name, sender_position, sender_phone, sender_branch))
                conn.commit()
                st.success("✅ Сообщение успешно отправлено!")
            else:
                st.error("❌ Заполните обязательные поля!")

    with tab2:
        st.subheader("📊 Статистика событий")
        df = pd.read_sql("SELECT * FROM sovd ORDER BY created_at DESC", conn)
        
        if len(df) > 0:
            col1, col2, col3 = st.columns(3)
            col1.metric("Всего событий", len(df))
            col2.metric("Категория А", len(df[df["event_type"].str.contains("А")]))
            col3.metric("Категория B", len(df[df["event_type"].str.contains("B")]))
            
            st.subheader("По филиалам")
            st.bar_chart(df["branch"].value_counts())
            
            st.subheader("Все события")
            st.dataframe(df[["event_date", "event_type", "branch", "atm_point", "description"]])
        else:
            st.info("Пока нет данных. Заполните первую форму!")


if __name__ == "__main__":
    run()


if __name__ == "__main__":
    run()
