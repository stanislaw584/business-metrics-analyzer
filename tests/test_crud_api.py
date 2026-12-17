from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from src.api.dependencies import get_uow
from src.api.main import app
from src.uow import UnitOfWork


def test_crud_and_http_errors(session):
    factory = sessionmaker(session.get_bind())
    app.dependency_overrides[get_uow] = lambda: UnitOfWork(factory)
    try:
        with TestClient(app) as client:
            for resource in ("sales", "managers", "products"):
                assert client.get(f"/{resource}/{10**21}").status_code == 422
            manager = {"username": "maria", "email": "maria@example.com", "password": "test_only_123"}
            product = {"name": "Chair", "category": "Furniture", "price": "50.00"}
            response = client.post("/managers", json=manager)
            assert response.status_code == 201
            manager_id = response.json()["id"]
            assert "password" not in response.json()
            assert client.post("/managers", json=manager).status_code == 409
            response = client.post("/products", json=product)
            assert response.status_code == 201
            product_id = response.json()["id"]
            sale = {"sale_date": "2026-03-01", "month": "2026-03", "revenue": "56", "cost": "20",
                    "orders_count": 2, "manager_id": manager_id, "product_id": product_id}
            response = client.post("/sales", json=sale)
            assert response.status_code == 201
            sale_id = response.json()["id"]
            assert client.get("/sales", params={"month": "2026-03"}).json()[0]["id"] == sale_id
            assert client.get("/sales", params={"month": "2026-13"}).status_code == 422
            assert client.get(f"/sales/{sale_id}").status_code == 200
            assert client.put(f"/sales/{sale_id}", json={"cost": 21}).status_code == 200
            assert client.put(f"/sales/{sale_id}", json={"revenue": None}).status_code == 422
            assert client.post("/sales", json=dict(sale, revenue=0)).status_code == 422
            assert client.post("/sales", json=dict(sale, product_id=999)).json()["field"] == "product_id"
            assert client.delete(f"/managers/{manager_id}").status_code == 409
            assert client.delete(f"/products/{product_id}").status_code == 409
            assert client.delete(f"/sales/{sale_id}").status_code == 204
            assert client.get(f"/sales/{sale_id}").status_code == 404
            assert client.get(f"/products/{product_id}").status_code == 200
            assert client.get("/products").json()[0]["id"] == product_id
            assert client.put(f"/products/{product_id}", json=dict(product, price=48)).status_code == 200
            assert client.get(f"/managers/{manager_id}").status_code == 200
            assert client.get("/managers").json()[0]["id"] == manager_id
            assert client.put(f"/managers/{manager_id}", json={"username": "new", "email": manager["email"]}).status_code == 200
            assert client.delete(f"/products/{product_id}").status_code == 204
            assert client.delete(f"/managers/{manager_id}").status_code == 204
    finally:
        app.dependency_overrides.pop(get_uow)
