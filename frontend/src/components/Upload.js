import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { UploadCloud, File, X, Loader2, CheckCircle, AlertTriangle } from 'lucide-react';
import api from '../api';

export default function Upload() {
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [results, setResults] = useState([]);

  const onDrop = useCallback((acceptedFiles) => {
    setFiles((prev) => [...prev, ...acceptedFiles.map(f => ({ file: f, id: Math.random().toString(36).slice(2) }))]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'image/*': ['.png', '.jpg', '.jpeg', '.tiff'],
    },
    multiple: true,
  });

  const removeFile = (id) => {
    setFiles(files.filter(f => f.id !== id));
  };

  const handleUpload = async () => {
    if (files.length === 0) return;
    setUploading(true);
    setResults([]);

    const formData = new FormData();
    files.forEach(({ file }) => formData.append('files', file));

    try {
      const res = await api.post('/upload/batch', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setResults(res.data.results);
      setFiles([]);
    } catch (err) {
      alert(err.response?.data?.detail || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Upload Invoices</h1>
        <p className="text-slate-500">Drag and drop PDF or image files. Our AI will extract data in seconds.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div>
          <div
            {...getRootProps()}
            className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
              isDragActive ? 'border-indigo-500 bg-indigo-50' : 'border-slate-300 hover:border-slate-400'
            }`}
          >
            <input {...getInputProps()} />
            <UploadCloud className="w-12 h-12 text-slate-400 mx-auto mb-4" />
            {isDragActive ? (
              <p className="text-indigo-600 font-medium">Drop files here...</p>
            ) : (
              <>
                <p className="text-slate-900 font-medium">Drag & drop files here</p>
                <p className="text-slate-500 text-sm mt-1">or click to browse</p>
                <p className="text-slate-400 text-xs mt-2">PDF, PNG, JPG, TIFF up to 50MB</p>
              </>
            )}
          </div>

          {files.length > 0 && (
            <div className="mt-4 bg-white rounded-xl border border-slate-200 p-4">
              <div className="flex items-center justify-between mb-3">
                <span className="text-sm font-medium text-slate-900">{files.length} file(s) selected</span>
                <button onClick={() => setFiles([])} className="text-xs text-red-600 hover:text-red-700">Clear all</button>
              </div>
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {files.map(({ file, id }) => (
                  <div key={id} className="flex items-center gap-3 p-2 bg-slate-50 rounded-lg">
                    <File className="w-4 h-4 text-slate-400" />
                    <span className="text-sm text-slate-700 flex-1 truncate">{file.name}</span>
                    <span className="text-xs text-slate-400">{(file.size / 1024 / 1024).toFixed(2)} MB</span>
                    <button onClick={() => removeFile(id)} className="text-slate-400 hover:text-red-500">
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
              <button
                onClick={handleUpload}
                disabled={uploading}
                className="w-full mt-4 bg-indigo-600 text-white py-2.5 rounded-lg font-medium hover:bg-indigo-700 disabled:opacity-50 transition-colors flex items-center justify-center gap-2"
              >
                {uploading ? <><Loader2 className="w-4 h-4 animate-spin" /> Uploading...</> : 'Process Invoices'}
              </button>
            </div>
          )}
        </div>

        <div>
          {results.length > 0 && (
            <div className="bg-white rounded-xl border border-slate-200 p-6">
              <h2 className="text-lg font-semibold text-slate-900 mb-4">Processing Results</h2>
              <div className="space-y-3">
                {results.map((result, idx) => (
                  <div key={idx} className="flex items-start gap-3 p-3 bg-slate-50 rounded-lg">
                    {result.status === 'processing' ? (
                      <CheckCircle className="w-5 h-5 text-green-500 mt-0.5" />
                    ) : (
                      <AlertTriangle className="w-5 h-5 text-amber-500 mt-0.5" />
                    )}
                    <div className="flex-1">
                      <p className="text-sm font-medium text-slate-900">{result.file}</p>
                      <p className="text-xs text-slate-500">
                        {result.status === 'processing'
                          ? `Invoice ID: ${result.invoice_id}. AI extraction in progress...`
                          : result.reason}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {!results.length && !files.length && (
            <div className="bg-indigo-50 rounded-xl border border-indigo-100 p-6">
              <h3 className="text-sm font-semibold text-indigo-900 mb-2">AI Extraction Tips</h3>
              <ul className="space-y-2 text-sm text-indigo-700">
                <li>• We support PDF invoices, scanned images, and even handwritten receipts</li>
                <li>• For best results, ensure the image is clear and well-lit</li>
                <li>• Multi-page PDFs are automatically processed page by page</li>
                <li>• Data extraction typically completes in 10-30 seconds</li>
              </ul>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
