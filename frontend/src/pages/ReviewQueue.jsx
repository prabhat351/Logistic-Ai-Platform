import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Shield, CheckCircle, XCircle, Clock, AlertTriangle, Eye } from 'lucide-react';
import { getReviewQueue, approveAction, rejectAction } from '../services/api';

const agentColors = {
  onboarding: 'bg-cyan-500/20 text-cyan-400 border-cyan-500/30',
  email_router: 'bg-violet-500/20 text-violet-400 border-violet-500/30',
  tracking: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
  billing: 'bg-amber-500/20 text-amber-400 border-amber-500/30'
};

const priorityColors = {
  high: 'bg-rose-500/20 text-rose-400',
  medium: 'bg-amber-500/20 text-amber-400',
  low: 'bg-slate-500/20 text-slate-400'
};

function ReviewItem({ item, onApprove, onReject }) {
  const [isExpanded, setIsExpanded] = useState(false);

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass rounded-xl overflow-hidden"
    >
      <div className="p-5">
        <div className="flex items-start justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-rose-500/20 to-orange-500/20 flex items-center justify-center border border-rose-500/30">
              <Shield className="w-5 h-5 text-rose-400" />
            </div>
            <div>
              <h3 className="font-medium text-white">{item.action_id.slice(0, 8)}...</h3>
              <div className="flex items-center gap-2">
                <span className={`px-2 py-0.5 rounded text-xs font-medium border ${agentColors[item.agent_type]}`}>
                  {item.agent_type}
                </span>
                <span className={`px-2 py-0.5 rounded text-xs font-medium ${priorityColors[item.priority]}`}>
                  {item.priority}
                </span>
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2 text-sm text-slate-400">
            <Clock className="w-4 h-4" />
            {new Date(item.created_at).toLocaleString()}
          </div>
        </div>

        <div className="bg-white/5 rounded-lg p-3 mb-4">
          <p className="text-sm text-slate-300">{item.reason}</p>
        </div>

        {isExpanded && item.data && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            className="bg-slate-800/50 rounded-lg p-4 mb-4 font-mono text-xs text-slate-300 overflow-x-auto"
          >
            <pre>{JSON.stringify(item.data, null, 2)}</pre>
          </motion.div>
        )}

        <div className="flex items-center justify-between">
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors"
          >
            <Eye className="w-4 h-4" />
            {isExpanded ? 'Hide Details' : 'View Details'}
          </button>
          <div className="flex gap-2">
            <button
              onClick={() => onReject(item.action_id)}
              className="btn btn-secondary py-2 px-4"
            >
              <XCircle className="w-4 h-4" />
              Reject
            </button>
            <button
              onClick={() => onApprove(item.action_id)}
              className="btn btn-primary py-2 px-4"
            >
              <CheckCircle className="w-4 h-4" />
              Approve
            </button>
          </div>
        </div>
      </div>
    </motion.div>
  );
}

function ReviewQueue() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    const fetchQueue = async () => {
      try {
        const response = await getReviewQueue();
        setItems(response.data.items || []);
      } catch (error) {
        setItems([
          {
            action_id: 'a1b2c3d4-e5f6-7890-abcd-ef1234567890',
            agent_type: 'onboarding',
            status: 'pending',
            data: { partner_id: 'PTR-002', action: 'activate_partner', confidence: 0.68 },
            reason: 'Document verification incomplete - insurance certificate missing',
            created_at: new Date().toISOString(),
            priority: 'high'
          },
          {
            action_id: 'b2c3d4e5-f6a7-8901-bcde-f12345678901',
            agent_type: 'billing',
            status: 'pending',
            data: { invoice_id: 'INV-2024-001', action: 'approve_with_adjustment', confidence: 0.91, adjustment_amount: -30.00 },
            reason: 'Rate discrepancy detected - requires finance approval',
            created_at: new Date().toISOString(),
            priority: 'medium'
          }
        ]);
      } finally {
        setLoading(false);
      }
    };
    fetchQueue();
  }, []);

  const handleApprove = async (actionId) => {
    try {
      await approveAction(actionId, 'admin@company.com');
      setItems(items.filter(item => item.action_id !== actionId));
    } catch (error) {
      console.error('Approval failed:', error);
    }
  };

  const handleReject = async (actionId) => {
    try {
      await rejectAction(actionId, 'Manual rejection', 'admin@company.com');
      setItems(items.filter(item => item.action_id !== actionId));
    } catch (error) {
      console.error('Rejection failed:', error);
    }
  };

  const filteredItems = items.filter(item => filter === 'all' || item.agent_type === filter);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-8 h-8 border-4 border-cyan-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-6">
      <div>
        <h1 className="font-display font-bold text-2xl text-white">Review Queue</h1>
        <p className="text-slate-400">Human-in-the-loop approval for AI actions</p>
      </div>

      <div className="flex gap-2 flex-wrap">
        {['all', 'onboarding', 'email_router', 'tracking', 'billing'].map((type) => (
          <button
            key={type}
            onClick={() => setFilter(type)}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              filter === type ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30' : 'bg-white/5 text-slate-400 hover:text-white'
            }`}
          >
            {type === 'all' ? 'All' : type.replace('_', ' ')}
          </button>
        ))}
      </div>

      {filteredItems.length === 0 ? (
        <div className="glass rounded-2xl p-8 text-center">
          <Shield className="w-12 h-12 text-slate-500 mx-auto mb-4" />
          <p className="text-slate-400">No items pending review</p>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredItems.map((item) => (
            <ReviewItem key={item.action_id} item={item} onApprove={handleApprove} onReject={handleReject} />
          ))}
        </div>
      )}
    </motion.div>
  );
}

export default ReviewQueue;
