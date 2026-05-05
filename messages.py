from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import get_db
from middleware.auth import get_current_user

router = APIRouter()

# Model
class MessageModel(BaseModel):
    conversation_id: int
    content: str

# Get all conversations
@router.get("/conversations")
def get_conversations(db=Depends(get_db), user=Depends(get_current_user)):
    cursor = db.cursor()
    cursor.execute("""
        SELECT c.*, m.content as last_message,
               p.title as project_title,
               u.name as other_user_name
        FROM conversations c
        JOIN matches mt ON c.match_id = mt.id
        JOIN projects p ON mt.project_id = p.id
        JOIN users u ON p.user_id = u.id
        LEFT JOIN messages m ON m.conversation_id = c.id
        WHERE mt.user_id = %s OR p.user_id = %s
        ORDER BY c.updated_at DESC
    """, (user["id"], user["id"]))
    conversations = cursor.fetchall()
    return {"conversations": conversations}

# Get messages in a conversation
@router.get("/{conversation_id}")
def get_messages(conversation_id: int, db=Depends(get_db), user=Depends(get_current_user)):
    cursor = db.cursor()
    cursor.execute("""
        SELECT m.*, u.name as sender_name
        FROM messages m
        JOIN users u ON m.sender_id = u.id
        WHERE m.conversation_id = %s
        ORDER BY m.created_at ASC
    """, (conversation_id,))
    messages = cursor.fetchall()

    # Mark messages as read
    cursor.execute("""
        UPDATE messages SET is_read = true
        WHERE conversation_id = %s AND sender_id != %s
    """, (conversation_id, user["id"]))
    db.commit()

    return {"messages": messages}

# Send a message
@router.post("/")
def send_message(data: MessageModel, db=Depends(get_db), user=Depends(get_current_user)):
    cursor = db.cursor()

    # Save message
    cursor.execute(
        """INSERT INTO messages (conversation_id, sender_id, content)
        VALUES (%s, %s, %s) RETURNING id""",
        (data.conversation_id, user["id"], data.content)
    )

    # Update conversation timestamp
    cursor.execute(
        "UPDATE conversations SET updated_at = NOW() WHERE id = %s",
        (data.conversation_id,)
    )

    db.commit()
    return {"message": "Message sent successfully!"}

# Delete a message
@router.delete("/{message_id}")
def delete_message(message_id: int, db=Depends(get_db), user=Depends(get_current_user)):
    cursor = db.cursor()
    cursor.execute(
        "DELETE FROM messages WHERE id = %s AND sender_id = %s",
        (message_id, user["id"])
    )
    db.commit()
    return {"message": "Message deleted!"}