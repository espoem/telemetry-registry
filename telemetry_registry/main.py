from fastapi import FastAPI

app = FastAPI(title="Telemetry Registry")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
