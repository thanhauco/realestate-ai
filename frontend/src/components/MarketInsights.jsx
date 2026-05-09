import { useEffect, useState } from 'react';
import { FiTrendingUp, FiMessageSquare, FiMap, FiDollarSign, FiHome } from 'react-icons/fi';
import { getPropertyStats, getProperties } from '../api/client';

function fmt(n) {
  if (n == null) return '—';
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `$${(n / 1_000).toFixed(0)}K`;
  return `$${n}`;
}

const BAR_COLORS = ['navy', 'gold', 'blue', 'green', 'amber', 'purple'];

export default function MarketInsights({ navigate }) {
  const [stats, setStats] = useState(null);
  const [properties, setProperties] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.allSettled([getPropertyStats(), getProperties()])
      .then(([s, p]) => {
        if (s.status === 'fulfilled') setStats(s.value);
        if (p.status === 'fulfilled') setProperties(Array.isArray(p.value) ? p.value : []);
      })
      .finally(() => setLoading(false));
  }, []);

  // Compute price distribution buckets
  const priceBuckets = {};
  properties.forEach((p) => {
    if (p.price == null) return;
    let bucket;
    if (p.price < 200_000) bucket = 'Under $200K';
    else if (p.price < 400_000) bucket = '$200K–$400K';
    else if (p.price < 600_000) bucket = '$400K–$600K';
    else if (p.price < 800_000) bucket = '$600K–$800K';
    else if (p.price < 1_000_000) bucket = '$800K–$1M';
    else bucket = '$1M+';
    priceBuckets[bucket] = (priceBuckets[bucket] || 0) + 1;
  });
  const priceBucketOrder = ['Under $200K', '$200K–$400K', '$400K–$600K', '$600K–$800K', '$800K–$1M', '$1M+'];
  const maxBucket = Math.max(...Object.values(priceBuckets), 1);

  // By city
  const byCityMap = {};
  properties.forEach((p) => {
    if (p.city) byCityMap[p.city] = (byCityMap[p.city] || 0) + 1;
  });
  const byCityEntries = Object.entries(byCityMap).sort((a, b) => b[1] - a[1]).slice(0, 6);
  const maxCity = byCityEntries.length > 0 ? byCityEntries[0][1] : 1;

  // By type and status from stats
  const byType = stats?.by_type || {};
  const byStatus = stats?.by_status || {};
  const maxType = Math.max(...Object.values(byType), 1);
  const maxStatus = Math.max(...Object.values(byStatus), 1);

  // Average price by city
  const avgByCity = {};
  const countByCity = {};
  properties.forEach((p) => {
    if (p.city && p.price) {
      avgByCity[p.city] = (avgByCity[p.city] || 0) + p.price;
      countByCity[p.city] = (countByCity[p.city] || 0) + 1;
    }
  });
  const cityAvgEntries = Object.entries(avgByCity)
    .map(([city, total]) => [city, Math.round(total / countByCity[city])])
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5);
  const maxCityAvg = cityAvgEntries.length > 0 ? cityAvgEntries[0][1] : 1;

  if (loading) {
    return (
      <>
        <div className="page-header">
          <h2>Market Insights</h2>
          <p>Loading market data...</p>
        </div>
        <div className="stats-row">
          {Array.from({ length: 4 }).map((_, i) => <div key={i} className="skeleton skeleton--stat" />)}
        </div>
        <div className="insights-grid">
          {Array.from({ length: 4 }).map((_, i) => <div key={i} className="skeleton skeleton--card" style={{ height: 200 }} />)}
        </div>
      </>
    );
  }

  return (
    <>
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h2>Market Insights</h2>
          <p>Analytics and trends from your portfolio</p>
        </div>
        <button className="btn btn--gold" onClick={() => navigate('chat', "Give me a comprehensive market analysis of my current property portfolio")}>
          <FiMessageSquare /> Ask AI
        </button>
      </div>

      {/* Summary Stats */}
      <div className="stats-row">
        <div className="stat-card">
          <div className="stat-card__icon stat-card__icon--navy"><FiMap /></div>
          <div>
            <div className="stat-card__value">{stats?.total ?? properties.length}</div>
            <div className="stat-card__label">Total Properties</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-card__icon stat-card__icon--blue"><FiDollarSign /></div>
          <div>
            <div className="stat-card__value">{fmt(stats?.avg_price)}</div>
            <div className="stat-card__label">Average Price</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-card__icon stat-card__icon--green"><FiTrendingUp /></div>
          <div>
            <div className="stat-card__value">{Object.keys(byCityMap).length}</div>
            <div className="stat-card__label">Markets Covered</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-card__icon stat-card__icon--gold"><FiHome /></div>
          <div>
            <div className="stat-card__value">{Object.keys(byType).length}</div>
            <div className="stat-card__label">Property Types</div>
          </div>
        </div>
      </div>

      <div className="insights-grid">
        {/* Price Distribution */}
        <div className="insight-card">
          <h3>Price Distribution</h3>
          <div className="bar-chart">
            {priceBucketOrder.map((bucket, i) => (
              <div key={bucket} className="bar-row">
                <span className="bar-row__label" style={{ width: 120 }}>{bucket}</span>
                <div className="bar-row__track">
                  <div
                    className={`bar-row__fill bar-row__fill--${BAR_COLORS[i % BAR_COLORS.length]}`}
                    style={{ width: `${((priceBuckets[bucket] || 0) / maxBucket) * 100}%` }}
                  />
                </div>
                <span className="bar-row__value">{priceBuckets[bucket] || 0}</span>
              </div>
            ))}
          </div>
        </div>

        {/* By Status */}
        <div className="insight-card">
          <h3>Properties by Status</h3>
          <div className="bar-chart">
            {Object.entries(byStatus).map(([status, count], i) => (
              <div key={status} className="bar-row">
                <span className="bar-row__label">{status}</span>
                <div className="bar-row__track">
                  <div
                    className={`bar-row__fill bar-row__fill--${BAR_COLORS[i % BAR_COLORS.length]}`}
                    style={{ width: `${(count / maxStatus) * 100}%` }}
                  />
                </div>
                <span className="bar-row__value">{count}</span>
              </div>
            ))}
            {Object.keys(byStatus).length === 0 && (
              <div style={{ color: '#9aa3b1', fontSize: 13 }}>No status data available</div>
            )}
          </div>
        </div>

        {/* By Type */}
        <div className="insight-card">
          <h3>Properties by Type</h3>
          <div className="bar-chart">
            {Object.entries(byType).map(([type, count], i) => (
              <div key={type} className="bar-row">
                <span className="bar-row__label">{type}</span>
                <div className="bar-row__track">
                  <div
                    className={`bar-row__fill bar-row__fill--${BAR_COLORS[i % BAR_COLORS.length]}`}
                    style={{ width: `${(count / maxType) * 100}%` }}
                  />
                </div>
                <span className="bar-row__value">{count}</span>
              </div>
            ))}
            {Object.keys(byType).length === 0 && (
              <div style={{ color: '#9aa3b1', fontSize: 13 }}>No type data available</div>
            )}
          </div>
        </div>

        {/* By City */}
        <div className="insight-card">
          <h3>Listings by City</h3>
          <div className="bar-chart">
            {byCityEntries.map(([city, count], i) => (
              <div key={city} className="bar-row">
                <span className="bar-row__label">{city}</span>
                <div className="bar-row__track">
                  <div
                    className={`bar-row__fill bar-row__fill--${BAR_COLORS[i % BAR_COLORS.length]}`}
                    style={{ width: `${(count / maxCity) * 100}%` }}
                  />
                </div>
                <span className="bar-row__value">{count}</span>
              </div>
            ))}
            {byCityEntries.length === 0 && (
              <div style={{ color: '#9aa3b1', fontSize: 13 }}>No city data available</div>
            )}
          </div>
        </div>

        {/* Avg Price by City */}
        <div className="insight-card" style={{ gridColumn: 'span 2' }}>
          <h3>Average Price by Neighborhood</h3>
          <div className="bar-chart">
            {cityAvgEntries.map(([city, avg], i) => (
              <div key={city} className="bar-row">
                <span className="bar-row__label">{city}</span>
                <div className="bar-row__track">
                  <div
                    className={`bar-row__fill bar-row__fill--${BAR_COLORS[i % BAR_COLORS.length]}`}
                    style={{ width: `${(avg / maxCityAvg) * 100}%` }}
                  />
                </div>
                <span className="bar-row__value">{fmt(avg)}</span>
              </div>
            ))}
            {cityAvgEntries.length === 0 && (
              <div style={{ color: '#9aa3b1', fontSize: 13 }}>No pricing data available</div>
            )}
          </div>
        </div>
      </div>
    </>
  );
}
