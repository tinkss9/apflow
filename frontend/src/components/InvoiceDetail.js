import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, CheckCircle, XCircle, FileText, AlertCircle } from 'lucide-react';
import api from '../api';

export default function InvoiceDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [invoice, setInvoice] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);

  useEffect(() => {
    fetchInvoice();
  }, [id]);

  const fetchInvoice = async () => {
    try {
      const res = await api.get(`/invoices/${id}`);
      setInvoice(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleApprove = async () => {
    setActionLoading(true);
    try {
      await api.post(`/invoices/${id}/approve`);
      fetchInvoice();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to approve');
    } finally {
      setActionLoading(false);
    }
  };

  const handleReject = async () => {
    setActionLoading(true);
    try {
      await api.post(`/invoices/${id}/reject`, { reason: 'Rejected from UI' });
      fetchInvoice();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to reject');
    } finally {
      setActionLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  if (!invoice) {
    return (
      <div className="text-center py-12">
        <AlertCircle className="w-12 h-12 text-red-400 mx-auto mb-4" />
        <h2 className="text-lg font-medium text-slate-900">Invoice not found</h2>
        <button onClick={() => navigate('/invoices')} className="mt-4 text-indigo-600 hover:text-indigo-700">
          Back to invoices
        </button>
      </div>
    );
  }

  return (
    <div>
      <button onClick={() => navigate('/invoices')} className="flex items-center gap-2 text-slate-500 hover:text-slate-900 mb-6">
        <ArrowLeft className="w-4 h-4" /> Back to invoices
      </button>

      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            {invoice.invoice_number || 'Untitled Invoice'}
          </h1>
          <p className="text-slate-500">{invoice.vendor_name || 'Unknown vendor'}</p>
        </div>
        <div className="flex gap-3">
          {invoice.status === 'pending_review' && (
            <>
              <button
                onClick={handleReject}
                disabled={actionLoading}
                className="flex items-center gap-2 px-4 py-2 border border-red-300 text-red-700 rounded-lg hover:bg-red-50 disabled:opacity-50"
              >
                <XCircle className="w-4 h-4" /> Reject
              </button>
              <button
                onClick={handleApprove}
                disabled={actionLoading}
                className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50"
              >
                <CheckCircle className="w-4 h-4" /> Approve
              </button>
            </>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <h2 className="text-lg font-semibold text-slate-900 mb-4">Invoice Details</h2>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-xs font-medium text-slate-500 uppercase">Invoice Number</label>
                <p className="text-sm text-slate-900 mt-1">{invoice.invoice_number || '-'}</p>
              </div>
              <div>
                <label className="text-xs font-medium text-slate-500 uppercase">PO Number</label>
                <p className="text-sm text-slate-900 mt-1">{invoice.po_number || '-'}</p>
              </div>
              <div>
                <label className="text-xs font-medium text-slate-500 uppercase">Invoice Date</label>
                <p className="text-sm text-slate-900 mt-1">{invoice.invoice_date || '-'}</p>
              </div>
              <div>
                <label className="text-xs font-medium text-slate-500 uppercase">Due Date</label>
                <p className="text-sm text-slate-900 mt-1">{invoice.due_date || '-'}</p>
              </div>
              <div>
                <label className="text-xs font-medium text-slate-500 uppercase">Vendor</label>
                <p className="text-sm text-slate-900 mt-1">{invoice.vendor_name || '-'}</p>
              </div>
              <div>
                <label className="text-xs font-medium text-slate-500 uppercase">Vendor Tax ID</label>
                <p className="text-sm text-slate-900 mt-1">{invoice.vendor_tax_id || '-'}</p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <h2 className="text-lg font-semibold text-slate-900 mb-4">Amounts</h2>
            <div className="grid grid-cols-3 gap-4">
              <div className="p-4 bg-slate-50 rounded-lg">
                <div className="text-xs text-slate-500 uppercase">Subtotal</div>
                <div className="text-lg font-semibold text-slate-900">{invoice.subtotal ? `$${invoice.subtotal}` : '-'}</div>
              </div>
              <div className="p-4 bg-slate-50 rounded-lg">
                <div className="text-xs text-slate-500 uppercase">Tax</div>
                <div className="text-lg font-semibold text-slate-900">{invoice.tax_amount ? `$${invoice.tax_amount}` : '-'}</div>
              </div>
              <div className="p-4 bg-indigo-50 rounded-lg">
                <div className="text-xs text-indigo-600 uppercase">Total</div>
                <div className="text-lg font-semibold text-indigo-900">{invoice.total_amount ? `$${invoice.total_amount}` : '-'}</div>
              </div>
            </div>
          </div>

          {invoice.line_items?.length > 0 && (
            <div className="bg-white rounded-xl border border-slate-200 p-6">
              <h2 className="text-lg font-semibold text-slate-900 mb-4">Line Items</h2>
              <table className="w-full">
                <thead>
                  <tr className="text-left text-xs font-semibold text-slate-500 uppercase">
                    <th className="pb-3">#</th>
                    <th className="pb-3">Description</th>
                    <th className="pb-3 text-right">Qty</th>
                    <th className="pb-3 text-right">Unit Price</th>
                    <th className="pb-3 text-right">Total</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {invoice.line_items.map((item) => (
                    <tr key={item.id}>
                      <td className="py-2 text-sm text-slate-500">{item.line_number}</td>
                      <td className="py-2 text-sm text-slate-900">{item.description || '-'}</td>
                      <td className="py-2 text-sm text-slate-900 text-right">{item.quantity || '-'}</td>
                      <td className="py-2 text-sm text-slate-900 text-right">{item.unit_price ? `$${item.unit_price}` : '-'}</td>
                      <td className="py-2 text-sm text-slate-900 text-right font-medium">{item.total_price ? `$${item.total_price}` : '-'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <h2 className="text-lg font-semibold text-slate-900 mb-4">AI Extraction</h2>
            <div className="space-y-3">
              <div>
                <div className="text-xs text-slate-500 uppercase">Confidence Score</div>
                <div className="flex items-center gap-2 mt-1">
                  <div className="flex-1 h-2 bg-slate-200 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-green-500 rounded-full"
                      style={{ width: `${(invoice.ai_confidence || 0) * 100}%` }}
                    />
                  </div>
                  <span className="text-sm font-medium text-slate-900">
                    {invoice.ai_confidence ? `${Math.round(invoice.ai_confidence * 100)}%` : '-'}
                  </span>
                </div>
              </div>
              <div>
                <div className="text-xs text-slate-500 uppercase">Provider</div>
                <p className="text-sm text-slate-900 mt-1">
                  {invoice.ai_suggestions?.extraction_provider || 'Unknown'}
                </p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <h2 className="text-lg font-semibold text-slate-900 mb-4">Documents</h2>
            <div className="space-y-2">
              {invoice.documents?.map((doc) => (
                <div key={doc.id} className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg">
                  <FileText className="w-5 h-5 text-slate-400" />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-slate-900 truncate">{doc.file_name}</p>
                    <p className="text-xs text-slate-500">{doc.processing_status}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <h2 className="text-lg font-semibold text-slate-900 mb-4">GL Coding</h2>
            <div className="space-y-3">
              <div>
                <div className="text-xs text-slate-500 uppercase">GL Account</div>
                <p className="text-sm text-slate-900 mt-1">{invoice.gl_account || 'Not assigned'}</p>
              </div>
              <div>
                <div className="text-xs text-slate-500 uppercase">Cost Center</div>
                <p className="text-sm text-slate-900 mt-1">{invoice.cost_center || 'Not assigned'}</p>
              </div>
              <div>
                <div className="text-xs text-slate-500 uppercase">Department</div>
                <p className="text-sm text-slate-900 mt-1">{invoice.department || 'Not assigned'}</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
