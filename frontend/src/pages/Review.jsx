import { useState, useRef, useEffect } from 'react';
import { submitReview, getPaths } from '../api';
import { UploadCloud } from 'lucide-react';

const ASSIGNMENT_TYPES = [
    "Assignment", "Lab Report", "Essay", "Notes / Summary",
    "Code Submission", "Research Paper", "Case Study", "Project Report"
];

export default function Review() {
  const [file, setFile] = useState(null);
  const [subject, setSubject] = useState('');
  const [assignmentType, setAssignmentType] = useState('Assignment');
  const [paths, setPaths] = useState([]);
  
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  
  const fileInputRef = useRef(null);

  useEffect(() => {
    getPaths().then(data => {
      setPaths(data);
      if(data.length > 0 && !subject) setSubject(data[0].topic);
    });
  }, []);

  const handleUploadClick = () => {
    fileInputRef.current?.click();
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      setFile(e.target.files[0]);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) {
      setError('Please select a file first.');
      return;
    }
    if (!subject.trim()) {
      setError('Please enter or select a subject.');
      return;
    }

    setError('');
    setLoading(true);
    setResult(null);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('subject', subject);
    formData.append('assignment_type', assignmentType);
    
    // Link to path if the subject matches
    const matchedPath = paths.find(p => p.topic.toLowerCase() === subject.toLowerCase());
    if (matchedPath) {
      formData.append('path_id', matchedPath.id);
    }

    try {
      const data = await submitReview(formData);
      setResult(data.review);
      setFile(null); // Clear file after success
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'An error occurred during review.');
    } finally {
      setLoading(false);
    }
  };

  const gradeColor = (score) => {
    if (score >= 80) return 'var(--accent-green)';
    if (score >= 60) return 'var(--accent-gold)';
    return 'var(--accent-red)';
  };

  return (
    <div className="animate-fade-in">
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ margin: 0 }}>AI Reviewer</h1>
        <p style={{ color: 'var(--text-secondary)' }}>Upload your work for instant academic feedback.</p>
      </div>

      <div className="card" style={{ marginBottom: '2rem' }}>
        <form onSubmit={handleSubmit}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.5rem' }}>
            <div className="input-group" style={{ marginBottom: 0 }}>
              <label>Subject</label>
              <input 
                type="text" 
                value={subject} 
                onChange={e => setSubject(e.target.value)}
                placeholder="e.g. Machine Learning"
                list="path-suggestions"
              />
              <datalist id="path-suggestions">
                {paths.map(p => <option key={p.id} value={p.topic} />)}
              </datalist>
            </div>
            <div className="input-group" style={{ marginBottom: 0 }}>
              <label>Assignment Type</label>
              <select value={assignmentType} onChange={e => setAssignmentType(e.target.value)}>
                {ASSIGNMENT_TYPES.map(type => (
                  <option key={type} value={type}>{type}</option>
                ))}
              </select>
            </div>
          </div>

          <div 
            onClick={handleUploadClick}
            style={{ 
              border: '2px dashed var(--border-color)', 
              borderRadius: 'var(--radius-lg)', 
              padding: '3rem 2rem', 
              textAlign: 'center', 
              cursor: 'pointer',
              background: 'var(--bg-primary)',
              transition: 'var(--transition)',
              marginBottom: '1.5rem'
            }}
            onMouseOver={e => e.currentTarget.style.borderColor = 'var(--accent-gold)'}
            onMouseOut={e => e.currentTarget.style.borderColor = 'var(--border-color)'}
          >
            <input 
              type="file" 
              ref={fileInputRef} 
              style={{ display: 'none' }} 
              onChange={handleFileChange}
              accept=".txt,.md,.pdf,.png,.jpg,.jpeg"
            />
            <UploadCloud size={48} color={file ? 'var(--accent-gold)' : 'var(--text-muted)'} style={{ margin: '0 auto 1rem' }} />
            <h3 style={{ marginBottom: '0.5rem', color: file ? 'var(--text-primary)' : 'var(--text-secondary)' }}>
              {file ? file.name : 'Click to select a file'}
            </h3>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', margin: 0 }}>
              Supported: .txt, .md, .pdf, .png, .jpg
            </p>
          </div>

          {error && <div style={{ color: 'var(--accent-red)', marginBottom: '1rem', fontSize: '0.9rem' }}>{error}</div>}

          <button className="btn btn-primary" style={{ width: '100%' }} type="submit" disabled={loading || !file}>
            {loading ? 'Analyzing & Reviewing...' : 'Upload & Review'}
          </button>
        </form>
      </div>

      {result && (
        <div className="card animate-fade-in">
          <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
            <div style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.1em' }}>Score</div>
            <div style={{ fontSize: '4rem', fontWeight: 900, color: gradeColor(result.score), lineHeight: 1 }}>{result.score}%</div>
            <div style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', marginTop: '0.5rem' }}>Grade: {result.grade}</div>
          </div>

          <p style={{ fontSize: '1.1rem', marginBottom: '2rem', textAlign: 'center', maxWidth: '600px', margin: '0 auto 2rem' }}>
            "{result.summary}"
          </p>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '2rem' }}>
            <div style={{ background: 'var(--accent-green-bg)', padding: '1.5rem', borderRadius: 'var(--radius-md)' }}>
              <h4 style={{ color: 'var(--accent-green)', marginBottom: '1rem' }}>Strengths</h4>
              <ul style={{ paddingLeft: '1.2rem', margin: 0 }}>
                {result.strengths?.map((s, i) => <li key={i} style={{ marginBottom: '0.5rem' }}>{s}</li>)}
              </ul>
            </div>
            <div style={{ background: '#3d1616', padding: '1.5rem', borderRadius: 'var(--radius-md)' }}>
              <h4 style={{ color: 'var(--accent-red)', marginBottom: '1rem' }}>Areas to Improve</h4>
              <ul style={{ paddingLeft: '1.2rem', margin: 0 }}>
                {result.improvements?.map((s, i) => <li key={i} style={{ marginBottom: '0.5rem' }}>{s}</li>)}
              </ul>
            </div>
          </div>

          {result.detailed_feedback && result.detailed_feedback.length > 0 && (
            <div style={{ marginBottom: '2rem' }}>
              <h3 style={{ marginBottom: '1rem', fontSize: '1.2rem' }}>Detailed Feedback</h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                {result.detailed_feedback.map((item, idx) => (
                  <div key={idx} style={{ background: 'var(--bg-primary)', border: '1px solid var(--border-color)', padding: '1rem', borderRadius: 'var(--radius-sm)' }}>
                    <div style={{ fontWeight: 600, color: 'var(--accent-gold)', marginBottom: '0.25rem' }}>{item.aspect}</div>
                    <div style={{ fontSize: '0.95rem' }}>{item.comment}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {result.next_steps && result.next_steps.length > 0 && (
            <div style={{ background: 'var(--bg-tertiary)', padding: '1.5rem', borderRadius: 'var(--radius-md)' }}>
              <h3 style={{ marginBottom: '1rem', fontSize: '1.2rem' }}>Next Steps</h3>
              <ul style={{ paddingLeft: '1.2rem', margin: 0 }}>
                {result.next_steps.map((step, idx) => (
                  <li key={idx} style={{ marginBottom: '0.5rem' }}>{step}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
