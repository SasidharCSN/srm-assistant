from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import json
from typing import Optional
from db import chats_collection, users_collection
import uuid
from datetime import datetime
from retrieval import engine_instance

router = APIRouter(prefix="/chat", tags=["Chats"])

class CreateChatRequest(BaseModel):
    user_id: str
    title: Optional[str] = "New Conversation"

class AddMessageRequest(BaseModel):
    user_id: str
    chat_id: str
    question: str

@router.post("/create_chat")
def create_chat(request: CreateChatRequest):
    # Ensure user exists before creating a personalized chat memory buffer
    if not users_collection.find_one({"user_id": request.user_id}):
        raise HTTPException(status_code=404, detail="User not found")
        
    chat_id = str(uuid.uuid4())
    chat_doc = {
        "user_id": request.user_id,
        "chat_id": chat_id,
        "title": request.title,
        "messages": [],
        "created_at": datetime.utcnow()
    }
    
    chats_collection.insert_one(chat_doc)
    return {"message": "Chat created", "chat_id": chat_id, "title": request.title}

@router.post("/add_message")
def add_message(request: AddMessageRequest):
    # Verify exact user ownership of this chat
    chat = chats_collection.find_one({"chat_id": request.chat_id, "user_id": request.user_id})
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found or access denied")
        
    # We first save the user message and figure out the chat title
    user_msg = {"role": "user", "text": request.question, "timestamp": datetime.utcnow()}
    update_data = {"$push": {"messages": user_msg}}
    
    chat_title = chat["title"]
    if len(chat["messages"]) == 0:
        chat_title = request.question[:30] + ("..." if len(request.question) > 30 else "")
        update_data["$set"] = {"title": chat_title}
        
    chats_collection.update_one({"chat_id": request.chat_id}, update_data)
    
    def generate_streaming_response():
        # First yield the chat title if it's new (for frontend to sync)
        yield json.dumps({"type": "chat_title", "content": chat_title}) + "\n"
        
        full_answer = ""
        final_images = []
        final_sources = []
        
        # Trigger RAG Multimodal Engine Stream
        for chunk_str in engine_instance.query_stream(request.question):
            try:
                chunk_data = json.loads(chunk_str)
                if chunk_data.get("type") == "metadata":
                    final_images = chunk_data.get("images", [])
                    final_sources = chunk_data.get("sources", [])
                elif chunk_data.get("type") == "text":
                    full_answer += chunk_data.get("content", "")
            except:
                pass
            yield chunk_str
            
        # At the end of streaming, save the bot response to DB securely
        bot_msg = {
            "role": "assistant", 
            "text": full_answer, 
            "images": final_images, 
            "sources": final_sources,
            "timestamp": datetime.utcnow()
        }
        chats_collection.update_one(
            {"chat_id": request.chat_id},
            {"$push": {"messages": bot_msg}}
        )

    return StreamingResponse(generate_streaming_response(), media_type="application/x-ndjson")

@router.get("/get_chats")
def get_chats(user_id: str):
    # Returns history elements associated exclusively with the authenticated user
    cursor = chats_collection.find({"user_id": user_id}).sort("created_at", -1)
    
    chats = []
    for c in cursor:
        chats.append({
            "chat_id": c["chat_id"],
            "title": c["title"],
            "created_at": c["created_at"]
        })
    return {"chats": chats}

@router.get("/get_messages")
def get_messages(user_id: str, chat_id: str):
    chat = chats_collection.find_one({"chat_id": chat_id, "user_id": user_id})
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found or secure access denied")
        
    return {
        "chat_id": chat_id, 
        "title": chat["title"], 
        "messages": chat["messages"]
    }
