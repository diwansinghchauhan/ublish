import { useEffect, useState } from 'react';
import { getModuleHealth, getModuleCameras, getModuleSnapshots, type ModuleType, type HealthResponse, type Camera, type Snapshot } from '../services/api';
import './ModulePage.css';

interface ModulePageProps {
  module: ModuleType;
  title: string;
}

const API_BASE_URL = 'http://127.0.0.1:8000';

const VIOLATION_LABELS: Record<ModuleType, string> = {
  helmet: 'No_Safety_Helmet',
  'fire-smoke': 'Fire_Smoke_Detected',
  intrusion: 'Intrusion_Detected',
  speed: 'Speed_Violation',
  violence: 'Violence_Detected',
};

function extractCameraFromPath(path: string): string | null {
  const ipMatch = path.match(/(\d{1,3}(?:\.\d{1,3}){3})/);
  return ipMatch ? ipMatch[1] : null;
}

export function ModulePage({ module, title }: ModulePageProps) {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [cameras, setCameras] = useState<Camera[]>([]);
  const [snapshots, setSnapshots] = useState<Snapshot[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedSnapshot, setSelectedSnapshot] = useState<Snapshot | null>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        const [healthData, camerasData, snapshotsData] = await Promise.all([
          getModuleHealth(module),
          getModuleCameras(module),
          getModuleSnapshots(module).catch(() => ({ snapshots: [] })),
        ]);
        setHealth(healthData);
        setCameras(camerasData.cameras || []);
        setSnapshots(snapshotsData.snapshots || []);
        setError(null);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to fetch data');
      } finally {
        setLoading(false);
      }
    }
    fetchData();
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, [module]);

  if (loading) {
    return (
      <div className="module-page">
        <div className="loading">Loading {title}...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="module-page">
        <div className="error">Error: {error}</div>
      </div>
    );
  }

  return (
    <div className="module-page">
      <header className="module-header">
        <div>
          <h1>{title}</h1>
          <p className="module-subtitle">Compliance and violation monitoring</p>
        </div>
        <div className="header-tools">
          <input className="date-filter" type="date" aria-label="Filter by date" />
          <span className={`status-badge ${health?.status === 'ok' ? 'online' : 'offline'}`}>
            {health?.status === 'ok' ? '● Active' : '○ Inactive'}
          </span>
        </div>
      </header>

      <div className="summary-grid">
        <article className="summary-card">
          <p className="summary-title">Total Violations</p>
          <p className="summary-value">{snapshots.length}</p>
        </article>
        <article className="summary-card">
          <p className="summary-title">Violation Type</p>
          <p className="summary-value small">{VIOLATION_LABELS[module]}</p>
        </article>
        <article className="summary-card">
          <p className="summary-title">Cameras Active</p>
          <p className="summary-value">{cameras.length}</p>
        </article>
      </div>

      <section className="logs-panel">
        <div className="logs-header">
          <h2>{title.toUpperCase()} LOGS</h2>
          <span className="logs-count">Total: {snapshots.length}</span>
        </div>

        {snapshots.length === 0 ? (
          <div className="empty-state">No snapshot logs available</div>
        ) : (
          <div className="logs-table-wrap">
            <table className="logs-table">
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Violation Type</th>
                  <th>Source Camera</th>
                  <th>Evidence</th>
                </tr>
              </thead>
              <tbody>
                {snapshots.map((snapshot) => {
                  const snapshotDate = new Date(snapshot.modified * 1000);
                  const sourceCamera = extractCameraFromPath(snapshot.path) || cameras[0]?.location || cameras[0]?.name || 'Unknown';
                  return (
                    <tr key={snapshot.path}>
                      <td>
                        <div className="log-date">{snapshotDate.toLocaleDateString()}</div>
                        <div className="log-time">{snapshotDate.toLocaleTimeString()}</div>
                      </td>
                      <td>
                        <span className="violation-chip">{VIOLATION_LABELS[module]}</span>
                      </td>
                      <td className="log-camera">{sourceCamera}</td>
                      <td>
                        <button
                          className="view-image-link"
                          onClick={() => setSelectedSnapshot(snapshot)}
                        >
                          View Image
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="camera-list-panel">
        <h2>Camera List</h2>
        {cameras.length === 0 ? (
          <div className="empty-state">No cameras configured</div>
        ) : (
          <div className="cameras-list">
            {cameras.map((camera) => (
              <div key={camera.id} className="camera-card">
                <div className="camera-name">{camera.name}</div>
                {camera.location && <div className="camera-location">{camera.location}</div>}
                {camera.status && <span className={`camera-status ${camera.status}`}>{camera.status}</span>}
              </div>
            ))}
          </div>
        )}
      </section>

      {selectedSnapshot && (
        <div className="modal-overlay" onClick={() => setSelectedSnapshot(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>{selectedSnapshot.filename}</h2>
              <button className="modal-close" onClick={() => setSelectedSnapshot(null)}>
                x
              </button>
            </div>
            <div className="modal-body">
              <img
                src={`${API_BASE_URL}/api/snapshots/file?path=${encodeURIComponent(selectedSnapshot.path)}`}
                alt={selectedSnapshot.filename}
                className="snapshot-full"
              />
            </div>
            <div className="modal-footer">
              <span className="snapshot-time">{new Date(selectedSnapshot.modified * 1000).toLocaleString()}</span>
              <span className="snapshot-size">{(selectedSnapshot.size / 1024).toFixed(2)} KB</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
