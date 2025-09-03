import streamlit as st
import json
from datetime import datetime
import math

# --- CONFIGURACIÓN DE LA PÁGINA ---
st.set_page_config(
    page_title="Visor de Noticias",
    page_icon="📰",
    layout="wide"
)

# --- ESTILOS CSS PERSONALIZADOS ---
st.markdown("""
<style>
    .tag {
        display: inline-block;
        padding: 0.3em 0.6em;
        margin: 0.2em;
        font-size: 0.85em;
        font-weight: 600;
        line-height: 1;
        color: #fff;
        text-align: center;
        white-space: nowrap;
        vertical-align: baseline;
        border-radius: 0.25rem;
    }
    .tag-blue { background-color: #007bff; }
    .tag-green { background-color: #28a745; }
    .tag-red { background-color: #dc3545; }
    .tag-purple { background-color: #6f42c1; }
    .tag-orange { background-color: #fd7e14; }
    .st-emotion-cache-1y4p8pa {
        padding-top: 2rem;
    }
    .st-emotion-cache-z5fcl4 {
        padding-top: 1rem;
    }
</style>
""", unsafe_allow_html=True)


# --- CARGA Y PROCESAMIENTO DE DATOS ---
@st.cache_data
def load_and_sort_news(file_path):
    """Carga las noticias desde un archivo JSON y las ordena por fecha."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            news_data = json.load(f)
        for item in news_data:
            try:
                item['fecha_dt'] = datetime.strptime(item['fecha'], '%Y-%m-%d')
            except (ValueError, KeyError):
                item['fecha_dt'] = datetime.min
        sorted_news = sorted(news_data, key=lambda x: x['fecha_dt'], reverse=True)
        return sorted_news
    except FileNotFoundError:
        st.error(f"Error: El archivo '{file_path}' no fue encontrado.")
        return []
    except json.JSONDecodeError:
        st.error(f"Error: El archivo '{file_path}' no es un JSON válido.")
        return []

@st.cache_data
def get_filter_options(articles):
    """Extrae listas únicas de empresas y lugares para los filtros."""
    all_empresas = set()
    all_lugares = set()
    for article in articles:
        entities = article.get('entidades_clave', {})
        for empresa in entities.get('empresas', []):
            all_empresas.add(empresa)
        for lugar in entities.get('lugares', []):
            all_lugares.add(lugar)
    
    return sorted(list(all_empresas)), sorted(list(all_lugares))


# --- FUNCIONES DE LA INTERFAZ ---
def display_sentiment(sentiment):
    if sentiment == "Positivo":
        st.success("😊 Positivo")
    elif sentiment == "Negativo":
        st.error("😞 Negativo")
    else:
        st.warning("😐 Neutral")

def generate_tags_html(items, color_class):
    return "".join([f'<span class="tag {color_class}">{item}</span>' for item in items])

def display_article(article):
    """Muestra una única noticia en un formato limpio."""
    with st.container(border=True):
        st.caption(f"Publicado el: {article.get('fecha', 'N/A')}")
        st.subheader(article.get('titulo', 'Sin título'))
        
        st.write(article.get('resumen_detallado', 'No disponible.'))
        
        with st.expander("Ver más detalles (Impacto, Puntos Clave, Entidades)"):
            st.markdown("**Impacto Analizado**")
            st.write(article.get('Impacto', 'No disponible.'))
            st.markdown("---")
            
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Puntos Clave**")
                key_points = article.get('puntos_clave', [])
                if key_points:
                    for point in key_points:
                        st.markdown(f"- {point}")
                else:
                    st.write("No hay puntos clave.")
            with col2:
                st.markdown("**Sentimiento**")
                display_sentiment(article.get('sentimiento', 'Neutral'))
            
            st.markdown("---")
            st.markdown("**Entidades Clave**")
            entities = article.get('entidades_clave', {})
            empresas = entities.get('empresas', [])
            lugares = entities.get('lugares', [])
            if empresas:
                st.markdown("Empresas: " + generate_tags_html(empresas, 'tag-purple'), unsafe_allow_html=True)
            if lugares:
                st.markdown("Lugares: " + generate_tags_html(lugares, 'tag-orange'), unsafe_allow_html=True)
        
        # Botón para ver la noticia completa al final
        st.link_button("Ver Noticia Completa ↗️", article.get('url', '#'), use_container_width=True)


# --- INTERFAZ PRINCIPAL ---
all_articles = load_and_sort_news('noticias_filtradas.json')

if not all_articles:
    st.warning("No se pudieron cargar las noticias.")
else:
    # --- BARRA LATERAL (NAVBAR DE FILTROS) ---
    st.sidebar.title("🔍 Filtros de Búsqueda")
    
    empresas, lugares = get_filter_options(all_articles)
    
    # --- LÓGICA DE FILTRADO ---
    filtered_articles = all_articles
    
    selected_empresa = st.sidebar.selectbox(
        "Filtrar por Empresa",
        options=["- Todas -"] + empresas
    )
    
    if selected_empresa != "- Todas -":
        filtered_articles = [
            article for article in filtered_articles
            if selected_empresa in article.get('entidades_clave', {}).get('empresas', [])
        ]

    selected_lugar = st.sidebar.selectbox(
        "Filtrar por Lugar",
        options=["- Todos -"] + lugares
    )

    if selected_lugar != "- Todos -":
        filtered_articles = [
            article for article in filtered_articles
            if selected_lugar in article.get('entidades_clave', {}).get('lugares', [])
        ]

    # --- MÉTRICA DE CONTEO EN LA BARRA LATERAL ---
    st.sidebar.metric("Noticias Totales", len(filtered_articles))
    st.sidebar.markdown("---")

    # --- PÁGINA PRINCIPAL ---
    st.title("📰 Portal de Noticias")
    st.markdown("---")
    
    if not filtered_articles:
        st.warning("No se encontraron noticias con los filtros seleccionados.")
    else:
        # --- LÓGICA DE PAGINACIÓN ---
        ARTICLES_PER_PAGE = 10
        if 'page' not in st.session_state:
            st.session_state.page = 0
            
        total_articles = len(filtered_articles)
        total_pages = math.ceil(total_articles / ARTICLES_PER_PAGE)
        
        if st.session_state.page >= total_pages:
            st.session_state.page = 0

        # Controles de navegación
        col1, col2, col3 = st.columns([0.3, 0.4, 0.3])

        with col1:
            if st.button("⬅️ Página Anterior", use_container_width=True, disabled=(st.session_state.page == 0)):
                st.session_state.page -= 1
                st.rerun()

        with col2:
            st.markdown(f"<p style='text-align: center; font-size: 1.2em;'>Página {st.session_state.page + 1} de {total_pages}</p>", unsafe_allow_html=True)
            
        with col3:
            if st.button("Página Siguiente ➡️", use_container_width=True, disabled=(st.session_state.page >= total_pages - 1)):
                st.session_state.page += 1
                st.rerun()
                
        st.markdown("---")
        
        # --- MOSTRAR NOTICIAS DE LA PÁGINA ACTUAL ---
        start_idx = st.session_state.page * ARTICLES_PER_PAGE
        end_idx = start_idx + ARTICLES_PER_PAGE
        
        articles_to_show = filtered_articles[start_idx:end_idx]
        
        for article in articles_to_show:
            display_article(article)
            st.markdown("<br>", unsafe_allow_html=True)