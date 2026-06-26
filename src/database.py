"""
Database configuration and connection management.

This module provides PostgreSQL and Redis connection handling,
session management, and database initialization utilities.
"""

import os
import logging
from typing import Generator, Optional
from contextlib import contextmanager
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from sqlalchemy.exc import SQLAlchemyError
import redis
from redis.exceptions import RedisError

from src.models import Base

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DatabaseConfig:
    """Database configuration management."""

    def __init__(self):
        """Initialize database configuration from environment variables."""
        self.postgres_user = os.getenv("POSTGRES_USER", "salesagent")
        self.postgres_password = os.getenv("POSTGRES_PASSWORD", "salesagent123")
        self.postgres_host = os.getenv("POSTGRES_HOST", "localhost")
        self.postgres_port = os.getenv("POSTGRES_PORT", "5432")
        self.postgres_db = os.getenv("POSTGRES_DB", "salesintelligence")

        self.redis_host = os.getenv("REDIS_HOST", "localhost")
        self.redis_port = int(os.getenv("REDIS_PORT", "6379"))
        self.redis_db = int(os.getenv("REDIS_DB", "0"))
        self.redis_password = os.getenv("REDIS_PASSWORD", None)

        self.pool_size = int(os.getenv("DB_POOL_SIZE", "10"))
        self.max_overflow = int(os.getenv("DB_MAX_OVERFLOW", "20"))
        self.pool_timeout = int(os.getenv("DB_POOL_TIMEOUT", "30"))
        self.pool_recycle = int(os.getenv("DB_POOL_RECYCLE", "3600"))

    @property
    def database_url(self) -> str:
        """Get PostgreSQL database URL."""
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


class Database:
    """Database connection manager."""

    def __init__(self, config: Optional[DatabaseConfig] = None):
        """
        Initialize database manager.

        Args:
            config: Database configuration (uses default if None)
        """
        self.config = config or DatabaseConfig()
        self._engine = None
        self._session_factory = None
        self._redis_client = None

    @property
    def engine(self):
        """Get or create SQLAlchemy engine."""
        if self._engine is None:
            self._engine = create_engine(
                self.config.database_url,
                poolclass=QueuePool,
                pool_size=self.config.pool_size,
                max_overflow=self.config.max_overflow,
                pool_timeout=self.config.pool_timeout,
                pool_recycle=self.config.pool_recycle,
                pool_pre_ping=True,  # Verify connections before using
                echo=os.getenv("SQL_ECHO", "false").lower() == "true"
            )

            # Add event listeners for connection management
            @event.listens_for(self._engine, "connect")
            def receive_connect(dbapi_conn, connection_record):
                """Log database connections."""
                logger.debug("Database connection established")

            @event.listens_for(self._engine, "close")
            def receive_close(dbapi_conn, connection_record):
                """Log database disconnections."""
                logger.debug("Database connection closed")

        return self._engine

    @property
    def session_factory(self):
        """Get or create session factory."""
        if self._session_factory is None:
            self._session_factory = sessionmaker(
                bind=self.engine,
                autocommit=False,
                autoflush=False,
                expire_on_commit=False
            )
        return self._session_factory

    @property
    def redis_client(self) -> redis.Redis:
        """Get or create Redis client."""
        if self._redis_client is None:
            self._redis_client = redis.Redis(
                host=self.config.redis_host,
                port=self.config.redis_port,
                db=self.config.redis_db,
                password=self.config.redis_password,
                decode_responses=True,
                socket_timeout=5,
                socket_connect_timeout=5,
                retry_on_timeout=True,
                health_check_interval=30
            )

            # Test connection
            try:
                self._redis_client.ping()
                logger.info("Redis connection established")
            except RedisError as e:
                logger.error(f"Redis connection failed: {e}")
                raise

        return self._redis_client

    def get_session(self) -> Generator[Session, None, None]:
        """
        Get database session (for dependency injection).

        Yields:
            Database session
        """
        session = self.session_factory()
        try:
            yield session
            session.commit()
        except SQLAlchemyError as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()

    @contextmanager
    def session_scope(self):
        """
        Provide a transactional scope for database operations.

        Example:
            with db.session_scope() as session:
                session.add(new_lead)
        """
        session = self.session_factory()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database transaction failed: {e}")
            raise
        finally:
            session.close()

    def create_tables(self):
        """Create all database tables."""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created successfully")
        except SQLAlchemyError as e:
            logger.error(f"Failed to create database tables: {e}")
            raise

    def drop_tables(self):
        """Drop all database tables (use with caution)."""
        try:
            Base.metadata.drop_all(bind=self.engine)
            logger.info("Database tables dropped successfully")
        except SQLAlchemyError as e:
            logger.error(f"Failed to drop database tables: {e}")
            raise

    def health_check(self) -> dict:
        """
        Check database and cache health.

        Returns:
            Health status dictionary
        """
        health = {
            "postgres": False,
            "redis": False,
            "details": {}
        }

        # Check PostgreSQL
        try:
            with self.session_scope() as session:
                session.execute("SELECT 1")
            health["postgres"] = True
            health["details"]["postgres"] = "Connected"
        except Exception as e:
            health["details"]["postgres"] = f"Error: {str(e)}"

        # Check Redis
        try:
            self.redis_client.ping()
            health["redis"] = True
            health["details"]["redis"] = "Connected"
        except Exception as e:
            health["details"]["redis"] = f"Error: {str(e)}"

        return health

    def close(self):
        """Close all database connections."""
        if self._engine:
            self._engine.dispose()
            logger.info("Database engine disposed")

        if self._redis_client:
            self._redis_client.close()
            logger.info("Redis connection closed")


class CacheManager:
    """Redis cache manager for frequently accessed data."""

    def __init__(self, redis_client: redis.Redis):
        """
        Initialize cache manager.

        Args:
            redis_client: Redis client instance
        """
        self.redis = redis_client
        self.default_ttl = int(os.getenv("CACHE_TTL", "3600"))  # 1 hour

    def get(self, key: str) -> Optional[str]:
        """
        Get value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None
        """
        try:
            return self.redis.get(key)
        except RedisError as e:
            logger.error(f"Cache get error: {e}")
            return None

    def set(self, key: str, value: str, ttl: Optional[int] = None) -> bool:
        """
        Set value in cache.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (uses default if None)

        Returns:
            True if successful, False otherwise
        """
        try:
            return self.redis.setex(
                key,
                ttl or self.default_ttl,
                value
            )
        except RedisError as e:
            logger.error(f"Cache set error: {e}")
            return False

    def delete(self, key: str) -> bool:
        """
        Delete value from cache.

        Args:
            key: Cache key

        Returns:
            True if successful, False otherwise
        """
        try:
            return bool(self.redis.delete(key))
        except RedisError as e:
            logger.error(f"Cache delete error: {e}")
            return False

    def exists(self, key: str) -> bool:
        """
        Check if key exists in cache.

        Args:
            key: Cache key

        Returns:
            True if key exists, False otherwise
        """
        try:
            return bool(self.redis.exists(key))
        except RedisError as e:
            logger.error(f"Cache exists error: {e}")
            return False

    def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """
        Increment value in cache.

        Args:
            key: Cache key
            amount: Amount to increment

        Returns:
            New value or None
        """
        try:
            return self.redis.incrby(key, amount)
        except RedisError as e:
            logger.error(f"Cache increment error: {e}")
            return None

    def get_many(self, keys: list) -> dict:
        """
        Get multiple values from cache.

        Args:
            keys: List of cache keys

        Returns:
            Dictionary of key-value pairs
        """
        try:
            values = self.redis.mget(keys)
            return {k: v for k, v in zip(keys, values) if v is not None}
        except RedisError as e:
            logger.error(f"Cache get_many error: {e}")
            return {}

    def set_many(self, mapping: dict, ttl: Optional[int] = None) -> bool:
        """
        Set multiple values in cache.

        Args:
            mapping: Dictionary of key-value pairs
            ttl: Time to live in seconds

        Returns:
            True if successful, False otherwise
        """
        try:
            pipe = self.redis.pipeline()
            for key, value in mapping.items():
                pipe.setex(key, ttl or self.default_ttl, value)
            pipe.execute()
            return True
        except RedisError as e:
            logger.error(f"Cache set_many error: {e}")
            return False

    def clear_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching pattern.

        Args:
            pattern: Key pattern (e.g., "lead:*")

        Returns:
            Number of keys deleted
        """
        try:
            keys = self.redis.keys(pattern)
            if keys:
                return self.redis.delete(*keys)
            return 0
        except RedisError as e:
            logger.error(f"Cache clear_pattern error: {e}")
            return 0

    def get_stats(self) -> dict:
        """
        Get cache statistics.

        Returns:
            Cache statistics dictionary
        """
        try:
            info = self.redis.info()
            return {
                "used_memory_human": info.get("used_memory_human"),
                "connected_clients": info.get("connected_clients"),
                "total_commands_processed": info.get("total_commands_processed"),
                "keyspace_hits": info.get("keyspace_hits"),
                "keyspace_misses": info.get("keyspace_misses"),
                "hit_rate": (
                    info.get("keyspace_hits", 0) /
                    (info.get("keyspace_hits", 0) + info.get("keyspace_misses", 1))
                )
            }
        except RedisError as e:
            logger.error(f"Cache stats error: {e}")
            return {}


# Global database instance
db = Database()
cache_manager = CacheManager(db.redis_client)


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency for database session.

    Yields:
        Database session
    """
    yield from db.get_session()


def init_database():
    """Initialize database (create tables)."""
    logger.info("Initializing database...")
    db.create_tables()
    logger.info("Database initialization complete")


def close_database():
    """Close database connections."""
    logger.info("Closing database connections...")
    db.close()
    logger.info("Database connections closed")
