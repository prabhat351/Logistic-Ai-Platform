"""
Corpay Database Service for Fleet Intelligence - FINAL FIXED VERSION
=====================================================================
MongoDB Atlas integration for Corpay fuel card management.

FIXES:
1. Added timeout handling to prevent hanging
2. Optimized queries with limits
3. Better error handling with fallback to mock data
4. Faster initialization
"""

import logging
import asyncio
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from pymongo.errors import DuplicateKeyError, ServerSelectionTimeoutError
import uuid

logger = logging.getLogger(__name__)

# Timeout for database operations (in seconds)
DB_TIMEOUT = 5


class CorpayDatabaseService:
    """Async MongoDB database service for Corpay Fleet Intelligence."""
    
    def __init__(self, db):
        """Initialize with existing database connection.
        
        Args:
            db: MongoDB database instance from DatabaseService.db
        """
        self.db = db
        self._mock_data = {}
        self._initialized = False
        self._use_mock = False
        
    async def initialize_collections(self):
        """Initialize Corpay collections and indexes with timeout."""
        if self._initialized:
            return
            
        if self.db is None:
            logger.warning("Database not connected, using mock data")
            self._initialize_mock_data()
            self._use_mock = True
            self._initialized = True
            return
            
        try:
            # Use timeout for collection operations
            await asyncio.wait_for(
                self._create_collections_and_indexes(),
                timeout=DB_TIMEOUT
            )
            self._initialized = True
            logger.info("Corpay collections initialized successfully")
            
        except asyncio.TimeoutError:
            logger.error(f"Database initialization timed out after {DB_TIMEOUT}s, using mock data")
            self._initialize_mock_data()
            self._use_mock = True
            self._initialized = True
        except Exception as e:
            logger.error(f"Failed to initialize Corpay collections: {e}, using mock data")
            self._initialize_mock_data()
            self._use_mock = True
            self._initialized = True
    
    async def _create_collections_and_indexes(self):
        """Create collections and indexes."""
        try:
            # Create indexes (will create collections if they don't exist)
            await self.db.corpay_fuel_cards.create_index("card_id", unique=True, background=True)
            await self.db.corpay_transactions.create_index("transaction_id", unique=True, background=True)
            await self.db.corpay_fraud_alerts.create_index("alert_id", unique=True, background=True)
            await self.db.corpay_invoices.create_index("invoice_id", unique=True, background=True)
            await self.db.corpay_spend_controls.create_index("control_id", unique=True, background=True)
            await self.db.corpay_analytics.create_index("analytics_id", unique=True, background=True)
            logger.info("Corpay indexes created")
        except Exception as e:
            logger.warning(f"Index creation warning: {e}")
    
    async def initialize_sample_data(self):
        """Initialize sample data in MongoDB if collections are empty."""
        if self._use_mock or self.db is None:
            logger.info("Using mock data - skipping MongoDB sample data")
            return
            
        try:
            # Quick check with timeout
            card_count = await asyncio.wait_for(
                self.db.corpay_fuel_cards.count_documents({}),
                timeout=DB_TIMEOUT
            )
            
            if card_count > 0:
                logger.info(f"Corpay data exists: {card_count} fuel cards")
                return
                
            # Insert sample data
            data = self._get_sample_data()
            
            if data["fuel_cards"]:
                await self.db.corpay_fuel_cards.insert_many(data["fuel_cards"])
                logger.info(f"Inserted {len(data['fuel_cards'])} fuel cards")
                
            if data["transactions"]:
                await self.db.corpay_transactions.insert_many(data["transactions"])
                logger.info(f"Inserted {len(data['transactions'])} transactions")
                
            if data["fraud_alerts"]:
                await self.db.corpay_fraud_alerts.insert_many(data["fraud_alerts"])
                logger.info(f"Inserted {len(data['fraud_alerts'])} alerts")
                
            if data["spend_controls"]:
                await self.db.corpay_spend_controls.insert_many(data["spend_controls"])
                logger.info(f"Inserted {len(data['spend_controls'])} spend controls")
                
            if data["invoices"]:
                await self.db.corpay_invoices.insert_many(data["invoices"])
                logger.info(f"Inserted {len(data['invoices'])} invoices")
                
            if data["analytics"]:
                await self.db.corpay_analytics.insert_many(data["analytics"])
                logger.info("Inserted analytics data")
                
        except asyncio.TimeoutError:
            logger.error("Sample data insertion timed out")
            self._initialize_mock_data()
            self._use_mock = True
        except Exception as e:
            logger.error(f"Failed to insert sample data: {e}")
            self._initialize_mock_data()
            self._use_mock = True
    
    def _initialize_mock_data(self):
        """Initialize mock data for fallback."""
        self._mock_data = self._get_sample_data()
        logger.info("Mock data initialized for Corpay")
    
    def _get_sample_data(self) -> Dict:
        """Get sample data for initialization."""
        now = datetime.utcnow()
        
        fuel_cards = [
            {
                "card_id": "FC-001",
                "card_number": "**** **** **** 4532",
                "driver_id": "DRV-001",
                "driver_name": "John Smith",
                "vehicle_id": "VH-001",
                "vehicle_plate": "ABC-1234",
                "vehicle_type": "Peterbilt 579",
                "tank_capacity": 150,
                "status": "active",
                "daily_limit": 500.00,
                "monthly_limit": 10000.00,
                "daily_spent": 125.50,
                "monthly_spent": 2450.00,
                "fuel_only": True,
                "allowed_merchants": ["fuel_station", "truck_stop"],
                "created_at": (now - timedelta(days=90)).isoformat(),
                "last_used": (now - timedelta(hours=4)).isoformat()
            },
            {
                "card_id": "FC-002",
                "card_number": "**** **** **** 7821",
                "driver_id": "DRV-002",
                "driver_name": "Maria Garcia",
                "vehicle_id": "VH-002",
                "vehicle_plate": "XYZ-5678",
                "vehicle_type": "Freightliner Cascadia",
                "tank_capacity": 200,
                "status": "active",
                "daily_limit": 600.00,
                "monthly_limit": 12000.00,
                "daily_spent": 0,
                "monthly_spent": 3200.00,
                "fuel_only": True,
                "allowed_merchants": ["fuel_station", "truck_stop"],
                "created_at": (now - timedelta(days=60)).isoformat(),
                "last_used": (now - timedelta(days=1)).isoformat()
            },
            {
                "card_id": "FC-003",
                "card_number": "**** **** **** 3156",
                "driver_id": "DRV-003",
                "driver_name": "Robert Johnson",
                "vehicle_id": "VH-003",
                "vehicle_plate": "DEF-9012",
                "vehicle_type": "Kenworth T680",
                "tank_capacity": 180,
                "status": "active",
                "daily_limit": 550.00,
                "monthly_limit": 11000.00,
                "daily_spent": 275.00,
                "monthly_spent": 4100.00,
                "fuel_only": True,
                "allowed_merchants": ["fuel_station", "truck_stop"],
                "created_at": (now - timedelta(days=45)).isoformat(),
                "last_used": (now - timedelta(hours=8)).isoformat()
            },
            {
                "card_id": "FC-004",
                "card_number": "**** **** **** 9487",
                "driver_id": "DRV-004",
                "driver_name": "Sarah Williams",
                "vehicle_id": "VH-004",
                "vehicle_plate": "GHI-3456",
                "vehicle_type": "Volvo VNL",
                "tank_capacity": 160,
                "status": "active",
                "daily_limit": 500.00,
                "monthly_limit": 10000.00,
                "daily_spent": 450.00,
                "monthly_spent": 5200.00,
                "fuel_only": True,
                "allowed_merchants": ["fuel_station", "truck_stop"],
                "created_at": (now - timedelta(days=30)).isoformat(),
                "last_used": (now - timedelta(hours=2)).isoformat()
            },
            {
                "card_id": "FC-005",
                "card_number": "**** **** **** 2634",
                "driver_id": "DRV-005",
                "driver_name": "Michael Brown",
                "vehicle_id": "VH-005",
                "vehicle_plate": "JKL-7890",
                "vehicle_type": "International LT",
                "tank_capacity": 170,
                "status": "suspended",
                "daily_limit": 500.00,
                "monthly_limit": 10000.00,
                "daily_spent": 0,
                "monthly_spent": 1800.00,
                "fuel_only": True,
                "allowed_merchants": ["fuel_station", "truck_stop"],
                "suspension_reason": "Fraud investigation",
                "suspended_at": (now - timedelta(days=2)).isoformat(),
                "created_at": (now - timedelta(days=75)).isoformat(),
                "last_used": (now - timedelta(days=3)).isoformat()
            }
        ]
        
        transactions = [
            {
                "transaction_id": "TXN-001",
                "card_id": "FC-001",
                "driver_id": "DRV-001",
                "driver_name": "John Smith",
                "merchant_name": "Pilot Flying J #425",
                "merchant_category": "truck_stop",
                "merchant_city": "Dallas",
                "merchant_state": "TX",
                "merchant_lat": 32.7767,
                "merchant_lng": -96.7970,
                "amount": 125.50,
                "fuel_gallons": 35.5,
                "fuel_type": "diesel",
                "price_per_gallon": 3.54,
                "status": "approved",
                "risk_level": "low",
                "fraud_score": 0.05,
                "fraud_indicators": [],
                "timestamp": (now - timedelta(hours=4)).isoformat()
            },
            {
                "transaction_id": "TXN-002",
                "card_id": "FC-003",
                "driver_id": "DRV-003",
                "driver_name": "Robert Johnson",
                "merchant_name": "Love's Travel Stop #312",
                "merchant_category": "truck_stop",
                "merchant_city": "Oklahoma City",
                "merchant_state": "OK",
                "merchant_lat": 35.4676,
                "merchant_lng": -97.5164,
                "amount": 275.00,
                "fuel_gallons": 78.0,
                "fuel_type": "diesel",
                "price_per_gallon": 3.53,
                "status": "approved",
                "risk_level": "low",
                "fraud_score": 0.08,
                "fraud_indicators": [],
                "timestamp": (now - timedelta(hours=8)).isoformat()
            },
            {
                "transaction_id": "TXN-003",
                "card_id": "FC-004",
                "driver_id": "DRV-004",
                "driver_name": "Sarah Williams",
                "merchant_name": "TA Petro #156",
                "merchant_category": "truck_stop",
                "merchant_city": "Memphis",
                "merchant_state": "TN",
                "merchant_lat": 35.1495,
                "merchant_lng": -90.0490,
                "amount": 450.00,
                "fuel_gallons": 128.0,
                "fuel_type": "diesel",
                "price_per_gallon": 3.52,
                "status": "flagged",
                "risk_level": "medium",
                "fraud_score": 0.45,
                "fraud_indicators": ["QUANTITY_ANOMALY: Fuel exceeds typical capacity"],
                "timestamp": (now - timedelta(hours=2)).isoformat()
            },
            {
                "transaction_id": "TXN-004",
                "card_id": "FC-005",
                "driver_id": "DRV-005",
                "driver_name": "Michael Brown",
                "merchant_name": "Unknown Gas Station",
                "merchant_category": "gas_station",
                "merchant_city": "Phoenix",
                "merchant_state": "AZ",
                "merchant_lat": 33.4484,
                "merchant_lng": -112.0740,
                "amount": 320.00,
                "fuel_gallons": 90.0,
                "fuel_type": "diesel",
                "price_per_gallon": 3.56,
                "status": "blocked",
                "risk_level": "critical",
                "fraud_score": 0.92,
                "fraud_indicators": [
                    "GPS_MISMATCH: Transaction 450 miles from vehicle",
                    "VELOCITY_ANOMALY: Impossible travel speed detected",
                    "MERCHANT_ANOMALY: Unknown merchant"
                ],
                "timestamp": (now - timedelta(days=3)).isoformat()
            },
            {
                "transaction_id": "TXN-005",
                "card_id": "FC-002",
                "driver_id": "DRV-002",
                "driver_name": "Maria Garcia",
                "merchant_name": "Pilot Flying J #892",
                "merchant_category": "truck_stop",
                "merchant_city": "Atlanta",
                "merchant_state": "GA",
                "merchant_lat": 33.7490,
                "merchant_lng": -84.3880,
                "amount": 198.75,
                "fuel_gallons": 56.0,
                "fuel_type": "diesel",
                "price_per_gallon": 3.55,
                "status": "approved",
                "risk_level": "low",
                "fraud_score": 0.03,
                "fraud_indicators": [],
                "timestamp": (now - timedelta(days=1)).isoformat()
            },
            {
                "transaction_id": "TXN-006",
                "card_id": "FC-001",
                "driver_id": "DRV-001",
                "driver_name": "John Smith",
                "merchant_name": "QuickTrip #234",
                "merchant_category": "fuel_station",
                "merchant_city": "Houston",
                "merchant_state": "TX",
                "merchant_lat": 29.7604,
                "merchant_lng": -95.3698,
                "amount": 89.25,
                "fuel_gallons": 25.0,
                "fuel_type": "diesel",
                "price_per_gallon": 3.57,
                "status": "approved",
                "risk_level": "low",
                "fraud_score": 0.02,
                "fraud_indicators": [],
                "timestamp": (now - timedelta(hours=12)).isoformat()
            }
        ]
        
        fraud_alerts = [
            {
                "alert_id": "ALT-001",
                "transaction_id": "TXN-004",
                "card_id": "FC-005",
                "driver_id": "DRV-005",
                "driver_name": "Michael Brown",
                "severity": "critical",
                "status": "open",
                "title": "Critical Fraud Alert - GPS Mismatch",
                "description": "Transaction attempted 450 miles from vehicle GPS location with impossible travel speed",
                "risk_score": 0.92,
                "amount": 320.00,
                "fraud_indicators": [
                    "GPS_MISMATCH: Transaction 450 miles from vehicle",
                    "VELOCITY_ANOMALY: Impossible travel speed detected",
                    "MERCHANT_ANOMALY: Unknown merchant"
                ],
                "recommended_action": "Card has been suspended. Recommend immediate driver contact.",
                "created_at": (now - timedelta(days=3)).isoformat()
            },
            {
                "alert_id": "ALT-002",
                "transaction_id": "TXN-003",
                "card_id": "FC-004",
                "driver_id": "DRV-004",
                "driver_name": "Sarah Williams",
                "severity": "medium",
                "status": "open",
                "title": "Quantity Anomaly Detected",
                "description": "Fuel quantity exceeds typical tank capacity - potential split tank fueling or data entry error",
                "risk_score": 0.45,
                "amount": 450.00,
                "fraud_indicators": [
                    "QUANTITY_ANOMALY: Fuel exceeds typical capacity"
                ],
                "recommended_action": "Review transaction with driver. May be legitimate auxiliary tank fill.",
                "created_at": (now - timedelta(hours=2)).isoformat()
            },
            {
                "alert_id": "ALT-003",
                "transaction_id": "TXN-HIST-001",
                "card_id": "FC-003",
                "driver_id": "DRV-003",
                "driver_name": "Robert Johnson",
                "severity": "low",
                "status": "resolved",
                "title": "After-Hours Transaction",
                "description": "Transaction occurred outside normal operating hours",
                "risk_score": 0.25,
                "amount": 156.00,
                "fraud_indicators": [
                    "TIME_ANOMALY: Transaction at 2:30 AM"
                ],
                "recommended_action": "Verify with driver - may be legitimate overnight route",
                "resolved_at": (now - timedelta(days=5)).isoformat(),
                "resolution": "false_positive",
                "resolved_by": "Fleet Manager",
                "resolution_notes": "Driver confirmed overnight haul - legitimate transaction",
                "created_at": (now - timedelta(days=7)).isoformat()
            }
        ]
        
        spend_controls = [
            {
                "control_id": "CTL-001",
                "name": "Standard Fleet Daily Limit",
                "description": "Default daily spending limit for all fleet cards",
                "control_type": "daily_limit",
                "value": 500.00,
                "applies_to": "all_cards",
                "active": True,
                "created_at": (now - timedelta(days=180)).isoformat()
            },
            {
                "control_id": "CTL-002",
                "name": "Fuel Only Restriction",
                "description": "Restrict purchases to fuel-related merchants only",
                "control_type": "merchant_category",
                "value": ["fuel_station", "truck_stop"],
                "applies_to": "all_cards",
                "active": True,
                "created_at": (now - timedelta(days=180)).isoformat()
            }
        ]
        
        invoices = [
            {
                "invoice_id": "CPINV-001",
                "invoice_number": "INV-2024-0125",
                "period_start": (now - timedelta(days=30)).isoformat(),
                "period_end": (now - timedelta(days=1)).isoformat(),
                "total_transactions": 45,
                "total_gallons": 1250.5,
                "total_amount": 4420.50,
                "status": "pending_approval",
                "due_date": (now + timedelta(days=14)).isoformat(),
                "created_at": (now - timedelta(days=1)).isoformat()
            },
            {
                "invoice_id": "CPINV-002",
                "invoice_number": "INV-2024-0098",
                "period_start": (now - timedelta(days=60)).isoformat(),
                "period_end": (now - timedelta(days=31)).isoformat(),
                "total_transactions": 52,
                "total_gallons": 1420.0,
                "total_amount": 5115.20,
                "status": "approved",
                "approved_at": (now - timedelta(days=25)).isoformat(),
                "approved_by": "Finance Team",
                "due_date": (now - timedelta(days=16)).isoformat(),
                "paid_at": (now - timedelta(days=18)).isoformat(),
                "created_at": (now - timedelta(days=30)).isoformat()
            }
        ]
        
        analytics = [
            {
                "analytics_id": "ANALYTICS-CURRENT",
                "period": "current_month",
                "summary": {
                    "total_spend": 16850.45,
                    "total_transactions": 142,
                    "total_fuel_gallons": 4750.5,
                    "active_cards": 4,
                    "suspended_cards": 1,
                    "fraud_blocked": 3,
                    "fraud_amount_blocked": 1245.00,
                    "average_price_per_gallon": 3.55
                },
                "roi_metrics": {
                    "fraud_reduction": {
                        "baseline": 50000,
                        "current": 5000,
                        "savings": 45000,
                        "reduction_percent": 90
                    },
                    "manual_approvals_reduction": {
                        "baseline": 100,
                        "target": 15,
                        "achieved": 12,
                        "savings": 32000
                    },
                    "fuel_efficiency": {
                        "baseline": 6.2,
                        "target": 6.8,
                        "achieved": 6.7,
                        "savings": 28000
                    },
                    "customer_retention": {
                        "baseline": 85,
                        "target": 95,
                        "achieved": 94,
                        "savings": 156000
                    }
                },
                "route_optimizations": [
                    {
                        "route_id": "RT-001",
                        "name": "Dallas → Houston Corridor",
                        "original_miles": 245,
                        "optimized_miles": 238,
                        "miles_saved": 7,
                        "fuel_saved_gallons": 1.2,
                        "cost_saved": 4.26,
                        "applied": False,
                        "status": "pending"
                    },
                    {
                        "route_id": "RT-002",
                        "name": "Atlanta → Memphis Route",
                        "original_miles": 385,
                        "optimized_miles": 371,
                        "miles_saved": 14,
                        "fuel_saved_gallons": 2.3,
                        "cost_saved": 8.17,
                        "applied": False,
                        "status": "pending"
                    },
                    {
                        "route_id": "RT-003",
                        "name": "Phoenix → Los Angeles",
                        "original_miles": 372,
                        "optimized_miles": 365,
                        "miles_saved": 7,
                        "fuel_saved_gallons": 1.1,
                        "cost_saved": 3.91,
                        "applied": True,
                        "status": "applied",
                        "applied_at": (now - timedelta(days=3)).isoformat()
                    }
                ],
                "driver_performance": [
                    {
                        "driver_id": "DRV-001",
                        "driver_name": "John Smith",
                        "mpg": 7.2,
                        "efficiency_score": 94,
                        "total_miles": 4250,
                        "total_gallons": 590,
                        "compliance_rate": 100
                    },
                    {
                        "driver_id": "DRV-002",
                        "driver_name": "Maria Garcia",
                        "mpg": 6.9,
                        "efficiency_score": 91,
                        "total_miles": 3800,
                        "total_gallons": 551,
                        "compliance_rate": 100
                    },
                    {
                        "driver_id": "DRV-003",
                        "driver_name": "Robert Johnson",
                        "mpg": 6.5,
                        "efficiency_score": 85,
                        "total_miles": 5100,
                        "total_gallons": 785,
                        "compliance_rate": 98
                    },
                    {
                        "driver_id": "DRV-004",
                        "driver_name": "Sarah Williams",
                        "mpg": 7.0,
                        "efficiency_score": 92,
                        "total_miles": 4600,
                        "total_gallons": 657,
                        "compliance_rate": 95
                    },
                    {
                        "driver_id": "DRV-005",
                        "driver_name": "Michael Brown",
                        "mpg": 6.3,
                        "efficiency_score": 78,
                        "total_miles": 2200,
                        "total_gallons": 349,
                        "compliance_rate": 85
                    }
                ],
                "updated_at": now.isoformat()
            }
        ]
        
        return {
            "fuel_cards": fuel_cards,
            "transactions": transactions,
            "fraud_alerts": fraud_alerts,
            "spend_controls": spend_controls,
            "invoices": invoices,
            "analytics": analytics
        }
    
    # ========== FUEL CARD OPERATIONS ==========
    
    async def get_fuel_cards(self, status: Optional[str] = None) -> List[Dict]:
        """Get all fuel cards with optional status filter."""
        query = {}
        if status:
            query["status"] = status
        
        if self._use_mock or self.db is None:
            cards = self._mock_data.get("fuel_cards", [])
            if status:
                cards = [c for c in cards if c.get("status") == status]
            return cards
        
        try:
            cursor = self.db.corpay_fuel_cards.find(query).limit(100)
            cards = await asyncio.wait_for(cursor.to_list(length=100), timeout=DB_TIMEOUT)
            for card in cards:
                card["_id"] = str(card["_id"])
            return cards
        except Exception as e:
            logger.error(f"Failed to get fuel cards: {e}")
            return self._mock_data.get("fuel_cards", [])
    
    async def get_fuel_card(self, card_id: str) -> Optional[Dict]:
        """Get a specific fuel card by ID."""
        if self._use_mock or self.db is None:
            return next((c for c in self._mock_data.get("fuel_cards", []) if c["card_id"] == card_id), None)
        
        try:
            card = await asyncio.wait_for(
                self.db.corpay_fuel_cards.find_one({"card_id": card_id}),
                timeout=DB_TIMEOUT
            )
            if card:
                card["_id"] = str(card["_id"])
            return card
        except Exception as e:
            logger.error(f"Failed to get fuel card {card_id}: {e}")
            return next((c for c in self._mock_data.get("fuel_cards", []) if c["card_id"] == card_id), None)
    
    async def create_fuel_card(self, card_data: Dict) -> Dict:
        """Create a new fuel card."""
        now = datetime.utcnow()
        card_id = card_data.get("card_id") or f"FC-{str(uuid.uuid4())[:6].upper()}"
        
        # Generate card number (masked)
        last_four = str(uuid.uuid4().int)[:4]
        
        card = {
            "card_id": card_id,
            "card_number": f"**** **** **** {last_four}",
            "driver_id": card_data.get("driver_id") or f"DRV-{str(uuid.uuid4())[:6].upper()}",
            "driver_name": card_data.get("driver_name", "Unknown Driver"),
            "vehicle_id": card_data.get("vehicle_id") or f"VH-{str(uuid.uuid4())[:6].upper()}",
            "vehicle_plate": card_data.get("vehicle_plate", ""),
            "vehicle_type": card_data.get("vehicle_type", "Semi Truck"),
            "tank_capacity": card_data.get("tank_capacity", 150),
            "status": "active",
            "daily_limit": card_data.get("daily_limit", 500.00),
            "monthly_limit": card_data.get("monthly_limit", 10000.00),
            "daily_spent": 0,
            "monthly_spent": 0,
            "fuel_only": card_data.get("fuel_only", True),
            "allowed_merchants": card_data.get("allowed_merchants", ["fuel_station", "truck_stop"]),
            "partner_id": card_data.get("partner_id"),
            "created_at": now.isoformat(),
            "last_used": None
        }
        
        if self._use_mock or self.db is None:
            self._mock_data.setdefault("fuel_cards", []).append(card)
            return card
        
        try:
            await asyncio.wait_for(
                self.db.corpay_fuel_cards.insert_one(card),
                timeout=DB_TIMEOUT
            )
            logger.info(f"Created fuel card: {card_id}")
            return card
        except DuplicateKeyError:
            logger.warning(f"Card {card_id} already exists")
            return card
        except Exception as e:
            logger.error(f"Failed to create fuel card: {e}")
            self._mock_data.setdefault("fuel_cards", []).append(card)
            return card
    
    async def suspend_card(self, card_id: str, reason: str = "Manual suspension") -> bool:
        """Suspend a fuel card."""
        update_data = {
            "status": "suspended",
            "suspension_reason": reason,
            "suspended_at": datetime.utcnow().isoformat()
        }
        
        if self._use_mock or self.db is None:
            for card in self._mock_data.get("fuel_cards", []):
                if card["card_id"] == card_id:
                    card.update(update_data)
                    return True
            return False
        
        try:
            result = await asyncio.wait_for(
                self.db.corpay_fuel_cards.update_one(
                    {"card_id": card_id},
                    {"$set": update_data}
                ),
                timeout=DB_TIMEOUT
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Failed to suspend card {card_id}: {e}")
            return False
    
    async def activate_card(self, card_id: str) -> bool:
        """Activate a suspended fuel card."""
        update_data = {
            "status": "active",
            "suspension_reason": None,
            "suspended_at": None
        }
        
        if self._use_mock or self.db is None:
            for card in self._mock_data.get("fuel_cards", []):
                if card["card_id"] == card_id:
                    card.update(update_data)
                    return True
            return False
        
        try:
            result = await asyncio.wait_for(
                self.db.corpay_fuel_cards.update_one(
                    {"card_id": card_id},
                    {"$set": update_data}
                ),
                timeout=DB_TIMEOUT
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Failed to activate card {card_id}: {e}")
            return False
    
    # ========== TRANSACTION OPERATIONS ==========
    
    async def get_transactions(self, limit: int = 50, status: Optional[str] = None) -> List[Dict]:
        """Get transactions with optional filters."""
        query = {}
        if status:
            query["status"] = status
        
        if self._use_mock or self.db is None:
            transactions = self._mock_data.get("transactions", [])
            if status:
                transactions = [t for t in transactions if t.get("status") == status]
            return transactions[:limit]
        
        try:
            cursor = self.db.corpay_transactions.find(query).sort("timestamp", -1).limit(limit)
            transactions = await asyncio.wait_for(cursor.to_list(length=limit), timeout=DB_TIMEOUT)
            for txn in transactions:
                txn["_id"] = str(txn["_id"])
            return transactions
        except Exception as e:
            logger.error(f"Failed to get transactions: {e}")
            return self._mock_data.get("transactions", [])[:limit]
    
    async def create_transaction(self, txn_data: Dict) -> Dict:
        """Create a new transaction record."""
        now = datetime.utcnow()
        txn_id = txn_data.get("transaction_id") or f"TXN-{str(uuid.uuid4())[:8].upper()}"
        
        transaction = {
            "transaction_id": txn_id,
            "card_id": txn_data.get("card_id"),
            "driver_id": txn_data.get("driver_id"),
            "driver_name": txn_data.get("driver_name"),
            "merchant_name": txn_data.get("merchant_name", "Unknown"),
            "merchant_category": txn_data.get("merchant_category", "fuel_station"),
            "merchant_city": txn_data.get("merchant_city", ""),
            "merchant_state": txn_data.get("merchant_state", ""),
            "merchant_lat": txn_data.get("merchant_lat"),
            "merchant_lng": txn_data.get("merchant_lng"),
            "amount": txn_data.get("amount", 0),
            "fuel_gallons": txn_data.get("fuel_gallons"),
            "fuel_type": txn_data.get("fuel_type", "diesel"),
            "price_per_gallon": txn_data.get("amount", 0) / txn_data.get("fuel_gallons", 1) if txn_data.get("fuel_gallons") else None,
            "status": txn_data.get("status", "approved"),
            "risk_level": txn_data.get("risk_level", "low"),
            "fraud_score": txn_data.get("fraud_score", 0),
            "fraud_indicators": txn_data.get("fraud_indicators", []),
            "shipment_id": txn_data.get("shipment_id"),
            "timestamp": now.isoformat()
        }
        
        if self._use_mock or self.db is None:
            self._mock_data.setdefault("transactions", []).insert(0, transaction)
            return transaction
        
        try:
            await asyncio.wait_for(
                self.db.corpay_transactions.insert_one(transaction),
                timeout=DB_TIMEOUT
            )
            logger.info(f"Created transaction: {txn_id}")
            return transaction
        except Exception as e:
            logger.error(f"Failed to create transaction: {e}")
            self._mock_data.setdefault("transactions", []).insert(0, transaction)
            return transaction
    
    # ========== FRAUD ALERT OPERATIONS ==========
    
    async def get_fraud_alerts(self, status: Optional[str] = None) -> List[Dict]:
        """Get fraud alerts with optional status filter."""
        query = {}
        if status:
            query["status"] = status
        
        if self._use_mock or self.db is None:
            alerts = self._mock_data.get("fraud_alerts", [])
            if status:
                alerts = [a for a in alerts if a.get("status") == status]
            return alerts
        
        try:
            cursor = self.db.corpay_fraud_alerts.find(query).sort("created_at", -1).limit(50)
            alerts = await asyncio.wait_for(cursor.to_list(length=50), timeout=DB_TIMEOUT)
            for alert in alerts:
                alert["_id"] = str(alert["_id"])
            return alerts
        except Exception as e:
            logger.error(f"Failed to get fraud alerts: {e}")
            return self._mock_data.get("fraud_alerts", [])
    
    async def create_fraud_alert(self, alert_data: Dict) -> Dict:
        """Create a new fraud alert."""
        now = datetime.utcnow()
        alert_id = alert_data.get("alert_id") or f"ALT-{str(uuid.uuid4())[:6].upper()}"
        
        alert = {
            "alert_id": alert_id,
            "transaction_id": alert_data.get("transaction_id"),
            "card_id": alert_data.get("card_id"),
            "driver_id": alert_data.get("driver_id"),
            "driver_name": alert_data.get("driver_name"),
            "severity": alert_data.get("severity", "medium"),
            "status": "open",
            "title": alert_data.get("title", "Fraud Alert"),
            "description": alert_data.get("description", ""),
            "risk_score": alert_data.get("risk_score", 0),
            "amount": alert_data.get("amount", 0),
            "`1fraud_indicators": alert_data.get("fraud_indicators", []),
            "recommended_action": alert_data.get("recommended_action", ""),
            "created_at": now.isoformat()
        }
        
        if self._use_mock or self.db is None:
            self._mock_data.setdefault("fraud_alerts", []).insert(0, alert)
            return alert
        
        try:
            await asyncio.wait_for(
                self.db.corpay_fraud_alerts.insert_one(alert),
                timeout=DB_TIMEOUT
            )
            logger.info(f"Created fraud alert: {alert_id}")
            return alert
        except Exception as e:
            logger.error(f"Failed to create fraud alert: {e}")
            self._mock_data.setdefault("fraud_alerts", []).insert(0, alert)
            return alert
    
    async def resolve_fraud_alert(self, alert_id: str, resolution: str, resolved_by: str, notes: str = "") -> bool:
        """Resolve a fraud alert."""
        update_data = {
            "status": "resolved",
            "resolution": resolution,
            "resolved_by": resolved_by,
            "resolution_notes": notes,
            "resolved_at": datetime.utcnow().isoformat()
        }
        
        if self._use_mock or self.db is None:
            for alert in self._mock_data.get("fraud_alerts", []):
                if alert["alert_id"] == alert_id:
                    alert.update(update_data)
                    return True
            return False
        
        try:
            result = await asyncio.wait_for(
                self.db.corpay_fraud_alerts.update_one(
                    {"alert_id": alert_id},
                    {"$set": update_data}
                ),
                timeout=DB_TIMEOUT
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Failed to resolve alert {alert_id}: {e}")
            return False
    
    # ========== SPEND CONTROL OPERATIONS ==========
    
    async def get_spend_controls(self) -> List[Dict]:
        """Get all spend controls."""
        if self._use_mock or self.db is None:
            return self._mock_data.get("spend_controls", [])
        
        try:
            cursor = self.db.corpay_spend_controls.find({}).limit(50)
            controls = await asyncio.wait_for(cursor.to_list(length=50), timeout=DB_TIMEOUT)
            for ctrl in controls:
                ctrl["_id"] = str(ctrl["_id"])
            return controls
        except Exception as e:
            logger.error(f"Failed to get spend controls: {e}")
            return self._mock_data.get("spend_controls", [])
    
    # ========== INVOICE OPERATIONS ==========
    
    async def get_invoices(self, status: Optional[str] = None) -> List[Dict]:
        """Get Corpay invoices."""
        query = {}
        if status:
            query["status"] = status
        
        if self._use_mock or self.db is None:
            invoices = self._mock_data.get("invoices", [])
            if status:
                invoices = [i for i in invoices if i.get("status") == status]
            return invoices
        
        try:
            cursor = self.db.corpay_invoices.find(query).sort("created_at", -1).limit(50)
            invoices = await asyncio.wait_for(cursor.to_list(length=50), timeout=DB_TIMEOUT)
            for inv in invoices:
                inv["_id"] = str(inv["_id"])
            return invoices
        except Exception as e:
            logger.error(f"Failed to get invoices: {e}")
            return self._mock_data.get("invoices", [])
    
    # ========== ANALYTICS OPERATIONS ==========
    
    async def get_analytics(self) -> Optional[Dict]:
        """Get current analytics data."""
        if self._use_mock or self.db is None:
            analytics_list = self._mock_data.get("analytics", [])
            return analytics_list[0] if analytics_list else None
        
        try:
            analytics = await asyncio.wait_for(
                self.db.corpay_analytics.find_one({"analytics_id": "ANALYTICS-CURRENT"}),
                timeout=DB_TIMEOUT
            )
            if analytics:
                analytics["_id"] = str(analytics["_id"])
            return analytics
        except Exception as e:
            logger.error(f"Failed to get analytics: {e}")
            analytics_list = self._mock_data.get("analytics", [])
            return analytics_list[0] if analytics_list else None
    
    async def get_roi_metrics(self) -> Dict:
        """Get ROI metrics."""
        analytics = await self.get_analytics()
        if analytics:
            return analytics.get("roi_metrics", {})
        return {}
    
    async def get_route_optimizations(self) -> List[Dict]:
        """Get route optimization recommendations."""
        analytics = await self.get_analytics()
        if analytics:
            return analytics.get("route_optimizations", [])
        return []
    
    async def apply_route_optimization(self, route_id: str) -> Dict:
        """Apply a route optimization recommendation."""
        if self._use_mock or self.db is None:
            analytics_list = self._mock_data.get("analytics", [])
            if not analytics_list:
                return {"success": False, "error": "Analytics data not found"}
            
            routes = analytics_list[0].get("route_optimizations", [])
            for route in routes:
                if route.get("route_id") == route_id:
                    if route.get("applied"):
                        return {"success": False, "error": "Route already applied"}
                    route["applied"] = True
                    route["status"] = "applied"
                    route["applied_at"] = datetime.utcnow().isoformat()
                    return {
                        "success": True,
                        "route_id": route_id,
                        "route_name": route.get("name"),
                        "miles_saved": route.get("miles_saved"),
                        "cost_saved": route.get("cost_saved"),
                        "message": f"Route optimization applied. Savings: ${route.get('cost_saved', 0):.2f}/trip"
                    }
            return {"success": False, "error": f"Route {route_id} not found"}
        
        try:
            # Get current analytics
            analytics = await asyncio.wait_for(
                self.db.corpay_analytics.find_one({"analytics_id": "ANALYTICS-CURRENT"}),
                timeout=DB_TIMEOUT
            )
            
            if not analytics:
                return {"success": False, "error": "Analytics data not found"}
            
            routes = analytics.get("route_optimizations", [])
            route = None
            route_index = -1
            
            for idx, r in enumerate(routes):
                if r.get("route_id") == route_id:
                    route = r
                    route_index = idx
                    break
            
            if route is None:
                return {"success": False, "error": f"Route {route_id} not found"}
            
            if route.get("applied"):
                return {"success": False, "error": "Route optimization already applied"}
            
            # Update the route
            routes[route_index]["applied"] = True
            routes[route_index]["status"] = "applied"
            routes[route_index]["applied_at"] = datetime.utcnow().isoformat()
            
            # Save to DB
            await asyncio.wait_for(
                self.db.corpay_analytics.update_one(
                    {"analytics_id": "ANALYTICS-CURRENT"},
                    {"$set": {"route_optimizations": routes}}
                ),
                timeout=DB_TIMEOUT
            )
            
            return {
                "success": True,
                "route_id": route_id,
                "route_name": route.get("name"),
                "miles_saved": route.get("miles_saved"),
                "cost_saved": route.get("cost_saved"),
                "message": f"Route optimization applied. Savings: ${route.get('cost_saved', 0):.2f}/trip"
            }
            
        except Exception as e:
            logger.error(f"Failed to apply route optimization: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_driver_performance(self) -> List[Dict]:
        """Get driver performance data."""
        analytics = await self.get_analytics()
        if analytics:
            return analytics.get("driver_performance", [])
        return []
    
    async def get_analytics_summary(self) -> Dict:
        """Get analytics summary for quick status checks."""
        analytics = await self.get_analytics()
        if analytics and analytics.get("summary"):
            return analytics["summary"]
        
        # Calculate from data
        cards = await self.get_fuel_cards()
        transactions = await self.get_transactions(limit=100)
        alerts = await self.get_fraud_alerts()
        invoices = await self.get_invoices()
        
        return {
            "total_spend": sum(t.get("amount", 0) for t in transactions),
            "total_transactions": len(transactions),
            "active_cards": len([c for c in cards if c.get("status") == "active"]),
            "suspended_cards": len([c for c in cards if c.get("status") == "suspended"]),
            "open_alerts": len([a for a in alerts if a.get("status") == "open"]),
            "pending_invoices": len([i for i in invoices if i.get("status") == "pending_approval"])
        }
    
    # ========== COPILOT OPERATIONS ==========
    
    async def query_copilot(self, query: str) -> Dict:
        """Process a natural language query for the Fleet Manager Copilot."""
        query_lower = query.lower()
        
        # Get data for analysis
        cards = await self.get_fuel_cards()
        transactions = await self.get_transactions(limit=20)
        alerts = await self.get_fraud_alerts()
        analytics = await self.get_analytics()
        
        # Simple query matching
        if any(word in query_lower for word in ["alert", "fraud", "suspicious"]):
            open_alerts = [a for a in alerts if a.get("status") == "open"]
            if open_alerts:
                return {
                    "response": f"You have {len(open_alerts)} open fraud alert(s). The most critical is: {open_alerts[0].get('title')} for driver {open_alerts[0].get('driver_name')}.",
                    "data": {"alerts": open_alerts[:3]},
                    "suggested_actions": ["View all alerts", "Resolve top alert"]
                }
            return {"response": "No open fraud alerts. Your fleet is operating normally.", "data": {}}
        
        elif any(word in query_lower for word in ["spend", "spending", "cost", "expense"]):
            summary = analytics.get("summary", {}) if analytics else {}
            total_spend = summary.get("total_spend", 0)
            return {
                "response": f"Total fleet fuel spend this month: ${total_spend:,.2f}. Average transaction: ${total_spend/max(len(transactions),1):,.2f}.",
                "data": {"spend": total_spend, "transactions": len(transactions)},
                "suggested_actions": ["View spending breakdown", "See top spenders"]
            }
        
        elif any(word in query_lower for word in ["card", "cards", "driver"]):
            active = [c for c in cards if c.get("status") == "active"]
            suspended = [c for c in cards if c.get("status") == "suspended"]
            return {
                "response": f"Fleet has {len(active)} active and {len(suspended)} suspended fuel card(s).",
                "data": {"active": len(active), "suspended": len(suspended)},
                "suggested_actions": ["View all cards", "Create new card"]
            }
        
        elif any(word in query_lower for word in ["route", "optimization", "efficiency"]):
            routes = analytics.get("route_optimizations", []) if analytics else []
            pending = [r for r in routes if not r.get("applied")]
            total_savings = sum(r.get("cost_saved", 0) for r in pending)
            return {
                "response": f"Found {len(pending)} pending route optimization(s) with potential savings of ${total_savings:.2f}/trip.",
                "data": {"pending_routes": len(pending), "potential_savings": total_savings},
                "suggested_actions": ["View optimizations", "Apply all routes"]
            }
        
        else:
            return {
                "response": "I can help you with fleet fuel management. Try asking about: spending, fraud alerts, fuel cards, or route optimizations.",
                "data": {},
                "suggested_actions": ["Show spending summary", "Check fraud alerts", "View fuel cards"]
            }