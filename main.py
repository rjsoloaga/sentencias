import tkinter as tk
import os
import shutil
import subprocess
import sys
from tkinter import ttk, filedialog, messagebox
import database
import ai_assistant

class App(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Asistente de Sentencias Judiciales")
        self.geometry("800x600")

        # --- Menu Bar ---
        self.create_menu()

        # --- Main Frame ---
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # --- Sentence List Display ---
        list_frame = ttk.LabelFrame(main_frame, text="Sentencias Cargadas")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        columns = ("id", "nombre_archivo", "fecha_carga")
        self.tree = ttk.Treeview(list_frame, columns=columns, show="headings")
        
        # Define headings
        self.tree.heading("id", text="ID")
        self.tree.heading("nombre_archivo", text="Nombre del Archivo")
        self.tree.heading("fecha_carga", text="Fecha de Carga")

        # Configure column widths
        self.tree.column("id", width=50, stretch=tk.NO)
        self.tree.column("nombre_archivo", width=400)
        self.tree.column("fecha_carga", width=200)

        # Add a scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # --- Search UI ---
        search_frame = ttk.LabelFrame(main_frame, text="Búsqueda Inteligente")
        search_frame.pack(fill=tk.X, padx=10, pady=5)

        self.search_query = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_query, width=80)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, pady=5)

        search_button = ttk.Button(search_frame, text="Preguntar", command=self.perform_question_answering)
        search_button.pack(side=tk.RIGHT, padx=5, pady=5)

        self.refresh_sentence_list()

    def create_menu(self):
        menu_bar = tk.Menu(self)
        self.config(menu=menu_bar)

        file_menu = tk.Menu(menu_bar, tearoff=0)
        menu_bar.add_cascade(label="Archivo", menu=file_menu)

        file_menu.add_command(label="Cargar Sentencia...", command=self.upload_sentence)
        file_menu.add_separator()
        file_menu.add_command(label="Salir", command=self.quit)

    def upload_sentence(self):
        filepath = filedialog.askopenfilename(
            title="Seleccionar Sentencia PDF",
            filetypes=(("Archivos PDF", "*.pdf"), ("Todos los archivos", "*.*"))
        )

        if not filepath:
            # El usuario canceló la selección
            return

        filename = os.path.basename(filepath)
        
        # Crear el directorio de sentencias si no existe
        pdf_storage_path = "sentencias_pdf"
        os.makedirs(pdf_storage_path, exist_ok=True)
        
        destination_path = os.path.join(pdf_storage_path, filename)

        # Copiar el archivo
        try:
            shutil.copy(filepath, destination_path)
        except shutil.SameFileError:
            messagebox.showwarning("Archivo ya existe", f"El archivo '{filename}' ya se encuentra en el directorio de sentencias.")
            return

        # Extraer texto del PDF
        text_content = ai_assistant.extract_text_from_pdf(destination_path)
        if text_content is None:
            messagebox.showerror("Error de Lectura", f"No se pudo extraer el texto del PDF '{filename}'.")
            os.remove(destination_path) # Limpiar el archivo copiado si falla la extracción
            return

        # Añadir a la base de datos (incluyendo el texto)
        sentence_id = database.add_sentence(filename, destination_path, text_content)

        if sentence_id:
            messagebox.showinfo("Éxito", f"La sentencia '{filename}' ha sido cargada, procesada y registrada correctamente.")
            self.refresh_sentence_list()  # Actualizar la lista
        else:
            # Esto puede ocurrir si la ruta ya está en la DB (IntegrityError)
            messagebox.showerror("Error de Registro", f"No se pudo registrar la sentencia '{filename}'. Es posible que ya exista en la base de datos.")
            # El archivo ya fue copiado, pero la DB falló, así que lo borramos para evitar inconsistencias
            os.remove(destination_path)

    def refresh_sentence_list(self):
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Get sentences from DB and populate the treeview
        sentences = database.get_all_sentences()
        for sentence in sentences:
            self.tree.insert("", tk.END, values=sentence)

    def perform_question_answering(self):
        question = self.search_query.get()
        if not question:
            messagebox.showwarning("Pregunta Vacía", "Por favor, ingrese una pregunta o término de búsqueda.")
            return

        # 1. Obtener todos los datos de la base de datos
        all_sentences = database.get_all_sentences_with_content()
        if not all_sentences:
            messagebox.showinfo("Base de Datos Vacía", "No hay sentencias cargadas para realizar la búsqueda.")
            return

        # 2. Encontrar los documentos más relevantes (como antes)
        relevant_docs = ai_assistant.find_similar_sentences(question, all_sentences)

        if not relevant_docs:
            messagebox.showinfo("Sin Resultados", "No se encontraron sentencias que coincidan con su consulta.")
            return

        # 3. Preparar el contexto para el modelo de QA
        # Usaremos el texto de los 3 documentos más relevantes
        top_docs_ids = [doc[0] for doc in relevant_docs[:3]]
        context = "\n\n---\n\n".join(
            [db_doc[2] for db_doc in all_sentences if db_doc[0] in top_docs_ids]
        )

        # 4. Verificar si el modelo de IA necesita ser descargado
        if not ai_assistant.is_model_downloaded():
            proceed = messagebox.askyesno(
                "Confirmar Descarga de Modelo de IA",
                "Para responder preguntas, se necesita descargar un modelo de IA (~500 MB).\n\n"
                "Este es un proceso único y puede tardar varios minutos.\n\n"
                "¿Desea continuar con la descarga?"
            )
            if not proceed:
                return # El usuario canceló la descarga

        # 5. Obtener la respuesta directa del modelo de IA
        self.config(cursor="watch")
        self.update_idletasks()
        messagebox.showinfo("Procesando...", "El asistente de IA está analizando los documentos. Esto puede tardar un momento...")
        answer = ai_assistant.answer_question_from_context(question, context)
        self.config(cursor="")

        # 6. Mostrar la respuesta directa y la lista de fuentes
        messagebox.showinfo("Respuesta del Asistente", answer)
        self.show_search_results(relevant_docs, question)

    def show_search_results(self, results, query):
        results_window = tk.Toplevel(self)
        results_window.title(f"Resultados para: '{query}'")
        results_window.geometry("700x400")

        if not results:
            label = ttk.Label(results_window, text="No se encontraron sentencias similares.", padding=20)
            label.pack()
            return

        # Crear Treeview para mostrar resultados
        columns = ("nombre_archivo", "similitud")
        tree = ttk.Treeview(results_window, columns=columns, show="headings")
        tree.heading("nombre_archivo", text="Nombre del Archivo")
        tree.heading("similitud", text="Puntuación de Similitud")

        tree.column("nombre_archivo", width=500)
        tree.column("similitud", width=150)

        # Poblar la tabla con los resultados
        for result in results:
            # Formatear el score a un porcentaje
            score_percentage = f"{result[2] * 100:.2f}%"
            tree.insert("", tk.END, values=(result[1], score_percentage))

        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Vincular el evento de doble clic
        tree.bind("<Double-1>", lambda event: self.open_pdf_from_tree(event, tree, results))

    def open_pdf_from_tree(self, event, tree, results):
        # Identificar el item seleccionado
        item_id = tree.identify_row(event.y)
        if not item_id:
            return
        
        item_index = tree.index(item_id)
        selected_result = results[item_index]
        
        # El ID de la sentencia es el primer elemento de la tupla de resultado
        sentence_id = selected_result[0]
        
        # Obtener la ruta del archivo desde la base de datos
        file_path = database.get_sentence_path_by_id(sentence_id)
        
        if not file_path:
            messagebox.showerror("Error", "No se pudo encontrar la ruta del archivo para esta sentencia.")
            return

        try:
            # Abrir el archivo PDF con el visor predeterminado del sistema
            if sys.platform == "win32":
                os.startfile(file_path)
            elif sys.platform == "darwin": # macOS
                subprocess.call(["open", file_path])
            else: # linux
                subprocess.call(["xdg-open", file_path])
        except Exception as e:
            messagebox.showerror("Error al abrir archivo", f"No se pudo abrir el archivo PDF.\nError: {e}")

if __name__ == "__main__":
    # Inicializar la base de datos al arrancar
    database.connect_db()
    app = App()
    app.mainloop()
