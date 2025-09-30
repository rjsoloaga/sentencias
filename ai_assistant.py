import fitz  # PyMuPDF
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from transformers import pipeline
from huggingface_hub import snapshot_download

# Definir el modelo como una constante para fácil mantenimiento
QA_MODEL = 'mrm8488/bert-base-spanish-wwm-cased-finetuned-spa-squad2-es'

def extract_text_from_pdf(pdf_path):
    """Extrae todo el texto de un archivo PDF."""
    try:
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text
    except Exception as e:
        print(f"Error al leer el archivo PDF {pdf_path}: {e}")
        return None

def find_similar_sentences(query, sentences_data):
    """
    Encuentra las sentencias más similares a una consulta usando TF-IDF.
    :param query: La consulta de búsqueda del usuario.
    :param sentences_data: Una lista de tuplas, donde cada tupla contiene (id, nombre_archivo, contenido_texto).
    :return: Una lista de tuplas (id, nombre_archivo, score) ordenada por similitud.
    """
    if not sentences_data:
        return []

    ids, filenames, contents = zip(*sentences_data)
    
    # Crear un corpus con la consulta al principio
    corpus = [query] + list(contents)
    
    # Vectorizar el texto
    try:
        vectorizer = TfidfVectorizer(stop_words='english') # Se podría mejorar con 'spanish' o una lista personalizada
        tfidf_matrix = vectorizer.fit_transform(corpus)
    except ValueError:
        # Esto puede pasar si el corpus es vacío o solo contiene stop words
        return []

    # Calcular la similitud del coseno entre la consulta (primer elemento) y el resto
    cosine_similarities = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()
    
    # Emparejar los resultados con sus IDs y nombres de archivo
    results = []
    for i, score in enumerate(cosine_similarities):
        if score > 0.01: # Filtrar resultados con muy baja similitud
            results.append((ids[i], filenames[i], score))
    
    # Ordenar los resultados por puntuación de similitud (de mayor a menor)
    results.sort(key=lambda x: x[2], reverse=True)
    
    return results

def is_model_downloaded():
    """Verifica si el modelo de IA ya está descargado en la caché local."""
    try:
        # Intenta acceder al modelo solo con archivos locales. Si no está, lanzará una excepción.
        snapshot_download(repo_id=QA_MODEL, local_files_only=True)
        print("Modelo de IA encontrado en la caché local.")
        return True
    except Exception:
        print("Modelo de IA no encontrado en la caché local. Se requiere descarga.")
        return False

def answer_question_from_context(question, context):
    """
    Responde una pregunta específica basándose en un contexto usando un modelo de IA.
    La primera vez que se ejecute, descargará el modelo (aprox. 400-500 MB).
    """
    if not context.strip():
        return "No se proporcionó texto de sentencias relevantes para analizar."

    print("Cargando el modelo de Preguntas y Respuestas... (Esto puede tardar la primera vez)")
    try:
        # Modelo especializado en Question-Answering en español
        qa_pipeline = pipeline('question-answering', model=QA_MODEL, tokenizer=QA_MODEL)
        
        result = qa_pipeline(question=question, context=context)
        
        # Devolver la respuesta si el modelo tiene una confianza razonable
        if result['score'] > 0.05: # Umbral bajo para maximizar las respuestas posibles
            return result['answer']
        else:
            return "No se encontró una respuesta directa en los documentos más relevantes."

    except Exception as e:
        print(f"Error al usar el modelo de IA: {e}")
        return f"Hubo un error al procesar la pregunta con el modelo de IA.\nError: {e}"
