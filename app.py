import os
import hmac
from flask import Flask, session, request, redirect, url_for, render_template, flash
from config import get_secret_key, RESOURCE_DIR, APP_PASSWORD, DEMO_SEED
from db import init_db
from routes import main


def create_app():
    app = Flask(
        __name__,
        template_folder=os.path.join(RESOURCE_DIR, 'templates'),
        static_folder=os.path.join(RESOURCE_DIR, 'static'),
    )
    app.secret_key = get_secret_key()
    app.register_blueprint(main)

    # Usa Bootstrap local (static/vendor) se existir; senão cai para a CDN.
    vendor_ok = os.path.exists(
        os.path.join(RESOURCE_DIR, 'static', 'vendor', 'bootstrap.min.css')
    )

    @app.context_processor
    def inject_vendor():
        return {'vendor_local': vendor_ok}

    # ---- Senha de acesso (só ativa se APP_PASSWORD estiver definida) ----
    @app.context_processor
    def inject_auth():
        return {'auth_ativa': bool(APP_PASSWORD)}

    @app.before_request
    def exigir_login():
        if not APP_PASSWORD:
            return None
        if request.endpoint in ('login', 'logout', 'static', 'health'):
            return None
        if not session.get('autenticado'):
            return redirect(url_for('login', next=request.full_path.rstrip('?')))
        return None

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            senha = request.form.get('senha', '')
            if hmac.compare_digest(senha.encode(), APP_PASSWORD.encode()):
                session['autenticado'] = True
                session.permanent = True
                destino = request.args.get('next', '')
                if not destino.startswith('/') or destino.startswith('//'):
                    destino = url_for('main.dashboard')
                return redirect(destino)
            flash('Senha incorreta.', 'danger')
        return render_template('login.html')

    @app.route('/sair')
    def logout():
        session.clear()
        return redirect(url_for('login'))

    @app.route('/health')
    def health():
        return 'ok'

    init_db()
    if DEMO_SEED:
        from seed import carregar_demo
        carregar_demo()
    return app


app = create_app()

if __name__ == '__main__':
    # Apenas para desenvolvimento. Para uso diário, rode run.py.
    app.run(debug=True)
