from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes import auth, projects, matches, messages

app = FastAPI(title="You Have Value API")

# Allow frontend and iOS app to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Connect all routes
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(projects.router, prefix="/api/projects", tags=["Projects"])
app.include_router(matches.router, prefix="/api/matches", tags=["Matches"])
app.include_router(messages.router, prefix="/api/messages", tags=["Messages"])

@app.get("/")
def root():
    return {"message": "You Have Value API is running! 🚀"}

@app.get("/api/health")
def health():
    return {"status": "healthy", "app": "You Have Value"}