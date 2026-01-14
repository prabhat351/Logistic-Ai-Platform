import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, NavLink, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LayoutDashboard,
  Users,
  Mail,
  Truck,
  Receipt,
  MessageSquare,
  Settings,
  Shield,
  Activity,
  Menu,
  X,
  ChevronRight,
  Zap,
  Bell,
  CreditCard  // Added for Corpay
} from 'lucide-react';

import Dashboard from './pages/Dashboard';
import Onboarding from './pages/Onboarding';
import EmailRouter from './pages/EmailRouter';
import Tracking from './pages/Tracking';
import Billing from './pages/Billing';
import ReviewQueue from './pages/ReviewQueue';
import SettingsPage from './pages/Settings';
import AuditLogs from './pages/AuditLogs';
import CorpayDashboard from './pages/CorpayDashboard';  // Corpay Integration
import ChatInterface from './components/ChatInterface';
import { getHealth, getConfigStatus } from './services/api';

const navItems = [
  { path: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { path: '/onboarding', icon: Users, label: 'Partner Onboarding' },
  { path: '/email', icon: Mail, label: 'Email Router' },
  { path: '/tracking', icon: Truck, label: 'Predictive Tracking' },
  { path: '/billing', icon: Receipt, label: 'Billing' },
  { path: '/corpay', icon: CreditCard, label: 'Corpay Fleet', badge: 'NEW' },  // Corpay Navigation
  { path: '/review', icon: Shield, label: 'Review Queue' },
  { path: '/audit', icon: Activity, label: 'Audit Logs' },
  { path: '/settings', icon: Settings, label: 'Settings' },
];

function Sidebar({ isOpen, setIsOpen }) {
  const location = useLocation();

  return (
    <>
      {/* Mobile overlay */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/50 z-40 lg:hidden"
            onClick={() => setIsOpen(false)}
          />
        )}
      </AnimatePresence>

      {/* Sidebar */}
      <motion.aside
        initial={false}
        animate={{ x: isOpen ? 0 : -280 }}
        className={`fixed top-0 left-0 h-full w-[280px] glass z-50 lg:!translate-x-0 lg:static`}
      >
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="p-6 border-b border-white/10">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center glow-cyan">
                <Zap className="w-5 h-5 text-white" />
              </div>
              <div>
                <h1 className="font-display font-bold text-lg text-white">LogisticsAI</h1>
                <p className="text-xs text-slate-400">Enterprise Platform</p>
              </div>
            </div>
          </div>

          {/* Navigation */}
          <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
            {navItems.map((item) => {
              const isActive = location.pathname === item.path;
              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  onClick={() => setIsOpen(false)}
                  className={`flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200 group ${
                    isActive
                      ? 'bg-gradient-to-r from-cyan-500/20 to-blue-500/20 text-cyan-400 border border-cyan-500/30'
                      : 'text-slate-400 hover:text-white hover:bg-white/5'
                  }`}
                >
                  <item.icon className={`w-5 h-5 ${isActive ? 'text-cyan-400' : 'group-hover:text-cyan-400'}`} />
                  <span className="font-medium">{item.label}</span>
                  {item.badge && (
                    <span className="ml-auto px-2 py-0.5 text-xs font-bold bg-gradient-to-r from-purple-500 to-pink-500 text-white rounded-full">
                      {item.badge}
                    </span>
                  )}
                  {isActive && !item.badge && <ChevronRight className="w-4 h-4 ml-auto" />}
                </NavLink>
              );
            })}
          </nav>

          {/* System Status */}
          <div className="p-4 border-t border-white/10">
            <div className="glass-light rounded-xl p-4">
              <div className="flex items-center gap-2 mb-2">
                <div className="status-dot active" />
                <span className="text-sm font-medium text-emerald-400">System Online</span>
              </div>
              <p className="text-xs text-slate-400">All agents operational</p>
            </div>
          </div>
        </div>
      </motion.aside>
    </>
  );
}

function Header({ setIsSidebarOpen, systemStatus }) {
  return (
    <header className="glass sticky top-0 z-30 px-4 lg:px-6 py-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <button
            onClick={() => setIsSidebarOpen(true)}
            className="lg:hidden p-2 rounded-lg hover:bg-white/10 transition-colors"
          >
            <Menu className="w-6 h-6" />
          </button>
          <div>
            <h2 className="font-display font-semibold text-lg text-white">AI Operations Center</h2>
            <p className="text-sm text-slate-400">Manage your logistics with intelligent automation</p>
          </div>
        </div>

        <div className="flex items-center gap-4">
          {/* Status Indicator */}
          <div className="hidden md:flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-500/10 border border-emerald-500/30">
            <div className="status-dot active" />
            <span className="text-sm font-medium text-emerald-400">
              {systemStatus?.status === 'healthy' ? 'All Systems Operational' : 'Checking...'}
            </span>
          </div>

          {/* Corpay Status Badge */}
          {systemStatus?.corpay_status?.initialized && (
            <div className="hidden lg:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-purple-500/10 border border-purple-500/30">
              <CreditCard className="w-4 h-4 text-purple-400" />
              <span className="text-xs font-medium text-purple-400">Corpay Active</span>
            </div>
          )}

          {/* Notifications */}
          <button className="relative p-2 rounded-lg hover:bg-white/10 transition-colors">
            <Bell className="w-5 h-5 text-slate-400" />
            <span className="absolute top-1 right-1 w-2 h-2 bg-cyan-500 rounded-full" />
          </button>

          {/* User Avatar */}
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-violet-500 to-purple-600 flex items-center justify-center">
            <span className="text-sm font-bold text-white">AD</span>
          </div>
        </div>
      </div>
    </header>
  );
}

function App() {
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [systemStatus, setSystemStatus] = useState(null);
  const [isChatOpen, setIsChatOpen] = useState(false);

  useEffect(() => {
    const checkHealth = async () => {
      try {
        const response = await getHealth();
        setSystemStatus(response.data);
      } catch (error) {
        setSystemStatus({ status: 'error' });
      }
    };

    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <Router>
      <div className="min-h-screen flex">
        <Sidebar isOpen={isSidebarOpen} setIsOpen={setIsSidebarOpen} />
        
        <div className="flex-1 flex flex-col min-h-screen">
          <Header setIsSidebarOpen={setIsSidebarOpen} systemStatus={systemStatus} />
          
          <main className="flex-1 p-4 lg:p-6 overflow-auto">
            <AnimatePresence mode="wait">
              <Routes>
                <Route path="/" element={<Dashboard />} />
                <Route path="/onboarding" element={<Onboarding />} />
                <Route path="/email" element={<EmailRouter />} />
                <Route path="/tracking" element={<Tracking />} />
                <Route path="/billing" element={<Billing />} />
                <Route path="/corpay" element={<CorpayDashboard />} />  {/* Corpay Route */}
                <Route path="/review" element={<ReviewQueue />} />
                <Route path="/audit" element={<AuditLogs />} />
                <Route path="/settings" element={<SettingsPage />} />
              </Routes>
            </AnimatePresence>
          </main>
        </div>

        {/* Floating Chat Button */}
        <motion.button
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          onClick={() => setIsChatOpen(true)}
          className="fixed bottom-6 right-6 w-14 h-14 rounded-full bg-gradient-to-r from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg glow-cyan z-40"
        >
          <MessageSquare className="w-6 h-6 text-white" />
        </motion.button>

        {/* Chat Interface */}
        <ChatInterface isOpen={isChatOpen} onClose={() => setIsChatOpen(false)} />
      </div>
    </Router>
  );
}

export default App;