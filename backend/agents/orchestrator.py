"""
Agent Orchestrator for Logistics AI Platform
============================================
LangGraph-based multi-agent orchestration system with comprehensive
safety measures, guardrails, and human-in-the-loop capabilities.
"""

import logging
from typing import Dict, Any, Optional, List, TypedDict
from datetime import datetime
import json

from langgraph.graph import StateGraph, END
from langchain_openai import AzureChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)


# ============== State Definitions ==============

class AgentState(TypedDict):
    """State shared across all agents."""
    messages: List[Dict]
    action_id: str
    agent_type: str
    input_data: Dict
    confidence: float
    result: Dict
    requires_review: bool
    error: Optional[str]
    audit_trail: List[Dict]


class OnboardingState(AgentState):
    """State for onboarding agent."""
    partner_id: str
    documents: List[Dict]
    compliance_status: Dict
    validation_results: Dict


class EmailRouterState(AgentState):
    """State for email router agent."""
    email_content: Dict
    classification: Dict
    urgency: str
    assigned_queue: str


class TrackingState(AgentState):
    """State for tracking agent."""
    shipment_id: str
    current_location: Dict
    eta_prediction: Dict
    delay_factors: List[str]
    autonomous_actions: List[Dict]


class BillingState(AgentState):
    """State for billing agent."""
    invoice_id: str
    line_items: List[Dict]
    discrepancies: List[Dict]
    reconciliation_result: Dict


# ============== Agent Orchestrator ==============

class AgentOrchestrator:
    """
    Main orchestrator for all AI agents using LangGraph.
    Implements comprehensive safety measures and human-in-the-loop.
    """
    
    def __init__(self, settings, db_service, audit_logger, guardrails):
        self.settings = settings
        self.db = db_service
        self.audit = audit_logger
        self.guardrails = guardrails
        self.llm = None
        self.graphs = {}
        
    async def initialize(self):
        """Initialize the LLM and agent graphs."""
        if self.settings.azure_endpoint and self.settings.azure_api_key:
            await self._initialize_llm()
        await self._build_graphs()
        logger.info("Agent orchestrator initialized")
        
    async def reinitialize(self, settings):
        """Reinitialize with new settings."""
        self.settings = settings
        await self._initialize_llm()
        await self._build_graphs()
        logger.info("Agent orchestrator reinitialized with new settings")
        
    async def _initialize_llm(self):
        """Initialize Azure OpenAI LLM."""
        try:
            self.llm = AzureChatOpenAI(
                azure_endpoint=self.settings.azure_endpoint,
                api_key=self.settings.azure_api_key,
                api_version=self.settings.azure_api_version,
                deployment_name=self.settings.model_name,
                temperature=0.1,
                max_tokens=self.settings.max_tokens_per_request
            )
            logger.info(f"LLM initialized with model: {self.settings.model_name}")
        except Exception as e:
            logger.error(f"Failed to initialize LLM: {e}")
            self.llm = None
            
    async def _build_graphs(self):
        """Build all agent graphs."""
        self.graphs["onboarding"] = self._build_onboarding_graph()
        self.graphs["email_router"] = self._build_email_router_graph()
        self.graphs["tracking"] = self._build_tracking_graph()
        self.graphs["billing"] = self._build_billing_graph()
        self.graphs["chat"] = self._build_chat_graph()
        
    # ============== Onboarding Agent ==============
    
    def _build_onboarding_graph(self) -> StateGraph:
        """Build the partner onboarding agent graph."""
        orchestrator = self
        
        async def classify_documents(state: OnboardingState) -> OnboardingState:
            """Classify uploaded documents."""
            documents = state.get("documents", [])
            classification_results = []
            
            if orchestrator.llm:
                prompt = ChatPromptTemplate.from_messages([
                    ("system", """You are a document classification expert for logistics partner onboarding.
                    Classify each document into one of these categories:
                    - W9: Tax identification form
                    - Certificate of Insurance: Insurance documentation
                    - Operating Authority: MC/DOT authority documentation
                    - Driver License: CDL documentation
                    - Safety Record: Safety/inspection records
                    - Contract: Service agreements
                    - Unknown: Cannot classify
                    
                    Respond with JSON: {{"document_type": "type", "confidence": 0.0-1.0, "issues": []}}
                    """),
                    ("human", "Classify this document: {doc_info}")
                ])
                
                for doc in documents:
                    try:
                        sanitized_doc = orchestrator.guardrails.sanitize_pii(doc)
                        response = await orchestrator.llm.ainvoke(
                            prompt.format(doc_info=json.dumps(sanitized_doc))
                        )
                        result = json.loads(response.content)
                        result["original_filename"] = doc.get("filename", "unknown")
                        classification_results.append(result)
                    except Exception as e:
                        logger.error(f"Document classification error: {e}")
                        classification_results.append({
                            "document_type": "Unknown",
                            "confidence": 0.0,
                            "issues": [str(e)],
                            "original_filename": doc.get("filename", "unknown")
                        })
            else:
                for doc in documents:
                    doc_type = doc.get("type", "Unknown")
                    classification_results.append({
                        "document_type": doc_type,
                        "confidence": 0.85,
                        "issues": [],
                        "original_filename": doc.get("filename", "unknown")
                    })
            
            state["validation_results"]["documents"] = classification_results
            return state
        
        async def validate_compliance(state: OnboardingState) -> OnboardingState:
            """Validate DOT/FMCSA compliance."""
            partner_data = state.get("input_data", {})
            compliance = partner_data.get("compliance", {})
            
            validation = {
                "dot_valid": False,
                "mc_valid": False,
                "fmcsa_authorized": False,
                "insurance_valid": False,
                "issues": []
            }
            
            dot_number = compliance.get("dot_number", "")
            if dot_number and len(dot_number) >= 6:
                validation["dot_valid"] = True
            else:
                validation["issues"].append("Invalid DOT number format")
                
            mc_number = compliance.get("mc_number", "")
            if mc_number and mc_number.startswith("MC-"):
                validation["mc_valid"] = True
            else:
                validation["issues"].append("Invalid MC number format")
                
            fmcsa_status = compliance.get("fmcsa_status", "")
            if fmcsa_status == "authorized":
                validation["fmcsa_authorized"] = True
            else:
                validation["issues"].append(f"FMCSA status not authorized: {fmcsa_status}")
                
            insurance_verified = compliance.get("insurance_verified", False)
            insurance_expiry = compliance.get("insurance_expiry")
            if insurance_verified and insurance_expiry:
                validation["insurance_valid"] = True
            else:
                validation["issues"].append("Insurance verification incomplete")
            
            state["compliance_status"] = validation
            state["validation_results"]["compliance"] = validation
            
            valid_count = sum([
                validation["dot_valid"],
                validation["mc_valid"],
                validation["fmcsa_authorized"],
                validation["insurance_valid"]
            ])
            state["confidence"] = valid_count / 4.0
            
            return state
        
        async def determine_action(state: OnboardingState) -> OnboardingState:
            """Determine next action based on validation results."""
            compliance = state.get("compliance_status", {})
            doc_results = state.get("validation_results", {}).get("documents", [])
            
            all_valid = all([
                compliance.get("dot_valid"),
                compliance.get("mc_valid"),
                compliance.get("fmcsa_authorized"),
                compliance.get("insurance_valid")
            ])
            
            docs_verified = all(
                d.get("confidence", 0) >= 0.8 
                for d in doc_results
            )
            
            if all_valid and docs_verified:
                state["result"] = {
                    "action": "activate_partner",
                    "status": "approved",
                    "message": "Partner meets all compliance requirements"
                }
            else:
                state["result"] = {
                    "action": "queue_for_review",
                    "status": "pending_review",
                    "message": "Manual review required",
                    "issues": compliance.get("issues", [])
                }
                state["requires_review"] = True
                
            override = orchestrator.guardrails.apply_deterministic_override(
                action=state["result"]["action"],
                context={"partner_data": state.get("input_data", {})}
            )
            
            if override:
                state["result"]["override_applied"] = True
                state["result"]["original_action"] = state["result"]["action"]
                state["result"]["action"] = override["action"]
                state["result"]["override_reason"] = override["reason"]
                state["requires_review"] = True
                
            return state
        
        graph = StateGraph(OnboardingState)
        graph.add_node("classify_documents", classify_documents)
        graph.add_node("validate_compliance", validate_compliance)
        graph.add_node("determine_action", determine_action)
        
        graph.set_entry_point("classify_documents")
        graph.add_edge("classify_documents", "validate_compliance")
        graph.add_edge("validate_compliance", "determine_action")
        graph.add_edge("determine_action", END)
        
        return graph.compile()
    
    # ============== Email Router Agent ==============
    
    def _build_email_router_graph(self) -> StateGraph:
        """Build the email router agent graph."""
        orchestrator = self
        
        def get_response_time(urgency: str) -> str:
            times = {
                "critical": "15 minutes",
                "high": "1 hour",
                "medium": "4 hours",
                "low": "24 hours"
            }
            return times.get(urgency, "4 hours")
        
        async def classify_email(state: EmailRouterState) -> EmailRouterState:
            """Classify email content and urgency."""
            email = state.get("email_content", {})
            subject = email.get("subject", "")
            body = email.get("body", "")
            
            classification = {
                "category": "general",
                "confidence": 0.5,
                "urgency": "medium",
                "keywords": []
            }
            
            if orchestrator.llm:
                prompt = ChatPromptTemplate.from_messages([
                    ("system", """You are an email classification expert for logistics operations.
                    Classify emails into these categories:
                    - urgent_load: Time-sensitive load requests or capacity needs
                    - rate_inquiry: Rate quotes or pricing questions
                    - tracking_update: Shipment status or location inquiries
                    - complaint: Customer complaints or issues
                    - documentation: Document requests or submissions
                    - general: General inquiries
                    
                    Also determine urgency: critical, high, medium, low
                    
                    Respond with JSON: {{
                        "category": "category_name",
                        "confidence": 0.0-1.0,
                        "urgency": "level",
                        "keywords": ["key", "words"],
                        "suggested_response_time": "X hours"
                    }}
                    """),
                    ("human", "Subject: {subject}\n\nBody: {body}")
                ])
                
                try:
                    response = await orchestrator.llm.ainvoke(
                        prompt.format(subject=subject, body=body)
                    )
                    classification = json.loads(response.content)
                except Exception as e:
                    logger.error(f"Email classification error: {e}")
            else:
                lower_subject = subject.lower()
                lower_body = body.lower()
                combined = f"{lower_subject} {lower_body}"
                
                if any(word in combined for word in ["urgent", "asap", "immediately", "emergency"]):
                    classification["urgency"] = "critical"
                    classification["category"] = "urgent_load"
                    classification["confidence"] = 0.75
                elif any(word in combined for word in ["rate", "quote", "pricing", "cost"]):
                    classification["category"] = "rate_inquiry"
                    classification["confidence"] = 0.80
                elif any(word in combined for word in ["tracking", "where", "status", "eta"]):
                    classification["category"] = "tracking_update"
                    classification["confidence"] = 0.80
                elif any(word in combined for word in ["complaint", "issue", "problem", "disappointed"]):
                    classification["category"] = "complaint"
                    classification["urgency"] = "high"
                    classification["confidence"] = 0.75
                elif any(word in combined for word in ["document", "paperwork", "w9", "insurance"]):
                    classification["category"] = "documentation"
                    classification["confidence"] = 0.80
                    
            state["classification"] = classification
            state["urgency"] = classification.get("urgency", "medium")
            state["confidence"] = classification.get("confidence", 0.5)
            
            return state
        
        async def route_email(state: EmailRouterState) -> EmailRouterState:
            """Route email to appropriate queue."""
            classification = state.get("classification", {})
            category = classification.get("category", "general")
            urgency = classification.get("urgency", "medium")
            
            queue_mapping = {
                "urgent_load": "capacity_team",
                "rate_inquiry": "sales_team",
                "tracking_update": "operations_team",
                "complaint": "customer_success",
                "documentation": "compliance_team",
                "general": "general_support"
            }
            
            assigned_queue = queue_mapping.get(category, "general_support")
            
            if urgency == "critical":
                assigned_queue = f"{assigned_queue}_priority"
                
            state["assigned_queue"] = assigned_queue
            state["result"] = {
                "action": "route_email",
                "queue": assigned_queue,
                "category": category,
                "urgency": urgency,
                "estimated_response_time": get_response_time(urgency)
            }
            
            if state["confidence"] < orchestrator.settings.confidence_threshold:
                state["result"]["fallback_triggered"] = True
                state["result"]["original_queue"] = assigned_queue
                state["assigned_queue"] = "general_support"
                state["requires_review"] = True
                
            return state
        
        graph = StateGraph(EmailRouterState)
        graph.add_node("classify_email", classify_email)
        graph.add_node("route_email", route_email)
        
        graph.set_entry_point("classify_email")
        graph.add_edge("classify_email", "route_email")
        graph.add_edge("route_email", END)
        
        return graph.compile()
    
    # ============== Tracking Agent ==============
    
    def _build_tracking_graph(self) -> StateGraph:
        """Build the predictive tracking agent graph."""
        orchestrator = self
        
        async def analyze_location(state: TrackingState) -> TrackingState:
            """Analyze current location and conditions."""
            shipment = state.get("input_data", {})
            current = shipment.get("current_location", {})
            destination = shipment.get("destination", {})
            
            if current and destination:
                lat_diff = abs(current.get("lat", 0) - destination.get("lat", 0))
                lng_diff = abs(current.get("lng", 0) - destination.get("lng", 0))
                estimated_distance = (lat_diff + lng_diff) * 69
            else:
                estimated_distance = 500
                
            delay_factors = []
            delay_probability = 0.1
            
            weather_clear = True
            traffic_light = True
            hos_compliant = True
            
            if not weather_clear:
                delay_factors.append("weather_warning")
                delay_probability += 0.2
            if not traffic_light:
                delay_factors.append("traffic_heavy")
                delay_probability += 0.15
            if not hos_compliant:
                delay_factors.append("hos_approaching_limit")
                delay_probability += 0.25
                
            state["delay_factors"] = delay_factors
            state["eta_prediction"] = {
                "estimated_distance_miles": estimated_distance,
                "delay_probability": min(delay_probability, 0.95),
                "weather_impact": not weather_clear,
                "traffic_impact": not traffic_light,
                "hos_impact": not hos_compliant
            }
            
            return state
        
        async def predict_eta(state: TrackingState) -> TrackingState:
            """Generate ETA prediction."""
            prediction = state.get("eta_prediction", {})
            
            distance = prediction.get("estimated_distance_miles", 500)
            delay_prob = prediction.get("delay_probability", 0.1)
            
            base_speed_mph = 55
            base_hours = distance / base_speed_mph
            
            p50_hours = base_hours * (1 + delay_prob * 0.5)
            p90_hours = base_hours * (1 + delay_prob * 1.5)
            
            base_confidence = 0.85
            confidence = base_confidence * (1 - delay_prob * 0.3)
            
            state["eta_prediction"].update({
                "p50_hours": round(p50_hours, 1),
                "p90_hours": round(p90_hours, 1),
                "confidence": round(confidence, 2),
                "prediction_factors": state.get("delay_factors", [])
            })
            
            state["confidence"] = confidence
            
            return state
        
        async def determine_autonomous_actions(state: TrackingState) -> TrackingState:
            """Determine if autonomous actions should be taken."""
            prediction = state.get("eta_prediction", {})
            delay_prob = prediction.get("delay_probability", 0)
            
            actions = []
            
            if delay_prob > 0.8:
                actions.append({
                    "action": "notify_customer",
                    "trigger": "high_delay_probability",
                    "requires_approval": not orchestrator.settings.auto_action_enabled
                })
                
            if delay_prob > 0.6:
                actions.append({
                    "action": "alert_operations",
                    "trigger": "moderate_delay_probability",
                    "requires_approval": False
                })
                
            if "weather_warning" in state.get("delay_factors", []):
                actions.append({
                    "action": "check_alternate_routes",
                    "trigger": "weather_conditions",
                    "requires_approval": False
                })
                
            state["autonomous_actions"] = actions
            state["result"] = {
                "action": "prediction_complete",
                "eta_prediction": prediction,
                "autonomous_actions": actions,
                "delay_factors": state.get("delay_factors", [])
            }
            
            if delay_prob > orchestrator.settings.confidence_threshold:
                state["requires_review"] = True
                
            return state
        
        graph = StateGraph(TrackingState)
        graph.add_node("analyze_location", analyze_location)
        graph.add_node("predict_eta", predict_eta)
        graph.add_node("determine_autonomous_actions", determine_autonomous_actions)
        
        graph.set_entry_point("analyze_location")
        graph.add_edge("analyze_location", "predict_eta")
        graph.add_edge("predict_eta", "determine_autonomous_actions")
        graph.add_edge("determine_autonomous_actions", END)
        
        return graph.compile()
    
    # ============== Billing Agent ==============
    
    def _build_billing_graph(self) -> StateGraph:
        """Build the billing reconciliation agent graph."""
        orchestrator = self
        
        async def analyze_line_items(state: BillingState) -> BillingState:
            """Analyze invoice line items for discrepancies."""
            line_items = state.get("input_data", {}).get("line_items", [])
            discrepancies = []
            
            for item in line_items:
                invoiced = item.get("amount", 0)
                expected = item.get("expected", 0)
                
                if invoiced != expected:
                    discrepancy = {
                        "description": item.get("description", "Unknown"),
                        "invoiced": invoiced,
                        "expected": expected,
                        "difference": invoiced - expected,
                        "percentage_diff": abs((invoiced - expected) / expected * 100) if expected else 0
                    }
                    discrepancies.append(discrepancy)
                    
            state["discrepancies"] = discrepancies
            state["line_items"] = line_items
            
            return state
        
        async def calculate_reconciliation(state: BillingState) -> BillingState:
            """Calculate reconciliation recommendations."""
            discrepancies = state.get("discrepancies", [])
            input_data = state.get("input_data", {})
            
            total_invoiced = input_data.get("total_invoiced", 0)
            total_expected = input_data.get("expected_total", 0)
            total_discrepancy = sum(d.get("difference", 0) for d in discrepancies)
            
            if abs(total_discrepancy) < 0.01:
                action = "auto_approve"
                confidence = 0.98
            elif abs(total_discrepancy) <= orchestrator.settings.max_auto_approve_amount:
                action = "approve_with_note"
                confidence = 0.85
            else:
                action = "flag_for_review"
                confidence = 0.75
                
            state["reconciliation_result"] = {
                "total_invoiced": total_invoiced,
                "total_expected": total_expected,
                "total_discrepancy": total_discrepancy,
                "discrepancy_count": len(discrepancies),
                "recommended_action": action
            }
            
            state["confidence"] = confidence
            
            return state
        
        async def generate_recommendation(state: BillingState) -> BillingState:
            """Generate final recommendation with AI analysis."""
            reconciliation = state.get("reconciliation_result", {})
            discrepancies = state.get("discrepancies", [])
            
            recommendation = {
                "action": reconciliation.get("recommended_action", "flag_for_review"),
                "confidence": state.get("confidence", 0.5),
                "discrepancies": discrepancies,
                "summary": ""
            }
            
            if orchestrator.llm and discrepancies:
                prompt = ChatPromptTemplate.from_messages([
                    ("system", """You are a billing reconciliation expert.
                    Analyze the discrepancies and provide a brief summary and recommendation.
                    Be concise and focus on actionable insights.
                    """),
                    ("human", "Discrepancies: {discrepancies}")
                ])
                
                try:
                    sanitized = orchestrator.guardrails.sanitize_pii({"discrepancies": discrepancies})
                    response = await orchestrator.llm.ainvoke(
                        prompt.format(discrepancies=json.dumps(sanitized["discrepancies"]))
                    )
                    recommendation["summary"] = response.content
                except Exception as e:
                    logger.error(f"Billing analysis error: {e}")
                    recommendation["summary"] = f"Found {len(discrepancies)} discrepancies totaling ${reconciliation.get('total_discrepancy', 0):.2f}"
            else:
                recommendation["summary"] = f"Invoice matches expected amounts" if not discrepancies else f"Found {len(discrepancies)} discrepancies"
                
            if abs(reconciliation.get("total_discrepancy", 0)) > orchestrator.settings.max_auto_approve_amount:
                recommendation["requires_finance_approval"] = True
                recommendation["auto_action_blocked"] = True
                state["requires_review"] = True
                
            state["result"] = recommendation
            
            return state
        
        graph = StateGraph(BillingState)
        graph.add_node("analyze_line_items", analyze_line_items)
        graph.add_node("calculate_reconciliation", calculate_reconciliation)
        graph.add_node("generate_recommendation", generate_recommendation)
        
        graph.set_entry_point("analyze_line_items")
        graph.add_edge("analyze_line_items", "calculate_reconciliation")
        graph.add_edge("calculate_reconciliation", "generate_recommendation")
        graph.add_edge("generate_recommendation", END)
        
        return graph.compile()
    
    # ============== Chat Agent ==============
    
    def _build_chat_graph(self) -> StateGraph:
        """Build the general chat agent graph."""
        orchestrator = self
        
        async def process_message(state: AgentState) -> AgentState:
            """Process chat message."""
            message = state.get("input_data", {}).get("message", "")
            agent_type = state.get("agent_type", "general")
            
            response = {
                "message": "",
                "confidence": 0.85,
                "suggested_actions": []
            }
            
            if orchestrator.llm:
                system_prompts = {
                    "general": """You are a helpful logistics AI assistant. Help users with:
                    - Partner onboarding and compliance questions
                    - Shipment tracking and ETA inquiries
                    - Billing and invoice questions
                    - Email routing and prioritization
                    Be concise and professional.""",
                    "onboarding": """You are a partner onboarding specialist. Help with:
                    - Document requirements and verification
                    - DOT/FMCSA compliance questions
                    - Onboarding status inquiries""",
                    "tracking": """You are a shipment tracking specialist. Help with:
                    - ETA predictions and updates
                    - Delay notifications
                    - Route optimization questions""",
                    "billing": """You are a billing reconciliation specialist. Help with:
                    - Invoice discrepancy questions
                    - Rate verification
                    - Payment status inquiries"""
                }
                
                prompt = ChatPromptTemplate.from_messages([
                    ("system", system_prompts.get(agent_type, system_prompts["general"])),
                    ("human", "{message}")
                ])
                
                try:
                    sanitized_message = orchestrator.guardrails.sanitize_text(message)
                    llm_response = await orchestrator.llm.ainvoke(
                        prompt.format(message=sanitized_message)
                    )
                    response["message"] = llm_response.content
                except Exception as e:
                    logger.error(f"Chat processing error: {e}")
                    response["message"] = "I apologize, but I'm having trouble processing your request. Please try again or contact support."
                    response["confidence"] = 0.0
            else:
                response["message"] = "AI assistant is not configured. Please configure Azure OpenAI settings."
                response["confidence"] = 0.0
                
            state["result"] = response
            state["confidence"] = response["confidence"]
            
            return state
        
        graph = StateGraph(AgentState)
        graph.add_node("process_message", process_message)
        
        graph.set_entry_point("process_message")
        graph.add_edge("process_message", END)
        
        return graph.compile()
    
    # ============== Public API Methods ==============
    
    async def run_onboarding_agent(self, partner_data: Dict, action_id: str) -> Dict:
        """Run the onboarding agent."""
        initial_state = {
            "messages": [],
            "action_id": action_id,
            "agent_type": "onboarding",
            "input_data": partner_data,
            "confidence": 0.0,
            "result": {},
            "requires_review": False,
            "error": None,
            "audit_trail": [],
            "partner_id": partner_data.get("partner_id", ""),
            "documents": partner_data.get("documents", []),
            "compliance_status": {},
            "validation_results": {}
        }
        
        try:
            result = await self.graphs["onboarding"].ainvoke(initial_state)
            
            await self.audit.log_action(
                action_type="ONBOARDING_AGENT_RUN",
                action_id=action_id,
                details={"result": result.get("result", {})}
            )
            
            return {
                "action_id": action_id,
                "confidence": result.get("confidence", 0),
                "result": result.get("result", {}),
                "validation_results": result.get("validation_results", {}),
                "requires_review": result.get("requires_review", False)
            }
        except Exception as e:
            logger.error(f"Onboarding agent error: {e}")
            return self.guardrails.get_fail_safe_response("onboarding")
    
    async def run_email_router_agent(self, email_data: Dict, action_id: str) -> Dict:
        """Run the email router agent."""
        initial_state = {
            "messages": [],
            "action_id": action_id,
            "agent_type": "email_router",
            "input_data": email_data,
            "confidence": 0.0,
            "result": {},
            "requires_review": False,
            "error": None,
            "audit_trail": [],
            "email_content": email_data,
            "classification": {},
            "urgency": "medium",
            "assigned_queue": ""
        }
        
        try:
            result = await self.graphs["email_router"].ainvoke(initial_state)
            
            await self.audit.log_action(
                action_type="EMAIL_ROUTER_AGENT_RUN",
                action_id=action_id,
                details={"classification": result.get("classification", {})}
            )
            
            return {
                "action_id": action_id,
                "confidence": result.get("confidence", 0),
                "classification": result.get("classification", {}),
                "assigned_queue": result.get("assigned_queue", "general_support"),
                "urgency": result.get("urgency", "medium"),
                "result": result.get("result", {}),
                "requires_review": result.get("requires_review", False)
            }
        except Exception as e:
            logger.error(f"Email router agent error: {e}")
            return self.guardrails.get_fail_safe_response("email_router")
    
    async def run_tracking_agent(self, shipment_data: Dict, action_id: str) -> Dict:
        """Run the tracking prediction agent."""
        initial_state = {
            "messages": [],
            "action_id": action_id,
            "agent_type": "tracking",
            "input_data": shipment_data,
            "confidence": 0.0,
            "result": {},
            "requires_review": False,
            "error": None,
            "audit_trail": [],
            "shipment_id": shipment_data.get("shipment_id", ""),
            "current_location": shipment_data.get("current_location", {}),
            "eta_prediction": {},
            "delay_factors": [],
            "autonomous_actions": []
        }
        
        try:
            result = await self.graphs["tracking"].ainvoke(initial_state)
            
            await self.audit.log_action(
                action_type="TRACKING_AGENT_RUN",
                action_id=action_id,
                details={"prediction": result.get("eta_prediction", {})}
            )
            
            return {
                "action_id": action_id,
                "confidence": result.get("confidence", 0),
                "eta_prediction": result.get("eta_prediction", {}),
                "delay_factors": result.get("delay_factors", []),
                "autonomous_actions": result.get("autonomous_actions", []),
                "result": result.get("result", {}),
                "requires_review": result.get("requires_review", False)
            }
        except Exception as e:
            logger.error(f"Tracking agent error: {e}")
            return self.guardrails.get_fail_safe_response("tracking")
    
    async def run_billing_agent(self, billing_data: Dict, action_id: str) -> Dict:
        """Run the billing reconciliation agent."""
        initial_state = {
            "messages": [],
            "action_id": action_id,
            "agent_type": "billing",
            "input_data": billing_data,
            "confidence": 0.0,
            "result": {},
            "requires_review": False,
            "error": None,
            "audit_trail": [],
            "invoice_id": billing_data.get("invoice_id", ""),
            "line_items": billing_data.get("line_items", []),
            "discrepancies": [],
            "reconciliation_result": {}
        }
        
        try:
            result = await self.graphs["billing"].ainvoke(initial_state)
            
            await self.audit.log_action(
                action_type="BILLING_AGENT_RUN",
                action_id=action_id,
                details={"reconciliation": result.get("reconciliation_result", {})}
            )
            
            return {
                "action_id": action_id,
                "confidence": result.get("confidence", 0),
                "discrepancies": result.get("discrepancies", []),
                "reconciliation_result": result.get("reconciliation_result", {}),
                "result": result.get("result", {}),
                "requires_review": result.get("requires_review", False),
                "discrepancy_amount": result.get("reconciliation_result", {}).get("total_discrepancy", 0)
            }
        except Exception as e:
            logger.error(f"Billing agent error: {e}")
            return self.guardrails.get_fail_safe_response("billing")
    
    async def process_chat(
        self,
        message: str,
        agent_type: str,
        context: Optional[Dict],
        action_id: str
    ) -> Dict:
        """Process a chat message."""
        initial_state = {
            "messages": [],
            "action_id": action_id,
            "agent_type": agent_type,
            "input_data": {"message": message, "context": context or {}},
            "confidence": 0.0,
            "result": {},
            "requires_review": False,
            "error": None,
            "audit_trail": []
        }
        
        try:
            result = await self.graphs["chat"].ainvoke(initial_state)
            return result.get("result", {})
        except Exception as e:
            logger.error(f"Chat processing error: {e}")
            return {
                "message": "I'm sorry, I encountered an error processing your request.",
                "confidence": 0.0,
                "suggested_actions": []
            }
    
    async def check_compliance(self, partner_id: str) -> Dict:
        """Check compliance status for a partner."""
        partner = await self.db.get_onboarding_status(partner_id)
        if not partner:
            return {"error": "Partner not found"}
            
        compliance = partner.get("compliance", {})
        return {
            "partner_id": partner_id,
            "compliance": compliance,
            "status": partner.get("status", "unknown"),
            "documents": partner.get("documents", [])
        }
