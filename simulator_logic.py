# simulator_logic.py
# Lógica de regresión lineal simple y múltiple para simulación de medidas de ahorro
# VERSIÓN CORREGIDA - Cumple con especificaciones teóricas

import math

def regresion_lineal_simple(xs, ys):
    """
    Calcula beta0 (intersección) y beta1 (pendiente)
    para el modelo Y = beta0 + beta1 * X
    usando fórmulas de mínimos cuadrados.
    xs, ys: listas de números (en kWh para energía).
    """
    n = len(xs)
    if n < 2:
        return 0.0, ys[0] if ys else 0.0

    sum_x = sum(xs)
    sum_y = sum(ys)
    sum_x2 = sum(x * x for x in xs)
    sum_xy = sum(x * y for x, y in zip(xs, ys))

    denom = n * sum_x2 - sum_x ** 2
    if denom == 0:
        return 0.0, sum_y / n

    beta1 = (n * sum_xy - sum_x * sum_y) / denom
    beta0 = (sum_y - beta1 * sum_x) / n
    return beta0, beta1


def regresion_lineal_multiple(X, y):
    """
    Calcula coeficientes para regresión lineal múltiple.
    VERSIÓN MEJORADA: Incluye término cuadrático (t²) según Ecuación 1
    
    X: lista de listas, cada fila es un vector de características [t, t², x3, ..., xn]
       donde t es tiempo (años) y t² es el término cuadrático
    y: lista de valores objetivo en kWh
    
    Retorna: lista de coeficientes [beta0, beta1_t, beta2_t2, beta3, ..., betan]
    Usa el método de mínimos cuadrados OLS: (X^T * X)^-1 * X^T * y
    """
    if not X or not y or len(X) != len(y):
        return [0.0]
    
    n = len(X)
    m = len(X[0]) if X else 0
    
    if n < m:
        # Si hay más características que muestras, ajustar
        return [sum(y) / len(y)] + [0.0] * m
    
    # Agregar columna de 1s para el término independiente (beta0)
    X_expanded = [[1.0] + row for row in X]
    
    # Calcular X^T * X
    XtX = [[0.0] * (m + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        for j in range(m + 1):
            for row in X_expanded:
                XtX[i][j] += row[i] * row[j]
    
    # Calcular X^T * y
    Xty = [0.0] * (m + 1)
    for i in range(m + 1):
        for j, row in enumerate(X_expanded):
            Xty[i] += row[i] * y[j]
    
    # Resolver sistema usando eliminación gaussiana
    betas = _resolver_sistema_gaussiano(XtX, Xty)
    return betas if betas else [0.0] * (m + 1)


def _resolver_sistema_gaussiano(A, b):
    """
    Resuelve el sistema Ax = b usando eliminación gaussiana con pivoteo.
    Implementación de (X^T * X)^-1 * X^T * y
    """
    n = len(A)
    
    # Copiar matrices
    A = [row[:] for row in A]
    b = b[:]
    
    # Eliminación gaussiana con pivoteo parcial
    for i in range(n):
        # Encontrar pivot
        max_idx = i
        for k in range(i + 1, n):
            if abs(A[k][i]) > abs(A[max_idx][i]):
                max_idx = k
        
        # Intercambiar filas
        A[i], A[max_idx] = A[max_idx], A[i]
        b[i], b[max_idx] = b[max_idx], b[i]
        
        # Si el pivot es muy pequeño, saltar
        if abs(A[i][i]) < 1e-10:
            continue
        
        # Eliminación hacia adelante
        for k in range(i + 1, n):
            factor = A[k][i] / A[i][i]
            for j in range(i, n):
                A[k][j] -= factor * A[i][j]
            b[k] -= factor * b[i]
    
    # Sustitución hacia atrás
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        if abs(A[i][i]) < 1e-10:
            x[i] = 0.0
            continue
        x[i] = b[i]
        for j in range(i + 1, n):
            x[i] -= A[i][j] * x[j]
        x[i] /= A[i][i]
    
    return x


def calcular_metricas_bondad_ajuste(y_actual, y_predicho):
    """
    Calcula métricas de bondad de ajuste del modelo.
    
    Args:
        y_actual: valores observados en kWh
        y_predicho: valores predichos por el modelo en kWh
    
    Returns:
        dict con métricas: R2, RMSE, MAE, MAPE
    """
    n = len(y_actual)
    if n < 2:
        return {"R2": 0.0, "RMSE": 0.0, "MAE": 0.0, "MAPE": 0.0}
    
    # Media de valores observados
    y_media = sum(y_actual) / n
    
    # Suma de residuos al cuadrado
    ss_res = sum((y - y_pred) ** 2 for y, y_pred in zip(y_actual, y_predicho))
    
    # Suma total de cuadrados
    ss_tot = sum((y - y_media) ** 2 for y in y_actual)
    
    # R² (coeficiente de determinación)
    R2 = 1.0 - (ss_res / ss_tot) if ss_tot != 0 else 0.0
    
    # RMSE (Root Mean Square Error) en kWh
    RMSE = math.sqrt(ss_res / n)
    
    # MAE (Mean Absolute Error) en kWh
    MAE = sum(abs(y - y_pred) for y, y_pred in zip(y_actual, y_predicho)) / n
    
    # MAPE (Mean Absolute Percentage Error) en %
    MAPE = (sum(abs((y - y_pred) / y) for y, y_pred in zip(y_actual, y_predicho) if y != 0) / n) * 100
    
    return {
        "R2": R2,
        "RMSE": RMSE,
        "MAE": MAE,
        "MAPE": MAPE
    }


# Porcentajes de reducción aproximada por medida
# VALIDACIÓN CIENTÍFICA: porcentajes conservadores basados en literatura
# Fuentes: López 2017, Siverio 2021, Sanginés 2015, Mercado 2016, Lezama 2024
# NOMBRES DEBEN COINCIDIR EXACTAMENTE CON LOS DEL GUI
EFECTOS_MEDIDAS = {
    "Cambiar luminarias a LED": 0.20,           # López 2017: 20-65%, conservador 20%
    "Sensores de movimiento": 0.10,             # Siverio 2021: 30-80%, conservador 10%
    "Atenuación nocturna": 0.15,                # Sanginés 2015: validado 15%
    "Paneles solares urbanos": 0.25,            # Siverio 2021: 17-25%, tomamos 25%
    "Mantenimiento preventivo": 0.05,           # Mercado 2016: 5%
    "Modernización de cableado": 0.05,          # Red Ciudades Clima 2018: 5%
    "Monitoreo inteligente": 0.05,              # Lezama 2024: 5%
}


def calcular_reduccion_medidas(medidas_activas):
    """
    Calcula porcentaje total de reducción usando modelo MULTIPLICATIVO.
    
    Implementación correcta de Ecuación 3:
    Cajustado = Cbase × ∏(1 - rⱼ) para j=1 a m
    
    Retorna porcentaje de reducción total (0..1)
    
    Args:
        medidas_activas: lista de nombres de medidas activas
    
    Returns:
        float: porcentaje de reducción (0 a 1)
    """
    if not medidas_activas:
        return 0.0
    
    # Modelo MULTIPLICATIVO: (1 - r1) × (1 - r2) × ... × (1 - rm)
    factor_combinado = 1.0
    for nombre in medidas_activas:
        porcentaje = EFECTOS_MEDIDAS.get(nombre, 0.0)
        factor_combinado *= (1.0 - porcentaje)
    
    # Retorna la reducción total (1 - factor_combinado)
    reduccion_total = 1.0 - factor_combinado
    
    # Limitar a máximo razonable (85% es más realista que 60%)
    reduccion_total = min(reduccion_total, 0.85)
    
    return reduccion_total


def calcular_ahorro_por_medida(consumo_base, medidas_activas):
    """
    Calcula el ahorro en kWh de cada medida individualmente.
    
    Nota: Este cálculo muestra el aporte individual, pero en la práctica
    se aplican multiplicativamente (ver calcular_reduccion_medidas).
    
    Args:
        consumo_base: consumo base anual en kWh
        medidas_activas: lista de nombres de medidas activas
    
    Returns:
        dict con {nombre_medida: ahorro_kwh}
    """
    ahorros = {}
    for nombre in medidas_activas:
        porcentaje = EFECTOS_MEDIDAS.get(nombre, 0.0)
        ahorro_kwh = consumo_base * porcentaje
        ahorros[nombre] = ahorro_kwh
    
    return ahorros


def simular_escenario(consumos_anuales, medidas_activas, incluir_metricas=True):
    """
    Usa regresión lineal múltiple para predecir consumo futuro.
    
    VERSIÓN MEJORADA (Cumple Ecuación 1):
    Ŷₜ = β₀ + β₁t + β₂t² + Xᵢ + ε
    
    Incluye:
      - Término independiente (β₀)
      - Tendencia lineal en tiempo (β₁t)
      - Tendencia cuadrática en tiempo (β₂t²)
      - Impacto multiplicativo de medidas
      - Cálculo de métricas de bondad de ajuste
    
    Args:
        consumos_anuales: lista de consumos históricos en kWh (ej: [2022_kwh, 2023_kwh, 2024_kwh])
        medidas_activas: lista de nombres de medidas a implementar
        incluir_metricas: si calcular R², RMSE, etc.
    
    Retorna:
        dict con:
          - consumo_predicho_base: consumo proyectado sin medidas (kWh)
          - consumo_predicho_nuevo: consumo proyectado con medidas (kWh)
          - porcentaje_ahorro: reducción porcentual (0-100%)
          - ahorros_kwh: cantidad ahorrada en kWh
          - metricas: R2, RMSE, MAE, MAPE (si incluir_metricas=True)
          - coeficientes: [β₀, β₁, β₂] (beta0, beta_t, beta_t2)
    """
    if not consumos_anuales or len(consumos_anuales) < 2:
        return {
            "consumo_predicho_base": 0.0,
            "consumo_predicho_nuevo": 0.0,
            "porcentaje_ahorro": 0.0,
            "ahorros_kwh": 0.0,
            "metricas": None,
            "coeficientes": [0.0, 0.0, 0.0]
        }

    n = len(consumos_anuales)
    
    # Crear matriz de características incluyendo término cuadrático
    # X: [[t, t²], [t, t²], ...] donde t es índice de año (0, 1, 2, ...)
    X = [[float(i), float(i) ** 2] for i in range(n)]
    y = [float(c) for c in consumos_anuales]
    
    # Calcular coeficientes de regresión múltiple
    # betas = [beta0, beta1, beta2]
    betas = regresion_lineal_multiple(X, y)
    
    beta0 = betas[0] if len(betas) > 0 else 0.0
    beta1 = betas[1] if len(betas) > 1 else 0.0
    beta2 = betas[2] if len(betas) > 2 else 0.0
    
    # Predicción para el siguiente año (índice = n)
    x_next = float(n)
    consumo_base = beta0 + beta1 * x_next + beta2 * (x_next ** 2)
    
    # Evitar consumos negativos
    if consumo_base < 0:
        consumo_base = 0.0
    
    # Aplicar reducción de medidas (MODELO MULTIPLICATIVO - CORREGIDO)
    reduccion_pct = calcular_reduccion_medidas(medidas_activas)
    consumo_nuevo = consumo_base * (1.0 - reduccion_pct)
    
    ahorros_kwh = consumo_base - consumo_nuevo
    ahorro_pct = reduccion_pct * 100.0
    
    # Calcular predicciones en base histórica para métricas
    y_predicho = [beta0 + beta1 * float(i) + beta2 * (float(i) ** 2) for i in range(n)]
    
    metricas = None
    if incluir_metricas:
        metricas = calcular_metricas_bondad_ajuste(y, y_predicho)
    
    return {
        "consumo_predicho_base": round(consumo_base, 2),
        "consumo_predicho_nuevo": round(consumo_nuevo, 2),
        "porcentaje_ahorro": round(ahorro_pct, 2),
        "ahorros_kwh": round(ahorros_kwh, 2),
        "metricas": metricas,
        "coeficientes": [round(beta0, 2), round(beta1, 4), round(beta2, 6)]
    }


# Ejemplo de uso:
if __name__ == "__main__":
    # Datos históricos 2022-2024 en kWh
    consumos_2022_2024 = [
        150000.0,  # 2022 en kWh
        155000.0,  # 2023 en kWh
        160000.0,  # 2024 en kWh
    ]
    
    medidas = [
        "Cambiar luminarias a LED",
        "Sensores de movimiento",
        "Paneles solares urbanos"
    ]
    
    resultado = simular_escenario(consumos_2022_2024, medidas)
    
    print("=== SIMULACIÓN DE AHORRO ENERGÉTICO ===")
    print(f"Consumo predicho (sin medidas): {resultado['consumo_predicho_base']} kWh")
    print(f"Consumo predicho (con medidas): {resultado['consumo_predicho_nuevo']} kWh")
    print(f"Porcentaje de ahorro: {resultado['porcentaje_ahorro']}%")
    print(f"Ahorros absolutos: {resultado['ahorros_kwh']} kWh")
    print(f"\nCoeficientes [β₀, β₁, β₂]: {resultado['coeficientes']}")
    
    if resultado['metricas']:
        print(f"\nMétricas de bondad de ajuste:")
        print(f"  R²: {resultado['metricas']['R2']:.4f}")
        print(f"  RMSE: {resultado['metricas']['RMSE']:.2f} kWh")
        print(f"  MAE: {resultado['metricas']['MAE']:.2f} kWh")
        print(f"  MAPE: {resultado['metricas']['MAPE']:.2f}%")