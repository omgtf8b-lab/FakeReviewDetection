"""SQLite on a fresh test file; separate from PostgreSQL acceptance."""
import pytest
from sqlalchemy import create_engine,event,select,func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError
import models,extended_models as ex
from database import Base
from services.review_repository import save_collection,load_collection

def test_file_persistence_missing_ids_unique_rollback_fk_checksum(tmp_path):
    path=tmp_path/'isolated.sqlite'
    def open_engine():
        e=create_engine('sqlite:///'+path.as_posix())
        @event.listens_for(e,'connect')
        def fk(c,_):c.execute('PRAGMA foreign_keys=ON')
        return e
    e=open_engine();Base.metadata.create_all(e);factory=sessionmaker(bind=e)
    data={'platform':'shopee','url':'https://shopee.vn/product/1/2','source':'synthetic_test','reviews':[{'source_review_id':'a','text':'SYNTHETIC A'},{'source_review_id':'a','text':'SYNTHETIC A'},{'source_review_id':None,'text':'SYNTHETIC same'},{'source_review_id':None,'text':'SYNTHETIC same'}]}
    with factory() as db:
        db.add(models.User(id=1,email='synthetic@example.test',password_hash='not-a-password',role='buyer'));db.commit()
        snap=save_collection(db,1,data);db.commit();sid=snap.id
        _,saved=load_collection(db,sid,1);assert len(saved['reviews'])==3
        assert sum(r['source_review_id'] is None for r in saved['reviews'])==2
        db.add(ex.CollectedReview(snapshot_id=sid,source_review_id=saved['reviews'][0]['id'],content='',payload='{}',sha256='0'*64))
        with pytest.raises(IntegrityError):db.commit()
        db.rollback();assert db.scalar(select(func.count()).select_from(ex.CollectedReview))==3
        save_collection(db,1,data);db.rollback();assert db.scalar(select(func.count()).select_from(ex.CollectionSnapshot))==1
        db.add(ex.CollectedReview(snapshot_id=-1,source_review_id='fk',content='',payload='{}',sha256='0'*64))
        with pytest.raises(IntegrityError):db.commit()
        db.rollback()
    e.dispose();e=open_engine()
    with sessionmaker(bind=e)() as db:
        _,restored=load_collection(db,sid,1);assert restored['reviews']==saved['reviews']
        row=db.query(ex.CollectedReview).filter_by(snapshot_id=sid).first();row.content='SYNTHETIC corrupted';db.commit()
        with pytest.raises(ValueError):load_collection(db,sid,1)
    e.dispose()
