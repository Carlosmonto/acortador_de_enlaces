from flask import render_template, request, redirect
from src.models.model_productos import ProductosModel
from src.models.model_categorias import CategoriasModel


def init_routes(app):

    @app.route('/productos')
    def productos():
        productos = ProductosModel.obtener_productos()
        return render_template("productos.html", productos=productos)


    @app.route('/crear_producto')
    def crear_producto():
        categorias = CategoriasModel.obtener_categorias()
        return render_template(
            "crear_producto.html",
            categorias=categorias,
            producto=None,
            form_action="/guardar_producto",
            titulo="Crear Producto",
            texto_boton="Guardar Producto"
        )


    @app.route('/guardar_producto', methods=['POST'])
    def guardar_producto():
        ProductosModel.guardar_producto(request)
        return redirect('/productos')


    @app.route('/editar_producto/<int:idproducto>')
    def editar_producto(idproducto):
        producto = ProductosModel.obtener_producto_por_id(idproducto)
        categorias = CategoriasModel.obtener_categorias()

        if not producto:
            return redirect('/productos')

        return render_template(
            "crear_producto.html",
            categorias=categorias,
            producto=producto,
            form_action=f"/actualizar_producto/{idproducto}",
            titulo="Editar Producto",
            texto_boton="Actualizar Producto"
        )


    @app.route('/actualizar_producto/<int:idproducto>', methods=['POST'])
    def actualizar_producto(idproducto):
        ProductosModel.actualizar_producto(idproducto, request)
        return redirect('/productos')


    @app.route('/eliminar_producto/<int:idproducto>', methods=['POST'])
    def eliminar_producto(idproducto):
        ProductosModel.eliminar_producto(idproducto)
        return redirect('/productos')


    @app.route('/categorias')
    def categorias():
        categorias = CategoriasModel.obtener_categorias()
        return render_template("categorias.html", categorias=categorias)


    @app.route('/crear_categoria')
    def crear_categoria():
        return render_template(
            "crear_categoria.html",
            categoria=None,
            form_action="/guardar_categoria",
            titulo="Crear Categoria",
            texto_boton="Guardar Categoria"
        )


    @app.route('/guardar_categoria', methods=['POST'])
    def guardar_categoria():
        CategoriasModel.guardar_categoria(request)
        return redirect('/categorias')


    @app.route('/editar_categoria/<int:idcategoria>')
    def editar_categoria(idcategoria):
        categoria = CategoriasModel.obtener_categoria_por_id(idcategoria)

        if not categoria:
            return redirect('/categorias')

        return render_template(
            "crear_categoria.html",
            categoria=categoria,
            form_action=f"/actualizar_categoria/{idcategoria}",
            titulo="Editar Categoria",
            texto_boton="Actualizar Categoria"
        )


    @app.route('/actualizar_categoria/<int:idcategoria>', methods=['POST'])
    def actualizar_categoria(idcategoria):
        CategoriasModel.actualizar_categoria(idcategoria, request)
        return redirect('/categorias')


    @app.route('/eliminar_categoria/<int:idcategoria>', methods=['POST'])
    def eliminar_categoria(idcategoria):
        CategoriasModel.eliminar_categoria(idcategoria)
        return redirect('/categorias')