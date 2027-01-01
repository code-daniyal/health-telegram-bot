import json
import os

FILE_NAME = "data.json"


def _clean_data(data):
    if not isinstance(data, dict):
        return {}

    cleaned = {}
    for user_id, records in data.items():
        if not isinstance(records, list):
            continue
        valid_records = []
        for record in records:
            if not isinstance(record, dict):
                continue
            if not all(key in record for key in ("weight", "height", "bmi")):
                continue
            valid_records.append(record)
        if valid_records:
            cleaned[str(user_id)] = valid_records
    return cleaned


def load_data():
    if not os.path.exists(FILE_NAME):
        return {}

    try:
        with open(FILE_NAME, "r", encoding="utf-8") as file:
            data = json.load(file)
        cleaned = _clean_data(data)
        if cleaned != data:
            save_data(cleaned)
        return cleaned
    except (json.JSONDecodeError, OSError, TypeError, ValueError) as error:
        print(f"Ошибка загрузки JSON: {error}")
        try:
            save_data({})
        except Exception:
            pass
        return {}


def save_data(data):
    cleaned = _clean_data(data)
    temporary_name = f"{FILE_NAME}.tmp"
    try:
        directory = os.path.dirname(os.path.abspath(FILE_NAME))
        os.makedirs(directory, exist_ok=True)
        with open(temporary_name, "w", encoding="utf-8") as file:
            json.dump(cleaned, file, indent=4, ensure_ascii=False)
        os.replace(temporary_name, FILE_NAME)
        return True
    except Exception as error:
        print(f"Ошибка сохранения JSON: {error}")
        try:
            if os.path.exists(temporary_name):
                os.remove(temporary_name)
        except OSError:
            pass
        return False


def add_record(user_id, weight, height, bmi):
    user_id = str(user_id)
    data = load_data()
    data.setdefault(user_id, []).append(
        {"weight": weight, "height": height, "bmi": bmi}
    )
    return save_data(data)


def get_user_progress(user_id):
    user_id = str(user_id)
    data = load_data()
    records = data.get(user_id, [])
    return records if isinstance(records, list) else []


def clear_user_data(user_id):
    user_id = str(user_id)
    data = load_data()
    if user_id not in data:
        return False
    del data[user_id]
    return save_data(data)