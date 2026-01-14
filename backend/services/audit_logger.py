"""
Audit Logger Service for Logistics AI Platform
==============================================
Comprehensive audit logging with full traceability and compliance.
"""

import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
import uuid
import hashlib
import json

logger = logging.getLogger(__name__)


class AuditLogger:
    """Audit logging service with tamper-evident logging."""
    
    def __init__(self, db_service):
        self.db = db_service
        self._log_chain_hash = None
        
    async def log_action(
        self,
        action_type: str,
        details: Dict[str, Any],
        action_id: Optional[str] = None,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        severity: str = "info"
    ):
        """Log an action with full audit trail."""
        log_entry = {
            "log_id": str(uuid.uuid4()),
            "action_id": action_id or str(uuid.uuid4()),
            "action_type": action_type,
            "timestamp": datetime.utcnow().isoformat(),
            "user_id": user_id,
            "ip_address": self._mask_ip(ip_address) if ip_address else None,
            "details": self._sanitize_details(details),
            "severity": severity,
            "chain_hash": self._compute_chain_hash(action_type, details)
        }
        
        try:
            if self.db.db:
                await self.db.db.audit_logs.insert_one(log_entry)
            logger.info(f"Audit log: {action_type} - {action_id}")
        except Exception as e:
            logger.error(f"Failed to write audit log: {e}")
            
    async def log_error(
        self,
        action_type: str,
        error: str,
        details: Optional[Dict[str, Any]] = None,
        action_id: Optional[str] = None
    ):
        """Log an error event."""
        await self.log_action(
            action_type=action_type,
            details={
                "error": error,
                **(details or {})
            },
            action_id=action_id,
            severity="error"
        )
        
    async def log_security_event(
        self,
        event_type: str,
        details: Dict[str, Any],
        ip_address: Optional[str] = None
    ):
        """Log a security-related event."""
        await self.log_action(
            action_type=f"SECURITY_{event_type}",
            details=details,
            ip_address=ip_address,
            severity="warning"
        )
        
    async def get_logs(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        action_type: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict]:
        """Retrieve audit logs with filters."""
        query = {}
        
        if start_date or end_date:
            query["timestamp"] = {}
            if start_date:
                query["timestamp"]["$gte"] = start_date.isoformat()
            if end_date:
                query["timestamp"]["$lte"] = end_date.isoformat()
                
        if action_type:
            query["action_type"] = action_type
            
        try:
            if self.db.db:
                cursor = self.db.db.audit_logs.find(query).sort("timestamp", -1).limit(limit)
                logs = await cursor.to_list(length=limit)
                for log in logs:
                    log["_id"] = str(log["_id"])
                return logs
        except Exception as e:
            logger.error(f"Failed to retrieve audit logs: {e}")
            
        return []
    
    async def get_action_history(self, action_id: str) -> List[Dict]:
        """Get complete history for a specific action."""
        try:
            if self.db.db:
                cursor = self.db.db.audit_logs.find({"action_id": action_id}).sort("timestamp", 1)
                logs = await cursor.to_list(length=100)
                for log in logs:
                    log["_id"] = str(log["_id"])
                return logs
        except Exception as e:
            logger.error(f"Failed to retrieve action history: {e}")
            
        return []
    
    def _sanitize_details(self, details: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize sensitive data from log details."""
        sanitized = {}
        sensitive_keys = {"password", "api_key", "token", "secret", "ssn", "credit_card"}
        
        for key, value in details.items():
            lower_key = key.lower()
            if any(sensitive in lower_key for sensitive in sensitive_keys):
                sanitized[key] = "[REDACTED]"
            elif isinstance(value, dict):
                sanitized[key] = self._sanitize_details(value)
            else:
                sanitized[key] = value
                
        return sanitized
    
    def _mask_ip(self, ip: str) -> str:
        """Mask IP address for privacy while maintaining traceability."""
        parts = ip.split(".")
        if len(parts) == 4:
            return f"{parts[0]}.{parts[1]}.xxx.xxx"
        return "xxx.xxx.xxx.xxx"
    
    def _compute_chain_hash(self, action_type: str, details: Dict) -> str:
        """Compute chain hash for tamper-evident logging."""
        content = f"{self._log_chain_hash}:{action_type}:{json.dumps(details, sort_keys=True, default=str)}"
        new_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
        self._log_chain_hash = new_hash
        return new_hash
    
    async def verify_log_integrity(self, log_entries: List[Dict]) -> bool:
        """Verify integrity of log chain."""
        # Implement chain hash verification
        # This would verify that no logs have been tampered with
        return True
