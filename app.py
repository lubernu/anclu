"""Dashboard Streamlit de activación y facturación de prepago Anclu."""

from __future__ import annotations

import html
import os
from datetime import datetime
from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

from facturado_logic import (
    HOJA_DATOS,
    KPIS,
    DefinicionKpi,
    ErrorFormatoDatos,
    contar_kpis,
    filtrar_por_kpi,
    leer_hoja,
    preparar_datos,
)

NOMBRE_ARCHIVO = "facturado_kit.xlsx"
RUTA_POR_DEFECTO = Path(
    r"C:\Users\lubernu\OneDrive\Anclu\Datos\NuevaApp\facturado_kit.xlsx"
)
ICONOS_KPI = {
    "sin_primera_llamada": "block",
    "primer_llamada_sin_facturar": "call",
    "facturado_sin_primera_llamada": "warning",
}

KPI_CARD_CSS = """
<style>
[class*="st-key-kpi_card_"] {
    position: relative;
}

/* El botón nativo cubre toda la tarjeta para conservar foco y teclado. */
[class*="st-key-kpi_btn_"] {
    position: absolute !important;
    inset: 0 !important;
    width: 100% !important;
    height: 100% !important;
    margin: 0 !important;
    z-index: 3;
}

[class*="st-key-kpi_btn_"] button {
    position: absolute !important;
    inset: 0 !important;
    width: 100% !important;
    height: 100% !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    border: 0 !important;
    border-radius: 16px !important;
    background: transparent !important;
    box-shadow: none !important;
    color: transparent !important;
    font-size: 0 !important;
    cursor: pointer !important;
}

[class*="st-key-kpi_btn_"] button * {
    color: transparent !important;
    font-size: 0 !important;
    line-height: 0 !important;
}

[class*="st-key-kpi_btn_"] button:hover {
    background: transparent !important;
    border-color: transparent !important;
}

[class*="st-key-kpi_btn_"] button:focus-visible {
    outline: 3px solid #FCA5A5 !important;
    outline-offset: 3px !important;
}

.kpi-card {
    position: relative;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 9px;
    min-height: 190px;
    padding: 1.35rem 1.2rem 1.35rem 1.55rem;
    overflow: hidden;
    border: 1px solid #334155;
    border-left: 6px solid var(--kpi-accent);
    border-radius: 16px;
    background:
        radial-gradient(circle at 82% 8%, rgba(255, 255, 255, 0.05), transparent 34%),
        linear-gradient(155deg, #202C3E 0%, #182231 100%);
    box-shadow: 0 12px 30px rgba(2, 6, 23, 0.24);
    text-align: center;
    cursor: pointer;
    transition:
        transform 0.18s ease,
        border-color 0.18s ease,
        box-shadow 0.18s ease;
}

[class*="st-key-kpi_card_"]:hover .kpi-card {
    transform: translateY(-2px);
    border-color: #475569;
    box-shadow: 0 16px 38px rgba(2, 6, 23, 0.34);
}

[class*="st-key-kpi_card_"]:hover .kpi-card--active {
    border-color: var(--kpi-accent);
}

.kpi-card--active {
    border-color: var(--kpi-accent);
    background:
        radial-gradient(circle at 82% 8%, rgba(255, 255, 255, 0.07), transparent 34%),
        linear-gradient(155deg, #233045 0%, #192435 100%);
    box-shadow:
        0 0 0 1px var(--kpi-accent),
        0 16px 36px rgba(2, 6, 23, 0.34);
}

.kpi-card--sin-primera-llamada {
    --kpi-accent: #F59E0B;
    --kpi-icon: #F87171;
    --kpi-icon-bg: rgba(248, 113, 113, 0.15);
}

.kpi-card--primer-llamada-sin-facturar {
    --kpi-accent: #22C55E;
    --kpi-icon: #E879F9;
    --kpi-icon-bg: rgba(232, 121, 249, 0.14);
}

.kpi-card--facturado-sin-primera-llamada {
    --kpi-accent: #EF4444;
    --kpi-icon: #FBBF24;
    --kpi-icon-bg: rgba(251, 191, 36, 0.14);
}

.kpi-card__icon-wrap {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 44px;
    height: 44px;
    border-radius: 50%;
    color: var(--kpi-icon);
    background: var(--kpi-icon-bg);
}

.kpi-card__icon {
    display: inline-block;
    direction: ltr;
    font-family: "Material Symbols Rounded";
    font-size: 26px;
    font-style: normal;
    font-weight: 400;
    line-height: 1;
    letter-spacing: normal;
    text-transform: none;
    white-space: nowrap;
    word-wrap: normal;
    font-feature-settings: "liga";
    -webkit-font-feature-settings: "liga";
    -webkit-font-smoothing: antialiased;
}

.kpi-card__label {
    max-width: 96%;
    color: #AAB6C8;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.075em;
    line-height: 1.35;
    text-transform: uppercase;
    text-wrap: balance;
}

.kpi-card__value {
    color: #F9FAFB;
    font-size: 2.35rem;
    font-weight: 800;
    line-height: 1;
    letter-spacing: -0.03em;
    font-variant-numeric: tabular-nums;
}

.kpi-card__active {
    position: absolute;
    top: 10px;
    right: 10px;
    color: var(--kpi-accent);
    font-family: "Material Symbols Rounded";
    font-size: 19px;
    font-weight: 400;
    line-height: 1;
    font-feature-settings: "liga";
    -webkit-font-feature-settings: "liga";
}

@media (prefers-reduced-motion: reduce) {
    .kpi-card {
        transition: none;
    }

    [class*="st-key-kpi_card_"]:hover .kpi-card {
        transform: none;
    }
}
</style>
"""

st.set_page_config(
    page_title="Control de activación prepago Anclu",
    page_icon=":material/sim_card:",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.session_state.setdefault("kpi_filtro", None)


@st.cache_data(show_spinner="Cargando datos de facturación…")
def _cargar_archivo(ruta: str, version_archivo: int) -> pd.DataFrame:
    # version_archivo forma parte de la clave de caché para detectar cambios.
    return leer_hoja(ruta)


@st.cache_data(show_spinner="Leyendo el archivo cargado…")
def _cargar_subido(contenido: bytes) -> pd.DataFrame:
    return leer_hoja(BytesIO(contenido))


def _buscar_archivo() -> Path | None:
    candidatas: list[Path] = []
    ruta_entorno = os.getenv("FACTURADO_XLSX")
    if ruta_entorno:
        candidatas.append(Path(ruta_entorno).expanduser())
    candidatas.extend(
        [
            RUTA_POR_DEFECTO,
            Path(__file__).resolve().parent / NOMBRE_ARCHIVO,
        ]
    )

    vistas: set[Path] = set()
    for candidata in candidatas:
        try:
            resuelta = candidata.resolve()
        except OSError:
            resuelta = candidata
        if resuelta in vistas:
            continue
        vistas.add(resuelta)
        if candidata.is_file():
            return candidata
    return None


def _seleccionar_kpi(clave: str) -> None:
    actual = st.session_state.get("kpi_filtro")
    st.session_state.kpi_filtro = None if actual == clave else clave


def _quitar_filtro() -> None:
    st.session_state.kpi_filtro = None


def _identificador_como_texto(serie: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(serie):
        return serie.map(
            lambda valor: pd.NA
            if pd.isna(valor)
            else (f"{valor:.0f}" if float(valor).is_integer() else str(valor))
        ).astype("string")
    return serie.astype("string")


def _fecha_visible(serie: pd.Series) -> pd.Series:
    """Convierte fechas numéricas YYYYMMDD a fechas solo para mostrarlas."""
    if pd.api.types.is_datetime64_any_dtype(serie):
        return serie

    sin_nulos = serie.dropna()
    if not sin_nulos.empty and pd.api.types.is_numeric_dtype(serie):
        son_yyyymmdd = (
            (sin_nulos % 1 == 0)
            & sin_nulos.between(19000101, 21001231)
        ).all()
        if son_yyyymmdd:
            return pd.to_datetime(
                serie.astype("Int64").astype("string"),
                format="%Y%m%d",
                errors="coerce",
            )

    texto = serie.astype("string").str.strip()
    sin_nulos_texto = texto.dropna()
    if (
        not sin_nulos_texto.empty
        and sin_nulos_texto.str.fullmatch(r"\d{8}").all()
    ):
        return pd.to_datetime(texto, format="%Y%m%d", errors="coerce")

    return serie


def _preparar_tabla(
    df: pd.DataFrame,
    columnas_fecha: tuple[str, ...],
) -> pd.DataFrame:
    tabla = df.copy()
    for columna in ("IMEI", "MIN"):
        if columna in tabla.columns:
            tabla[columna] = _identificador_como_texto(tabla[columna])
    for columna in columnas_fecha:
        if columna in tabla.columns:
            tabla[columna] = _fecha_visible(tabla[columna])
    return tabla


def _tarjeta_kpi_html(
    kpi: DefinicionKpi,
    cuenta: int,
    activo: bool,
) -> str:
    variante = kpi.clave.replace("_", "-")
    clases = f"kpi-card kpi-card--{variante}"
    if activo:
        clases += " kpi-card--active"

    marca_activo = (
        '<span class="kpi-card__active">check_circle</span>' if activo else ""
    )
    return f"""
    <div class="{clases}" aria-hidden="true">
        <div class="kpi-card__icon-wrap">
            <span class="kpi-card__icon">{ICONOS_KPI[kpi.clave]}</span>
        </div>
        <div class="kpi-card__label">{html.escape(kpi.titulo)}</div>
        <div class="kpi-card__value">{cuenta:,}</div>
        {marca_activo}
    </div>
    """


with st.sidebar:
    st.markdown("### Datos")
    archivo_subido = st.file_uploader(
        "Subir otro archivo Excel",
        type=["xlsx"],
        help="Debe contener la hoja archivo_Prepago_Anclu.",
    )
    st.caption(
        "Si no subes un archivo, se usa facturado_kit.xlsx de la ruta configurada."
    )

ruta_activa: Path | None = None
fecha_modificacion: datetime | None = None

if archivo_subido is not None:
    nombre_origen = archivo_subido.name
    try:
        df_crudo = _cargar_subido(archivo_subido.getvalue())
        datos = preparar_datos(df_crudo)
    except ErrorFormatoDatos as exc:
        st.error(
            str(exc),
            icon=":material/error:",
            title="No se pudo leer el archivo",
        )
        st.stop()
else:
    ruta_activa = _buscar_archivo()
    if ruta_activa is None:
        st.warning(
            "No se encontró facturado_kit.xlsx en la ruta configurada. "
            "Sube el archivo desde el panel lateral para ver los indicadores.",
            icon=":material/folder_off:",
            title="Falta el archivo de datos",
        )
        st.stop()

    nombre_origen = ruta_activa.name
    try:
        fecha_modificacion = datetime.fromtimestamp(ruta_activa.stat().st_mtime)
        df_crudo = _cargar_archivo(
            str(ruta_activa),
            ruta_activa.stat().st_mtime_ns,
        )
        datos = preparar_datos(df_crudo)
    except (ErrorFormatoDatos, OSError) as exc:
        st.error(
            str(exc),
            icon=":material/error:",
            title="No se pudo leer el archivo",
        )
        st.stop()

with st.sidebar:
    st.divider()
    st.markdown("**Fuente activa**")
    st.code(nombre_origen, language=None)
    if ruta_activa is not None:
        st.caption(str(ruta_activa))
    st.caption(f"Hoja: {HOJA_DATOS}")
    st.caption(f"Registros: {len(datos.df):,}")
    if fecha_modificacion is not None:
        st.caption(
            f"Modificado: {fecha_modificacion:%d/%m/%Y %H:%M}"
        )

total_registros = len(datos.df)
cuentas = contar_kpis(datos)

st.title("Control de activación prepago Anclu", anchor=False)
st.caption(
    f"Hoja **{HOJA_DATOS}** · **{total_registros:,}** registros · "
    f"Fuente: **{nombre_origen}**"
)

st.subheader("Indicadores", anchor=False)
st.caption(
    "Haz clic en una tarjeta para filtrar la tabla; "
    "vuelve a hacer clic para quitar el filtro."
)
st.html(KPI_CARD_CSS)

columnas_kpi = st.columns(len(KPIS), gap="medium")
for columna, kpi in zip(columnas_kpi, KPIS):
    activo = st.session_state.kpi_filtro == kpi.clave
    estado = (
        "Filtro activo; haz clic para ver todos los registros."
        if activo
        else "Haz clic para filtrar la tabla."
    )
    with columna:
        with st.container(key=f"kpi_card_{kpi.clave}"):
            st.html(_tarjeta_kpi_html(kpi, cuentas[kpi.clave], activo))
            st.button(
                f"{kpi.titulo}: {cuentas[kpi.clave]:,} registros. {estado}",
                key=f"kpi_btn_{kpi.clave}",
                help=f"{kpi.explicacion} {estado}",
                type="primary" if activo else "secondary",
                width="stretch",
                on_click=_seleccionar_kpi,
                args=(kpi.clave,),
            )

filtro_activo = st.session_state.kpi_filtro
datos_vista = filtrar_por_kpi(datos, filtro_activo)

columna_titulo, columna_accion = st.columns(
    [4, 1],
    vertical_alignment="bottom",
)
with columna_titulo:
    st.subheader("Registros", anchor=False)
with columna_accion:
    st.button(
        "Ver todos",
        key="quitar_filtro",
        icon=":material/filter_alt_off:",
        type="tertiary",
        width="stretch",
        disabled=filtro_activo is None,
        on_click=_quitar_filtro,
    )

if filtro_activo is not None:
    definicion_activa = next(kpi for kpi in KPIS if kpi.clave == filtro_activo)
    st.caption(
        f"Mostrando **{len(datos_vista):,}** de **{total_registros:,}** "
        f"registros · Filtro: **{definicion_activa.titulo}**"
    )
else:
    st.caption(f"Mostrando **{total_registros:,}** registros.")

tabla = _preparar_tabla(
    datos_vista,
    (datos.columna_llamada, datos.columna_facturado),
)
configuracion: dict[str, object] = {}
for columna in ("IMEI", "MIN"):
    if columna in tabla.columns:
        configuracion[columna] = st.column_config.TextColumn(columna)

for columna, ayuda in (
    (datos.columna_llamada, "Fecha de la primera llamada de activación."),
    (datos.columna_facturado, "Fecha de facturación del equipo."),
):
    if pd.api.types.is_datetime64_any_dtype(tabla[columna]):
        configuracion[columna] = st.column_config.DateColumn(
            columna,
            help=ayuda,
            format="DD/MM/YYYY",
        )

alt_tabla = (
    f"Registros filtrados por el indicador {definicion_activa.titulo}"
    if filtro_activo is not None
    else f"Registros de la hoja {HOJA_DATOS}"
)

st.dataframe(
    tabla,
    key="tabla_registros",
    hide_index=True,
    height=580,
    column_config=configuracion,
    placeholder="—",
    alt=alt_tabla,
)

with st.expander("Cómo se calculan los indicadores", icon=":material/info:"):
    for kpi in KPIS:
        st.markdown(f"- **{kpi.titulo}**: {kpi.explicacion}")
    st.caption(
        "Los indicadores son conteos independientes: los registros de "
        "“Facturados sin primer llamada” también están incluidos en "
        "“Sin primer llamada”, porque ambos se definen por la ausencia de "
        "PRIM_LLAMADA_ACTIVACION."
    )
