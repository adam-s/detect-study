from fastapi import FastAPI

app = FastAPI(title="detect-study-backend")

@app.get("/health")
def health() -> dict[str, bool]:
  return {"ok": True}