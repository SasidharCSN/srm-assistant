from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from retrieval import engine_instance
import uvicorn
import logging
import os

# Feature Routers
import auth
import chats

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="SRM AI Assistant API (MongoDB Version)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static folder safely so Frontend can seamlessly load local Multimodal images
if not os.path.exists("static/images"):
    os.makedirs("static/images")
app.mount("/static", StaticFiles(directory="static"), name="static")

# Seamlessly inject modular endpoint routes
app.include_router(auth.router)
app.include_router(chats.router)

@app.on_event("startup")
async def startup_event():
    logging.info("Warming up Vector Database Framework...")
    engine_instance.build_index()

if __name__ == "__main__":
    print("\n" + "="*60)
    print(" MONGODB BACKEND ARCHITECTURE SECURED & LIVE!")
    print(" API Swagger Docs: http://127.0.0.1:8000/docs ")
    print("="*60 + "\n")
    uvicorn.run("main:app", host="127.0.0.1", port=8000)
