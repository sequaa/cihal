from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(
    title="OPIc AI Server",
    description="AI Service for OPIc Training using LangChain & OpenAI/Gemini",
    version="0.1.0"
)

class HealthCheck(BaseModel):
    status: str = "ok"

@app.get("/", response_model=HealthCheck)
def health_check():
    return HealthCheck(status="ok")

@app.get("/api/v1/hello")
def hello_world():
    return {"message": "Hello from Python AI Server!"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
