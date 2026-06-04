import mysql.connector
from mysql.connector import Error
from google import genai  # Nuevo SDK oficial de Google

# ---------------------------------------------------------------------
# CONFIGURACIÓN DE APIS Y CONEXIONES
# ---------------------------------------------------------------------

GEMINI_API_KEY = "AQ.Ab8RN6ITRUUT1t4vfhL30VJcbG7lhfwZUPwcZhMUe6YybLAzWg" 
# Inicializamos el cliente de Google GenAI
client = genai.Client(api_key=GEMINI_API_KEY)

# Configuración de tu MySQL local
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',       
    'password': '',       
    'database': 'techstore_db'
}

# Esquema de la base de datos
DB_SCHEMA = """
Tabla: productos
Columnas disponibles:
  - id_pro (INT, Clave primaria)
  - nom_pro (VARCHAR, Nombre del artículo de tecnología)
  - pre_pro (DECIMAL, Precio del producto en Soles)
  - stk_pro (INT, Cantidad de stock disponible en almacén)
"""

# ---------------------------------------------------------------------
# FUNCIONES DEL MIDDLEWARE (ORQUESTADOR)
# ---------------------------------------------------------------------

def ejecutar_consulta_sql(query):
    """Se conecta a MySQL de forma segura y ejecuta la consulta generada."""
    try:
        conexion = mysql.connector.connect(**DB_CONFIG)
        cursor = conexion.cursor(dictionary=True) 
        cursor.execute(query)
        resultados = cursor.fetchall()
        cursor.close()
        conexion.close()
        return resultados
    except Error as e:
        print(f"❌ Error interno al ejecutar SQL: {e}")
        return None

def chatbot_techstore():
    """Bucle principal de la interfaz de consola."""
    print("==================================================")
    print("🤖 CHATBOT INTELIGENTE TECHSTORE ACTIVO (GEMINI)  ")
    print("==================================================")
    print("Escribe tu pregunta en lenguaje natural o escribe 'salir' para terminar.\n")
    
    while True:
        pregunta_usuario = input("Empleado 👤: ")
        if pregunta_usuario.lower() == 'salir':
            print("¡Hasta luego! Apagando asistente...")
            break
        
        if not pregunta_usuario.strip():
            continue

        # --- FASE 1: TEXT-TO-SQL ---
        prompt_sql = f"""
        Eres un programador experto en MySQL. Tu trabajo es leer la pregunta de un usuario sin conocimientos técnicos y traducirla a una consulta SQL válida usando únicamente este esquema de base de datos:
        {DB_SCHEMA}
        
        Pregunta: "{pregunta_usuario}"
        
        REGLA DE ORO OBLIGATORIA: Responde ÚNICAMENTE con la consulta SQL limpia. No uses bloques de código markdown, no pongas ```sql, no des explicaciones, ni agregues texto adicional. Debe empezar directamente con SELECT.
        """
        
        try:
            # 🚀 CORRECCIÓN: Cambiado 'gemini-1.5-flash' por el actual 'gemini-2.5-flash'
            respuesta_ia = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt_sql
            )
            sql_generado = respuesta_ia.text.strip()
            
            # Limpieza por si acaso
            sql_generado = sql_generado.replace("```sql", "").replace("```", "").strip()
            print(f"⚙️  [SQL Generado Ocultamente]: {sql_generado}")
            
        except Exception as e:
            print(f"❌ Error al conectar con Google Gemini (Fase SQL): {e}")
            continue

        # --- FASE 2: EJECUCIÓN EN LA CAPA DE DATOS ---
        datos_crudos = ejecutar_consulta_sql(sql_generado)
        
        if datos_crudos is None:
            print("ChatBot 🤖: Lo siento, no pude procesar esa consulta en la base de datos. Intenta preguntar de otra forma.\n")
            continue

        # --- FASE 3: HUMANIZACIÓN ---
        prompt_humanizar = f"""
        Eres el asistente virtual corporativo de la tienda "TechStore". 
        Un empleado te hizo la pregunta: "{pregunta_usuario}"
        Buscamos en la base de datos y obtuvimos de forma exacta estos resultados: {datos_crudos}
        
        Redacta una respuesta muy natural, amable, profesional y en español que le explique los datos al empleado. 
        Si el resultado está vacío ([]), dile de forma educada que no se encontraron productos con esas características.
        """
        
        try:
            # 🚀 CORRECCIÓN: Cambiado aquí también a 'gemini-2.5-flash'
            respuesta_final = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt_humanizar
            )
            print(f"ChatBot 🤖: {respuesta_final.text}\n")
            print("-" * 50)
        except Exception as e:
            print(f"❌ Error al humanizar los datos: {e}")

if __name__ == "__main__":
    chatbot_techstore()