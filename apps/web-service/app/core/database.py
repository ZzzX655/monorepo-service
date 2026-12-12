from app.core.config import db_settings, log_settings
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import event
import time
from app.core.singleton import SingletonMeta
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession, AsyncEngine

_query_start_times: dict[int, float] = {}


def _register_db_events(engine: AsyncEngine) -> None:
    from app.core.logger.db_log import DBLog

    @event.listens_for(engine.sync_engine, "before_cursor_execute")
    def _before_cursor_execute(
        conn, cursor, statement, parameters, context, executemany
    ):
        _query_start_times[id(context)] = time.perf_counter()

    @event.listens_for(engine.sync_engine, "after_cursor_execute")
    def _after_cursor_execute(
        conn, cursor, statement, parameters, context, executemany
    ):
        start = _query_start_times.pop(id(context), None)
        if start is None:
            return
        duration = (time.perf_counter() - start) * 1000
        if duration >= log_settings.slow_query_threshold:
            DBLog(
                message="慢查询",
                sql=statement,
                params=str(parameters),
                duration_ms=round(duration, 2),
            ).warning()
        else:
            DBLog(
                message="SQL执行",
                sql=statement,
                params=str(parameters),
                duration_ms=round(duration, 2),
            ).debug()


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
        _register_db_events(engine)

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
    session_factory = SessionFactory()
    async with session_factory() as session:
        try:
            yield session
        except:
            await session.rollback()
            raise
        else:
            await session.commit()
