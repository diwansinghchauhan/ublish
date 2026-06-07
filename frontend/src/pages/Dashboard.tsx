import { useEffect, useState } from 'react';
import { getHealth, getModules, type ModuleInfo, type HealthResponse } from '../services/api';
import './Dashboard.css';

export function Dashboard() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [modules, setModules] = useState<ModuleInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        const [healthData, modulesData] = await Promise.all([
          getHealth(),
          getModules(),
        ]);
        setHealth(healthData);
        setModules(modulesData.modules);
        setError(null);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to fetch data');
      } finally {
        setLoading(false);
      }
    }
    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return (
      <div className="dashboard">
        <div className="loading">Loading dashboard...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="dashboard">
        <div className="error">Error: {error}</div>
      </div>
    );
  }

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>Dashboard</h1>
        <span className={`status-badge ${health?.status === 'ok' ? 'online' : 'offline'}`}>
          {health?.status === 'ok' ? '● Online' : '○ Offline'}
        </span>
      </header>

      <section className="modules-grid">
        {modules.map((module) => (
          <div key={module.name} className="module-card">
            <div className="module-header">
              <h3>{module.displayName}</h3>
              <span className={`module-status ${module.status === 'offline' ? 'offline' : 'online'}`}>
                {module.status === 'offline' ? 'Inactive' : 'Active'}
              </span>
            </div>
            <div className="module-route">{module.route}</div>
          </div>
        ))}
      </section>
    </div>
  );
}
