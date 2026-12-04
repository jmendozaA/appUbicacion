"""
📍 Mis Ubicaciones
------------------
Aplicación Streamlit pensada para usarse desde el celular.

Muestra una lista de ubicaciones y, al hacer clic, las abre en Google Maps:
  - "Ver en Maps"  -> muestra dónde está el lugar.
  - "Cómo llegar"  -> abre la navegación con la ubicación actual del
                      teléfono como punto de partida.

Ejecutar en local:
    streamlit run app.py

Desplegar: Streamlit Community Cloud (https://share.streamlit.io)
"""

import json
import unicodedata
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# ----------------------------------------------------------------------
# Configuración de la página (layout centrado = ideal para celular)
# ----------------------------------------------------------------------
st.set_page_config(
    page_title="Mis Ubicaciones",
    page_icon="📍",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ----------------------------------------------------------------------
# Estilos responsive: misma app para PC y celular
# ----------------------------------------------------------------------
st.markdown(
    """
    <style>
      .block-container { padding-top: 1.5rem; padding-bottom: 3rem; }
      div.stLinkButton > a { white-space: nowrap; }

      /* En pantallas angostas (celular) las columnas se apilan verticalmente
         y los botones ocupan todo el ancho, para que sean fáciles de tocar. */
      @media (max-width: 480px) {
        div[data-testid="stHorizontalBlock"] {
          flex-wrap: wrap !important;
          gap: 0.5rem !important;
        }
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"],
        div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
          flex: 1 1 100% !important;
          min-width: 100% !important;
        }
        /* Área táctil cómoda (mínimo recomendado: 44 px) */
        div.stLinkButton > a, div.stButton > button {
          min-height: 44px !important;
        }
        h3 { font-size: 1.15rem !important; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)

RUTA_UBICACIONES = Path(__file__).parent / "locations.json"

MODOS_VIAJE = {
    "🚗 Auto": "driving",
    "🚶 A pie": "walking",
    "🚌 Transporte público": "transit",
    "🚲 Bicicleta": "bicycling",
}


# ----------------------------------------------------------------------
# Datos y utilidades
# ----------------------------------------------------------------------
@st.cache_data
def cargar_ubicaciones() -> list[dict]:
    """Lee la lista de ubicaciones desde locations.json."""
    with open(RUTA_UBICACIONES, encoding="utf-8") as f:
        return json.load(f)


def normalizar(texto: str) -> str:
    """Minúsculas y sin acentos, para que la búsqueda sea cómoda."""
    texto = texto.lower()
    return "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )


def url_ver_ubicacion(ub: dict) -> str:
    """URL oficial (Maps URLs) para VER un punto en Google Maps.

    En el celular abre directamente la app de Google Maps.
    """
    return (
        "https://www.google.com/maps/search/?api=1"
        f"&query={ub['lat']},{ub['lon']}"
    )


def url_como_llegar(ub: dict, modo: str) -> str:
    """URL oficial (Maps URLs) para NAVEGAR hasta el punto.

    Al omitir el parámetro `origin`, Google Maps usa automáticamente
    la ubicación actual del dispositivo como punto de partida.
    """
    return (
        "https://www.google.com/maps/dir/?api=1"
        f"&destination={ub['lat']},{ub['lon']}"
        f"&travelmode={modo}"
    )


# ----------------------------------------------------------------------
# Encabezado y controles
# ----------------------------------------------------------------------
st.title("📍 Mis Ubicaciones")
st.caption("Toca una ubicación para verla en Google Maps o iniciar la navegación.")

ubicaciones = cargar_ubicaciones()

busqueda = st.text_input(
    "Buscar",
    placeholder="🔎 Nombre, dirección o categoría…",
    label_visibility="collapsed",
)

categorias = ["Todas"] + sorted({u["categoria"] for u in ubicaciones})
col_f1, col_f2 = st.columns(2)
with col_f1:
    categoria = st.selectbox("Categoría", categorias)
with col_f2:
    modo_etiqueta = st.selectbox("Cómo me voy a mover", list(MODOS_VIAJE.keys()))
modo = MODOS_VIAJE[modo_etiqueta]

# ----------------------------------------------------------------------
# Filtrado
# ----------------------------------------------------------------------
filtradas = []
for ub in ubicaciones:
    if categoria != "Todas" and ub["categoria"] != categoria:
        continue
    if busqueda:
        texto = normalizar(
            " ".join(
                str(ub.get(c, ""))
                for c in ("nombre", "direccion", "categoria", "descripcion")
            )
        )
        if normalizar(busqueda) not in texto:
            continue
    filtradas.append(ub)

st.caption(f"Mostrando **{len(filtradas)}** de **{len(ubicaciones)}** ubicaciones")

# ----------------------------------------------------------------------
# Mapa general (opcional, dentro de un expander para no ocupar pantalla)
# ----------------------------------------------------------------------
if filtradas:
    with st.expander("🗺️ Mapa general de todas las ubicaciones"):
        df = pd.DataFrame(filtradas)[["lat", "lon"]]
        st.map(df, zoom=11)

# ----------------------------------------------------------------------
# Lista de ubicaciones (tarjetas)
# ----------------------------------------------------------------------
if not filtradas:
    st.info("No se encontraron ubicaciones con ese criterio. Prueba otra búsqueda.")

for ub in filtradas:
    with st.container(border=True):
        st.markdown(f"### {ub['nombre']}")
        st.caption(f"📌 {ub['direccion']}  ·  🏷️ {ub['categoria']}")
        if ub.get("descripcion"):
            st.write(ub["descripcion"])

        col1, col2 = st.columns(2)
        with col1:
            st.link_button(
                "📍 Ver en Maps",
                url_ver_ubicacion(ub),
                use_container_width=True,
            )
        with col2:
            st.link_button(
                "🧭 Cómo llegar",
                url_como_llegar(ub, modo),
                use_container_width=True,
                type="primary",
            )

        # Vista previa embebida (solo se carga para la ubicación elegida,
        # así la página sigue siendo ligera en el celular).
        if st.button(
            "🗺️ Vista previa del mapa",
            key=f"prev_{ub['id']}",
            use_container_width=True,
        ):
            actual = st.session_state.get("vista_previa")
            st.session_state.vista_previa = None if actual == ub["id"] else ub["id"]

        if st.session_state.get("vista_previa") == ub["id"]:
            src = (
                f"https://maps.google.com/maps?q={ub['lat']},{ub['lon']}"
                "&z=16&output=embed"
            )
            # st.iframe existe en versiones recientes de Streamlit;
            # el fallback mantiene compatibilidad con versiones anteriores.
            if hasattr(st, "iframe"):
                st.iframe(src, height=310)
            else:
                components.iframe(src, height=310, scrolling=False)

st.divider()
st.caption(
    "💡 En el celular, los botones abren la app de Google Maps. "
    "«Cómo llegar» usa tu ubicación actual como punto de partida."
)
