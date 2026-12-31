"""Lazy PyMongo Async client construction with explicit configuration checks."""
from pymongo import AsyncMongoClient

from odei_api.config import Settings, get_settings


class MongoConfigurationError(RuntimeError):
    """Raised when MongoDB configuration is missing."""


def create_mongo_client(settings: Settings | None = None) -> tuple[AsyncMongoClient, str]:
    """Create a client without connecting; callers own its async lifecycle."""
    config = settings or get_settings()
    if config.mongodb_uri is None or not config.mongodb_uri.get_secret_value():
        raise MongoConfigurationError("MONGODB_URI is not configured")
    database_name = config.mongodb_database.strip()
    if not database_name:
        raise MongoConfigurationError("MONGODB_DATABASE must not be empty")
    client = AsyncMongoClient(
        config.mongodb_uri.get_secret_value(),
        maxPoolSize=config.mongodb_max_pool_size,
        minPoolSize=config.mongodb_min_pool_size,
        waitQueueTimeoutMS=config.mongodb_wait_queue_timeout_ms,
        connectTimeoutMS=config.mongodb_connect_timeout_ms,
        serverSelectionTimeoutMS=config.mongodb_server_selection_timeout_ms,
        socketTimeoutMS=config.mongodb_socket_timeout_ms,
    )
    return client, database_name
