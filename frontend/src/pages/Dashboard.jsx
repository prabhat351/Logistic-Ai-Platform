import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  TrendingUp,
  Users,
  Truck,
  Receipt,
  Mail,
  AlertTriangle,
  CheckCircle,
  Clock,
  ArrowUpRight,
  ArrowDownRight,
  Activity,
  Shield
} from 'lucide-react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar
} from 'recharts';
import { getDashboardAnalytics, getModelPerformance, getReviewQueue } from '../services/api';

const COLORS = ['#06b6d4', '#8b5cf6', '#f59e0b', '#10b981'];

function StatCard({ title, value, change, changeType, icon: Icon, color, delay }) {
  const colorClasses = {
    cyan: 'from-cyan-500/20 to-cyan-600/20 border-cyan-500/30 text-cyan-400',
    violet: 'from-violet-500/20 to-violet-600/20 border-violet-500/30 text-violet-400',
    emerald: 'from-emerald-500/20 to-emerald-600/20 border-emerald-500/30 text-emerald-400',
    amber: 'from-amber-500/20 to-amber-600/20 border-amber-500/30 text-amber-400',
    rose: 'from-rose-500/20 to-rose-600/20 border-rose-500/30 text-rose-400',
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: delay * 0.1 }}
      className={`glass rounded-2xl p-6 border bg-gradient-to-br ${colorClasses[color]} card-hover`}
    >
      <div className="flex items-start justify-between mb-4">
        <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${colorClasses[color]} flex items-center justify-center`}>
          <Icon className="w-6 h-6" />
        </div>
        {change && (
          <div className={`flex items-center gap-1 text-sm ${changeType === 'up' ? 'text-emerald-400' : 'text-rose-400'}`}>
            {changeType === 'up' ? <ArrowUpRight className="w-4 h-4" /> : <ArrowDownRight className="w-4 h-4" />}
            {change}
          </div>
        )}
      </div>
      <h3 className="text-slate-400 text-sm font-medium mb-1">{title}</h3>
      <p className="text-3xl font-display font-bold text-white">{value}</p>
    </motion.div>
  );
}

function AgentCard({ name, status, accuracy, lastRun, pending, delay }) {
  const statusColors = {
    active: 'bg-emerald-500',
    warning: 'bg-amber-500',
    error: 'bg-rose-500'
  };

  return (
    <motion.div
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: delay * 0.1 }}
      className="glass rounded-xl p-4 flex items-center justify-between"
    >
      <div className="flex items-center gap-4">
        <div className={`w-3 h-3 rounded-full ${statusColors[status]} animate-pulse`} />
        <div>
          <h4 className="font-medium text-white">{name}</h4>
          <p className="text-sm text-slate-400">Last run: {lastRun}</p>
        </div>
      </div>
      <div className="text-right">
        <p className="text-lg font-bold text-cyan-400">{accuracy}%</p>
        <p className="text-xs text-slate-400">{pending} pending</p>
      </div>
    </motion.div>
  );
}

function Dashboard() {
  const [analytics, setAnalytics] = useState(null);
  const [modelMetrics, setModelMetrics] = useState(null);
  const [reviewItems, setReviewItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [analyticsRes, metricsRes, reviewRes] = await Promise.all([
          getDashboardAnalytics(),
          getModelPerformance(),
          getReviewQueue()
        ]);
        setAnalytics(analyticsRes.data);
        setModelMetrics(metricsRes.data);
        setReviewItems(reviewRes.data.items || []);
      } catch (error) {
        console.error('Failed to fetch dashboard data:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  const weeklyData = analytics?.charts?.weekly_volume || [
    { week: 'W1', shipments: 124, onboarded: 8 },
    { week: 'W2', shipments: 156, onboarded: 12 },
    { week: 'W3', shipments: 143, onboarded: 6 },
    { week: 'W4', shipments: 178, onboarded: 15 }
  ];

  const shipmentsByStatus = analytics?.charts?.shipments_by_status || {
    in_transit: 45,
    delivered: 120,
    pending: 15
  };

  const pieData = [
    { name: 'In Transit', value: shipmentsByStatus.in_transit },
    { name: 'Delivered', value: shipmentsByStatus.delivered },
    { name: 'Pending', value: shipmentsByStatus.pending }
  ];

  const agents = [
    { name: 'Partner Onboarding Agent', status: 'active', accuracy: modelMetrics?.agent_metrics?.onboarding?.accuracy * 100 || 92, lastRun: '2 mins ago', pending: 3 },
    { name: 'Email Router Agent', status: 'active', accuracy: modelMetrics?.agent_metrics?.email_router?.accuracy * 100 || 88, lastRun: '1 min ago', pending: 12 },
    { name: 'Predictive Tracking Agent', status: 'active', accuracy: modelMetrics?.agent_metrics?.tracking?.accuracy * 100 || 85, lastRun: '30 secs ago', pending: 0 },
    { name: 'Billing Reconciliation Agent', status: 'active', accuracy: modelMetrics?.agent_metrics?.billing?.accuracy * 100 || 94, lastRun: '5 mins ago', pending: 2 }
  ];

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
      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Active Partners"
          value={analytics?.overview?.active_partners || 156}
          change="12%"
          changeType="up"
          icon={Users}
          color="cyan"
          delay={0}
        />
        <StatCard
          title="Active Shipments"
          value={analytics?.overview?.active_shipments || 45}
          change="8%"
          changeType="up"
          icon={Truck}
          color="violet"
          delay={1}
        />
        <StatCard
          title="Pending Invoices"
          value={analytics?.overview?.pending_reconciliation || 23}
          change="5%"
          changeType="down"
          icon={Receipt}
          color="amber"
          delay={2}
        />
        <StatCard
          title="Review Queue"
          value={analytics?.overview?.pending_reviews || reviewItems.length}
          icon={Shield}
          color="rose"
          delay={3}
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Weekly Volume Chart */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="lg:col-span-2 glass rounded-2xl p-6"
        >
          <h3 className="font-display font-semibold text-lg text-white mb-4">Weekly Operations Volume</h3>
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={weeklyData}>
              <defs>
                <linearGradient id="shipmentGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#06b6d4" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="onboardedGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="week" stroke="#64748b" />
              <YAxis stroke="#64748b" />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  color: '#e2e8f0'
                }}
              />
              <Area
                type="monotone"
                dataKey="shipments"
                stroke="#06b6d4"
                strokeWidth={2}
                fill="url(#shipmentGradient)"
                name="Shipments"
              />
              <Area
                type="monotone"
                dataKey="onboarded"
                stroke="#8b5cf6"
                strokeWidth={2}
                fill="url(#onboardedGradient)"
                name="Partners Onboarded"
              />
            </AreaChart>
          </ResponsiveContainer>
        </motion.div>

        {/* Shipment Status Pie */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5 }}
          className="glass rounded-2xl p-6"
        >
          <h3 className="font-display font-semibold text-lg text-white mb-4">Shipment Status</h3>
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                innerRadius={50}
                outerRadius={80}
                paddingAngle={5}
                dataKey="value"
              >
                {pieData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{
                  backgroundColor: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  color: '#e2e8f0'
                }}
              />
            </PieChart>
          </ResponsiveContainer>
          <div className="flex justify-center gap-4 mt-4">
            {pieData.map((entry, index) => (
              <div key={entry.name} className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full" style={{ backgroundColor: COLORS[index] }} />
                <span className="text-sm text-slate-400">{entry.name}</span>
              </div>
            ))}
          </div>
        </motion.div>
      </div>

      {/* KPIs and Agent Status */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* KPIs */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
          className="glass rounded-2xl p-6"
        >
          <h3 className="font-display font-semibold text-lg text-white mb-4">Key Performance Indicators</h3>
          <div className="grid grid-cols-2 gap-4">
            {Object.entries(analytics?.kpis || {}).map(([key, value], index) => (
              <div key={key} className="bg-white/5 rounded-xl p-4">
                <p className="text-sm text-slate-400 capitalize mb-1">
                  {key.replace(/_/g, ' ')}
                </p>
                <p className="text-2xl font-bold text-gradient">{value}</p>
              </div>
            ))}
          </div>
        </motion.div>

        {/* Agent Status */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.7 }}
          className="glass rounded-2xl p-6"
        >
          <h3 className="font-display font-semibold text-lg text-white mb-4">AI Agent Status</h3>
          <div className="space-y-3">
            {agents.map((agent, index) => (
              <AgentCard key={agent.name} {...agent} delay={index} />
            ))}
          </div>
        </motion.div>
      </div>

      {/* Model Performance */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.8 }}
        className="glass rounded-2xl p-6"
      >
        <div className="flex items-center justify-between mb-6">
          <h3 className="font-display font-semibold text-lg text-white">Model Performance Metrics</h3>
          {modelMetrics?.drift_detected && (
            <div className="flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/20 text-amber-400 text-sm">
              <AlertTriangle className="w-4 h-4" />
              Drift Detected
            </div>
          )}
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="text-center">
            <div className="text-4xl font-bold text-cyan-400 mb-1">
              {((modelMetrics?.accuracy || 0.89) * 100).toFixed(1)}%
            </div>
            <p className="text-sm text-slate-400">Accuracy</p>
          </div>
          <div className="text-center">
            <div className="text-4xl font-bold text-violet-400 mb-1">
              {((modelMetrics?.precision || 0.91) * 100).toFixed(1)}%
            </div>
            <p className="text-sm text-slate-400">Precision</p>
          </div>
          <div className="text-center">
            <div className="text-4xl font-bold text-emerald-400 mb-1">
              {((modelMetrics?.recall || 0.87) * 100).toFixed(1)}%
            </div>
            <p className="text-sm text-slate-400">Recall</p>
          </div>
          <div className="text-center">
            <div className="text-4xl font-bold text-amber-400 mb-1">
              {((modelMetrics?.f1_score || 0.89) * 100).toFixed(1)}%
            </div>
            <p className="text-sm text-slate-400">F1 Score</p>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}

export default Dashboard;
