from typing import Any
from uuid import UUID


class SupabaseQueryRepository:
    def __init__(self, client: Any) -> None:
        self.client = client

    def store(self, **values: Any) -> UUID:
        sources = values.pop("sources", [])
        row = self.client.table("rag_queries").insert(values).execute().data[0]
        query_id = UUID(row["id"])
        if sources:
            self.client.table("rag_query_sources").insert(
                [{"query_id": str(query_id), **source} for source in sources]
            ).execute()
        return query_id
