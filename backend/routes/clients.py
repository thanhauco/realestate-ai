from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from models.database import get_db, Client, Property

router = APIRouter(prefix="/api/clients", tags=["clients"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class ClientCreate(BaseModel):
    first_name: str
    last_name: str
    email: str
    phone: str = ""
    client_type: str = "buyer"
    budget_min: Optional[float] = None
    budget_max: Optional[float] = None
    preferred_locations: list[str] = []
    preferred_property_types: list[str] = []
    bedrooms_min: Optional[int] = None
    bathrooms_min: Optional[float] = None
    sqft_min: Optional[int] = None
    notes: str = ""
    status: str = "active"


class ClientUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    client_type: Optional[str] = None
    budget_min: Optional[float] = None
    budget_max: Optional[float] = None
    preferred_locations: Optional[list[str]] = None
    preferred_property_types: Optional[list[str]] = None
    bedrooms_min: Optional[int] = None
    bathrooms_min: Optional[float] = None
    sqft_min: Optional[int] = None
    notes: Optional[str] = None
    status: Optional[str] = None


class ClientOut(BaseModel):
    id: int
    first_name: str
    last_name: str
    email: str
    phone: str
    client_type: str
    budget_min: Optional[float]
    budget_max: Optional[float]
    preferred_locations: list
    preferred_property_types: list
    bedrooms_min: Optional[int]
    bathrooms_min: Optional[float]
    sqft_min: Optional[int]
    notes: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PropertyMatchOut(BaseModel):
    id: int
    address: str
    city: str
    state: str
    price: float
    bedrooms: int
    bathrooms: float
    sqft: int
    property_type: str
    status: str
    match_score: float

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("", response_model=list[ClientOut])
async def list_clients(
    status: Optional[str] = None,
    client_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Client)
    if status:
        q = q.filter(Client.status == status)
    if client_type:
        q = q.filter(Client.client_type == client_type)
    return q.order_by(Client.last_name).all()


@router.get("/{client_id}", response_model=ClientOut)
async def get_client(client_id: int, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


@router.post("", response_model=ClientOut, status_code=201)
async def create_client(req: ClientCreate, db: Session = Depends(get_db)):
    existing = db.query(Client).filter(Client.email == req.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Client with this email already exists")
    client = Client(**req.model_dump())
    db.add(client)
    db.commit()
    db.refresh(client)
    return client


@router.put("/{client_id}", response_model=ClientOut)
async def update_client(client_id: int, req: ClientUpdate, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(client, field, value)
    client.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(client)
    return client


@router.get("/{client_id}/matches", response_model=list[PropertyMatchOut])
async def get_client_matches(client_id: int, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    q = db.query(Property).filter(Property.status == "active")
    if client.budget_min:
        q = q.filter(Property.price >= client.budget_min)
    if client.budget_max:
        q = q.filter(Property.price <= client.budget_max)
    if client.bedrooms_min:
        q = q.filter(Property.bedrooms >= client.bedrooms_min)
    if client.bathrooms_min:
        q = q.filter(Property.bathrooms >= client.bathrooms_min)
    if client.sqft_min:
        q = q.filter(Property.sqft >= client.sqft_min)

    properties = q.all()

    # Score matches
    results = []
    for p in properties:
        score = 50.0  # base score for meeting hard filters

        if client.preferred_locations and p.city in client.preferred_locations:
            score += 25.0
        if client.preferred_property_types and p.property_type in client.preferred_property_types:
            score += 15.0
        if client.budget_max and client.budget_min:
            mid = (client.budget_max + client.budget_min) / 2
            price_diff_pct = abs(p.price - mid) / mid
            score += max(0, 10 * (1 - price_diff_pct))

        results.append(
            PropertyMatchOut(
                id=p.id,
                address=p.address,
                city=p.city,
                state=p.state,
                price=p.price,
                bedrooms=p.bedrooms,
                bathrooms=p.bathrooms,
                sqft=p.sqft,
                property_type=p.property_type,
                status=p.status,
                match_score=round(min(score, 100), 1),
            )
        )

    results.sort(key=lambda x: x.match_score, reverse=True)
    return results
