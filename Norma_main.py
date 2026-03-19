import tkinter as tk
import customtkinter as ctk
import json
import os

# Файл для хранения настроек
CONFIG_FILE = "norma_config.json"

class DetailedCalcApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Калькулятор нормо-часа")
        self.geometry("550x950")
        ctk.set_appearance_mode("Dark") 
        ctk.set_default_color_theme("blue")

        self.saved_data = self.load_settings()

        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=25, pady=25)

        # 1. Заголовок
        header_input = ctk.CTkLabel(main_frame, text="1. Вводные данные расчета нормочаса", font=("Arial", 16, "bold"), anchor="w")
        header_input.pack(fill="x", pady=(0, 15))

        # 2. Поля ввода (Обновленные параметры)
        self.entries = {}
        params = [
            ("Зарплата на руки (Net), руб:", "net", "1200"),
            ("Затраты энергии кВт/ч на оборудование, руб:", "kw", "0.53"),
            ("Аренда полная (месяц), руб:", "rent", "2420"),
            ("Отопление полное (месяц), руб:", "heat", "9000"),
            ("Стоимость оборудования, руб:", "equip_price", "19650"),
            ("Срок амортизации, мес:", "amort_months", "60"),
            ("Дней в месяце:", "days", "22"),
            ("Часов в дне:", "h_day", "7.27"),
            ("Доля станка в нормочасе (%):", "share_pct", "10")
        ]

        for label_text, key, default in params:
            current_val = self.saved_data.get(key, default)
            self.create_input(main_frame, label_text, current_val, key)

        # 3. Кнопка
        self.btn_calc = ctk.CTkButton(main_frame, text="РАССЧИТАТЬ И СОХРАНИТЬ", height=50, font=("Arial", 14, "bold"), command=self.calculate)
        self.btn_calc.pack(pady=25)

        # 4. Результаты
        header_res = ctk.CTkLabel(main_frame, text="2. Результаты и детализация", font=("Arial", 16, "bold"), anchor="w")
        header_res.pack(fill="x", pady=(0, 10))

        res_frame = ctk.CTkFrame(main_frame)
        res_frame.pack(fill="both", expand=False, padx=5, pady=5)

        self.lbl_cost = ctk.CTkLabel(res_frame, text="Себестоимость часа: --", font=("Arial", 16, "bold"), anchor="w")
        self.lbl_cost.pack(fill="x", padx=15, pady=(15, 5))

        self.lbl_nds = ctk.CTkLabel(res_frame, text="С НДС (20%): --", font=("Arial", 19, "bold"), text_color="#2ECC71", anchor="w")
        self.lbl_nds.pack(fill="x", padx=15, pady=(0, 15))

        self.lbl_rent_det = ctk.CTkLabel(res_frame, text="Из них Аренда + Отопл.: --", font=("Arial", 12), text_color="#AAAAAA", anchor="w")
        self.lbl_rent_det.pack(fill="x", padx=15)

        self.lbl_amort_det = ctk.CTkLabel(res_frame, text="Из них Амортизация: --", font=("Arial", 12), text_color="#AAAAAA", anchor="w")
        self.lbl_amort_det.pack(fill="x", padx=15, pady=(0, 15))

        # 5. Пояснение
        self.txt_explain = ctk.CTkTextbox(main_frame, height=200, wrap="word", font=("Arial", 12), fg_color="#2B2B2B", border_width=1, border_color="#444444")
        self.txt_explain.pack(fill="both", expand=True, pady=15)
        self.txt_explain.insert("1.0", "Данные загружены. Нажмите кнопку для расчета...")
        self.txt_explain.configure(state="disabled")

    def create_input(self, parent, label_text, val, key):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", pady=2)
        lbl = ctk.CTkLabel(frame, text=label_text, width=320, anchor="w", text_color="#DDDDDD")
        lbl.pack(side="left", padx=(10, 0))
        # Жирный шрифт для вводимых данных
        entry = ctk.CTkEntry(frame, width=120, border_color="#555555", fg_color="#1E1E1E", font=("Arial", 13, "bold"))
        entry.insert(0, val)
        entry.pack(side="right", padx=10)
        self.entries[key] = entry

    def load_settings(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except: return {}
        return {}

    def save_settings(self, data):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    def calculate(self):
        try:
            # Сбор данных
            raw_data = {k: v.get().replace(',', '.') for k, v in self.entries.items()}
            self.save_settings(raw_data)
            d = {k: float(v) for k, v in raw_data.items()}
            
            total_hours = d['days'] * d['h_day']
            if total_hours <= 0: return

            share_coeff = d['share_pct'] / 100

            # 1. Расчет зарплаты Gross и налогов (Беларусь)
            s_gross = d['net'] / 0.86
            fszn = s_gross * 0.34
            belgos = s_gross * 0.006

            # 2. Расчет амортизации
            amort_per_month = d['equip_price'] / d['amort_months']
            amort_per_hour = amort_per_month / total_hours

            # 3. Распределение аренды и отопления
            rent_h = (d['rent'] * share_coeff) / total_hours
            heat_h = (d['heat'] * share_coeff) / total_hours

            # 4. Итоговая себестоимость (по статьям)
            cost_h = {
                'kw': d['kw'],
                'salary': round(s_gross / total_hours, 2),
                'fszn': round(fszn / total_hours, 2),
                'belgos': round(belgos / total_hours, 2),
                'rent': round(rent_h, 2),
                'heat': round(heat_h, 2),
                'amort': round(amort_per_hour, 2)
            }
            
            cost_total = sum(cost_h.values())
            price_nds = cost_total * 1.2

            # Вывод результатов
            self.lbl_cost.configure(text=f"Себестоимость часа без НДС: {cost_total:.2f} руб.")
            self.lbl_nds.configure(text=f"С НДС (20%): {price_nds:.2f} руб.")
            
            self.lbl_rent_det.configure(text=f"Аренда + Отопл. ({int(d['share_pct'])}%): {cost_h['rent'] + cost_h['heat']:.2f} руб/час")
            self.lbl_amort_det.configure(text=f"Амортизация: {cost_h['amort']:.2f} руб/час ({amort_per_month:.2f} руб/мес)")

            # Формирование пояснения
            explanation = (
                f"ДЕТАЛИ РАСЧЕТА:\n\n"
                f"• АМОРТИЗАЦИЯ: Станок ({d['equip_price']:.0f} руб.) за {d['amort_months']:.0f} мес. "
                f"дает нагрузку {amort_per_month:.2f} руб. в месяц.\n\n"
                f"• ДОЛЯ СТАНКА ({int(d['share_pct'])}%): Из общих счетов на пост отнесено "
                f"{d['rent']*share_coeff:.0f} руб. аренды и {d['heat']*share_coeff:.0f} руб. отопления.\n\n"
                f"• НАЛОГИ: Расходы на ФОТ (Gross + ФСЗН + Страх) составляют {s_gross + fszn + belgos:.2f} руб/мес."
            )

            self.txt_explain.configure(state="normal")
            self.txt_explain.delete("1.0", "end")
            self.txt_explain.insert("1.0", explanation)
            self.txt_explain.configure(state="disabled")
            
        except ValueError:
            self.lbl_cost.configure(text="Ошибка: проверьте ввод")

if __name__ == "__main__":
    app = DetailedCalcApp()
    app.mainloop()