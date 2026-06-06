from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_register_login_and_post_crud():
	# register
	r = client.post('/api/auth/register', json={"email": "a@b.com", "password": "p@ssw0rd"})
	assert r.status_code in (200, 400)  # allow already exists
	# login
	r = client.post('/api/auth/login', json={"email": "a@b.com", "password": "p@ssw0rd"})
	assert r.status_code == 200
	token = r.json()["access_token"]
	headers = {"Authorization": f"Bearer {token}"}
	# create post
	r = client.post('/api/forum/posts', json={"title": "t1", "content": "c1"}, headers=headers)
	assert r.status_code in (201, 200)
	pid = r.json()["id"]
	# list
	r = client.get('/api/forum/posts?limit=5&offset=0')
	assert r.status_code == 200
	# get detail
	r = client.get(f'/api/forum/posts/{pid}')
	assert r.status_code == 200
	# delete
	r = client.delete(f'/api/forum/posts/{pid}', headers=headers)
	assert r.status_code in (204, 200)


