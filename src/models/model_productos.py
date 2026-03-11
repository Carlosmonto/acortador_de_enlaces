from src.config.mysql_connection import get_mysql_connection
from pymysql.err import MySQLError
from src.models.model_imagenes import ImagenProducto


class ProductosModel:

    @staticmethod
    def obtener_productos():

        conexion = get_mysql_connection()

        try:
            cursor = conexion.cursor()

            query = """
            SELECT p.idproducto AS id,
                   p.producto,
                   p.marcar AS marca,
                   p.precio,
                     p.idcategoria,
                   c.categoria AS categoria,
                   NULL AS imagen
            FROM producto p
            INNER JOIN categoria c ON p.idcategoria = c.idcategoria
            ORDER BY p.idproducto
            """

            cursor.execute(query)
            productos = cursor.fetchall()
            imagenes = ImagenProducto.obtener_imagenes_por_producto()

            for producto in productos:
                producto["imagen"] = imagenes.get(producto["id"])

            return productos
        except MySQLError:
            return []
        finally:
            conexion.close()


    @staticmethod
    def obtener_producto_por_id(idproducto):

        conexion = get_mysql_connection()

        try:
            cursor = conexion.cursor()

            query = """
            SELECT p.idproducto AS id,
                   p.producto,
                   p.marcar AS marca,
                   p.precio,
                   p.idcategoria,
                   c.categoria AS categoria,
                   NULL AS imagen
            FROM producto p
            INNER JOIN categoria c ON p.idcategoria = c.idcategoria
            WHERE p.idproducto = %s
            """

            cursor.execute(query, (idproducto,))
            producto = cursor.fetchone()

            if producto:
                imagenes = ImagenProducto.obtener_imagenes_por_producto()
                producto["imagen"] = imagenes.get(producto["id"])

            return producto
        except MySQLError:
            return None
        finally:
            conexion.close()


    @staticmethod
    def guardar_producto(request):

        producto = request.form['producto']
        marca = request.form['marca']
        precio = request.form['precio']
        categoria = request.form['categoria']
        imagen = request.form.get('imagen', '').strip()

        conexion = get_mysql_connection()

        try:
            cursor = conexion.cursor()

            query = """
            INSERT INTO producto (producto, marcar, precio, idcategoria)
            VALUES (%s, %s, %s, %s)
            """

            cursor.execute(query, (producto, marca, precio, categoria))
            idproducto = cursor.lastrowid
            conexion.commit()

            ImagenProducto.guardar_imagen_producto(
                idproducto=idproducto,
                producto=producto,
                marca=marca,
                precio=precio,
                idcategoria=categoria,
                imagen=imagen,
            )
        finally:
            conexion.close()


    @staticmethod
    def actualizar_producto(idproducto, request):

        producto = request.form['producto']
        marca = request.form['marca']
        precio = request.form['precio']
        categoria = request.form['categoria']
        imagen = request.form.get('imagen', '').strip()

        conexion = get_mysql_connection()

        try:
            cursor = conexion.cursor()

            query = """
            UPDATE producto
            SET producto = %s,
                marcar = %s,
                precio = %s,
                idcategoria = %s
            WHERE idproducto = %s
            """

            cursor.execute(query, (producto, marca, precio, categoria, idproducto))
            conexion.commit()

            ImagenProducto.guardar_imagen_producto(
                idproducto=idproducto,
                producto=producto,
                marca=marca,
                precio=precio,
                idcategoria=categoria,
                imagen=imagen,
            )
        finally:
            conexion.close()


    @staticmethod
    def eliminar_producto(idproducto):

        conexion = get_mysql_connection()

        try:
            cursor = conexion.cursor()
            cursor.execute("DELETE FROM producto WHERE idproducto = %s", (idproducto,))
            conexion.commit()
            ImagenProducto.eliminar_imagen_producto(idproducto)
        finally:
            conexion.close()