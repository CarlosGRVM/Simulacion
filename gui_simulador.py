# gui_simulador.py
# Interfaz gráfica del simulador con gráficas y conexión a MySQL
# Versión: municipios + tarifa + anual/mensual + comparación + mejoras
# VERSIÓN CORREGIDA: Compatible con simulator_logic mejorado

import tkinter as tk
from tkinter import ttk, messagebox

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from data_access import (
    listar_municipios,
    listar_tarifas,
    obtener_consumo_anual_municipio,
    obtener_consumo_anual_municipio_tarifa,
    obtener_consumo_mensual_municipio,
    obtener_consumo_mensual_municipio_tarifa,
)

from simulator_logic import (
    simular_escenario, 
    regresion_lineal_simple, 
    regresion_lineal_multiple,
    calcular_ahorro_por_medida
)


COLOR_BG = "#1a0b10"
COLOR_PANEL = "#2a1220"
COLOR_ACCENT = "#e74c3c"
COLOR_TEXT = "#ecf0f1"
COLOR_TEXT_SOFT = "#bdc3c7"

# ---- Constantes para mejoras 2.3, 2.5 y 4.1 ----
COSTO_KWH = 2.5          # pesos por kWh (ajústalo a tu escenario)
ANIO_PROYECCION_HASTA = 2030  # Proyectar hasta 2030
PANEL_KWH_ANUAL = 1500.0 # energía anual por panel (kWh)


class SimuladorConsumoMunicipio(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Simulador de Consumo Eléctrico - Municipio")
        # Ventana más amplia
        self.geometry("1500x800")
        self.configure(bg=COLOR_BG)
        self.resizable(False, False)

        self.municipios = []      # [(cve_mun, nombre), ...]
        self.tarifas = []         # [(id_tarifa, tarifa_desc), ...]
        self.anios = []
        self.consumos = []

        self.anios2 = []
        self.consumos2 = []

        self.meses_detalle = []
        self.consumos_detalle = []
        
        # Para comparación mensual
        self.meses_detalle2 = []
        self.consumos_detalle2 = []

        # Para escalado y tooltips
        self._escala_anual = 1.0
        self._unidad_anual = "kWh"
        self._escala_mensual = 1.0
        self._unidad_mensual = "kWh"

        # Puntos para tooltips (anual y mensual)
        self._annual_points = []    # dicts {x, y, valor, serie}
        self._monthly_points = []   # dicts {x, y, valor, serie}
        self._hover_annot = None    # anotación tooltip (reutilizada)

        self._crear_layout()
        self._cargar_municipios()
        self._cargar_tarifas()

    # ---------------------------------------------------------
    # Utils
    # ---------------------------------------------------------

    def _calcular_escala(self, lista1, lista2=None):
        """Devuelve (factor, unidad) para escalar - ahora siempre retorna kWh."""
        # Siempre mostrar en kWh, sin escalado automático
        return 1.0, "kWh"

    def _clamp_no_negativo(self, valor):
        """Evita valores negativos de consumo."""
        return max(valor, 0.0)

    # ---------------------------------------------------------
    # LAYOUT
    # ---------------------------------------------------------

    def _crear_layout(self):
        frame_top = tk.Frame(self, bg=COLOR_BG)
        frame_top.pack(side="top", fill="x", pady=5)

        tk.Label(
            frame_top,
            text="Curva de consumo eléctrico del municipio",
            font=("Segoe UI", 20, "bold"),
            fg=COLOR_TEXT,
            bg=COLOR_BG,
        ).pack()

        tk.Label(
            frame_top,
            text="Objetivo: Reducir costos y/o consumo sin perder eficiencia de alumbrado",
            font=("Segoe UI", 10),
            fg=COLOR_TEXT_SOFT,
            bg=COLOR_BG,
        ).pack()

        frame_main = tk.Frame(self, bg=COLOR_BG)
        frame_main.pack(expand=True, fill="both", padx=10, pady=(5, 10))

        self._crear_panel_izquierdo(frame_main)
        self._crear_panel_central(frame_main)
        self._crear_panel_derecho(frame_main)

    # ---------------- PANEL IZQUIERDO ----------------

    def _crear_panel_izquierdo(self, parent):
        frame_left = tk.Frame(parent, bg=COLOR_PANEL, width=300)
        frame_left.pack(side="left", fill="y")
        frame_left.pack_propagate(False)

        tk.Label(
            frame_left,
            text="Selección de municipio",
            font=("Segoe UI", 11, "bold"),
            fg=COLOR_TEXT,
            bg=COLOR_PANEL,
        ).pack(pady=(8, 2), anchor="w", padx=10)

        frm_sel = tk.Frame(frame_left, bg=COLOR_PANEL)
        frm_sel.pack(fill="x", padx=8)

        # Municipio principal
        tk.Label(frm_sel, text="Municipio:", bg=COLOR_PANEL, fg=COLOR_TEXT_SOFT) \
            .grid(row=0, column=0, sticky="w")
        self.cb_municipio = ttk.Combobox(frm_sel, state="readonly", width=25)
        self.cb_municipio.grid(row=1, column=0, sticky="we", pady=(0, 5))
        self.cb_municipio.bind("<<ComboboxSelected>>", self._on_municipio_select)

        # Municipio a comparar (opcional)
        tk.Label(frm_sel, text="Comparar con:", bg=COLOR_PANEL, fg=COLOR_TEXT_SOFT) \
            .grid(row=2, column=0, sticky="w")
        self.cb_municipio2 = ttk.Combobox(frm_sel, state="readonly", width=25)
        self.cb_municipio2.grid(row=3, column=0, sticky="we", pady=(0, 5))
        self.cb_municipio2.bind("<<ComboboxSelected>>", self._on_municipio2_select)

        # Tarifa
        tk.Label(frm_sel, text="Tarifa:", bg=COLOR_PANEL, fg=COLOR_TEXT_SOFT) \
            .grid(row=4, column=0, sticky="w")
        self.cb_tarifa = ttk.Combobox(frm_sel, state="readonly", width=25)
        self.cb_tarifa.grid(row=5, column=0, sticky="we", pady=(0, 5))
        self.cb_tarifa.bind("<<ComboboxSelected>>", self._on_tarifa_select)

        # Medidas de ahorro
        tk.Label(
            frame_left,
            text="Medidas de ahorro",
            font=("Segoe UI", 11, "bold"),
            fg=COLOR_TEXT,
            bg=COLOR_PANEL,
        ).pack(pady=(8, 0), anchor="w", padx=10)

        medidas = [
            "Cambiar luminarias a LED",
            "Sensores de movimiento",
            "Atenuación nocturna",
            "Paneles solares urbanos",
            "Mantenimiento preventivo",
            "Modernización de cableado",
            "Monitoreo inteligente"
        ]

        self.vars_medidas = {}
        for m in medidas:
            var = tk.BooleanVar()
            chk = tk.Checkbutton(
                frame_left, text=m, variable=var,
                font=("Segoe UI", 9), fg=COLOR_TEXT,
                bg=COLOR_PANEL, selectcolor=COLOR_BG, anchor="w"
            )
            chk.pack(anchor="w", padx=10)
            self.vars_medidas[m] = var

        btn_sim = tk.Button(
            frame_left,
            text="Simular",
            font=("Segoe UI", 10, "bold"),
            bg=COLOR_ACCENT,
            fg=COLOR_TEXT,
            relief="flat",
            command=self.simular,
        )
        btn_sim.pack(pady=(10, 5), padx=10, fill="x")

        # Botón para resetear la simulación (y volver a valores por defecto)
        btn_reset = tk.Button(
            frame_left,
            text="Resetear simulación",
            font=("Segoe UI", 9),
            bg="#7f8c8d",
            fg=COLOR_TEXT,
            relief="flat",
            command=self.resetear_simulacion,
        )
        btn_reset.pack(pady=(0, 10), padx=10, fill="x")

    # ---------------- PANEL CENTRAL (ANUAL+MENSUAL) ----------------

    def _crear_panel_central(self, parent):
        frame_center = tk.Frame(parent, bg=COLOR_PANEL)
        frame_center.pack(side="left", expand=True, fill="both", padx=10)
        self.frame_center = frame_center

        tk.Label(
            frame_center,
            text="Consumo del municipio",
            font=("Segoe UI", 12, "bold"),
            fg=COLOR_TEXT,
            bg=COLOR_PANEL,
        ).pack(pady=5)

        tk.Label(
            frame_center,
            text="(Gráfica anual: suma de todas las tarifas del municipio, todos los meses)",
            font=("Segoe UI", 9),
            fg=COLOR_TEXT_SOFT,
            bg=COLOR_PANEL,
        ).pack(pady=(0,8))

        frame_plot = tk.Frame(frame_center, bg=COLOR_PANEL)
        frame_plot.pack(expand=True, fill="both", padx=5, pady=5)

        frame_detalle = tk.Frame(frame_center, bg=COLOR_PANEL)
        frame_detalle.pack(fill="x", padx=5, pady=(0, 5))

        tk.Label(
            frame_detalle,
            text="Año para detalle mensual:",
            font=("Segoe UI", 9),
            fg=COLOR_TEXT_SOFT,
            bg=COLOR_PANEL,
        ).pack(side="left", padx=(5, 5))

        self.cb_anio_detalle = ttk.Combobox(frame_detalle, state="readonly", width=10)
        self.cb_anio_detalle.pack(side="left")
        self.cb_anio_detalle.bind("<<ComboboxSelected>>", self._on_anio_detalle)

        fig = Figure(figsize=(8, 5), dpi=100)
        self.ax_anual = fig.add_subplot(211)
        self.ax_mensual = fig.add_subplot(212)

        fig.subplots_adjust(top=0.95, bottom=0.08, left=0.08, right=0.98, hspace=0.35)

        self.ax_anual.set_xlabel("Año", fontsize=9)
        self.ax_anual.set_ylabel("Consumo anual (kWh)", fontsize=9)
        self.ax_anual.set_title("Consumo anual del municipio", fontsize=10, pad=10)
        self.ax_anual.grid(True, alpha=0.3)

        self.ax_mensual.set_xlabel("Mes", fontsize=9)
        self.ax_mensual.set_ylabel("Consumo mensual (kWh)", fontsize=9)
        self.ax_mensual.set_title("Detalle mensual", fontsize=10, pad=10)
        self.ax_mensual.grid(True, alpha=0.3)

        self.canvas = FigureCanvasTkAgg(fig, master=frame_plot)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=5, pady=5)

        # Cursor: tooltips en ambas gráficas
        self.canvas.mpl_connect("motion_notify_event", self._on_hover)

    # ---------------- PANEL DERECHO ----------------

    def _crear_panel_derecho(self, parent):
        frame_right = tk.Frame(parent, bg=COLOR_PANEL, width=340)
        frame_right.pack(side="left", fill="y")
        frame_right.pack_propagate(False)

        tk.Label(
            frame_right,
            text="Estado del municipio",
            font=("Segoe UI", 12, "bold"),
            fg=COLOR_TEXT,
            bg=COLOR_PANEL,
        ).pack(pady=(10, 5))

        self.lbl_consumo_actual = tk.Label(
            frame_right,
            text="Consumo actual: -",
            font=("Segoe UI", 10),
            fg=COLOR_TEXT_SOFT,
            bg=COLOR_PANEL,
            anchor="w",
            justify="left",
            wraplength=320,
        )
        self.lbl_consumo_actual.pack(anchor="w", padx=10, pady=2)

        self.lbl_ahorro = tk.Label(
            frame_right,
            text="Ahorro estimado: -",
            font=("Segoe UI", 10),
            fg=COLOR_TEXT_SOFT,
            bg=COLOR_PANEL,
            anchor="w",
            justify="left",
            wraplength=320,
        )
        self.lbl_ahorro.pack(anchor="w", padx=10, pady=2)

        self.lbl_consumo_nuevo = tk.Label(
            frame_right,
            text="Consumo con medidas: -",
            font=("Segoe UI", 10),
            fg=COLOR_TEXT_SOFT,
            bg=COLOR_PANEL,
            anchor="w",
            justify="left",
            wraplength=320,
        )
        self.lbl_consumo_nuevo.pack(anchor="w", padx=10, pady=2)

        ttk.Separator(frame_right).pack(fill="x", padx=10, pady=10)

        tk.Label(
            frame_right,
            text="Notas / Resumen:",
            font=("Segoe UI", 10, "bold"),
            fg=COLOR_TEXT,
            bg=COLOR_PANEL
        ).pack(anchor="w", padx=10)

        self.txt_notas = tk.Text(
            frame_right, width=34, height=20,
            bg="#1f2833", fg=COLOR_TEXT, relief="flat", wrap="word"
        )
        self.txt_notas.pack(padx=10, pady=5)

    # -------------------- CARGA DE DATOS --------------------

    def _cargar_municipios(self):
        try:
            datos = listar_municipios()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudieron cargar los municipios:\n{e}")
            return

        if not datos:
            messagebox.showwarning("Aviso", "No hay municipios registrados en la BD.")
            return

        self.municipios = datos
        nombres = [nom for _, nom in datos]
        self.cb_municipio["values"] = nombres
        self.cb_municipio2["values"] = ["(Ninguno)"] + nombres

        self.cb_municipio.current(0)
        self.cb_municipio2.current(0)  # "(Ninguno)"

        # Cargar datos automáticamente del primer municipio
        self.cargar_datos_municipio()

    def _cargar_tarifas(self):
        try:
            datos = listar_tarifas()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudieron cargar las tarifas:\n{e}")
            return

        self.tarifas = datos
        valores = ["Todas"] + [t for _, t in datos]
        self.cb_tarifa["values"] = valores
        self.cb_tarifa.current(0)

    # Eventos UI

    def _on_municipio_select(self, event=None):
        self.cargar_datos_municipio()

    def _on_municipio2_select(self, event=None):
        self._cargar_municipio_comparacion()
        self._actualizar_graficas()

    def _on_tarifa_select(self, event=None):
        self.cargar_datos_municipio()

    def _on_anio_detalle(self, event=None):
        self._cargar_detalle_mensual()
        self._actualizar_graficas()

    # Lógica de carga

    def _tarifa_seleccionada(self):
        idx = self.cb_tarifa.current()
        if idx <= 0:
            return None
        return self.tarifas[idx - 1][0]  # 0 = "Todas"

    def _municipio_principal(self):
        sel = self.cb_municipio.current()
        if sel < 0 or sel >= len(self.municipios):
            return None
        return self.municipios[sel][0]

    def _municipio_comparacion(self):
        sel = self.cb_municipio2.current()
        if sel <= 0:
            return None
        return self.municipios[sel - 1][0]

    def cargar_datos_municipio(self):
        cve_mun = self._municipio_principal()
        if cve_mun is None:
            messagebox.showwarning("Atención", "Selecciona un municipio válido.")
            return

        id_tarifa = self._tarifa_seleccionada()

        try:
            # Mostrar SIEMPRE el total anual de todas las tarifas para la gráfica anual
            anios, consumos = obtener_consumo_anual_municipio(cve_mun)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudieron obtener datos del municipio:\n{e}")
            return

        if not anios:
            messagebox.showinfo("Sin datos", "Este municipio no tiene registros de consumo.")
            return

        self.anios = anios
        self.consumos = [self._clamp_no_negativo(c) for c in consumos]

        # Combo de año mensual: último año
        self.cb_anio_detalle["values"] = self.anios
        self.cb_anio_detalle.current(len(self.anios) - 1)

        # Mensual
        self._cargar_detalle_mensual()

        # Comparación
        self._cargar_municipio_comparacion()

        # Graficas + resumen
        self._actualizar_graficas()
        self._actualizar_estado()

    def _cargar_municipio_comparacion(self):
        cve_mun2 = self._municipio_comparacion()
        id_tarifa = self._tarifa_seleccionada()

        if cve_mun2 is None:
            self.anios2 = []
            self.consumos2 = []
            self.meses_detalle2 = []
            self.consumos_detalle2 = []
            return

        try:
            anios2, consumos2 = obtener_consumo_anual_municipio(cve_mun2)
        except Exception:
            self.anios2, self.consumos2 = [], []
            return

        self.anios2 = anios2
        self.consumos2 = [self._clamp_no_negativo(c) for c in consumos2]
        
        # Cargar también datos mensuales del municipio de comparación
        if self.anios and self.cb_anio_detalle.get():
            try:
                anio = int(self.cb_anio_detalle.get())
                if id_tarifa is None:
                    meses2, consumos_m2 = obtener_consumo_mensual_municipio(cve_mun2, anio)
                else:
                    meses2, consumos_m2 = obtener_consumo_mensual_municipio_tarifa(cve_mun2, id_tarifa, anio)
                
                self.meses_detalle2 = meses2
                self.consumos_detalle2 = [self._clamp_no_negativo(c) for c in consumos_m2]
            except Exception:
                self.meses_detalle2, self.consumos_detalle2 = [], []
        else:
            self.meses_detalle2, self.consumos_detalle2 = [], []

    def _cargar_detalle_mensual(self):
        cve_mun = self._municipio_principal()
        if cve_mun is None or not self.anios:
            self.meses_detalle, self.consumos_detalle = [], []
            return

        try:
            anio = int(self.cb_anio_detalle.get())
        except Exception:
            anio = self.anios[-1]

        id_tarifa = self._tarifa_seleccionada()

        try:
            if id_tarifa is None:
                meses, consumos = obtener_consumo_mensual_municipio(cve_mun, anio)
            else:
                meses, consumos = obtener_consumo_mensual_municipio_tarifa(cve_mun, id_tarifa, anio)
        except Exception:
            meses, consumos = [], []

        self.meses_detalle = meses
        self.consumos_detalle = [self._clamp_no_negativo(c) for c in consumos]
        
        # Recargar también el municipio de comparación con el nuevo año
        self._cargar_municipio_comparacion()

    # -------------------- GRÁFICAS --------------------

    def _actualizar_graficas(self):
        self.ax_anual.clear()
        self.ax_mensual.clear()

        # Resetear anotación hover
        self._hover_annot = None

        # Escalas
        self._escala_anual, self._unidad_anual = self._calcular_escala(
            self.consumos, self.consumos2
        )

        consumos_princ_escalados = [c / self._escala_anual for c in self.consumos]
        consumos_comp_escalados = (
            [c / self._escala_anual for c in self.consumos2] if self.consumos2 else []
        )

        # Puntos para tooltip anual
        self._annual_points = []
        for anio, y, val in zip(self.anios, consumos_princ_escalados, self.consumos):
            self._annual_points.append(
                {"x": anio, "y": y, "valor": val, "serie": "Histórico principal"}
            )

        # Línea principal
        self.ax_anual.plot(
            self.anios,
            consumos_princ_escalados,
            marker="o",
            linestyle="-",
            linewidth=2,
            color="cyan",
            label="Principal",
            markersize=6
        )
        self.ax_anual.set_xticks(self.anios)
        self.ax_anual.tick_params(axis='both', labelsize=8)

        # Máx / mín
        if self.consumos:
            idx_max = max(range(len(self.consumos)), key=lambda i: self.consumos[i])
            idx_min = min(range(len(self.consumos)), key=lambda i: self.consumos[i])

            x_max = self.anios[idx_max]
            y_max = self.consumos[idx_max] / self._escala_anual
            x_min = self.anios[idx_min]
            y_min = self.consumos[idx_min] / self._escala_anual

            self.ax_anual.scatter([x_max], [y_max], color="red", zorder=5, s=80)
            # Anotación inteligente para evitar colisiones
            offset_y_max = 15 if y_max < (max(consumos_princ_escalados) * 0.9) else -20
            self.ax_anual.annotate(
                "Máx",
                xy=(x_max, y_max),
                xytext=(0, offset_y_max),
                textcoords="offset points",
                ha="center",
                color="red",
                fontsize=8,
                fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", 
                         edgecolor="red", alpha=0.8)
            )

            self.ax_anual.scatter([x_min], [y_min], color="blue", zorder=5, s=80)
            offset_y_min = -20 if y_min > (min(consumos_princ_escalados) * 1.1) else 15
            self.ax_anual.annotate(
                "Mín",
                xy=(x_min, y_min),
                xytext=(0, offset_y_min),
                textcoords="offset points",
                ha="center",
                color="blue",
                fontsize=8,
                fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", 
                         edgecolor="blue", alpha=0.8)
            )

        # Comparado
        if self.anios2 and self.consumos2:
            self.ax_anual.plot(
                self.anios2,
                consumos_comp_escalados,
                marker="s",
                linestyle="--",
                linewidth=1.5,
                color="orange",
                label="Comparado",
                markersize=5
            )
            for anio, y, val in zip(self.anios2, consumos_comp_escalados, self.consumos2):
                self._annual_points.append(
                    {"x": anio, "y": y, "valor": val, "serie": "Histórico comparado"}
                )

        # Ajustar Y - AHORA DESDE EL VALOR MÁS ALTO
        todos = consumos_princ_escalados + consumos_comp_escalados
        if todos:
            max_y = max(todos)
            min_y = min(todos)
            # Ajustar para que empiece desde el valor más alto con un margen
            margen = (max_y - min_y) * 0.1 if max_y > min_y else max_y * 0.1
            self.ax_anual.set_ylim(bottom=max(0, min_y - margen), top=max_y + margen)
        else:
            self.ax_anual.set_ylim(bottom=0, top=1.0)

        self.ax_anual.set_xlabel("Año", fontsize=9)
        self.ax_anual.set_ylabel("Consumo anual (kWh)", fontsize=9)
        self.ax_anual.set_title("Consumo anual del municipio", fontsize=10, pad=10)
        self.ax_anual.grid(True, alpha=0.3)
        # Leyenda adaptativa: buscar mejor posición sin colisiones
        self.ax_anual.legend(loc="best", fontsize=7, framealpha=0.95, 
                            edgecolor='gray', fancybox=True)

        # Mensual
        etiquetas_meses = ["Ene", "Feb", "Mar", "Abr", "May", "Jun",
                           "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]

        self._monthly_points = []

        if self.meses_detalle and self.consumos_detalle:
            self._escala_mensual, self._unidad_mensual = self._calcular_escala(
                self.consumos_detalle
            )
            consumos_mens_escalados = [
                c / self._escala_mensual for c in self.consumos_detalle
            ]
            self.ax_mensual.plot(
                self.meses_detalle,
                consumos_mens_escalados,
                marker="o",
                linestyle="-",
                linewidth=2,
                color="lime",
                label="Principal",
                markersize=6
            )
            self.ax_mensual.set_xticks(range(1, 13))
            self.ax_mensual.set_xticklabels(etiquetas_meses, fontsize=7)
            self.ax_mensual.tick_params(axis='y', labelsize=8)

            for mes, y, val in zip(self.meses_detalle, consumos_mens_escalados, self.consumos_detalle):
                self._monthly_points.append(
                    {"x": mes, "y": y, "valor": val, "serie": "Mensual principal"}
                )

            todos_m = consumos_mens_escalados.copy()
        else:
            self._escala_mensual, self._unidad_mensual = 1.0, "kWh"
            self.ax_mensual.set_xticks(range(1, 13))
            self.ax_mensual.set_xticklabels(etiquetas_meses, fontsize=8)
            todos_m = []
        
        # Comparación mensual
        if self.meses_detalle2 and self.consumos_detalle2:
            consumos_mens2_escalados = [
                c / self._escala_mensual for c in self.consumos_detalle2
            ]
            self.ax_mensual.plot(
                self.meses_detalle2,
                consumos_mens2_escalados,
                marker="s",
                linestyle="--",
                linewidth=1.5,
                color="orange",
                label="Comparado",
                markersize=5
            )
            
            for mes, y, val in zip(self.meses_detalle2, consumos_mens2_escalados, self.consumos_detalle2):
                self._monthly_points.append(
                    {"x": mes, "y": y, "valor": val, "serie": "Mensual comparado"}
                )
            
            todos_m.extend(consumos_mens2_escalados)

        # Ajustar Y para mensual - DESDE EL VALOR MÁS ALTO
        if todos_m:
            max_m = max(todos_m)
            min_m = min(todos_m)
            margen_m = (max_m - min_m) * 0.1 if max_m > min_m else max_m * 0.1
            self.ax_mensual.set_ylim(bottom=max(0, min_m - margen_m), top=max_m + margen_m)
        else:
            self.ax_mensual.set_ylim(bottom=0, top=1.0)

        self.ax_mensual.set_xlabel("Mes", fontsize=9)
        self.ax_mensual.set_ylabel("Consumo mensual (kWh)", fontsize=9)
        self.ax_mensual.set_title("Detalle mensual", fontsize=10, pad=10)
        self.ax_mensual.grid(True, alpha=0.3)
        self.ax_mensual.legend(loc="best", fontsize=7, framealpha=0.95, 
                              edgecolor='gray', fancybox=True)

        self.canvas.draw()

    # Cursor en ambas gráficas
    def _on_hover(self, event):
        if event.inaxes not in (self.ax_anual, self.ax_mensual):
            if self._hover_annot and self._hover_annot.get_visible():
                self._hover_annot.set_visible(False)
                self.canvas.draw_idle()
            return

        if event.inaxes == self.ax_anual:
            puntos = self._annual_points
            escala = self._escala_anual
            unidad = self._unidad_anual
            ax = self.ax_anual
        else:
            puntos = self._monthly_points
            escala = self._escala_mensual
            unidad = self._unidad_mensual
            ax = self.ax_mensual

        if not puntos:
            if self._hover_annot and self._hover_annot.get_visible():
                self._hover_annot.set_visible(False)
                self.canvas.draw_idle()
            return

        x_mouse, y_mouse = event.x, event.y
        min_dist = float("inf")
        closest = None

        for p in puntos:
            try:
                x_disp, y_disp = ax.transData.transform((p["x"], p["y"]))
                dist = ((x_disp - x_mouse) ** 2 + (y_disp - y_mouse) ** 2) ** 0.5
                if dist < min_dist:
                    min_dist = dist
                    closest = p
            except Exception:
                continue

        if closest and min_dist < 15:
            valor_unidad = closest["valor"] / escala
            serie = closest.get("serie", "")
            if event.inaxes == self.ax_anual:
                text = f"{serie}\n{closest['x']}: {valor_unidad:,.0f} {unidad}"
            else:
                meses_nombres = ["", "Ene", "Feb", "Mar", "Abr", "May", "Jun",
                                "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
                mes_nombre = meses_nombres[closest['x']] if closest['x'] <= 12 else str(closest['x'])
                text = f"{serie}\n{mes_nombre}: {valor_unidad:,.0f} {unidad}"

            # Determinar posición del tooltip para evitar salirse de la gráfica
            x_pos, y_pos = closest["x"], closest["y"]
            
            # Obtener límites de la gráfica
            xlim = ax.get_xlim()
            ylim = ax.get_ylim()
            
            # Calcular offset inteligente
            # Si está cerca del borde derecho, mover tooltip a la izquierda
            if x_pos > (xlim[0] + (xlim[1] - xlim[0]) * 0.8):
                offset_x = -80
            else:
                offset_x = 15
            
            # Si está cerca del borde superior, mover tooltip hacia abajo
            if y_pos > (ylim[0] + (ylim[1] - ylim[0]) * 0.8):
                offset_y = -40
            else:
                offset_y = 15

            if self._hover_annot is None:
                self._hover_annot = ax.annotate(
                    text,
                    xy=(x_pos, y_pos),
                    xytext=(offset_x, offset_y),
                    textcoords="offset points",
                    bbox=dict(boxstyle="round,pad=0.5", fc="yellow", 
                             ec="black", alpha=0.9, lw=1.5),
                    arrowprops=dict(arrowstyle="->", color="black", lw=1.5),
                    fontsize=8,
                    fontweight="bold",
                    color="black",
                    ha="left" if offset_x > 0 else "right",
                    zorder=1000
                )
            else:
                self._hover_annot.xy = (x_pos, y_pos)
                self._hover_annot.set_text(text)
                self._hover_annot.xytext = (offset_x, offset_y)
                self._hover_annot.set_ha("left" if offset_x > 0 else "right")
                self._hover_annot.set_visible(True)

            self.canvas.draw_idle()
        else:
            if self._hover_annot and self._hover_annot.get_visible():
                self._hover_annot.set_visible(False)
                self.canvas.draw_idle()

    # -------------------- ESTADO / RESUMEN --------------------

    def _actualizar_estado(self):
        consumo_actual = self.consumos[-1]
        self.lbl_consumo_actual.config(
            text=f"Consumo actual último año: {consumo_actual:,.1f} kWh"
        )
        self.lbl_ahorro.config(text="Ahorro estimado: -")
        self.lbl_consumo_nuevo.config(text="Consumo con medidas: -")

        total_hist = sum(self.consumos)
        anio_max = self.anios[self.consumos.index(max(self.consumos))]
        anio_min = self.anios[self.consumos.index(min(self.consumos))]
        crecimiento = 0.0
        if len(self.consumos) >= 2 and self.consumos[0] > 0:
            crecimiento = (self.consumos[-1] - self.consumos[0]) / self.consumos[0] * 100

        self.txt_notas.delete("1.0", "end")
        self.txt_notas.insert("end", "RESUMEN HISTÓRICO\n")
        self.txt_notas.insert("end", f"- Años analizados: {len(self.anios)}\n")
        self.txt_notas.insert("end", f"- Consumo total histórico: {total_hist:,.1f} kWh\n")
        self.txt_notas.insert("end", f"- Año de mayor consumo: {anio_max}\n")
        self.txt_notas.insert("end", f"- Año de menor consumo: {anio_min}\n")
        self.txt_notas.insert("end", f"- Variación relativa: {crecimiento:,.1f}%\n\n")
        self.txt_notas.insert("end", "Listo para simular medidas de ahorro.\n")

    # -------------------- SIMULACIÓN --------------------

    def resetear_simulacion(self):
        """Deja todo en valores por defecto."""
        # Desmarcar medidas
        for var in self.vars_medidas.values():
            var.set(False)

        # Combos a valores iniciales
        if self.municipios:
            self.cb_municipio.current(0)
        if self.cb_municipio2["values"]:
            self.cb_municipio2.current(0)  # "(Ninguno)"
        if self.cb_tarifa["values"]:
            self.cb_tarifa.current(0)      # "Todas"

        # Recargar datos del primer municipio y refrescar
        self.cargar_datos_municipio()

    def simular(self):
        if not self.consumos:
            messagebox.showwarning("Atención", "Cargar los datos primero.")
            return

        medidas = [m for m, v in self.vars_medidas.items() if v.get()]
        
        # CAMBIO CRÍTICO: simular_escenario ahora retorna un diccionario
        resultado = simular_escenario(self.consumos, medidas)
        
        # Extraer valores del diccionario
        consumo_base = resultado["consumo_predicho_base"]
        consumo_nuevo = resultado["consumo_predicho_nuevo"]
        ahorro = resultado["porcentaje_ahorro"]
        ahorros_kwh = resultado["ahorros_kwh"]
        metricas = resultado.get("metricas", None)
        coeficientes = resultado.get("coeficientes", [0.0, 0.0, 0.0])

        consumo_base = self._clamp_no_negativo(consumo_base)
        consumo_nuevo = self._clamp_no_negativo(consumo_nuevo)

        # Redibujar histórico sin simulación
        self._actualizar_graficas()

        # Reducción para línea histórica con medidas
        reduccion = ahorro / 100.0 if consumo_base > 0 else 0.0
        hist_con_medidas = [self._clamp_no_negativo(c * (1.0 - reduccion)) for c in self.consumos]
        hist_con_medidas_escal = [c / self._escala_anual for c in hist_con_medidas]

        # Línea histórica "con medidas" (para todos los años)
        self.ax_anual.plot(
            self.anios,
            hist_con_medidas_escal,
            marker="o",
            linestyle="-",
            linewidth=1.8,
            color="magenta",
            label="Con medidas",
            markersize=5
        )

        # Añadir estos puntos a tooltips
        for anio, y, val in zip(self.anios, hist_con_medidas_escal, hist_con_medidas):
            self._annual_points.append(
                {"x": anio, "y": y, "valor": val, "serie": "Hist. con medidas"}
            )

        # Proyección multianual usando regresión lineal múltiple
        cve_mun = self._municipio_principal()
        anios_futuros = []
        base_proy = []
        nuevo_proy = []

        try:
            X_train = []
            y_train = []
            # Recolectar datos mensuales históricos por año
            for anio in self.anios:
                try:
                    meses, consumos_mes = obtener_consumo_mensual_municipio(cve_mun, anio)
                except Exception:
                    meses, consumos_mes = [], []

                # Mapear consumos por mes (si faltan meses asumimos 0)
                consumos_por_mes = {mes: val for mes, val in zip(meses, consumos_mes)}

                for mes in range(1, 13):
                    valor = consumos_por_mes.get(mes, 0.0)
                    X_train.append([float(anio), float(mes)])
                    y_train.append(float(valor))

            # Si no hay suficientes datos mensuales, caer en regresión anual como fallback
            usar_mensual = len(y_train) >= 12
            if usar_mensual:
                betas = regresion_lineal_multiple(X_train, y_train)
                # betas: [intercepto, coef_anio, coef_mes, ...]
                intercepto = betas[0] if len(betas) > 0 else 0.0
                coef_anio = betas[1] if len(betas) > 1 else 0.0
                coef_mes = betas[2] if len(betas) > 2 else 0.0

                # Proyectar meses para 2025..2030 y sumar por año
                for anio in range(max(self.anios[-1] + 1, 2025), ANIO_PROYECCION_HASTA + 1):
                    suma_anual = 0.0
                    suma_anual_nuevo = 0.0
                    for mes in range(1, 13):
                        y_pred = intercepto + coef_anio * float(anio) + coef_mes * float(mes)
                        y_pred = self._clamp_no_negativo(y_pred)
                        suma_anual += y_pred
                        suma_anual_nuevo += y_pred * (1.0 - reduccion)

                    anios_futuros.append(anio)
                    base_proy.append(suma_anual)
                    nuevo_proy.append(suma_anual_nuevo)
            else:
                # Fallback: regresión sobre series anuales (si no hay datos mensuales suficientes)
                X_train_ann = [[float(a)] for a in self.anios]
                y_train_ann = self.consumos
                betas = regresion_lineal_multiple(X_train_ann, y_train_ann)
                intercepto = betas[0] if len(betas) > 0 else 0.0
                coef_anio = betas[1] if len(betas) > 1 else 0.0

                for anio in range(max(self.anios[-1] + 1, 2025), ANIO_PROYECCION_HASTA + 1):
                    y_base = self._clamp_no_negativo(intercepto + coef_anio * float(anio))
                    y_nuevo = self._clamp_no_negativo(y_base * (1.0 - reduccion))
                    anios_futuros.append(anio)
                    base_proy.append(y_base)
                    nuevo_proy.append(y_nuevo)
        except Exception:
            # En caso de error, no proyectar
            anios_futuros = []
            base_proy = []
            nuevo_proy = []

        base_proy_escalada = [v / self._escala_anual for v in base_proy]
        nuevo_proy_escalada = [v / self._escala_anual for v in nuevo_proy]

        anios_rango = f"{anios_futuros[0]}-{anios_futuros[-1]}" if anios_futuros else "sin datos"
        self.ax_anual.plot(
            anios_futuros,
            base_proy_escalada,
            linestyle="--",
            marker="^",
            color="yellow",
            label=f"Proy. sin medidas",
            markersize=5
        )
        self.ax_anual.plot(
            anios_futuros,
            nuevo_proy_escalada,
            linestyle="--",
            marker="v",
            color="green",
            label=f"Proy. con medidas",
            markersize=5
        )

        # Añadir puntos de proyección a tooltips
        for anio, y, val in zip(anios_futuros, base_proy_escalada, base_proy):
            self._annual_points.append(
                {"x": anio, "y": y, "valor": val, "serie": "Proy. sin medidas"}
            )
        for anio, y, val in zip(anios_futuros, nuevo_proy_escalada, nuevo_proy):
            self._annual_points.append(
                {"x": anio, "y": y, "valor": val, "serie": "Proy. con medidas"}
            )

        # Ajustar Y para incluir proyecciones - DESDE EL VALOR MÁS ALTO
        todos = [c / self._escala_anual for c in self.consumos] + \
                hist_con_medidas_escal + base_proy_escalada + nuevo_proy_escalada
        if todos:
            max_y = max(todos)
            min_y = min(todos)
            margen = (max_y - min_y) * 0.1 if max_y > min_y else max_y * 0.1
            self.ax_anual.set_ylim(bottom=max(0, min_y - margen), top=max_y + margen)
        else:
            self.ax_anual.set_ylim(bottom=0, top=1.0)

        self.ax_anual.legend(loc="best", fontsize=8, framealpha=0.95, 
                            edgecolor='gray', fancybox=True, ncol=2)
        
        # Aplicar medidas también a la gráfica mensual
        if self.meses_detalle and self.consumos_detalle:
            consumos_mens_con_medidas = [self._clamp_no_negativo(c * (1.0 - reduccion)) 
                                          for c in self.consumos_detalle]
            consumos_mens_con_medidas_escal = [c / self._escala_mensual 
                                                for c in consumos_mens_con_medidas]
            
            self.ax_mensual.plot(
                self.meses_detalle,
                consumos_mens_con_medidas_escal,
                marker="o",
                linestyle="-",
                linewidth=1.8,
                color="magenta",
                label="Con medidas",
                markersize=5
            )
            
            # Añadir puntos a tooltips
            for mes, y, val in zip(self.meses_detalle, consumos_mens_con_medidas_escal, 
                                    consumos_mens_con_medidas):
                self._monthly_points.append(
                    {"x": mes, "y": y, "valor": val, "serie": "Mensual con medidas"}
                )
            
            # Ajustar Y para incluir la nueva serie
            todos_m = [c / self._escala_mensual for c in self.consumos_detalle] + \
                      consumos_mens_con_medidas_escal
            
            # Si hay comparación, incluirla
            if self.meses_detalle2 and self.consumos_detalle2:
                todos_m.extend([c / self._escala_mensual for c in self.consumos_detalle2])
            
            if todos_m:
                max_m = max(todos_m)
                min_m = min(todos_m)
                margen_m = (max_m - min_m) * 0.1 if max_m > min_m else max_m * 0.1
                self.ax_mensual.set_ylim(bottom=max(0, min_m - margen_m), top=max_m + margen_m)
            
            self.ax_mensual.legend(loc="best", fontsize=7, framealpha=0.95, 
                                  edgecolor='gray', fancybox=True)
        
        # IMPORTANTE: Al dibujar nuevamente, resetear la anotación hover
        self._hover_annot = None
        self.canvas.draw()

        # Etiquetas de estado
        self.lbl_consumo_actual.config(
            text=f"Sin medidas (próx. año): {consumo_base:,.1f} kWh"
        )
        self.lbl_consumo_nuevo.config(
            text=f"Con medidas (próx. año): {consumo_nuevo:,.1f} kWh"
        )
        self.lbl_ahorro.config(text=f"Ahorro estimado: {ahorro:,.1f}%")

        # Estimación económica
        ahorro_kwh_anual = ahorros_kwh  # Usar directamente del resultado
        ahorro_pesos_anual = ahorro_kwh_anual * COSTO_KWH

        ahorro_kwh_total = sum(base_proy) - sum(nuevo_proy) if base_proy and nuevo_proy else 0.0
        ahorro_pesos_total = ahorro_kwh_total * COSTO_KWH

        paneles_eq = None
        cobertura_pct = None
        if "Paneles solares urbanos" in medidas and consumo_base > 0 and PANEL_KWH_ANUAL > 0:
            paneles_eq = ahorro_kwh_anual / PANEL_KWH_ANUAL
            cobertura_pct = (paneles_eq * PANEL_KWH_ANUAL) / consumo_base * 100.0

        # Calcular ahorro por medida individual
        ahorros_individuales = calcular_ahorro_por_medida(consumo_base, medidas)

        # Notas
        self.txt_notas.delete("1.0", "end")
        self.txt_notas.insert("end", "SIMULACIÓN DE MEDIDAS\n")
        if medidas:
            self.txt_notas.insert("end", "Medidas aplicadas:\n")
            for m in medidas:
                self.txt_notas.insert("end", f"  - {m}\n")
        else:
            self.txt_notas.insert("end", "No se seleccionaron medidas.\n")

        # Mostrar ahorro por medida individual
        if ahorros_individuales:
            self.txt_notas.insert("end", "\nAHORRO POR MEDIDA\n")
            for medida, ahorro_kwh in ahorros_individuales.items():
                ahorro_pesos = ahorro_kwh * COSTO_KWH
                ahorro_mensual = ahorro_kwh / 12.0  # Promedio mensual
                self.txt_notas.insert("end", f"- {medida}:\n")
                self.txt_notas.insert("end", f"  Anual: {ahorro_kwh:,.1f} kWh (${ahorro_pesos:,.2f})\n")
                self.txt_notas.insert("end", f"  Mensual: {ahorro_mensual:,.1f} kWh (${(ahorro_pesos/12):,.2f})\n")

        # Mostrar coeficientes de regresión (NUEVO)
        self.txt_notas.insert("end", "\nCOEFICIENTES DE REGRESIÓN\n")
        self.txt_notas.insert("end", f"- β₀ (intercepto): {coeficientes[0]:,.2f}\n")
        if len(coeficientes) > 1:
            self.txt_notas.insert("end", f"- β₁ (tendencia temporal): {coeficientes[1]:,.4f}\n")
        if len(coeficientes) > 2:
            self.txt_notas.insert("end", f"- β₂ (cuadrático): {coeficientes[2]:,.6f}\n")

        # Mostrar métricas de bondad de ajuste (NUEVO)
        if metricas:
            self.txt_notas.insert("end", "\nMÉTRICAS DE BONDAD DE AJUSTE\n")
            self.txt_notas.insert("end", f"- R² (coef. determinación): {metricas['R2']:.4f}\n")
            self.txt_notas.insert("end", f"- RMSE (error cuadrático): {metricas['RMSE']:,.2f} kWh\n")
            self.txt_notas.insert("end", f"- MAE (error absoluto): {metricas['MAE']:,.2f} kWh\n")
            self.txt_notas.insert("end", f"- MAPE (error porcentual): {metricas['MAPE']:.2f}%\n")

        self.txt_notas.insert("end", "\nRESULTADOS ENERGÉTICOS\n")
        self.txt_notas.insert("end", f"- Consumo base (próx. año): {consumo_base:,.1f} kWh\n")
        self.txt_notas.insert("end", f"- Consumo con medidas: {consumo_nuevo:,.1f} kWh\n")
        self.txt_notas.insert("end", f"- Ahorro anual: {ahorro_kwh_anual:,.1f} kWh ({ahorro:,.1f}%)\n")
        self.txt_notas.insert("end", f"- Ahorro mensual promedio: {ahorro_kwh_anual/12:,.1f} kWh\n")
        años_proy = len(anios_futuros) if anios_futuros else 0
        self.txt_notas.insert("end", f"- Ahorro acumulado {años_proy} años (hasta {ANIO_PROYECCION_HASTA}): {ahorro_kwh_total:,.1f} kWh\n")

        self.txt_notas.insert("end", "\nRESULTADOS ECONÓMICOS (aprox.)\n")
        self.txt_notas.insert("end", f"- Costo estimado: {COSTO_KWH:.2f} $/kWh\n")
        self.txt_notas.insert("end", f"- Ahorro anual: ${ahorro_pesos_anual:,.2f} pesos\n")
        self.txt_notas.insert("end", f"- Ahorro en {años_proy} años (hasta {ANIO_PROYECCION_HASTA}): ${ahorro_pesos_total:,.2f} pesos\n")

        if paneles_eq is not None:
            self.txt_notas.insert("end", "\nEQUIVALENTE EN PANELES SOLARES\n")
            self.txt_notas.insert(
                "end",
                f"- Paneles necesarios (equivalente anual): {paneles_eq:,.1f}\n"
            )
            self.txt_notas.insert(
                "end",
                f"- Cobertura estimada del consumo base: {cobertura_pct:,.1f}%\n"
            )


if __name__ == "__main__":
    app = SimuladorConsumoMunicipio()
    app.mainloop()