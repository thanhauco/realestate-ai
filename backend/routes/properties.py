from datetime import datetime, date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func

from models.database import get_db, Property

router = APIRouter(prefix="/api/properties", tags=["properties"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class PropertyCreate(BaseModel):
    address: str
    city: str
    state: str
    zip_code: str
    price: float
    bedrooms: int = 0
    bathrooms: float = 0
    sqft: int = 0
    lot_size: float = 0
    year_built: int = 0
    property_type: str = "single_family"
    status: str = "active"
    description: str = ""
    features: list[str] = []
    images: list[str] = []
    mls_number: Optional[str] = None
    listed_date: Optional[date] = None
    agent_notes: str = ""


class PropertyUpdate(BaseModel):
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    price: Optional[float] = None
    bedrooms: Optional[int] = None
    bathrooms: Optional[float] = None
    sqft: Optional[int] = None
    lot_size: Optional[float] = None
    year_built: Optional[int] = None
    property_type: Optional[str] = None
    status: Optional[str] = None
    description: Optional[str] = None
    features: Optional[list[str]] = None
    images: Optional[list[str]] = None
    mls_number: Optional[str] = None
    listed_date: Optional[date] = None
    agent_notes: Optional[str] = None


class PropertyOut(BaseModel):
    id: int
    address: str
    city: str
    state: str
    zip_code: str
    price: float
    bedrooms: int
    bathrooms: float
    sqft: int
    lot_size: float
    year_built: int
    property_type: str
    status: str
    description: str
    features: list
    images: list
    mls_number: Optional[str]
    listed_date: Optional[date]
    agent_notes: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PropertyStats(BaseModel):
    total: int
    active: int
    pending: int
    sold: int
    withdrawn: int
    avg_price: float
    median_price: float
    avg_sqft: float
    avg_price_per_sqft: float
    by_type: dict[str, int]
    by_city: dict[str, int]


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/stats", response_model=PropertyStats)
async def property_stats(db: Session = Depends(get_db)):
    props = db.query(Property).all()
    if not props:
        return PropertyStats(
            total=0, active=0, pending=0, sold=0, withdrawn=0,
            avg_price=0, median_price=0, avg_sqft=0, avg_price_per_sqft=0,
            by_type={}, by_city={},
        )

    prices = sorted(p.price for p in props)
    sqft_list = [p.sqft for p in props if p.sqft > 0]
    by_type: dict[str, int] = {}
    by_city: dict[str, int] = {}
    status_counts = {"active": 0, "pending": 0, "sold": 0, "withdrawn": 0}

    for p in props:
        by_type[p.property_type] = by_type.get(p.property_type, 0) + 1
        by_city[p.city] = by_city.get(p.city, 0) + 1
        if p.status in status_counts:
            status_counts[p.status] += 1

    return PropertyStats(
        total=len(props),
        **status_counts,
        avg_price=sum(prices) / len(prices),
        median_price=prices[len(prices) // 2],
        avg_sqft=sum(sqft_list) / len(sqft_list) if sqft_list else 0,
        avg_price_per_sqft=(
            sum(p.price / p.sqft for p in props if p.sqft > 0) / len(sqft_list)
            if sqft_list else 0
        ),
        by_type=by_type,
        by_city=by_city,
    )


@router.get("", response_model=list[PropertyOut])
async def list_properties(
    city: Optional[str] = None,
    state: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    bedrooms_min: Optional[int] = None,
    bathrooms_min: Optional[float] = None,
    property_type: Optional[str] = None,
    status: Optional[str] = None,
    sqft_min: Optional[int] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Property)
    if city:
        q = q.filter(Property.city.ilike(f"%{city}%"))
    if state:
        q = q.filter(Property.state == state.upper())
    if min_price is not None:
        q = q.filter(Property.price >= min_price)
    if max_price is not None:
        q = q.filter(Property.price <= max_price)
    if bedrooms_min is not None:
        q = q.filter(Property.bedrooms >= bedrooms_min)
    if bathrooms_min is not None:
        q = q.filter(Property.bathrooms >= bathrooms_min)
    if property_type:
        q = q.filter(Property.property_type == property_type)
    if status:
        q = q.filter(Property.status == status)
    if sqft_min is not None:
        q = q.filter(Property.sqft >= sqft_min)
    return q.order_by(Property.price.asc()).all()


@router.get("/{property_id}", response_model=PropertyOut)
async def get_property(property_id: int, db: Session = Depends(get_db)):
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    return prop


@router.post("", response_model=PropertyOut, status_code=201)
async def create_property(req: PropertyCreate, db: Session = Depends(get_db)):
    prop = Property(**req.model_dump())
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return prop


@router.put("/{property_id}", response_model=PropertyOut)
async def update_property(property_id: int, req: PropertyUpdate, db: Session = Depends(get_db)):
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(prop, field, value)
    prop.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(prop)
    return prop


@router.delete("/{property_id}", status_code=204)
async def delete_property(property_id: int, db: Session = Depends(get_db)):
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    db.delete(prop)
    db.commit()
