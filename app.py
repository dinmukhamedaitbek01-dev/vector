import streamlit as st
from sovd import run as run_sovd
from flight import run as run_flight
from vector import run as run_vector
from db_admin import run as run_db_admin

st.set_page_config(
    page_title="Авиационный портал",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.sidebar.title("Навигация")
page = st.sidebar.radio(
    "Раздел",
    ["Главная", "СОВД", "Рейсы", "Каталог", "DB Input"]
)

st.markdown(
    """
    <style>
    .hero {
        background: linear-gradient(135deg, #0b3d91 0%, #1b7ed0 100%);
        border-radius: 24px;
        padding: 40px;
        color: white;
        box-shadow: 0 20px 60px rgba(0,0,0,0.15);
        margin-bottom: 24px;
    }
    .hero h1 {
        margin-bottom: 8px;
        font-size: 3rem;
    }
    .hero p {
        font-size: 1.15rem;
        line-height: 1.7;
        margin-top: 0;
    }
    .feature-card {
        background: white;
        border-radius: 18px;
        padding: 24px;
        box-shadow: 0 16px 40px rgba(15,23,42,0.08);
        transition: transform 0.2s ease;
    }
    .feature-card:hover {
        transform: translateY(-3px);
    }
    .feature-card h4 {
        margin: 0 0 10px;
    }
    .feature-card p {
        margin: 0;
        color: #44475a;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if page == "Главная":
    st.markdown(
        """
        <div class="hero">
            <h1>Добро пожаловать в авиационный портал</h1>
            <p>Удобный интерфейс для заполнения СОВД, просмотра статистики рейсов и управления каталогом.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("### Что вы можете сделать")
    cols = st.columns(4)

    cards = [
        ("📋 СОВД", "Заполните обязательное сообщение о событии и просмотрите результаты по филиалам."),
        ("✈️ Рейсы", "Анализ статуса рейсов: выполнено, отменено, задержано и по операторам."),
        ("🛍️ Каталог", "Показать товарный каталог и средние цены по категориям."),
        ("📊 Отчеты", "Легко переключаться между страницами и видеть показатели в одном месте."),
    ]

    for col, (title, text) in zip(cols, cards):
        col.markdown(
            f"""
            <div class="feature-card">
                <h4>{title}</h4>
                <p>{text}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("---")
    st.subheader("Выберите раздел слева, чтобы перейти к нужному модулю")
    st.info("СОВД, Рейсы и Каталог управляются из одной страницы приложения.")

elif page == "СОВД":
    run_sovd()

elif page == "Рейсы":
    run_flight()

elif page == "Каталог":
    run_vector()

elif page == "DB Input":
    run_db_admin()
