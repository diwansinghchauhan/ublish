import { NavLink } from 'react-router-dom';
import './Sidebar.css';
import armuktImage from '../../armukt.jpeg';

const modules = [
  { path: '/', label: 'Dashboard', icon: '📊' },
  { path: '/helmet', label: 'Helmet Detection', icon: '⛑️' },
  { path: '/fire-smoke', label: 'Fire & Smoke', icon: '🔥' },
  { path: '/intrusion', label: 'Intrusion', icon: '🚨' },
  { path: '/speed', label: 'Speed Detection', icon: '⚡' },
  { path: '/violence', label: 'Violence Detection', icon: '⚔️' },
];

export function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <img src={armuktImage} alt="Armukt" className="sidebar-logo" />
      </div>
      <nav className="sidebar-nav">
        {modules.map((module) => (
          <NavLink
            key={module.path}
            to={module.path}
            className={({ isActive }) =>
              `sidebar-link ${isActive ? 'active' : ''}`
            }
            end={module.path === '/'}
          >
            <span className="sidebar-icon">{module.icon}</span>
            <span className="sidebar-label">{module.label}</span>
          </NavLink>
        ))}
      </nav>
    </aside>
  );
}
