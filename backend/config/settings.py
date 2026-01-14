"""
Configuration Settings for Logistics AI Platform
================================================
Manages all application settings with environment variable support.
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings with validation."""
    
    # MongoDB Configuration
    mongodb_uri: str = Field(
        default="mongodb://localhost:27017",
        description="MongoDB Atlas connection string"
    )
    database_name: str = Field(
        default="logistics_ai_platform",
        description="Database name"
    )
    
    # Azure OpenAI Configuration
    azure_endpoint: str = Field(
        default="",
        description="Azure OpenAI endpoint URL"
    )
    azure_api_key: str = Field(
        default="",
        description="Azure OpenAI API key"
    )
    azure_api_version: str = Field(
        default="2024-02-15-preview",
        description="Azure OpenAI API version"
    )
    model_name: str = Field(
        default="gpt-4.1",
        description="Model deployment name"
    )
    
    # Agent Configuration
    confidence_threshold: float = Field(
        default=0.75,
        description="Minimum confidence for auto-actions",
        ge=0.0,
        le=1.0
    )
    max_auto_approve_amount: float = Field(
        default=1000.0,
        description="Maximum amount for auto-approval in billing"
    )
    auto_action_enabled: bool = Field(
        default=False,
        description="Enable automatic actions without human approval"
    )
    
    # Safety Settings
    fail_mode: str = Field(
        default="close",
        description="Fail behavior: 'open' (continue) or 'close' (stop)"
    )
    hallucination_detection_enabled: bool = Field(
        default=True,
        description="Enable hallucination detection"
    )
    pii_masking_enabled: bool = Field(
        default=True,
        description="Enable PII masking in logs and LLM calls"
    )
    
    # Rate Limiting
    max_requests_per_minute: int = Field(
        default=60,
        description="Maximum API requests per minute"
    )
    max_tokens_per_request: int = Field(
        default=4096,
        description="Maximum tokens per LLM request"
    )
    
    # Read-only Mode
    read_only_mode: bool = Field(
        default=False,
        description="Enable read-only mode"
    )
    read_only_reason: Optional[str] = Field(
        default=None,
        description="Reason for read-only mode"
    )
    
    # Audit & Logging
    audit_retention_days: int = Field(
        default=90,
        description="Days to retain audit logs"
    )
    log_level: str = Field(
        default="INFO",
        description="Logging level"
    )
    
    # Model Drift Detection
    drift_detection_enabled: bool = Field(
        default=True,
        description="Enable model drift detection"
    )
    drift_threshold: float = Field(
        default=0.1,
        description="Threshold for drift detection"
    )
    retraining_cadence_days: int = Field(
        default=30,
        description="Days between model retraining checks"
    )
    
    # Escalation Settings
    escalation_timeout_minutes: int = Field(
        default=30,
        description="Minutes before auto-escalation"
    )
    max_retries: int = Field(
        default=3,
        description="Maximum retries for failed operations"
    )
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "allow"


# Global settings instance
settings = Settings()
