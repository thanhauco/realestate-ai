import { useEffect, useState } from 'react';
import { FiUsers, FiSearch, FiPlus, FiX, FiChevronRight, FiDollarSign, FiMapPin } from 'react-icons/fi';
import { getClients, getClientMatches } from '../api/client';

function fmt(n) {
  if (n == null) return '—';
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `$${(n / 1_000).toFixed(0)}K`;
  return `$${n}`;
}

export default function ClientList() {
  const [clients, setClients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [expandedId, setExpandedId] = useState(null);
  const [matches, setMatches] = useState({});
  const [loadingMatches, setLoadingMatches] = useState({});
  const [showForm, setShowForm] = useState(false);

  useEffect(() => {
    getClients()
      .then((data) => setClients(Array.isArray(data) ? data : []))
      .catch(() => setClients([]))
      .finally(() => setLoading(false));
  }, []);

  async function handleViewMatches(clientId) {
    if (matches[clientId]) return;
    setLoadingMatches((prev) => ({ ...prev, [clientId]: true }));
    try {
      const data = await getClientMatches(clientId);
      setMatches((prev) => ({ ...prev, [clientId]: Array.isArray(data) ? data : [] }));
    } catch {
      setMatches((prev) => ({ ...prev, [clientId]: [] }));
    } finally {
      setLoadingMatches((prev) => ({ ...prev, [clientId]: false }));
    }
  }

  function toggleExpand(id) {
    if (expandedId === id) {
      setExpandedId(null);
    } else {
      setExpandedId(id);
      handleViewMatches(id);
    }
  }

  const filtered = clients.filter((c) => {
    const nameMatch = !search || (c.name || '').toLowerCase().includes(search.toLowerCase());
    const typeMatch = !typeFilter || (c.type || c.client_type || '').toLowerCase() === typeFilter;
    return nameMatch && typeMatch;
  });

  return (
    <>
      <div className="page-header">
        <h2>Clients</h2>
        <p>Manage your buyer and seller relationships</p>
      </div>

      {/* Filter Bar */}
      <div className="filter-bar">
        <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
          <FiSearch style={{ position: 'absolute', left: 12, color: '#9aa3b1' }} />
          <input
            placeholder="Search clients..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            style={{ paddingLeft: 36, width: 240 }}
          />
        </div>
        <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
          <option value="">All Types</option>
          <option value="buyer">Buyers</option>
          <option value="seller">Sellers</option>
        </select>
        <div className="filter-bar__spacer" />
        <button className="btn btn--gold btn--sm" onClick={() => setShowForm((v) => !v)}>
          <FiPlus /> Add Client
        </button>
      </div>

      {/* Inline Form */}
      {showForm && (
        <div className="inline-form">
          <h3>Add New Client</h3>
          <div className="form-grid">
            <div className="form-group"><label>Name</label><input placeholder="John Smith" /></div>
            <div className="form-group"><label>Email</label><input type="email" placeholder="john@example.com" /></div>
            <div className="form-group"><label>Phone</label><input placeholder="(555) 123-4567" /></div>
            <div className="form-group">
              <label>Type</label>
              <select><option>Buyer</option><option>Seller</option></select>
            </div>
            <div className="form-group"><label>Min Budget</label><input type="number" placeholder="200000" /></div>
            <div className="form-group"><label>Max Budget</label><input type="number" placeholder="500000" /></div>
            <div className="form-group"><label>Preferred Locations</label><input placeholder="Austin, Denver" /></div>
          </div>
          <div className="form-actions">
            <button className="btn btn--primary btn--sm">Save Client</button>
            <button className="btn btn--ghost btn--sm" onClick={() => setShowForm(false)}>Cancel</button>
          </div>
        </div>
      )}

      {/* Client Grid */}
      {loading ? (
        <div className="client-grid">
          {Array.from({ length: 4 }).map((_, i) => <div key={i} className="skeleton skeleton--card" style={{ height: 180 }} />)}
        </div>
      ) : filtered.length === 0 ? (
        <div className="empty-state">
          <FiUsers style={{ fontSize: 48, display: 'block', margin: '0 auto 16px' }} />
          <h3>No clients found</h3>
          <p>Adjust your search or add a new client.</p>
        </div>
      ) : (
        <div className="client-grid">
          {filtered.map((c) => {
            const clientType = (c.type || c.client_type || 'buyer').toLowerCase();
            const isExpanded = expandedId === c.id;
            return (
              <div key={c.id} className="client-card" onClick={() => toggleExpand(c.id)}>
                <div className="client-card__header">
                  <div>
                    <div className="client-card__name">{c.name}</div>
                    <div className="client-card__contact">
                      {c.email && <span>{c.email}</span>}
                      {c.phone && <span> · {c.phone}</span>}
                    </div>
                  </div>
                  <span className={`badge badge--${clientType}`}>{clientType}</span>
                </div>

                <div className="client-card__meta">
                  {(c.budget_min != null || c.budget_max != null || c.min_budget != null || c.max_budget != null) && (
                    <div className="client-card__meta-item">
                      <FiDollarSign />
                      {fmt(c.budget_min || c.min_budget)} – {fmt(c.budget_max || c.max_budget)}
                    </div>
                  )}
                  {c.status && (
                    <div className="client-card__meta-item">
                      <span className={`badge badge--${c.status.toLowerCase()}`}>{c.status}</span>
                    </div>
                  )}
                </div>

                {(c.preferred_locations || c.locations) && (
                  <div className="client-card__locations">
                    {(c.preferred_locations || c.locations || []).map((loc, i) => (
                      <span key={i} className="client-card__location-tag"><FiMapPin style={{ fontSize: 10 }} /> {loc}</span>
                    ))}
                  </div>
                )}

                {isExpanded && (
                  <div className="matches-section" onClick={(e) => e.stopPropagation()}>
                    <h4>Matching Properties <FiChevronRight style={{ fontSize: 12 }} /></h4>
                    {loadingMatches[c.id] ? (
                      <div className="skeleton skeleton--text" />
                    ) : matches[c.id]?.length > 0 ? (
                      matches[c.id].map((p, i) => (
                        <div key={i} className="match-item">
                          <span>{p.address || p.city || 'Property'}</span>
                          <span className="match-item__price">{fmt(p.price)}</span>
                        </div>
                      ))
                    ) : (
                      <div style={{ fontSize: 13, color: '#9aa3b1' }}>No matching properties found.</div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </>
  );
}
