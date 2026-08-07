import os
import streamlit as st
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.3-70b-versatile"


def run_agent(system_prompt: str, user_message: str) -> str:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        max_tokens=1024,
    )
    return response.choices[0].message.content


def analyst_agent(business_info: str) -> str:
    system = """Ты агент-аналитик. Твоя задача — проанализировать бизнес клиента
    и определить точный портрет целевой аудитории.
    Опиши: кто эти люди, где они находятся, какие у них боли, сколько им лет,
    какой у них доход. Будь конкретным и практичным. Отвечай на русском."""
    return run_agent(system, f"Вот информация о бизнесе: {business_info}")


def strategy_agent(business_info: str, audience: str) -> str:
    system = """Ты агент-стратег. Твоя задача — предложить конкретные каналы
    и способы найти потенциальных клиентов для этого бизнеса.
    Дай топ-5 конкретных мест где искать клиентов (Instagram, WhatsApp группы,
    локации, события и т.д.). Для каждого канала — конкретное действие. Отвечай на русском."""
    return run_agent(system, f"Бизнес: {business_info}\n\nЦелевая аудитория: {audience}")


def copywriter_agent(business_info: str, audience: str) -> str:
    system = """Ты агент-копирайтер. Напиши 3 варианта короткого сообщения
    для привлечения клиентов. Сообщения должны быть живыми, не рекламными,
    цеплять с первых слов. Каждый вариант — для разного канала (Instagram DM,
    WhatsApp, личная встреча). Отвечай на русском."""
    return run_agent(system, f"Бизнес: {business_info}\n\nАудитория: {audience}")


def orchestrator(business_info: str):
    st.info("Менеджер принял задачу. Запускаю команду агентов...")

    with st.spinner("Агент-аналитик изучает твой бизнес..."):
        audience = analyst_agent(business_info)
    st.success("Аналитик готов!")

    with st.spinner("Агент-стратег ищет каналы..."):
        strategy = strategy_agent(business_info, audience)
    st.success("Стратег готов!")

    with st.spinner("Агент-копирайтер пишет сообщения..."):
        messages = copywriter_agent(business_info, audience)
    st.success("Копирайтер готов!")

    return audience, strategy, messages


def main():
    st.set_page_config(page_title="AI Менеджер для бизнеса", page_icon="🤖", layout="wide")
    st.title("🤖 AI Менеджер для малого бизнеса")
    st.caption("Опиши свой бизнес — агенты найдут тебе клиентов")

    business_info = st.text_area(
        "Расскажи о своём бизнесе",
        placeholder="Например: Я владелец барбершопа в Алматы, район Бостандык. "
                    "Работаем 2 года, стрижки от 3000 тенге. Хочу больше клиентов 25-35 лет.",
        height=150,
    )

    if st.button("🚀 Запустить агентов", type="primary"):
        if not business_info.strip():
            st.error("Опиши свой бизнес!")
            return

        audience, strategy, messages = orchestrator(business_info)

        st.divider()
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("👥 Твоя целевая аудитория")
            st.write(audience)

            st.subheader("📍 Где искать клиентов")
            st.write(strategy)

        with col2:
            st.subheader("✉️ Готовые сообщения клиентам")
            st.write(messages)

        st.divider()
        st.success("Готово! Сохрани результат и начни действовать сегодня.")


if __name__ == "__main__":
    main()
