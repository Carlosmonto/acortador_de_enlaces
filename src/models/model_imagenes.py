from src.config.mongo_connection import get_mongo_connection
from datetime import datetime
from pymongo.errors import PyMongoError


class ImagenProducto:

  @staticmethod
  def _filtro_producto(idproducto):
    return {
      "$or": [
        {"idproducto": int(idproducto)},
        {"producto_id": int(idproducto)},
      ]
    }

  @staticmethod
  def obtener_imagenes_por_producto():
    try:
      db = get_mongo_connection()
      documentos = db.producto.find(
        {},
        {
          "_id": 0,
          "idproducto": 1,
          "producto_id": 1,
          "imagen": 1,
          "url": 1,
        },
      )

      imagenes = {}

      for documento in documentos:
        producto_id = documento.get("idproducto") or documento.get("producto_id")
        imagen = documento.get("imagen") or documento.get("url")

        if producto_id and imagen:
          imagenes[int(producto_id)] = imagen

      return imagenes
    except PyMongoError:
      return {}

  @staticmethod
  def guardar_imagen_producto(idproducto, producto, marca, precio, idcategoria, imagen):
    if not imagen:
      ImagenProducto.eliminar_imagen_producto(idproducto)
      return

    try:
      db = get_mongo_connection()

      db.producto.update_one(
        ImagenProducto._filtro_producto(idproducto),
        {
          "$set": {
            "idproducto": int(idproducto),
            "producto_id": int(idproducto),
            "producto": producto,
            "marca": marca,
            "precio": float(precio),
            "idcategoria": int(idcategoria),
            "imagen": imagen,
            "url": imagen,
            "fecha_subida": datetime.utcnow(),
          }
        },
        upsert=True,
      )
    except PyMongoError:
      return

  @staticmethod
  def eliminar_imagen_producto(idproducto):
    try:
      db = get_mongo_connection()
      db.producto.delete_many(ImagenProducto._filtro_producto(idproducto))
    except PyMongoError:
      return

  @staticmethod
  def leer_imagenes():
    try:
      db = get_mongo_connection()
      imagenes = list(
        db.producto.aggregate(
          [
            {
              "$project": {
                "_id": 0,
                "producto": 1,
                "url": {"$ifNull": ["$url", "$imagen"]},
              }
            }
          ]
        )
      )
      return imagenes
    except PyMongoError:
      return []