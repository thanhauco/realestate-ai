import { useEffect, useState } from 'react';
import { FiSearch, FiMap, FiX, FiPlus } from 'react-icons/fi';
import { getProperties } from '../api/client';

function fmt(n) {
  if (n == null) return '—';
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `$${(n / 1_000).toFixed(0)}K`;
  return `$${n}`;
}

const SORT_OPTIONS = [
  { value: 'price-desc', label: 'Price: High → Low' },
  { value: 'price-asc', label: 'Price: Low → High' },
  { value: 'sqft-desc', label: 'Sqft: Large → Small' },
  { value: 'date-desc', label: 'Newest First' },
];

export default function PropertyList() {
  const [properties, setProperties] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ city: '', min_price: '', max_price: '', bedrooms: '', property_type: '', status: '' });
  const [sort, setSort] = useState('price-desc');
  const [selected, setSelected] = useState(null);
  const [showForm, setShowForm] = useState(false);

  function fetchProps() {
    setLoading(true);
    getProperties(filters)
      .then((data) => setProperties(Array.isArray(data) ? data : []))
      .catch(() => setProperties([]))
      .finally(() => setLoading(false));
  }

  useEffect(() => { fetchProps(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  function handleFilterChange(key, value) {
    setFilters((f) => ({ ...f, [key]: value }));
  }

  function applyFilters() { fetchProps(); }

  const sorted = [...properties].sort((a, b) => {
    const [field, dir] = sort.split('-');
    const mul = dir === 'asc' ? 1 : -1;
    if (field === 'price') return ((a.price || 0) - (b.price || 0)) * mul;
    if (field === 'sqft') return ((a.sqft || 0) - (b.sqft || 0)) * mul;
    return ((new Date(b.created_at) || 0) - (new Date(a.created_at) || 0)) * mul;
  });

  return (
    <>
      <div className="page-header">
        <h2>Properties</h2>
        <p>Manage and browse your property listings</p>
      </div>

      {/* Filter Bar */}
      <div className="filter-bar">
        <input placeholder="City" value={filters.city} onChange={(e) => handleFilterChange('city', e.target.value)} />
        <input type="number" placeholder="Min Price" value={filters.min_price} onChange={(e) => handleFilterChange('min_price', e.target.value)} style={{ width: 120 }} />
        <input type="number" placeholder="Max Price" value={filters.max_price} onChange={(e) => handleFilterChange('max_price', e.target.value)} style={{ width: 120 }} />
        <select value={filters.bedrooms} onChange={(e) => handleFilterChange('bedrooms', e.target.value)}>
          <option value="">Beds</option>
          {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n}+ Beds</option>)}
        </select>
        <select value={filters.property_type} onChange={(e) => handleFilterChange('property_type', e.target.value)}>
          <option value="">Type</option>
          {['house', 'condo', 'townhouse', 'apartment', 'land'].map((t) => (
            <option key={t} value={t}>{t.charAt(0).toUpperCase() + t.slice(1)}</option>
          ))}
        </select>
        <select value={filters.status} onChange={(e) => handleFilterChange('status', e.target.value)}>
          <option value="">Status</option>
          {['active', 'pending', 'sold', 'withdrawn'].map((s) => (
            <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>
          ))}
        </select>
        <button className="btn btn--primary btn--sm" onClick={applyFilters}><FiSearch /> Search</button>
        <div className="filter-bar__spacer" />
        <select value={sort} onChange={(e) => setSort(e.target.value)}>
          {SORT_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
        <button className="btn btn--gold btn--sm" onClick={() => setShowForm((v) => !v)}>
          <FiPlus /> Add Property
        </button>
      </div>

      {/* Inline Add Form */}
      {showForm && (
        <div className="inline-form">
          <h3>Add New Property</h3>
          <div className="form-grid">
            <div className="form-group"><label>Address</label><input placeholder="123 Main St" /></div>
            <div className="form-group"><label>City</label><input placeholder="Austin" /></div>
            <div className="form-group"><label>Price</label><input type="number" placeholder="450000" /></div>
            <div className="form-group"><label>Bedrooms</label><input type="number" placeholder="3" /></div>
            <div className="form-group"><label>Bathrooms</label><input type="number" placeholder="2" /></div>
            <div className="form-group"><label>Sqft</label><input type="number" placeholder="1800" /></div>
            <div className="form-group">
              <label>Type</label>
              <select><option>House</option><option>Condo</option><option>Townhouse</option><option>Apartment</option><option>Land</option></select>
            </div>
            <div className="form-group">
              <label>Status</label>
              <select><option>Active</option><option>Pending</option><option>Sold</option></select>
            </div>
          </div>
          <div className="form-actions">
            <button className="btn btn--primary btn--sm">Save Property</button>
            <button className="btn btn--ghost btn--sm" onClick={() => setShowForm(false)}>Cancel</button>
          </div>
        </div>
      )}

      {/* Property Grid */}
      {loading ? (
        <div className="property-grid">
          {Array.from({ length: 6 }).map((_, i) => <div key={i} className="skeleton skeleton--card" style={{ height: 280 }} />)}
        </div>
      ) : sorted.length === 0 ? (
        <div className="empty-state">
          <FiMap style={{ fontSize: 48, display: 'block', margin: '0 auto 16px' }} />
          <h3>No properties found</h3>
          <p>Try adjusting your filters or add a new property.</p>
        </div>
      ) : (
        <div className="property-grid">
          {sorted.map((p) => (
            <div key={p.id} className="property-card" onClick={() => setSelected(p)}>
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
                <div className="property-card__address">{p.address}{p.city ? `, ${p.city}` : ''}</div>
                <div className="property-card__details">
                  <span className="property-card__detail">{p.bedrooms ?? '—'} bd</span>
                  <span className="property-card__detail">{p.bathrooms ?? '—'} ba</span>
                  <span className="property-card__detail">{p.sqft?.toLocaleString() ?? '—'} sqft</span>
                </div>
                {p.property_type && <div className="property-card__type">{p.property_type}</div>}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Detail Modal */}
      {selected && (
        <div className="modal-overlay" onClick={() => setSelected(null)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h3>
              {selected.address || 'Property Details'}
              <button onClick={() => setSelected(null)}><FiX /></button>
            </h3>
            <div className="modal-detail-row"><span>Price</span><span>{fmt(selected.price)}</span></div>
            <div className="modal-detail-row"><span>City</span><span>{selected.city || '—'}</span></div>
            <div className="modal-detail-row"><span>Bedrooms</span><span>{selected.bedrooms ?? '—'}</span></div>
            <div className="modal-detail-row"><span>Bathrooms</span><span>{selected.bathrooms ?? '—'}</span></div>
            <div className="modal-detail-row"><span>Sqft</span><span>{selected.sqft?.toLocaleString() ?? '—'}</span></div>
            <div className="modal-detail-row"><span>Type</span><span style={{ textTransform: 'capitalize' }}>{selected.property_type || '—'}</span></div>
            <div className="modal-detail-row"><span>Status</span><span><span className={`badge badge--${(selected.status || 'active').toLowerCase()}`}>{selected.status || 'Active'}</span></span></div>
            {selected.description && <div style={{ marginTop: 16, fontSize: 14, color: '#64748b', lineHeight: 1.6 }}>{selected.description}</div>}
          </div>
        </div>
      )}
    </>
  );
}
