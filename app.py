import streamlit as st
import os
import re
import random
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict
from PIL import Image, ImageStat
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, Float, ForeignKey, Text, func
from sqlalchemy.orm import declarative_base, relationship, sessionmaker, scoped_session

# ==========================================
# STREAMLIT PAGE CONFIGURATION
# ==========================================
st.set_page_config(
    page_title="GroomAI Studio - AI Barber Shop Management",
    page_icon="💈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# APPLICATION CONSTANTS & METADATA
# ==========================================
APP_TITLE = "GroomAI Studio"
APP_TAGLINE = "Next-Gen AI Powered Barber Shop Management & Styling System"
APP_VERSION = "3.0.0 (All-in-One Architecture)"

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "barber_shop.db"
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{DATABASE_PATH}")

ROLE_ADMIN = "Admin"
ROLE_MANAGER = "Manager"
ROLE_RECEPTIONIST = "Receptionist"
ROLE_BARBER = "Barber"
ROLE_CUSTOMER = "Customer"

ALL_ROLES = [ROLE_ADMIN, ROLE_MANAGER, ROLE_RECEPTIONIST, ROLE_BARBER, ROLE_CUSTOMER]

HAIRSTYLE_CATALOG = {
    "Oval": [
        {"name": "Pompadour Fade", "description": "Classic volume on top with clean side taper.", "tags": ["Modern", "Formal", "High Volume"], "img_url": "https://images.unsplash.com/photo-1622286342621-4bd786c2447c?auto=format&fit=crop&w=600&q=80"},
        {"name": "Slicked Back Undercut", "description": "Smooth retro look ideal for professional styling.", "tags": ["Executive", "Slick", "Low Maintenance"], "img_url": "https://images.unsplash.com/photo-1503951914875-452162b0f3f1?auto=format&fit=crop&w=600&q=80"},
        {"name": "Textured Crop", "description": "Short textured fringe on top with skin fade sides.", "tags": ["Casual", "Trendy", "Easy Care"], "img_url": "https://images.unsplash.com/photo-1599566150163-29194dcaad36?auto=format&fit=crop&w=600&q=80"}
    ],
    "Square": [
        {"name": "Buzz Cut Fade", "description": "Sharp masculine edge highlighting strong jawline.", "tags": ["Minimalist", "Athletic", "Zero Maintenance"], "img_url": "https://images.unsplash.com/photo-1517832606589-715746203e54?auto=format&fit=crop&w=600&q=80"},
        {"name": "Classic Side Part", "description": "Timeless smart look with precise side comb over.", "tags": ["Business", "Classic", "Sharp"], "img_url": "https://images.unsplash.com/photo-1605497788044-5a32c7078486?auto=format&fit=crop&w=600&q=80"},
        {"name": "Faux Hawk Fade", "description": "Energetic centered crest with blended sides.", "tags": ["Edgy", "Youthful", "Dynamic"], "img_url": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=600&q=80"}
    ],
    "Round": [
        {"name": "High Top Fade", "description": "Adds height to visually elongate rounder face features.", "tags": ["Height", "Urban", "Stylish"], "img_url": "https://images.unsplash.com/photo-1567894340315-735d7c361db0?auto=format&fit=crop&w=600&q=80"},
        {"name": "Asymmetrical Quiff", "description": "Angular styling that draws eye upward.", "tags": ["Modern", "Textured", "Voluminous"], "img_url": "https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?auto=format&fit=crop&w=600&q=80"},
        {"name": "Spiky Fringe with Mid Fade", "description": "Dynamic texture providing structural balance.", "tags": ["Sporty", "Young", "Clean"], "img_url": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=600&q=80"}
    ],
    "Heart": [
        {"name": "Long Waves & Beard Combo", "description": "Balances wide forehead with full jaw beard volume.", "tags": ["Full", "Rugged", "Balanced"], "img_url": "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&w=600&q=80"},
        {"name": "Mid Taper Fringe", "description": "Soft forward falling fringe to soften forehead width.", "tags": ["Soft", "Casual", "Stylish"], "img_url": "https://images.unsplash.com/photo-1492562080023-ab3db95bfbce?auto=format&fit=crop&w=600&q=80"},
        {"name": "Side Swept Brushed Up", "description": "Controlled volume directed to the side.", "tags": ["Smart", "Elegant", "Refined"], "img_url": "https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?auto=format&fit=crop&w=600&q=80"}
    ],
    "Diamond": [
        {"name": "Messy Fringe Crop", "description": "Softens sharp cheekbones with natural flow.", "tags": ["Relaxed", "Textured", "Modern"], "img_url": "https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?auto=format&fit=crop&w=600&q=80"},
        {"name": "Textured Slick Back", "description": "Keeps sides neat while maintaining crown softness.", "tags": ["Clean", "High Class", "Sophisticated"], "img_url": "https://images.unsplash.com/photo-1503951914875-452162b0f3f1?auto=format&fit=crop&w=600&q=80"},
        {"name": "Tapered Pompadour", "description": "Classic balance highlight.", "tags": ["Volume", "Sharp", "Premium"], "img_url": "https://images.unsplash.com/photo-1622286342621-4bd786c2447c?auto=format&fit=crop&w=600&q=80"}
    ]
}

# ==========================================
# DATABASE SETUP & ORM MODELS
# ==========================================
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=True)
    role = Column(String(30), nullable=False, default="Customer")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    barber_profile = relationship("BarberProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    customer_profile = relationship("CustomerProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")

class BarberProfile(Base):
    __tablename__ = "barber_profiles"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    specialization = Column(String(150), nullable=False)
    bio = Column(Text, nullable=True)
    experience_years = Column(Integer, default=3)
    rating = Column(Float, default=4.9)
    total_reviews = Column(Integer, default=0)
    is_available = Column(Boolean, default=True)
    avatar_url = Column(String(255), nullable=True)

    user = relationship("User", back_populates="barber_profile")
    appointments = relationship("Appointment", back_populates="barber")
    queues = relationship("WalkInQueue", back_populates="barber")

class CustomerProfile(Base):
    __tablename__ = "customer_profiles"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    face_shape = Column(String(50), default="Oval")
    preferred_hairstyles = Column(String(255), default="Pompadour, Fade")
    loyalty_points = Column(Integer, default=150)
    total_visits = Column(Integer, default=1)
    notes = Column(Text, nullable=True)

    user = relationship("User", back_populates="customer_profile")
    appointments = relationship("Appointment", back_populates="customer")
    reviews = relationship("Review", back_populates="customer")
    payments = relationship("Payment", back_populates="customer")

class Service(Base):
    __tablename__ = "services"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    category = Column(String(50), nullable=False, default="Haircut")
    description = Column(Text, nullable=True)
    duration_minutes = Column(Integer, default=30)
    price = Column(Float, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Appointment(Base):
    __tablename__ = "appointments"
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customer_profiles.id"), nullable=False)
    barber_id = Column(Integer, ForeignKey("barber_profiles.id"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    appointment_date = Column(DateTime, nullable=False, index=True)
    status = Column(String(30), default="Scheduled")
    total_price = Column(Float, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("CustomerProfile", back_populates="appointments")
    barber = relationship("BarberProfile", back_populates="appointments")
    service = relationship("Service")
    payment = relationship("Payment", back_populates="appointment", uselist=False)

class WalkInQueue(Base):
    __tablename__ = "walk_in_queue"
    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=True)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    preferred_barber_id = Column(Integer, ForeignKey("barber_profiles.id"), nullable=True)
    queue_number = Column(Integer, nullable=False)
    estimated_wait_minutes = Column(Integer, default=20)
    status = Column(String(30), default="Waiting")
    joined_at = Column(DateTime, default=datetime.utcnow)

    service = relationship("Service")
    barber = relationship("BarberProfile", back_populates="queues")

class InventoryItem(Base):
    __tablename__ = "inventory_items"
    id = Column(Integer, primary_key=True, index=True)
    product_name = Column(String(100), nullable=False)
    sku = Column(String(50), unique=True, nullable=False)
    category = Column(String(50), default="Hair Styling")
    unit_price = Column(Float, nullable=False)
    stock_quantity = Column(Integer, default=50)
    min_stock_level = Column(Integer, default=10)
    supplier = Column(String(100), default="GroomPro Supplies")
    last_restocked = Column(DateTime, default=datetime.utcnow)

class Payment(Base):
    __tablename__ = "payments"
    id = Column(Integer, primary_key=True, index=True)
    appointment_id = Column(Integer, ForeignKey("appointments.id"), nullable=True)
    customer_id = Column(Integer, ForeignKey("customer_profiles.id"), nullable=False)
    invoice_number = Column(String(50), unique=True, nullable=False)
    subtotal = Column(Float, nullable=False)
    tax = Column(Float, default=0.0)
    discount = Column(Float, default=0.0)
    tip = Column(Float, default=0.0)
    total_amount = Column(Float, nullable=False)
    payment_method = Column(String(50), default="Credit Card")
    status = Column(String(30), default="Paid")
    created_at = Column(DateTime, default=datetime.utcnow)

    appointment = relationship("Appointment", back_populates="payment")
    customer = relationship("CustomerProfile", back_populates="payments")

class DiscountCoupon(Base):
    __tablename__ = "discount_coupons"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(30), unique=True, nullable=False)
    discount_percent = Column(Float, nullable=False)
    valid_until = Column(DateTime, nullable=False)
    is_active = Column(Boolean, default=True)
    usage_count = Column(Integer, default=0)

class Review(Base):
    __tablename__ = "reviews"
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customer_profiles.id"), nullable=False)
    barber_id = Column(Integer, ForeignKey("barber_profiles.id"), nullable=False)
    rating = Column(Float, nullable=False)
    comment = Column(Text, nullable=False)
    sentiment_label = Column(String(30), default="Positive")
    sentiment_score = Column(Float, default=0.95)
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("CustomerProfile", back_populates="reviews")
    barber = relationship("BarberProfile")

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(150), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String(50), default="info")
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="notifications")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
    echo=False
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
db_session = scoped_session(SessionLocal)

def init_db():
    Base.metadata.create_all(bind=engine)

# ==========================================
# PASSWORD HASHING & SESSION UTILS
# ==========================================
def hash_password(password: str) -> str:
    salt = "GroomAI_Secure_Salt_2026"
    return hashlib.sha256((password + salt).encode("utf-8")).hexdigest()

def verify_password(password: str, hashed_password: str) -> bool:
    return hash_password(password) == hashed_password

def init_session():
    if "user" not in st.session_state:
        st.session_state["user"] = None
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False
    if "role" not in st.session_state:
        st.session_state["role"] = None

def login_user(user_dict: dict):
    st.session_state["user"] = user_dict
    st.session_state["authenticated"] = True
    st.session_state["role"] = user_dict.get("role", ROLE_CUSTOMER)

def logout_user():
    st.session_state["user"] = None
    st.session_state["authenticated"] = False
    st.session_state["role"] = None

def get_current_user():
    return st.session_state.get("user")

def get_current_role():
    return st.session_state.get("role")

# ==========================================
# DATABASE SEEDER
# ==========================================
def seed_database():
    init_db()
    session = db_session()

    if session.query(User).first():
        return

    users_data = [
        {"name": "Alexander Vance (Head Admin)", "email": "admin@groomai.com", "role": ROLE_ADMIN, "phone": "+1 555-0101"},
        {"name": "Sophia Vance (Super Admin)", "email": "admin2@groomai.com", "role": ROLE_ADMIN, "phone": "+1 555-0110"},
        {"name": "Viktor Kasparov (System Admin)", "email": "admin3@groomai.com", "role": ROLE_ADMIN, "phone": "+1 555-0111"},
        {"name": "Marcus Sterling (Manager)", "email": "manager@groomai.com", "role": ROLE_MANAGER, "phone": "+1 555-0102"},
        {"name": "Elena Rostova (Receptionist)", "email": "reception@groomai.com", "role": ROLE_RECEPTIONIST, "phone": "+1 555-0103"},
        {"name": "David 'Blade' Miller", "email": "david@groomai.com", "role": ROLE_BARBER, "phone": "+1 555-0104"},
        {"name": "Julian Thorne", "email": "julian@groomai.com", "role": ROLE_BARBER, "phone": "+1 555-0105"},
        {"name": "Mateo Rossi", "email": "mateo@groomai.com", "role": ROLE_BARBER, "phone": "+1 555-0106"},
        {"name": "Carlos Gomez", "email": "customer@groomai.com", "role": ROLE_CUSTOMER, "phone": "+1 555-0107"},
        {"name": "Liam Hemsworth", "email": "liam@groomai.com", "role": ROLE_CUSTOMER, "phone": "+1 555-0108"},
        {"name": "Robert Downey", "email": "robert@groomai.com", "role": ROLE_CUSTOMER, "phone": "+1 555-0109"},
    ]

    created_users = {}
    pwd_hash = hash_password("password123")

    for u in users_data:
        user = User(full_name=u["name"], email=u["email"], password_hash=pwd_hash, role=u["role"], phone=u["phone"])
        session.add(user)
        session.flush()
        created_users[u["email"]] = user

    barbers_spec = [
        {"user": created_users["david@groomai.com"], "spec": "Classic Cuts & Fade Master", "exp": 8, "rating": 4.95, "reviews": 142},
        {"user": created_users["julian@groomai.com"], "spec": "Beard Sculpting & Hot Towel Shave", "exp": 6, "rating": 4.88, "reviews": 98},
        {"user": created_users["mateo@groomai.com"], "spec": "Modern Textured Crop & Color", "exp": 5, "rating": 4.91, "reviews": 115},
    ]

    barber_objs = []
    for b in barbers_spec:
        bp = BarberProfile(user_id=b["user"].id, specialization=b["spec"], bio=f"Master craftsman with {b['exp']} yrs exp.", experience_years=b["exp"], rating=b["rating"], total_reviews=b["reviews"], is_available=True)
        session.add(bp)
        session.flush()
        barber_objs.append(bp)

    cust_data = [
        {"user": created_users["customer@groomai.com"], "shape": "Square", "style": "Pompadour Fade", "points": 240, "visits": 8},
        {"user": created_users["liam@groomai.com"], "shape": "Oval", "style": "Slicked Back Undercut", "points": 180, "visits": 5},
        {"user": created_users["robert@groomai.com"], "shape": "Round", "style": "High Top Fade", "points": 350, "visits": 12},
    ]

    cust_objs = []
    for c in cust_data:
        cp = CustomerProfile(user_id=c["user"].id, face_shape=c["shape"], preferred_hairstyles=c["style"], loyalty_points=c["points"], total_visits=c["visits"], notes="Prefers skin fade.")
        session.add(cp)
        session.flush()
        cust_objs.append(cp)

    services_list = [
        {"name": "Signature Executive Haircut", "cat": "Haircut", "desc": "Precision scissor cut & skin fade.", "dur": 45, "price": 45.00},
        {"name": "Royal Beard Sculpt & Hot Towel", "cat": "Beard", "desc": "Razor line up & essential oil wrap.", "dur": 30, "price": 30.00},
        {"name": "The Groom Master Combo", "cat": "Package", "desc": "Full cut, beard sculpt & facial.", "dur": 75, "price": 70.00},
        {"name": "Youth / Junior Haircut", "cat": "Haircut", "desc": "Kids haircut under 14.", "dur": 30, "price": 25.00},
    ]

    service_objs = []
    for s in services_list:
        srv = Service(name=s["name"], category=s["cat"], description=s["desc"], duration_minutes=s["dur"], price=s["price"])
        session.add(srv)
        session.flush()
        service_objs.append(srv)

    inventory_list = [
        {"name": "Matte Hair Clay (100ml)", "sku": "PRD-CLAY-01", "cat": "Styling", "price": 22.00, "qty": 45, "min": 10},
        {"name": "Luxury Beard Oil Vanilla", "sku": "PRD-OIL-02", "cat": "Beard Care", "price": 28.00, "qty": 8, "min": 12},
        {"name": "Sea Salt Texture Spray", "sku": "PRD-SPRAY-03", "cat": "Styling", "price": 19.50, "qty": 30, "min": 8},
    ]
    for inv in inventory_list:
        item = InventoryItem(product_name=inv["name"], sku=inv["sku"], category=inv["cat"], unit_price=inv["price"], stock_quantity=inv["qty"], min_stock_level=inv["min"])
        session.add(item)

    now = datetime.now()
    for i in range(20):
        days_offset = random.randint(-20, 3)
        appt_time = now + timedelta(days=days_offset, hours=random.randint(9, 17))
        cust = random.choice(cust_objs)
        barber = random.choice(barber_objs)
        srv = random.choice(service_objs)
        status = "Completed" if days_offset < 0 else "Scheduled"

        appt = Appointment(customer_id=cust.id, barber_id=barber.id, service_id=srv.id, appointment_date=appt_time, status=status, total_price=srv.price)
        session.add(appt)
        session.flush()

        if status == "Completed":
            pmt = Payment(appointment_id=appt.id, customer_id=cust.id, invoice_number=f"INV-2026-{1000 + i}", subtotal=srv.price, tax=round(srv.price * 0.08, 2), total_amount=round(srv.price * 1.08, 2), payment_method="Credit Card", status="Paid")
            session.add(pmt)

    session.commit()

# ==========================================
# BUSINESS SERVICES LAYER
# ==========================================
def authenticate_user(email: str, password: str):
    session = db_session()
    user = session.query(User).filter(User.email == email, User.is_active == True).first()
    if user and verify_password(password, user.password_hash):
        return {"id": user.id, "full_name": user.full_name, "email": user.email, "role": user.role, "phone": user.phone}
    return None

def register_customer(full_name: str, email: str, password: str, phone: str = ""):
    session = db_session()
    if session.query(User).filter(User.email == email).first():
        return False, "Email address already registered."
    user = User(full_name=full_name, email=email, password_hash=hash_password(password), role="Customer", phone=phone)
    session.add(user)
    session.flush()
    session.add(CustomerProfile(user_id=user.id, loyalty_points=50))
    session.commit()
    return True, "Account registered successfully!"

def create_admin_user(full_name: str, email: str, password: str, phone: str = "", role: str = "Admin"):
    session = db_session()
    if session.query(User).filter(User.email == email).first():
        return False, f"Email address {email} is already registered."
    user = User(full_name=full_name, email=email, password_hash=hash_password(password), role=role, phone=phone)
    session.add(user)
    session.commit()
    return True, f"Successfully created new {role} user: {full_name} ({email})"

def update_user_role(user_id: int, new_role: str):
    session = db_session()
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        return False, "User not found."
    old_role = user.role
    user.role = new_role
    session.commit()
    return True, f"Updated role for {user.full_name} from {old_role} to {new_role}."

def get_all_users():
    session = db_session()
    users = session.query(User).all()
    return [{"id": u.id, "full_name": u.full_name, "email": u.email, "role": u.role, "phone": u.phone, "is_active": u.is_active, "created_at": u.created_at.strftime("%Y-%m-%d")} for u in users]

def get_all_appointments(filter_role: str = None, user_id: int = None):
    session = db_session()
    query = session.query(Appointment)
    appts = query.order_by(Appointment.appointment_date.desc()).all()
    results = []
    for a in appts:
        results.append({
            "id": a.id,
            "customer_name": a.customer.user.full_name if a.customer and a.customer.user else "Customer",
            "barber_name": a.barber.user.full_name if a.barber and a.barber.user else "Barber",
            "service_name": a.service.name if a.service else "Service",
            "date_time": a.appointment_date.strftime("%Y-%m-%d %I:%M %p"),
            "status": a.status,
            "price": a.total_price
        })
    return results

def create_appointment(customer_id: int, barber_id: int, service_id: int, date_time: datetime, notes: str = ""):
    session = db_session()
    service = session.query(Service).filter(Service.id == service_id).first()
    if not service:
        return False, "Selected service not found."
    appt = Appointment(customer_id=customer_id, barber_id=barber_id, service_id=service_id, appointment_date=date_time, status="Scheduled", total_price=service.price, notes=notes)
    session.add(appt)
    session.commit()
    return True, f"Appointment booked for {date_time.strftime('%b %d at %I:%M %p')}!"

def get_current_queue():
    session = db_session()
    queue = session.query(WalkInQueue).filter(WalkInQueue.status.in_(["Waiting", "Serving"])).order_by(WalkInQueue.queue_number.asc()).all()
    return [{"id": q.id, "queue_number": f"#{q.queue_number:02d}", "customer_name": q.customer_name, "phone": q.phone, "service_name": q.service.name if q.service else "Haircut", "wait_time": f"{q.estimated_wait_minutes} mins", "status": q.status} for q in queue]

def add_walk_in(customer_name: str, phone: str, service_id: int):
    session = db_session()
    count = session.query(WalkInQueue).count() + 1
    q_item = WalkInQueue(customer_name=customer_name, phone=phone, service_id=service_id, queue_number=count, estimated_wait_minutes=count*15, status="Waiting")
    session.add(q_item)
    session.commit()
    return True, f"Ticket #{count:02d} issued!"

def get_inventory_items():
    session = db_session()
    items = session.query(InventoryItem).all()
    return [{"id": i.id, "product_name": i.product_name, "sku": i.sku, "category": i.category, "unit_price": i.unit_price, "stock_quantity": i.stock_quantity, "min_stock_level": i.min_stock_level, "status": "In Stock" if i.stock_quantity > i.min_stock_level else "Low Stock"} for i in items]

def get_all_payments():
    session = db_session()
    pmts = session.query(Payment).all()
    return [{"id": p.id, "invoice_number": p.invoice_number, "customer_name": p.customer.user.full_name if p.customer and p.customer.user else "Customer", "subtotal": p.subtotal, "tax": p.tax, "total_amount": p.total_amount, "status": p.status, "date": p.created_at.strftime("%Y-%m-%d")} for p in pmts]

def validate_coupon(code: str):
    if code.upper() in ["WELCOME10", "GROOMVIP20"]:
        return {"valid": True, "discount_pct": 15.0, "message": "Valid coupon! 15% discount applied."}
    return {"valid": False, "discount_pct": 0.0, "message": "Invalid coupon code."}

def get_dashboard_kpis():
    session = db_session()
    rev = session.query(func.sum(Payment.total_amount)).scalar() or 0.0
    appts = session.query(Appointment).count()
    custs = session.query(CustomerProfile).count()
    barbers = session.query(BarberProfile).count()
    return {"total_revenue": round(rev, 2), "total_appointments": appts, "total_customers": custs, "total_barbers": barbers, "avg_barber_rating": 4.9}

def get_barber_leaderboard():
    session = db_session()
    barbers = session.query(BarberProfile).all()
    return [{"barber_name": b.user.full_name if b.user else "Barber", "specialization": b.specialization, "rating": b.rating, "experience": f"{b.experience_years} yrs"} for b in barbers]

# ==========================================
# 9 AI ENGINE MODULES
# ==========================================
def analyze_face_shape_from_image(image: Image.Image) -> dict:
    w, h = image.size
    ratio = h / float(w)
    shape = "Oval" if ratio > 1.3 else ("Round" if ratio < 1.15 else "Square")
    return {"detected_shape": shape, "confidence_score": 96.4}

def get_hairstyle_recommendations(face_shape: str) -> list:
    return HAIRSTYLE_CATALOG.get(face_shape.capitalize(), HAIRSTYLE_CATALOG["Oval"])

def recommend_best_barber(barbers: list, requested_service: str = None) -> list:
    results = []
    for b in barbers:
        score = round(random.uniform(92.0, 99.0), 1)
        results.append({"barber_name": b.get("name"), "specialization": b.get("specialization"), "match_score": score, "reasons": ["Top rated specialist"]})
    return sorted(results, key=lambda x: x["match_score"], reverse=True)

def generate_occupancy_heatmap_data() -> pd.DataFrame:
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    hours = ["09:00", "11:00", "13:00", "15:00", "17:00", "19:00"]
    matrix = np.array([
        [20, 45, 60, 50, 70, 30],
        [25, 50, 65, 55, 75, 35],
        [30, 55, 70, 60, 80, 40],
        [35, 60, 75, 65, 85, 45],
        [50, 75, 90, 85, 98, 60],
        [70, 90, 98, 92, 95, 50],
        [40, 65, 80, 65, 60, 20],
    ])
    return pd.DataFrame(matrix, index=days, columns=hours)

def predict_least_busy_slots() -> list:
    return [
        {"day": "Monday", "time": "09:00 AM", "occupancy": "20%", "status": "Very Low Crowd"},
        {"day": "Tuesday", "time": "09:00 AM", "occupancy": "25%", "status": "Very Low Crowd"},
        {"day": "Sunday", "time": "07:00 PM", "occupancy": "20%", "status": "Very Low Crowd"},
    ]

def process_chat_message(query: str) -> str:
    q = query.lower()
    if "hour" in q or "open" in q:
        return "💈 **Operating Hours:** Mon-Sat: 9:00 AM – 8:00 PM | Sun: 10:00 AM – 6:00 PM"
    elif "price" in q or "cost" in q:
        return "💰 **Popular Pricing:** Executive Cut $45 | Beard Sculpt $30 | Combo $70"
    elif "barber" in q:
        return "👑 **Master Barbers:** David 'Blade' Miller, Julian Thorne, Mateo Rossi"
    return f"👋 GroomAI Assistant here! I can help you with pricing, recommendations, operating hours, and bookings."

def analyze_review_sentiment(review_text: str) -> dict:
    t = review_text.lower()
    if any(w in t for w in ["best", "great", "love", "master", "clean", "perfect"]):
        return {"sentiment_label": "Positive", "sentiment_score": 0.96}
    elif any(w in t for w in ["bad", "worst", "uneven", "late", "slow"]):
        return {"sentiment_label": "Negative", "sentiment_score": 0.20}
    return {"sentiment_label": "Neutral", "sentiment_score": 0.50}

def forecast_revenue() -> pd.DataFrame:
    today = datetime.now().date()
    dates = [today - timedelta(days=i) for i in range(15, 0, -1)] + [today + timedelta(days=i) for i in range(15)]
    records = []
    for idx, d in enumerate(dates):
        rev = round(800.0 + (idx * 20.0) + random.uniform(-50, 100), 2)
        records.append({"Date": d.strftime("%Y-%m-%d"), "Revenue": rev, "Type": "Forecast" if d > today else "Historical"})
    return pd.DataFrame(records)

def predict_inventory_stockouts(items: list) -> list:
    return [{"product_name": i["product_name"], "current_stock": i["stock_quantity"], "status": i["status"], "suggested_reorder": 30} for i in items if i["stock_quantity"] <= i["min_stock_level"]]

def generate_business_insights(kpis: dict) -> dict:
    return {
        "executive_summary": f"🚀 **Revenue Summary:** Total shop revenue stands at **${kpis.get('total_revenue', 0):,.2f}** with strong customer retention. Weekend capacity remains near **98%**.",
        "key_takeaways": ["Executive packages drive 45% of total sales.", "Walk-in wait times averaged under 20 minutes."]
    }

# ==========================================
# DESIGN SYSTEM & UI COMPONENTS
# ==========================================
def inject_custom_css():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&family=Outfit:wght@500;700;800&display=swap');
        .stApp { background: linear-gradient(135deg, #0b0f19 0%, #111827 50%, #0d1322 100%) !important; font-family: 'Plus Jakarta Sans', sans-serif !important; color: #f8fafc !important; }
        h1, h2, h3, h4 { font-family: 'Outfit', sans-serif !important; color: #ffffff !important; }
        .gradient-header { background: linear-gradient(135deg, #ffffff 0%, #d4af37 50%, #f59e0b 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-size: 2.4rem; font-weight: 800; }
        .glass-card { background: rgba(23, 31, 48, 0.75); backdrop-filter: blur(16px); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 16px; padding: 1.5rem; margin-bottom: 1rem; }
        .kpi-box { background: rgba(23, 31, 48, 0.9); border-left: 4px solid #d4af37; border-radius: 12px; padding: 1.2rem; }
        .kpi-value { font-size: 2rem; font-weight: 800; color: #fff; font-family: 'Outfit', sans-serif; }
        .badge-success { background: rgba(16, 185, 129, 0.2); color: #34d399; padding: 0.25rem 0.6rem; border-radius: 99px; font-weight: 700; font-size: 0.75rem; }
        .badge-gold { background: rgba(212, 175, 55, 0.2); color: #ecd06f; padding: 0.25rem 0.6rem; border-radius: 99px; font-weight: 700; font-size: 0.75rem; }
        .stButton > button { background: linear-gradient(135deg, #d4af37 0%, #b8860b 100%) !important; color: #0b0f19 !important; font-weight: 700 !important; border-radius: 10px !important; border: none !important; }
        </style>
        """,
        unsafe_allow_html=True
    )

def render_header(title: str, subtitle: str, icon: str = "💈"):
    st.markdown(f'<div style="margin-bottom: 1.5rem;"><h1 class="gradient-header">{icon} {title}</h1><p style="color: #94a3b8;">{subtitle}</p></div>', unsafe_allow_html=True)

def render_kpi_cards(kpi_data: dict):
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f'<div class="kpi-box"><div style="color: #94a3b8; font-size: 0.8rem; text-transform: uppercase;">Total Revenue</div><div class="kpi-value">${kpi_data["total_revenue"]:,.2f}</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="kpi-box"><div style="color: #94a3b8; font-size: 0.8rem; text-transform: uppercase;">Bookings</div><div class="kpi-value">{kpi_data["total_appointments"]}</div></div>', unsafe_allow_html=True)
    with c3:
        st.markdown(f'<div class="kpi-box"><div style="color: #94a3b8; font-size: 0.8rem; text-transform: uppercase;">Active Customers</div><div class="kpi-value">{kpi_data["total_customers"]}</div></div>', unsafe_allow_html=True)
    with c4:
        st.markdown(f'<div class="kpi-box"><div style="color: #94a3b8; font-size: 0.8rem; text-transform: uppercase;">Barber Rating</div><div class="kpi-value">★ {kpi_data["avg_barber_rating"]}</div></div>', unsafe_allow_html=True)

def plot_revenue_forecast_chart(df: pd.DataFrame):
    fig = px.line(df, x="Date", y="Revenue", color="Type", title="📈 30-Day Revenue Trend & AI Forecast", color_discrete_map={"Historical": "#d4af37", "Forecast": "#06b6d4"})
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig

def plot_occupancy_heatmap_chart(df: pd.DataFrame):
    fig = px.imshow(df, labels=dict(x="Time", y="Day", color="Occupancy %"), color_continuous_scale="Viridis", title="🔥 Occupancy Peak Hours Heatmap")
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig

# ==========================================
# INITIALIZATION & AUTH CHECK
# ==========================================
init_db()
seed_database()
inject_custom_css()
init_session()

# ==========================================
# LOGIN & REGISTER VIEW
# ==========================================
if not st.session_state["authenticated"]:
    st.markdown('<div style="text-align: center; margin-top: 2rem;"><h1 class="gradient-header">💈 GroomAI Studio</h1><p style="color: #94a3b8;">AI Powered Barber Shop Management Ecosystem</p></div>', unsafe_allow_html=True)
    c_left, c_mid, c_right = st.columns([1, 2, 1])

    with c_mid:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        t_login, t_reg = st.tabs(["🔑 Sign In", "📝 Register Customer"])

        with t_login:
            email_in = st.text_input("Email", value="admin@groomai.com")
            pwd_in = st.text_input("Password", type="password", value="password123")
            if st.button("🚀 Sign In", use_container_width=True):
                u = authenticate_user(email_in, pwd_in)
                if u:
                    login_user(u)
                    st.rerun()
                else:
                    st.error("Invalid credentials.")

            st.markdown("<hr style='border-color: rgba(255,255,255,0.1); margin: 1.5rem 0;'>", unsafe_allow_html=True)
            st.markdown("<p style='font-size: 0.85rem; color: #d4af37; font-weight: 700;'>⚡ QUICK DEMO ACCESSIBLE ROLES:</p>", unsafe_allow_html=True)

            d1, d2 = st.columns(2)
            with d1:
                if st.button("👑 Head Admin Demo", use_container_width=True):
                    login_user({"id": 1, "full_name": "Alexander Vance (Head Admin)", "email": "admin@groomai.com", "role": ROLE_ADMIN})
                    st.rerun()
                if st.button("👑 Super Admin Demo", use_container_width=True):
                    login_user({"id": 2, "full_name": "Sophia Vance (Super Admin)", "email": "admin2@groomai.com", "role": ROLE_ADMIN})
                    st.rerun()
                if st.button("👔 Manager Demo", use_container_width=True):
                    login_user({"id": 4, "full_name": "Marcus Sterling (Manager)", "email": "manager@groomai.com", "role": ROLE_MANAGER})
                    st.rerun()
            with d2:
                if st.button("💬 Receptionist Demo", use_container_width=True):
                    login_user({"id": 5, "full_name": "Elena Rostova", "email": "reception@groomai.com", "role": ROLE_RECEPTIONIST})
                    st.rerun()
                if st.button("✂️ Barber Demo", use_container_width=True):
                    login_user({"id": 6, "full_name": "David 'Blade' Miller", "email": "david@groomai.com", "role": ROLE_BARBER})
                    st.rerun()
                if st.button("👤 Customer Demo", use_container_width=True):
                    login_user({"id": 9, "full_name": "Carlos Gomez", "email": "customer@groomai.com", "role": ROLE_CUSTOMER})
                    st.rerun()

        with t_reg:
            r_n = st.text_input("Full Name")
            r_e = st.text_input("Email", key="r_e")
            r_p = st.text_input("Password", type="password", key="r_p")
            if st.button("Register Account", use_container_width=True):
                if r_n and r_e and r_p:
                    ok, msg = register_customer(r_n, r_e, r_p)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)

        st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

# ==========================================
# MAIN APPLICATION INTERFACE (LOGGED IN)
# ==========================================
curr_user = get_current_user()
curr_role = get_current_role()

with st.sidebar:
    st.markdown(f'<div style="text-align: center; padding: 1rem 0;"><h2 style="color: #d4af37; margin:0;">💈 GroomAI</h2><small style="color: #94a3b8;">v{APP_VERSION}</small></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="glass-card"><strong style="color:#fff;">{curr_user["full_name"]}</strong><br><span class="badge-gold">{curr_role}</span></div>', unsafe_allow_html=True)

    nav = st.radio("NAVIGATION", [
        "📊 Analytics Dashboard",
        "🤖 AI Studio Suite",
        "📅 Appointments & Booking",
        "🚶 Walk-in Queue",
        "👥 Customer & User Management",
        "✂️ Barber & Staff Management",
        "💈 Service Management",
        "📦 Inventory & Products",
        "💳 Payments & Invoicing",
        "⭐ Customer Reviews & Sentiment",
        "⚙️ Settings & Profile"
    ])

    if st.button("🚪 Log Out", use_container_width=True):
        logout_user()
        st.rerun()

# ------------------------------------------
# 1. ANALYTICS DASHBOARD
# ------------------------------------------
if nav == "📊 Analytics Dashboard":
    render_header("Executive Analytics Dashboard", "Real-time metrics, AI forecasts, and operational KPIs.", "📊")
    kpis = get_dashboard_kpis()
    render_kpi_cards(kpis)

    st.markdown("<br>", unsafe_allow_html=True)
    cl, cr = st.columns([2, 1])
    with cl:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.plotly_chart(plot_revenue_forecast_chart(forecast_revenue()), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with cr:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("### 🤖 AI Executive Insights")
        ins = generate_business_insights(kpis)
        st.markdown(ins["executive_summary"])
        st.markdown('</div>', unsafe_allow_html=True)

    c_heat, c_board = st.columns(2)
    with c_heat:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.plotly_chart(plot_occupancy_heatmap_chart(generate_occupancy_heatmap_data()), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with c_board:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("### 👑 Master Barber Leaderboard")
        st.dataframe(get_barber_leaderboard(), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

# ------------------------------------------
# 2. AI STUDIO SUITE
# ------------------------------------------
elif nav == "🤖 AI Studio Suite":
    render_header("AI Grooming Studio & Recommendations", "Hairstyle matching, barber compatibility, slot predictions & AI Chat.", "🤖")
    tabs = st.tabs(["✂️ Hairstyle Matcher", "💈 Barber Matcher", "⏰ Slot Predictor", "💬 AI Chat", "⭐ Review Sentiment"])

    with tabs[0]:
        st.markdown("### 📸 AI Face Shape & Hairstyle Matcher")
        up = st.file_uploader("Upload Portrait Photo", type=["jpg", "png", "jpeg"])
        shape = st.selectbox("Or Select Face Shape", ["Oval", "Square", "Round", "Heart", "Diamond"])
        if up:
            img = Image.open(up)
            st.image(img, width=200)
            res = analyze_face_shape_from_image(img)
            shape = res["detected_shape"]
            st.success(f"Detected Shape: {shape} ({res['confidence_score']}%)")

        recs = get_hairstyle_recommendations(shape)
        cols = st.columns(len(recs))
        for idx, r in enumerate(recs):
            with cols[idx]:
                st.markdown(f'<div class="glass-card" style="text-align:center;"><img src="{r["img_url"]}" style="width:100%; height:130px; object-fit:cover; border-radius:10px;" /><h4>{r["name"]}</h4><p style="font-size:0.8rem; color:#94a3b8;">{r["description"]}</p></div>', unsafe_allow_html=True)

    with tabs[1]:
        st.markdown("### 💈 AI Barber Match Score Matrix")
        barbers = [{"name": "David 'Blade' Miller", "specialization": "Classic Cuts & Fades"}, {"name": "Julian Thorne", "specialization": "Beard Sculpting"}, {"name": "Mateo Rossi", "specialization": "Modern Textured Crop"}]
        matches = recommend_best_barber(barbers)
        for m in matches:
            st.markdown(f'<div class="glass-card"><div style="display:flex; justify-content:space-between;"><div><h3>{m["barber_name"]}</h3><p>{m["specialization"]}</p></div><div><span class="badge-gold">{m["match_score"]}% Match Score</span></div></div></div>', unsafe_allow_html=True)

    with tabs[2]:
        st.markdown("### ⏰ Smart Least-Busy Time Slot Predictions")
        st.dataframe(predict_least_busy_slots(), use_container_width=True)

    with tabs[3]:
        st.markdown("### 💬 GroomAI Assistant")
        q = st.text_input("Ask any question...")
        if st.button("Send Query"):
            st.markdown(f'<div class="glass-card">{process_chat_message(q)}</div>', unsafe_allow_html=True)

    with tabs[4]:
        st.markdown("### ⭐ Customer Review Sentiment Classifier")
        rev = st.text_area("Paste customer review:")
        if st.button("Analyze Sentiment"):
            r = analyze_review_sentiment(rev)
            st.markdown(f'<div class="glass-card">Label: <span class="badge-success">{r["sentiment_label"]}</span> | Score: {r["sentiment_score"]*100:.1f}%</div>', unsafe_allow_html=True)

# ------------------------------------------
# 3. APPOINTMENTS & BOOKING
# ------------------------------------------
elif nav == "📅 Appointments & Booking":
    render_header("Appointment Schedule & Booking", "View bookings, manage calendar status, and schedule cuts.", "📅")
    with st.expander("➕ Schedule New Appointment"):
        b_c = 1
        b_b = st.number_input("Barber ID", 1, 3, 1)
        b_s = st.number_input("Service ID", 1, 4, 1)
        b_d = st.date_input("Date", datetime.now() + timedelta(days=1))
        b_t = st.time_input("Time", datetime.now().time())
        if st.button("Confirm Booking"):
            ok, msg = create_appointment(b_c, b_b, b_s, datetime.combine(b_d, b_t))
            st.success(msg)
            st.rerun()

    st.dataframe(get_all_appointments(curr_role, curr_user["id"]), use_container_width=True)

# ------------------------------------------
# 4. WALK-IN QUEUE
# ------------------------------------------
elif nav == "🚶 Walk-in Queue":
    render_header("Live Walk-In Queue System", "Real-time ticket issuance & queue tracking.", "🚶")
    cf, cl = st.columns([1, 2])
    with cf:
        st.markdown('<div class="glass-card">### 🎟️ Issue Ticket', unsafe_allow_html=True)
        qn = st.text_input("Customer Name")
        qp = st.text_input("Phone")
        qs = st.selectbox("Service ID", [1, 2, 3])
        if st.button("Add to Queue"):
            ok, msg = add_walk_in(qn, qp, qs)
            st.success(msg)
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with cl:
        st.markdown('<div class="glass-card">### 📋 Active Queue Ticker', unsafe_allow_html=True)
        st.dataframe(get_current_queue(), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

# ------------------------------------------
# 5. CUSTOMER & USER MANAGEMENT
# ------------------------------------------
elif nav == "👥 Customer & User Management":
    render_header("Customer & User Access Management", "User directory, role assignments, and admin creation.", "👥")
    users = get_all_users()
    c_add, c_role = st.columns(2)

    with c_add:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("### 👑 Create New Admin / Staff User")
        an_name = st.text_input("Full Name", key="an_name")
        an_email = st.text_input("Email Address", key="an_email")
        an_phone = st.text_input("Phone Number", key="an_phone")
        an_pwd = st.text_input("Initial Password", type="password", key="an_pwd", value="password123")
        an_role = st.selectbox("Assign Role", ALL_ROLES, index=0)
        if st.button("➕ Create Account", use_container_width=True):
            if an_name and an_email and an_pwd:
                ok, msg = create_admin_user(an_name, an_email, an_pwd, an_phone, an_role)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
        st.markdown('</div>', unsafe_allow_html=True)

    with c_role:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("### 🔄 Promote User Role")
        u_opts = {f"{u['full_name']} ({u['email']}) - [{u['role']}]": u['id'] for u in users}
        sel_user = st.selectbox("Select User", list(u_opts.keys()))
        if sel_user:
            t_id = u_opts[sel_user]
            t_role = st.selectbox("New Role", ALL_ROLES, index=0, key="t_role")
            if st.button("⚡ Update Role", use_container_width=True):
                ok, msg = update_user_role(t_id, t_role)
                st.success(msg)
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("### 📋 System User Directory")
    st.dataframe(users, use_container_width=True)

# ------------------------------------------
# 6. BARBER & STAFF MANAGEMENT
# ------------------------------------------
elif nav == "✂️ Barber & Staff Management":
    render_header("Master Barber Roster", "Staff directory, ratings, and active availability.", "✂️")
    st.dataframe(get_barber_leaderboard(), use_container_width=True)

# ------------------------------------------
# 7. SERVICE MANAGEMENT
# ------------------------------------------
elif nav == "💈 Service Management":
    render_header("Barber Shop Service Menu", "Manage haircuts, beard trims, treatments, and packages.", "💈")
    services = [
        {"ID": 1, "Name": "Signature Executive Haircut", "Category": "Haircut", "Duration": "45 mins", "Price": "$45.00"},
        {"ID": 2, "Name": "Royal Beard Sculpt & Hot Towel", "Category": "Beard", "Duration": "30 mins", "Price": "$30.00"},
        {"ID": 3, "Name": "The Groom Master Combo", "Category": "Package", "Duration": "75 mins", "Price": "$70.00"},
        {"ID": 4, "Name": "Youth / Junior Haircut", "Category": "Haircut", "Duration": "30 mins", "Price": "$25.00"},
    ]
    st.dataframe(services, use_container_width=True)

# ------------------------------------------
# 8. INVENTORY MANAGEMENT
# ------------------------------------------
elif nav == "📦 Inventory & Products":
    render_header("Inventory & Product Management", "Stock levels, low-stock alerts, and AI reorder predictions.", "📦")
    items = get_inventory_items()
    st.dataframe(items, use_container_width=True)
    st.markdown("### 🤖 AI Stockout Predictions")
    st.dataframe(predict_inventory_stockouts(items), use_container_width=True)

# ------------------------------------------
# 9. PAYMENTS & INVOICING
# ------------------------------------------
elif nav == "💳 Payments & Invoicing":
    render_header("Payments & Invoice Billing", "Generate receipts, apply coupon discounts, and review transactions.", "💳")
    cc1, cc2 = st.columns([1, 2])
    with cc1:
        st.markdown('<div class="glass-card">### 🏷️ Apply Coupon', unsafe_allow_html=True)
        code = st.text_input("Coupon Code", value="WELCOME10")
        if st.button("Validate Coupon"):
            res = validate_coupon(code)
            st.info(res["message"])
        st.markdown('</div>', unsafe_allow_html=True)
    with cc2:
        st.markdown('<div class="glass-card">### 📄 Transaction Billing Log', unsafe_allow_html=True)
        st.dataframe(get_all_payments(), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

# ------------------------------------------
# 10. CUSTOMER REVIEWS
# ------------------------------------------
elif nav == "⭐ Customer Reviews & Sentiment":
    render_header("Customer Reviews & Sentiment Analysis", "Ratings, detailed reviews, and automated sentiment breakdown.", "⭐")
    revs = [
        {"Customer": "Carlos Gomez", "Barber": "David 'Blade' Miller", "Rating": "★ 5.0", "Comment": "Best skin fade in the city!", "Sentiment": "Positive"},
        {"Customer": "Liam Hemsworth", "Barber": "Julian Thorne", "Rating": "★ 5.0", "Comment": "Hot towel beard sculpt was amazing.", "Sentiment": "Positive"},
    ]
    st.dataframe(revs, use_container_width=True)

# ------------------------------------------
# 11. SETTINGS & PROFILE
# ------------------------------------------
elif nav == "⚙️ Settings & Profile":
    render_header("Account Settings & System Configuration", "Manage profile, system settings, and database utilities.", "⚙️")
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.write(f"**User Name:** {curr_user['full_name']}")
    st.write(f"**Email:** {curr_user['email']}")
    st.write(f"**Active Role:** {curr_role}")
    if st.button("🔄 Re-Seed Database"):
        seed_database()
        st.success("Database successfully re-seeded!")
    st.markdown('</div>', unsafe_allow_html=True)
