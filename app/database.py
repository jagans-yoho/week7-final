from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base
from app.config import settings

admin_engine = create_async_engine(settings.ADMIN_DATABASE_URL, pool_size=5, max_overflow=5)
app_engine = create_async_engine(settings.APP_DATABASE_URL, pool_size=10, max_overflow=5)

AdminAsyncSession = async_sessionmaker(bind=admin_engine, class_=AsyncSession, expire_on_commit=False)
AppAsyncSession = async_sessionmaker(bind=app_engine, class_=AsyncSession, expire_on_commit=False)

Base = declarative_base()


async def get_raw_db():
  async with AppAsyncSession() as session:
    yield session