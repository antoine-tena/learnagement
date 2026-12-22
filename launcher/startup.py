"""Ce qu'une instance lancée attend avant de servir, le même pour `start` et pour `e2e`."""

import asyncio

from launcher import compose, db
from launcher.access_urls import log_access_urls


async def prepare_stack() -> None:
    """Prépare la base (compte API, vues, administrateur) dès qu'elle répond, puis attend."""
    await db.wait_for_mysql_healthy()
    await db.ensure_api_user_with_retry()
    await db.sync_secondary_key_views_with_retry()
    await db.create_administrator_with_retry()
    await compose.wait_for_all_ready()
    await asyncio.to_thread(log_access_urls)
