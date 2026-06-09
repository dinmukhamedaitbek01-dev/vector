import streamlit as st
from db import get_conn
from datetime import datetime

conn = get_conn()

def insert(query, params):
    cur = conn.cursor()
    cur.execute(query, params)
    conn.commit()
    cur.close()

def sovd_form():
    st.subheader("Добавить СОВД")
    event_date = st.date_input("Дата события")
    event_time = st.time_input("Время")
    event_type = st.selectbox("Тип события", ["Категория А", "Категория B"])
    location = st.text_input("Место события")
    atm_point = st.text_input("Пункт ОВД")
    branch = st.text_input("Филиал")
    description = st.text_area("Описание")
    sender_name = st.text_input("Отправитель")

    if st.button("Вставить СОВД"):
        dt = datetime.combine(event_date, event_time)
        query = """
            INSERT INTO sovd (event_date, event_type, location, atm_point, branch, description, sender_name)
            VALUES (%s,%s,%s,%s,%s,%s,%s)
        """
        params = (dt, event_type, location, atm_point, branch, description, sender_name)
        insert(query, params)
        st.success("СОВД добавлен")

def flights_form():
    st.subheader("Добавить рейс")
    flight_no = st.text_input("Номер рейса")
    dep = st.text_input("Вылет")
    arr = st.text_input("Прилёт")
    status = st.selectbox("Статус", ["Выполнен", "Отменён", "Задержан"])
    operator = st.text_input("Оператор")
    flight_type = st.selectbox("Тип рейса", ["Внутренний", "Международный"])

    if st.button("Вставить рейс"):
        query = """
            INSERT INTO flights (flight_no, departure, arrival, status, operator, flight_type)
            VALUES (%s,%s,%s,%s,%s,%s)
        """
        params = (flight_no, dep, arr, status, operator, flight_type)
        insert(query, params)
        st.success("Рейс добавлен")

def products_form():
    st.subheader("Добавить продукт")
    name = st.text_input("Название")
    desc = st.text_area("Описание")
    price = st.number_input("Цена", min_value=0.0, format="%.2f")
    category = st.text_input("Категория")

    if st.button("Вставить продукт"):
        query = """
            INSERT INTO products (name, description, price, category)
            VALUES (%s,%s,%s,%s)
        """
        params = (name, desc, price, category)
        insert(query, params)
        st.success("Продукт добавлен")

def run():
    st.title("DB Admin — Ввод данных в БД")
    table = st.selectbox("Таблица для ввода", ["sovd", "flights", "products"])
    if table == "sovd":
        sovd_form()
    elif table == "flights":
        flights_form()
    else:
        products_form()

if __name__ == "__main__":
    run()
