import { FiHome, FiMessageSquare, FiMap, FiUsers, FiTrendingUp } from 'react-icons/fi';

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: FiHome },
  { id: 'chat', label: 'AI Chat', icon: FiMessageSquare },
  { id: 'properties', label: 'Properties', icon: FiMap },
  { id: 'clients', label: 'Clients', icon: FiUsers },
  { id: 'insights', label: 'Market Insights', icon: FiTrendingUp },
];

export default function Sidebar({ activeView, onNavigate }) {
  return (
    <aside className="sidebar">
      <div className="sidebar__brand">
        <div className="sidebar__logo">
          <FiHome />
        </div>
        <div>
          <h1>RealEstateAI</h1>
          <span>Broker Suite</span>
        </div>
      </div>

      <nav className="sidebar__nav">
        {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            className={`sidebar__item${activeView === id ? ' sidebar__item--active' : ''}`}
            onClick={() => onNavigate(id)}
          >
            <Icon />
            {label}
          </button>
        ))}
      </nav>

      <div className="sidebar__status">
        <span className="sidebar__status-dot" />
        AI Agents Online
      </div>
    </aside>
  );
}
