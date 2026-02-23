import { useState, useEffect, useRef } from "react";
import axios from "axios";
import toast from "react-hot-toast";
import {
  Upload, Trash2, FileText, File,
  RefreshCw, CheckCircle, Database
} from "lucide-react";

const API = "http://localhost:8000/api";

const FILE_ICONS = {
  ".pdf": "📄",
  ".docx": "📝",
  ".txt": "📃",
  ".csv": "📊",
  ".xlsx": "📊",
  ".xls": "📊",
};

export default function FileManager() {
  const [files, setFiles] = useState([]);
  const [ingestedFiles, setIngestedFiles] = useState([]);
  const [totalChunks, setTotalChunks] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [loading, setLoading] = useState(true);
  const fileInputRef = useRef(null);

  useEffect(() => {
    fetchFiles();
  }, []);

  const fetchFiles = async () => {
    setLoading(true);
    try {
      const res = await axios.get(`${API}/files`);
      setFiles(res.data.uploaded_files || []);
      setIngestedFiles(res.data.ingested_files || []);
      setTotalChunks(res.data.total_chunks || 0);
    } catch {
      toast.error("Failed to fetch files");
    } finally {
      setLoading(false);
    }
  };

  const uploadFile = async (file) => {
    const formData = new FormData();
    formData.append("file", file);
    setUploading(true);

    try {
      toast.loading(`Uploading ${file.name}...`);
      const res = await axios.post(`${API}/upload`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      toast.dismiss();
      if (res.data.success) {
        toast.success(`✅ ${file.name} uploaded and ingested!`);
        fetchFiles();
      } else {
        toast.error(`Failed to ingest ${file.name}`);
      }
    } catch {
      toast.dismiss();
      toast.error("Upload failed!");
    } finally {
      setUploading(false);
    }
  };

  const handleFileSelect = (e) => {
    const file = e.target.files[0];
    if (file) uploadFile(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) uploadFile(file);
  };

  const deleteFile = async (fileName) => {
    if (!confirm(`Delete "${fileName}"?`)) return;
    try {
      await axios.delete(`${API}/files/${fileName}`);
      toast.success(`Deleted ${fileName}`);
      fetchFiles();
    } catch {
      toast.error("Failed to delete file");
    }
  };

  const isIngested = (fileName) => ingestedFiles.includes(fileName);

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      {/* Header */}
      <div className="page-header">
        <Database size={22} color="#1a56db" />
        <h1>File Manager</h1>
        <p>Upload business files to train your AI</p>
        <button
          className="btn btn-secondary"
          onClick={fetchFiles}
          style={{ marginLeft: "12px" }}
        >
          <RefreshCw size={15} /> Refresh
        </button>
      </div>

      <div className="page-body">

        {/* Stats Row */}
        <div className="stats-grid" style={{ gridTemplateColumns: "repeat(3, 1fr)" }}>
          <div className="stat-card">
            <div className="stat-icon blue"><FileText size={22} /></div>
            <div className="stat-info">
              <h4>{files.length}</h4>
              <p>Files Uploaded</p>
            </div>
          </div>
          <div className="stat-card">
            <div className="stat-icon green"><CheckCircle size={22} /></div>
            <div className="stat-info">
              <h4>{ingestedFiles.length}</h4>
              <p>Files Ingested</p>
            </div>
          </div>
          <div className="stat-card">
            <div className="stat-icon orange"><Database size={22} /></div>
            <div className="stat-info">
              <h4>{totalChunks}</h4>
              <p>Knowledge Chunks</p>
            </div>
          </div>
        </div>

        {/* Upload Zone */}
        <div className="card" style={{ marginBottom: "16px" }}>
          <div className="card-header">
            <h3>📤 Upload New File</h3>
          </div>
          <div className="card-body">
            <div
              className={`upload-zone ${dragOver ? "drag-over" : ""}`}
              onClick={() => fileInputRef.current?.click()}
              onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
              onDragLeave={() => setDragOver(false)}
              onDrop={handleDrop}
            >
              <Upload size={36} color={dragOver ? "#1a56db" : "#9ca3af"} />
              <h3>{uploading ? "Uploading..." : "Drop your file here"}</h3>
              <p>or click to browse • PDF, DOCX, Excel, CSV, TXT supported</p>
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.docx,.txt,.csv,.xlsx,.xls"
                onChange={handleFileSelect}
                style={{ display: "none" }}
              />
            </div>
          </div>
        </div>

        {/* Files Table */}
        <div className="card">
          <div className="card-header">
            <h3>📁 Uploaded Files</h3>
            <span className="badge badge-blue">{files.length} files</span>
          </div>
          <div className="card-body" style={{ padding: 0 }}>
            {loading ? (
              <div style={{ padding: "40px", textAlign: "center", color: "var(--gray-400)" }}>
                Loading files...
              </div>
            ) : files.length === 0 ? (
              <div style={{ padding: "40px", textAlign: "center", color: "var(--gray-400)" }}>
                <File size={40} style={{ marginBottom: "12px", opacity: 0.3 }} />
                <p>No files uploaded yet.</p>
                <p style={{ fontSize: "13px" }}>Upload a file above to get started!</p>
              </div>
            ) : (
              <div className="table-wrapper">
                <table>
                  <thead>
                    <tr>
                      <th>File</th>
                      <th>Type</th>
                      <th>Size</th>
                      <th>Status</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {files.map((file) => (
                      <tr key={file.file_name}>
                        <td>
                          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                            <span style={{ fontSize: "20px" }}>
                              {FILE_ICONS[file.file_type] || "📄"}
                            </span>
                            <span style={{ fontWeight: 500 }}>{file.file_name}</span>
                          </div>
                        </td>
                        <td>
                          <span className="badge badge-gray">
                            {file.file_type.toUpperCase()}
                          </span>
                        </td>
                        <td style={{ color: "var(--gray-500)" }}>
                          {file.file_size_kb} KB
                        </td>
                        <td>
                          {isIngested(file.file_name) ? (
                            <span className="badge badge-green">
                              ✅ Ingested
                            </span>
                          ) : (
                            <span className="badge badge-gray">
                              ⏳ Pending
                            </span>
                          )}
                        </td>
                        <td>
                          <button
                            className="btn btn-danger"
                            onClick={() => deleteFile(file.file_name)}
                            style={{ padding: "6px 12px", fontSize: "13px" }}
                          >
                            <Trash2 size={14} /> Delete
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>

      </div>
    </div>
  );
}