"""
Corpay Agent Orchestrator for Logistics AI Platform
====================================================
LangGraph-based multi-agent system for Corpay Fleet Intelligence features:
- Fuel Fraud Detection & Prevention
- Spend Controls Management
- AP Automation & Invoice Processing
- Fleet Analytics & Anomaly Detection
"""

import logging
from typing import Dict, Any, Optional, List, TypedDict
from datetime import datetime, timedelta
import json
import uuid
from math import radians, cos, sin, asin, sqrt

from langgraph.graph import StateGraph, END

logger = logging.getLogger(__name__)


# ============== State Definitions ==============

class CorpayAgentState(TypedDict):
    """Base state for Corpay agents."""
    messages: List[Dict]
    action_id: str
    agent_type: str
    input_data: Dict
    confidence: float
    result: Dict
    requires_review: bool
    error: Optional[str]
    audit_trail: List[Dict]


class FuelFraudState(CorpayAgentState):
    """State for fuel fraud detection agent."""
    transaction_id: str
    driver_id: str
    vehicle_id: str
    card_id: str
    transaction_data: Dict
    gps_data: Dict
    anomaly_scores: Dict
    fraud_indicators: List[str]
    risk_level: str  # low, medium, high, critical


class SpendControlState(CorpayAgentState):
    """State for spend control agent."""
    control_id: str
    driver_id: str
    vehicle_id: str
    control_rules: List[Dict]
    transaction_request: Dict
    validation_results: Dict
    approval_status: str


class APAutomationState(CorpayAgentState):
    """State for AP automation agent."""
    invoice_id: str
    vendor_id: str
    invoice_data: Dict
    line_items: List[Dict]
    matching_results: Dict
    approval_workflow: Dict
    payment_status: str


class FleetAnalyticsState(CorpayAgentState):
    """State for fleet analytics agent."""
    fleet_id: str
    analysis_type: str
    time_range: Dict
    metrics: Dict
    anomalies: List[Dict]
    recommendations: List[Dict]


# ============== Corpay Agent Orchestrator ==============

class CorpayOrchestrator:
    """
    Corpay-specific agent orchestrator for fleet intelligence features.
    Integrates with existing Logistics AI Platform infrastructure.
    """
    
    def __init__(self, settings, db_service, audit_logger, guardrails):
        self.settings = settings
        self.db = db_service
        self.audit = audit_logger
        self.guardrails = guardrails
        self.llm = None
        self.graphs = {}
        
        # Corpay-specific thresholds
        self.fraud_thresholds = {
            "distance_anomaly_miles": 50,  # Flag if transaction > 50 miles from vehicle
            "quantity_variance_percent": 20,  # Flag if fuel qty varies > 20% from tank capacity
            "frequency_limit_hours": 4,  # Flag if multiple transactions within 4 hours
            "velocity_anomaly_mph": 100,  # Flag if implied speed > 100 mph
            "amount_limit_daily": 500,  # Daily spend limit per card
        }
        
        # Spend control defaults
        self.default_controls = {
            "fuel_only": True,
            "daily_limit": 500,
            "transaction_limit": 200,
            "allowed_merchants": ["fuel_station", "truck_stop"],
            "time_restrictions": None,
            "geo_restrictions": None,
        }
        
    async def initialize(self):
        """Initialize Corpay agent graphs."""
        await self._build_graphs()
        logger.info("Corpay agent orchestrator initialized")
        
    async def _build_graphs(self):
        """Build all Corpay agent graphs."""
        self.graphs["fuel_fraud"] = self._build_fuel_fraud_graph()
        self.graphs["spend_control"] = self._build_spend_control_graph()
        self.graphs["ap_automation"] = self._build_ap_automation_graph()
        self.graphs["fleet_analytics"] = self._build_fleet_analytics_graph()
        
    # ============== Fuel Fraud Detection Agent ==============
    
    def _build_fuel_fraud_graph(self) -> StateGraph:
        """Build the fuel fraud detection agent graph."""
        orchestrator = self
        
        async def validate_transaction_location(state: FuelFraudState) -> FuelFraudState:
            """Validate transaction location against vehicle GPS."""
            transaction = state.get("transaction_data", {})
            gps_data = state.get("gps_data", {})
            fraud_indicators = state.get("fraud_indicators", [])
            anomaly_scores = state.get("anomaly_scores", {})
            
            # Get transaction location
            txn_lat = transaction.get("merchant_lat")
            txn_lng = transaction.get("merchant_lng")
            
            # Get vehicle location at transaction time
            vehicle_lat = gps_data.get("lat")
            vehicle_lng = gps_data.get("lng")
            
            if all([txn_lat, txn_lng, vehicle_lat, vehicle_lng]):
                # Calculate distance using Haversine formula
                distance = orchestrator._haversine_distance(
                    txn_lat, txn_lng, vehicle_lat, vehicle_lng
                )
                
                anomaly_scores["location_distance_miles"] = distance
                
                if distance > orchestrator.fraud_thresholds["distance_anomaly_miles"]:
                    fraud_indicators.append(f"LOCATION_MISMATCH: Transaction {distance:.1f} miles from vehicle")
                    anomaly_scores["location_anomaly"] = min(distance / 100, 1.0)
                else:
                    anomaly_scores["location_anomaly"] = 0.0
            else:
                # Missing GPS data - flag for review
                fraud_indicators.append("GPS_DATA_MISSING: Cannot verify vehicle location")
                anomaly_scores["location_anomaly"] = 0.5
                
            state["fraud_indicators"] = fraud_indicators
            state["anomaly_scores"] = anomaly_scores
            return state
        
        async def check_fuel_quantity(state: FuelFraudState) -> FuelFraudState:
            """Check if fuel quantity matches vehicle tank capacity."""
            transaction = state.get("transaction_data", {})
            fraud_indicators = state.get("fraud_indicators", [])
            anomaly_scores = state.get("anomaly_scores", {})
            
            fuel_gallons = transaction.get("fuel_gallons", 0)
            vehicle_tank_capacity = transaction.get("vehicle_tank_capacity", 150)  # Default for semi
            previous_fuel_level = transaction.get("previous_fuel_level_percent", 50)
            
            # Calculate expected max fill
            expected_max_fill = vehicle_tank_capacity * (1 - previous_fuel_level / 100)
            
            if fuel_gallons > expected_max_fill * 1.2:  # 20% tolerance
                variance = ((fuel_gallons - expected_max_fill) / expected_max_fill) * 100
                fraud_indicators.append(f"QUANTITY_ANOMALY: Purchased {fuel_gallons:.1f}gal, expected max {expected_max_fill:.1f}gal")
                anomaly_scores["quantity_anomaly"] = min(variance / 100, 1.0)
            else:
                anomaly_scores["quantity_anomaly"] = 0.0
                
            state["fraud_indicators"] = fraud_indicators
            state["anomaly_scores"] = anomaly_scores
            return state
        
        async def analyze_transaction_frequency(state: FuelFraudState) -> FuelFraudState:
            """Check for suspicious transaction frequency."""
            transaction = state.get("transaction_data", {})
            fraud_indicators = state.get("fraud_indicators", [])
            anomaly_scores = state.get("anomaly_scores", {})
            
            card_id = state.get("card_id")
            txn_time = transaction.get("timestamp")
            recent_transactions = transaction.get("recent_transactions", [])
            
            # Check for multiple transactions in short time
            if recent_transactions:
                for recent in recent_transactions:
                    time_diff_hours = (datetime.fromisoformat(txn_time) - 
                                      datetime.fromisoformat(recent["timestamp"])).total_seconds() / 3600
                    
                    if time_diff_hours < orchestrator.fraud_thresholds["frequency_limit_hours"]:
                        # Check implied velocity between transactions
                        if recent.get("merchant_lat") and recent.get("merchant_lng"):
                            distance = orchestrator._haversine_distance(
                                transaction.get("merchant_lat"), transaction.get("merchant_lng"),
                                recent.get("merchant_lat"), recent.get("merchant_lng")
                            )
                            implied_speed = distance / max(time_diff_hours, 0.1)
                            
                            if implied_speed > orchestrator.fraud_thresholds["velocity_anomaly_mph"]:
                                fraud_indicators.append(
                                    f"VELOCITY_ANOMALY: Implied speed {implied_speed:.0f}mph between transactions"
                                )
                                anomaly_scores["velocity_anomaly"] = min(implied_speed / 150, 1.0)
                                
                        fraud_indicators.append(
                            f"FREQUENCY_ANOMALY: Multiple transactions within {time_diff_hours:.1f} hours"
                        )
                        anomaly_scores["frequency_anomaly"] = 1.0 - (time_diff_hours / 4)
                        break
                        
            if "frequency_anomaly" not in anomaly_scores:
                anomaly_scores["frequency_anomaly"] = 0.0
            if "velocity_anomaly" not in anomaly_scores:
                anomaly_scores["velocity_anomaly"] = 0.0
                
            state["fraud_indicators"] = fraud_indicators
            state["anomaly_scores"] = anomaly_scores
            return state
        
        async def check_daily_limits(state: FuelFraudState) -> FuelFraudState:
            """Check if transaction exceeds daily spend limits."""
            transaction = state.get("transaction_data", {})
            fraud_indicators = state.get("fraud_indicators", [])
            anomaly_scores = state.get("anomaly_scores", {})
            
            amount = transaction.get("amount", 0)
            daily_spend = transaction.get("daily_spend_total", 0)
            daily_limit = transaction.get("daily_limit", orchestrator.fraud_thresholds["amount_limit_daily"])
            
            # Check if this transaction would exceed daily limit
            projected_total = daily_spend + amount
            
            if projected_total > daily_limit:
                fraud_indicators.append(
                    f"LIMIT_EXCEEDED: Daily spend ${projected_total:.2f} exceeds limit ${daily_limit:.2f}"
                )
                anomaly_scores["limit_anomaly"] = min((projected_total - daily_limit) / daily_limit, 1.0)
            else:
                anomaly_scores["limit_anomaly"] = 0.0
                
            state["fraud_indicators"] = fraud_indicators
            state["anomaly_scores"] = anomaly_scores
            return state
        
        async def calculate_risk_level(state: FuelFraudState) -> FuelFraudState:
            """Calculate overall fraud risk level."""
            anomaly_scores = state.get("anomaly_scores", {})
            fraud_indicators = state.get("fraud_indicators", [])
            
            # Weight the anomaly scores
            weights = {
                "location_anomaly": 0.35,
                "quantity_anomaly": 0.20,
                "frequency_anomaly": 0.15,
                "velocity_anomaly": 0.20,
                "limit_anomaly": 0.10,
            }
            
            total_score = sum(
                anomaly_scores.get(key, 0) * weight 
                for key, weight in weights.items()
            )
            
            # Determine risk level
            if total_score >= 0.7:
                risk_level = "critical"
                action = "block"
            elif total_score >= 0.5:
                risk_level = "high"
                action = "flag_for_review"
            elif total_score >= 0.3:
                risk_level = "medium"
                action = "alert_manager"
            else:
                risk_level = "low"
                action = "approve"
                
            state["risk_level"] = risk_level
            state["confidence"] = 1 - total_score  # Confidence in legitimacy
            state["result"] = {
                "action": action,
                "risk_level": risk_level,
                "risk_score": total_score,
                "fraud_indicators": fraud_indicators,
                "anomaly_scores": anomaly_scores,
                "recommendation": orchestrator._get_fraud_recommendation(risk_level, fraud_indicators)
            }
            
            if risk_level in ["high", "critical"]:
                state["requires_review"] = True
                
            return state
        
        # Build graph
        graph = StateGraph(FuelFraudState)
        graph.add_node("validate_location", validate_transaction_location)
        graph.add_node("check_quantity", check_fuel_quantity)
        graph.add_node("analyze_frequency", analyze_transaction_frequency)
        graph.add_node("check_limits", check_daily_limits)
        graph.add_node("calculate_risk", calculate_risk_level)
        
        graph.set_entry_point("validate_location")
        graph.add_edge("validate_location", "check_quantity")
        graph.add_edge("check_quantity", "analyze_frequency")
        graph.add_edge("analyze_frequency", "check_limits")
        graph.add_edge("check_limits", "calculate_risk")
        graph.add_edge("calculate_risk", END)
        
        return graph.compile()
    
    # ============== Spend Control Agent ==============
    
    def _build_spend_control_graph(self) -> StateGraph:
        """Build the spend control validation agent graph."""
        orchestrator = self
        
        async def load_control_rules(state: SpendControlState) -> SpendControlState:
            """Load applicable control rules for driver/vehicle."""
            driver_id = state.get("driver_id")
            vehicle_id = state.get("vehicle_id")
            
            # In production, load from database
            # For demo, use default controls with some customization
            control_rules = [
                {
                    "rule_id": "FUEL_ONLY",
                    "type": "merchant_category",
                    "allowed_categories": ["fuel_station", "truck_stop", "service_station"],
                    "blocked_categories": ["atm", "casino", "liquor_store", "entertainment"],
                    "priority": 1
                },
                {
                    "rule_id": "DAILY_LIMIT",
                    "type": "spending_limit",
                    "limit_type": "daily",
                    "amount": 500,
                    "currency": "USD",
                    "priority": 2
                },
                {
                    "rule_id": "TXN_LIMIT",
                    "type": "spending_limit",
                    "limit_type": "per_transaction",
                    "amount": 250,
                    "currency": "USD",
                    "priority": 3
                },
                {
                    "rule_id": "TIME_RESTRICTION",
                    "type": "time_window",
                    "allowed_hours": {"start": 5, "end": 23},
                    "allowed_days": [0, 1, 2, 3, 4, 5, 6],  # All days
                    "priority": 4
                },
                {
                    "rule_id": "GEO_FENCE",
                    "type": "geo_restriction",
                    "allowed_states": None,  # None = all states
                    "blocked_countries": ["MX", "CA"],  # Block international for this demo
                    "priority": 5
                }
            ]
            
            state["control_rules"] = control_rules
            return state
        
        async def validate_merchant(state: SpendControlState) -> SpendControlState:
            """Validate merchant category against rules."""
            transaction = state.get("transaction_request", {})
            rules = state.get("control_rules", [])
            validation_results = state.get("validation_results", {})
            
            merchant_category = transaction.get("merchant_category", "unknown")
            merchant_name = transaction.get("merchant_name", "")
            
            for rule in rules:
                if rule["type"] == "merchant_category":
                    allowed = rule.get("allowed_categories", [])
                    blocked = rule.get("blocked_categories", [])
                    
                    if blocked and merchant_category in blocked:
                        validation_results["merchant"] = {
                            "status": "blocked",
                            "reason": f"Merchant category '{merchant_category}' is blocked",
                            "rule_id": rule["rule_id"]
                        }
                        break
                    elif allowed and merchant_category not in allowed:
                        validation_results["merchant"] = {
                            "status": "blocked",
                            "reason": f"Merchant category '{merchant_category}' not in allowed list",
                            "rule_id": rule["rule_id"]
                        }
                        break
                    else:
                        validation_results["merchant"] = {
                            "status": "approved",
                            "reason": "Merchant category allowed"
                        }
                        
            if "merchant" not in validation_results:
                validation_results["merchant"] = {"status": "approved", "reason": "No merchant rules"}
                
            state["validation_results"] = validation_results
            return state
        
        async def validate_amount(state: SpendControlState) -> SpendControlState:
            """Validate transaction amount against limits."""
            transaction = state.get("transaction_request", {})
            rules = state.get("control_rules", [])
            validation_results = state.get("validation_results", {})
            
            amount = transaction.get("amount", 0)
            daily_spend = transaction.get("daily_spend_total", 0)
            
            for rule in rules:
                if rule["type"] == "spending_limit":
                    limit_type = rule.get("limit_type")
                    limit_amount = rule.get("amount", 999999)
                    
                    if limit_type == "per_transaction" and amount > limit_amount:
                        validation_results["amount"] = {
                            "status": "blocked",
                            "reason": f"Transaction ${amount:.2f} exceeds limit ${limit_amount:.2f}",
                            "rule_id": rule["rule_id"]
                        }
                        break
                    elif limit_type == "daily" and (daily_spend + amount) > limit_amount:
                        validation_results["amount"] = {
                            "status": "blocked",
                            "reason": f"Would exceed daily limit (${daily_spend + amount:.2f} > ${limit_amount:.2f})",
                            "rule_id": rule["rule_id"]
                        }
                        break
                        
            if "amount" not in validation_results:
                validation_results["amount"] = {"status": "approved", "reason": "Within limits"}
                
            state["validation_results"] = validation_results
            return state
        
        async def validate_time(state: SpendControlState) -> SpendControlState:
            """Validate transaction time against restrictions."""
            transaction = state.get("transaction_request", {})
            rules = state.get("control_rules", [])
            validation_results = state.get("validation_results", {})
            
            txn_time = datetime.fromisoformat(transaction.get("timestamp", datetime.now().isoformat()))
            current_hour = txn_time.hour
            current_day = txn_time.weekday()
            
            for rule in rules:
                if rule["type"] == "time_window":
                    allowed_hours = rule.get("allowed_hours", {})
                    allowed_days = rule.get("allowed_days", [0,1,2,3,4,5,6])
                    
                    start_hour = allowed_hours.get("start", 0)
                    end_hour = allowed_hours.get("end", 24)
                    
                    if current_day not in allowed_days:
                        validation_results["time"] = {
                            "status": "blocked",
                            "reason": f"Transactions not allowed on day {current_day}",
                            "rule_id": rule["rule_id"]
                        }
                        break
                    elif current_hour < start_hour or current_hour > end_hour:
                        validation_results["time"] = {
                            "status": "blocked",
                            "reason": f"Transactions not allowed at {current_hour}:00 (allowed {start_hour}:00-{end_hour}:00)",
                            "rule_id": rule["rule_id"]
                        }
                        break
                        
            if "time" not in validation_results:
                validation_results["time"] = {"status": "approved", "reason": "Within allowed time"}
                
            state["validation_results"] = validation_results
            return state
        
        async def validate_location(state: SpendControlState) -> SpendControlState:
            """Validate transaction location against geo-restrictions."""
            transaction = state.get("transaction_request", {})
            rules = state.get("control_rules", [])
            validation_results = state.get("validation_results", {})
            
            merchant_state = transaction.get("merchant_state", "")
            merchant_country = transaction.get("merchant_country", "US")
            
            for rule in rules:
                if rule["type"] == "geo_restriction":
                    allowed_states = rule.get("allowed_states")
                    blocked_countries = rule.get("blocked_countries", [])
                    
                    if blocked_countries and merchant_country in blocked_countries:
                        validation_results["location"] = {
                            "status": "blocked",
                            "reason": f"Transactions blocked in country: {merchant_country}",
                            "rule_id": rule["rule_id"]
                        }
                        break
                    elif allowed_states and merchant_state not in allowed_states:
                        validation_results["location"] = {
                            "status": "blocked",
                            "reason": f"Transactions blocked in state: {merchant_state}",
                            "rule_id": rule["rule_id"]
                        }
                        break
                        
            if "location" not in validation_results:
                validation_results["location"] = {"status": "approved", "reason": "Location allowed"}
                
            state["validation_results"] = validation_results
            return state
        
        async def determine_approval(state: SpendControlState) -> SpendControlState:
            """Determine final approval status."""
            validation_results = state.get("validation_results", {})
            
            # Check if any validation failed
            blocked_checks = [
                check for check, result in validation_results.items() 
                if result.get("status") == "blocked"
            ]
            
            if blocked_checks:
                state["approval_status"] = "declined"
                state["confidence"] = 0.95
                state["result"] = {
                    "action": "decline",
                    "approval_status": "declined",
                    "blocked_by": blocked_checks,
                    "validation_results": validation_results,
                    "message": f"Transaction declined: {', '.join(blocked_checks)} check(s) failed"
                }
            else:
                state["approval_status"] = "approved"
                state["confidence"] = 0.98
                state["result"] = {
                    "action": "approve",
                    "approval_status": "approved",
                    "validation_results": validation_results,
                    "message": "Transaction approved - all controls passed"
                }
                
            return state
        
        # Build graph
        graph = StateGraph(SpendControlState)
        graph.add_node("load_rules", load_control_rules)
        graph.add_node("validate_merchant", validate_merchant)
        graph.add_node("validate_amount", validate_amount)
        graph.add_node("validate_time", validate_time)
        graph.add_node("validate_location", validate_location)
        graph.add_node("determine_approval", determine_approval)
        
        graph.set_entry_point("load_rules")
        graph.add_edge("load_rules", "validate_merchant")
        graph.add_edge("validate_merchant", "validate_amount")
        graph.add_edge("validate_amount", "validate_time")
        graph.add_edge("validate_time", "validate_location")
        graph.add_edge("validate_location", "determine_approval")
        graph.add_edge("determine_approval", END)
        
        return graph.compile()
    
    # ============== AP Automation Agent ==============
    
    def _build_ap_automation_graph(self) -> StateGraph:
        """Build the AP automation agent graph."""
        orchestrator = self
        
        async def extract_invoice_data(state: APAutomationState) -> APAutomationState:
            """Extract and validate invoice data."""
            invoice_data = state.get("invoice_data", {})
            
            # Validate required fields
            required_fields = ["invoice_number", "vendor_id", "amount", "due_date"]
            missing_fields = [f for f in required_fields if not invoice_data.get(f)]
            
            if missing_fields:
                state["result"] = {
                    "status": "error",
                    "message": f"Missing required fields: {missing_fields}"
                }
                state["requires_review"] = True
            else:
                # Extract line items
                line_items = invoice_data.get("line_items", [])
                
                # Calculate totals
                line_total = sum(item.get("amount", 0) for item in line_items)
                invoice_total = invoice_data.get("amount", 0)
                
                if abs(line_total - invoice_total) > 0.01:
                    state["matching_results"]["total_mismatch"] = {
                        "line_total": line_total,
                        "invoice_total": invoice_total,
                        "difference": invoice_total - line_total
                    }
                    
            state["line_items"] = invoice_data.get("line_items", [])
            return state
        
        async def match_purchase_orders(state: APAutomationState) -> APAutomationState:
            """Match invoice to purchase orders."""
            invoice_data = state.get("invoice_data", {})
            matching_results = state.get("matching_results", {})
            
            po_number = invoice_data.get("po_number")
            vendor_id = state.get("vendor_id")
            
            # Simulate PO matching (in production, query database)
            if po_number:
                # Mock PO data
                mock_po = {
                    "po_number": po_number,
                    "vendor_id": vendor_id,
                    "amount": invoice_data.get("amount", 0) * 0.98,  # Simulate slight variance
                    "status": "approved",
                    "items": invoice_data.get("line_items", [])
                }
                
                po_amount = mock_po.get("amount", 0)
                invoice_amount = invoice_data.get("amount", 0)
                variance = abs(invoice_amount - po_amount) / po_amount * 100 if po_amount else 0
                
                matching_results["po_match"] = {
                    "po_number": po_number,
                    "po_amount": po_amount,
                    "invoice_amount": invoice_amount,
                    "variance_percent": variance,
                    "matched": variance < 5  # 5% tolerance
                }
            else:
                matching_results["po_match"] = {
                    "matched": False,
                    "reason": "No PO number provided"
                }
                
            state["matching_results"] = matching_results
            return state
        
        async def validate_vendor(state: APAutomationState) -> APAutomationState:
            """Validate vendor information."""
            vendor_id = state.get("vendor_id")
            matching_results = state.get("matching_results", {})
            
            # Simulate vendor validation
            mock_vendor = {
                "vendor_id": vendor_id,
                "name": "ABC Fuel Supply",
                "status": "active",
                "payment_terms": "Net 30",
                "bank_verified": True
            }
            
            matching_results["vendor_validation"] = {
                "vendor_id": vendor_id,
                "status": mock_vendor.get("status"),
                "bank_verified": mock_vendor.get("bank_verified"),
                "valid": mock_vendor.get("status") == "active" and mock_vendor.get("bank_verified")
            }
            
            state["matching_results"] = matching_results
            return state
        
        async def determine_approval_workflow(state: APAutomationState) -> APAutomationState:
            """Determine approval workflow based on amount and matching."""
            invoice_data = state.get("invoice_data", {})
            matching_results = state.get("matching_results", {})
            
            amount = invoice_data.get("amount", 0)
            po_matched = matching_results.get("po_match", {}).get("matched", False)
            vendor_valid = matching_results.get("vendor_validation", {}).get("valid", False)
            
            # Determine approval workflow
            if amount <= 1000 and po_matched and vendor_valid:
                workflow = {
                    "type": "auto_approve",
                    "approvers": [],
                    "status": "approved",
                    "reason": "Auto-approved: Amount under $1000, PO matched, vendor verified"
                }
            elif amount <= 5000 and po_matched:
                workflow = {
                    "type": "single_approval",
                    "approvers": ["fleet_manager"],
                    "status": "pending_approval",
                    "reason": "Requires fleet manager approval"
                }
            elif amount <= 25000:
                workflow = {
                    "type": "dual_approval",
                    "approvers": ["fleet_manager", "finance_manager"],
                    "status": "pending_approval",
                    "reason": "Requires fleet and finance manager approval"
                }
            else:
                workflow = {
                    "type": "executive_approval",
                    "approvers": ["fleet_manager", "finance_manager", "executive"],
                    "status": "pending_approval",
                    "reason": "Requires executive approval for high-value invoice"
                }
                
            # Flag issues
            if not po_matched:
                workflow["flags"] = workflow.get("flags", []) + ["PO_MISMATCH"]
                workflow["status"] = "pending_review"
            if not vendor_valid:
                workflow["flags"] = workflow.get("flags", []) + ["VENDOR_INVALID"]
                workflow["status"] = "pending_review"
                
            state["approval_workflow"] = workflow
            state["payment_status"] = workflow["status"]
            
            return state
        
        async def finalize_result(state: APAutomationState) -> APAutomationState:
            """Finalize the AP automation result."""
            workflow = state.get("approval_workflow", {})
            matching_results = state.get("matching_results", {})
            
            state["result"] = {
                "action": workflow.get("type"),
                "status": workflow.get("status"),
                "approval_workflow": workflow,
                "matching_results": matching_results,
                "message": workflow.get("reason"),
                "next_steps": orchestrator._get_ap_next_steps(workflow)
            }
            
            state["confidence"] = 0.90 if workflow.get("status") == "approved" else 0.75
            state["requires_review"] = workflow.get("status") in ["pending_approval", "pending_review"]
            
            return state
        
        # Build graph
        graph = StateGraph(APAutomationState)
        graph.add_node("extract_data", extract_invoice_data)
        graph.add_node("match_po", match_purchase_orders)
        graph.add_node("validate_vendor", validate_vendor)
        graph.add_node("determine_workflow", determine_approval_workflow)
        graph.add_node("finalize", finalize_result)
        
        graph.set_entry_point("extract_data")
        graph.add_edge("extract_data", "match_po")
        graph.add_edge("match_po", "validate_vendor")
        graph.add_edge("validate_vendor", "determine_workflow")
        graph.add_edge("determine_workflow", "finalize")
        graph.add_edge("finalize", END)
        
        return graph.compile()
    
    # ============== Fleet Analytics Agent ==============
    
    def _build_fleet_analytics_graph(self) -> StateGraph:
        """Build the fleet analytics agent graph."""
        orchestrator = self
        
        async def aggregate_metrics(state: FleetAnalyticsState) -> FleetAnalyticsState:
            """Aggregate fleet metrics for analysis."""
            fleet_id = state.get("fleet_id")
            time_range = state.get("time_range", {"days": 30})
            
            # Simulate metric aggregation
            metrics = {
                "total_spend": 45678.90,
                "fuel_spend": 38234.50,
                "non_fuel_spend": 7444.40,
                "transaction_count": 342,
                "unique_drivers": 28,
                "active_vehicles": 35,
                "average_transaction": 133.57,
                "fuel_gallons": 8234.5,
                "average_price_per_gallon": 4.64,
                "spend_by_category": {
                    "diesel": 35234.50,
                    "def": 1500.00,
                    "maintenance": 4500.00,
                    "tolls": 2444.40,
                    "other": 2000.00
                },
                "spend_by_day": [
                    {"day": "Mon", "amount": 7500},
                    {"day": "Tue", "amount": 6800},
                    {"day": "Wed", "amount": 7200},
                    {"day": "Thu", "amount": 6500},
                    {"day": "Fri", "amount": 8000},
                    {"day": "Sat", "amount": 5000},
                    {"day": "Sun", "amount": 4678.90},
                ]
            }
            
            state["metrics"] = metrics
            return state
        
        async def detect_anomalies(state: FleetAnalyticsState) -> FleetAnalyticsState:
            """Detect spending anomalies and patterns."""
            metrics = state.get("metrics", {})
            anomalies = []
            
            # Check for spend anomalies
            avg_txn = metrics.get("average_transaction", 0)
            if avg_txn > 200:
                anomalies.append({
                    "type": "HIGH_AVERAGE_TRANSACTION",
                    "severity": "medium",
                    "value": avg_txn,
                    "threshold": 200,
                    "message": f"Average transaction ${avg_txn:.2f} exceeds typical range"
                })
                
            # Check fuel price
            avg_price = metrics.get("average_price_per_gallon", 0)
            if avg_price > 5.00:
                anomalies.append({
                    "type": "HIGH_FUEL_PRICE",
                    "severity": "low",
                    "value": avg_price,
                    "threshold": 5.00,
                    "message": f"Average fuel price ${avg_price:.2f}/gal above market average"
                })
                
            # Check non-fuel spend ratio
            total = metrics.get("total_spend", 1)
            non_fuel = metrics.get("non_fuel_spend", 0)
            non_fuel_ratio = non_fuel / total * 100
            if non_fuel_ratio > 20:
                anomalies.append({
                    "type": "HIGH_NON_FUEL_RATIO",
                    "severity": "medium",
                    "value": non_fuel_ratio,
                    "threshold": 20,
                    "message": f"Non-fuel spend is {non_fuel_ratio:.1f}% of total (typical <20%)"
                })
                
            state["anomalies"] = anomalies
            return state
        
        async def generate_recommendations(state: FleetAnalyticsState) -> FleetAnalyticsState:
            """Generate actionable recommendations."""
            metrics = state.get("metrics", {})
            anomalies = state.get("anomalies", [])
            recommendations = []
            
            # Recommendation based on metrics
            avg_price = metrics.get("average_price_per_gallon", 0)
            if avg_price > 4.50:
                recommendations.append({
                    "type": "OPTIMIZE_FUELING_LOCATIONS",
                    "priority": "high",
                    "potential_savings": (avg_price - 4.30) * metrics.get("fuel_gallons", 0),
                    "message": "Route optimization to lower-cost fuel stations could save ~$0.20/gallon",
                    "action": "Review fueling patterns and identify cheaper alternatives on routes"
                })
                
            # Recommendation based on anomalies
            for anomaly in anomalies:
                if anomaly["type"] == "HIGH_NON_FUEL_RATIO":
                    recommendations.append({
                        "type": "TIGHTEN_SPEND_CONTROLS",
                        "priority": "medium",
                        "potential_savings": metrics.get("non_fuel_spend", 0) * 0.2,
                        "message": "Implement stricter non-fuel spend controls",
                        "action": "Review and restrict merchant category codes"
                    })
                    
            # General recommendations
            recommendations.append({
                "type": "DRIVER_SCORECARD",
                "priority": "medium",
                "message": "Implement driver fuel efficiency scorecards",
                "action": "Track MPG by driver and incentivize efficient driving"
            })
            
            state["recommendations"] = recommendations
            return state
        
        async def compile_report(state: FleetAnalyticsState) -> FleetAnalyticsState:
            """Compile final analytics report."""
            metrics = state.get("metrics", {})
            anomalies = state.get("anomalies", [])
            recommendations = state.get("recommendations", [])
            
            total_potential_savings = sum(r.get("potential_savings", 0) for r in recommendations)
            
            state["result"] = {
                "action": "analytics_complete",
                "summary": {
                    "total_spend": metrics.get("total_spend"),
                    "transaction_count": metrics.get("transaction_count"),
                    "anomaly_count": len(anomalies),
                    "recommendation_count": len(recommendations),
                    "potential_monthly_savings": total_potential_savings
                },
                "metrics": metrics,
                "anomalies": anomalies,
                "recommendations": recommendations,
                "report_generated_at": datetime.now().isoformat()
            }
            
            state["confidence"] = 0.85
            return state
        
        # Build graph
        graph = StateGraph(FleetAnalyticsState)
        graph.add_node("aggregate_metrics", aggregate_metrics)
        graph.add_node("detect_anomalies", detect_anomalies)
        graph.add_node("generate_recommendations", generate_recommendations)
        graph.add_node("compile_report", compile_report)
        
        graph.set_entry_point("aggregate_metrics")
        graph.add_edge("aggregate_metrics", "detect_anomalies")
        graph.add_edge("detect_anomalies", "generate_recommendations")
        graph.add_edge("generate_recommendations", "compile_report")
        graph.add_edge("compile_report", END)
        
        return graph.compile()
    
    # ============== Helper Methods ==============
    
    def _haversine_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate the great circle distance between two points in miles."""
        R = 3956  # Earth's radius in miles
        
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        
        return R * c
    
    def _get_fraud_recommendation(self, risk_level: str, indicators: List[str]) -> str:
        """Generate fraud recommendation based on risk level."""
        if risk_level == "critical":
            return "BLOCK TRANSACTION IMMEDIATELY. Multiple high-risk indicators detected. Notify security team."
        elif risk_level == "high":
            return "Flag for immediate manager review. Transaction should not proceed without approval."
        elif risk_level == "medium":
            return "Alert fleet manager. Transaction may proceed but requires follow-up investigation."
        else:
            return "Transaction appears legitimate. No action required."
    
    def _get_ap_next_steps(self, workflow: Dict) -> List[str]:
        """Get next steps for AP workflow."""
        steps = []
        status = workflow.get("status")
        
        if status == "approved":
            steps.append("Invoice queued for payment on next payment run")
            steps.append("Payment confirmation will be sent to vendor")
        elif status == "pending_approval":
            approvers = workflow.get("approvers", [])
            steps.append(f"Awaiting approval from: {', '.join(approvers)}")
            steps.append("Approvers have been notified via email")
        elif status == "pending_review":
            flags = workflow.get("flags", [])
            steps.append(f"Manual review required for: {', '.join(flags)}")
            steps.append("AP team has been notified")
            
        return steps
    
    # ============== Public API Methods ==============
    
    async def run_fuel_fraud_detection(self, transaction_data: Dict, action_id: str) -> Dict:
        """Run fuel fraud detection agent."""
        initial_state = {
            "messages": [],
            "action_id": action_id,
            "agent_type": "fuel_fraud",
            "input_data": transaction_data,
            "confidence": 0.0,
            "result": {},
            "requires_review": False,
            "error": None,
            "audit_trail": [],
            "transaction_id": transaction_data.get("transaction_id", ""),
            "driver_id": transaction_data.get("driver_id", ""),
            "vehicle_id": transaction_data.get("vehicle_id", ""),
            "card_id": transaction_data.get("card_id", ""),
            "transaction_data": transaction_data,
            "gps_data": transaction_data.get("gps_data", {}),
            "anomaly_scores": {},
            "fraud_indicators": [],
            "risk_level": "low"
        }
        
        try:
            result = await self.graphs["fuel_fraud"].ainvoke(initial_state)
            
            await self.audit.log_action(
                action_type="CORPAY_FRAUD_DETECTION",
                action_id=action_id,
                details={"risk_level": result.get("risk_level"), "result": result.get("result")}
            )
            
            return {
                "action_id": action_id,
                "confidence": result.get("confidence", 0),
                "risk_level": result.get("risk_level"),
                "fraud_indicators": result.get("fraud_indicators", []),
                "result": result.get("result", {}),
                "requires_review": result.get("requires_review", False)
            }
        except Exception as e:
            logger.error(f"Fuel fraud detection error: {e}")
            return {
                "action_id": action_id,
                "error": str(e),
                "risk_level": "unknown",
                "requires_review": True
            }
    
    async def run_spend_control_validation(self, transaction_data: Dict, action_id: str) -> Dict:
        """Run spend control validation agent."""
        initial_state = {
            "messages": [],
            "action_id": action_id,
            "agent_type": "spend_control",
            "input_data": transaction_data,
            "confidence": 0.0,
            "result": {},
            "requires_review": False,
            "error": None,
            "audit_trail": [],
            "control_id": f"CTL-{uuid.uuid4().hex[:8]}",
            "driver_id": transaction_data.get("driver_id", ""),
            "vehicle_id": transaction_data.get("vehicle_id", ""),
            "control_rules": [],
            "transaction_request": transaction_data,
            "validation_results": {},
            "approval_status": "pending"
        }
        
        try:
            result = await self.graphs["spend_control"].ainvoke(initial_state)
            
            await self.audit.log_action(
                action_type="CORPAY_SPEND_CONTROL",
                action_id=action_id,
                details={"approval_status": result.get("approval_status"), "result": result.get("result")}
            )
            
            return {
                "action_id": action_id,
                "confidence": result.get("confidence", 0),
                "approval_status": result.get("approval_status"),
                "validation_results": result.get("validation_results", {}),
                "result": result.get("result", {}),
                "requires_review": result.get("requires_review", False)
            }
        except Exception as e:
            logger.error(f"Spend control validation error: {e}")
            return {
                "action_id": action_id,
                "error": str(e),
                "approval_status": "error",
                "requires_review": True
            }
    
    async def run_ap_automation(self, invoice_data: Dict, action_id: str) -> Dict:
        """Run AP automation agent."""
        initial_state = {
            "messages": [],
            "action_id": action_id,
            "agent_type": "ap_automation",
            "input_data": invoice_data,
            "confidence": 0.0,
            "result": {},
            "requires_review": False,
            "error": None,
            "audit_trail": [],
            "invoice_id": invoice_data.get("invoice_id", f"INV-{uuid.uuid4().hex[:8]}"),
            "vendor_id": invoice_data.get("vendor_id", ""),
            "invoice_data": invoice_data,
            "line_items": [],
            "matching_results": {},
            "approval_workflow": {},
            "payment_status": "pending"
        }
        
        try:
            result = await self.graphs["ap_automation"].ainvoke(initial_state)
            
            await self.audit.log_action(
                action_type="CORPAY_AP_AUTOMATION",
                action_id=action_id,
                details={"payment_status": result.get("payment_status"), "result": result.get("result")}
            )
            
            return {
                "action_id": action_id,
                "confidence": result.get("confidence", 0),
                "payment_status": result.get("payment_status"),
                "approval_workflow": result.get("approval_workflow", {}),
                "result": result.get("result", {}),
                "requires_review": result.get("requires_review", False)
            }
        except Exception as e:
            logger.error(f"AP automation error: {e}")
            return {
                "action_id": action_id,
                "error": str(e),
                "payment_status": "error",
                "requires_review": True
            }
    
    async def run_fleet_analytics(self, analytics_request: Dict, action_id: str) -> Dict:
        """Run fleet analytics agent."""
        initial_state = {
            "messages": [],
            "action_id": action_id,
            "agent_type": "fleet_analytics",
            "input_data": analytics_request,
            "confidence": 0.0,
            "result": {},
            "requires_review": False,
            "error": None,
            "audit_trail": [],
            "fleet_id": analytics_request.get("fleet_id", ""),
            "analysis_type": analytics_request.get("analysis_type", "comprehensive"),
            "time_range": analytics_request.get("time_range", {"days": 30}),
            "metrics": {},
            "anomalies": [],
            "recommendations": []
        }
        
        try:
            result = await self.graphs["fleet_analytics"].ainvoke(initial_state)
            
            await self.audit.log_action(
                action_type="CORPAY_FLEET_ANALYTICS",
                action_id=action_id,
                details={"analysis_type": result.get("analysis_type"), "summary": result.get("result", {}).get("summary")}
            )
            
            return {
                "action_id": action_id,
                "confidence": result.get("confidence", 0),
                "metrics": result.get("metrics", {}),
                "anomalies": result.get("anomalies", []),
                "recommendations": result.get("recommendations", []),
                "result": result.get("result", {}),
                "requires_review": result.get("requires_review", False)
            }
        except Exception as e:
            logger.error(f"Fleet analytics error: {e}")
            return {
                "action_id": action_id,
                "error": str(e),
                "requires_review": True
            }