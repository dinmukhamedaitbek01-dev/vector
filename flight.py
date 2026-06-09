import streamlit as st
import psycopg2
import pandas as pd
import plotly.express as px

conn = psycopg2.connect(
    host="localhost",
    database="mydb",
    user="myuser",
    password="mypassword"
)

def run():
    st.title("✈️ Flights")

    df = pd.read_sql("SELECT * FROM flights", conn)

    # Метрики
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Всего рейсов", len(df))
    col2.metric("Выполнено", len(df[df["status"] == "Выполнен"]))
    col3.metric("Отменено", len(df[df["status"] == "Отменён"]))
    col4.metric("Задержано", len(df[df["status"] == "Задержан"]))

    # Фильтр
    flight_type = st.selectbox("Фильтр по типу", ["Все"] + list(df["flight_type"].unique()))
    if flight_type != "Все":
        df = df[df["flight_type"] == flight_type]

    # Таблица
    if st.button("Показать рейсы"):
        df_show = df.copy()
        df_show.columns = ["ID", "Рейс", "Вылет", "Прилёт", "Тип", "Оператор", "Статус", "План", "Факт"]
        st.dataframe(df_show)

    # Графики в две колонки
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("📊 По статусам")
        fig1 = px.pie(df, names="status", title="Статусы рейсов",
                      color="status",
                      color_discrete_map={"Выполнен": "green", "Отменён": "red", "Задержан": "orange"})
        st.plotly_chart(fig1)

    with col_right:
        st.subheader("🏢 По операторам")
        fig2 = px.bar(df["operator"].value_counts().reset_index(),
                      x="operator", y="count",
                      color="operator",
                      title="Рейсы по операторам")
        st.plotly_chart(fig2)

    st.subheader("🌍 Внутренние vs Международные")
    fig3 = px.bar(df["flight_type"].value_counts().reset_index(),
                  x="flight_type", y="count",
                  color="flight_type",
                  title="Типы рейсов")
    st.plotly_chart(fig3)


if __name__ == "__main__":
    run()
