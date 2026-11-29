"""Add Marketplace tables and synthetic catalog, without overwriting existing rows.

Usage: python scripts/seed_marketplace.py catalog.json
Take a PostgreSQL backup before running this explicit, one-time operation.
"""
from pathlib import Path
from datetime import datetime,timezone
import json
import os
import secrets
import sys

root=Path(__file__).resolve().parents[1]
catalog=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
if catalog is None:raise SystemExit('Pass the exported catalog JSON path.')
backend=root/'backend-api/backend'
sys.path.insert(0,str(backend));os.chdir(backend)
from dotenv import load_dotenv
load_dotenv(backend/'.env')
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
import models
import marketplace_models as m
from extended_models import Profile
from auth import hash_password
url=os.environ.get('DATABASE_URL','')
if not url.startswith(('postgresql://','postgresql+psycopg2://')):raise SystemExit('Configure the existing PostgreSQL DATABASE_URL first.')
data=json.loads(catalog.read_text(encoding='utf-8-sig'))
engine=create_engine(url)
with engine.begin() as connection:
    connection.exec_driver_sql('SELECT pg_advisory_xact_lock(743205191)')
    for table in (m.MarketShop.__table__,m.MarketProduct.__table__,m.MarketReview.__table__):table.create(connection,checkfirst=True)
    with Session(bind=connection) as db:
        owners={}
        for user in data['users']:
            row=db.query(models.User).filter_by(email=user['email']).first()
            if row is None:
                row=models.User(email=user['email'],password_hash=hash_password(secrets.token_urlsafe(32)),role='seller')
                db.add(row);db.flush();db.add(Profile(user_id=row.id,display_name=user['name']))
            owners[user['id']]=row.id
        db.flush()
        shops=[{**{k:row[k] for k in ('id','name','category','city','email','description','status','data_kind')},'owner_id':owners[row['ownerId']]} for row in data['shops']]
        connection.execute(insert(m.MarketShop).on_conflict_do_nothing(index_elements=['id']),shops)
        products=[{**{k:row[k] for k in ('id','name','category','price','stock','sold','bestseller','description','art','status','data_kind')},'shop_id':row['shopId'],'image':''} for row in data['products']]
        connection.execute(insert(m.MarketProduct).on_conflict_do_nothing(index_elements=['id']),products)
        for start in range(0,len(data['reviews']),1500):
            rows=[dict(id=row['id'],product_id=row['productId'],user_id=None,author=row['author'],content=row['content'],rating=row['rating'],source=row['source'],data_kind=row['data_kind'],status=row['status'],created_at=datetime.fromisoformat(row['date']).replace(tzinfo=timezone.utc)) for row in data['reviews'][start:start+1500]]
            connection.execute(insert(m.MarketReview).on_conflict_do_nothing(index_elements=['id']),rows)
print('Marketplace catalog committed. Existing rows were preserved. Owner accounts require Admin-assigned passwords.')
