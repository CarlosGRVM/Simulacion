import tkinter as tk
from tkinter import messagebox
import subprocess
import os

RUTA_SIMULADOR = "gui_simulador.py"


def abrir_simulador():
    if not os.path.exists(RUTA_SIMULADOR):
        messagebox.showerror("Error", f"No se encontró el archivo: {RUTA_SIMULADOR}")
        return
    try:
        subprocess.Popen(["python", RUTA_SIMULADOR])
    except Exception as e:
        messagebox.showerror("Error", str(e))


class VistaLanzador:
    def __init__(self, root):
        root.title("Simulador de Consumo Eléctrico")
        root.geometry("900x600")
        root.configure(bg="#2b0d23")  # Fondo oscuro tipo morado

        # --- Encabezado ---
        header = tk.Frame(root, bg="#ff3b3b", height=80)
        header.pack(fill="x")

        lbl_title = tk.Label(
            header,
            text="⚡  SIMULADOR DE CONSUMO ELÉCTRICO",
            bg="#ff3b3b",
            fg="white",
            font=("Arial", 26, "bold")
        )
        lbl_title.pack(pady=15)

        # --- Subtítulo ---
        lbl_sub = tk.Label(
            root,
            text="Sistema de Análisis y Optimización Energética Municipal",
            bg="#2b0d23",
            fg="#d7a8ff",
            font=("Georgia", 16, "italic")
        )
        lbl_sub.pack(pady=20)

        # --- Línea separadora ---
        sep = tk.Frame(root, bg="#a37bbf", height=2)
        sep.pack(fill="x", padx=60, pady=10)

        # --- Texto descriptivo ---
        lbl_desc = tk.Label(
            root,
            text=(
                "Este simulador te permite analizar el consumo eléctrico"
                "de municipios y evaluar el impacto de diferentes"
                "medidas de ahorro energético."
            ),
            bg="#2b0d23",
            fg="white",
            font=("Arial", 14)
        )
        lbl_desc.pack(pady=20)

        # --- Funcionalidades ---
        lbl_func = tk.Label(
            root,
            text="Funcionalidades principales:",
            bg="#2b0d23",
            fg="#d7a8ff",
            font=("Arial", 16, "bold")
        )
        lbl_func.pack(pady=10)

        # Lista de funcionalidades
        funciones = [
            "📊 Análisis histórico de consumo",
            "🏙️ Comparación entre municipios",
            "📈 Proyecciones hasta 2030",
            "💡 Simulación de medidas de ahorro",
            "💰 Estimación de costos y ahorros",
            "🔆 Equivalente en paneles solares"
        ]

        frame_funcs = tk.Frame(root, bg="#2b0d23")
        frame_funcs.pack(pady=10)

        for i, f in enumerate(funciones):
            lbl = tk.Label(
                frame_funcs,
                text=f,
                bg="#2b0d23",
                fg="white",
                font=("Arial", 13)
            )
            lbl.grid(row=i // 2, column=i % 2, padx=40, pady=5, sticky="w")

        # --- Botón Empezar ---
        btn = tk.Button(
            root,
            text="EMPEZAR",
            command=abrir_simulador,
            bg="#ff3b3b",
            fg="white",
            font=("Arial", 18, "bold"),
            relief="flat",
            padx=20,
            pady=10,
            activebackground="#ff5959",
        )
        btn.pack(pady=40)

        # --- Versión ---
        lbl_ver = tk.Label(
            root,
            text="v1.0",
            bg="#2b0d23",
            fg="#b789d6",
            font=("Arial", 10)
        )
        lbl_ver.pack(side="right", padx=10, pady=10)


if __name__ == "__main__":
    root = tk.Tk()
    app = VistaLanzador(root)
    root.mainloop()
