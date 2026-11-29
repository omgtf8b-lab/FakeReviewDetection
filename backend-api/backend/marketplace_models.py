"""Marketplace entities use the application's existing Base and database."""
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.sql import func
from database import Base


class MarketShop(Base):
    __tablename__ = 'marketplace_shops'
    id = Column(String(100), primary_key=True)
    name = Column(String(160), nullable=False)
    category = Column(String(100), nullable=False)
    city = Column(String(100), nullable=False, default='')
    email = Column(String(255), nullable=False, default='')
    description = Column(Text, nullable=False, default='')
    owner_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    status = Column(String(20), nullable=False, default='active')
    data_kind = Column(String(40), nullable=False, default='user_supplied_unverified')


class MarketProduct(Base):
    __tablename__ = 'marketplace_products'
    id = Column(String(100), primary_key=True)
    shop_id = Column(String(100), ForeignKey('marketplace_shops.id'), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False, index=True)
    price = Column(Float, nullable=False)
    stock = Column(Integer, nullable=False, default=0)
    sold = Column(Integer, nullable=False, default=0)
    bestseller = Column(Boolean, nullable=False, default=False)
    description = Column(Text, nullable=False, default='')
    art = Column(String(40), nullable=False, default='appliance')
    image = Column(String(1500), nullable=False, default='')
    status = Column(String(20), nullable=False, default='active')
    data_kind = Column(String(40), nullable=False, default='user_supplied_unverified')


class MarketReview(Base):
    __tablename__ = 'marketplace_reviews'
    __table_args__ = (Index('ix_market_review_product_status', 'product_id', 'status'),)
    id = Column(String(150), primary_key=True)
    product_id = Column(String(100), ForeignKey('marketplace_products.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True, index=True)
    author = Column(String(100), nullable=False)
    content = Column(Text, nullable=False)
    rating = Column(Integer, nullable=False)
    source = Column(String(40), nullable=False)
    data_kind = Column(String(40), nullable=False)
    status = Column(String(20), nullable=False, default='pending')
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
