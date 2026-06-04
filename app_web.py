import streamlit as st
import mysql.connector
from mysql.connector import Error
from google import genai
from gtts import gTTS
import io
from streamlit_mic_recorder import speech_to_text

# =====================================================================
# 1. CONFIGURACIÓN DE PÁGINA E INTERFAZ TIENDA VIRTUAL
# =====================================================================
st.set_page_config(
    page_title="TechStore - Tienda Oficial",
    page_icon="💻",
    layout="wide" # Diseño ancho para el catálogo premium
)

# Inyección de CSS limpio para la tienda (Se eliminó el hackeo de la barra)
st.markdown("""
    <style>
    /* Fondo general oscuro */
    .main {
        background-color: #0f1115;
        color: #e3e3e3;
    }
    /* Estilos de las Tarjetas de Productos (Sin Stock visible) */
    .product-card {
        background-color: #1b1f27;
        border: 1px solid #2d323f;
        border-radius: 12px;
        padding: 25px 20px;
        text-align: center;
        margin-bottom: 20px;
        transition: transform 0.3s ease, border-color 0.3s ease;
    }
    .product-card:hover {
        transform: translateY(-5px);
        border-color: #1ba1f2;
    }
    .product-price {
        color: #00e676;
        font-size: 24px;
        font-weight: bold;
        margin-top: 15px;
    }
    .store-title {
        font-weight: 800;
        background: linear-gradient(45deg, #1ba1f2, #9b51e0);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 30px;
    }
    </style>
""", unsafe_allow_html=True)

# =====================================================================
# 2. CONFIGURACIÓN DE BASE DE DATOS Y LIBRERÍAS
# =====================================================================
GEMINI_API_KEY = "AQ.Ab8RN6ITRUUT1t4vfhL30VJcbG7lhfwZUPwcZhMUe6YybLAzWg"
client = genai.Client(api_key=GEMINI_API_KEY)

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',       
    'password': '',       
    'database': 'techstore_db'
}

DB_SCHEMA = """
Tabla: productos
Columnas disponibles: id_pro, nom_pro, pre_pro, stk_pro
"""

def obtener_todos_los_productos():
    try:
        conexion = mysql.connector.connect(**DB_CONFIG)
        cursor = conexion.cursor(dictionary=True) 
        cursor.execute("SELECT * FROM productos")
        productos = cursor.fetchall()
        cursor.close()
        conexion.close()
        return productos
    except Error:
        return []

def ejecutar_consulta_sql(query):
    try:
        conexion = mysql.connector.connect(**DB_CONFIG)
        cursor = conexion.cursor(dictionary=True) 
        cursor.execute(query)
        resultados = cursor.fetchall()
        cursor.close()
        conexion.close()
        return resultados
    except Error:
        return None

# =====================================================================
# 3. INTERFAZ PRINCIPAL: EL CATÁLOGO E-COMMERCE
# =====================================================================
st.markdown("<h1 class='store-title'>⚡ TECHSTORE PREMIUM CATALOG ⚡</h1>", unsafe_allow_html=True)
st.write("Explora nuestra tienda en tiempo real. ¡Haz clic en la flechita `>` arriba a la izquierda para abrir el Chatbot IA!")

# Cargar catálogo desde MySQL
lista_productos = obtener_todos_los_productos()

if lista_productos:
    cols = st.columns(3)
    for i, prod in enumerate(lista_productos):
        with cols[i % 3]:
            # Tarjeta de producto limpia sin stock visible
            st.markdown(f"""
                <div class="product-card">
                    <h3>📦 {prod['nom_pro']}</h3>
                    <div class="product-price">S/. {prod['pre_pro']:.2f}</div>
                </div>
            """, unsafe_allow_html=True)
            st.button("Añadir al Carrito 🛒", key=f"btn_prod_{prod['id_pro']}")
else:
    st.error("❌ No se pudieron cargar los productos. Asegúrate de tener XAMPP encendido y la Base de Datos activa.")

# =====================================================================
# 4. VENTANA FLOTANTE DE ASISTENTE IA (SIDEBAR)
# =====================================================================
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "¡Hola! Soy tu asistente inteligente. Pregúntame stock o precios escribiendo abajo o presionando el botón del micrófono."}
    ]

# Guardará la pregunta final del usuario (ya sea por texto o voz)
pregunta_usuario = None

with st.sidebar:
    st.markdown("<h2>✨ Asistente IA TechStore</h2>", unsafe_allow_html=True)
    activar_voz = st.toggle("Responder con voz automática 🔊", value=False)
    
    # 🎯 UBICACIÓN SOLICITADA: El micrófono justo debajo del botón de voz
    texto_hablado = speech_to_text(
        language='es', 
        start_prompt="🎙️ Presiona para hablar", 
        stop_prompt="🛑 Grabando... Haz clic para detener", 
        key='mic_sidebar_fijo_limpio'
    )
    if texto_hablado:
        pregunta_usuario = texto_hablado
        
    st.write("---")
    
    # Dibujar historial de conversación
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

# Input de texto estándar en la parte inferior del sidebar
entrada_teclado = st.sidebar.chat_input("Pregúntale algo a la tienda...")
if entrada_teclado:
    pregunta_usuario = entrada_teclado

# =====================================================================
# 5. PROCESAMIENTO INTELIGENTE DE GEMINI (TEXT-TO-SQL)
# =====================================================================
if pregunta_usuario:
    st.session_state.messages.append({"role": "user", "content": pregunta_usuario})
    
    with st.sidebar:
        with st.chat_message("user"):
            st.markdown(pregunta_usuario)
            
        with st.spinner("Revisando inventario..."):
            sql_generado = ""
            texto_respuesta = ""
            
            # Etapa 1: Generar consulta SQL pura
            prompt_sql = f"""
            Eres un programador experto en MySQL. Convierte la pregunta a SQL usando únicamente: {DB_SCHEMA}
            Pregunta: "{pregunta_usuario}"
            REGLA: Responde SOLO con el código SQL limpio, sin bloques markdown ni explicaciones. Debe iniciar con SELECT.
            """
            try:
                respuesta_ia = client.models.generate_content(model='gemini-2.5-flash', contents=prompt_sql)
                sql_generado = respuesta_ia.text.strip().replace("```sql", "").replace("```", "").strip()
                
                # Etapa 2: Consultar la base de datos local
                datos_crudos = ejecutar_consulta_sql(sql_generado)
                
                # Etapa 3: Explicar los resultados de manera humana
                prompt_humanizar = f"""
                Eres el bot de TechStore. El usuario pregunta: "{pregunta_usuario}"
                Los datos reales en MySQL son: {datos_crudos}
                Respóndele de forma amigable explicando los resultados. Si está vacío, dile cordialmente que no hay existencias.
                """
                respuesta_final = client.models.generate_content(model='gemini-2.5-flash', contents=prompt_humanizar)
                texto_respuesta = respuesta_final.text

            except Exception as e:
                texto_respuesta = f"❌ Error en procesamiento: {e}"

        # Imprimir respuesta en el chat
        with st.chat_message("assistant"):
            st.markdown(texto_respuesta)
            if sql_generado:
                st.caption(f"⚙️ **SQL:** `{sql_generado}`")
                
            # Audio si el toggle está activo
            if activar_voz and texto_respuesta:
                try:
                    tts = gTTS(text=texto_respuesta, lang='es')
                    audio_buffer = io.BytesIO()
                    tts.write_to_fp(audio_buffer)
                    audio_buffer.seek(0)
                    st.audio(audio_buffer, format='audio/mp3')
                except Exception as error_voz:
                    st.error(f"Error de audio: {error_voz}")
                    
    # Guardar respuesta del bot en el estado global
    st.session_state.messages.append({"role": "assistant", "content": texto_respuesta})