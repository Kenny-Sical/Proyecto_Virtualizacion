// Nos conectamos a la base de datos definida en las variables de entorno
db = db.getSiblingDB(process.env.MONGO_DB_NAME || "mi_base_datos");

// 1. Colección: usuarios
db.createCollection("usuarios", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["nombre_usuario", "email", "password_hash", "fecha_registro"],
      properties: {
        nombre_usuario: {
          bsonType: "string",
          description: "Requerido y debe ser string",
        },
        email: {
          bsonType: "string",
          description: "Requerido y debe ser string",
        },
        password_hash: {
          bsonType: "string",
          description: "Requerido y debe ser string",
        },
        fecha_registro: { bsonType: "date" },
      },
    },
  },
});
// Índices para garantizar que el email y usuario sean únicos
db.usuarios.createIndex({ email: 1 }, { unique: true });
db.usuarios.createIndex({ nombre_usuario: 1 }, { unique: true });

// 2. Colección: libros
db.createCollection("libros", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["usuario_id", "titulo", "autor", "fecha_publicacion"],
      properties: {
        usuario_id: {
          bsonType: "objectId",
          description: "Referencia (FK) al usuario dueño",
        },
        titulo: { bsonType: "string" },
        autor: { bsonType: "string" },
        condicion: { bsonType: "string" },
        estado: {
          bsonType: "string",
          enum: ["Disponible", "Pendiente", "Intercambiado"],
          description: "Solo permite estos 3 valores",
        },
        fecha_publicacion: { bsonType: "date" },
      },
    },
  },
});

// 3. Colección: intercambios
db.createCollection("intercambios", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: [
        "solicitante_id",
        "propietario_id",
        "libro_solicitado_id",
        "estado_intercambio",
        "fecha_solicitud",
      ],
      properties: {
        solicitante_id: {
          bsonType: "objectId",
          description: "FK Quien pide el libro",
        },
        propietario_id: {
          bsonType: "objectId",
          description: "FK Quien recibe la solicitud",
        },
        libro_solicitado_id: {
          bsonType: "objectId",
          description: "FK El libro deseado",
        },
        estado_intercambio: {
          bsonType: "string",
          enum: ["Solicitado", "Aceptado", "Rechazado", "Completado"],
        },
        punto_encuentro: { bsonType: "string" },
        fecha_solicitud: { bsonType: "date" },
      },
    },
  },
});

print("¡Base de datos y colecciones creadas con éxito!");
