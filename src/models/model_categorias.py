from src.config.mysql_connection import get_mysql_connection
from pymysql.err import MySQLError


class CategoriasModel:

    @staticmethod
    def obtener_categorias():

        conexion = get_mysql_connection()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                """
                SELECT c.idcategoria,
                       c.categoria,
                       c.descripcion,
                       COUNT(p.idproducto) AS total_productos
                FROM categoria c
                LEFT JOIN producto p ON p.idcategoria = c.idcategoria
                GROUP BY c.idcategoria, c.categoria, c.descripcion
                ORDER BY c.idcategoria
                """
            )
            return cursor.fetchall()
        except MySQLError:
            return []
        finally:
            conexion.close()


    @staticmethod
    def obtener_categoria_por_id(idcategoria):

        conexion = get_mysql_connection()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                "SELECT idcategoria, categoria, descripcion FROM categoria WHERE idcategoria = %s",
                (idcategoria,)
            )
            return cursor.fetchone()
        except MySQLError:
            return None
        finally:
            conexion.close()


    @staticmethod
    def guardar_categoria(request):

        categoria = request.form['categoria']
        descripcion = request.form.get('descripcion', '')

        conexion = get_mysql_connection()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                "INSERT INTO categoria (categoria, descripcion) VALUES (%s, %s)",
                (categoria, descripcion)
            )
            conexion.commit()
        finally:
            conexion.close()


    @staticmethod
    def actualizar_categoria(idcategoria, request):

        categoria = request.form['categoria']
        descripcion = request.form.get('descripcion', '')

        conexion = get_mysql_connection()

        try:
            cursor = conexion.cursor()
            cursor.execute(
                "UPDATE categoria SET categoria = %s, descripcion = %s WHERE idcategoria = %s",
                (categoria, descripcion, idcategoria)
            )
            conexion.commit()
        finally:
            conexion.close()


    @staticmethod
    def eliminar_categoria(idcategoria):

        conexion = get_mysql_connection()

        try:
            cursor = conexion.cursor()
            cursor.execute("DELETE FROM categoria WHERE idcategoria = %s", (idcategoria,))
            conexion.commit()
        except MySQLError:
            return False
        finally:
            conexion.close()

        return True