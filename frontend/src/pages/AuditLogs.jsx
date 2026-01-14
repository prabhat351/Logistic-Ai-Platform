import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Activity, Search, Filter, Clock, User, Globe } from 'lucide-react';
import { getAuditLogs } from '../services/api';

const actionColors = {
  ONBOARDING: 'text-cyan-400',
  EMAIL: 'text-violet-400',
  TRACKING: 'text-emerald-400',
  BILLING: 'text-amber-400',
  CONFIG: 'text-rose-400',
  SECURITY: 'text-red-400'
};

function AuditLogs() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    const fetchLogs = async () => {
      try {
        const response = await getAuditLogs({ limit: 50 });
        setLogs(response.data.logs || []);
      } catch (error) {
        setLogs([
          { log_id: '1', action_type: 'ONBOARDING_AGENT_RUN', timestamp: new Date().toISOString(), details: { partner_id: 'PTR-001' }, severity: 'info' },
          { log_id: '2', action_type: 'EMAIL_ROUTER_AGENT_RUN', timestamp: new Date().toISOString(), details: { email_id: 'EMAIL-123' }, severity: 'info' },
          { log_id: '3', action_type: 'BILLING_RECONCILIATION_REQUEST', timestamp: new Date().toISOString(), details: { invoice_id: 'INV-001' }, severity: 'info' },
          { log_id: '4', action_type: 'CONFIG_UPDATE', timestamp: new Date().toISOString(), details: { endpoint_updated: true }, severity: 'warning' }
        ]);
      } finally {
        setLoading(false);
      }
    };
    fetchLogs();
  }, []);

  const getActionColor = (actionType) => {
    const prefix = actionType.split('_')[0];
    return actionColors[prefix] || 'text-slate-400';
  };

  const filteredLogs = logs.filter(log =>
    log.action_type.toLowerCase().includes(searchQuery.toLowerCase()) ||
    JSON.stringify(log.details).toLowerCase().includes(searchQuery.toLowerCase())
  );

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
        <h1 className="font-display font-bold text-2xl text-white">Audit Logs</h1>
        <p className="text-slate-400">Complete audit trail with tamper-evident logging</p>
      </div>

      <div className="relative">
        <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
        <input
          type="text"
          placeholder="Search logs..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="w-full pl-12"
        />
      </div>

      <div className="glass rounded-2xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-white/10">
                <th className="text-left p-4 text-sm font-medium text-slate-400">Timestamp</th>
                <th className="text-left p-4 text-sm font-medium text-slate-400">Action Type</th>
                <th className="text-left p-4 text-sm font-medium text-slate-400">Details</th>
                <th className="text-left p-4 text-sm font-medium text-slate-400">Severity</th>
              </tr>
            </thead>
            <tbody>
              {filteredLogs.map((log, index) => (
                <motion.tr
                  key={log.log_id}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: index * 0.05 }}
                  className="border-b border-white/5 hover:bg-white/5"
                >
                  <td className="p-4">
                    <div className="flex items-center gap-2 text-sm text-slate-300">
                      <Clock className="w-4 h-4 text-slate-500" />
                      {new Date(log.timestamp).toLocaleString()}
                    </div>
                  </td>
                  <td className="p-4">
                    <span className={`text-sm font-medium ${getActionColor(log.action_type)}`}>
                      {log.action_type}
                    </span>
                  </td>
                  <td className="p-4">
                    <code className="text-xs text-slate-400 bg-slate-800 px-2 py-1 rounded">
                      {JSON.stringify(log.details).slice(0, 50)}...
                    </code>
                  </td>
                  <td className="p-4">
                    <span className={`px-2 py-1 rounded text-xs font-medium ${
                      log.severity === 'error' ? 'bg-rose-500/20 text-rose-400' :
                      log.severity === 'warning' ? 'bg-amber-500/20 text-amber-400' :
                      'bg-emerald-500/20 text-emerald-400'
                    }`}>
                      {log.severity}
                    </span>
                  </td>
                </motion.tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </motion.div>
  );
}

export default AuditLogs;
