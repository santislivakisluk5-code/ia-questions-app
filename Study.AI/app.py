import os
import json
from flask import Flask, request, jsonify, render_template
from openai import OpenAI
from werkzeug.utils import secure_filename

app = Flask(__name__)
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

# Carpeta donde se guardarán resúmenes opcionalmente
UPLOAD_FOLDER = "resumenes"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload-file", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return jsonify({"error": "No se envió archivo"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Archivo inválido"}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)

    # Abrir el archivo como texto simple
    try:
        text = file.read().decode("latin-1")
    except:
        text = file.read().decode("utf-8", errors="ignore")

    return jsonify({"content": text})


@app.route("/generate-questions", methods=["POST"])
def generate_questions():
    data = request.get_json()
    content = data.get("content", "").strip()
    profesor = data.get("profesor", "general")
    cant_preguntas = data.get("cantidad", 10)

    if not content:
        return jsonify({"error": "No recibí contenido para analizar."}), 400

    system_prompt = (
        "Eres un profesor de secundaria en Argentina. "
        "Tu misión es crear preguntas de opción múltiple IMITANDO EL ESTILO del profesor indicado. "
        "Debes analizar el texto recibido, detectar el estilo de preguntas (si lo hay) "
        "y generar nuevas preguntas del mismo tipo."
    )

    user_prompt = f"""
Profesor/materia que debe imitarse: {profesor}

Número de preguntas: {cant_preguntas}

Contenido de resúmenes y/o pruebas anteriores:

\"\"\"{content}\"\"\"

Genera preguntas NUEVAS, NO repitas literalmente.

Formato del JSON obligatorio:

{{
  "questions": [
    {{
      "id": 1,
      "question": "texto de la pregunta",
      "options": ["opción A", "opción B", "opción C", "opción D"],
      "correct_index": 2,
      "explanation": "explicación corta"
    }}
  ]
}}

No agregues nada fuera del JSON.
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.3,
        )

        raw = response.choices[0].message.content.strip()
        data_json = json.loads(raw)

        return jsonify(data_json)

    except json.JSONDecodeError:
        return jsonify({"error": "La IA devolvió un formato incorrecto."}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)
