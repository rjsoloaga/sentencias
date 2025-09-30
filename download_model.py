from huggingface_hub import snapshot_download

# El mismo nombre de modelo que usamos en la aplicación
QA_MODEL = 'mrm8488/bert-base-spanish-wwm-cased-finetuned-spa-squad2-es'

def download_ia_model():
    """Descarga y guarda en caché el modelo de IA desde Hugging Face."""
    print(f"Iniciando la descarga del modelo: {QA_MODEL}")
    print("Esto puede tardar varios minutos y descargará aproximadamente 500 MB.")
    print("Verás una barra de progreso a continuación.")
    
    try:
        # snapshot_download descarga todos los archivos del repositorio del modelo
        # y los guarda en la caché local de huggingface.
        snapshot_download(repo_id=QA_MODEL, resume_download=True)
        print("\n¡Modelo descargado y guardado en caché con éxito!")
        print("Ya puedes ejecutar la aplicación principal (main.py) sin necesidad de volver a descargarlo.")
    except Exception as e:
        print(f"\nOcurrió un error durante la descarga: {e}")
        print("Por favor, verifica tu conexión a internet e inténtalo de nuevo.")

if __name__ == "__main__":
    download_ia_model()
