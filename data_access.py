# data_access.py
# Funciones para acceder a la BD energia

import mysql.connector
from mysql.connector import Error
from db_config import DB_CONFIG


def get_connection():
    """Devuelve una conexión nueva a MySQL usando DB_CONFIG."""
    return mysql.connector.connect(**DB_CONFIG)


# ============================================================
# LISTAR MUNICIPIOS
# ============================================================

def listar_municipios():
    """
    Regresa lista de (cve_mun, municipio).
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT cve_mun, municipio "
        "FROM municipios "
        "ORDER BY municipio"
    )
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    return datos


# ============================================================
# LISTAR TARIFAS
# ============================================================

def listar_tarifas():
    """
    Regresa lista de (id_tarifa, tarifa) con descripciones completas.
    """
    # Mapeo de tarifas a sus descripciones completas
    TARIFAS_DESC = {
        "01": "01 – Hogar básico",
        "1A": "1A – Hogar zona cálida tipo A",
        "1B": "1B – Hogar zona cálida tipo B",
        "1C": "1C – Hogar zona cálida tipo C",
        "1D": "1D – Hogar zona cálida tipo D",
        "1E": "1E – Hogar zona muy cálida tipo E",
        "1F": "1F – Hogar zona extremadamente cálida tipo F",
        "9CU": "9CU – Uso general en baja tensión (antigua tarifa comercial pequeña)",
        "9N": "9N – Servicio general en baja tensión (negocios/servicios)",
        "DAC": "DAC – Doméstico de Alto Consumo",
        "DB1": "DB1 – Doméstico en Baja Tensión (bajo consumo)",
        "DB2": "DB2 – Doméstico en Baja Tensión (mayor consumo)",
        "PDBT": "PDBT – Pequeña Demanda en Baja Tensión",
        "GDBT": "GDBT – Gran Demanda en Baja Tensión",
        "RABT": "RABT – Riego Agrícola en Baja Tensión",
        "RAMT": "RAMT – Riego Agrícola en Media Tensión",
        "APBT": "APBT – Alumbrado Público en Baja Tensión",
        "APMT": "APMT – Alumbrado Público en Media Tensión",
        "GDMTH": "GDMTH – Gran Demanda en Media Tensión Horaria",
        "GDMTO": "GDMTO – Gran Demanda en Media Tensión Ordinaria",
        "DIST": "DIST – Demanda Industrial en Subtransmisión",
        "DIT": "DIT – Demanda Industrial en Transmisión",
    }
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id_tarifa, tarifa "
        "FROM tarifas "
        "ORDER BY tarifa"
    )
    datos = cursor.fetchall()
    cursor.close()
    conn.close()
    
    # Convertir a descripciones completas
    datos_desc = []
    for id_tarifa, tarifa in datos:
        tarifa_desc = TARIFAS_DESC.get(tarifa, tarifa)
        datos_desc.append((id_tarifa, tarifa_desc))
    
    return datos_desc


# ============================================================
# CONSUMO ANUAL
# ============================================================

def obtener_consumo_anual_municipio(cve_mun):
    """
    Devuelve listas (anios, consumos_totales) para TODO el municipio
    (todas las tarifas), sumando 'cantidad' por año.
    IMPORTANTE: Multiplica por 1000 los datos de 2022 y 2024 (conversión MWh a kWh)
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT anio, SUM(cantidad) "
        "FROM consumos "
        "WHERE cve_mun = %s "
        "GROUP BY anio "
        "ORDER BY anio",
        (cve_mun,)
    )
    filas = cursor.fetchall()
    cursor.close()
    conn.close()

    anios, consumos = [], []
    for anio, total in filas:
        anios.append(anio)
        # Multiplicar por 1000 para años 2022 y 2024 (MWh a kWh)
        if anio in [2022, 2024]:
            consumos.append(float(total) * 1000.0)
        else:
            consumos.append(float(total))
    return anios, consumos


def obtener_consumo_anual_municipio_tarifa(cve_mun, id_tarifa):
    """
    Devuelve listas (anios, consumos_totales) para un municipio y una tarifa específica.
    IMPORTANTE: Multiplica por 1000 los datos de 2022 y 2024 (conversión MWh a kWh)
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT anio, SUM(cantidad) "
        "FROM consumos "
        "WHERE cve_mun = %s AND id_tarifa = %s "
        "GROUP BY anio "
        "ORDER BY anio",
        (cve_mun, id_tarifa)
    )
    filas = cursor.fetchall()
    cursor.close()
    conn.close()

    anios, consumos = [], []
    for anio, total in filas:
        anios.append(anio)
        # Multiplicar por 1000 para años 2022 y 2024 (MWh a kWh)
        if anio in [2022, 2024]:
            consumos.append(float(total) * 1000.0)
        else:
            consumos.append(float(total))
    return anios, consumos


# ============================================================
# CONSUMO MENSUAL
# ============================================================

def obtener_consumo_mensual_municipio(cve_mun, anio):
    """
    Devuelve listas (meses, consumos_mensuales) para un municipio y año,
    sumando todas las tarifas.
    IMPORTANTE: Multiplica por 1000 los datos de 2022 y 2024 (conversión MWh a kWh)
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT mes, SUM(cantidad) "
        "FROM consumos "
        "WHERE cve_mun = %s AND anio = %s "
        "GROUP BY mes "
        "ORDER BY mes",
        (cve_mun, anio)
    )
    filas = cursor.fetchall()
    cursor.close()
    conn.close()

    meses, consumos = [], []
    for mes, total in filas:
        meses.append(mes)
        # Multiplicar por 1000 para años 2022 y 2024 (MWh a kWh)
        if anio in [2022, 2024]:
            consumos.append(float(total) * 1000.0)
        else:
            consumos.append(float(total))
    return meses, consumos


def obtener_consumo_mensual_municipio_tarifa(cve_mun, id_tarifa, anio):
    """
    Devuelve listas (meses, consumos_mensuales) para un municipio, tarifa y año.
    IMPORTANTE: Multiplica por 1000 los datos de 2022 y 2024 (conversión MWh a kWh)
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT mes, SUM(cantidad) "
        "FROM consumos "
        "WHERE cve_mun = %s AND id_tarifa = %s AND anio = %s "
        "GROUP BY mes "
        "ORDER BY mes",
        (cve_mun, id_tarifa, anio)
    )
    filas = cursor.fetchall()
    cursor.close()
    conn.close()

    meses, consumos = [], []
    for mes, total in filas:
        meses.append(mes)
        # Multiplicar por 1000 para años 2022 y 2024 (MWh a kWh)
        if anio in [2022, 2024]:
            consumos.append(float(total) * 1000.0)
        else:
            consumos.append(float(total))
    return meses, consumos