"""Spoločná HTTP komunikácia klienta so serverom."""
import requests


class ApiError(Exception):
    def __init__(self, status_code, detail):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


class ApiClient:
    def __init__(self, base_url: str, token: str | None = None):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.session = requests.Session()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.session.close()

    def request(self, method, path, *, params=None, json=None, files=None):
        headers = (
            {"Authorization": "Bearer " + self.token}
            if self.token else {}
        )

        try:
            response = self.session.request(
                method,
                self.base_url + path,
                headers=headers,
                params=params,
                json=json,
                files=files,
                timeout=60 if path.endswith("/import/csv") else 10,
            )
        except requests.RequestException as exc:
            raise ApiError(
                None,
                "Server je nedostupný. Skontrolujte, či je spustený, "
                "a skúste to znova.",
            ) from exc

        if not response.ok:
            try:
                detail = response.json().get(
                    "detail",
                    "Požiadavku sa nepodarilo spracovať.",
                )
            except ValueError:
                detail = "Požiadavku sa nepodarilo spracovať."

            if isinstance(detail, list):
                detail = "; ".join(
                    ".".join(
                        str(part)
                        for part in error.get("loc", [])
                        if part != "body"
                    )
                    + ": "
                    + error.get("msg", "Neplatná hodnota")
                    for error in detail
                )

            raise ApiError(response.status_code, str(detail))

        if response.status_code == 204:
            return None

        try:
            return response.json()
        except ValueError as exc:
            raise ApiError(
                response.status_code,
                "Server vrátil neplatnú odpoveď.",
            ) from exc