"""Tests the PG runner route hook on isolated SQLite; NOT PostgreSQL runtime acceptance."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import models,database
from database import Base
from routers import product_links
from config import settings
from scripts.pg_collection_preflight import verify_api_replay


def test_dev_api_hook_multibatch_replay_and_restores_runtime_dependencies():
    engine=create_engine('sqlite://',poolclass=StaticPool,connect_args={'check_same_thread':False});Base.metadata.create_all(engine)
    factory=sessionmaker(bind=engine)
    with factory() as db:
        db.add(models.User(id=1,email='only-test@example.test',password_hash='not-a-login-password',role='buyer'));db.commit()
    db_factory=database.SessionLocal;job_factory=product_links.SessionLocal;auto=settings.auto_create_tables
    try:
        checks=verify_api_replay(factory)
        assert len(checks)==6 and all(checks.values())
        assert database.SessionLocal is db_factory and product_links.SessionLocal is job_factory
        assert settings.auto_create_tables==auto
    finally:engine.dispose()
