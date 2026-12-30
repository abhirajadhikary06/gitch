"""Alembic environment — run: alembic revision --autogenerate -m 'init' && alembic upgrade head"""
from logging.config import fileConfig
from alembic import context
from app.extensions import db
from app import create_app
from app.models import *  # noqa

config = context.config
app = create_app()
config.set_main_option("sqlalchemy.url", app.config["SQLALCHEMY_DATABASE_URI"])

with app.app_context():
    target_metadata = db.metadata
    if context.is_offline_mode():
        context.configure(url=config.get_main_option("sqlalchemy.url"), target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    else:
        with db.engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
