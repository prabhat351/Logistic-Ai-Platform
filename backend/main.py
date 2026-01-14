"""
Logistics AI Platform - Main FastAPI Application
================================================
Enterprise-grade AI-powered logistics operations platform with LangGraph agents.
Implements comprehensive safety measures, guardrails, and audit logging.

NOW INCLUDES: Corpay Fleet Intelligence Integration
- Fuel Fraud Detection & Prevention
- Spend Controls Management
- AP Automation & Invoice Processing
- Fleet Analytics & Anomaly Detection
"""

import os
import sys
import logging
import uuid
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn

# Import custom modules
from config.settings import Settings
from services.database import DatabaseService
from services.audit_logger import AuditLogger
from agents.orchestrator import AgentOrchestrator
from utils.guardrails import GuardrailsManager
from utils.security import SecurityManager

# ===== CORPAY IMPORTS =====
from routes.corpay_routes import corpay_router
from agents.corpay_orchestrator import CorpayOrchestrator
from services.corpay_database import CorpayDatabaseService
# ===== END CORPAY IMPORTS =====

from dotenv import load_dotenv
load_dotenv()


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize settings
settings = Settings()

# Global instances
db_service: Optional[DatabaseService] = None
audit_logger: Optional[AuditLogger] = None
agent_orchestrator: Optional[AgentOrchestrator] = None
guardrails: Optional[GuardrailsManager] = None
security_manager: Optional[SecurityManager] = None

# ===== CORPAY GLOBAL INSTANCES =====
corpay_db: Optional[CorpayDatabaseService] = None
corpay_orchestrator: Optional[CorpayOrchestrator] = None
# ===== END CORPAY GLOBAL INSTANCES =====


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup/shutdown events."""
    global db_service, audit_logger, agent_orchestrator, guardrails, security_manager
    global corpay_db, corpay_orchestrator  # CORPAY
    
    logger.info("Starting Logistics AI Platform...")
    
    # Initialize core services
    db_service = DatabaseService(settings.mongodb_uri)
    await db_service.connect()
    
    audit_logger = AuditLogger(db_service)
    guardrails = GuardrailsManager(settings)
    security_manager = SecurityManager(settings)
    
    agent_orchestrator = AgentOrchestrator(
        settings=settings,
        db_service=db_service,
        audit_logger=audit_logger,
        guardrails=guardrails
    )
    await agent_orchestrator.initialize()
    
    logger.info("Core services initialized successfully")
    
    # ===== CORPAY INITIALIZATION =====
    try:
        # Check if database is connected before initializing Corpay
        if db_service is not None and db_service._is_connected():
            # Initialize Corpay Database Service - pass the actual MongoDB database object
            corpay_db = CorpayDatabaseService(db_service.db)
            await corpay_db.initialize_collections()
            await corpay_db.initialize_sample_data()
            logger.info("Corpay database initialized")
            
            # Initialize Corpay Agent Orchestrator
            corpay_orchestrator = CorpayOrchestrator(
                settings=settings,
                db_service=corpay_db,
                audit_logger=audit_logger,
                guardrails=guardrails
            )
            await corpay_orchestrator.initialize()
            logger.info("Corpay orchestrator initialized")
            
            # Store in app.state for route access
            app.state.corpay_db = corpay_db
            app.state.corpay_orchestrator = corpay_orchestrator
            app.state.audit_logger = audit_logger
            
            logger.info("Corpay Fleet Intelligence integration complete")
        else:
            logger.warning("Database not connected - Corpay features disabled")
            app.state.corpay_db = None
            app.state.corpay_orchestrator = None
            app.state.audit_logger = audit_logger
    except Exception as e:
        logger.error(f"Corpay initialization failed: {e}")
        logger.warning("Continuing without Corpay features...")
        app.state.corpay_db = None
        app.state.corpay_orchestrator = None
        app.state.audit_logger = audit_logger
    # ===== END CORPAY INITIALIZATION =====
    
    logger.info("All services initialized successfully")
    
    yield
    
    # Cleanup
    logger.info("Shutting down services...")
    await db_service.disconnect()
    logger.info("Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="Logistics AI Platform",
    description="Enterprise AI-powered logistics operations with LangGraph agents. Includes Corpay Fleet Intelligence.",
    version="1.1.0",  # Updated version for Corpay integration
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===== CORPAY ROUTER =====
app.include_router(corpay_router)
# ===== END CORPAY ROUTER =====


# ============== Pydantic Models ==============

class ConfigUpdate(BaseModel):
    azure_endpoint: str = Field(..., description="Azure OpenAI endpoint URL")
    azure_api_key: str = Field(..., description="Azure OpenAI API key")
    model_name: str = Field(default="gpt-4.1", description="Model name to use")

class OnboardingRequest(BaseModel):
    partner_id: Optional[str] = None
    company_name: str
    dot_number: Optional[str] = None
    mc_number: Optional[str] = None
    documents: List[Dict[str, Any]] = []
    contact_email: str
    contact_phone: Optional[str] = None
    business_type: str = "carrier"

class EmailRouterRequest(BaseModel):
    email_id: Optional[str] = None
    subject: str
    body: str
    sender: str
    attachments: List[str] = []
    received_at: Optional[datetime] = None

class TrackingRequest(BaseModel):
    shipment_id: str
    current_location: Optional[Dict[str, float]] = None
    destination: Dict[str, float]
    carrier_id: str
    scheduled_delivery: datetime

class BillingRequest(BaseModel):
    invoice_id: Optional[str] = None
    shipment_id: str
    carrier_id: str
    line_items: List[Dict[str, Any]]
    total_invoiced: float
    expected_total: float

class ChatMessage(BaseModel):
    message: str
    agent_type: Optional[str] = "general"
    context: Optional[Dict[str, Any]] = None

class ManualOverride(BaseModel):
    action_id: str
    override_reason: str
    new_action: str
    approved_by: str


# ============== Health & Config Endpoints ==============

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Logistics AI Platform",
        "version": "1.1.0",
        "status": "operational",
        "database_connected": db_service._is_connected() if db_service else False,
        "agents": [
            "Partner Onboarding & Compliance",
            "Email/Demand Router",
            "Predictive Tracking",
            "Billing & Reconciliation"
        ],
        # ===== CORPAY STATUS =====
        "corpay_integration": {
            "enabled": corpay_orchestrator is not None,
            "features": [
                "Fuel Fraud Detection",
                "Spend Controls",
                "AP Automation",
                "Fleet Analytics"
            ] if corpay_orchestrator else []
        }
        # ===== END CORPAY STATUS =====
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    db_status = await db_service.health_check() if db_service else False
    return {
        "status": "healthy" if db_status else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "database": "connected" if db_status else "in-memory mode",
        "database_type": "MongoDB Atlas" if db_status else "In-Memory Fallback",
        "agents_initialized": agent_orchestrator is not None,
        # ===== CORPAY HEALTH =====
        "corpay_status": {
            "initialized": corpay_orchestrator is not None,
            "database_ready": corpay_db is not None
        }
        # ===== END CORPAY HEALTH =====
    }


@app.post("/config/update")
async def update_config(config: ConfigUpdate, request: Request):
    """Update Azure OpenAI configuration."""
    try:
        # Validate and sanitize inputs
        sanitized_endpoint = guardrails.sanitize_url(config.azure_endpoint)
        
        # Update settings (in-memory, not persisted)
        settings.azure_endpoint = sanitized_endpoint
        settings.azure_api_key = config.azure_api_key
        settings.model_name = config.model_name
        
        # Reinitialize agent orchestrator with new config
        await agent_orchestrator.reinitialize(settings)
        
        # Log the configuration change (without sensitive data)
        await audit_logger.log_action(
            action_type="CONFIG_UPDATE",
            details={"endpoint_updated": True, "model": config.model_name},
            ip_address=request.client.host
        )
        
        return {"status": "success", "message": "Configuration updated successfully"}
    except Exception as e:
        logger.error(f"Config update failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/config/status")
async def config_status():
    """Get current configuration status (without sensitive data)."""
    return {
        "azure_configured": bool(settings.azure_endpoint and settings.azure_api_key),
        "model_name": settings.model_name,
        "confidence_threshold": settings.confidence_threshold,
        "auto_action_enabled": settings.auto_action_enabled,
        "database_connected": db_service._is_connected() if db_service else False,
        # ===== CORPAY CONFIG =====
        "corpay_enabled": corpay_orchestrator is not None
        # ===== END CORPAY CONFIG =====
    }


# ============== Partner Onboarding Agent Endpoints ==============

@app.post("/api/onboarding/process")
async def process_onboarding(request: OnboardingRequest, background_tasks: BackgroundTasks, req: Request):
    """Process partner onboarding with AI-powered document classification."""
    try:
        # Apply guardrails - sanitize PII
        sanitized_request = guardrails.sanitize_pii(request.model_dump())
        
        # Generate action ID for tracking
        action_id = str(uuid.uuid4())
        
        # Create partner in database FIRST
        partner_data = {
            "partner_id": request.partner_id,
            "company_name": request.company_name,
            "business_type": request.business_type,
            "contact_email": request.contact_email,
            "contact_phone": request.contact_phone,
            "documents": request.documents,
            "dot_number": request.dot_number,
            "mc_number": request.mc_number,
            "compliance": {
                "dot_number": request.dot_number or "",
                "mc_number": request.mc_number or "",
                "fmcsa_status": "pending",
                "insurance_verified": False,
                "insurance_expiry": None
            }
        }
        
        # Save to MongoDB
        created_partner = await db_service.create_partner(partner_data)
        logger.info(f"Created partner: {created_partner.get('partner_id')}")
        
        # Log the action
        await audit_logger.log_action(
            action_type="ONBOARDING_REQUEST",
            action_id=action_id,
            details={"partner_id": created_partner.get("partner_id"), "company": request.company_name},
            ip_address=req.client.host
        )
        
        # Process through onboarding agent
        result = await agent_orchestrator.run_onboarding_agent(
            partner_data=sanitized_request,
            action_id=action_id
        )
        
        # Update partner with AI results
        await db_service.update_partner(
            created_partner.get("partner_id"),
            {
                "status": result.get("recommended_action", "pending_review"),
                "onboarding_progress": result.get("onboarding_progress", 30),
                "ai_analysis": result
            }
        )
        
        # Check confidence threshold
        if result.get("confidence", 0) < settings.confidence_threshold:
            # Queue for human review
            await db_service.queue_for_review(
                action_id=action_id,
                agent_type="onboarding",
                data={**result, "partner_id": created_partner.get("partner_id")},
                reason="Low confidence score",
                priority="high"
            )
            result["requires_review"] = True
            result["review_reason"] = "Low confidence - queued for human approval"
        
        result["partner_id"] = created_partner.get("partner_id")
        result["saved_to_database"] = True
        
        return result
        
    except Exception as e:
        logger.error(f"Onboarding processing failed: {e}")
        await audit_logger.log_error(
            action_type="ONBOARDING_ERROR",
            error=str(e),
            details={"company_name": request.company_name}
        )
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/onboarding/status/{partner_id}")
async def get_onboarding_status(partner_id: str):
    """Get onboarding status for a partner."""
    status = await db_service.get_onboarding_status(partner_id)
    if not status:
        raise HTTPException(status_code=404, detail="Partner not found")
    return status


@app.get("/api/onboarding/partners")
async def get_all_partners():
    """Get all partners."""
    partners = await db_service.get_all_partners()
    return {"partners": partners, "total": len(partners)}


@app.get("/api/onboarding/compliance/{partner_id}")
async def get_compliance_status(partner_id: str):
    """Get DOT/FMCSA compliance status for a partner."""
    compliance = await agent_orchestrator.check_compliance(partner_id)
    return compliance


# ============== Email Router Agent Endpoints ==============

@app.post("/api/email/route")
async def route_email(request: EmailRouterRequest, req: Request):
    """Route incoming email with AI-powered classification."""
    try:
        action_id = str(uuid.uuid4())
        email_id = request.email_id or f"EML-{str(uuid.uuid4())[:8].upper()}"
        
        # Sanitize email content
        sanitized_body = guardrails.sanitize_email_content(request.body)
        sanitized_subject = guardrails.sanitize_text(request.subject)
        
        await audit_logger.log_action(
            action_type="EMAIL_ROUTING_REQUEST",
            action_id=action_id,
            details={"email_id": email_id, "subject": sanitized_subject[:50]},
            ip_address=req.client.host
        )
        
        result = await agent_orchestrator.run_email_router_agent(
            email_data={
                "email_id": email_id,
                "subject": sanitized_subject,
                "body": sanitized_body,
                "sender": request.sender,
                "attachments": request.attachments,
                "received_at": request.received_at or datetime.utcnow()
            },
            action_id=action_id
        )
        
        # Save email record to database
        email_record = await db_service.create_email_record({
            "email_id": email_id,
            "subject": sanitized_subject,
            "body": sanitized_body[:500],  # Truncate for storage
            "sender": request.sender,
            "received_at": (request.received_at or datetime.utcnow()).isoformat(),
            "classification": result.get("classification", {}),
            "routed_to": result.get("assigned_queue", "general_support"),
            "urgency": result.get("urgency", "medium"),
            "confidence": result.get("confidence", 0)
        })
        logger.info(f"Created email record: {email_id}")
        
        # Handle low confidence with fallback
        if result.get("confidence", 0) < settings.confidence_threshold:
            result["fallback_triggered"] = True
            result["assigned_queue"] = "general_support"
            await db_service.queue_for_review(
                action_id=action_id,
                agent_type="email_router",
                data={**result, "email_id": email_id},
                reason="Classification confidence below threshold",
                priority="medium"
            )
        
        result["email_id"] = email_id
        result["saved_to_database"] = True
        
        return result
        
    except Exception as e:
        logger.error(f"Email routing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/email/history")
async def get_email_history(limit: int = 50):
    """Get email routing history."""
    emails = await db_service.get_emails(limit)
    return {"emails": emails, "total": len(emails)}


@app.get("/api/email/classifications")
async def get_email_classifications():
    """Get available email classification categories."""
    return {
        "categories": [
            {"id": "urgent_load", "name": "Urgent Load Request", "priority": "high"},
            {"id": "rate_inquiry", "name": "Rate Inquiry", "priority": "medium"},
            {"id": "tracking_update", "name": "Tracking Update", "priority": "medium"},
            {"id": "complaint", "name": "Complaint/Issue", "priority": "high"},
            {"id": "documentation", "name": "Documentation Request", "priority": "low"},
            {"id": "general", "name": "General Inquiry", "priority": "low"}
        ],
        "urgency_levels": ["critical", "high", "medium", "low"]
    }


# ============== Predictive Tracking Agent Endpoints ==============

@app.post("/api/tracking/predict")
async def predict_tracking(request: TrackingRequest, req: Request):
    """Get AI-powered ETA predictions with autonomous execution capabilities."""
    try:
        action_id = str(uuid.uuid4())
        
        await audit_logger.log_action(
            action_type="TRACKING_PREDICTION_REQUEST",
            action_id=action_id,
            details={"shipment_id": request.shipment_id, "carrier": request.carrier_id},
            ip_address=req.client.host
        )
        
        result = await agent_orchestrator.run_tracking_agent(
            shipment_data=request.model_dump(),
            action_id=action_id
        )
        
        # Update shipment in database with prediction
        await db_service.update_shipment(
            request.shipment_id,
            {
                "eta_prediction": result.get("eta_prediction", {}),
                "current_location": request.current_location,
                "status": "in_transit"
            }
        )
        
        # Add deterministic overrides for safety-critical predictions
        if result.get("delay_probability", 0) > 0.8:
            result["auto_action"] = "notify_customer"
            result["requires_approval"] = not settings.auto_action_enabled
            
            await db_service.queue_for_review(
                action_id=action_id,
                agent_type="tracking",
                data={**result, "shipment_id": request.shipment_id},
                reason="High delay probability - customer notification recommended",
                priority="high"
            )
        
        result["saved_to_database"] = True
        
        return result
        
    except Exception as e:
        logger.error(f"Tracking prediction failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/tracking/shipments")
async def get_all_shipments():
    """Get all shipments with predictions."""
    shipments = await db_service.get_all_shipments()
    return {"shipments": shipments, "total": len(shipments)}


@app.get("/api/tracking/active")
async def get_active_shipments():
    """Get all active shipments."""
    shipments = await db_service.get_active_shipments()
    return {"shipments": shipments, "total": len(shipments)}


@app.get("/api/tracking/{shipment_id}")
async def get_shipment_tracking(shipment_id: str):
    """Get detailed tracking for a specific shipment."""
    tracking = await db_service.get_shipment_tracking(shipment_id)
    if not tracking:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return tracking


# ============== Billing & Reconciliation Agent Endpoints ==============

@app.post("/api/billing/reconcile")
async def reconcile_billing(request: BillingRequest, req: Request):
    """AI-powered billing reconciliation with rate mismatch detection."""
    try:
        action_id = str(uuid.uuid4())
        invoice_id = request.invoice_id or f"INV-{datetime.utcnow().strftime('%Y')}-{str(uuid.uuid4())[:4].upper()}"
        
        await audit_logger.log_action(
            action_type="BILLING_RECONCILIATION_REQUEST",
            action_id=action_id,
            details={"invoice_id": invoice_id, "expected_total": request.expected_total},
            ip_address=req.client.host
        )
        
        # Calculate discrepancy
        discrepancy = request.total_invoiced - request.expected_total
        
        result = await agent_orchestrator.run_billing_agent(
            billing_data={
                **request.model_dump(),
                "invoice_id": invoice_id,
                "discrepancy": discrepancy
            },
            action_id=action_id
        )
        
        # Create invoice in database
        invoice = await db_service.create_invoice({
            "invoice_id": invoice_id,
            "shipment_id": request.shipment_id,
            "carrier_id": request.carrier_id,
            "status": result.get("recommended_action", "pending_reconciliation"),
            "line_items": request.line_items,
            "total_invoiced": request.total_invoiced,
            "total_expected": request.expected_total,
            "discrepancy": discrepancy,
            "ai_analysis": result
        })
        logger.info(f"Created invoice: {invoice_id}")
        
        # Safety check for financial operations
        if abs(discrepancy) > settings.max_auto_approve_amount:
            result["requires_finance_approval"] = True
            result["auto_action_blocked"] = True
            await db_service.queue_for_review(
                action_id=action_id,
                agent_type="billing",
                data={**result, "invoice_id": invoice_id},
                reason=f"Discrepancy exceeds auto-approval limit: ${abs(discrepancy):.2f}",
                priority="high"
            )
            
            # Create dispute record
            if discrepancy != 0:
                await db_service.create_dispute({
                    "invoice_id": invoice_id,
                    "type": "rate_mismatch",
                    "amount": discrepancy,
                    "description": result.get("recommendation", "Rate discrepancy detected")
                })
        
        result["invoice_id"] = invoice_id
        result["saved_to_database"] = True
        
        return result
        
    except Exception as e:
        logger.error(f"Billing reconciliation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/billing/invoices")
async def get_invoices(status: Optional[str] = None):
    """Get all invoices with optional status filter."""
    invoices = await db_service.get_invoices(status)
    return {"invoices": invoices, "total": len(invoices)}


@app.get("/api/billing/invoice/{invoice_id}")
async def get_invoice(invoice_id: str):
    """Get specific invoice."""
    invoice = await db_service.get_invoice(invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice


@app.get("/api/billing/disputes")
async def get_billing_disputes():
    """Get all billing disputes awaiting resolution."""
    disputes = await db_service.get_billing_disputes()
    return {"disputes": disputes, "total": len(disputes)}


# ============== Chat Interface Endpoint ==============

@app.post("/api/chat")
async def chat(message: ChatMessage, req: Request):
    """General chat interface for interacting with AI agents."""
    try:
        action_id = str(uuid.uuid4())
        
        # Sanitize message content
        sanitized_message = guardrails.sanitize_text(message.message)
        
        await audit_logger.log_action(
            action_type="CHAT_MESSAGE",
            action_id=action_id,
            details={"agent_type": message.agent_type},
            ip_address=req.client.host
        )
        
        response = await agent_orchestrator.process_chat(
            message=sanitized_message,
            agent_type=message.agent_type,
            context=message.context,
            action_id=action_id
        )
        
        return {
            "response": response.get("message", ""),
            "agent": message.agent_type,
            "confidence": response.get("confidence", 0),
            "action_id": action_id,
            "suggested_actions": response.get("suggested_actions", [])
        }
        
    except Exception as e:
        logger.error(f"Chat processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== Human-in-the-Loop Endpoints ==============

@app.get("/api/review/queue")
async def get_review_queue(agent_type: Optional[str] = None):
    """Get items awaiting human review."""
    queue = await db_service.get_review_queue(agent_type)
    return {"items": queue, "total": len(queue)}


@app.post("/api/review/approve/{action_id}")
async def approve_action(action_id: str, approved_by: str, req: Request):
    """Approve a queued action."""
    try:
        result = await db_service.approve_action(action_id, approved_by)
        
        await audit_logger.log_action(
            action_type="ACTION_APPROVED",
            action_id=action_id,
            details={"approved_by": approved_by},
            ip_address=req.client.host
        )
        
        return {"status": "approved", "action_id": action_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/review/reject/{action_id}")
async def reject_action(action_id: str, reason: str, rejected_by: str, req: Request):
    """Reject a queued action."""
    try:
        result = await db_service.reject_action(action_id, reason, rejected_by)
        
        await audit_logger.log_action(
            action_type="ACTION_REJECTED",
            action_id=action_id,
            details={"rejected_by": rejected_by, "reason": reason},
            ip_address=req.client.host
        )
        
        return {"status": "rejected", "action_id": action_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/override")
async def manual_override(override: ManualOverride, req: Request):
    """Apply manual override to an AI action."""
    try:
        # Validate override authority
        if not security_manager.validate_override_authority(override.approved_by):
            raise HTTPException(status_code=403, detail="Unauthorized to perform override")
        
        result = await db_service.apply_override(
            action_id=override.action_id,
            new_action=override.new_action,
            reason=override.override_reason,
            approved_by=override.approved_by
        )
        
        await audit_logger.log_action(
            action_type="MANUAL_OVERRIDE",
            action_id=override.action_id,
            details={
                "new_action": override.new_action,
                "reason": override.override_reason,
                "approved_by": override.approved_by
            },
            ip_address=req.client.host
        )
        
        return {"status": "override_applied", "action_id": override.action_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============== Audit & Analytics Endpoints ==============

@app.get("/api/audit/logs")
async def get_audit_logs(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    action_type: Optional[str] = None,
    limit: int = 100
):
    """Get audit logs with optional filters."""
    logs = await audit_logger.get_logs(
        start_date=start_date,
        end_date=end_date,
        action_type=action_type,
        limit=limit
    )
    return {"logs": logs, "total": len(logs)}


@app.get("/api/analytics/dashboard")
async def get_dashboard_analytics():
    """Get comprehensive analytics for the dashboard."""
    analytics = await db_service.get_analytics()
    
    # ===== CORPAY ANALYTICS INTEGRATION =====
    if corpay_db:
        try:
            corpay_summary = await corpay_db.get_analytics_summary()
            analytics["corpay"] = corpay_summary
        except Exception as e:
            logger.error(f"Failed to get Corpay analytics: {e}")
            analytics["corpay"] = None
    # ===== END CORPAY ANALYTICS INTEGRATION =====
    
    return analytics


@app.get("/api/analytics/model-performance")
async def get_model_performance():
    """Get model performance metrics for drift detection."""
    performance = await db_service.get_model_performance()
    return {
        "accuracy": performance.get("accuracy", 0),
        "precision": performance.get("precision", 0),
        "recall": performance.get("recall", 0),
        "f1_score": performance.get("f1_score", 0),
        "drift_detected": performance.get("drift_detected", False),
        "last_retrained": performance.get("last_retrained"),
        "samples_since_retrain": performance.get("samples_since_retrain", 0)
    }


@app.get("/api/analytics/kpis")
async def get_kpis():
    """Get key performance indicators."""
    kpis = await db_service.get_kpis()
    
    # ===== CORPAY KPI INTEGRATION =====
    if corpay_db:
        try:
            corpay_summary = await corpay_db.get_analytics_summary()
            kpis["corpay_kpis"] = {
                "total_fuel_spend": corpay_summary.get("total_spend", 0),
                "fraud_alerts_open": corpay_summary.get("open_alerts", 0),
                "active_fuel_cards": corpay_summary.get("active_cards", 0),
                "pending_ap_invoices": corpay_summary.get("pending_invoices", 0)
            }
        except Exception as e:
            logger.error(f"Failed to get Corpay KPIs: {e}")
    # ===== END CORPAY KPI INTEGRATION =====
    
    return kpis


# ============== Safety & Guardrails Endpoints ==============

@app.get("/api/safety/thresholds")
async def get_safety_thresholds():
    """Get current safety thresholds."""
    return {
        "confidence_threshold": settings.confidence_threshold,
        "max_auto_approve_amount": settings.max_auto_approve_amount,
        "auto_action_enabled": settings.auto_action_enabled,
        "fail_mode": settings.fail_mode,
        "hallucination_detection": settings.hallucination_detection_enabled
    }


@app.post("/api/safety/thresholds")
async def update_safety_thresholds(thresholds: Dict[str, Any], req: Request):
    """Update safety thresholds."""
    try:
        if "confidence_threshold" in thresholds:
            value = thresholds["confidence_threshold"]
            if not 0 <= value <= 1:
                raise HTTPException(status_code=400, detail="Confidence threshold must be between 0 and 1")
            settings.confidence_threshold = value
        
        if "max_auto_approve_amount" in thresholds:
            settings.max_auto_approve_amount = thresholds["max_auto_approve_amount"]
        
        if "auto_action_enabled" in thresholds:
            settings.auto_action_enabled = thresholds["auto_action_enabled"]
        
        if "fail_mode" in thresholds:
            if thresholds["fail_mode"] not in ["open", "close"]:
                raise HTTPException(status_code=400, detail="Fail mode must be 'open' or 'close'")
            settings.fail_mode = thresholds["fail_mode"]
        
        await audit_logger.log_action(
            action_type="SAFETY_THRESHOLD_UPDATE",
            details=thresholds,
            ip_address=req.client.host
        )
        
        return {"status": "updated", "thresholds": thresholds}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============== Model Management Endpoints ==============

@app.get("/api/model/version")
async def get_model_version():
    """Get current model version and metadata."""
    return {
        "model_name": settings.model_name,
        "version": "1.1.0",  # Updated for Corpay
        "deployed_at": datetime.utcnow().isoformat(),
        "benchmarks": {
            "latency_p50": 450,
            "latency_p90": 850,
            "throughput": 100
        },
        # ===== CORPAY MODEL INFO =====
        "corpay_agents": {
            "fuel_fraud_detection": "active" if corpay_orchestrator else "disabled",
            "spend_control": "active" if corpay_orchestrator else "disabled",
            "ap_automation": "active" if corpay_orchestrator else "disabled",
            "fleet_analytics": "active" if corpay_orchestrator else "disabled"
        }
        # ===== END CORPAY MODEL INFO =====
    }


@app.get("/api/model/read-only")
async def get_read_only_mode():
    """Check if system is in read-only mode."""
    return {
        "read_only": settings.read_only_mode,
        "reason": settings.read_only_reason if settings.read_only_mode else None
    }


@app.post("/api/model/read-only")
async def set_read_only_mode(enabled: bool, reason: Optional[str] = None, req: Request = None):
    """Enable/disable read-only mode."""
    settings.read_only_mode = enabled
    settings.read_only_reason = reason if enabled else None
    
    await audit_logger.log_action(
        action_type="READ_ONLY_MODE_CHANGED",
        details={"enabled": enabled, "reason": reason},
        ip_address=req.client.host if req else "system"
    )
    
    return {"read_only": enabled, "reason": reason}


# ============== Database Debug Endpoints ==============

@app.get("/api/debug/database")
async def debug_database():
    """Debug endpoint to check database status."""
    base_info = {
        "connected": db_service._is_connected() if db_service else False,
        "database_name": db_service.database_name if db_service else None,
        "collections": {
            "partners": await db_service.db.partners.count_documents({}) if db_service._is_connected() else len(db_service._mock_data.get("partners", [])),
            "shipments": await db_service.db.shipments.count_documents({}) if db_service._is_connected() else len(db_service._mock_data.get("shipments", [])),
            "invoices": await db_service.db.invoices.count_documents({}) if db_service._is_connected() else len(db_service._mock_data.get("invoices", [])),
            "emails": await db_service.db.emails.count_documents({}) if db_service._is_connected() else len(db_service._mock_data.get("emails", [])),
            "review_queue": await db_service.db.review_queue.count_documents({}) if db_service._is_connected() else len(db_service._mock_data.get("review_queue", [])),
            "audit_logs": await db_service.db.audit_logs.count_documents({}) if db_service._is_connected() else len(db_service._mock_data.get("audit_logs", []))
        }
    }
    
    # ===== CORPAY DATABASE DEBUG =====
    if corpay_db and db_service._is_connected():
        try:
            base_info["corpay_collections"] = {
                "fuel_cards": await db_service.db.corpay_fuel_cards.count_documents({}),
                "transactions": await db_service.db.corpay_transactions.count_documents({}),
                "spend_controls": await db_service.db.corpay_spend_controls.count_documents({}),
                "invoices": await db_service.db.corpay_invoices.count_documents({}),
                "fraud_alerts": await db_service.db.corpay_fraud_alerts.count_documents({}),
                "analytics": await db_service.db.corpay_analytics.count_documents({})
            }
        except Exception as e:
            base_info["corpay_collections"] = {"error": str(e)}
    # ===== END CORPAY DATABASE DEBUG =====
    
    return base_info


# ===== CORPAY QUICK ACCESS ENDPOINTS =====
# These provide quick access to Corpay features from the main API

@app.get("/api/corpay-status")
async def corpay_quick_status():
    """Quick status check for Corpay integration."""
    if not corpay_db:
        return {
            "enabled": False,
            "message": "Corpay integration not initialized"
        }
    
    try:
        summary = await corpay_db.get_analytics_summary()
        return {
            "enabled": True,
            "summary": summary,
            "endpoints": {
                "dashboard": "/api/corpay/dashboard",
                "cards": "/api/corpay/cards",
                "transactions": "/api/corpay/transactions",
                "alerts": "/api/corpay/alerts",
                "invoices": "/api/corpay/invoices",
                "analytics": "/api/corpay/analytics/summary"
            }
        }
    except Exception as e:
        return {
            "enabled": True,
            "error": str(e)
        }

# ===== END CORPAY QUICK ACCESS ENDPOINTS =====


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8002,
        reload=True,
        log_level="info"
    )