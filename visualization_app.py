"""Общие окна визуализации для заданий 2–4 практики."""

from datetime import datetime
from tkinter import colorchooser, filedialog, messagebox, ttk
import tkinter as tk

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import dataset


STUDENT_ID = "70219314"
COLORMAPS = [
    "viridis", "plasma", "inferno", "magma", "cividis", "Greys", "Purples",
    "Blues", "Greens", "Oranges", "Reds", "YlOrBr", "YlOrRd", "OrRd",
    "PuRd", "RdPu", "BuPu", "GnBu", "PuBu", "YlGnBu", "PuBuGn", "BuGn",
    "YlGn", "binary", "gist_yarg", "spring", "summer", "autumn", "winter",
]
DEFAULT_CMAP = "YlOrRd"


def digital_root(value: str) -> int:
    """Вернуть рекурсивную сумму цифр идентификатора."""
    total = sum(int(digit) for digit in value)
    while total > 9:
        total = sum(int(digit) for digit in str(total))
    return total


def marker_for_student(value: str) -> str:
    """Выбрать маркер по таблице индивидуального задания."""
    markers = {1: ".", 2: ",", 3: "o", 4: "v", 5: "^", 6: "<", 7: ">", 8: "1", 9: "<"}
    return markers[digital_root(value)]


def default_brush_color(value: str) -> str:
    """Собрать RGB-цвет из пар цифр последних шести знаков ID."""
    suffix = value[-6:]
    red, green, blue = int(suffix[0:2]), int(suffix[2:4]), int(suffix[4:6])
    return f"#{red:02X}{green:02X}{blue:02X}"


DEFAULT_MARKER = marker_for_student(STUDENT_ID)
DEFAULT_BRUSH_COLOR = default_brush_color(STUDENT_ID)
DEFAULT_BRUSH_SIZE = digital_root(STUDENT_ID) // 2 + 5


class VisualizationApp:
    def __init__(self, root: tk.Tk, mode: str):
        self.root = root
        self.mode = mode
        self.is_basic = mode == "scatter"
        self.is_drawing = mode == "draw"
        self.numeric_columns = dataset.NUMERIC_COLUMNS
        self.all_columns = (
            self.numeric_columns
            if self.is_basic
            else self.numeric_columns + dataset.CATEGORICAL_COLUMNS
        )
        self.current_x = self.all_columns[0]
        self.current_y = self.all_columns[1]
        self.cmap_var = tk.StringVar(value=DEFAULT_CMAP)
        self.brush_color = DEFAULT_BRUSH_COLOR
        self.brush_size_var = tk.StringVar(value=str(DEFAULT_BRUSH_SIZE))
        self.draw_mode = False
        self.stroke_history = []
        self.active_stroke = None
        self.x_buttons = []
        self.y_buttons = []

        self.root.title(self._window_title())
        self.root.geometry("1380x900")
        self.root.minsize(1120, 740)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self._build_ui()
        self.update_plot()

    def _window_title(self) -> str:
        return {
            "scatter": "Первичная визуализация данных",
            "visual": "Улучшенная визуализация данных",
            "draw": "Модификация визуализаций",
        }[self.mode]

    def _build_ui(self) -> None:
        self.root.rowconfigure(1, weight=1)
        self.root.columnconfigure(0, weight=1)

        toolbar = ttk.Frame(self.root, padding=(12, 8))
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(1, weight=1)

        ttk.Label(toolbar, text=self._window_title(), font=("Segoe UI", 12, "bold")).grid(
            row=0, column=0, padx=(0, 18), sticky="w"
        )
        if not self.is_basic:
            ttk.Label(toolbar, text="Цветовая схема").grid(row=0, column=1, sticky="e", padx=6)
            cmap_box = ttk.Combobox(
                toolbar,
                textvariable=self.cmap_var,
                values=COLORMAPS,
                state="readonly",
                width=14,
            )
            cmap_box.grid(row=0, column=2, padx=(0, 16))
            cmap_box.bind("<<ComboboxSelected>>", self._on_cmap_changed)

        if self.is_drawing:
            self.draw_button = tk.Button(
                toolbar,
                text="Рисовать",
                command=self.toggle_draw,
                relief=tk.RAISED,
                padx=10,
            )
            self.draw_button.grid(row=0, column=3, padx=4)
            ttk.Button(toolbar, text="Отменить линию", command=self.undo).grid(
                row=0, column=4, padx=4
            )
            ttk.Label(toolbar, text="Толщина").grid(row=0, column=5, padx=(12, 4))
            self.brush_size = ttk.Spinbox(
                toolbar,
                from_=1,
                to=30,
                width=4,
                textvariable=self.brush_size_var,
                justify="center",
            )
            self.brush_size.grid(row=0, column=6, padx=4)
            self.color_button = tk.Button(
                toolbar,
                text="  ",
                bg=self.brush_color,
                activebackground=self.brush_color,
                command=self.choose_color,
                relief=tk.RAISED,
                width=3,
            )
            self.color_button.grid(row=0, column=7, padx=(4, 12))

        ttk.Button(toolbar, text="Сохранить график", command=self.save_plot).grid(
            row=0, column=8, padx=4
        )

        workspace = ttk.Frame(self.root, padding=(10, 4))
        workspace.grid(row=1, column=0, sticky="nsew")
        workspace.rowconfigure(0, weight=1)
        workspace.columnconfigure(1, weight=1)

        y_panel = ttk.Frame(workspace, padding=(0, 0, 10, 0))
        y_panel.grid(row=0, column=0, sticky="ns")
        ttk.Label(y_panel, text="Ось Y", font=("Segoe UI", 10, "bold")).pack(
            anchor="w", pady=(0, 6)
        )
        for column in self.all_columns:
            button = tk.Button(
                y_panel,
                text=column,
                anchor="w",
                width=24,
                command=lambda selected=column: self.set_axis("y", selected),
            )
            button.pack(fill="x", pady=2)
            self.y_buttons.append((button, column))

        self.figure, self.axes = plt.subplots(figsize=(10, 6.5), dpi=100)
        self.figure.patch.set_facecolor("white")
        self.canvas = FigureCanvasTkAgg(self.figure, master=workspace)
        self.canvas.get_tk_widget().grid(row=0, column=1, sticky="nsew")
        self.canvas.mpl_connect("button_press_event", self._on_press)
        self.canvas.mpl_connect("motion_notify_event", self._on_motion)
        self.canvas.mpl_connect("button_release_event", self._on_release)

        x_panel = ttk.Frame(self.root, padding=(12, 6, 12, 8))
        x_panel.grid(row=2, column=0, sticky="ew")
        ttk.Label(x_panel, text="Ось X", font=("Segoe UI", 10, "bold")).grid(
            row=0, column=0, rowspan=2, sticky="nw", padx=(0, 10)
        )
        columns_per_row = 5
        for index, column in enumerate(self.all_columns):
            button = tk.Button(
                x_panel,
                text=column,
                command=lambda selected=column: self.set_axis("x", selected),
                width=23,
            )
            button.grid(
                row=1 + index // columns_per_row,
                column=1 + index % columns_per_row,
                padx=3,
                pady=2,
                sticky="ew",
            )
            self.x_buttons.append((button, column))
        for column_index in range(1, columns_per_row + 1):
            x_panel.columnconfigure(column_index, weight=1)

        self.status_var = tk.StringVar(value="Готово")
        ttk.Label(self.root, textvariable=self.status_var, anchor="w", padding=(12, 4)).grid(
            row=3, column=0, sticky="ew"
        )
        if self.is_drawing:
            self.root.bind("<Control-z>", self.undo)
            self.root.bind("<Control-Z>", self.undo)
            self.root.bind("<Button-3>", self._on_right_click, add="+")
        self._refresh_axis_buttons()

    def _refresh_axis_buttons(self) -> None:
        for button, column in self.x_buttons:
            selected = column == self.current_x
            button.configure(relief=tk.SUNKEN if selected else tk.RAISED)
        for button, column in self.y_buttons:
            selected = column == self.current_y
            button.configure(relief=tk.SUNKEN if selected else tk.RAISED)

    def set_axis(self, axis: str, column: str) -> None:
        if self.is_drawing:
            self.set_draw_mode(False)
        if axis == "x":
            self.current_x = column
        else:
            self.current_y = column
        self._refresh_axis_buttons()
        self.update_plot()

    def _on_cmap_changed(self, _event=None) -> None:
        self.update_plot()

    def _plot_type(self) -> str:
        if self.is_basic:
            return "scatter"
        x_is_numeric = self.current_x in self.numeric_columns
        y_is_numeric = self.current_y in self.numeric_columns
        if self.current_x == self.current_y:
            return "hist" if x_is_numeric else "pie"
        if not x_is_numeric and y_is_numeric:
            return "bar"
        if x_is_numeric and not y_is_numeric:
            return "box"
        return "scatter"

    def _cmap_colors(self, count: int):
        if count <= 0:
            return []
        return plt.get_cmap(self.cmap_var.get())(np.linspace(0.15, 0.9, count))

    def _category_values(self, column: str) -> pd.Series:
        values = dataset.df[column].astype("string").fillna("(пропуск)")
        return values

    def update_plot(self) -> None:
        self.axes.clear()
        self.stroke_history.clear()
        self.active_stroke = None
        plot_type = self._plot_type()
        data = dataset.df

        if plot_type == "hist":
            values = pd.to_numeric(data[self.current_x], errors="coerce").dropna()
            _counts, _edges, patches = self.axes.hist(values, bins=10, edgecolor="white")
            for patch, color in zip(patches, self._cmap_colors(len(patches))):
                patch.set_facecolor(color)
            self.axes.set_xlabel(self.current_x)
            self.axes.set_ylabel("Частота")
            self.axes.set_title(f"Гистограмма: {self.current_x} (10 интервалов)")
        elif plot_type == "pie":
            counts = self._category_values(self.current_x).value_counts(dropna=False)
            labels = counts.index.tolist() if len(counts) <= 12 else None
            self.axes.pie(
                counts.to_numpy(),
                labels=labels,
                colors=self._cmap_colors(len(counts)),
                startangle=90,
                wedgeprops={"edgecolor": "white", "linewidth": 0.6},
            )
            self.axes.set_title(f"Распределение: {self.current_x} ({len(counts)} категорий)")
            self.axes.axis("equal")
        elif plot_type == "bar":
            counts = self._category_values(self.current_x).value_counts(dropna=False)
            positions = np.arange(len(counts))
            self.axes.bar(positions, counts.to_numpy(), color=self._cmap_colors(len(counts)))
            self._set_category_ticks(positions, counts.index.tolist())
            self.axes.set_xlabel(self.current_x)
            self.axes.set_ylabel("Количество записей")
            self.axes.set_title(f"Частоты категорий: {self.current_x}")
        elif plot_type == "box":
            groups = self._category_values(self.current_y)
            categories = groups.drop_duplicates().tolist()
            box_data = [
                pd.to_numeric(data.loc[groups == category, self.current_x], errors="coerce")
                .dropna()
                .to_numpy()
                for category in categories
            ]
            nonempty = [(category, values) for category, values in zip(categories, box_data) if len(values)]
            if nonempty:
                categories, box_data = map(list, zip(*nonempty))
                result = self.axes.boxplot(box_data, patch_artist=True, showfliers=True)
                for patch, color in zip(result["boxes"], self._cmap_colors(len(box_data))):
                    patch.set_facecolor(color)
                positions = np.arange(1, len(categories) + 1)
                self._set_category_ticks(positions, categories)
            self.axes.set_xlabel(self.current_y)
            self.axes.set_ylabel(self.current_x)
            self.axes.set_title(f"Распределение {self.current_x} по категориям {self.current_y}")
        else:
            x_is_numeric = self.current_x in self.numeric_columns
            y_is_numeric = self.current_y in self.numeric_columns
            if x_is_numeric and y_is_numeric:
                x_values = pd.to_numeric(data[self.current_x], errors="coerce")
                y_values = pd.to_numeric(data[self.current_y], errors="coerce")
            else:
                x_values, _x_categories = pd.factorize(self._category_values(self.current_x), sort=False)
                y_values, _y_categories = pd.factorize(self._category_values(self.current_y), sort=False)
                self.axes.set_xticks(np.arange(len(_x_categories)), labels=_x_categories, rotation=45, ha="right")
                self.axes.set_yticks(np.arange(len(_y_categories)), labels=_y_categories)
            valid = pd.notna(x_values) & pd.notna(y_values)
            scatter_options = {"marker": DEFAULT_MARKER, "edgecolors": "none"}
            if self.is_basic:
                scatter_options["color"] = "#24766D"
            else:
                scatter_options.update(c=np.linspace(0, 1, int(valid.sum())), cmap=self.cmap_var.get())
            self.axes.scatter(np.asarray(x_values)[valid], np.asarray(y_values)[valid], **scatter_options)
            self.axes.set_xlabel(self.current_x)
            self.axes.set_ylabel(self.current_y)
            self.axes.set_title("Точечная диаграмма")

        self.figure.tight_layout()
        self.canvas.draw_idle()
        self.status_var.set(
            f"Тип: {plot_type}; X: {self.current_x}; Y: {self.current_y}; записей: {len(data)}"
        )

    def _set_category_ticks(self, positions, labels) -> None:
        if not len(positions):
            return
        stride = max(1, int(np.ceil(len(positions) / 18)))
        visible = np.arange(0, len(positions), stride)
        self.axes.set_xticks(np.asarray(positions)[visible])
        self.axes.set_xticklabels(
            [str(labels[index]) for index in visible], rotation=45, ha="right"
        )

    def toggle_draw(self) -> None:
        self.set_draw_mode(not self.draw_mode)

    def set_draw_mode(self, enabled: bool) -> None:
        if not self.is_drawing:
            return
        self.draw_mode = enabled
        self.draw_button.configure(relief=tk.SUNKEN if enabled else tk.RAISED)
        try:
            self.canvas.get_tk_widget().configure(cursor="pencil" if enabled else "arrow")
        except tk.TclError:
            self.canvas.get_tk_widget().configure(cursor="cross" if enabled else "arrow")
        self.status_var.set("Режим рисования включён" if enabled else "Режим рисования выключен")

    def _on_right_click(self, _event) -> None:
        if self.draw_mode:
            self.set_draw_mode(False)

    def choose_color(self) -> None:
        _rgb, selected = colorchooser.askcolor(
            color=self.brush_color, title="Цвет рисования", parent=self.root
        )
        if selected:
            self.brush_color = selected
            self.color_button.configure(bg=selected, activebackground=selected)

    def _brush_size(self) -> int:
        try:
            return max(1, min(30, int(self.brush_size_var.get())))
        except ValueError:
            return DEFAULT_BRUSH_SIZE

    def _on_press(self, event) -> None:
        if not self.draw_mode or event.button != 1 or event.inaxes is not self.axes:
            return
        self.active_stroke = {
            "artist": None,
            "x": [],
            "y": [],
        }
        self._append_stroke_point(event)

    def _on_motion(self, event) -> None:
        if self.active_stroke is not None and event.inaxes is self.axes:
            self._append_stroke_point(event)

    def _append_stroke_point(self, event) -> None:
        if event.xdata is None or event.ydata is None:
            return
        stroke = self.active_stroke
        stroke["x"].append(event.xdata)
        stroke["y"].append(event.ydata)
        if stroke["artist"] is None:
            line_width = self._brush_size() * 72 / self.figure.dpi
            (stroke["artist"],) = self.axes.plot(
                stroke["x"],
                stroke["y"],
                color=self.brush_color,
                linewidth=line_width,
                solid_capstyle="projecting",
                solid_joinstyle="miter",
                marker="s",
                markersize=line_width,
                markeredgewidth=0,
                zorder=20,
                clip_on=False,
            )
        else:
            stroke["artist"].set_data(stroke["x"], stroke["y"])
        self.canvas.draw_idle()

    def _on_release(self, event) -> None:
        if self.active_stroke is None:
            return
        if self.active_stroke["artist"] is not None:
            self.stroke_history.append(self.active_stroke["artist"])
        self.active_stroke = None

    def undo(self, _event=None):
        if self.active_stroke is None and self.stroke_history:
            self.stroke_history.pop().remove()
            self.canvas.draw_idle()
            self.status_var.set("Последняя линия отменена")
        return "break"

    def save_plot(self) -> None:
        suggested_name = f"graph{datetime.now():%H_%M_%S}.png"
        path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Сохранить график",
            initialdir=str(dataset.BASE_DIR),
            initialfile=suggested_name,
            defaultextension=".png",
            filetypes=[("PNG", "*.png")],
        )
        if not path:
            return
        try:
            self.figure.savefig(path, format="png", dpi=self.figure.dpi, bbox_inches="tight")
        except OSError as error:
            messagebox.showerror("Ошибка сохранения", str(error), parent=self.root)
            return
        self.status_var.set(f"График сохранён: {path}")

    def close(self) -> None:
        self.set_draw_mode(False)
        plt.close(self.figure)
        self.root.destroy()


def launch(mode: str) -> None:
    root = tk.Tk()
    VisualizationApp(root, mode)
    root.mainloop()