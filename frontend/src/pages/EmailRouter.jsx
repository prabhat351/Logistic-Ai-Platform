import React, { useState } from 'react';
import { motion } from 'framer-motion';
import {
  Mail,
  Send,
  AlertTriangle,
  CheckCircle,
  Clock,
  Tag,
  ArrowRight,
  Inbox,
  Filter
} from 'lucide-react';
import { routeEmail } from '../services/api';

const urgencyColors = {
  critical: 'bg-rose-500/20 text-rose-400 border-rose-500/30',
  high: 'bg-amber-500/20 text-amber-400 border-amber-500/30',
  medium: 'bg-cyan-500/20 text-cyan-400 border-cyan-500/30',
  low: 'bg-slate-500/20 text-slate-400 border-slate-500/30'
};

const categoryIcons = {
  urgent_load: '🚨',
  rate_inquiry: '💰',
  tracking_update: '📍',
  complaint: '⚠️',
  documentation: '📄',
  general: '📬'
};

function EmailCard({ email, result }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass rounded-xl p-5"
    >
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-violet-500/20 to-purple-500/20 flex items-center justify-center border border-violet-500/30">
            <Mail className="w-5 h-5 text-violet-400" />
          </div>
          <div>
            <h3 className="font-medium text-white">{email.subject}</h3>
            <p className="text-sm text-slate-400">From: {email.sender}</p>
          </div>
        </div>
        {result && (
          <div className={`px-3 py-1 rounded-full text-xs font-medium border ${urgencyColors[result.urgency]}`}>
            {result.urgency}
          </div>
        )}
      </div>

      <p className="text-sm text-slate-400 mb-4 line-clamp-2">{email.body}</p>

      {result && (
        <div className="bg-white/5 rounded-lg p-4 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-sm text-slate-400">Classification</span>
            <div className="flex items-center gap-2">
              <span className="text-lg">{categoryIcons[result.classification?.category]}</span>
              <span className="text-sm font-medium text-white capitalize">
                {result.classification?.category?.replace('_', ' ')}
              </span>
            </div>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-sm text-slate-400">Assigned Queue</span>
            <span className="text-sm font-medium text-cyan-400">{result.assigned_queue}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-sm text-slate-400">Confidence</span>
            <span className="text-sm font-medium text-white">{(result.confidence * 100).toFixed(1)}%</span>
          </div>
          {result.requires_review && (
            <div className="flex items-center gap-2 text-amber-400 text-sm">
              <AlertTriangle className="w-4 h-4" />
              Requires human review
            </div>
          )}
        </div>
      )}
    </motion.div>
  );
}

function EmailRouter() {
  const [formData, setFormData] = useState({
    email_id: '',
    subject: '',
    body: '',
    sender: ''
  });
  const [isLoading, setIsLoading] = useState(false);
  const [results, setResults] = useState([]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);

    const emailData = {
      ...formData,
      email_id: `EMAIL-${Date.now()}`
    };

    try {
      const response = await routeEmail(emailData);
      setResults([{ email: emailData, result: response.data }, ...results]);
      setFormData({ email_id: '', subject: '', body: '', sender: '' });
    } catch (error) {
      console.error('Email routing failed:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const sampleEmails = [
    {
      subject: 'URGENT: Need truck for hot load LA to Chicago',
      sender: 'dispatch@acmelogistics.com',
      body: 'We have an emergency shipment that needs to go out ASAP. 45,000 lbs of perishable goods. Need pickup today by 4 PM. Rate negotiable. Please respond immediately.'
    },
    {
      subject: 'Rate quote request for weekly lanes',
      sender: 'procurement@retailco.com',
      body: 'Hi, we are looking for rate quotes for our weekly shipping lanes from Dallas to Atlanta and Houston to Miami. Expected volume is 15-20 loads per week. Please send your best rates.'
    },
    {
      subject: 'Where is my shipment? Order #12345',
      sender: 'customer@business.com',
      body: 'I placed an order last week and the tracking shows it should have arrived yesterday. Can you please provide an update on the current location and expected delivery time?'
    }
  ];

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="space-y-6"
    >
      {/* Header */}
      <div>
        <h1 className="font-display font-bold text-2xl text-white">AI Email Router</h1>
        <p className="text-slate-400">Intelligent email classification and routing with urgency detection</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Email Form */}
        <div className="glass rounded-2xl p-6">
          <h2 className="font-display font-semibold text-lg text-white mb-6">Test Email Classification</h2>
          
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">Sender Email</label>
              <input
                type="email"
                required
                value={formData.sender}
                onChange={(e) => setFormData({ ...formData, sender: e.target.value })}
                className="w-full"
                placeholder="sender@company.com"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">Subject</label>
              <input
                type="text"
                required
                value={formData.subject}
                onChange={(e) => setFormData({ ...formData, subject: e.target.value })}
                className="w-full"
                placeholder="Email subject line"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">Email Body</label>
              <textarea
                required
                rows={6}
                value={formData.body}
                onChange={(e) => setFormData({ ...formData, body: e.target.value })}
                className="w-full resize-none"
                placeholder="Enter email content..."
              />
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="btn btn-primary w-full py-3"
            >
              {isLoading ? (
                <>
                  <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  Classifying...
                </>
              ) : (
                <>
                  <Send className="w-5 h-5" />
                  Route Email
                </>
              )}
            </button>
          </form>

          {/* Sample Emails */}
          <div className="mt-6 pt-6 border-t border-white/10">
            <p className="text-sm text-slate-400 mb-3">Try sample emails:</p>
            <div className="space-y-2">
              {sampleEmails.map((email, index) => (
                <button
                  key={index}
                  onClick={() => setFormData({
                    ...formData,
                    subject: email.subject,
                    sender: email.sender,
                    body: email.body
                  })}
                  className="w-full text-left p-3 rounded-lg bg-white/5 hover:bg-white/10 transition-colors"
                >
                  <p className="text-sm font-medium text-white truncate">{email.subject}</p>
                  <p className="text-xs text-slate-400">{email.sender}</p>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Results */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-display font-semibold text-lg text-white">Classification Results</h2>
            {results.length > 0 && (
              <span className="text-sm text-slate-400">{results.length} processed</span>
            )}
          </div>

          {results.length === 0 ? (
            <div className="glass rounded-2xl p-8 text-center">
              <Inbox className="w-12 h-12 text-slate-500 mx-auto mb-4" />
              <p className="text-slate-400">No emails processed yet</p>
              <p className="text-sm text-slate-500">Submit an email to see AI classification</p>
            </div>
          ) : (
            <div className="space-y-4">
              {results.map((item, index) => (
                <EmailCard key={index} email={item.email} result={item.result} />
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Classification Categories */}
      <div className="glass rounded-2xl p-6">
        <h2 className="font-display font-semibold text-lg text-white mb-4">Classification Categories</h2>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
          {Object.entries(categoryIcons).map(([category, icon]) => (
            <div key={category} className="bg-white/5 rounded-xl p-4 text-center">
              <span className="text-2xl mb-2 block">{icon}</span>
              <p className="text-sm text-slate-300 capitalize">{category.replace('_', ' ')}</p>
            </div>
          ))}
        </div>
      </div>
    </motion.div>
  );
}

export default EmailRouter;
