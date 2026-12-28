from flask import Flask

from config import Config
from database.db import initialize_database
from routes.alerts import alerts_bp
from routes.dashboard import dashboard_bp
from routes.hosts import hosts_bp
from routes.metrics import metrics_bp
from routes.reports import reports_bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    mongo_client, mongo_database, mongo_status = initialize_database(
        app.config["MONGO_URI"],
        app.config["MONGO_DATABASE"],
    )
    app.extensions["mongo_client"] = mongo_client
    app.extensions["mongo_database"] = mongo_database
    app.extensions["mongo_status"] = mongo_status

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(hosts_bp)
    app.register_blueprint(metrics_bp)
    app.register_blueprint(alerts_bp)
    app.register_blueprint(reports_bp)

    @app.errorhandler(404)
    def not_found(error):
        return {"error": "Resource not found."}, 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return {"error": "Method not allowed."}, 405

    @app.errorhandler(500)
    def internal_error(error):
        app.logger.exception("Unhandled server error")
        return {"error": "Internal server error."}, 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host=app.config["HOST"],
        port=app.config["PORT"],
        debug=app.config["DEBUG"],
    )
