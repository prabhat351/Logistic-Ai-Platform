import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Settings, Key, Shield, Sliders, Save, AlertTriangle, CheckCircle } from 'lucide-react';
import { getConfigStatus, updateConfig, getSafetyThresholds, updateSafetyThresholds } from '../services/api';

function SettingsPage() {
  const [config, setConfig] = useState({
    azure_endpoint: '',
    azure_api_key: '',
    model_name: 'gpt-4.1'
  });
  const [thresholds, setThresholds] = useState({
    confidence_threshold: 0.75,
    max_auto_approve_amount: 1000,
    auto_action_enabled: false,
    fail_mode: 'close'
  });
  const [loading, setLoading] = useState(false);
  const [saved, setSaved] = useState(false);
  const [configStatus, setConfigStatus] = useState(null);

  useEffect(() => {
    const fetchConfig = async () => {
      try {
        const [statusRes, thresholdsRes] = await Promise.all([
          getConfigStatus(),
          getSafetyThresholds()
        ]);
        setConfigStatus(statusRes.data);
        setThresholds(thresholdsRes.data);
      } catch (error) {
        console.error('Failed to fetch config:', error);
      }
    };
    fetchConfig();
  }, []);

  const handleSaveConfig = async () => {
    setLoading(true);
    try {
      await updateConfig(config);
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (error) {
      console.error('Failed to save config:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveThresholds = async () => {
    setLoading(true);
    try {
      await updateSafetyThresholds(thresholds);
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (error) {
      console.error('Failed to save thresholds:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-6">
      <div>
        <h1 className="font-display font-bold text-2xl text-white">Settings</h1>
        <p className="text-slate-400">Configure AI models and safety parameters</p>
      </div>

      {saved && (
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-center gap-2 p-4 bg-emerald-500/20 border border-emerald-500/30 rounded-xl text-emerald-400"
        >
          <CheckCircle className="w-5 h-5" />
          Settings saved successfully
        </motion.div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Azure OpenAI Configuration */}
        <div className="glass rounded-2xl p-6">
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500/20 to-blue-500/20 flex items-center justify-center border border-cyan-500/30">
              <Key className="w-5 h-5 text-cyan-400" />
            </div>
            <div>
              <h2 className="font-display font-semibold text-lg text-white">Azure OpenAI</h2>
              <p className="text-sm text-slate-400">
                {configStatus?.azure_configured ? (
                  <span className="text-emerald-400">✓ Configured</span>
                ) : (
                  <span className="text-amber-400">Not configured</span>
                )}
              </p>
            </div>
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">Azure Endpoint URL</label>
              <input
                type="url"
                value={config.azure_endpoint}
                onChange={(e) => setConfig({ ...config, azure_endpoint: e.target.value })}
                className="w-full"
                placeholder="https://your-resource.openai.azure.com/"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">API Key</label>
              <input
                type="password"
                value={config.azure_api_key}
                onChange={(e) => setConfig({ ...config, azure_api_key: e.target.value })}
                className="w-full"
                placeholder="Enter your Azure OpenAI API key"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">Model Name</label>
              <input
                type="text"
                value={config.model_name}
                onChange={(e) => setConfig({ ...config, model_name: e.target.value })}
                className="w-full"
                placeholder="gpt-4.1"
              />
            </div>
            <button onClick={handleSaveConfig} disabled={loading} className="btn btn-primary w-full">
              <Save className="w-4 h-4" />
              Save Configuration
            </button>
          </div>
        </div>

        {/* Safety Thresholds */}
        <div className="glass rounded-2xl p-6">
          <div className="flex items-center gap-3 mb-6">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-rose-500/20 to-orange-500/20 flex items-center justify-center border border-rose-500/30">
              <Shield className="w-5 h-5 text-rose-400" />
            </div>
            <div>
              <h2 className="font-display font-semibold text-lg text-white">Safety Guardrails</h2>
              <p className="text-sm text-slate-400">Configure AI safety parameters</p>
            </div>
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Confidence Threshold: {(thresholds.confidence_threshold * 100).toFixed(0)}%
              </label>
              <input
                type="range"
                min="0"
                max="100"
                value={thresholds.confidence_threshold * 100}
                onChange={(e) => setThresholds({ ...thresholds, confidence_threshold: e.target.value / 100 })}
                className="w-full h-2 bg-slate-700 rounded-lg appearance-none cursor-pointer"
              />
              <p className="text-xs text-slate-500 mt-1">Actions below this threshold require human review</p>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">Max Auto-Approve Amount ($)</label>
              <input
                type="number"
                value={thresholds.max_auto_approve_amount}
                onChange={(e) => setThresholds({ ...thresholds, max_auto_approve_amount: parseFloat(e.target.value) })}
                className="w-full"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">Fail Mode</label>
              <select
                value={thresholds.fail_mode}
                onChange={(e) => setThresholds({ ...thresholds, fail_mode: e.target.value })}
                className="w-full"
              >
                <option value="close">Fail-Close (Stop on error)</option>
                <option value="open">Fail-Open (Continue with defaults)</option>
              </select>
            </div>

            <div className="flex items-center justify-between p-3 bg-white/5 rounded-lg">
              <div>
                <p className="text-sm font-medium text-white">Auto-Action Enabled</p>
                <p className="text-xs text-slate-400">Allow AI to take actions without approval</p>
              </div>
              <button
                onClick={() => setThresholds({ ...thresholds, auto_action_enabled: !thresholds.auto_action_enabled })}
                className={`w-12 h-6 rounded-full transition-colors ${
                  thresholds.auto_action_enabled ? 'bg-cyan-500' : 'bg-slate-600'
                }`}
              >
                <div className={`w-5 h-5 rounded-full bg-white transition-transform ${
                  thresholds.auto_action_enabled ? 'translate-x-6' : 'translate-x-0.5'
                }`} />
              </button>
            </div>

            <button onClick={handleSaveThresholds} disabled={loading} className="btn btn-primary w-full">
              <Save className="w-4 h-4" />
              Save Thresholds
            </button>
          </div>
        </div>
      </div>

      {/* Warning */}
      <div className="flex items-start gap-3 p-4 bg-amber-500/10 border border-amber-500/30 rounded-xl">
        <AlertTriangle className="w-5 h-5 text-amber-400 flex-shrink-0 mt-0.5" />
        <div>
          <p className="text-sm font-medium text-amber-400">Security Notice</p>
          <p className="text-sm text-slate-300">
            All configuration changes are logged to the audit trail. PII masking and guardrails are always active to protect sensitive data.
          </p>
        </div>
      </div>
    </motion.div>
  );
}

export default SettingsPage;
