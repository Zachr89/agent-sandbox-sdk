"""Command-line interface for the Agent Sandbox SDK."""

import asyncio
import sys
from pathlib import Path
from typing import Optional
import argparse

from agent_sandbox.dashboard.app import create_app
from agent_sandbox.audit import AuditLogger


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Agent Sandbox SDK - Safe execution for AI agents"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Dashboard command
    dashboard_parser = subparsers.add_parser("dashboard", help="Start the monitoring dashboard")
    dashboard_parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host to bind to (default: 127.0.0.1)"
    )
    dashboard_parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port to bind to (default: 8000)"
    )
    dashboard_parser.add_argument(
        "--db",
        type=Path,
        help="Path to audit log database"
    )
    
    # Audit command
    audit_parser = subparsers.add_parser("audit", help="Query audit logs")
    audit_parser.add_argument(
        "--db",
        type=Path,
        default=Path("sandbox_audit.db"),
        help="Path to audit log database"
    )
    audit_parser.add_argument(
        "--sandbox-id",
        help="Filter by sandbox ID"
    )
    audit_parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Number of events to show"
    )
    
    args = parser.parse_args()
    
    if args.command == "dashboard":
        run_dashboard(args)
    elif args.command == "audit":
        run_audit(args)
    else:
        parser.print_help()


def run_dashboard(args):
    """Start the monitoring dashboard."""
    import uvicorn
    
    print(f"🛡️  Starting Agent Sandbox Dashboard...")
    print(f"📊 Dashboard: http://{args.host}:{args.port}")
    print(f"📁 Audit DB: {args.db or 'sandbox_audit.db'}")
    print()
    
    audit_logger = AuditLogger(db_path=args.db) if args.db else None
    app = create_app(audit_logger=audit_logger)
    
    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        log_level="info"
    )


def run_audit(args):
    """Query and display audit logs."""
    
    async def query_logs():
        audit_logger = AuditLogger(db_path=args.db, log_to_stdout=False)
        await audit_logger.initialize()
        
        events = await audit_logger.get_events(
            sandbox_id=args.sandbox_id,
            limit=args.limit
        )
        
        if not events:
            print("No audit events found.")
            return
        
        print(f"\n📋 Showing {len(events)} most recent events:\n")
        
        for event in reversed(events):
            timestamp = event.timestamp.strftime("%Y-%m-%d %H:%M:%S")
            print(f"[{timestamp}] {event.event_type.value}")
            print(f"  Sandbox: {event.sandbox_id}")
            if event.operation:
                print(f"  Operation: {event.operation}")
            if event.resource:
                print(f"  Resource: {event.resource}")
            if event.result:
                print(f"  Result: {event.result}")
            print()
        
        await audit_logger.close()
    
    asyncio.run(query_logs())


if __name__ == "__main__":
    main()
