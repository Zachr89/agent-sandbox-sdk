"""FastAPI application for the monitoring dashboard."""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from typing import List, Optional
from pathlib import Path
import json
from datetime import datetime

from agent_sandbox.audit import AuditLogger, AuditEventType


def create_app(audit_logger: Optional[AuditLogger] = None) -> FastAPI:
    """Create and configure the FastAPI dashboard application."""
    
    app = FastAPI(
        title="Agent Sandbox Dashboard",
        description="Monitor and manage sandboxed AI agent execution",
        version="0.1.0"
    )
    
    if audit_logger is None:
        audit_logger = AuditLogger()
    
    # WebSocket connections for real-time updates
    active_connections: List[WebSocket] = []
    
    @app.on_event("startup")
    async def startup():
        await audit_logger.initialize()
    
    @app.get("/", response_class=HTMLResponse)
    async def dashboard():
        """Serve the main dashboard page."""
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Agent Sandbox Dashboard</title>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <style>
                * { margin: 0; padding: 0; box-sizing: border-box; }
                body {
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    background: #0f172a;
                    color: #e2e8f0;
                    padding: 20px;
                }
                .header {
                    background: #1e293b;
                    padding: 20px;
                    border-radius: 8px;
                    margin-bottom: 20px;
                    border: 1px solid #334155;
                }
                h1 { color: #60a5fa; margin-bottom: 5px; }
                .subtitle { color: #94a3b8; font-size: 14px; }
                .stats {
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                    gap: 15px;
                    margin-bottom: 20px;
                }
                .stat-card {
                    background: #1e293b;
                    padding: 20px;
                    border-radius: 8px;
                    border: 1px solid #334155;
                }
                .stat-value {
                    font-size: 32px;
                    font-weight: bold;
                    color: #60a5fa;
                    margin-bottom: 5px;
                }
                .stat-label {
                    color: #94a3b8;
                    font-size: 14px;
                }
                .events {
                    background: #1e293b;
                    padding: 20px;
                    border-radius: 8px;
                    border: 1px solid #334155;
                }
                .event {
                    padding: 15px;
                    border-bottom: 1px solid #334155;
                    display: flex;
                    align-items: flex-start;
                    gap: 15px;
                }
                .event:last-child { border-bottom: none; }
                .event-time {
                    color: #64748b;
                    font-size: 12px;
                    min-width: 80px;
                }
                .event-type {
                    padding: 4px 8px;
                    border-radius: 4px;
                    font-size: 11px;
                    font-weight: 600;
                    text-transform: uppercase;
                }
                .event-type.created { background: #22c55e; color: #000; }
                .event-type.denied { background: #ef4444; color: #fff; }
                .event-type.started { background: #3b82f6; color: #fff; }
                .event-type.completed { background: #10b981; color: #000; }
                .event-type.failed { background: #f59e0b; color: #000; }
                .event-details {
                    flex: 1;
                    font-size: 14px;
                }
                .event-resource {
                    color: #94a3b8;
                    font-family: monospace;
                    font-size: 12px;
                    margin-top: 5px;
                }
                .connection-status {
                    display: inline-block;
                    width: 8px;
                    height: 8px;
                    border-radius: 50%;
                    background: #22c55e;
                    margin-left: 10px;
                    animation: pulse 2s infinite;
                }
                @keyframes pulse {
                    0%, 100% { opacity: 1; }
                    50% { opacity: 0.5; }
                }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🛡️ Agent Sandbox Dashboard <span class="connection-status"></span></h1>
                <p class="subtitle">Real-time monitoring of sandboxed AI agent execution</p>
            </div>
            
            <div class="stats" id="stats">
                <div class="stat-card">
                    <div class="stat-value" id="total-events">0</div>
                    <div class="stat-label">Total Events</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value" id="active-sandboxes">0</div>
                    <div class="stat-label">Active Sandboxes</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value" id="denied-ops">0</div>
                    <div class="stat-label">Denied Operations</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value" id="completed-ops">0</div>
                    <div class="stat-label">Completed Operations</div>
                </div>
            </div>
            
            <div class="events">
                <h2 style="margin-bottom: 15px; color: #60a5fa;">Recent Events</h2>
                <div id="event-list"></div>
            </div>
            
            <script>
                let ws = null;
                const eventList = document.getElementById('event-list');
                const stats = {
                    total: 0,
                    active: new Set(),
                    denied: 0,
                    completed: 0
                };
                
                function connectWebSocket() {
                    ws = new WebSocket(`ws://${window.location.host}/ws`);
                    
                    ws.onmessage = (event) => {
                        const data = JSON.parse(event.data);
                        addEvent(data);
                        updateStats(data);
                    };
                    
                    ws.onclose = () => {
                        setTimeout(connectWebSocket, 3000);
                    };
                }
                
                function addEvent(data) {
                    const eventDiv = document.createElement('div');
                    eventDiv.className = 'event';
                    
                    const time = new Date(data.timestamp).toLocaleTimeString();
                    const typeClass = data.event_type.split('.')[1] || 'default';
                    
                    eventDiv.innerHTML = `
                        <div class="event-time">${time}</div>
                        <div class="event-type ${typeClass}">${data.event_type}</div>
                        <div class="event-details">
                            <div><strong>${data.operation || 'N/A'}</strong></div>
                            ${data.resource ? `<div class="event-resource">${data.resource}</div>` : ''}
                        </div>
                    `;
                    
                    eventList.insertBefore(eventDiv, eventList.firstChild);
                    
                    // Keep only last 50 events
                    while (eventList.children.length > 50) {
                        eventList.removeChild(eventList.lastChild);
                    }
                }
                
                function updateStats(data) {
                    stats.total++;
                    document.getElementById('total-events').textContent = stats.total;
                    
                    if (data.event_type.includes('created')) {
                        stats.active.add(data.sandbox_id);
                    } else if (data.event_type.includes('destroyed')) {
                        stats.active.delete(data.sandbox_id);
                    }
                    document.getElementById('active-sandboxes').textContent = stats.active.size;
                    
                    if (data.event_type.includes('denied')) {
                        stats.denied++;
                        document.getElementById('denied-ops').textContent = stats.denied;
                    }
                    
                    if (data.event_type.includes('completed')) {
                        stats.completed++;
                        document.getElementById('completed-ops').textContent = stats.completed;
                    }
                }
                
                // Initial load of recent events
                fetch('/api/events?limit=20')
                    .then(r => r.json())
                    .then(events => {
                        events.reverse().forEach(addEvent);
                    });
                
                connectWebSocket();
            </script>
        </body>
        </html>
        """
    
    @app.get("/api/events")
    async def get_events(
        sandbox_id: Optional[str] = None,
        limit: int = 100
    ):
        """Get recent audit events."""
        events = await audit_logger.get_events(
            sandbox_id=sandbox_id,
            limit=limit
        )
        return JSONResponse([e.to_dict() for e in events])
    
    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        """WebSocket endpoint for real-time event streaming."""
        await websocket.accept()
        active_connections.append(websocket)
        try:
            while True:
                # Keep connection alive
                await websocket.receive_text()
        except WebSocketDisconnect:
            active_connections.remove(websocket)
    
    return app
