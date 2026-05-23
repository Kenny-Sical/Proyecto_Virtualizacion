from flask import Flask, jsonify, request
from flask_cors import CORS
from pymongo import MongoClient
from werkzeug.security import generate_password_hash, check_password_hash
from bson.objectid import ObjectId
from functools import wraps
import jwt
import os
import datetime

app = Flask(__name__)
CORS(app) # Habilitar CORS para todas las rutas

# Configuración JWT
app.config['SECRET_KEY'] = os.getenv('JWT_SECRET', 'tu_super_secreto_para_jwt_bookswap')

MONGO_URI = f"mongodb://{os.getenv('MONGO_INITDB_ROOT_USERNAME')}:{os.getenv('MONGO_INITDB_ROOT_PASSWORD')}@mongo:27017/"
client = MongoClient(MONGO_URI)
db = client[os.getenv('MONGO_DB_NAME', 'test_db')]
usuarios_coleccion = db['usuarios']
libros_coleccion = db['libros']
intercambios_coleccion = db['intercambios']

# Decorador para proteger rutas con JWT
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        if 'Authorization' in request.headers:
            # Esperamos formato: "Bearer <token>"
            parts = request.headers['Authorization'].split()
            if len(parts) == 2:
                token = parts[1]
        
        if not token:
            return jsonify({'mensaje': 'Falta el token de autorización'}), 401
        
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            current_user = usuarios_coleccion.find_one({"_id": ObjectId(data['usuario_id'])})
            if not current_user:
                raise Exception("Usuario no encontrado")
        except Exception as e:
            return jsonify({'mensaje': 'Token inválido o expirado'}), 401
            
        return f(current_user, *args, **kwargs)
    return decorated

@app.route('/api/data', methods=['GET'])
def get_data():
    return jsonify({"mensaje": "Conexión exitosa desde el backend Flask!"})

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    
    if not data or not data.get('email') or not data.get('password') or not data.get('nombre'):
        return jsonify({"mensaje": "Faltan datos requeridos"}), 400

    nombre = data.get('nombre')
    email = data.get('email')
    password = data.get('password')

    if usuarios_coleccion.find_one({"email": email}):
        return jsonify({"mensaje": "El correo electrónico ya está registrado"}), 409
    
    if usuarios_coleccion.find_one({"nombre_usuario": nombre}):
        return jsonify({"mensaje": "El nombre de usuario ya está en uso"}), 409

    password_hash = generate_password_hash(password)

    nuevo_usuario = {
        "nombre_usuario": nombre,
        "email": email,
        "password_hash": password_hash,
        "fecha_registro": datetime.datetime.utcnow()
    }
    
    usuarios_coleccion.insert_one(nuevo_usuario)

    return jsonify({"mensaje": "Usuario registrado exitosamente"}), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()

    if not data or not data.get('email') or not data.get('password'):
        return jsonify({"mensaje": "Faltan credenciales"}), 400

    email = data.get('email')
    password = data.get('password')

    usuario = usuarios_coleccion.find_one({"email": email})

    if not usuario or not check_password_hash(usuario['password_hash'], password):
        return jsonify({"mensaje": "Credenciales inválidas"}), 401

    token = jwt.encode({
        'usuario_id': str(usuario['_id']),
        'nombre_usuario': usuario['nombre_usuario'],
        'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
    }, app.config['SECRET_KEY'], algorithm='HS256')

    return jsonify({
        "mensaje": "Inicio de sesión exitoso",
        "token": token,
        "usuario": {
            "id": str(usuario['_id']),
            "nombre": usuario['nombre_usuario'],
            "email": usuario['email']
        }
    }), 200

# ==================== RUTAS DE LIBROS ====================

@app.route('/api/books', methods=['GET'])
@token_required
def get_catalog(current_user):
    """Obtiene todos los libros disponibles, EXCLUYENDO los del usuario actual"""
    libros_cursor = libros_coleccion.find({
        "estado": "Disponible",
        "usuario_id": {"$ne": current_user["_id"]}
    })
    
    libros = []
    for libro in libros_cursor:
        # Obtener el nombre del dueño
        dueño = usuarios_coleccion.find_one({"_id": libro["usuario_id"]})
        nombre_dueño = dueño["nombre_usuario"] if dueño else "Desconocido"
        
        libros.append({
            "id": str(libro["_id"]),
            "titulo": libro.get("titulo"),
            "autor": libro.get("autor"),
            "condicion": libro.get("condicion"),
            "estado": libro.get("estado"),
            "fecha_publicacion": libro.get("fecha_publicacion").isoformat() if libro.get("fecha_publicacion") else None,
            "dueño": nombre_dueño
        })
        
    return jsonify(libros), 200

@app.route('/api/books/me', methods=['GET'])
@token_required
def get_my_books(current_user):
    """Obtiene los libros del usuario actual"""
    libros_cursor = libros_coleccion.find({"usuario_id": current_user["_id"]})
    
    libros = []
    for libro in libros_cursor:
        libros.append({
            "id": str(libro["_id"]),
            "titulo": libro.get("titulo"),
            "autor": libro.get("autor"),
            "condicion": libro.get("condicion"),
            "estado": libro.get("estado"),
            "fecha_publicacion": libro.get("fecha_publicacion").isoformat() if libro.get("fecha_publicacion") else None
        })
        
    return jsonify(libros), 200

@app.route('/api/books', methods=['POST'])
@token_required
def create_book(current_user):
    """Crea un nuevo libro para el usuario actual"""
    data = request.get_json()
    
    if not data or not data.get('titulo') or not data.get('autor'):
        return jsonify({"mensaje": "Faltan datos requeridos (titulo, autor)"}), 400
        
    nuevo_libro = {
        "usuario_id": current_user["_id"],
        "titulo": data.get("titulo"),
        "autor": data.get("autor"),
        "condicion": data.get("condicion", "Usado"),
        "estado": "Disponible",
        "fecha_publicacion": datetime.datetime.utcnow()
    }
    
    resultado = libros_coleccion.insert_one(nuevo_libro)
    nuevo_libro["_id"] = str(resultado.inserted_id)
    nuevo_libro["usuario_id"] = str(nuevo_libro["usuario_id"])
    nuevo_libro["fecha_publicacion"] = nuevo_libro["fecha_publicacion"].isoformat()
    
    return jsonify({"mensaje": "Libro añadido exitosamente", "libro": nuevo_libro}), 201

@app.route('/api/books/<book_id>', methods=['PUT'])
@token_required
def update_book(current_user, book_id):
    """Actualiza un libro existente, si el usuario es el dueño"""
    try:
        obj_id = ObjectId(book_id)
    except:
        return jsonify({"mensaje": "ID de libro inválido"}), 400
        
    libro = libros_coleccion.find_one({"_id": obj_id})
    
    if not libro:
        return jsonify({"mensaje": "Libro no encontrado"}), 404
        
    if libro["usuario_id"] != current_user["_id"]:
        return jsonify({"mensaje": "No tienes permiso para editar este libro"}), 403
        
    data = request.get_json()
    campos_actualizados = {}
    
    if "titulo" in data: campos_actualizados["titulo"] = data["titulo"]
    if "autor" in data: campos_actualizados["autor"] = data["autor"]
    if "condicion" in data: campos_actualizados["condicion"] = data["condicion"]
    if "estado" in data: campos_actualizados["estado"] = data["estado"]
    
    if campos_actualizados:
        libros_coleccion.update_one({"_id": obj_id}, {"$set": campos_actualizados})
        
    return jsonify({"mensaje": "Libro actualizado exitosamente"}), 200

@app.route('/api/books/<book_id>', methods=['DELETE'])
@token_required
def delete_book(current_user, book_id):
    """Elimina un libro existente, si el usuario es el dueño"""
    try:
        obj_id = ObjectId(book_id)
    except:
        return jsonify({"mensaje": "ID de libro inválido"}), 400
        
    libro = libros_coleccion.find_one({"_id": obj_id})
    
    if not libro:
        return jsonify({"mensaje": "Libro no encontrado"}), 404
        
    if libro["usuario_id"] != current_user["_id"]:
        return jsonify({"mensaje": "No tienes permiso para eliminar este libro"}), 403
        
    libros_coleccion.delete_one({"_id": obj_id})
    return jsonify({"mensaje": "Libro eliminado exitosamente"}), 200

# ==================== RUTAS DE INTERCAMBIOS ====================

@app.route('/api/exchanges', methods=['POST'])
@token_required
def create_exchange(current_user):
    """Crea una solicitud de intercambio para un libro"""
    data = request.get_json()
    libro_id = data.get('libro_id')
    
    if not libro_id:
        return jsonify({"mensaje": "ID del libro requerido"}), 400
        
    try:
        obj_id = ObjectId(libro_id)
    except:
        return jsonify({"mensaje": "ID de libro inválido"}), 400
        
    libro = libros_coleccion.find_one({"_id": obj_id})
    
    if not libro:
        return jsonify({"mensaje": "Libro no encontrado"}), 404
        
    if libro["estado"] != "Disponible":
        return jsonify({"mensaje": "El libro ya no está disponible"}), 400
        
    if libro["usuario_id"] == current_user["_id"]:
        return jsonify({"mensaje": "No puedes solicitar tu propio libro"}), 400
        
    # Crear solicitud
    nuevo_intercambio = {
        "libro_solicitado_id": obj_id,
        "solicitante_id": current_user["_id"],
        "propietario_id": libro["usuario_id"],
        "estado_intercambio": "Solicitado",
        "punto_encuentro": "",
        "fecha_solicitud": datetime.datetime.utcnow()
    }
    
    intercambios_coleccion.insert_one(nuevo_intercambio)
    
    # Actualizar estado del libro a Pendiente
    libros_coleccion.update_one({"_id": obj_id}, {"$set": {"estado": "Pendiente"}})
    
    return jsonify({"mensaje": "Solicitud enviada correctamente"}), 201

@app.route('/api/exchanges', methods=['GET'])
@token_required
def get_exchanges(current_user):
    """Obtiene las solicitudes enviadas y recibidas del usuario"""
    # Recibidas: El usuario actual es el propietario del libro
    recibidas_cursor = intercambios_coleccion.find({"propietario_id": current_user["_id"]})
    # Enviadas: El usuario actual es el solicitante
    enviadas_cursor = intercambios_coleccion.find({"solicitante_id": current_user["_id"]})
    
    def map_exchange(ex, es_recibida):
        libro = libros_coleccion.find_one({"_id": ex["libro_solicitado_id"]})
        
        # Buscar datos del otro usuario
        otro_usuario_id = ex["solicitante_id"] if es_recibida else ex["propietario_id"]
        otro_usuario = usuarios_coleccion.find_one({"_id": otro_usuario_id})
        nombre_otro = otro_usuario["nombre_usuario"] if otro_usuario else "Usuario Eliminado"
        
        return {
            "id": str(ex["_id"]),
            "libro_id": str(ex["libro_solicitado_id"]),
            "titulo_libro": libro["titulo"] if libro else "Libro Eliminado",
            "otro_usuario": nombre_otro,
            "estado": ex.get("estado_intercambio", "Solicitado"),
            "punto_encuentro": ex.get("punto_encuentro", ""),
            "fecha": ex.get("fecha_solicitud").isoformat() if ex.get("fecha_solicitud") else None
        }
        
    recibidas = [map_exchange(ex, True) for ex in recibidas_cursor]
    enviadas = [map_exchange(ex, False) for ex in enviadas_cursor]
    
    return jsonify({
        "recibidas": recibidas,
        "enviadas": enviadas
    }), 200

@app.route('/api/exchanges/<exchange_id>', methods=['PUT'])
@token_required
def update_exchange(current_user, exchange_id):
    """Actualiza el estado de un intercambio (Aceptar, Rechazar, Completar)"""
    data = request.get_json()
    nuevo_estado = data.get("estado")
    punto_encuentro = data.get("punto_encuentro", "")
    
    if nuevo_estado not in ["Aceptado", "Rechazado", "Completado"]:
        return jsonify({"mensaje": "Estado inválido"}), 400
        
    try:
        obj_id = ObjectId(exchange_id)
    except:
        return jsonify({"mensaje": "ID inválido"}), 400
        
    ex = intercambios_coleccion.find_one({"_id": obj_id})
    if not ex:
        return jsonify({"mensaje": "Intercambio no encontrado"}), 404
        
    es_propietario = ex["propietario_id"] == current_user["_id"]
    es_solicitante = ex["solicitante_id"] == current_user["_id"]
    
    if not (es_propietario or es_solicitante):
        return jsonify({"mensaje": "No tienes permiso"}), 403
        
    # Validaciones de permisos por estado
    if nuevo_estado in ["Aceptado", "Rechazado"] and not es_propietario:
        return jsonify({"mensaje": "Solo el propietario puede aceptar o rechazar"}), 403
        
    update_fields = {"estado_intercambio": nuevo_estado}
    if nuevo_estado == "Aceptado" and punto_encuentro:
        update_fields["punto_encuentro"] = punto_encuentro
        
    intercambios_coleccion.update_one({"_id": obj_id}, {"$set": update_fields})
    
    # Actualizar estado del libro según corresponda
    if nuevo_estado == "Rechazado":
        libros_coleccion.update_one({"_id": ex["libro_solicitado_id"]}, {"$set": {"estado": "Disponible"}})
    elif nuevo_estado == "Completado":
        libros_coleccion.update_one({"_id": ex["libro_solicitado_id"]}, {"$set": {"estado": "Intercambiado"}})
        
    return jsonify({"mensaje": f"Intercambio {nuevo_estado.lower()} correctamente"}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5500)