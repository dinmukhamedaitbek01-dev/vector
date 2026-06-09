import streamlit as st
import pandas as pd
from db import get_conn

conn = get_conn()


def run():
    st.title("Мой первый дашборд 🚀")

    if st.button("Показать каталог"):
        df = pd.read_sql("SELECT * FROM products", conn)
        
        # Переименовываем столбцы
        df.columns = ["№", "Название", "Описание", "Цена", "Категория"]
        
        st.subheader("Каталог товаров")
        st.dataframe(df)
        
        st.subheader("Цены по категориям")
        st.bar_chart(df.groupby("Категория")["Цена"].mean())


if __name__ == "__main__":
    run()
