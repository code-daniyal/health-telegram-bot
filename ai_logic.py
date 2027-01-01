import os
import sys
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

_groq_api_key = os.getenv("GROQ_API_KEY")
client = Groq(api_key=_groq_api_key) if _groq_api_key else None
_cached_model = None

_DEFAULT_MODELS = (
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "qwen/qwen3-32b",
    "gemma2-9b-it",
    "mixtral-8x7b-32768",
)


def _available_models():
    if client is None:
        return []
    try:
        response = client.models.list()
        models = getattr(response, "data", response)
        return [
            model.id
            for model in models
            if getattr(model, "id", None)
            and "guard" not in model.id.lower()
            and "whisper" not in model.id.lower()
        ]
    except Exception as e:
        print(f"⚠️ Не удалось получить список моделей Groq: {e}", file=sys.stderr, flush=True)
        return []


def _model_candidates():
    global _cached_model

    candidates = []
    env_model = os.getenv("GROQ_MODEL", "").strip()
    if env_model:
        candidates.append(env_model)
    if _cached_model:
        candidates.append(_cached_model)

    available = _available_models()
    for pref in ("llama", "qwen", "gemma", "deepseek", "mixtral"):
        for model_id in available:
            if pref in model_id.lower():
                candidates.append(model_id)
    candidates.extend(available)
    candidates.extend(_DEFAULT_MODELS)

    unique = []
    for model_id in candidates:
        if model_id and model_id not in unique:
            unique.append(model_id)
    return unique


def _resolve_model() -> str:
    global _cached_model
    candidates = _model_candidates()
    if candidates:
        _cached_model = candidates[0]
        return candidates[0]
    raise RuntimeError("Не удалось получить список моделей Groq")


def get_ai_answer(question, history=None, streak=0):
    global _cached_model

    if client is None:
        return "Ошибка: GROQ_API_KEY не настроен"

    context_lines = [f"Текущий стрик: {streak} дн."]
    if history:
        last_items = history[-5:]
        context_lines.append(f"Последние замеры (вес/рост/ИМТ): {last_items}")

    system_prompt = (
        "Ты — помощник в Healthy Bot. Отвечай кратко, по делу и на русском. "
        "Учитывай данные пользователя, но не выдумывай диагнозы.\n"
        + "\n".join(context_lines)
    )

    last_error = None
    for model_name in _model_candidates():
        try:
            completion = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": question},
                ],
            )
            global _cached_model
            _cached_model = model_name
            return completion.choices[0].message.content
        except Exception as e:
            last_error = e
            print(
                f"⚠️ Модель Groq {model_name} недоступна: {e}",
                file=sys.stderr,
                flush=True,
            )

    print(f"❌ Ошибка Groq: {last_error}", file=sys.stderr, flush=True)
    return f"Ошибка: {last_error or 'Не удалось получить ответ от Groq'}"