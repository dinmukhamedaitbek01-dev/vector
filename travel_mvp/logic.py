from datetime import date

COMMON_HOTELS = {
    "hilton": 5,
    "marriott": 5,
    "sheraton": 5,
    "holiday inn": 4,
    "novotel": 4,
    "iberostar": 4,
    "barceló": 4,
}

CITY_SUGGESTIONS = {
    "барселона": ["Hotel Catalonia", "NH Collection", "H10"] ,
    "париж": ["Novotel Paris", "Hôtel Mercure", "Ibis Styles"],
    "анталия": ["Titanic Beach", "Limak" , "Rixos Premium"],
    "египет": ["Steigenberger", "Sunrise", "Rixos"],
}


def normalize_text(value: str) -> str:
    return value.strip().lower() if isinstance(value, str) else ""


def assess_tour(
    hotel_name: str,
    city: str,
    supplier: str,
    star_rating: str,
    price: float,
    meal_plan: str,
    transfer: str,
    cancellation: str,
    nights: int,
    description: str,
):
    score = 100
    issues = []

    hotel_key = normalize_text(hotel_name)
    city_key = normalize_text(city)
    supplier_key = normalize_text(supplier)

    if not supplier_key:
        score -= 25
        issues.append("Не указан поставщик тура — повышенный риск ответственности агента.")

    if not hotel_key:
        score -= 20
        issues.append("Не указан отель. Невозможно проверить качество размещения.")
    elif hotel_key in COMMON_HOTELS:
        score += 5
        issues.append(f"Отель похож на известный бренд ({hotel_name}).")
    else:
        score -= 5
        issues.append("Отель не распознан из базы известных брендов — проверьте отзывы.")

    if star_rating and star_rating != "?":
        stars = int(star_rating)
        if stars <= 2:
            score -= 25
            issues.append("Низкий уровень отеля (1–2 звезды). Клиенты могут быть недовольны.")
        elif stars == 3:
            score -= 10
            issues.append("Отель среднего уровня. Убедитесь, что цена соответствует качеству.")
        elif stars >= 4:
            score += 5
    else:
        score -= 10
        issues.append("Не указан звездный рейтинг — это усложняет оценку.")

    if price <= 0:
        score -= 30
        issues.append("Некорректная цена тура.")
    else:
        average = 1200 + nights * 100
        if price < average * 0.65:
            score -= 20
            issues.append("Цена тура слишком низкая — возможно, скрыты дополнительные расходы.")
        elif price > average * 1.5:
            score -= 15
            issues.append("Цена выше среднего — проверьте, оправдан ли высокий тариф.")

    if meal_plan == "Без питания":
        score -= 10
        issues.append("Питание не включено. Клиенты могут заплатить дополнительно на месте.")
    elif meal_plan == "Завтрак":
        score -= 5
        issues.append("Включён только завтрак. Альтернатива должна быть понятна клиенту.")
    else:
        score += 3

    if transfer == "Самостоятельный":
        score -= 15
        issues.append("Трансфер не включён. Это увеличивает риск недовольства клиента.")
    elif transfer == "Дополнительный":
        score -= 5
        issues.append("Трансфер оплачивается отдельно — уточните стоимость.")
    else:
        score += 2

    if cancellation == "Без возврата":
        score -= 20
        issues.append("Отмена невозможна или сильно ограничена.")
    elif cancellation == "Предоплата":
        score -= 5
        issues.append("Есть предоплата. Уточните условия замены тура.")
    else:
        score += 5

    if len(description.strip()) < 10:
        issues.append("Добавьте больше деталей об экскурсиях, трансфере и страховке.")

    score = max(min(score, 100), 0)

    recommendations = CITY_SUGGESTIONS.get(city_key, [])
    if not recommendations:
        recommendations = ["Проверьте отзывы на Booking.com", "Сравните условия трансфера", "Уточните наличие страховки"]

    return {
        "score": score,
        "issues": issues,
        "recommendations": recommendations,
        "hotel_recognized": hotel_key in COMMON_HOTELS,
    }
