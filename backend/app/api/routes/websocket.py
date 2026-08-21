"""
WebSocket route for real-time processing updates.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from backend.app.core.logging import get_logger
import json

logger = get_logger("sasrs.api")

router = APIRouter()

# Simple connection manager for MVP
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, video_id: str, websocket: WebSocket):
        await websocket.accept()
        if video_id not in self.active_connections:
            self.active_connections[video_id] = []
        self.active_connections[video_id].append(websocket)
        logger.info("WebSocket connected for video: %s", video_id)

    def disconnect(self, video_id: str, websocket: WebSocket):
        if video_id in self.active_connections:
            self.active_connections[video_id].remove(websocket)
            if not self.active_connections[video_id]:
                del self.active_connections[video_id]
        logger.info("WebSocket disconnected for video: %s", video_id)

    async def broadcast(self, video_id: str, message: dict):
        if video_id in self.active_connections:
            payload = json.dumps(message)
            for connection in self.active_connections[video_id]:
                try:
                    await connection.send_text(payload)
                except Exception:
                    pass


manager = ConnectionManager()


@router.websocket("/ws/videos/{video_id}")
async def websocket_endpoint(websocket: WebSocket, video_id: str):
    """
    WebSocket endpoint for real-time video processing updates.

    Clients connect here to receive live updates during processing:
    - Processing progress
    - Event detection notifications
    - Decision generation notifications
    """
    await manager.connect(video_id, websocket)
    try:
        while True:
            # Keep connection alive, receive any client messages
            data = await websocket.receive_text()
            # MVP: echo back as acknowledgment
            await websocket.send_text(json.dumps({"type": "ACK", "data": data}))
    except WebSocketDisconnect:
        manager.disconnect(video_id, websocket)
