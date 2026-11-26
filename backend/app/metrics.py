from prometheus_client import Counter, Gauge, Histogram

HTTP_REQUESTS_TOTAL = Counter(
    "arbshop_http_requests_total",
    "Total des requêtes HTTP reçues par le backend ArbShop",
    ["method", "endpoint", "status_code"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "arbshop_http_request_duration_seconds",
    "Durée de traitement des requêtes HTTP en secondes",
    ["method", "endpoint"],
)

ORDERS_CREATED_TOTAL = Counter(
    "arbshop_orders_created_total",
    "Nombre total de commandes créées sur ArbShop",
)

ORDERS_REVENUE_TOTAL = Counter(
    "arbshop_orders_revenue_total",
    "Montant total cumulé des commandes ArbShop (FCFA)",
)

ACTIVE_PRODUCTS_GAUGE = Gauge(
    "arbshop_active_products_count",
    "Nombre de produits actifs dans le catalogue ArbShop",
)
