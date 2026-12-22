from fastapi import FastAPI

app = FastAPI(title="Banking AI Platform",
    description="This is a platform for banking AI",
    version="0.1.0")


@app.get("/")
def root():
    return {"message": "server has started"}


@app.get("/health")
async def health_check():
    return {
        "status":"ok",
        "message": "Banking AI Platform is running",
        "features": ["Banking AI Platform API"],
    }