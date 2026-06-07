import { useState } from 'react';
import { generatePath } from '../api';

export default function Home() {
  const [topic, setTopic] = useState('');
  const [level, setLevel] = useState('Beginner');
  const [duration, setDuration] = useState('30 days');
  
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const handleGenerate = async () => {
    if (!topic.trim()) {
      setError('Please enter a topic.');
      return;
    }
    setError('');
    setLoading(true);
    setResult(null);
    try {
      const data = await generatePath({ topic: topic.trim(), level, duration });
      setResult(data);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'An error occurred.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="animate-fade-in">
      <div className="hero">
        <div className="hero-badge">AI Powered</div>
        <h1>Learn Anything<br/><span>Structured.</span></h1>
        <p>Enter a topic. Get a complete learning path — tracked as you go.</p>
      </div>

      <div className="card" style={{ marginBottom: '2rem' }}>
        <div className="input-group">
          <label>Topic</label>
          <input 
            type="text" 
            placeholder="e.g. Machine Learning, Guitar, Web Dev..." 
            value={topic} 
            onChange={e => setTopic(e.target.value)}
          />
        </div>
        
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.5rem' }}>
          <div className="input-group" style={{ marginBottom: 0 }}>
            <label>Level</label>
            <select value={level} onChange={e => setLevel(e.target.value)}>
              <option>Beginner</option>
              <option>Intermediate</option>
              <option>Advanced</option>
            </select>
          </div>
          <div className="input-group" style={{ marginBottom: 0 }}>
            <label>Duration</label>
            <select value={duration} onChange={e => setDuration(e.target.value)}>
              <option>7 days</option>
              <option>14 days</option>
              <option>21 days</option>
              <option>30 days</option>
            </select>
          </div>
        </div>

        {error && <div style={{ color: 'var(--accent-red)', marginBottom: '1rem', fontSize: '0.9rem' }}>{error}</div>}

        <button className="btn btn-primary" style={{ width: '100%' }} onClick={handleGenerate} disabled={loading}>
          {loading ? 'Generating...' : 'Generate Learning Path →'}
        </button>
      </div>

      {result && (
        <div className="animate-fade-in">
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '1.5rem' }}>
            <span style={{ fontSize: '10px', fontWeight: 600, letterSpacing: '0.15em', textTransform: 'uppercase', color: 'var(--accent-gold)', background: 'var(--accent-gold-dim)', border: '1px solid var(--accent-gold-border)', padding: '4px 12px', borderRadius: '100px' }}>Your Path</span>
            <span className="badge-success">✓ Saved to tracker</span>
          </div>
          <h2 style={{ fontSize: '1.8rem', marginBottom: '1.5rem' }}>{result.topic}</h2>

          <div className="card" style={{ marginBottom: '2rem' }}>
            {result.parsed_path && result.parsed_path.map(main => (
              <div key={main.idx} style={{ marginBottom: '1.5rem' }}>
                <h3 style={{ fontSize: '1.2rem', marginBottom: '0.5rem' }}>{main.idx + 1}. {main.title}</h3>
                <ul style={{ paddingLeft: '1.5rem', color: 'var(--text-secondary)' }}>
                  {main.subtopics.map(sub => (
                    <li key={sub.idx} style={{ marginBottom: '0.25rem' }}>{sub.title}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>

          {result.videos && result.videos.length > 0 && (
            <div>
              <div style={{ fontSize: '10px', fontWeight: 600, letterSpacing: '0.15em', textTransform: 'uppercase', color: 'var(--text-secondary)', marginBottom: '1rem' }}>
                📺 Recommended Videos
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {result.videos.map((vid, idx) => (
                  <a key={idx} href={vid.url} target="_blank" rel="noreferrer" className="card" style={{ display: 'flex', alignItems: 'center', gap: '14px', padding: '1rem 1.2rem', textDecoration: 'none' }}>
                    <div style={{ fontFamily: '"Playfair Display", serif', fontSize: '1.4rem', fontWeight: 700, color: 'var(--accent-gold-border)', minWidth: '28px' }}>
                      0{idx + 1}
                    </div>
                    <div>
                      <div style={{ fontSize: '0.9rem', fontWeight: 500, color: 'var(--text-primary)', lineHeight: 1.4 }}>{vid.title}</div>
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '3px' }}>{vid.channel}</div>
                    </div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--accent-gold)', marginLeft: 'auto', whiteSpace: 'nowrap' }}>Watch →</div>
                  </a>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
