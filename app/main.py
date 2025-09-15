from fastapi import FastAPI, Request
import os
import psycopg2
from pathlib import Path


app= FastAPI()
DATA_FILE = "/data/notas.txt"
autor = os.getenv("AUTOR", "Autor no definido")
db_url = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/notasdb")

# --- Conexión a la base de datos ---
def get_connection():
    return psycopg2.connect(db_url)

# Crear tabla si no existe
with get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute("""
        CREATE TABLE IF NOT EXISTS notas (
            id SERIAL PRIMARY KEY,
            contenido TEXT
        );
        """)
    conn.commit()

@app.post("/nota")
async def guardar_nota(request: Request):
    nota = await request.body()
    with open(DATA_FILE, "a") as f:
        f.write(nota.decode() + "\\n")
    
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO notas (contenido) VALUES (%s) RETURNING id;",
                    (nota.decode(),)
                )
                inserted_id = cur.fetchone()[0]
            conn.commit()
    except Exception as e:
        return {
            "mensaje": "nota guardada en archivo, pero falló la inserción en DB",
            "db_error": str(e)
        }

    return {"mensaje": "nota guardada en archivo y DB", "id": inserted_id}
    

@app.get("/")
def leer_notas():
    if not os.path.exists(DATA_FILE):
        return {"notas": []}
    with open(DATA_FILE, "r") as f:
        return {"notas": f.read().splitlines()}
    
@app.get("/conteo")
def contar_notas():
    try:
        with open(DATA_FILE, "r") as f:
            lineas = [linea.strip() for linea in f.readlines() if linea.strip()]
        return {"conteo": len(lineas)}
    except FileNotFoundError:
        return {"conteo": "no se encontro"}
    
@app.get("/autor")
def get_autor():
    """Devuelve el autor configurado desde variable de entorno"""
    return {"autor": autor}

@app.get("/notas-db")
def listar_notas_db():
    notas = []
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, contenido FROM notas;")
                rows = cur.fetchall()
                for id_, contenido in rows:
                    # Decodificar si es bytea/memoryview
                    if isinstance(contenido, memoryview):
                        try:
                            contenido = contenido.tobytes().decode("utf-8")
                        except Exception:
                            contenido = str(contenido)
                    notas.append({"id": id_, "contenido": contenido})
    except Exception as e:
        return {"error": str(e)}

    return {"notas_db": notas}
