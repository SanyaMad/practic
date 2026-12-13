"""Загрузка и первичный анализ учебного набора заказов."""

from io import StringIO
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "dataset.csv"
REPORT_PATH = BASE_DIR / "report.txt"

NUMERIC_COLUMNS = ["order_quantity", "sales", "discount", "discount_value"]
CATEGORICAL_COLUMNS = [
    "order_status",
    "customer",
    "order_date",
    "product_category",
    "product_sub_category",
]
IDENTIFIER_COLUMNS = ["Unnamed: 0"]

df = pd.read_csv(DATASET_PATH)


def build_report() -> str:
    """Сформировать отчёт с размерностью, типами, пропусками и статистикой."""
    info = StringIO()
    df.info(buf=info)

    sections = [
        "Размерность датасета (строки, колонки):",
        str(df.shape),
        "\nИнформация о типах данных:",
        info.getvalue().rstrip(),
        "\nКоличество незаполненных ячеек:",
        df.isna().sum().to_string(),
        "\nСтатистика по счётным колонкам (среднее; медиана; стандартное отклонение):",
    ]

    for column in NUMERIC_COLUMNS:
        values = df[column].dropna()
        sections.append(
            f"{column}>\t{values.mean():.2f};\t{values.median():.2f};\t{values.std():.2f}"
        )

    sections.append("\nЧастотные распределения категориальных колонок:")
    for column in CATEGORICAL_COLUMNS:
        sections.extend(
            [f"\n{column}", df[column].value_counts(dropna=False).to_string()]
        )

    sections.extend(
        [
            "\nКлассификация колонок:",
            f"Счётные: {', '.join(NUMERIC_COLUMNS)}",
            f"Категориальные: {', '.join(CATEGORICAL_COLUMNS)}",
            f"Идентификатор записи: {', '.join(IDENTIFIER_COLUMNS)}",
        ]
    )
    return "\n".join(sections) + "\n"


if __name__ == "__main__":
    report = build_report()
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(report, end="")