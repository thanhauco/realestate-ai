import { useEffect, useState } from 'react';
import { FiMap, FiCheckCircle, FiUsers, FiDollarSign, FiChevronRight, FiMessageSquare, FiPlus } from 'react-icons/fi';
import { getPropertyStats, getClients, getProperties } from '../api/client';

function fmt(n) {
  if (n == null) return '—';
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `$${(n / 1_000).toFixed(0)}K`;
  return `$${n}`;
}

export default function Dashboard({ navigate }) {
  const [stats, setStats] = useState(null);
  const [clients, setClients] = useState(null);
  const [recentProps, setRecentProps] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.allSettled([getPropertyStats(), getClients(), getProperties()])
      .then(([s, c, p]) => {
        if (s.status === 'fulfilled') setStats(s.value);
        if (c.status === 'fulfilled') setClients(c.value);
        if (p.status === 'fulfilled') setRecentProps(Array.isArray(p.value) ? p.value.slice(0, 5) : []);
      })
      .finally(() => setLoading(false));
  }, []);

  const today = new Date().toLocaleDateString('en-US', {
    weekday: 'long', year: 'numeric', month: 'long', day: 'numeric',
  });

  const totalClients = clients ? (Array.isArray(clients) ? clients.length : 0) : 0;
  const activeListings = stats?.by_status?.active ?? stats?.by_status?.Active ?? 0;

  return (
    <>
      <div className="page-header">
        <h2>Welcome back 👋</h2>
        <p>{today}</p>
      </div>

      {/* Stats */}
      <div className="stats-row">
        {loading ? (
          Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="skeleton skeleton--stat" />
          ))
        ) : (
          <>
            <div className="stat-card">
              <div className="stat-card__icon stat-card__icon--navy"><FiMap /></div>
              <div>
                <div className="stat-card__value">{stats?.total ?? 0}</div>
                <div className="stat-card__label">Total Properties</div>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-card__icon stat-card__icon--green"><FiCheckCircle /></div>
              <div>
                <div className="stat-card__value">{activeListings}</div>
                <div className="stat-card__label">Active Listings</div>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-card__icon stat-card__icon--gold"><FiUsers /></div>
              <div>
                <div className="stat-card__value">{totalClients}</div>
                <div className="stat-card__label">Total Clients</div>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-card__icon stat-card__icon--blue"><FiDollarSign /></div>
              <div>
                <div className="stat-card__value">{fmt(stats?.avg_price)}</div>
                <div className="stat-card__label">Avg Price</div>
              </div>
            </div>
          </>
        )}
      </div>

      {/* Recent Properties */}
      <div className="section">
        <div className="section__title">
          Recent Properties
          <button className="btn btn--ghost btn--sm" onClick={() => navigate('properties')}>
            View All <FiChevronRight />
          </button>
        </div>
        {loading ? (
          <div className="property-grid">
            {Array.from({ length: 3 }).map((_, i) => (
              <div key={i} className="skeleton skeleton--card" />
            ))}
          </div>
        ) : (
          <div className="property-grid">
            {recentProps?.map((p) => (
              <div key={p.id} className="property-card" onClick={() => navigate('properties')}>
                <div className="property-card__image">
                  <FiMap />
                  <div className="property-card__status">
                    <span className={`badge badge--${(p.status || 'active').toLowerCase()}`}>
                      {p.status || 'Active'}
                    </span>
                  </div>
                </div>
                <div className="property-card__body">
                  <div className="property-card__price">{fmt(p.price)}</div>
                  <div className="property-card__address">{p.address || p.city}</div>
                  <div className="property-card__details">
                    <span className="property-card__detail">{p.bedrooms ?? '—'} bd</span>
                    <span className="property-card__detail">{p.bathrooms ?? '—'} ba</span>
                    <span className="property-card__detail">{p.sqft?.toLocaleString() ?? '—'} sqft</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Quick Actions */}
      <div className="section">
        <div className="section__title">Quick Actions</div>
        <div className="quick-actions">
          <button className="btn btn--primary" onClick={() => navigate('chat')}>
            <FiMessageSquare /> Chat with AI
          </button>
          <button className="btn btn--gold" onClick={() => navigate('properties')}>
            <FiPlus /> Browse Properties
          </button>
          <button className="btn btn--ghost" onClick={() => navigate('clients')}>
            <FiUsers /> Manage Clients
          </button>
          <button className="btn btn--ghost" onClick={() => navigate('insights')}>
            <FiTrendingUp /> Market Insights
          </button>
        </div>
      </div>
    </>
  );
}
