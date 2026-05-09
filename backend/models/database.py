from datetime import datetime, date
from typing import Generator

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    Text,
    DateTime,
    ForeignKey,
    JSON,
    Date,
    inspect,
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

from config import DATABASE_URL

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class Property(Base):
    __tablename__ = "properties"

    id = Column(Integer, primary_key=True, index=True)
    address = Column(String(255), nullable=False)
    city = Column(String(100), nullable=False)
    state = Column(String(2), nullable=False)
    zip_code = Column(String(10), nullable=False)
    price = Column(Float, nullable=False)
    bedrooms = Column(Integer, default=0)
    bathrooms = Column(Float, default=0)
    sqft = Column(Integer, default=0)
    lot_size = Column(Float, default=0)
    year_built = Column(Integer, default=0)
    property_type = Column(String(20), default="single_family")
    status = Column(String(20), default="active")
    description = Column(Text, default="")
    features = Column(JSON, default=list)
    images = Column(JSON, default=list)
    mls_number = Column(String(20), unique=True, nullable=True)
    listed_date = Column(Date, nullable=True)
    agent_notes = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    phone = Column(String(20), default="")
    client_type = Column(String(10), default="buyer")
    budget_min = Column(Float, nullable=True)
    budget_max = Column(Float, nullable=True)
    preferred_locations = Column(JSON, default=list)
    preferred_property_types = Column(JSON, default=list)
    bedrooms_min = Column(Integer, nullable=True)
    bathrooms_min = Column(Float, nullable=True)
    sqft_min = Column(Integer, nullable=True)
    notes = Column(Text, default="")
    status = Column(String(20), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    conversations = relationship("Conversation", back_populates="client")


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)
    title = Column(String(255), default="New Conversation")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    client = relationship("Client", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", order_by="Message.created_at")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    agent_used = Column(String(50), nullable=True)
    metadata_ = Column("metadata_", JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="messages")


# ---------------------------------------------------------------------------
# Seed data
# ---------------------------------------------------------------------------

SEED_PROPERTIES = [
    {
        "address": "742 Evergreen Terrace",
        "city": "Austin",
        "state": "TX",
        "zip_code": "78701",
        "price": 485000,
        "bedrooms": 4,
        "bathrooms": 2.5,
        "sqft": 2400,
        "lot_size": 0.28,
        "year_built": 2015,
        "property_type": "single_family",
        "status": "active",
        "description": "Stunning modern home in the heart of Austin with an open-concept layout, chef's kitchen with quartz countertops, and a spacious backyard with mature trees.",
        "features": ["hardwood floors", "smart home", "solar panels", "covered patio", "2-car garage"],
        "images": [],
        "mls_number": "MLS-100001",
        "listed_date": date(2026, 3, 15),
        "agent_notes": "Motivated seller, open to offers.",
    },
    {
        "address": "1200 Lakeshore Blvd, Unit 4B",
        "city": "Chicago",
        "state": "IL",
        "zip_code": "60611",
        "price": 625000,
        "bedrooms": 2,
        "bathrooms": 2,
        "sqft": 1450,
        "lot_size": 0,
        "year_built": 2008,
        "property_type": "condo",
        "status": "active",
        "description": "Luxury lakefront condo with floor-to-ceiling windows offering breathtaking views of Lake Michigan. Doorman building with full amenities.",
        "features": ["lake view", "doorman", "fitness center", "rooftop deck", "in-unit laundry"],
        "images": [],
        "mls_number": "MLS-100002",
        "listed_date": date(2026, 4, 1),
        "agent_notes": "HOA includes all utilities except electric.",
    },
    {
        "address": "5678 Magnolia Drive",
        "city": "Nashville",
        "state": "TN",
        "zip_code": "37215",
        "price": 875000,
        "bedrooms": 5,
        "bathrooms": 3.5,
        "sqft": 3800,
        "lot_size": 0.45,
        "year_built": 2020,
        "property_type": "single_family",
        "status": "active",
        "description": "Exquisite new-construction home in sought-after Green Hills. Features a grand foyer, gourmet kitchen, primary suite with spa bath, and a finished basement.",
        "features": ["new construction", "home theater", "wine cellar", "heated floors", "3-car garage"],
        "images": [],
        "mls_number": "MLS-100003",
        "listed_date": date(2026, 2, 20),
        "agent_notes": "Builder willing to customize finishes for buyer.",
    },
    {
        "address": "333 Palm Avenue",
        "city": "Miami",
        "state": "FL",
        "zip_code": "33139",
        "price": 1250000,
        "bedrooms": 3,
        "bathrooms": 3,
        "sqft": 2100,
        "lot_size": 0.15,
        "year_built": 2018,
        "property_type": "townhouse",
        "status": "active",
        "description": "Sleek tri-level townhome steps from South Beach. Private rooftop terrace with ocean views, impact windows throughout, and a 2-car attached garage.",
        "features": ["ocean views", "rooftop terrace", "impact windows", "elevator", "private pool"],
        "images": [],
        "mls_number": "MLS-100004",
        "listed_date": date(2026, 4, 10),
        "agent_notes": "Short-term rental income potential.",
    },
    {
        "address": "890 Elm Street",
        "city": "Denver",
        "state": "CO",
        "zip_code": "80206",
        "price": 550000,
        "bedrooms": 3,
        "bathrooms": 2,
        "sqft": 1800,
        "lot_size": 0.18,
        "year_built": 1965,
        "property_type": "single_family",
        "status": "pending",
        "description": "Charming mid-century ranch in Cherry Creek with original character and modern updates. Updated kitchen, refinished hardwoods, and a beautifully landscaped yard.",
        "features": ["mid-century modern", "updated kitchen", "fenced yard", "mountain views", "1-car garage"],
        "images": [],
        "mls_number": "MLS-100005",
        "listed_date": date(2026, 1, 30),
        "agent_notes": "Under contract, backup offers accepted.",
    },
    {
        "address": "2100 Market Street, Unit 12A",
        "city": "San Francisco",
        "state": "CA",
        "zip_code": "94114",
        "price": 1750000,
        "bedrooms": 2,
        "bathrooms": 2,
        "sqft": 1350,
        "lot_size": 0,
        "year_built": 2022,
        "property_type": "condo",
        "status": "active",
        "description": "Ultra-modern condo in a boutique building with panoramic city views. Italian cabinetry, Miele appliances, private balcony, and one deeded parking space.",
        "features": ["city views", "concierge", "EV charging", "smart home", "designer finishes"],
        "images": [],
        "mls_number": "MLS-100006",
        "listed_date": date(2026, 3, 5),
        "agent_notes": "Price reduced 50k last week.",
    },
    {
        "address": "456 Peachtree Lane",
        "city": "Atlanta",
        "state": "GA",
        "zip_code": "30305",
        "price": 395000,
        "bedrooms": 3,
        "bathrooms": 2,
        "sqft": 1650,
        "lot_size": 0.22,
        "year_built": 1998,
        "property_type": "single_family",
        "status": "active",
        "description": "Well-maintained Buckhead home on a quiet cul-de-sac. Open floor plan, vaulted ceilings, screened porch, and walkable to shops and restaurants.",
        "features": ["cul-de-sac", "screened porch", "vaulted ceilings", "walk-in closets", "community pool"],
        "images": [],
        "mls_number": "MLS-100007",
        "listed_date": date(2026, 4, 18),
        "agent_notes": "Estate sale, priced to sell quickly.",
    },
    {
        "address": "15 Cobblestone Way",
        "city": "Portland",
        "state": "OR",
        "zip_code": "97209",
        "price": 720000,
        "bedrooms": 4,
        "bathrooms": 2.5,
        "sqft": 2600,
        "lot_size": 0.30,
        "year_built": 2012,
        "property_type": "single_family",
        "status": "active",
        "description": "Craftsman-style home in the Pearl District with energy-efficient design. Chef's kitchen, built-in bookshelves, home office, and a detached ADU for rental income.",
        "features": ["ADU", "energy efficient", "chef's kitchen", "home office", "garden"],
        "images": [],
        "mls_number": "MLS-100008",
        "listed_date": date(2026, 3, 22),
        "agent_notes": "ADU currently rented at $1,400/mo.",
    },
    {
        "address": "77 Sunset Boulevard",
        "city": "Scottsdale",
        "state": "AZ",
        "zip_code": "85251",
        "price": 980000,
        "bedrooms": 4,
        "bathrooms": 3,
        "sqft": 3200,
        "lot_size": 0.50,
        "year_built": 2019,
        "property_type": "single_family",
        "status": "sold",
        "description": "Desert contemporary masterpiece with disappearing glass walls, a resort-style pool, outdoor kitchen, and unobstructed mountain views. Smart home automation throughout.",
        "features": ["pool", "outdoor kitchen", "mountain views", "smart home", "RV gate"],
        "images": [],
        "mls_number": "MLS-100009",
        "listed_date": date(2025, 11, 10),
        "agent_notes": "Sold above asking. Good comp for area.",
    },
    {
        "address": "2200 Riverside Drive",
        "city": "Raleigh",
        "state": "NC",
        "zip_code": "27601",
        "price": 310000,
        "bedrooms": 3,
        "bathrooms": 2,
        "sqft": 1500,
        "lot_size": 0.20,
        "year_built": 2005,
        "property_type": "townhouse",
        "status": "active",
        "description": "Move-in ready townhome near downtown Raleigh. Open living area, granite countertops, private patio, and community walking trails.",
        "features": ["granite countertops", "patio", "walking trails", "community pool", "pet friendly"],
        "images": [],
        "mls_number": "MLS-100010",
        "listed_date": date(2026, 4, 25),
        "agent_notes": "Great starter home or investment property.",
    },
]

SEED_CLIENTS = [
    {
        "first_name": "Sarah",
        "last_name": "Chen",
        "email": "sarah.chen@email.com",
        "phone": "512-555-0142",
        "client_type": "buyer",
        "budget_min": 400000,
        "budget_max": 700000,
        "preferred_locations": ["Austin", "Denver", "Portland"],
        "preferred_property_types": ["single_family"],
        "bedrooms_min": 3,
        "bathrooms_min": 2,
        "sqft_min": 1800,
        "notes": "Relocating from NYC for remote work. Wants a home office and good outdoor space.",
        "status": "active",
    },
    {
        "first_name": "Marcus",
        "last_name": "Johnson",
        "email": "marcus.j@email.com",
        "phone": "312-555-0278",
        "client_type": "buyer",
        "budget_min": 500000,
        "budget_max": 900000,
        "preferred_locations": ["Chicago", "Nashville"],
        "preferred_property_types": ["condo", "townhouse"],
        "bedrooms_min": 2,
        "bathrooms_min": 2,
        "sqft_min": 1200,
        "notes": "Young professional, wants walkable neighborhood with nightlife and dining.",
        "status": "active",
    },
    {
        "first_name": "Linda",
        "last_name": "Martinez",
        "email": "linda.martinez@email.com",
        "phone": "305-555-0391",
        "client_type": "seller",
        "budget_min": None,
        "budget_max": None,
        "preferred_locations": ["Miami"],
        "preferred_property_types": [],
        "bedrooms_min": None,
        "bathrooms_min": None,
        "sqft_min": None,
        "notes": "Selling inherited property. Needs guidance on pricing and staging.",
        "status": "active",
    },
    {
        "first_name": "James",
        "last_name": "O'Brien",
        "email": "james.obrien@email.com",
        "phone": "415-555-0567",
        "client_type": "both",
        "budget_min": 800000,
        "budget_max": 2000000,
        "preferred_locations": ["San Francisco", "Scottsdale"],
        "preferred_property_types": ["single_family", "condo"],
        "bedrooms_min": 2,
        "bathrooms_min": 2,
        "sqft_min": 1500,
        "notes": "Selling SF condo, buying a larger home. Interested in AZ for tax benefits.",
        "status": "active",
    },
    {
        "first_name": "Priya",
        "last_name": "Patel",
        "email": "priya.patel@email.com",
        "phone": "919-555-0823",
        "client_type": "buyer",
        "budget_min": 250000,
        "budget_max": 400000,
        "preferred_locations": ["Raleigh", "Atlanta"],
        "preferred_property_types": ["townhouse", "single_family"],
        "bedrooms_min": 3,
        "bathrooms_min": 1.5,
        "sqft_min": 1400,
        "notes": "First-time homebuyer. Pre-approved for $380k. Needs help understanding process.",
        "status": "active",
    },
]


def init_db() -> None:
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        if db.query(Property).count() == 0:
            for p in SEED_PROPERTIES:
                db.add(Property(**p))
            db.commit()

        if db.query(Client).count() == 0:
            for c in SEED_CLIENTS:
                db.add(Client(**c))
            db.commit()
    finally:
        db.close()
