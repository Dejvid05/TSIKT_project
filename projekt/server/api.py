from fastapi import FastAPI

app = FastAPI(title="Moje financie")


@app.get("/health")
def health():
    return {"status": "ok", "aplikacia": "Moje financie"}