
import pytest

from app import app
from database import init_db


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_database = tmp_path / "test_blogspace.db"

    monkeypatch.setattr(
        "database.DATABASE_NAME",
        str(test_database)
    )

    monkeypatch.setattr(
        "app.get_db_connection",
        lambda: __import__("database").get_db_connection()
    )

    init_db()

    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


def login_test_user(client):
    client.post("/register", data={
        "username": "testuser",
        "password": "TestPassword123!"
    })

    client.post("/login", data={
        "username": "testuser",
        "password": "TestPassword123!"
    })


def test_user_registration(client):
    response = client.post("/register", data={
        "username": "testuser",
        "password": "TestPassword123!"
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Account created successfully" in response.data


def test_user_login(client):
    login_test_user(client)

    response = client.get("/dashboard")

    assert response.status_code == 200
    assert b"Dashboard" in response.data


def test_invalid_login(client):
    response = client.post("/login", data={
        "username": "wronguser",
        "password": "WrongPassword123!"
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Invalid username or password" in response.data


def test_create_post(client):
    login_test_user(client)

    response = client.post("/create-post", data={
        "title": "Automated Test Post",
        "body": "Testing post creation."
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Automated Test Post" in response.data


def test_search_posts(client):
    login_test_user(client)

    client.post("/create-post", data={
        "title": "Playwright Testing",
        "body": "Testing search functionality."
    })

    response = client.get("/dashboard?search=Playwright")

    assert response.status_code == 200
    assert b"Playwright Testing" in response.data


def test_edit_post(client):
    login_test_user(client)

    client.post("/create-post", data={
        "title": "Original Title",
        "body": "Original content."
    })

    from database import get_db_connection
    connection = get_db_connection()

    post = connection.execute(
        "SELECT Post_ID FROM Posts WHERE Post_Title = ?",
        ("Original Title",)
    ).fetchone()

    connection.close()

    response = client.post(
        f"/edit-post/{post['Post_ID']}",
        data={
            "title": "Updated Title",
            "body": "Updated content."
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Updated Title" in response.data


def test_delete_post(client):
    login_test_user(client)

    client.post("/create-post", data={
        "title": "Post to Delete",
        "body": "This post should be deleted."
    })

    from database import get_db_connection
    connection = get_db_connection()

    post = connection.execute(
        "SELECT Post_ID FROM Posts WHERE Post_Title = ?",
        ("Post to Delete",)
    ).fetchone()

    connection.close()

    response = client.post(
        f"/delete-post/{post['Post_ID']}",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Post to Delete" not in response.data
