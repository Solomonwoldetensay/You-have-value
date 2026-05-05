from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from database import get_db
from middleware.auth import get_current_user

router = APIRouter()

# Model
class ProjectModel(BaseModel):
    title: str
    description: str
    category: str
    looking_for: str  # "collaborator", "investor", "both"
    video_url: Optional[str] = None

# Post a new idea
@router.post("/")
def create_project(data: ProjectModel, db=Depends(get_db), user=Depends(get_current_user)):
    cursor = db.cursor()
    cursor.execute(
        """INSERT INTO projects (user_id, title, description, category, looking_for, video_url)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
        (user["id"], data.title, data.description, data.category, data.looking_for, data.video_url)
    )
    db.commit()
    project_id = cursor.fetchone()["id"]
    return {"message": "Idea posted successfully!", "project_id": project_id}

# Get all projects (the feed)
@router.get("/")
def get_projects(db=Depends(get_db), user=Depends(get_current_user)):
    cursor = db.cursor()
    cursor.execute("""
        SELECT p.*, u.name as creator_name
        FROM projects p
        JOIN users u ON p.user_id = u.id
        WHERE p.user_id != %s
        ORDER BY p.created_at DESC
    """, (user["id"],))
    projects = cursor.fetchall()
    return {"projects": projects}

# Get single project
@router.get("/{project_id}")
def get_project(project_id: int, db=Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("""
        SELECT p.*, u.name as creator_name
        FROM projects p
        JOIN users u ON p.user_id = u.id
        WHERE p.id = %s
    """, (project_id,))
    project = cursor.fetchone()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"project": project}

# Get my projects
@router.get("/my/projects")
def get_my_projects(db=Depends(get_db), user=Depends(get_current_user)):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM projects WHERE user_id = %s ORDER BY created_at DESC", (user["id"],))
    projects = cursor.fetchall()
    return {"projects": projects}

# Delete project
@router.delete("/{project_id}")
def delete_project(project_id: int, db=Depends(get_db), user=Depends(get_current_user)):
    cursor = db.cursor()
    cursor.execute("DELETE FROM projects WHERE id = %s AND user_id = %s", (project_id, user["id"]))
    db.commit()
    return {"message": "Project deleted successfully!"}