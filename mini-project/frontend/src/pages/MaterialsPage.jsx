import { useState, useEffect, useRef, useCallback } from 'react';
import { Link } from 'react-router-dom';
import client from '../api/client';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import Input from '../components/common/Input';
import Alert from '../components/common/Alert';
import Badge from '../components/common/Badge';
import EmptyState from '../components/common/EmptyState';
import LoadingSpinner from '../components/common/LoadingSpinner';
import Modal from '../components/common/Modal';

const MAX_UPLOAD_BYTES = 1024 * 1024 * 1024; // 1 GB

function formatBytes(bytes) {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

function formatRelativeTime(isoString) {
  if (!isoString) return '';
  const date = new Date(isoString);
  const diffSec = Math.max(0, Math.floor((Date.now() - date.getTime()) / 1000));
  if (diffSec < 60) return 'just now';
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `${diffMin} minute${diffMin === 1 ? '' : 's'} ago`;
  const diffHours = Math.floor(diffMin / 60);
  if (diffHours < 24) return `${diffHours} hour${diffHours === 1 ? '' : 's'} ago`;
  const diffDays = Math.floor(diffHours / 24);
  if (diffDays < 7) return `${diffDays} day${diffDays === 1 ? '' : 's'} ago`;
  return date.toLocaleDateString();
}

export default function MaterialsPage() {
  const [materials, setMaterials] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);
  const [title, setTitle] = useState('');
  const [dragActive, setDragActive] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const fileInputRef = useRef(null);

  const fetchMaterials = useCallback(async () => {
    try {
      setError('');
      const res = await client.get('/materials/');
      setMaterials(res.data);
    } catch {
      setError('Failed to load study materials. Please try again.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchMaterials();
  }, [fetchMaterials]);

  const handleFileSelect = (file) => {
    setError('');
    setSuccess('');
    if (!file) return;

    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Only PDF files (.pdf) are supported.');
      return;
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      setError('File size exceeds the 1 GB limit.');
      return;
    }

    setSelectedFile(file);
    if (!title) {
      setTitle(file.name.replace(/\.pdf$/i, ''));
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragActive(false);
    const file = e.dataTransfer.files?.[0];
    if (file) handleFileSelect(file);
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setError('Please select a PDF file to upload.');
      return;
    }

    setUploading(true);
    setError('');
    setSuccess('');
    try {
      const formData = new FormData();
      formData.append('file', selectedFile);
      if (title.trim()) formData.append('title', title.trim());

      const res = await client.post('/materials/', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      setMaterials((prev) => [res.data, ...prev]);
      setSelectedFile(null);
      setTitle('');
      if (fileInputRef.current) fileInputRef.current.value = '';

      if (res.data.processing_status === 'processed') {
        setSuccess(`"${res.data.title}" uploaded and text extracted (${res.data.page_count} page(s)).`);
      } else if (res.data.processing_status === 'failed') {
        setError(res.data.error_message || 'PDF uploaded, but text extraction failed.');
      }
    } catch (err) {
      const data = err.response?.data;
      if (data && typeof data === 'object') {
        setError(Object.values(data).flat().join(' ') || 'Upload failed.');
      } else {
        setError('Upload failed. Please verify the PDF and try again.');
      }
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await client.delete(`/materials/${deleteTarget.id}/`);
      setMaterials((prev) => prev.filter((m) => m.id !== deleteTarget.id));
      setSuccess(`Deleted "${deleteTarget.title}".`);
      setDeleteTarget(null);
    } catch {
      setError('Failed to delete material.');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Study Materials</h1>
        <p className="text-sm text-slate-500 mt-1">
          Upload text-based PDFs (up to 1 GB) to extract study notes and generate quizzes.
        </p>
      </div>

      {error && <Alert variant="error" message={error} onClose={() => setError('')} />}
      {success && <Alert variant="success" message={success} onClose={() => setSuccess('')} />}

      {/* Upload Form */}
      <Card title="Upload Study PDF">
        <form onSubmit={handleUpload} className="space-y-4">
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className={`border-2 border-dashed rounded-xl py-8 px-6 text-center cursor-pointer transition-colors ${
              dragActive
                ? 'border-indigo-500 bg-indigo-50'
                : 'border-slate-300 hover:border-indigo-400 hover:bg-slate-50/70'
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,application/pdf"
              className="hidden"
              onChange={(e) => handleFileSelect(e.target.files?.[0])}
            />
            <svg className="mx-auto h-10 w-10 text-indigo-500 mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.6}
                d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
              />
            </svg>
            {selectedFile ? (
              <div>
                <p className="text-sm font-semibold text-indigo-600">{selectedFile.name}</p>
                <p className="text-xs text-slate-500 mt-1">{formatBytes(selectedFile.size)} — Click to change</p>
              </div>
            ) : (
              <div>
                <p className="text-sm font-medium text-slate-700">
                  Drag &amp; drop your PDF here, or <span className="text-indigo-600 font-semibold">browse</span>
                </p>
                <p className="text-xs text-slate-500 mt-1">Text-based PDF only, maximum 1 GB</p>
              </div>
            )}
          </div>

          <div className="flex flex-col sm:flex-row gap-4 items-end">
            <div className="flex-1 w-full">
              <Input
                id="material-title"
                label="Material Title (optional)"
                placeholder="e.g., Computer Networks — Transport Layer"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </div>
            <Button
              type="submit"
              loading={uploading}
              disabled={!selectedFile}
              className="w-full sm:w-auto px-5 py-2.5 rounded-xl"
            >
              Upload &amp; Extract Text
            </Button>
          </div>
        </form>
      </Card>

      {/* Materials Activity List */}
      <Card title={`Your Materials (${materials.length})`}>
        {loading ? (
          <LoadingSpinner />
        ) : materials.length === 0 ? (
          <EmptyState
            title="No study materials yet"
            description="Upload your first text-based PDF above to unlock AI study notes, chat, and quizzes."
          />
        ) : (
          <div className="divide-y divide-slate-100">
            {materials.map((item) => (
              <div
                key={item.id}
                className="py-4 first:pt-1 last:pb-1 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
              >
                <div className="min-w-0 flex-1">
                  <Link
                    to={`/materials/${item.id}`}
                    className="text-base font-semibold text-slate-900 hover:text-indigo-600 transition-colors block truncate"
                  >
                    {item.title}
                  </Link>
                  <p className="text-xs text-slate-500 mt-1">
                    PDF • {formatBytes(item.file_size)}
                    {item.page_count > 0 ? ` • ${item.page_count} page${item.page_count === 1 ? '' : 's'}` : ''}
                    {` • Uploaded ${formatRelativeTime(item.created_at)}`}
                  </p>
                  {item.processing_status === 'failed' && item.error_message && (
                    <p className="text-xs text-red-600 mt-1">{item.error_message}</p>
                  )}
                </div>

                <div className="flex items-center gap-3 shrink-0 sm:gap-6">
                  <Badge status={item.processing_status}>
                    {item.processing_status === 'processed' ? 'Ready' : undefined}
                  </Badge>

                  <div className="flex items-center gap-2">
                    <Link to={`/materials/${item.id}`}>
                      <Button size="sm" className="px-4 py-2 rounded-xl font-semibold">
                        Open Study Notes →
                      </Button>
                    </Link>
                    <button
                      type="button"
                      onClick={() => setDeleteTarget(item)}
                      title="Delete material"
                      aria-label={`Delete ${item.title}`}
                      className="p-2 rounded-lg text-slate-400 hover:text-red-600 hover:bg-red-50 transition-colors cursor-pointer"
                    >
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={1.8}
                          d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                        />
                      </svg>
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      {/* Delete confirmation modal */}
      <Modal
        isOpen={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        title="Delete Study Material"
      >
        <p className="text-sm text-slate-600 mb-6">
          Are you sure you want to delete <span className="font-semibold text-slate-900">{deleteTarget?.title}</span>?
          This action cannot be undone.
        </p>
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={() => setDeleteTarget(null)} disabled={deleting}>
            Cancel
          </Button>
          <Button variant="danger" onClick={handleDelete} loading={deleting}>
            Delete
          </Button>
        </div>
      </Modal>
    </div>
  );
}
