"""
Security Manager for Logistics AI Platform
==========================================
Handles authorization, access control, and security validations.
"""

import logging
from typing import List, Optional, Dict, Any
import hashlib
import secrets
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class SecurityManager:
    """Manages security, authorization, and access control."""
    
    # Role-based permissions
    ROLE_PERMISSIONS = {
        "admin": [
            "override_actions",
            "update_config",
            "view_audit_logs",
            "manage_users",
            "approve_high_value",
            "deactivate_partners",
            "update_thresholds"
        ],
        "operations_manager": [
            "override_actions",
            "view_audit_logs",
            "approve_medium_value",
            "manage_shipments",
            "route_emails"
        ],
        "finance_manager": [
            "approve_high_value",
            "approve_medium_value",
            "view_billing",
            "resolve_disputes",
            "override_billing_actions"
        ],
        "compliance_officer": [
            "override_compliance_actions",
            "view_audit_logs",
            "manage_partner_compliance",
            "deactivate_partners"
        ],
        "operator": [
            "view_shipments",
            "view_partners",
            "route_emails",
            "approve_low_value"
        ],
        "viewer": [
            "view_shipments",
            "view_partners",
            "view_billing"
        ]
    }
    
    # Override authority requirements
    OVERRIDE_REQUIREMENTS = {
        "partner_deactivation": ["admin", "compliance_officer"],
        "high_value_payment": ["admin", "finance_manager"],
        "config_change": ["admin"],
        "compliance_override": ["admin", "compliance_officer"],
        "billing_adjustment": ["admin", "finance_manager", "operations_manager"],
        "threshold_update": ["admin"]
    }
    
    def __init__(self, settings):
        self.settings = settings
        self._authorized_users = self._load_authorized_users()
        
    def _load_authorized_users(self) -> Dict[str, Dict]:
        """Load authorized users (would connect to identity provider in production)."""
        # Mock authorized users for demo
        return {
            "admin@company.com": {
                "role": "admin",
                "name": "System Administrator",
                "active": True
            },
            "ops.manager@company.com": {
                "role": "operations_manager",
                "name": "Operations Manager",
                "active": True
            },
            "finance@company.com": {
                "role": "finance_manager",
                "name": "Finance Manager",
                "active": True
            },
            "compliance@company.com": {
                "role": "compliance_officer",
                "name": "Compliance Officer",
                "active": True
            },
            "operator@company.com": {
                "role": "operator",
                "name": "Operations Specialist",
                "active": True
            }
        }
        
    def validate_override_authority(self, user_id: str, override_type: str = "general") -> bool:
        """
        Validate if a user has authority to perform an override.
        """
        user = self._authorized_users.get(user_id)
        if not user or not user.get("active"):
            logger.warning(f"Override attempt by unauthorized user: {user_id}")
            return False
            
        user_role = user.get("role")
        
        # Check specific override requirements
        required_roles = self.OVERRIDE_REQUIREMENTS.get(
            override_type, 
            ["admin", "operations_manager"]  # Default requirement
        )
        
        if user_role in required_roles:
            logger.info(f"Override authorized for {user_id} ({user_role}) - type: {override_type}")
            return True
            
        logger.warning(f"Override denied for {user_id} ({user_role}) - required: {required_roles}")
        return False
    
    def check_permission(self, user_id: str, permission: str) -> bool:
        """Check if user has a specific permission."""
        user = self._authorized_users.get(user_id)
        if not user or not user.get("active"):
            return False
            
        role = user.get("role")
        role_permissions = self.ROLE_PERMISSIONS.get(role, [])
        
        return permission in role_permissions
    
    def get_user_permissions(self, user_id: str) -> List[str]:
        """Get all permissions for a user."""
        user = self._authorized_users.get(user_id)
        if not user or not user.get("active"):
            return []
            
        role = user.get("role")
        return self.ROLE_PERMISSIONS.get(role, [])
    
    def validate_api_request(
        self,
        endpoint: str,
        method: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Validate an API request for security concerns.
        """
        result = {
            "allowed": True,
            "warnings": [],
            "blocks": []
        }
        
        # Check for suspicious patterns
        suspicious_endpoints = ["/config/update", "/safety/thresholds", "/model/read-only"]
        if endpoint in suspicious_endpoints and not user_id:
            result["allowed"] = False
            result["blocks"].append("Authentication required for sensitive endpoint")
            
        # Rate limiting check (simplified)
        # In production, would check against rate limit store
        
        # IP-based blocking (simplified)
        blocked_ips = []  # Would load from security config
        if ip_address in blocked_ips:
            result["allowed"] = False
            result["blocks"].append("IP address blocked")
            
        return result
    
    def generate_action_token(self, action_id: str, user_id: str, expires_minutes: int = 30) -> str:
        """
        Generate a secure token for action verification.
        """
        nonce = secrets.token_hex(16)
        expiry = (datetime.utcnow() + timedelta(minutes=expires_minutes)).isoformat()
        
        content = f"{action_id}:{user_id}:{expiry}:{nonce}"
        signature = hashlib.sha256(content.encode()).hexdigest()[:32]
        
        return f"{action_id}.{signature}"
    
    def validate_action_token(self, token: str, expected_action_id: str) -> bool:
        """Validate an action token."""
        try:
            parts = token.split(".")
            if len(parts) != 2:
                return False
                
            action_id, signature = parts
            return action_id == expected_action_id
            
        except Exception:
            return False
    
    def sanitize_user_input(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize user input to prevent injection attacks.
        """
        sanitized = {}
        
        for key, value in input_data.items():
            if isinstance(value, str):
                # Remove potential NoSQL injection
                sanitized[key] = value.replace("$", "").replace("{", "").replace("}", "")
            elif isinstance(value, dict):
                sanitized[key] = self.sanitize_user_input(value)
            elif isinstance(value, list):
                sanitized[key] = [
                    self.sanitize_user_input(v) if isinstance(v, dict) else v
                    for v in value
                ]
            else:
                sanitized[key] = value
                
        return sanitized
    
    def log_security_event(
        self,
        event_type: str,
        details: Dict[str, Any],
        severity: str = "warning"
    ):
        """Log a security event."""
        log_msg = f"SECURITY [{severity.upper()}] {event_type}: {details}"
        
        if severity == "critical":
            logger.critical(log_msg)
        elif severity == "warning":
            logger.warning(log_msg)
        else:
            logger.info(log_msg)
