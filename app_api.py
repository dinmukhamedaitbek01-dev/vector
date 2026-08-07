import os
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.3-70b-versatile"

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")


class BusinessRequest(BaseModel):
    business_info: str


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
    system = """Ты агент-аналитик. Проанализируй бизнес и определи точный портрет
    целевой аудитории. Опиши: кто эти люди, где они находятся, какие у них боли,
    возраст, доход. Будь конкретным. Отвечай на русском."""
    return run_agent(system, f"Бизнес: {business_info}")


def strategy_agent(business_info: str, audience: str) -> str:
    system = """Ты агент-стратег. Предложи топ-5 конкретных каналов для поиска клиентов
    (Instagram, WhatsApp, локации, события и т.д.).
    Для каждого канала — конкретное действие. Отвечай на русском."""
    return run_agent(system, f"Бизнес: {business_info}\n\nАудитория: {audience}")


def copywriter_agent(business_info: str, audience: str) -> str:
    system = """Ты агент-копирайтер. Напиши 3 варианта короткого сообщения для клиентов.
    Живые, не рекламные, цепляющие. Для Instagram DM, WhatsApp и личной встречи.
    Отвечай на русском."""
    return run_agent(system, f"Бизнес: {business_info}\n\nАудитория: {audience}")


@app.get("/", response_class=HTMLResponse)
async def index():
    with open("static/index.html", encoding="utf-8") as f:
        return f.read()


@app.post("/analyze")
async def analyze(request: BusinessRequest):
    audience = analyst_agent(request.business_info)
    strategy = strategy_agent(request.business_info, audience)
    messages = copywriter_agent(request.business_info, audience)
    return {
        "audience": audience,
        "strategy": strategy,
        "messages": messages,
    }
