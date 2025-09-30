import os
import shutil
import database
import ai_assistant
from tqdm import tqdm # Para una bonita barra de progreso

# --- CONFIGURACIÓN ---
# 1. Crea una carpeta llamada 'importar' dentro de tu proyecto.
# 2. Coloca todos los archivos PDF que quieras importar dentro de esa carpeta.
SOURCE_FOLDER = "importar"
DESTINATION_FOLDER = "sentencias_pdf"

def import_all_pdfs():
    """Procesa todos los PDFs de la carpeta de origen y los añade a la app."""
    print("Iniciando la importación masiva de sentencias...")
    
    # Asegurarse de que las carpetas de origen y destino existan
    if not os.path.exists(SOURCE_FOLDER):
        print(f"\nERROR: La carpeta de origen '{SOURCE_FOLDER}' no existe.")
        print("Por favor, créala y coloca tus PDFs dentro.")
        return
        
    os.makedirs(DESTINATION_FOLDER, exist_ok=True)
    
    # Obtener la lista de PDFs a importar
    pdf_files = [f for f in os.listdir(SOURCE_FOLDER) if f.lower().endswith('.pdf')]
    
    if not pdf_files:
        print(f"No se encontraron archivos PDF en la carpeta '{SOURCE_FOLDER}'.")
        return

    print(f"Se encontraron {len(pdf_files)} sentencias para importar.")
    
    # Inicializar la base de datos
    database.connect_db()
    
    # Usamos tqdm para la barra de progreso
    for filename in tqdm(pdf_files, desc="Procesando Sentencias"):
        source_path = os.path.join(SOURCE_FOLDER, filename)
        destination_path = os.path.join(DESTINATION_FOLDER, filename)
        
        # 1. Copiar el archivo (si no existe ya en el destino)
        if not os.path.exists(destination_path):
            shutil.copy(source_path, destination_path)
        
        # 2. Extraer el texto
        text_content = ai_assistant.extract_text_from_pdf(destination_path)
        if text_content is None:
            print(f"\nADVERTENCIA: No se pudo extraer texto de '{filename}'. Se omitirá.")
            continue
            
        # 3. Añadir a la base de datos
        # La función add_sentence ya maneja los duplicados (IntegrityError)
        database.add_sentence(filename, destination_path, text_content)

    print("\n¡Importación completada!")
    print("Ahora puedes ejecutar la aplicación principal (main.py) y buscar en todas tus sentencias.")

if __name__ == "__main__":
    import_all_pdfs()
