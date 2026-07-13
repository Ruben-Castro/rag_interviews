from supabase import Client, create_client


class SupabasePdfStorage:
    def __init__(
        self,
        url: str,
        service_role_key: str,
        bucket: str,
    ) -> None:
        self._client: Client = create_client(
            url,
            service_role_key,
        )
        self._bucket = bucket

    def upload(
        self,
        path: str,
        contents: bytes,
    ) -> str:
        self._client.storage.from_(self._bucket).upload(
            path=path,
            file=contents,
            file_options={
                "content-type": "application/pdf",
                "upsert": "false",
            },
        )

        return path
