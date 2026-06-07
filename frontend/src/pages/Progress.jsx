import { useState, useEffect } from 'react';
import { getPaths, getPath, getStats, updateProgress } from '../api';

export default function Progress() {
  const [paths, setPaths] = useState([]);
  const [selectedPathId, setSelectedPathId] = useState('');
  const [currentPath, setCurrentPath] = useState(null);
  const [progressMap, setProgressMap] = useState({});
  const [stats, setStats] = useState({ streak: 0, total_days: 0 });
  const [loading, setLoading] = useState(true);

  // Fetch initial paths and stats
  useEffect(() => {
    const init = async () => {
      try {
        const [pathsData, statsData] = await Promise.all([getPaths(), getStats()]);
        setPaths(pathsData);
        setStats(statsData);
        if (pathsData.length > 0) {
          setSelectedPathId(pathsData[0].id);
        } else {
          setLoading(false);
        }
      } catch (err) {
        console.error("Failed to load initial data", err);
        setLoading(false);
      }
    };
    init();
  }, []);

  // Fetch specific path when selectedPathId changes
  useEffect(() => {
    if (!selectedPathId) return;
    const fetchPath = async () => {
      setLoading(true);
      try {
        const data = await getPath(selectedPathId);
        setCurrentPath(data.parsed_path);
        
        // Convert API progress {"0_0": {is_done: 1}, ...} to {"0_0": true}
        const newMap = {};
        if (data.progress) {
          for (const [key, val] of Object.entries(data.progress)) {
            if (val.is_done) newMap[key] = true;
          }
        }
        setProgressMap(newMap);
      } catch (err) {
        console.error("Failed to load path", err);
      } finally {
        setLoading(false);
      }
    };
    fetchPath();
  }, [selectedPathId]);

  const toggleProgress = async (mainIdx, mainName, subIdx, subName) => {
    const key = `${mainIdx}_${subIdx}`;
    const currentlyDone = !!progressMap[key];
    const newDone = !currentlyDone;

    // Optimistic UI update
    setProgressMap(prev => ({ ...prev, [key]: newDone }));

    try {
      await updateProgress({
        path_id: selectedPathId,
        main_idx: mainIdx,
        main_name: mainName,
        sub_idx: subIdx,
        sub_name: subName,
        is_done: newDone
      });
      // Refresh stats if setting to true to catch streak bumps
      if (newDone) {
        const newStats = await getStats();
        setStats(newStats);
      }
    } catch (err) {
      console.error("Failed to update progress", err);
      // Revert on error
      setProgressMap(prev => ({ ...prev, [key]: currentlyDone }));
    }
  };

  // Calculate overall progress %
  let totalItems = 0;
  let doneItems = 0;
  if (currentPath) {
    currentPath.forEach(main => {
      main.subtopics.forEach(sub => {
        totalItems++;
        if (progressMap[`${main.idx}_${sub.idx}`]) doneItems++;
      });
    });
  }
  const pct = totalItems > 0 ? Math.round((doneItems / totalItems) * 100) : 0;

  if (paths.length === 0 && !loading) {
    return (
      <div className="animate-fade-in" style={{ textAlign: 'center', paddingTop: '4rem' }}>
        <h2>No paths found</h2>
        <p style={{ color: 'var(--text-secondary)' }}>Go to the Home page to generate your first learning path.</p>
      </div>
    );
  }

  return (
    <div className="animate-fade-in">
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '2rem' }}>
        <div className="card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.1em' }}>Current Streak</div>
          <div style={{ fontSize: '3rem', fontWeight: 900, color: 'var(--accent-gold)' }}>{stats.streak} <span style={{ fontSize: '1.5rem' }}>🔥</span></div>
        </div>
        <div className="card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.1em' }}>Total Study Days</div>
          <div style={{ fontSize: '3rem', fontWeight: 900, color: 'var(--accent-gold)' }}>{stats.total_days}</div>
        </div>
      </div>

      <div className="card" style={{ marginBottom: '2rem' }}>
        <div className="input-group" style={{ marginBottom: 0 }}>
          <label>Select Path to Track</label>
          <select value={selectedPathId} onChange={e => setSelectedPathId(e.target.value)}>
            {paths.map(p => (
              <option key={p.id} value={p.id}>{p.topic} ({p.level})</option>
            ))}
          </select>
        </div>

        <div style={{ marginTop: '1.5rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
            <span style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>Overall Progress</span>
            <span style={{ fontSize: '0.9rem', fontWeight: 'bold', color: 'var(--accent-gold)' }}>{pct}%</span>
          </div>
          <div className="progress-container">
            <div className="progress-bar" style={{ width: `${pct}%` }}></div>
          </div>
        </div>
      </div>

      {loading && <div style={{ textAlign: 'center', padding: '2rem', color: 'var(--accent-gold)' }}>Loading path data...</div>}

      {!loading && currentPath && (
        <div className="animate-fade-in">
          {currentPath.map(main => {
            const mainTotal = main.subtopics.length;
            const mainDone = main.subtopics.filter(s => progressMap[`${main.idx}_${s.idx}`]).length;
            const mainPct = mainTotal > 0 ? Math.round((mainDone / mainTotal) * 100) : 0;

            return (
              <div key={main.idx} className="card" style={{ marginBottom: '1rem', padding: '1.5rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                  <h3 style={{ fontSize: '1.2rem', margin: 0 }}>{main.idx + 1}. {main.title}</h3>
                  <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{mainPct}%</span>
                </div>
                
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                  {main.subtopics.map(sub => {
                    const isDone = !!progressMap[`${main.idx}_${sub.idx}`];
                    return (
                      <label key={sub.idx} style={{ 
                        display: 'flex', alignItems: 'center', gap: '10px', 
                        cursor: 'pointer', padding: '0.5rem 0.75rem', borderRadius: 'var(--radius-sm)',
                        background: isDone ? 'var(--accent-gold-dim)' : 'transparent',
                        transition: 'var(--transition)', textTransform: 'none', letterSpacing: 'normal'
                      }}>
                        <input 
                          type="checkbox" 
                          checked={isDone}
                          onChange={() => toggleProgress(main.idx, main.title, sub.idx, sub.title)}
                          style={{ width: '18px', height: '18px', accentColor: 'var(--accent-gold)', cursor: 'pointer' }}
                        />
                        <span style={{ 
                          fontSize: '1rem', fontWeight: 400, color: isDone ? 'var(--accent-gold)' : 'var(--text-primary)',
                          textDecoration: isDone ? 'line-through' : 'none', flex: 1
                        }}>
                          {sub.title}
                        </span>
                      </label>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
