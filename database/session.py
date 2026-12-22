from sqlalchemy.ext.asyncio import(
    AsyncSession,
    AsyncEngine,
    async_sessionmaker,
    create_async_engine
)
from local_settings import DATABASE_URL


engine: AsyncEngine = create_async_engine(DATABASE_URL, echo=True)

async_session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)