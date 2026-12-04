
import os

from flask import Flask, render_template


def create_app(test_config=None):
    """Cria e configura a aplicação Adega Samurai."""

    app = Flask(__name__)

    # Configurações de segurança
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        DEBUG=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )

    # Permite configurações específicas para testes
    if test_config is not None:
        app.config.update(test_config)

    @app.get("/")
    def inicio():
        """Exibe a página inicial do sistema."""
        return render_template("index.html")

    return app


app = create_app()


if __name__ == "__main__":
    if not app.config["SECRET_KEY"]:
        raise RuntimeError(
            "Configure a variável de ambiente SECRET_KEY."
        )

    app.run(debug=False)
