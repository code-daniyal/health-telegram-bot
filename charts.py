import io
import matplotlib.pyplot as plt
from database import get_user_progress


def create_bmi_chart(user_id):
    records = get_user_progress(user_id)
    if not records:
        return None

    weights = []
    bmis = []
    for record in records:
        try:
            weights.append(float(record["weight"]))
            bmis.append(float(record["bmi"]))
        except (KeyError, TypeError, ValueError):
            continue

    if not weights or not bmis:
        return None

    labels = list(range(1, len(weights) + 1))

    fig, ax = plt.subplots(figsize=(6, 4))
    buffer = io.BytesIO()
    try:
        ax.plot(labels, bmis, marker="o", linestyle="-", label="ИМТ")
        ax.plot(labels, weights, marker="s", linestyle="--", label="Вес")

        ax.set_title("Прогресс пользователя")
        ax.set_xlabel("Записи")
        ax.set_ylabel("Значение")
        ax.legend()
        ax.grid(True)

        fig.savefig(buffer, format="png", bbox_inches="tight")
        buffer.seek(0)
        return buffer
    except Exception:
        buffer.close()
        raise
    finally:
        plt.close(fig)