import streamlit as st
from datetime import date
from logic import assess_tour

st.set_page_config(page_title="Tour Risk Assistant", page_icon="🌍", layout="wide")

st.title("Tour Risk Assistant")
st.markdown(
    """
    Простой помощник для турагентов: оценка риска тура и качества отеля перед продажей.
    Введите данные тура и получите рекомендации по рискам и возможным улучшениям.
    """
)

with st.form("tour_form"):
    col1, col2 = st.columns(2)
    with col1:
        tour_name = st.text_input("Название тура")
        hotel_name = st.text_input("Название отеля")
        city = st.text_input("Город / направление")
        supplier = st.text_input("Поставщик тура / агентство")
        travel_date = st.date_input("Дата начала тура", date.today())
        nights = st.number_input("Ночей", min_value=1, max_value=60, value=7)
    with col2:
        star_rating = st.selectbox("Звезды отеля", ["?", "1", "2", "3", "4", "5"])
        price = st.number_input("Цена тура на человека, USD", min_value=0.0, step=50.0, value=1200.0)
        meal_plan = st.selectbox("Питание", ["Все включено", "Полупансион", "Завтрак", "Без питания"])
        transfer = st.selectbox("Трансфер", ["Включен", "Дополнительный", "Самостоятельный"])
        cancellation = st.selectbox("Условия отмены", ["Гибкая", "Предоплата", "Без возврата"])
        description = st.text_area("Краткие детали (экскурсии, страховка, ожидания)")

    submitted = st.form_submit_button("Проверить тур")

if submitted:
    result = assess_tour(
        hotel_name=hotel_name,
        city=city,
        supplier=supplier,
        star_rating=star_rating,
        price=price,
        meal_plan=meal_plan,
        transfer=transfer,
        cancellation=cancellation,
        nights=int(nights),
        description=description,
    )

    st.markdown("## Результат оценки")
    st.metric("Итоговый риск-скор", f"{result['score']} / 100")

    if result["score"] >= 80:
        st.success("Тур выглядит безопасным для продажи.")
    elif result["score"] >= 50:
        st.warning("Тур имеет несколько рисков. Стоит проверить детали.")
    else:
        st.error("Тур содержит значительные риски — рекомендую переделать предложение.")

    st.markdown("### Основные замечания")
    for issue in result["issues"]:
        st.write(f"- {issue}")

    st.markdown("### Рекомендации")
    for note in result["recommendations"]:
        st.write(f"- {note}")

    st.markdown("---")
    st.subheader("Что проверить дальше")
    st.write(
        "Убедитесь, что отель имеет хорошие отзывы, трансфер понятен клиенту и условия отмены прозрачны."
    )

    if result["hotel_recognized"]:
        st.info("Отель распознан как известный бренд — это положительный фактор.")
    else:
        st.info("Проверьте отзывы об отеле и его фактические условия.")

    if tour_name:
        st.write(f"**Тур:** {tour_name}")
    st.write(f"**Дата начала:** {travel_date}")
    st.write(f"**Количество ночей:** {nights}")
