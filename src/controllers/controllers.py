from flask import jsonify, redirect, render_template, request, url_for
from src.models.model_links import LinksModel


def init_routes(app):

    @app.route('/home')
    def home():
        return render_template(
            "home.html",
            error=request.args.get('error', ''),
            success=request.args.get('success', ''),
        )


    @app.route('/links', methods=['POST'])
    def crear_link():
        payload = request.get_json(silent=True) if request.is_json else request.form

        original_url = (payload.get('original_url') or '').strip()
        image_url = (payload.get('image_url') or '').strip()
        descripcion = (payload.get('descripcion') or '').strip()

        result = LinksModel.create_link(original_url, image_url, descripcion)

        if not result['ok']:
            if request.is_json:
                return jsonify({'error': result['error']}), 400

            return redirect(url_for('home', error=result['error']))

        link = result['data']
        short_url = f"{request.host_url.rstrip('/')}/{link['short_code']}"

        if request.is_json:
            return (
                jsonify(
                    {
                        'id': link['id'],
                        'original_url': link['original_url'],
                        'image_url': link['image_url'],
                        'descripcion': link['descripcion'],
                        'short_code': link['short_code'],
                        'short_url': short_url,
                    }
                ),
                201,
            )

        return redirect(
            url_for(
                'home',
                success='Enlace guardado correctamente. Revisa la pestaña ENLACES para verlo.',
            )
        )


    @app.route('/links', methods=['GET'])
    def listar_links():
        links = LinksModel.list_links()

        wants_json = request.is_json or 'application/json' in request.headers.get('Accept', '')
        if wants_json:
            base_url = request.host_url.rstrip('/')
            payload = []

            for link in links:
                payload.append(
                    {
                        'id': link['id'],
                        'original_url': link['original_url'],
                        'image_url': link.get('image_url', ''),
                        'descripcion': link['descripcion'],
                        'short_code': link['short_code'],
                        'short_url': f"{base_url}/{link['short_code']}",
                        'created_at': str(link['created_at']),
                    }
                )

            return jsonify(payload), 200

        return render_template(
            'enlaces.html',
            links=links,
            base_url=request.host_url.rstrip('/'),
        )


    @app.route('/<short_code>')
    def redireccion_short_code(short_code):
        original_url = LinksModel.resolve_short_code(short_code)

        if not original_url:
            return redirect(url_for('home', error='El codigo corto no existe.'))

        return redirect(original_url)