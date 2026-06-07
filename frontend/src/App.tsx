import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Layout } from './components/Layout';
import { Dashboard } from './pages/Dashboard';
import { ModulePage } from './pages/ModulePage';
import type { ModuleType } from './services/api';

const moduleConfig: { path: string; module: ModuleType; title: string }[] = [
  { path: '/helmet', module: 'helmet', title: 'Helmet Detection' },
  { path: '/fire-smoke', module: 'fire-smoke', title: 'Fire & Smoke' },
  { path: '/intrusion', module: 'intrusion', title: 'Intrusion' },
  { path: '/speed', module: 'speed', title: 'Speed Detection' },
  { path: '/violence', module: 'violence', title: 'Violence Detection' },
];

function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          {moduleConfig.map((config) => (
            <Route
              key={config.path}
              path={config.path}
              element={<ModulePage module={config.module} title={config.title} />}
            />
          ))}
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}

export default App;
