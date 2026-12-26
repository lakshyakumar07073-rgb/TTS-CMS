import pytest
from app.main import (
    create_app, db, Product, Order, OrderItem, AuditLog, ProductEvent
)

@pytest.fixture()
def client():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "AUTH_MODE": "demo",
    })
    with app.app_context():
        db.drop_all()
        db.create_all()
        db.session.add(Product(
            name="Test Rosary", description="test", category="Rosaries",
            occasion="Communion", price=10, stock=5
        ))
        db.session.commit()
    with app.test_client() as c:
        yield c
    with app.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


def signin(c, admin=False):
    c.get("/logout")
    return c.post("/login", data={
        "username": "admin1" if admin else "customer1",
        "password": "Admin123!" if admin else "Customer123!"
    }, follow_redirects=True)


def test_public_catalogue(client):
    r = client.get("/products")
    assert r.status_code == 200 and b"Test Rosary" in r.data


def test_product_detail_records_view_event(client):
    signin(client)
    r = client.get("/product/1")
    assert r.status_code == 200
    with client.application.app_context():
        assert ProductEvent.query.filter_by(event_type="VIEW").count() == 1


def test_cart_add_records_event_and_updates_quantity(client):
    signin(client)
    r = client.post("/cart/add/1", data={"quantity": 2}, follow_redirects=True)
    assert r.status_code == 200 and b"Shopping cart" in r.data
    with client.application.app_context():
        assert ProductEvent.query.filter_by(event_type="CART_ADD").count() == 1


def test_cart_update_and_remove(client):
    signin(client)
    client.post("/cart/add/1", data={"quantity": 2})
    with client.application.app_context():
        from app.main import CartItem
        item_id = CartItem.query.one().id
    r = client.post(f"/cart/update/{item_id}", data={"quantity": 3}, follow_redirects=True)
    assert r.status_code == 200 and b"Shopping cart" in r.data
    r = client.post(f"/cart/remove/{item_id}", follow_redirects=True)
    assert r.status_code == 200 and b"Your cart is empty" in r.data


def test_customer_checkout_creates_order_and_audit(client):
    signin(client)
    client.post("/cart/add/1", data={"quantity": 2})
    r = client.post("/checkout", follow_redirects=True)
    assert r.status_code == 200 and b"Order history" in r.data and b"TTS-" in r.data
    with client.application.app_context():
        order = Order.query.one()
        assert order.status == "PENDING"
        assert order.payment_mode == "SIMULATED"
        assert AuditLog.query.filter_by(action="CREATE_SIMULATED_ORDER").count() == 1
        assert db.session.get(Product, 1).stock == 3


def test_customer_cannot_access_admin(client):
    signin(client)
    assert client.get("/admin/products").status_code == 403
    assert client.get("/admin/analytics").status_code == 403
    assert client.get("/admin/audit").status_code == 403


def test_admin_create_product_writes_audit(client):
    signin(client, True)
    r = client.post("/admin/products", data={
        "name": "Demo Crucifix", "category": "Religious Figures",
        "occasion": "Confirmation", "price": "22.5", "stock": "8",
        "description": "demo"
    }, follow_redirects=True)
    assert r.status_code == 200 and b"Demo Crucifix" in r.data
    with client.application.app_context():
        assert AuditLog.query.filter_by(action="CREATE_PRODUCT").count() == 1


def test_admin_product_update_writes_audit(client):
    signin(client, True)
    r = client.post("/admin/products/1/update", data={
        "price": "12.50", "stock": "7", "active": "on"
    }, follow_redirects=True)
    assert r.status_code == 200
    with client.application.app_context():
        p = db.session.get(Product, 1)
        assert str(p.price) == "12.50" and p.stock == 7
        assert AuditLog.query.filter_by(action="UPDATE_PRODUCT").count() == 1


def test_admin_approve_order(client):
    signin(client)
    client.post("/cart/add/1", data={"quantity": 1})
    client.post("/checkout", follow_redirects=True)
    with client.application.app_context():
        oid = Order.query.one().id
    signin(client, True)
    r = client.post(f"/admin/orders/{oid}/decision", data={
        "decision": "APPROVED", "reason": "Verified"
    }, follow_redirects=True)
    assert r.status_code == 200
    with client.application.app_context():
        assert db.session.get(Order, oid).status == "APPROVED"
        assert AuditLog.query.filter_by(action="ORDER_APPROVED").count() == 1


def test_admin_reject_order_restores_stock(client):
    signin(client)
    client.post("/cart/add/1", data={"quantity": 2})
    client.post("/checkout", follow_redirects=True)
    with client.application.app_context():
        oid = Order.query.one().id
        assert db.session.get(Product, 1).stock == 3
    signin(client, True)
    r = client.post(f"/admin/orders/{oid}/decision", data={
        "decision": "REJECTED", "reason": "Not approved"
    }, follow_redirects=True)
    assert r.status_code == 200
    with client.application.app_context():
        assert db.session.get(Order, oid).status == "REJECTED"
        assert db.session.get(Product, 1).stock == 5
        assert AuditLog.query.filter_by(action="ORDER_REJECTED").count() == 1


def test_customer_order_history_is_scoped_to_user(client):
    signin(client)
    client.post("/cart/add/1", data={"quantity": 1})
    client.post("/checkout")
    with client.session_transaction() as sess:
        sess["user"] = {"sub": "different-customer", "name": "Other", "roles": ["customer"]}
    r = client.get("/orders")
    assert r.status_code == 200 and b"No orders" in r.data


def test_analytics_uses_recorded_events_and_displays_forecast(client):
    signin(client)
    client.get("/product/1")
    client.post("/cart/add/1", data={"quantity": 1})
    client.post("/checkout")
    signin(client, True)
    r = client.get("/admin/analytics")
    assert r.status_code == 200
    assert b"Product views: 1" in r.data
    assert b"Cart additions: 1" in r.data
    assert b"Seven-day demand baseline" in r.data


def test_audit_page_has_empty_state_and_then_records(client):
    signin(client, True)
    r = client.get("/admin/audit")
    assert r.status_code == 200
    assert b"No audit events recorded yet" in r.data
    client.post("/admin/products", data={
        "name": "Audit Test", "category": "Gifts", "occasion": "General",
        "price": "5", "stock": "3"
    })
    r = client.get("/admin/audit")
    assert b"CREATE_PRODUCT" in r.data


def test_invalid_demo_credentials_are_rejected(client):
    r = client.post("/login", data={"username": "admin1", "password": "wrong"}, follow_redirects=True)
    assert r.status_code == 200 and b"Invalid demo credentials" in r.data


def test_health(client):
    assert client.get("/health").json["status"] == "ok"
