import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  Truck,
  MapPin,
  Clock,
  AlertTriangle,
  CheckCircle,
  Navigation,
  Thermometer,
  Fuel,
  Calendar,
  ArrowRight
} from 'lucide-react';
import { getAllShipments, predictTracking } from '../services/api';

const statusColors = {
  in_transit: 'bg-cyan-500/20 text-cyan-400 border-cyan-500/30',
  delivered: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
  pending: 'bg-amber-500/20 text-amber-400 border-amber-500/30',
  delayed: 'bg-rose-500/20 text-rose-400 border-rose-500/30'
};

function ShipmentCard({ shipment, onSelect, isSelected }) {
  const prediction = shipment.eta_prediction || {};
  const delayProb = prediction.delay_probability || 0;

  return (
    <motion.div
      whileHover={{ scale: 1.01 }}
      onClick={() => onSelect(shipment)}
      className={`glass rounded-xl p-5 cursor-pointer transition-all ${
        isSelected ? 'ring-2 ring-cyan-500' : ''
      }`}
    >
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-cyan-500/20 to-blue-500/20 flex items-center justify-center border border-cyan-500/30">
            <Truck className="w-6 h-6 text-cyan-400" />
          </div>
          <div>
            <h3 className="font-medium text-white">{shipment.shipment_id}</h3>
            <p className="text-sm text-slate-400">{shipment.commodity}</p>
          </div>
        </div>
        <div className={`px-3 py-1 rounded-full text-xs font-medium border ${statusColors[shipment.status]}`}>
          {shipment.status.replace('_', ' ')}
        </div>
      </div>

      <div className="space-y-3 mb-4">
        <div className="flex items-center gap-2">
          <MapPin className="w-4 h-4 text-emerald-400" />
          <span className="text-sm text-slate-300">{shipment.origin?.city}, {shipment.origin?.state}</span>
          <ArrowRight className="w-4 h-4 text-slate-500" />
          <span className="text-sm text-slate-300">{shipment.destination?.city}, {shipment.destination?.state}</span>
        </div>
        <div className="flex items-center gap-2">
          <Navigation className="w-4 h-4 text-violet-400" />
          <span className="text-sm text-slate-400">
            Current: {shipment.current_location?.city}, {shipment.current_location?.state}
          </span>
        </div>
      </div>

      {/* Delay Probability Indicator */}
      <div className="bg-white/5 rounded-lg p-3">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-slate-400">Delay Probability</span>
          <span className={`text-sm font-medium ${
            delayProb > 0.5 ? 'text-rose-400' : delayProb > 0.3 ? 'text-amber-400' : 'text-emerald-400'
          }`}>
            {(delayProb * 100).toFixed(0)}%
          </span>
        </div>
        <div className="h-2 bg-slate-700 rounded-full overflow-hidden">
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: `${delayProb * 100}%` }}
            className={`h-full rounded-full ${
              delayProb > 0.5 ? 'bg-rose-500' : delayProb > 0.3 ? 'bg-amber-500' : 'bg-emerald-500'
            }`}
          />
        </div>
      </div>
    </motion.div>
  );
}

function ShipmentDetail({ shipment, prediction }) {
  if (!shipment) return null;

  const etaPrediction = prediction || shipment.eta_prediction || {};

  return (
    <motion.div
      initial={{ opacity: 0, x: 20 }}
      animate={{ opacity: 1, x: 0 }}
      className="glass rounded-2xl p-6 sticky top-6"
    >
      <h3 className="font-display font-semibold text-xl text-white mb-6">Shipment Details</h3>

      <div className="space-y-6">
        {/* Route Info */}
        <div className="bg-white/5 rounded-xl p-4">
          <div className="flex items-center justify-between mb-4">
            <div className="text-center">
              <p className="text-xs text-slate-400 mb-1">Origin</p>
              <p className="font-medium text-white">{shipment.origin?.city}</p>
              <p className="text-sm text-slate-400">{shipment.origin?.state}</p>
            </div>
            <div className="flex-1 mx-4">
              <div className="h-px bg-gradient-to-r from-emerald-500 via-cyan-500 to-violet-500" />
            </div>
            <div className="text-center">
              <p className="text-xs text-slate-400 mb-1">Destination</p>
              <p className="font-medium text-white">{shipment.destination?.city}</p>
              <p className="text-sm text-slate-400">{shipment.destination?.state}</p>
            </div>
          </div>
        </div>

        {/* ETA Prediction */}
        <div>
          <h4 className="font-medium text-white mb-3">AI ETA Prediction</h4>
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-white/5 rounded-lg p-3 text-center">
              <p className="text-2xl font-bold text-cyan-400">{etaPrediction.p50_hours || 'N/A'}h</p>
              <p className="text-xs text-slate-400">P50 ETA</p>
            </div>
            <div className="bg-white/5 rounded-lg p-3 text-center">
              <p className="text-2xl font-bold text-violet-400">{etaPrediction.p90_hours || 'N/A'}h</p>
              <p className="text-xs text-slate-400">P90 ETA</p>
            </div>
          </div>
          <div className="mt-3 flex items-center justify-center gap-2">
            <span className="text-sm text-slate-400">Confidence:</span>
            <span className="text-sm font-medium text-white">{((etaPrediction.confidence || 0) * 100).toFixed(1)}%</span>
          </div>
        </div>

        {/* Delay Factors */}
        {etaPrediction.prediction_factors?.length > 0 && (
          <div>
            <h4 className="font-medium text-white mb-3">Delay Factors</h4>
            <div className="space-y-2">
              {etaPrediction.prediction_factors.map((factor, index) => (
                <div key={index} className="flex items-center gap-2 text-sm">
                  <AlertTriangle className="w-4 h-4 text-amber-400" />
                  <span className="text-slate-300 capitalize">{factor.replace('_', ' ')}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Shipment Info */}
        <div className="grid grid-cols-2 gap-3">
          <div className="bg-white/5 rounded-lg p-3">
            <div className="flex items-center gap-2 text-slate-400 mb-1">
              <Fuel className="w-4 h-4" />
              <span className="text-xs">Weight</span>
            </div>
            <p className="font-medium text-white">{shipment.weight_lbs?.toLocaleString()} lbs</p>
          </div>
          <div className="bg-white/5 rounded-lg p-3">
            <div className="flex items-center gap-2 text-slate-400 mb-1">
              <Calendar className="w-4 h-4" />
              <span className="text-xs">Rate</span>
            </div>
            <p className="font-medium text-white">${shipment.rate?.toLocaleString()}</p>
          </div>
        </div>

        {/* Autonomous Actions */}
        {prediction?.autonomous_actions?.length > 0 && (
          <div>
            <h4 className="font-medium text-white mb-3">Recommended Actions</h4>
            <div className="space-y-2">
              {prediction.autonomous_actions.map((action, index) => (
                <div key={index} className="bg-cyan-500/10 border border-cyan-500/30 rounded-lg p-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-cyan-400 capitalize">{action.action.replace('_', ' ')}</span>
                    {action.requires_approval && (
                      <span className="text-xs bg-amber-500/20 text-amber-400 px-2 py-1 rounded">
                        Needs Approval
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-400 mt-1">Trigger: {action.trigger}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </motion.div>
  );
}

function Tracking() {
  const [shipments, setShipments] = useState([]);
  const [selectedShipment, setSelectedShipment] = useState(null);
  const [prediction, setPrediction] = useState(null);
  const [loading, setLoading] = useState(true);
  const [predicting, setPredicting] = useState(false);

  useEffect(() => {
    const fetchShipments = async () => {
      try {
        const response = await getAllShipments();
        setShipments(response.data.shipments || []);
      } catch (error) {
        console.error('Failed to fetch shipments:', error);
        // Use mock data
        setShipments([
          {
            shipment_id: 'SHP-2024-001',
            carrier_id: 'PTR-001',
            origin: { lat: 34.0522, lng: -118.2437, city: 'Los Angeles', state: 'CA' },
            destination: { lat: 40.7128, lng: -74.0060, city: 'New York', state: 'NY' },
            status: 'in_transit',
            current_location: { lat: 39.7392, lng: -104.9903, city: 'Denver', state: 'CO' },
            eta_prediction: { p50_hours: 18, p90_hours: 24, confidence: 0.87, delay_probability: 0.15 },
            weight_lbs: 42000,
            commodity: 'General Freight',
            rate: 4500.00
          },
          {
            shipment_id: 'SHP-2024-002',
            carrier_id: 'PTR-003',
            origin: { lat: 47.6062, lng: -122.3321, city: 'Seattle', state: 'WA' },
            destination: { lat: 33.4484, lng: -112.0740, city: 'Phoenix', state: 'AZ' },
            status: 'in_transit',
            current_location: { lat: 36.7783, lng: -119.4179, city: 'Fresno', state: 'CA' },
            eta_prediction: { p50_hours: 14, p90_hours: 18, confidence: 0.72, delay_probability: 0.45 },
            weight_lbs: 38500,
            commodity: 'Refrigerated Goods',
            rate: 5200.00
          },
          {
            shipment_id: 'SHP-2024-003',
            carrier_id: 'PTR-001',
            origin: { lat: 41.8781, lng: -87.6298, city: 'Chicago', state: 'IL' },
            destination: { lat: 29.7604, lng: -95.3698, city: 'Houston', state: 'TX' },
            status: 'delivered',
            current_location: { lat: 29.7604, lng: -95.3698, city: 'Houston', state: 'TX' },
            eta_prediction: { p50_hours: 0, p90_hours: 0, confidence: 0.94, delay_probability: 0.05 },
            weight_lbs: 44000,
            commodity: 'Industrial Equipment',
            rate: 3800.00
          }
        ]);
      } finally {
        setLoading(false);
      }
    };

    fetchShipments();
  }, []);

  const handleSelectShipment = async (shipment) => {
    setSelectedShipment(shipment);
    setPredicting(true);

    try {
      const response = await predictTracking({
        shipment_id: shipment.shipment_id,
        current_location: shipment.current_location,
        destination: shipment.destination,
        carrier_id: shipment.carrier_id,
        scheduled_delivery: new Date().toISOString()
      });
      setPrediction(response.data);
    } catch (error) {
      console.error('Prediction failed:', error);
      setPrediction(null);
    } finally {
      setPredicting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-8 h-8 border-4 border-cyan-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="space-y-6"
    >
      {/* Header */}
      <div>
        <h1 className="font-display font-bold text-2xl text-white">Predictive Tracking</h1>
        <p className="text-slate-400">AI-powered ETA predictions with autonomous execution</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="glass rounded-xl p-4 text-center">
          <p className="text-3xl font-bold text-cyan-400">{shipments.filter(s => s.status === 'in_transit').length}</p>
          <p className="text-sm text-slate-400">In Transit</p>
        </div>
        <div className="glass rounded-xl p-4 text-center">
          <p className="text-3xl font-bold text-emerald-400">{shipments.filter(s => s.status === 'delivered').length}</p>
          <p className="text-sm text-slate-400">Delivered</p>
        </div>
        <div className="glass rounded-xl p-4 text-center">
          <p className="text-3xl font-bold text-amber-400">{shipments.filter(s => (s.eta_prediction?.delay_probability || 0) > 0.3).length}</p>
          <p className="text-sm text-slate-400">At Risk</p>
        </div>
        <div className="glass rounded-xl p-4 text-center">
          <p className="text-3xl font-bold text-violet-400">85%</p>
          <p className="text-sm text-slate-400">OTD Rate</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Shipments List */}
        <div className="lg:col-span-2 space-y-4">
          {shipments.map((shipment) => (
            <ShipmentCard
              key={shipment.shipment_id}
              shipment={shipment}
              onSelect={handleSelectShipment}
              isSelected={selectedShipment?.shipment_id === shipment.shipment_id}
            />
          ))}
        </div>

        {/* Detail Panel */}
        <div>
          {selectedShipment ? (
            predicting ? (
              <div className="glass rounded-2xl p-6 text-center">
                <div className="w-8 h-8 border-4 border-cyan-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
                <p className="text-slate-400">Running AI prediction...</p>
              </div>
            ) : (
              <ShipmentDetail shipment={selectedShipment} prediction={prediction} />
            )
          ) : (
            <div className="glass rounded-2xl p-6 text-center">
              <Truck className="w-12 h-12 text-slate-500 mx-auto mb-4" />
              <p className="text-slate-400">Select a shipment to view predictions</p>
            </div>
          )}
        </div>
      </div>
    </motion.div>
  );
}

export default Tracking;
