from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import get_db
from middleware.auth import get_current_user

router = APIRouter()

# Model
class SwipeModel(BaseModel):
    project_id: int
    action: str  # "collab", "invest", "skip"

# Swipe on a project
@router.post("/swipe")
def swipe(data: SwipeModel, db=Depends(get_db), user=Depends(get_current_user)):
    cursor = db.cursor()

    # Check if already swiped
    cursor.execute(
        "SELECT id FROM swipes WHERE user_id = %s AND project_id = %s",
        (user["id"], data.project_id)
    )
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail="Already swiped on this project")

    # Save the swipe
    cursor.execute(
        "INSERT INTO swipes (user_id, project_id, action) VALUES (%s, %s, %s)",
        (user["id"], data.project_id, data.action)
    )

    # If collab or invest — create a match
    if data.action in ["collab", "invest"]:
        cursor.execute(
            "SELECT user_id FROM projects WHERE id = %s",
            (data.project_id,)
        )
        project = cursor.fetchone()
        if project:
            # Create match
            cursor.execute(
                """INSERT INTO matches (user_id, project_id, match_type, status)
                VALUES (%s, %s, %s, %s) RETURNING id""",
                (user["id"], data.project_id, data.action, "pending")
            )
            match_id = cursor.fetchone()["id"]

            # Create conversation
            cursor.execute(
                "INSERT INTO conversations (match_id) VALUES (%s) RETURNING id",
                (match_id,)
            )

    db.commit()
    return {"message": "Swiped successfully!"}

# Get all my matches
@router.get("/")
def get_matches(db=Depends(get_db), user=Depends(get_current_user)):
    cursor = db.cursor()
    cursor.execute("""
        SELECT m.*, p.title as project_title, u.name as creator_name
        FROM matches m
        JOIN projects p ON m.project_id = p.id
        JOIN users u ON p.user_id = u.id
        WHERE m.user_id = %s
        ORDER BY m.created_at DESC
    """, (user["id"],))
    matches = cursor.fetchall()
    return {"matches": matches}

# Accept or decline a match
@router.put("/{match_id}")
def respond_to_match(match_id: int, action: str, db=Depends(get_db), user=Depends(get_current_user)):
    cursor = db.cursor()
    if action not in ["accepted", "declined"]:
        raise HTTPException(status_code=400, detail="Action must be accepted or declined")
    cursor.execute(
        "UPDATE matches SET status = %s WHERE id = %s AND user_id = %s",
        (action, match_id, user["id"])
    )
    db.commit()
    return {"message": f"Match {action} successfully!"}