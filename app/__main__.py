"""Entry point: `python -m app` serves on $PORT with JSON logs."""

import uvicorn

from app.config import Settings
from app.log import configure_logging

if __name__ == "__main__":
    settings = Settings()  # type: ignore[call-arg]  # read from the environment
    configure_logging(settings.log_level)
    uvicorn.run(
        "app.main:create_app",
        factory=True,
        host="0.0.0.0",  # noqa: S104 - the container port is the only way in
        port=settings.port,
        log_config=None,  # keep the JSON handler set up above
        access_log=False,  # app.main logs requests itself
        proxy_headers=True,
        forwarded_allow_ips="*",
        server_header=False,
    )
