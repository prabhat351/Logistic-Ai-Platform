"""
Database Service for Logistics AI Platform
==========================================
MongoDB Atlas integration with FULL Corpay Fleet Intelligence support.

INTEGRATIONS:
1. Partner → Fuel Cards (auto-create on onboarding)
2. Shipment → GPS for fraud detection
3. Invoice → Fuel costs from Corpay
4. Email → Corpay inquiry detection
"""

import logging
import asyncio
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
import uuid

logger = logging.getLogger(__name__)

# Timeout for database operations
DB_TIMEOUT = 5


class DatabaseService:
    """Async MongoDB database service with Corpay integration."""
    
    def __init__(self, mongodb_uri: str):
        self.mongodb_uri = mongodb_uri
        self.client = None
        self.db = None
        self.database_name = "logistics_ai"
        self._connected = False
        self._mock_data = self._initialize_mock_data()
        
        # Reference to Corpay database (set after Corpay init)
        self.corpay_db = None
    
    def set_corpay_db(self, corpay_db):
        """Link Corpay database for integrations."""
        self.corpay_db = corpay_db
        logger.info("✅ Corpay database linked to main database")
    
    def _initialize_mock_data(self) -> Dict:
        """Initialize mock data for fallback."""
        return {
            "partners": [],
            "shipments": [],
            "invoices": [],
            "emails": [],
            "review_queue": [],
            "audit_logs": [],
            "performance_metrics": {
                "accuracy": 0.94,
                "precision": 0.92,
                "recall": 0.91
            }
        }
    
    async def connect(self):
        """Connect to MongoDB Atlas."""
        try:
            self.client = AsyncIOMotorClient(
                self.mongodb_uri,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000
            )
            await self.client.admin.command('ping')
            self.db = self.client[self.database_name]
            self._connected = True
            logger.info(f"✅ Connected to MongoDB: {self.database_name}")
            await self._initialize_collections()
        except Exception as e:
            logger.warning(f"MongoDB connection failed: {e}. Using in-memory fallback.")
            self._connected = False
    
    async def disconnect(self):
        """Close connection."""
        if self.client:
            self.client.close()
            self._connected = False
    
    def _is_connected(self) -> bool:
        return self._connected
    
    async def health_check(self) -> bool:
        if not self._connected:
            return False
        try:
            await asyncio.wait_for(
                self.client.admin.command('ping'),
                timeout=DB_TIMEOUT
            )
            return True
        except:
            return False
    
    async def _initialize_collections(self):
        """Initialize collections and indexes."""
        if not self._connected:
            return
        try:
            await self.db.partners.create_index("partner_id", unique=True)
            await self.db.shipments.create_index("shipment_id", unique=True)
            await self.db.shipments.create_index("vehicle_id")
            await self.db.invoices.create_index("invoice_id", unique=True)
            await self.db.emails.create_index("email_id", unique=True)
            logger.info("Database indexes created")
        except Exception as e:
            logger.warning(f"Index creation: {e}")
    
    # ========== PARTNER OPERATIONS (with Corpay) ==========
    
    async def create_partner(self, partner_data: Dict) -> Dict:
        """Create partner - AUTO CREATES FUEL CARDS if enabled."""
        partner_id = partner_data.get("partner_id") or f"PTR-{str(uuid.uuid4())[:8].upper()}"
        
        partner = {
            "partner_id": partner_id,
            "company_name": partner_data.get("company_name", ""),
            "business_type": partner_data.get("business_type", "carrier"),
            "contact_email": partner_data.get("contact_email", ""),
            "contact_phone": partner_data.get("contact_phone", ""),
            "documents": partner_data.get("documents", []),
            "compliance": partner_data.get("compliance", {}),
            "drivers": partner_data.get("drivers", []),
            "status": "pending_verification",
            "onboarding_progress": 30,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            # Corpay fields
            "corpay_enabled": partner_data.get("create_fuel_cards", False),
            "fuel_cards": []
        }
        
        if self._connected:
            try:
                await asyncio.wait_for(
                    self.db.partners.insert_one(partner),
                    timeout=DB_TIMEOUT
                )
            except Exception as e:
                logger.error(f"Create partner failed: {e}")
        else:
            self._mock_data["partners"].append(partner)
        
        # ===== CORPAY: Auto-create fuel cards =====
        if partner_data.get("create_fuel_cards") and self.corpay_db:
            fuel_cards = await self._create_partner_fuel_cards(partner_id, partner_data)
            partner["fuel_cards"] = [c["card_id"] for c in fuel_cards]
            
            if self._connected:
                try:
                    await self.db.partners.update_one(
                        {"partner_id": partner_id},
                        {"$set": {"fuel_cards": partner["fuel_cards"]}}
                    )
                except Exception as e:
                    logger.error(f"Update partner fuel cards failed: {e}")
        # ===== END CORPAY =====
        
        return partner
    
    async def _create_partner_fuel_cards(self, partner_id: str, partner_data: Dict) -> List[Dict]:
        """Create fuel cards for partner's drivers."""
        if not self.corpay_db:
            return []
        
        created_cards = []
        drivers = partner_data.get("drivers", [])
        daily_limit = partner_data.get("fuel_daily_limit", 500)
        monthly_limit = partner_data.get("fuel_monthly_limit", 10000)
        
        for i, driver in enumerate(drivers):
            try:
                card = await self.corpay_db.create_fuel_card({
                    "partner_id": partner_id,
                    "driver_name": driver.get("name", f"Driver {i+1}"),
                    "driver_id": driver.get("driver_id") or f"DRV-{partner_id[-4:]}-{i+1:03d}",
                    "vehicle_id": driver.get("vehicle_id"),
                    "vehicle_plate": driver.get("vehicle_plate"),
                    "vehicle_type": driver.get("vehicle_type", "Semi Truck"),
                    "daily_limit": daily_limit,
                    "monthly_limit": monthly_limit
                })
                created_cards.append(card)
                logger.info(f"Created fuel card {card['card_id']} for {driver.get('name')}")
            except Exception as e:
                logger.error(f"Failed to create fuel card: {e}")
        
        return created_cards
    
    async def get_partner(self, partner_id: str) -> Optional[Dict]:
        """Get partner by ID."""
        if self._connected:
            try:
                partner = await asyncio.wait_for(
                    self.db.partners.find_one({"partner_id": partner_id}),
                    timeout=DB_TIMEOUT
                )
                if partner:
                    partner["_id"] = str(partner["_id"])
                return partner
            except Exception as e:
                logger.error(f"Get partner failed: {e}")
        return next((p for p in self._mock_data["partners"] if p["partner_id"] == partner_id), None)
    
    async def update_partner(self, partner_id: str, update_data: Dict) -> bool:
        """Update partner."""
        update_data["updated_at"] = datetime.utcnow().isoformat()
        
        if self._connected:
            try:
                result = await asyncio.wait_for(
                    self.db.partners.update_one(
                        {"partner_id": partner_id},
                        {"$set": update_data}
                    ),
                    timeout=DB_TIMEOUT
                )
                return result.modified_count > 0
            except Exception as e:
                logger.error(f"Update partner failed: {e}")
        
        for p in self._mock_data["partners"]:
            if p["partner_id"] == partner_id:
                p.update(update_data)
                return True
        return False
    
    async def get_all_partners(self) -> List[Dict]:
        """Get all partners."""
        if self._connected:
            try:
                cursor = self.db.partners.find({})
                partners = await asyncio.wait_for(
                    cursor.to_list(length=100),
                    timeout=DB_TIMEOUT
                )
                for p in partners:
                    p["_id"] = str(p["_id"])
                return partners
            except Exception as e:
                logger.error(f"Get partners failed: {e}")
        return self._mock_data["partners"]
    
    async def get_onboarding_status(self, partner_id: str) -> Optional[Dict]:
        """Get onboarding status with fuel card info."""
        partner = await self.get_partner(partner_id)
        if partner:
            return {
                "partner_id": partner_id,
                "company_name": partner.get("company_name"),
                "status": partner.get("status"),
                "onboarding_progress": partner.get("onboarding_progress", 0),
                "compliance": partner.get("compliance", {}),
                "fuel_cards": partner.get("fuel_cards", []),
                "corpay_enabled": partner.get("corpay_enabled", False)
            }
        return None
    
    # ========== SHIPMENT OPERATIONS (GPS for Corpay) ==========
    
    async def create_shipment(self, shipment_data: Dict) -> Dict:
        """Create shipment."""
        shipment_id = shipment_data.get("shipment_id") or f"SHP-{str(uuid.uuid4())[:8].upper()}"
        
        shipment = {
            "shipment_id": shipment_id,
            "partner_id": shipment_data.get("partner_id"),
            "driver_id": shipment_data.get("driver_id"),
            "vehicle_id": shipment_data.get("vehicle_id"),
            "origin": shipment_data.get("origin", {}),
            "destination": shipment_data.get("destination", {}),
            "current_location": shipment_data.get("current_location"),
            "status": "created",
            "route_miles": shipment_data.get("route_miles", 0),
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            # Corpay fields
            "fuel_transactions": [],
            "actual_fuel_cost": 0
        }
        
        if self._connected:
            try:
                await asyncio.wait_for(
                    self.db.shipments.insert_one(shipment),
                    timeout=DB_TIMEOUT
                )
            except Exception as e:
                logger.error(f"Create shipment failed: {e}")
        else:
            self._mock_data["shipments"].append(shipment)
        
        return shipment
    
    async def update_shipment(self, shipment_id: str, update_data: Dict) -> bool:
        """Update shipment - GPS location used by Corpay."""
        update_data["updated_at"] = datetime.utcnow().isoformat()
        
        if self._connected:
            try:
                result = await asyncio.wait_for(
                    self.db.shipments.update_one(
                        {"shipment_id": shipment_id},
                        {"$set": update_data}
                    ),
                    timeout=DB_TIMEOUT
                )
                return result.modified_count > 0
            except Exception as e:
                logger.error(f"Update shipment failed: {e}")
        
        for s in self._mock_data["shipments"]:
            if s["shipment_id"] == shipment_id:
                s.update(update_data)
                return True
        return False
    
    async def get_shipment(self, shipment_id: str) -> Optional[Dict]:
        """Get shipment with fuel transaction data."""
        if self._connected:
            try:
                shipment = await asyncio.wait_for(
                    self.db.shipments.find_one({"shipment_id": shipment_id}),
                    timeout=DB_TIMEOUT
                )
                if shipment:
                    shipment["_id"] = str(shipment["_id"])
                    
                    # Get fuel transactions from Corpay
                    if self.corpay_db and shipment.get("driver_id"):
                        transactions = await self.corpay_db.get_transactions(limit=50)
                        shipment_txns = [
                            t for t in transactions
                            if t.get("driver_id") == shipment.get("driver_id")
                        ]
                        shipment["fuel_transactions"] = shipment_txns
                        shipment["actual_fuel_cost"] = sum(t.get("amount", 0) for t in shipment_txns)
                
                return shipment
            except Exception as e:
                logger.error(f"Get shipment failed: {e}")
        
        return next((s for s in self._mock_data["shipments"] if s["shipment_id"] == shipment_id), None)
    
    async def get_vehicle_location(self, vehicle_id: str) -> Optional[Dict]:
        """Get vehicle GPS from active shipment - USED BY CORPAY FRAUD DETECTION."""
        if self._connected:
            try:
                shipment = await asyncio.wait_for(
                    self.db.shipments.find_one({
                        "vehicle_id": vehicle_id,
                        "status": {"$in": ["in_transit", "created", "picked_up"]}
                    }),
                    timeout=DB_TIMEOUT
                )
                if shipment and shipment.get("current_location"):
                    return {
                        "vehicle_id": vehicle_id,
                        "lat": shipment["current_location"].get("lat"),
                        "lng": shipment["current_location"].get("lng"),
                        "timestamp": shipment.get("updated_at"),
                        "shipment_id": shipment.get("shipment_id")
                    }
            except Exception as e:
                logger.error(f"Get vehicle location failed: {e}")
        return None
    
    async def get_shipment_tracking(self, shipment_id: str) -> Optional[Dict]:
        """Get shipment tracking with fuel data."""
        shipment = await self.get_shipment(shipment_id)
        if shipment:
            return {
                "shipment_id": shipment_id,
                "status": shipment.get("status"),
                "current_location": shipment.get("current_location"),
                "origin": shipment.get("origin"),
                "destination": shipment.get("destination"),
                "driver_id": shipment.get("driver_id"),
                "vehicle_id": shipment.get("vehicle_id"),
                "fuel_transactions": shipment.get("fuel_transactions", []),
                "actual_fuel_cost": shipment.get("actual_fuel_cost", 0)
            }
        return None
    
    async def get_all_shipments(self) -> List[Dict]:
        """Get all shipments."""
        if self._connected:
            try:
                cursor = self.db.shipments.find({})
                shipments = await asyncio.wait_for(
                    cursor.to_list(length=100),
                    timeout=DB_TIMEOUT
                )
                for s in shipments:
                    s["_id"] = str(s["_id"])
                return shipments
            except Exception as e:
                logger.error(f"Get shipments failed: {e}")
        return self._mock_data["shipments"]
    
    async def get_active_shipments(self) -> List[Dict]:
        """Get active shipments."""
        if self._connected:
            try:
                cursor = self.db.shipments.find({
                    "status": {"$in": ["in_transit", "created", "picked_up"]}
                })
                shipments = await asyncio.wait_for(
                    cursor.to_list(length=100),
                    timeout=DB_TIMEOUT
                )
                for s in shipments:
                    s["_id"] = str(s["_id"])
                return shipments
            except Exception as e:
                logger.error(f"Get active shipments failed: {e}")
        return [s for s in self._mock_data["shipments"] if s["status"] in ["in_transit", "created"]]
    
    # ========== INVOICE OPERATIONS (with Corpay Fuel Costs) ==========
    
    async def create_invoice(self, invoice_data: Dict) -> Dict:
        """Create invoice - AUTO INCLUDES CORPAY FUEL COSTS."""
        invoice_id = invoice_data.get("invoice_id") or f"INV-{datetime.utcnow().strftime('%Y')}-{str(uuid.uuid4())[:4].upper()}"
        
        invoice = {
            "invoice_id": invoice_id,
            "partner_id": invoice_data.get("partner_id"),
            "shipment_id": invoice_data.get("shipment_id"),
            "carrier_id": invoice_data.get("carrier_id"),
            "line_items": invoice_data.get("line_items", []),
            "total_invoiced": invoice_data.get("total_invoiced", 0),
            "expected_total": invoice_data.get("expected_total", 0),
            "status": "pending",
            "created_at": datetime.utcnow().isoformat(),
            # Corpay fields
            "fuel_costs": {},
            "fuel_transactions_included": []
        }
        
        # ===== CORPAY: Get fuel costs for shipment =====
        if invoice_data.get("shipment_id") and self.corpay_db:
            fuel_data = await self._get_shipment_fuel_costs(invoice_data["shipment_id"])
            invoice["fuel_costs"] = fuel_data
            invoice["fuel_transactions_included"] = fuel_data.get("transaction_ids", [])
            
            # Add fuel as line item
            if fuel_data.get("total_cost", 0) > 0:
                invoice["line_items"].append({
                    "description": "Fuel Surcharge (Corpay)",
                    "quantity": fuel_data.get("total_gallons", 0),
                    "unit": "gallons",
                    "amount": fuel_data.get("total_cost", 0),
                    "source": "corpay"
                })
                invoice["total_invoiced"] += fuel_data.get("total_cost", 0)
        # ===== END CORPAY =====
        
        invoice["variance_amount"] = invoice["total_invoiced"] - invoice["expected_total"]
        
        if self._connected:
            try:
                await asyncio.wait_for(
                    self.db.invoices.insert_one(invoice),
                    timeout=DB_TIMEOUT
                )
            except Exception as e:
                logger.error(f"Create invoice failed: {e}")
        else:
            self._mock_data["invoices"].append(invoice)
        
        return invoice
    
    async def _get_shipment_fuel_costs(self, shipment_id: str) -> Dict:
        """Get fuel costs for shipment from Corpay."""
        if not self.corpay_db:
            return {}
        
        try:
            shipment = await self.get_shipment(shipment_id)
            if not shipment:
                return {}
            
            transactions = await self.corpay_db.get_transactions(limit=100)
            shipment_txns = [
                t for t in transactions
                if t.get("driver_id") == shipment.get("driver_id")
            ]
            
            total_cost = sum(t.get("amount", 0) for t in shipment_txns)
            total_gallons = sum(t.get("fuel_gallons", 0) or 0 for t in shipment_txns)
            
            return {
                "total_cost": total_cost,
                "total_gallons": total_gallons,
                "avg_price_per_gallon": total_cost / total_gallons if total_gallons > 0 else 0,
                "transaction_ids": [t.get("transaction_id") for t in shipment_txns]
            }
        except Exception as e:
            logger.error(f"Get fuel costs failed: {e}")
            return {}
    
    async def get_invoice(self, invoice_id: str) -> Optional[Dict]:
        """Get invoice."""
        if self._connected:
            try:
                invoice = await asyncio.wait_for(
                    self.db.invoices.find_one({"invoice_id": invoice_id}),
                    timeout=DB_TIMEOUT
                )
                if invoice:
                    invoice["_id"] = str(invoice["_id"])
                return invoice
            except Exception as e:
                logger.error(f"Get invoice failed: {e}")
        return next((i for i in self._mock_data["invoices"] if i["invoice_id"] == invoice_id), None)
    
    async def update_invoice(self, invoice_id: str, update_data: Dict) -> bool:
        """Update invoice."""
        update_data["updated_at"] = datetime.utcnow().isoformat()
        
        if self._connected:
            try:
                result = await asyncio.wait_for(
                    self.db.invoices.update_one(
                        {"invoice_id": invoice_id},
                        {"$set": update_data}
                    ),
                    timeout=DB_TIMEOUT
                )
                return result.modified_count > 0
            except Exception as e:
                logger.error(f"Update invoice failed: {e}")
        return False
    
    async def get_invoices(self, status: Optional[str] = None) -> List[Dict]:
        """Get invoices."""
        query = {}
        if status:
            query["status"] = status
        
        if self._connected:
            try:
                cursor = self.db.invoices.find(query)
                invoices = await asyncio.wait_for(
                    cursor.to_list(length=100),
                    timeout=DB_TIMEOUT
                )
                for i in invoices:
                    i["_id"] = str(i["_id"])
                return invoices
            except Exception as e:
                logger.error(f"Get invoices failed: {e}")
        return self._mock_data["invoices"]
    
    async def get_all_invoices(self) -> List[Dict]:
        """Get all invoices."""
        return await self.get_invoices()
    
    # ========== EMAIL OPERATIONS (with Corpay Detection) ==========
    
    async def create_email_record(self, email_data: Dict) -> Dict:
        """Create email - AUTO DETECTS CORPAY INQUIRIES."""
        email_id = email_data.get("email_id") or f"EML-{str(uuid.uuid4())[:8].upper()}"
        
        email = {
            "email_id": email_id,
            "subject": email_data.get("subject", ""),
            "body": email_data.get("body", ""),
            "sender": email_data.get("sender", ""),
            "received_at": email_data.get("received_at", datetime.utcnow().isoformat()),
            "classification": email_data.get("classification", {}),
            "routed_to": email_data.get("routed_to", "general_support"),
            "urgency": email_data.get("urgency", "medium"),
            "confidence": email_data.get("confidence", 0),
            "created_at": datetime.utcnow().isoformat(),
            # Corpay fields
            "is_corpay_inquiry": False,
            "corpay_context": {}
        }
        
        # ===== CORPAY: Detect fuel card inquiries =====
        corpay_keywords = [
            "fuel card", "card declined", "transaction blocked", "fraud alert",
            "fuel purchase", "card suspended", "spending limit", "corpay"
        ]
        
        text = f"{email['subject']} {email['body']}".lower()
        
        if any(kw in text for kw in corpay_keywords):
            email["is_corpay_inquiry"] = True
            email["routed_to"] = "corpay_support"
            
            if self.corpay_db:
                email["corpay_context"] = await self._get_corpay_context()
        # ===== END CORPAY =====
        
        if self._connected:
            try:
                await asyncio.wait_for(
                    self.db.emails.insert_one(email),
                    timeout=DB_TIMEOUT
                )
            except Exception as e:
                logger.error(f"Create email failed: {e}")
        else:
            self._mock_data["emails"].append(email)
        
        return email
    
    async def _get_corpay_context(self) -> Dict:
        """Get Corpay context for email."""
        if not self.corpay_db:
            return {}
        try:
            alerts = await self.corpay_db.get_fraud_alerts(status="open")
            cards = await self.corpay_db.get_fuel_cards()
            return {
                "open_alerts": len(alerts),
                "active_cards": len([c for c in cards if c.get("status") == "active"])
            }
        except:
            return {}
    
    async def get_emails(self, limit: int = 50) -> List[Dict]:
        """Get emails."""
        if self._connected:
            try:
                cursor = self.db.emails.find({}).sort("received_at", -1).limit(limit)
                emails = await asyncio.wait_for(
                    cursor.to_list(length=limit),
                    timeout=DB_TIMEOUT
                )
                for e in emails:
                    e["_id"] = str(e["_id"])
                return emails
            except Exception as e:
                logger.error(f"Get emails failed: {e}")
        return self._mock_data["emails"][:limit]
    
    # ========== REVIEW QUEUE ==========
    
    async def queue_for_review(self, action_id: str, agent_type: str, data: Dict, reason: str, priority: str = "medium") -> Dict:
        """Add to review queue."""
        item = {
            "action_id": action_id,
            "agent_type": agent_type,
            "data": data,
            "reason": reason,
            "priority": priority,
            "status": "pending",
            "created_at": datetime.utcnow().isoformat()
        }
        
        if self._connected:
            try:
                await self.db.review_queue.insert_one(item)
            except Exception as e:
                logger.error(f"Queue for review failed: {e}")
        else:
            self._mock_data["review_queue"].append(item)
        
        return item
    
    async def get_review_queue(self, agent_type: Optional[str] = None) -> List[Dict]:
        """Get review queue."""
        query = {}
        if agent_type:
            query["agent_type"] = agent_type
        
        if self._connected:
            try:
                cursor = self.db.review_queue.find(query).sort("created_at", -1)
                items = await cursor.to_list(length=100)
                for i in items:
                    i["_id"] = str(i["_id"])
                return items
            except Exception as e:
                logger.error(f"Get review queue failed: {e}")
        return self._mock_data["review_queue"]
    
    async def approve_action(self, action_id: str, approved_by: str) -> bool:
        """Approve action."""
        if self._connected:
            try:
                result = await self.db.review_queue.update_one(
                    {"action_id": action_id},
                    {"$set": {"status": "approved", "approved_by": approved_by}}
                )
                return result.modified_count > 0
            except:
                pass
        return True
    
    async def reject_action(self, action_id: str, reason: str, rejected_by: str) -> bool:
        """Reject action."""
        if self._connected:
            try:
                result = await self.db.review_queue.update_one(
                    {"action_id": action_id},
                    {"$set": {"status": "rejected", "rejected_by": rejected_by, "rejection_reason": reason}}
                )
                return result.modified_count > 0
            except:
                pass
        return True
    
    # ========== ANALYTICS ==========
    
    async def get_analytics(self) -> Dict:
        """Get platform analytics."""
        partners = await self.get_all_partners()
        shipments = await self.get_all_shipments()
        invoices = await self.get_all_invoices()
        
        analytics = {
            "partners": {
                "total": len(partners),
                "with_fuel_cards": len([p for p in partners if p.get("fuel_cards")])
            },
            "shipments": {
                "total": len(shipments),
                "active": len([s for s in shipments if s.get("status") in ["in_transit", "created"]])
            },
            "invoices": {
                "total": len(invoices)
            }
        }
        
        return analytics
    
    async def get_kpis(self) -> Dict:
        """Get KPIs including Corpay."""
        analytics = await self.get_analytics()
        
        if self.corpay_db:
            try:
                corpay_summary = await self.corpay_db.get_analytics_summary()
                analytics["corpay"] = corpay_summary
            except:
                pass
        
        return analytics
    
    async def get_model_performance(self) -> Dict:
        """Get model performance."""
        return self._mock_data["performance_metrics"]
    
    async def create_dispute(self, dispute_data: Dict) -> Dict:
        """Create billing dispute."""
        dispute = {
            "dispute_id": f"DSP-{str(uuid.uuid4())[:8].upper()}",
            **dispute_data,
            "created_at": datetime.utcnow().isoformat()
        }
        return dispute
    
    async def get_billing_disputes(self) -> List[Dict]:
        """Get billing disputes."""
        return []