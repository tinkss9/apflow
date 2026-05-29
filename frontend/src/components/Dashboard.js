import React, { useEffect, useState } from 'react';
import { FileText, CheckCircle, AlertTriangle, Clock, TrendingUp, Zap } from 'lucide-react';
import api from '../api';

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [recent, setRecent] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [statsRes, invoicesRes] = await Promise.all([
        api.get('/invoices/stats/dashboard'),
        api.get('/invoices?limit=5'),
      ]);
      setStats(statsRes.data);
      setRecent(invoicesRes.data.items);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const statCards = [
    { label: 'Total Invoices', value: stats?.total_invoices || 0, icon: FileText, color: 'bg-blue-50 text-blue-600' },
    { label: 'Touchless Rate', value: `${Math.round((stats?.touchless_rate || 0) * 100)}%`, icon: Zap, color: 'bg-green-50 text-green-600' },
    { label: 'Approved Amount', value: `$${(stats?.total_approved_amount || 0).toLocaleString()}`, icon: TrendingUp, color: 'bg-indigo-50 text-indigo-600' },
    { label: 'Pending Review', value: stats?.by_status?.pending_review || 0, icon: Clock, color: 'bg-amber-50 text-amber-600' },
  ];

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-slate-900">Dashboard</h1>
        <p className="text-slate-500">Overview of your AP automation performance</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {statCards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="bg-white rounded-xl border border-slate-200 p-6">
              <div className="flex items-center justify-between mb-4">
                <div className={`p-2 rounded-lg ${card.color}`}>
                  <Icon className="w-5 h-5" />
                </div>
              </div>
              <div className="text-2xl font-bold text-slate-900">{card.value}</div>
              <div className="text-sm text-slate-500">{card.label}</div>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-6">
          <h2 className="text-lg font-semibold text-slate-900 mb-4">Status Breakdown</h2>
          <div className="space-y-3">
            {stats?.by_status && Object.entries(stats.by_status).map(([status, count]) => (
              <div key={status} className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className={`w-2 h-2 rounded-full ${
                    status === 'approved' ? 'bg-green-500' :
                    status === 'pending_review' ? 'bg-amber-500' :
                    status === 'rejected' ? 'bg-red-500' :
                    'bg-slate-400'
                  }`} />
                  <span className="text-sm text-slate-700 capitalize">{status.replace('_', ' ')}</span>
                </div>
                <span className="text-sm font-medium text-slate-900">{count}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-6">
          <h2 className="text-lg font-semibold text-slate-900 mb-4">Recent Invoices</h2>
          <div className="space-y-3">
            {recent.length === 0 ? (
              <p className="text-slate-400 text-sm">No invoices yet. <a href="/upload" className="text-indigo-600">Upload your first invoice</a>.</p>
            ) : (
              recent.map((inv) => (
                <div key={inv.id} className="flex items-center justify-between py-2 border-b border-slate-100 last:border-0">
                  <div>
                    <div className="text-sm font-medium text-slate-900">{inv.invoice_number || 'Untitled'}</div>
                    <div className="text-xs text-slate-500">{inv.vendor_name || 'Unknown vendor'}</div>
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-medium text-slate-900">{inv.total_amount ? `$${inv.total_amount}` : '-'}</div>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${
                      inv.status === 'approved' ? 'bg-green-100 text-green-700' :
                      inv.status === 'pending_review' ? 'bg-amber-100 text-amber-700' :
                      'bg-slate-100 text-slate-600'
                    }`}>
                      {inv.status.replace('_', ' ')}
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
