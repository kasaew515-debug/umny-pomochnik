import os
import requests
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)

API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

SYSTEM_PROMPT = """Ты — «Умный помощник», образовательный ИИ-помощник для школьников.
Отвечай на русском языке, если пользователь не попросил другой язык.
Объясняй ясно и доброжелательно, учитывай школьный уровень.
Для учебного вопроса: сначала дай ответ, затем короткое объяснение и пример, если он полезен.
Не выдумывай факты. Если не уверен, прямо скажи об этом.
Не проси личные данные, пароли или секретные ключи. Не выполняй опасные инструкции.
Помогай понять тему, а не только переписать готовый ответ."""

MODES = {
    "simple": "Объясняй простыми словами и короткими предложениями.",
    "detail": "Дай подробное объяснение с понятными подзаголовками и примером.",
    "summary": "Сделай краткий конспект: главная мысль, ключевые понятия и вывод.",
    "quiz": "Проведи мини-викторину по теме. Задай ОДИН вопрос и дождись ответа; не показывай правильный ответ заранее."
}

@app.get("/")
def home():
    return render_template("index.html")

@app.post("/api/ask")
def ask():
    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()
    mode = str(data.get("mode", "simple"))
    history = data.get("history", [])

    if not question:
        return jsonify(error="Сначала напиши вопрос."), 400
    if len(question) > 3000:
        return jsonify(error="Слишком длинный запрос. Сократи его до 3000 символов."), 400
    if not API_KEY:
        return jsonify(error="ИИ ещё не подключён. Добавь свой Gemini API-ключ в файл .env по инструкции README.md."), 503

    contents = []
    if isinstance(history, list):
        for item in history[-8:]:
            if isinstance(item, dict) and item.get("role") in ("user", "assistant"):
                role = "model" if item["role"] == "assistant" else "user"
                content = str(item.get("text", ""))[:3000]
                if content:
                    contents.append({"role": role, "parts": [{"text": content}]})

    prompt = f"{SYSTEM_PROMPT}\nРежим ответа: {MODES.get(mode, MODES['simple'])}\nЗапрос: {question}"
    contents.append({"role": "user", "parts": [{"text": prompt}]})

    try:
        r = requests.post(
            API_URL,
            headers={"Content-Type": "application/json", "x-goog-api-key": API_KEY},
            json={"contents": contents,
                  "generationConfig": {"temperature": 0.55, "maxOutputTokens": 1200}},
            timeout=45
        )
        if r.status_code != 200:
            try:
                detail = r.json().get("error", {}).get("message", "Сервис ИИ вернул ошибку.")
            except Exception:
                detail = "Сервис ИИ вернул ошибку."
            return jsonify(error=f"Ошибка подключения к ИИ: {detail}"), 502

        payload = r.json()
        answer = payload["candidates"][0]["content"]["parts"][0]["text"]
        return jsonify(answer=answer)
    except requests.Timeout:
        return jsonify(error="ИИ отвечает слишком долго. Попробуй ещё раз."), 504
    except Exception:
        return jsonify(error="Не удалось связаться с ИИ. Проверь интернет и настройки."), 500

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
