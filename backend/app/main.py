import os
import time
import urllib.parse
from typing import Optional
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.metrics import (
    ACTIVE_PRODUCTS_GAUGE,
    HTTP_REQUEST_DURATION_SECONDS,
    HTTP_REQUESTS_TOTAL,
    ORDERS_CREATED_TOTAL,
    ORDERS_REVENUE_TOTAL,
)

app = FastAPI(
    title="ArbShop Backend API",
    description="Backend ArbShop (catalogue arbitrage/entraînement, commandes, WhatsApp, admin & métriques Prometheus)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

WHATSAPP_DEFAULT_NUMBER = os.getenv("WHATSAPP_NUMBER", "237600000000")
ADMIN_ACCESS_CODE = os.getenv("ADMIN_ACCESS_CODE", "ARBSHOP-ADMIN-2026")

PRODUCTS = [
    {"id": 1, "name": "Sifflet d'arbitre professionnel", "category": "Arbitrage", "price": 5000, "stock": 40, "image": "/images/sifflet.jpg"},
    {"id": 2, "name": "Cartons jaune & rouge + carnet", "category": "Arbitrage", "price": 3500, "stock": 55, "image": "/images/cartons.jpg"},
    {"id": 3, "name": "Maillot d'arbitre", "category": "Tenue", "price": 15000, "stock": 25, "image": "/images/maillot-arbitre.jpg"},
    {"id": 4, "name": "Short d'arbitre", "category": "Tenue", "price": 9000, "stock": 30, "image": "/images/short-arbitre.jpg"},
    {"id": 5, "name": "Tenue complète d'arbitre", "category": "Tenue", "price": 22000, "stock": 18, "image": "/images/tenue-arbitre.jpg"},
    {"id": 6, "name": "Drapeau de touche assistant", "category": "Arbitrage", "price": 8500, "stock": 20, "image": "/images/drapeau.jpg"},
    {"id": 7, "name": "Chronomètre sportif digital", "category": "Arbitrage", "price": 7500, "stock": 35, "image": "/images/chronometre.jpg"},
    {"id": 8, "name": "Tableau tactique", "category": "Coaching", "price": 12000, "stock": 15, "image": "/images/tableau-tactique.jpg"},
    {"id": 9, "name": "Ballon de football", "category": "Ballons", "price": 14000, "stock": 22, "image": "/images/ballon-football.jpg"},
    {"id": 10, "name": "Cônes d'entraînement", "category": "Entraînement", "price": 6000, "stock": 50, "image": "/images/cones.jpg"},
    {"id": 11, "name": "Échelle d'agilité", "category": "Entraînement", "price": 11000, "stock": 16, "image": "/images/echelle-agilite.jpg"},
    {"id": 12, "name": "Haies d'entraînement", "category": "Entraînement", "price": 13500, "stock": 14, "image": "/images/haies-entrainement.jpg"},
]

ACTIVE_PRODUCTS_GAUGE.set(len(PRODUCTS))
ORDERS: list[dict] = []


class OrderItem(BaseModel):
    product_id: int
    quantity: int = 1


class OrderCreate(BaseModel):
    customer_name: str
    phone_whatsapp: Optional[str] = None
    city: Optional[str] = "Douala"
    items: list[OrderItem]


class ProductCreate(BaseModel):
    name: str
    category: str
    price: int
    stock: int = 10
    image: str = "/images/sifflet.jpg"


class AdminAuthRequest(BaseModel):
    admin_code: str


@app.middleware("http")
async def monitor_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time

    endpoint = request.url.path
    if endpoint != "/metrics":
        HTTP_REQUESTS_TOTAL.labels(
            method=request.method,
            endpoint=endpoint,
            status_code=str(response.status_code),
        ).inc()
        HTTP_REQUEST_DURATION_SECONDS.labels(
            method=request.method,
            endpoint=endpoint,
        ).observe(duration)

    return response


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "arbshop-backend",
        "products_count": len(PRODUCTS),
        "orders_count": len(ORDERS),
    }


@app.get("/api/products")
def get_products(category: Optional[str] = None, search: Optional[str] = None):
    results = PRODUCTS
    if category and category.lower() != "all":
        results = [p for p in results if p["category"].lower() == category.lower()]
    if search:
        term = search.lower()
        results = [p for p in results if term in p["name"].lower() or term in p["category"].lower()]
    return {"count": len(results), "products": results}


@app.get("/api/products/{product_id}")
def get_product(product_id: int):
    for product in PRODUCTS:
        if product["id"] == product_id:
            return product
    raise HTTPException(status_code=404, detail="Produit introuvable")


@app.post("/api/products", status_code=201)
def create_product(payload: ProductCreate):
    new_id = max([p["id"] for p in PRODUCTS], default=0) + 1
    product = {
        "id": new_id,
        "name": payload.name,
        "category": payload.category,
        "price": payload.price,
        "stock": payload.stock,
        "image": payload.image,
    }
    PRODUCTS.append(product)
    ACTIVE_PRODUCTS_GAUGE.set(len(PRODUCTS))
    return {"message": "Produit ajouté au catalogue ArbShop", "product": product}


@app.post("/api/orders", status_code=201)
def create_order(order: OrderCreate):
    if not order.items:
        raise HTTPException(status_code=400, detail="La commande doit contenir au moins un article")

    product_map = {p["id"]: p for p in PRODUCTS}
    total_amount = 0
    detailed_items = []

    for item in order.items:
        prod = product_map.get(item.product_id)
        if not prod:
            raise HTTPException(status_code=404, detail=f"Produit ID {item.product_id} introuvable")
        if item.quantity <= 0:
            raise HTTPException(status_code=400, detail="La quantité doit être supérieure à 0")

        line_total = prod["price"] * item.quantity
        total_amount += line_total
        detailed_items.append({
            "product_id": prod["id"],
            "name": prod["name"],
            "unit_price": prod["price"],
            "quantity": item.quantity,
            "line_total": line_total,
        })

    new_order = {
        "id": len(ORDERS) + 1,
        "customer_name": order.customer_name,
        "phone_whatsapp": order.phone_whatsapp,
        "city": order.city,
        "items": detailed_items,
        "total_amount": total_amount,
        "currency": "FCFA",
        "status": "confirmed",
    }
    ORDERS.append(new_order)

    ORDERS_CREATED_TOTAL.inc()
    ORDERS_REVENUE_TOTAL.inc(total_amount)

    summary_lines = [
        f"Bonjour ArbShop, nouvelle commande #{new_order['id']} de {order.customer_name} ({order.city}):"
    ]
    for it in detailed_items:
        summary_lines.append(f"- {it['quantity']}x {it['name']} ({it['line_total']} FCFA)")
    summary_lines.append(f"Total: {total_amount} FCFA")
    encoded_text = urllib.parse.quote("\n".join(summary_lines))
    whatsapp_url = f"https://wa.me/{WHATSAPP_DEFAULT_NUMBER}?text={encoded_text}"

    return {
        "message": "Commande enregistrée avec succès",
        "order": new_order,
        "whatsapp_order_url": whatsapp_url,
    }


@app.get("/api/orders")
def list_orders():
    return {"count": len(ORDERS), "orders": ORDERS}


@app.post("/api/admin/login")
def admin_login(auth: AdminAuthRequest):
    if auth.admin_code != ADMIN_ACCESS_CODE:
        raise HTTPException(status_code=401, detail="Identifiant administrateur invalide")
    return {
        "authenticated": True,
        "role": "admin",
        "dashboard_summary": {
            "products_count": len(PRODUCTS),
            "orders_count": len(ORDERS),
            "total_revenue_fcfa": sum(o["total_amount"] for o in ORDERS),
        },
    }


@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


# Optionnel : servir un frontend statique placé dans backend/static (index.html + images/)
STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.isdir(STATIC_DIR):
    images_dir = os.path.join(STATIC_DIR, "images")
    if os.path.isdir(images_dir):
        app.mount("/images", StaticFiles(directory=images_dir), name="images")

    @app.get("/")
    def serve_index():
        index_path = os.path.join(STATIC_DIR, "index.html")
        if os.path.isfile(index_path):
            return FileResponse(index_path)
        return {"message": "ArbShop Backend actif. Consultez /docs ou /api/products"}
