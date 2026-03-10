"""Audit logging system for tracking all sandbox operations."""

import asyncio
import json
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from enum import Enum
from pathlib import Path
from dataclasses import dataclass, asdict
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, create_engine
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
import aiosqlite

Base = declarative_base()


class AuditEventType(Enum):
    """Types of audit events."""
    SANDBOX_CREATED = "sandbox.created"
    SANDBOX_DESTROYED = "sandbox.destroyed"
    PERMISSION_GRANTED = "permission.granted"
    PERMISSION_DENIED = "permission.denied"
    OPERATION_STARTED = "operation.started"
    OPERATION_COMPLETED = "operation.completed"
    OPERATION_FAILED = "operation.failed"
    RESOURCE_LIMIT_WARNING = "resource.limit_warning"
    RESOURCE_LIMIT_EXCEEDED = "resource.limit_exceeded"


@dataclass
class AuditEvent:
    """Represents a single audit event."""
    
    event_type: AuditEventType
    sandbox_id: str
    timestamp: datetime
    operation: Optional[str] = None
    resource: Optional[str] = None
    result: Optional[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if isinstance(self.event_type, str):
            self.event_type = AuditEventType(self.event_type)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        data['event_type'] = self.event_type.value
        data['timestamp'] = self.timestamp.isoformat()
        return data


class AuditLog(Base):
    """SQLAlchemy model for audit log storage."""
    
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    sandbox_id = Column(String(64), nullable=False, index=True)
    event_type = Column(String(64), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    operation = Column(String(255))
    resource = Column(Text)
    result = Column(String(64))
    metadata = Column(Text)  # JSON


class AuditLogger:
    """Manages audit logging with multiple backends."""
    
    def __init__(
        self,
        db_path: Optional[Path] = None,
        webhook_url: Optional[str] = None,
        log_to_stdout: bool = False,
    ):
        self.db_path = db_path or Path("sandbox_audit.db")
        self.webhook_url = webhook_url
        self.log_to_stdout = log_to_stdout
        self.engine = None
        self.session_maker = None
        self._initialized = False
    
    async def initialize(self):
        """Initialize the audit logger."""
        if self._initialized:
            return
        
        # Create async engine for SQLite
        db_url = f"sqlite+aiosqlite:///{self.db_path}"
        self.engine = create_async_engine(db_url, echo=False)
        
        # Create tables
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        self.session_maker = async_sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )
        self._initialized = True
    
    async def log(self, event: AuditEvent):
        """Log an audit event to all configured backends."""
        if not self._initialized:
            await self.initialize()
        
        # Log to database
        await self._log_to_db(event)
        
        # Log to stdout if enabled
        if self.log_to_stdout:
            print(f"[AUDIT] {event.timestamp.isoformat()} | {event.event_type.value} | "
                  f"sandbox={event.sandbox_id} | op={event.operation} | "
                  f"resource={event.resource} | result={event.result}")
        
        # Send webhook if configured
        if self.webhook_url:
            asyncio.create_task(self._send_webhook(event))
    
    async def _log_to_db(self, event: AuditEvent):
        """Log event to SQLite database."""
        async with self.session_maker() as session:
            log_entry = AuditLog(
                sandbox_id=event.sandbox_id,
                event_type=event.event_type.value,
                timestamp=event.timestamp,
                operation=event.operation,
                resource=event.resource,
                result=event.result,
                metadata=json.dumps(event.metadata) if event.metadata else None,
            )
            session.add(log_entry)
            await session.commit()
    
    async def _send_webhook(self, event: AuditEvent):
        """Send event to webhook endpoint."""
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                await session.post(
                    self.webhook_url,
                    json=event.to_dict(),
                    timeout=aiohttp.ClientTimeout(total=5)
                )
        except Exception as e:
            # Don't fail on webhook errors
            if self.log_to_stdout:
                print(f"[AUDIT] Webhook failed: {e}")
    
    async def get_events(
        self,
        sandbox_id: Optional[str] = None,
        event_types: Optional[List[AuditEventType]] = None,
        limit: int = 100,
    ) -> List[AuditEvent]:
        """Query audit events from the database."""
        if not self._initialized:
            await self.initialize()
        
        async with self.session_maker() as session:
            query = "SELECT * FROM audit_logs WHERE 1=1"
            params = []
            
            if sandbox_id:
                query += " AND sandbox_id = ?"
                params.append(sandbox_id)
            
            if event_types:
                placeholders = ",".join("?" * len(event_types))
                query += f" AND event_type IN ({placeholders})"
                params.extend(e.value for e in event_types)
            
            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            
            result = await session.execute(query, params)
            rows = result.fetchall()
            
            events = []
            for row in rows:
                events.append(AuditEvent(
                    event_type=AuditEventType(row.event_type),
                    sandbox_id=row.sandbox_id,
                    timestamp=row.timestamp,
                    operation=row.operation,
                    resource=row.resource,
                    result=row.result,
                    metadata=json.loads(row.metadata) if row.metadata else {},
                ))
            
            return events
    
    async def close(self):
        """Close the audit logger."""
        if self.engine:
            await self.engine.dispose()
