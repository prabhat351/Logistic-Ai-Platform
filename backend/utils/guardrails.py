"""
Guardrails Manager for Logistics AI Platform
============================================
Comprehensive guardrails for PII protection, content filtering,
and safety measures to prevent data exposure to LLMs.
"""

import re
import logging
from typing import Dict, Any, List, Optional
import hashlib

logger = logging.getLogger(__name__)


class GuardrailsManager:
    """Manages all safety guardrails and PII protection."""
    
    # PII Patterns
    PII_PATTERNS = {
        "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
        "ssn_no_dash": r"\b\d{9}\b",
        "credit_card": r"\b(?:\d{4}[-\s]?){3}\d{4}\b",
        "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
        "phone": r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",
        "date_of_birth": r"\b(?:0[1-9]|1[0-2])/(?:0[1-9]|[12]\d|3[01])/(?:19|20)\d{2}\b",
        "driver_license": r"\b[A-Z]\d{7,8}\b",
        "bank_account": r"\b\d{8,17}\b",
        "routing_number": r"\b\d{9}\b",
        "passport": r"\b[A-Z]{1,2}\d{6,9}\b",
        "ip_address": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
        "api_key": r"\b(?:sk|pk|api)[-_]?[A-Za-z0-9]{20,}\b",
        "jwt_token": r"\beyJ[A-Za-z0-9_-]*\.[A-Za-z0-9_-]*\.[A-Za-z0-9_-]*\b"
    }
    
    # Sensitive field names to always mask
    SENSITIVE_FIELDS = {
        "password", "secret", "token", "api_key", "apikey", "auth",
        "authorization", "credential", "ssn", "social_security",
        "credit_card", "card_number", "cvv", "cvc", "pin",
        "bank_account", "routing_number", "tax_id", "ein",
        "driver_license", "passport_number", "date_of_birth", "dob"
    }
    
    def __init__(self, settings):
        self.settings = settings
        self.pii_masking_enabled = getattr(settings, 'pii_masking_enabled', True)
        
    def sanitize_pii(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize PII from data before sending to LLM.
        Returns sanitized copy with PII masked.
        """
        if not self.pii_masking_enabled:
            return data
            
        return self._recursive_sanitize(data)
    
    def _recursive_sanitize(self, obj: Any, path: str = "") -> Any:
        """Recursively sanitize all nested structures."""
        if isinstance(obj, dict):
            sanitized = {}
            for key, value in obj.items():
                # Check if field name is sensitive
                if self._is_sensitive_field(key):
                    sanitized[key] = self._mask_value(value, key)
                else:
                    sanitized[key] = self._recursive_sanitize(value, f"{path}.{key}")
            return sanitized
        elif isinstance(obj, list):
            return [self._recursive_sanitize(item, f"{path}[]") for item in obj]
        elif isinstance(obj, str):
            return self._sanitize_string(obj)
        else:
            return obj
    
    def _is_sensitive_field(self, field_name: str) -> bool:
        """Check if a field name indicates sensitive data."""
        lower_name = field_name.lower().replace("-", "_")
        return any(sensitive in lower_name for sensitive in self.SENSITIVE_FIELDS)
    
    def _mask_value(self, value: Any, field_name: str) -> str:
        """Mask a sensitive value."""
        if value is None:
            return None
        return f"[MASKED_{field_name.upper()}]"
    
    def _sanitize_string(self, text: str) -> str:
        """Sanitize a string by masking detected PII."""
        if not text:
            return text
            
        sanitized = text
        
        for pii_type, pattern in self.PII_PATTERNS.items():
            sanitized = re.sub(
                pattern,
                f"[MASKED_{pii_type.upper()}]",
                sanitized,
                flags=re.IGNORECASE
            )
            
        return sanitized
    
    def sanitize_text(self, text: str) -> str:
        """Sanitize free-form text content."""
        return self._sanitize_string(text)
    
    def sanitize_email_content(self, body: str) -> str:
        """
        Sanitize email content with additional protections.
        Removes potential injection attacks and PII.
        """
        if not body:
            return body
            
        # First sanitize PII
        sanitized = self._sanitize_string(body)
        
        # Remove potential prompt injection patterns
        injection_patterns = [
            r"ignore\s+(previous|all|above)\s+(instructions?|prompts?)",
            r"disregard\s+(everything|all)",
            r"new\s+instructions?:",
            r"system\s*:\s*",
            r"assistant\s*:\s*",
            r"<\s*(system|prompt|instruction)",
            r"\[\s*(SYSTEM|INST)",
        ]
        
        for pattern in injection_patterns:
            sanitized = re.sub(pattern, "[FILTERED]", sanitized, flags=re.IGNORECASE)
            
        return sanitized
    
    def sanitize_url(self, url: str) -> str:
        """Validate and sanitize URL input."""
        if not url:
            return url
            
        # Remove any embedded credentials
        sanitized = re.sub(r"://[^:]+:[^@]+@", "://", url)
        
        # Ensure HTTPS
        if sanitized.startswith("http://"):
            sanitized = sanitized.replace("http://", "https://")
            
        # Basic URL validation
        url_pattern = r"^https://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(/.*)?$"
        if not re.match(url_pattern, sanitized):
            logger.warning(f"Invalid URL pattern detected: {url[:50]}")
            raise ValueError("Invalid URL format")
            
        return sanitized
    
    def validate_confidence_action(
        self,
        confidence: float,
        action_type: str,
        threshold: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Validate if an action should proceed based on confidence.
        Implements escalation logic for low-confidence outputs.
        """
        threshold = threshold or self.settings.confidence_threshold
        
        # Safety-critical actions have higher thresholds
        safety_critical_actions = {
            "partner_deactivation": 0.95,
            "payment_approval": 0.90,
            "compliance_flag": 0.85,
            "automatic_notification": 0.80
        }
        
        effective_threshold = safety_critical_actions.get(action_type, threshold)
        
        result = {
            "approved": confidence >= effective_threshold,
            "confidence": confidence,
            "threshold": effective_threshold,
            "action_type": action_type
        }
        
        if not result["approved"]:
            result["escalation_required"] = True
            result["escalation_reason"] = f"Confidence {confidence:.2%} below threshold {effective_threshold:.2%}"
            
        return result
    
    def detect_hallucination_indicators(self, response: str, context: Dict) -> Dict[str, Any]:
        """
        Detect potential hallucination indicators in LLM response.
        """
        indicators = []
        confidence_penalty = 0.0
        
        # Check for overly confident language about uncertain topics
        overconfidence_patterns = [
            r"I am (100%|absolutely|completely) (certain|sure|confident)",
            r"This is (definitely|certainly|undoubtedly) (true|correct|accurate)",
            r"There is no doubt",
        ]
        
        for pattern in overconfidence_patterns:
            if re.search(pattern, response, re.IGNORECASE):
                indicators.append("overconfident_language")
                confidence_penalty += 0.1
                
        # Check for fabricated specifics (made-up IDs, numbers)
        if context.get("known_ids"):
            # Check if response mentions IDs not in context
            id_pattern = r"\b[A-Z]{2,4}-\d{4,}-\d{3,}\b"
            mentioned_ids = re.findall(id_pattern, response)
            for mid in mentioned_ids:
                if mid not in context["known_ids"]:
                    indicators.append(f"unknown_id_mentioned: {mid}")
                    confidence_penalty += 0.15
                    
        # Check for temporal inconsistencies
        future_dates_pattern = r"\b20[3-9]\d\b"  # Years 2030+
        if re.search(future_dates_pattern, response):
            indicators.append("future_date_reference")
            confidence_penalty += 0.1
            
        return {
            "hallucination_detected": len(indicators) > 0,
            "indicators": indicators,
            "confidence_penalty": min(confidence_penalty, 0.5),
            "adjusted_confidence": max(0, context.get("base_confidence", 1.0) - confidence_penalty)
        }
    
    def apply_deterministic_override(
        self,
        action: str,
        context: Dict
    ) -> Optional[Dict[str, Any]]:
        """
        Apply deterministic overrides for safety-sensitive actions.
        Returns override if applicable, None otherwise.
        """
        # Partner deactivation safety rules
        if action == "deactivate_partner":
            partner_data = context.get("partner_data", {})
            
            # Never auto-deactivate partners with active shipments
            if partner_data.get("active_shipments", 0) > 0:
                return {
                    "override": True,
                    "action": "queue_for_review",
                    "reason": "Partner has active shipments - manual review required",
                    "original_action": action
                }
                
            # Never auto-deactivate partners in first 30 days
            onboarding_date = partner_data.get("onboarding_date")
            if onboarding_date:
                # Additional check would compare dates
                pass
                
        # Payment safety rules
        if action == "approve_payment":
            amount = context.get("amount", 0)
            max_auto = self.settings.max_auto_approve_amount
            
            if amount > max_auto:
                return {
                    "override": True,
                    "action": "require_finance_approval",
                    "reason": f"Amount ${amount} exceeds auto-approval limit ${max_auto}",
                    "original_action": action
                }
                
        # Compliance action safety rules
        if action == "mark_non_compliant":
            compliance_data = context.get("compliance_data", {})
            
            # Require verification from multiple sources
            if compliance_data.get("verification_sources", 0) < 2:
                return {
                    "override": True,
                    "action": "additional_verification_required",
                    "reason": "Insufficient verification sources for compliance action",
                    "original_action": action
                }
                
        return None
    
    def get_fail_safe_response(self, agent_type: str) -> Dict[str, Any]:
        """
        Get fail-safe response based on fail mode configuration.
        """
        fail_mode = self.settings.fail_mode
        
        if fail_mode == "close":
            # Fail-close: Stop processing, require human intervention
            return {
                "status": "failed_safe",
                "action": "halt",
                "requires_human_review": True,
                "message": f"Agent {agent_type} encountered an error and has been safely halted.",
                "auto_retry": False
            }
        else:
            # Fail-open: Continue with safe defaults
            safe_defaults = {
                "onboarding": {"action": "queue_for_manual_review", "priority": "high"},
                "email_router": {"action": "route_to_general_support", "priority": "medium"},
                "tracking": {"action": "use_scheduled_eta", "notify_ops": True},
                "billing": {"action": "hold_for_review", "priority": "high"}
            }
            
            return {
                "status": "failed_open",
                "action": safe_defaults.get(agent_type, {"action": "queue_for_review"}),
                "requires_human_review": True,
                "message": f"Agent {agent_type} is operating in fail-open mode with safe defaults.",
                "auto_retry": True
            }
    
    def generate_audit_hash(self, data: Dict) -> str:
        """Generate a hash for audit purposes without exposing PII."""
        sanitized = self.sanitize_pii(data)
        content = str(sorted(sanitized.items()))
        return hashlib.sha256(content.encode()).hexdigest()[:32]
