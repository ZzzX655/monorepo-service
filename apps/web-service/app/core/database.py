from app.core.config import db_settings
from sqlalchemy.ext.asyncio import create_async_engine
from app.core.singleton import SingletonMeta
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession


class Engine(metaclass=SingletonMeta):

    def __new__(cls):
        config = {
            "pool_size": 10,  # 连接池维持的连接数
            "max_overflow": 20,  # 池满后额外可创建的连接数
            "pool_pre_ping": True,  # 每次连接前检查是否存活
            "echo": False,  # 是否打印 SQL 日志
        }
        dsn = (
            "postgresql+asyncpg://"
            f"{db_settings.user}:{db_settings.password}"
            f"@{db_settings.host}:{db_settings.port}/{db_settings.name}"
        )
        engine = create_async_engine(dsn, **config)

        return engine


class SessionFactory(metaclass=SingletonMeta):

    def __new__(cls):
        engine = Engine()
        session_factory = async_sessionmaker(
            engine,
            class_=AsyncSession,  # 明确指定使用异步 Session
            expire_on_commit=False,
            autoflush=True,
        )
        return session_factory


async def get_db():
    # session_factory = SessionFactory()
    # async with session_factory() as session:
    #     try:
    #         yield session
    #     except Exception:
    #         await session.rollback()
    #         raise
    session = SessionFactory()()
    session.begin()
    try:
        yield session
    except:
        await session.rollback()
        raise
    else:
        await session.commit()
    finally:
        await session.close()
