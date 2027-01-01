import io
import matplotlib.pyplot as plt
from database import get_user_progress


def create_bmi_chart(user_id):
    records = get_user_progress(user_id)
    if not records:
        return None

    weights = [record["weight"] for record in records]
    bmis = [record["bmi"] for record in records]
    labels = list(range(1, len(records) + 1))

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