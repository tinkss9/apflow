import React, { useEffect, useState } from 'react';
import { Plus, Trash2, Edit3, Save, X, GitBranch } from 'lucide-react';
import api from '../api';

export default function Workflows() {
  const [workflows, setWorkflows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({ name: '', description: '', conditions: {}, steps: [] });

  useEffect(() => {
    fetchWorkflows();
  }, []);

  const fetchWorkflows = async () => {
    try {
      const res = await api.get('/workflows');
      setWorkflows(res.data.items);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async () => {
    try {
      await api.post('/workflows', form);
      setEditing(null);
      setForm({ name: '', description: '', conditions: {}, steps: [] });
      fetchWorkflows();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to create workflow');
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this workflow rule?')) return;
    try {
      await api.delete(`/workflows/${id}`);
      fetchWorkflows();
    } catch (err) {
      alert('Failed to delete');
    }
  };

  const addStep = () => {
    setForm({
      ...form,
      steps: [...form.steps, { step: form.steps.length + 1, role: 'ap_manager', auto_approve_below: 0 }],
    });
  };

  const updateStep = (idx, field, value) => {
    const steps = [...form.steps];
    steps[idx][field] = field === 'auto_approve_below' ? Number(value) : value;
    setForm({ ...form, steps });
  };

  const removeStep = (idx) => {
    setForm({ ...form, steps: form.steps.filter((_, i) => i !== idx) });
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Workflow Rules</h1>
          <p className="text-slate-500">No-code automation for invoice approvals</p>
        </div>
        <button
          onClick={() => setEditing('new')}
          className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700 transition-colors"
        >
          <Plus className="w-4 h-4" /> New Rule
        </button>
      </div>

      {editing === 'new' && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-slate-900">Create Workflow Rule</h2>
            <button onClick={() => setEditing(null)} className="text-slate-400 hover:text-slate-600">
              <X className="w-5 h-5" />
            </button>
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Rule Name</label>
              <input
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500"
                placeholder="e.g., High Value Approval"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Description</label>
              <input
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500"
                placeholder="Describe when this rule applies"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Conditions (JSON)</label>
              <textarea
                value={JSON.stringify(form.conditions, null, 2)}
                onChange={(e) => {
                  try { setForm({ ...form, conditions: JSON.parse(e.target.value) }); } catch {}
                }}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 font-mono text-sm"
                rows={3}
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-2">
                <label className="block text-sm font-medium text-slate-700">Approval Steps</label>
                <button onClick={addStep} className="text-sm text-indigo-600 hover:text-indigo-700">+ Add Step</button>
              </div>
              <div className="space-y-2">
                {form.steps.map((step, idx) => (
                  <div key={idx} className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
                    <span className="text-xs font-medium text-slate-500 w-12">Step {idx + 1}</span>
                    <select
                      value={step.role}
                      onChange={(e) => updateStep(idx, 'role', e.target.value)}
                      className="px-2 py-1 border border-slate-300 rounded text-sm"
                    >
                      <option value="ap_manager">AP Manager</option>
                      <option value="cfo">CFO</option>
                      <option value="department_head">Department Head</option>
                      <option value="admin">Admin</option>
                    </select>
                    <input
                      type="number"
                      value={step.auto_approve_below}
                      onChange={(e) => updateStep(idx, 'auto_approve_below', e.target.value)}
                      placeholder="Auto-approve below $"
                      className="px-2 py-1 border border-slate-300 rounded text-sm w-32"
                    />
                    <button onClick={() => removeStep(idx)} className="text-red-400 hover:text-red-600 ml-auto">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <button
              onClick={handleCreate}
              className="flex items-center gap-2 bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700 transition-colors"
            >
              <Save className="w-4 h-4" /> Save Rule
            </button>
          </div>
        </div>
      )}

      <div className="space-y-4">
        {workflows.map((wf) => (
          <div key={wf.id} className="bg-white rounded-xl border border-slate-200 p-6">
            <div className="flex items-start justify-between">
              <div className="flex items-start gap-4">
                <div className="p-2 bg-indigo-50 rounded-lg">
                  <GitBranch className="w-5 h-5 text-indigo-600" />
                </div>
                <div>
                  <h3 className="text-lg font-semibold text-slate-900">{wf.name}</h3>
                  <p className="text-sm text-slate-500">{wf.description}</p>
                  <div className="flex items-center gap-4 mt-2">
                    <span className={`text-xs px-2 py-0.5 rounded-full ${wf.is_active ? 'bg-green-100 text-green-700' : 'bg-slate-100 text-slate-600'}`}>
                      {wf.is_active ? 'Active' : 'Inactive'}
                    </span>
                    <span className="text-xs text-slate-400">Priority: {wf.priority}</span>
                    <span className="text-xs text-slate-400">{wf.steps?.length || 0} step(s)</span>
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <button className="p-2 text-slate-400 hover:text-indigo-600 transition-colors">
                  <Edit3 className="w-4 h-4" />
                </button>
                <button
                  onClick={() => handleDelete(wf.id)}
                  className="p-2 text-slate-400 hover:text-red-600 transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>
        ))}

        {workflows.length === 0 && (
          <div className="text-center py-12 bg-white rounded-xl border border-slate-200">
            <GitBranch className="w-12 h-12 text-slate-300 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-slate-900">No workflow rules yet</h3>
            <p className="text-slate-500 mt-1">Create your first rule to automate invoice approvals</p>
          </div>
        )}
      </div>
    </div>
  );
}
