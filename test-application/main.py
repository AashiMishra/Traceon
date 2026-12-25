
import sys
import os
import asyncio

sys.path.append(
    os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "monitoring-sdk"
        )
    )
)

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from traceon_sdk import TraceonMiddleware


app = FastAPI(title="Traceon Test E-commerce App")

app.add_middleware(
    TraceonMiddleware,
    application_name="Traceon-Test-Ecommerce",
    traceon_url="http://127.0.0.1:8000"
)


@app.get("/")
def home():
    return {
        "application": "Traceon Test E-commerce",
        "status": "running"
    }


@app.get("/products")
def get_products():
    return {
        "products": [
            {"id": 1, "name": "Laptop", "price": 55000},
            {"id": 2, "name": "Phone", "price": 25000},
            {"id": 3, "name": "Headphones", "price": 2000}
        ]
    }


@app.post("/orders")
def create_order():
    return {
        "message": "Order created successfully",
        "order_id": 101
    }


@app.get("/slow")
async def slow_api():
    await asyncio.sleep(5)

    return {
        "message": "Slow API response",
        "response_time": "5 seconds"
    }


@app.get("/fail")
def failed_api():
    return JSONResponse(
        status_code=500,
        content={"error": "Database connection failed"}
    )


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/crash")
def crash():
    raise ValueError("Traceon stack trace test")


@app.get("/crash-two")
def crash_two():
    raise RuntimeError("Traceon second incident test")


# Intentional business logic bug for patch testing
@app.get("/discount")
def calculate_discount(price: float, discount_percent: float):

    # BUG: Missing division by 100
    discount = price * discount_percent

    final_price = price - discount

    return {
        "original_price": price,
        "discount_percent": discount_percent,
        "final_price": final_price
    }
