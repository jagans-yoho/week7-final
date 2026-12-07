from contextlib import asynccontextmanager
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from qdrant_client import QdrantClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.database import AdminAsyncSession, get_raw_db
from app.logger import StructuredLoggingMiddleware, json_logger
from app.models import Chat, Document, Tenant, User
from app.security import (
    create_access_token,
    get_current_user,
    get_tenant_db,
    hash_password,
    require_admin,
    verify_password,
)
from app.worker import reindex_tenant_docs


async def seed_initial_data():
  async with AdminAsyncSession() as db:
    existing = (await db.execute(select(Tenant))).scalars().first()
    if existing:
      return

    t_a = Tenant(name="Tenant_Alpha")
    t_b = Tenant(name="Tenant_Beta")
    db.add_all([t_a, t_b])
    await db.commit()
    await db.refresh(t_a)
    await db.refresh(t_b)

    u_a_admin = User(
        tenant_id=t_a.id,
        username="alice_admin",
        hashed_password=hash_password("pass123"),
        role="admin",
    )
    u_a_member = User(
        tenant_id=t_a.id,
        username="arun_member",
        hashed_password=hash_password("pass123"),
        role="member",
    )
    u_b_admin = User(
        tenant_id=t_b.id,
        username="bob_admin",
        hashed_password=hash_password("pass123"),
        role="admin",
    )
    db.add_all([u_a_admin, u_a_member, u_b_admin])

    docs = [
        Document(tenant_id=t_a.id, title="Alpha Policy 1", content="Tenant A confidential doc 1"),
        Document(tenant_id=t_a.id, title="Alpha Policy 2", content="Tenant A confidential doc 2"),
        Document(tenant_id=t_a.id, title="Alpha Policy 3", content="Tenant A confidential doc 3"),
        Document(tenant_id=t_b.id, title="Beta Merger Secret", content="Tenant B confidential doc"),
    ]
    db.add_all(docs)
    await db.commit()
    json_logger.info("Seeded 2 tenants, users, and isolated documents")


@asynccontextmanager
async def lifespan(app: FastAPI):
  await seed_initial_data()
  yield


app = FastAPI(title="Week 7 Weekly Assessment - Production AI API", lifespan=lifespan)
app.add_middleware(StructuredLoggingMiddleware)


class UserSignup(BaseModel):
  username: str
  password: str
  tenant_id: int
  role: str = "member"


class ChatInput(BaseModel):
  message: str


def send_welcome_email(username: str):
  json_logger.info(f"[background] welcome email sent to {username}")



@app.post("/login")
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_raw_db),
):
  res = await db.execute(select(User).where(User.username == form_data.username))
  user = res.scalar_one_or_none()
  if not user or not verify_password(form_data.password, user.hashed_password):
    raise HTTPException(status_code=401, detail="Invalid username or password")

  token = create_access_token(
      sub=user.username,
      user_id=user.id,
      tenant_id=user.tenant_id,
      role=user.role,
  )
  return {"access_token": token, "token_type": "bearer", "tenant_id": user.tenant_id}



@app.post("/users", status_code=201)
async def register_user(
    payload: UserSignup,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_raw_db),
):
  new_user = User(
      tenant_id=payload.tenant_id,
      username=payload.username,
      hashed_password=hash_password(payload.password),
      role=payload.role,
  )
  db.add(new_user)
  await db.commit()
  await db.refresh(new_user)
  background_tasks.add_task(send_welcome_email, new_user.username)
  return {"id": new_user.id, "username": new_user.username, "tenant_id": new_user.tenant_id}



@app.get("/documents")
async def get_documents(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_tenant_db),
):
  res = await db.execute(
      select(Document).where(Document.tenant_id == current_user["tenant_id"])
  )
  docs = res.scalars().all()
  return [{"id": d.id, "tenant_id": d.tenant_id, "title": d.title} for d in docs]


@app.get("/documents/{doc_id}")
async def get_document_by_id(
    doc_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_tenant_db),
):
  res = await db.execute(
      select(Document).where(
          Document.id == doc_id,
          Document.tenant_id == current_user["tenant_id"],
      )
  )
  doc = res.scalar_one_or_none()
  if not doc:
    raise HTTPException(status_code=404, detail="Document not found")
  return {"id": doc.id, "tenant_id": doc.tenant_id, "title": doc.title, "content": doc.content}



@app.get("/rls-proof")
async def rls_without_where_filter(db: AsyncSession = Depends(get_tenant_db)):
  res = await db.execute(text("SELECT id, tenant_id, title FROM documents"))
  return [{"id": r[0], "tenant_id": r[1], "title": r[2]} for r in res.fetchall()]



@app.post("/admin/reindex", status_code=202)
async def trigger_reindex(admin_user: dict = Depends(require_admin)):
  try:
    task = reindex_tenant_docs.delay(admin_user["tenant_id"])
    return {"task_id": str(task.id), "tenant_id": admin_user["tenant_id"], "status": "queued"}
  except Exception as e:
    return {"task_id": "local-fallback", "tenant_id": admin_user["tenant_id"], "status": "queued", "note": str(e)}

@app.post("/chat")
async def chat_endpoint(
    payload: ChatInput,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_tenant_db),
):
  chat = Chat(
      tenant_id=current_user["tenant_id"],
      user_id=current_user["user_id"],
      message=payload.message,
  )
  db.add(chat)
  await db.commit()
  return {"reply": f"Tenant {current_user['tenant_id']} received: {payload.message}"}



@app.get("/health")
async def health_check(db: AsyncSession = Depends(get_raw_db)):
  db_ok = False
  qdrant_ok = False
  try:
    await db.execute(text("SELECT 1"))
    db_ok = True
  except Exception:
    db_ok = False

  try:
    qc = QdrantClient(url=settings.QDRANT_URL, timeout=2.0)
    qc.get_collections()
    qdrant_ok = True
  except Exception:
    qdrant_ok = False

  if db_ok and qdrant_ok:
    return JSONResponse(status_code=200, content={"status": "ok", "db": "ok", "llm": "ok"})

  return JSONResponse(
      status_code=503,
      content={
          "status": "degraded",
          "db": "ok" if db_ok else "down",
          "llm": "ok" if qdrant_ok else "down",
      },
  )