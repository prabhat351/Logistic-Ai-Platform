import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  Receipt,
  DollarSign,
  AlertTriangle,
  CheckCircle,
  TrendingUp,
  TrendingDown
} from 'lucide-react';
import { getInvoices, reconcileBilling, getBillingDisputes } from '../services/api';

const statusColors = {
  approved: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
  pending_reconciliation: 'bg-amber-500/20 text-amber-400 border-amber-500/30',
  disputed: 'bg-rose-500/20 text-rose-400 border-rose-500/30',
  paid: 'bg-cyan-500/20 text-cyan-400 border-cyan-500/30'
};

function InvoiceCard({ invoice, onReconcile }) {
  const discrepancy = invoice.discrepancy || 0;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass rounded-xl p-5"
    >
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-amber-500/20 to-orange-500/20 flex items-center justify-center border border-amber-500/30">
            <Receipt className="w-6 h-6 text-amber-400" />
          </div>
          <div>
            <h3 className="font-medium text-white">{invoice.invoice_id}</h3>
            <p className="text-sm text-slate-400">Shipment: {invoice.shipment_id}</p>
          </div>
        </div>
        <div className={`px-3 py-1 rounded-full text-xs font-medium border ${statusColors[invoice.status]}`}>
          {invoice.status.replace('_', ' ')}
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4 mb-4">
        <div>
          <p className="text-xs text-slate-400 mb-1">Invoiced</p>
          <p className="font-semibold text-white">${invoice.total_invoiced?.toLocaleString()}</p>
        </div>
        <div>
          <p className="text-xs text-slate-400 mb-1">Expected</p>
          <p className="font-semibold text-white">${invoice.total_expected?.toLocaleString()}</p>
        </div>
        <div>
          <p className="text-xs text-slate-400 mb-1">Discrepancy</p>
          <p className={`font-semibold flex items-center gap-1 ${
            discrepancy > 0 ? 'text-rose-400' : discrepancy < 0 ? 'text-emerald-400' : 'text-slate-400'
          }`}>
            {discrepancy > 0 ? <TrendingUp className="w-4 h-4" /> : discrepancy < 0 ? <TrendingDown className="w-4 h-4" /> : null}
            ${Math.abs(discrepancy).toLocaleString()}
          </p>
        </div>
      </div>

      {invoice.ai_analysis && (
        <div className="bg-white/5 rounded-lg p-3 mb-4">
          <div className="flex items-center gap-2 mb-2">
            {invoice.ai_analysis.mismatch_detected ? (
              <AlertTriangle className="w-4 h-4 text-amber-400" />
            ) : (
              <CheckCircle className="w-4 h-4 text-emerald-400" />
            )}
            <span className="text-sm font-medium text-white">AI Analysis</span>
            <span className="text-xs text-slate-400 ml-auto">
              {(invoice.ai_analysis.confidence * 100).toFixed(0)}% confidence
            </span>
          </div>
          <p className="text-sm text-slate-300">{invoice.ai_analysis.recommendation}</p>
        </div>
      )}

      <div className="space-y-2 mb-4">
        {invoice.line_items?.map((item, index) => (
          <div key={index} className="flex items-center justify-between text-sm">
            <span className="text-slate-400">{item.description}</span>
            <div className="flex items-center gap-2">
              <span className="text-white">${item.amount?.toLocaleString()}</span>
              {item.amount !== item.expected && (
                <span className="text-xs text-amber-400">(exp: ${item.expected})</span>
              )}
            </div>
          </div>
        ))}
      </div>

      {invoice.status === 'pending_reconciliation' && (
        <button onClick={() => onReconcile(invoice)} className="btn btn-primary w-full">
          <DollarSign className="w-4 h-4" />
          Run AI Reconciliation
        </button>
      )}
    </motion.div>
  );
}

function ReconciliationResult({ result, onClose }) {
  if (!result) return null;

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4"
      onClick={onClose}
    >
      <motion.div
        initial={{ scale: 0.9 }}
        animate={{ scale: 1 }}
        onClick={(e) => e.stopPropagation()}
        className="glass rounded-2xl p-6 max-w-lg w-full"
      >
        <div className="flex items-center justify-between mb-6">
          <h3 className="font-display font-semibold text-xl text-white">Reconciliation Result</h3>
          <button onClick={onClose} className="text-slate-400 hover:text-white text-2xl">×</button>
        </div>

        <div className="space-y-4">
          <div className={`flex items-center gap-3 p-4 rounded-xl ${
            result.result?.action === 'auto_approve' 
              ? 'bg-emerald-500/20 border border-emerald-500/30'
              : 'bg-amber-500/20 border border-amber-500/30'
          }`}>
            {result.result?.action === 'auto_approve' ? (
              <CheckCircle className="w-6 h-6 text-emerald-400" />
            ) : (
              <AlertTriangle className="w-6 h-6 text-amber-400" />
            )}
            <div>
              <p className="font-medium text-white capitalize">{result.result?.action?.replace(/_/g, ' ')}</p>
              <p className="text-sm text-slate-300">{result.result?.summary}</p>
            </div>
          </div>

          <div className="flex items-center justify-between p-3 bg-white/5 rounded-lg">
            <span className="text-slate-400">Confidence Score</span>
            <span className="font-semibold text-cyan-400">{(result.confidence * 100).toFixed(1)}%</span>
          </div>

          {result.discrepancies?.length > 0 && (
            <div>
              <h4 className="font-medium text-white mb-2">Discrepancies Found</h4>
              <div className="space-y-2">
                {result.discrepancies.map((d, index) => (
                  <div key={index} className="flex items-center justify-between p-3 bg-white/5 rounded-lg text-sm">
                    <span className="text-slate-300">{d.description}</span>
                    <span className={`font-medium ${d.difference > 0 ? 'text-rose-400' : 'text-emerald-400'}`}>
                      {d.difference > 0 ? '+' : ''}${d.difference?.toFixed(2)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {result.requires_review && (
            <div className="flex items-center gap-2 p-3 bg-amber-500/20 border border-amber-500/30 rounded-lg text-amber-400 text-sm">
              <AlertTriangle className="w-4 h-4" />
              This reconciliation requires finance approval
            </div>
          )}
        </div>

        <div className="mt-6 flex gap-3">
          <button onClick={onClose} className="btn btn-secondary flex-1">Close</button>
          {result.requires_review && (
            <button className="btn btn-primary flex-1">Request Approval</button>
          )}
        </div>
      </motion.div>
    </motion.div>
  );
}

function Billing() {
  const [invoices, setInvoices] = useState([]);
  const [disputes, setDisputes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [reconciling, setReconciling] = useState(false);
  const [reconciliationResult, setReconciliationResult] = useState(null);
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [invoicesRes, disputesRes] = await Promise.all([getInvoices(), getBillingDisputes()]);
        setInvoices(invoicesRes.data.invoices || []);
        setDisputes(disputesRes.data.disputes || []);
      } catch (error) {
        setInvoices([
          {
            invoice_id: 'INV-2024-001',
            shipment_id: 'SHP-2024-003',
            carrier_id: 'PTR-001',
            status: 'pending_reconciliation',
            line_items: [
              { description: 'Linehaul', amount: 3500.00, expected: 3500.00 },
              { description: 'Fuel Surcharge', amount: 280.00, expected: 250.00 }
            ],
            total_invoiced: 3780.00,
            total_expected: 3750.00,
            discrepancy: 30.00,
            ai_analysis: { mismatch_detected: true, confidence: 0.91, recommendation: 'Fuel surcharge exceeds contracted rate by $30' }
          },
          {
            invoice_id: 'INV-2024-002',
            shipment_id: 'SHP-2024-001',
            carrier_id: 'PTR-001',
            status: 'approved',
            line_items: [
              { description: 'Linehaul', amount: 4200.00, expected: 4200.00 },
              { description: 'Fuel Surcharge', amount: 300.00, expected: 300.00 }
            ],
            total_invoiced: 4500.00,
            total_expected: 4500.00,
            discrepancy: 0.00,
            ai_analysis: { mismatch_detected: false, confidence: 0.98, recommendation: 'Invoice matches expected rates' }
          }
        ]);
        setDisputes([{ dispute_id: 'DSP-2024-001', invoice_id: 'INV-2024-001', type: 'rate_mismatch', amount: 30.00, status: 'open' }]);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const handleReconcile = async (invoice) => {
    setReconciling(true);
    try {
      const response = await reconcileBilling({
        invoice_id: invoice.invoice_id,
        shipment_id: invoice.shipment_id,
        carrier_id: invoice.carrier_id,
        line_items: invoice.line_items,
        expected_total: invoice.total_expected
      });
      setReconciliationResult(response.data);
    } catch (error) {
      console.error('Reconciliation failed:', error);
    } finally {
      setReconciling(false);
    }
  };

  const filteredInvoices = invoices.filter(inv => filter === 'all' || inv.status === filter);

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
        <h1 className="font-display font-bold text-2xl text-white">Billing & Reconciliation</h1>
        <p className="text-slate-400">AI-powered invoice analysis and rate mismatch detection</p>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="glass rounded-xl p-4 text-center">
          <p className="text-3xl font-bold text-cyan-400">{invoices.length}</p>
          <p className="text-sm text-slate-400">Total Invoices</p>
        </div>
        <div className="glass rounded-xl p-4 text-center">
          <p className="text-3xl font-bold text-amber-400">{invoices.filter(i => i.status === 'pending_reconciliation').length}</p>
          <p className="text-sm text-slate-400">Pending</p>
        </div>
        <div className="glass rounded-xl p-4 text-center">
          <p className="text-3xl font-bold text-emerald-400">{invoices.filter(i => i.status === 'approved').length}</p>
          <p className="text-sm text-slate-400">Approved</p>
        </div>
        <div className="glass rounded-xl p-4 text-center">
          <p className="text-3xl font-bold text-rose-400">{disputes.length}</p>
          <p className="text-sm text-slate-400">Disputes</p>
        </div>
      </div>

      <div className="flex gap-2">
        {['all', 'pending_reconciliation', 'approved', 'disputed'].map((status) => (
          <button
            key={status}
            onClick={() => setFilter(status)}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              filter === status ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30' : 'bg-white/5 text-slate-400 hover:text-white'
            }`}
          >
            {status === 'all' ? 'All' : status.replace('_', ' ')}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {filteredInvoices.map((invoice) => (
          <InvoiceCard key={invoice.invoice_id} invoice={invoice} onReconcile={handleReconcile} />
        ))}
      </div>

      <ReconciliationResult result={reconciliationResult} onClose={() => setReconciliationResult(null)} />

      {reconciling && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="glass rounded-2xl p-8 text-center">
            <div className="w-12 h-12 border-4 border-cyan-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
            <p className="text-white">Running AI Reconciliation...</p>
          </div>
        </div>
      )}
    </motion.div>
  );
}

export default Billing;
