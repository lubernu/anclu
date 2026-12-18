"""Lógica de los indicadores de facturación del archivo de prepago Anclu."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import pandas as pd

HOJA_DATOS = "archivo_Prepago_Anclu"
COLUMNA_LLAMADA = "PRIM_LLAMADA_ACTIVACION"
COLUMNA_FACTURADO = "Facturados"
ALIAS_FACTURADO = ("Facturados", "Facturado")


class ErrorFormatoDatos(ValueError):
    """El archivo no tiene la hoja o las columnas necesarias."""


@dataclass(frozen=True)
class DefinicionKpi:
    clave: str
    titulo: str
    descripcion: str
    explicacion: str


KPIS: tuple[DefinicionKpi, ...] = (
    DefinicionKpi(
        clave="sin_primera_llamada",
        titulo="Sin primer llamada",
        descripcion="PRIM_LLAMADA_ACTIVACION vacía",
        explicacion=(
            "Cuenta las filas con la columna PRIM_LLAMADA_ACTIVACION vacía, "
            "estén o no facturadas."
        ),
    ),
    DefinicionKpi(
        clave="primer_llamada_sin_facturar",
        titulo="Primer llamada sin facturar",
        descripcion="Con llamada y sin Facturados",
        explicacion=(
            "Cuenta las filas con valor en PRIM_LLAMADA_ACTIVACION y "
            "la columna Facturados vacía."
        ),
    ),
    DefinicionKpi(
        clave="facturado_sin_primera_llamada",
        titulo="Facturados sin primer llamada",
        descripcion="Con Facturados y sin llamada",
        explicacion=(
            "Cuenta las filas con valor en la columna Facturados y "
            "PRIM_LLAMADA_ACTIVACION vacía."
        ),
    ),
)


@dataclass(frozen=True)
class DatosPreparados:
    df: pd.DataFrame
    columna_llamada: str
    columna_facturado: str
    mascaras: dict[str, pd.Series]


def es_vacio(serie: pd.Series) -> pd.Series:
    """Marca celdas nulas o formadas solo por espacios en blanco."""
    texto = serie.astype("string").str.strip()
    return serie.isna() | texto.eq("").fillna(False)


def _resolver_columna(df: pd.DataFrame, candidatas: tuple[str, ...]) -> str:
    columnas_normalizadas = {
        str(columna).strip().casefold(): columna for columna in df.columns
    }
    for candidata in candidatas:
        if candidata.casefold() in columnas_normalizadas:
            return columnas_normalizadas[candidata.casefold()]

    encontradas = ", ".join(str(columna) for columna in df.columns)
    esperadas = " / ".join(candidatas)
    raise ErrorFormatoDatos(
        f"Falta la columna {esperadas}. "
        f"Columnas encontradas en la hoja: {encontradas or '(ninguna)'}."
    )


def _mascara_filas_vacias(df: pd.DataFrame) -> pd.Series:
    mascara = pd.Series(True, index=df.index, dtype=bool)
    for columna in df.columns:
        mascara &= es_vacio(df[columna])
    return mascara


def preparar_datos(df: pd.DataFrame) -> DatosPreparados:
    """Valida, limpia y calcula las máscaras de los tres indicadores."""
    if df is None or df.empty:
        raise ErrorFormatoDatos("La hoja no contiene registros.")

    datos = df.copy()
    datos.columns = [str(columna).strip() for columna in datos.columns]

    columna_llamada = _resolver_columna(datos, (COLUMNA_LLAMADA,))
    columna_facturado = _resolver_columna(datos, ALIAS_FACTURADO)

    # Ignora filas completamente vacías que Excel a veces conserva por formato.
    datos = datos.loc[~_mascara_filas_vacias(datos)].reset_index(drop=True)
    if datos.empty:
        raise ErrorFormatoDatos("La hoja no contiene filas con datos.")

    sin_llamada = es_vacio(datos[columna_llamada])
    sin_facturado = es_vacio(datos[columna_facturado])

    mascaras = {
        "sin_primera_llamada": sin_llamada,
        "primer_llamada_sin_facturar": ~sin_llamada & sin_facturado,
        "facturado_sin_primera_llamada": sin_llamada & ~sin_facturado,
    }
    return DatosPreparados(
        df=datos,
        columna_llamada=columna_llamada,
        columna_facturado=columna_facturado,
        mascaras=mascaras,
    )


def contar_kpis(datos: DatosPreparados) -> dict[str, int]:
    """Devuelve el conteo de filas de cada indicador."""
    return {clave: int(mascara.sum()) for clave, mascara in datos.mascaras.items()}


def filtrar_por_kpi(datos: DatosPreparados, clave: str | None) -> pd.DataFrame:
    """Devuelve la tabla completa o la porción asociada al KPI seleccionado."""
    if clave is None:
        return datos.df.copy()
    try:
        mascara = datos.mascaras[clave]
    except KeyError as exc:
        raise ValueError(f"Indicador desconocido: {clave}") from exc
    return datos.df.loc[mascara].copy()


def leer_hoja(
    fuente: str | Path | BytesIO,
    nombre_hoja: str = HOJA_DATOS,
) -> pd.DataFrame:
    """Lee una hoja del libro de Excel y devuelve su contenido tal cual."""
    try:
        libro = pd.ExcelFile(fuente, engine="openpyxl")
    except Exception as exc:
        raise ErrorFormatoDatos(f"No se pudo abrir el archivo de Excel: {exc}") from exc

    try:
        if nombre_hoja not in libro.sheet_names:
            disponibles = ", ".join(libro.sheet_names) or "(ninguna)"
            raise ErrorFormatoDatos(
                f"El archivo no contiene la hoja '{nombre_hoja}'. "
                f"Hojas disponibles: {disponibles}."
            )
        return libro.parse(nombre_hoja)
    except ErrorFormatoDatos:
        raise
    except Exception as exc:
        raise ErrorFormatoDatos(
            f"No se pudo leer la hoja '{nombre_hoja}': {exc}"
        ) from exc
    finally:
        libro.close()
