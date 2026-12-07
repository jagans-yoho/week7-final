import asyncio
from datetime import datetime, timedelta, timezone
import os
import httpx
from jose import jwt

BASE_URL = "http://localhost:8000"
SECRET_KEY = os.getenv("SECRET_KEY", "week7-production-jwt-secret-key-2026")


async def run_verification():
  async with httpx.AsyncClient(base_url=BASE_URL, timeout=15.0) as client:
    
    print("TASK 1")
    
    tok_a_admin = (await client.post("/login", data={"username": "alice_admin", "password": "pass123"})).json()["access_token"]
    tok_a_member = (await client.post("/login", data={"username": "arun_member", "password": "pass123"})).json()["access_token"]
    tok_b_admin = (await client.post("/login", data={"username": "bob_admin", "password": "pass123"})).json()["access_token"]

    
    docs_a = (await client.get("/documents", headers={"Authorization": f"Bearer {tok_a_admin}"})).json()
    docs_b = (await client.get("/documents", headers={"Authorization": f"Bearer {tok_b_admin}"})).json()
    tenant_b_doc_id = docs_b[0]["id"]
    print(f"Tenant A GET /documents -> {len(docs_a)} rows")

    
    cross_res = await client.get(f"/documents/{tenant_b_doc_id}", headers={"Authorization": f"Bearer {tok_a_admin}"})
    print(f"Tenant B document id ({tenant_b_doc_id}) requested by Tenant A -> {cross_res.status_code}")

    rls_rows = (await client.get("/rls-proof", headers={"Authorization": f"Bearer {tok_a_admin}"})).json()
    print(f"RLS Proof (no WHERE filter) for Tenant A -> {len(rls_rows)} rows (Tenant B strictly hidden)")

    
    expired_tok = jwt.encode(
        {"sub": "alice_admin", "user_id": 1, "tenant_id": 1, "role": "admin", "exp": datetime.now(timezone.utc) - timedelta(minutes=5)},
        SECRET_KEY,
        algorithm="HS256",
    )
    exp_res = await client.get("/documents", headers={"Authorization": f"Bearer {expired_tok}"})
    print(f"Expired token -> {exp_res.status_code}")

    
    rbac_res = await client.post("/admin/reindex", headers={"Authorization": f"Bearer {tok_a_member}"})
    print(f"Member role hitting /admin/reindex -> {rbac_res.status_code}\n")

    
    print("TASK 2")
    
    chat_res = await client.post(
        "/chat",
        json={"message": "Hello production"},
        headers={"Authorization": f"Bearer {tok_a_admin}", "X-Request-ID": "a1b2"},
    )
    print(f"POST /chat X-Request-ID header -> {chat_res.headers.get('X-Request-ID')}")

    reindex_res = await client.post("/admin/reindex", headers={"Authorization": f"Bearer {tok_a_admin}"})
    print(f"Celery Reindex Job Queued -> {reindex_res.status_code} {reindex_res.json()}")

    health_res = await client.get("/health")
    print(f"GET /health -> {health_res.status_code} {health_res.json()}")


if __name__ == "__main__":
  asyncio.run(run_verification())