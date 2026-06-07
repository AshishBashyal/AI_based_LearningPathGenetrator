import { useState, useEffect } from 'react';
import { getPaths, getPath, generateQuiz, gradeMcq, gradeShort } from '../api';

export default function Tasks() {
  const [paths, setPaths] = useState([]);
  const [selectedPathId, setSelectedPathId] = useState('');
  const [currentPath, setCurrentPath] = useState(null);
  
  const [loading, setLoading] = useState(false);
  const [loadingLabel, setLoadingLabel] = useState('');
  
  // Quiz State
  const [activeQuiz, setActiveQuiz] = useState(null);
  const [mcqAnswers, setMcqAnswers] = useState({});
  const [shortAnswerText, setShortAnswerText] = useState('');
  const [quizResult, setQuizResult] = useState(null);

  useEffect(() => {
    getPaths().then(data => {
      setPaths(data);
      if(data.length > 0) setSelectedPathId(data[0].id);
    });
  }, []);

  useEffect(() => {
    if (!selectedPathId) return;
    getPath(selectedPathId).then(data => {
      setCurrentPath({ ...data.path, parsed: data.parsed_path });
      setActiveQuiz(null);
      setQuizResult(null);
    });
  }, [selectedPathId]);

  const handleGenerate = async (type, mainIdx, subIdx, subName) => {
    setLoadingLabel('Generating AI Quiz...');
    setLoading(true);
    setQuizResult(null);
    setMcqAnswers({});
    setShortAnswerText('');
    
    try {
      const data = await generateQuiz({
        subject: currentPath.topic,
        subtopic: subName,
        level: currentPath.level,
        type
      });
      setActiveQuiz({
        type,
        data,
        meta: { main_topic_idx: mainIdx, subtopic_idx: subIdx, subtopic_name: subName, subject: currentPath.topic }
      });
      window.scrollTo(0, 0);
    } catch(err) {
      alert("Failed to generate quiz. Try again.");
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const submitMcq = async () => {
    setLoadingLabel('Grading Answers...');
    setLoading(true);
    try {
      const result = await gradeMcq({
        questions: activeQuiz.data.questions,
        answers: mcqAnswers,
        path_id: selectedPathId,
        main_topic_idx: activeQuiz.meta.main_topic_idx,
        subtopic_idx: activeQuiz.meta.subtopic_idx,
        subtopic_name: activeQuiz.meta.subtopic_name,
        subject: activeQuiz.meta.subject
      });
      setQuizResult(result);
    } catch(err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const submitShort = async () => {
    setLoadingLabel('Analyzing Answer...');
    setLoading(true);
    try {
      const result = await gradeShort({
        question: activeQuiz.data.question,
        student_answer: shortAnswerText,
        path_id: selectedPathId,
        main_topic_idx: activeQuiz.meta.main_topic_idx,
        subtopic_idx: activeQuiz.meta.subtopic_idx,
        subtopic_name: activeQuiz.meta.subtopic_name,
        subject: activeQuiz.meta.subject
      });
      setQuizResult(result);
    } catch(err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const gradeColor = (score) => {
    if (score >= 80) return 'var(--accent-green)';
    if (score >= 60) return 'var(--accent-gold)';
    return 'var(--accent-red)';
  };

  if (paths.length === 0) {
    return <div style={{ textAlign: 'center', padding: '4rem' }}>No paths available. Generate one on the Home page!</div>;
  }

  return (
    <div className="animate-fade-in">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '2rem' }}>
        <div>
          <h1 style={{ margin: 0 }}>Knowledge Tasks</h1>
          <p style={{ color: 'var(--text-secondary)' }}>Test your understanding of specific subtopics.</p>
        </div>
        <div className="input-group" style={{ marginBottom: 0, minWidth: '250px' }}>
          <select value={selectedPathId} onChange={e => setSelectedPathId(e.target.value)}>
            {paths.map(p => (
              <option key={p.id} value={p.id}>{p.topic} ({p.level})</option>
            ))}
          </select>
        </div>
      </div>

      {loading && (
        <div className="card" style={{ textAlign: 'center', padding: '3rem', color: 'var(--accent-gold)', marginBottom: '2rem' }}>
          <h3>{loadingLabel}</h3>
          <p style={{ color: 'var(--text-secondary)' }}>Please wait a moment...</p>
        </div>
      )}

      {/* --- ACTIVE QUIZ INTERFACE --- */}
      {!loading && activeQuiz && !quizResult && (
        <div className="card animate-fade-in" style={{ marginBottom: '2rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', borderBottom: '1px solid var(--border-color)', paddingBottom: '1rem' }}>
            <div>
              <div style={{ fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--accent-gold)' }}>Current Task</div>
              <h2 style={{ fontSize: '1.5rem', margin: 0 }}>{activeQuiz.meta.subtopic_name}</h2>
            </div>
            <button className="btn btn-secondary" onClick={() => setActiveQuiz(null)}>Cancel</button>
          </div>

          {activeQuiz.type === 'mcq' && (
            <div>
              {activeQuiz.data.questions.map((q, idx) => (
                <div key={idx} style={{ marginBottom: '2rem' }}>
                  <h4 style={{ marginBottom: '1rem', fontSize: '1.1rem' }}>{idx + 1}. {q.question}</h4>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                    {Object.entries(q.options).map(([letter, text]) => {
                      const isSelected = mcqAnswers[idx] === letter;
                      return (
                        <label key={letter} style={{
                          display: 'flex', gap: '1rem', padding: '1rem',
                          background: isSelected ? 'var(--accent-gold-dim)' : 'var(--bg-primary)',
                          border: `1px solid ${isSelected ? 'var(--accent-gold)' : 'var(--border-color)'}`,
                          borderRadius: 'var(--radius-sm)', cursor: 'pointer', transition: 'var(--transition)'
                        }}>
                          <input 
                            type="radio" 
                            name={`q-${idx}`} 
                            checked={isSelected}
                            onChange={() => setMcqAnswers(prev => ({...prev, [idx]: letter}))}
                            style={{ accentColor: 'var(--accent-gold)', marginTop: '4px' }}
                          />
                          <span style={{ fontWeight: 600 }}>{letter})</span>
                          <span>{text}</span>
                        </label>
                      );
                    })}
                  </div>
                </div>
              ))}
              <button 
                className="btn btn-primary" 
                style={{ width: '100%' }}
                onClick={submitMcq}
                disabled={Object.keys(mcqAnswers).length !== activeQuiz.data.questions.length}
              >
                Submit Answers
              </button>
            </div>
          )}

          {activeQuiz.type === 'short' && (
            <div>
              <h4 style={{ marginBottom: '1.5rem', fontSize: '1.2rem', lineHeight: 1.5 }}>{activeQuiz.data.question.question}</h4>
              <textarea 
                rows="8"
                placeholder="Type your detailed answer here..."
                value={shortAnswerText}
                onChange={(e) => setShortAnswerText(e.target.value)}
                style={{ width: '100%', marginBottom: '1.5rem' }}
              />
              <button 
                className="btn btn-primary" 
                style={{ width: '100%' }}
                onClick={submitShort}
                disabled={shortAnswerText.trim().length < 10}
              >
                Submit for AI Review
              </button>
            </div>
          )}
        </div>
      )}

      {/* --- RESULTS INTERFACE --- */}
      {!loading && quizResult && (
        <div className="card animate-fade-in" style={{ marginBottom: '2rem' }}>
          <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
            <div style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.1em' }}>Score</div>
            <div style={{ fontSize: '4rem', fontWeight: 900, color: gradeColor(quizResult.score), lineHeight: 1 }}>{quizResult.score}%</div>
          </div>

          {activeQuiz.type === 'mcq' && (
            <div>
              {quizResult.results.map((res, idx) => (
                <div key={idx} style={{ padding: '1rem', background: res.is_correct ? 'var(--accent-green-bg)' : '#3d1616', borderLeft: `4px solid ${res.is_correct ? 'var(--accent-green)' : 'var(--accent-red)'}`, borderRadius: '4px', marginBottom: '1rem' }}>
                  <div style={{ fontWeight: 'bold', marginBottom: '0.5rem' }}>{idx + 1}. {res.question}</div>
                  <div style={{ fontSize: '0.9rem', marginBottom: '0.5rem' }}>
                    <span style={{ color: 'var(--text-secondary)' }}>You chose: </span>
                    <span style={{ color: res.is_correct ? 'var(--accent-green)' : 'var(--accent-red)' }}>{res.chosen}) {res.options[res.chosen]}</span>
                  </div>
                  {!res.is_correct && (
                    <div style={{ fontSize: '0.9rem', marginBottom: '0.5rem' }}>
                      <span style={{ color: 'var(--text-secondary)' }}>Correct answer: </span>
                      <span style={{ color: 'var(--accent-green)' }}>{res.correct}) {res.options[res.correct]}</span>
                    </div>
                  )}
                  <div style={{ fontSize: '0.9rem', color: 'var(--text-primary)', marginTop: '0.5rem', fontStyle: 'italic' }}>
                    💡 {res.explanation}
                  </div>
                </div>
              ))}
            </div>
          )}

          {activeQuiz.type === 'short' && (
            <div>
              <p style={{ fontSize: '1.1rem', marginBottom: '1.5rem' }}>{quizResult.feedback}</p>
              
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.5rem' }}>
                <div style={{ background: 'var(--accent-green-bg)', padding: '1rem', borderRadius: 'var(--radius-sm)' }}>
                  <h4 style={{ color: 'var(--accent-green)', marginBottom: '0.5rem' }}>Strengths</h4>
                  <ul style={{ paddingLeft: '1rem', fontSize: '0.9rem' }}>
                    {quizResult.strengths.map((s, i) => <li key={i}>{s}</li>)}
                  </ul>
                </div>
                <div style={{ background: '#3d1616', padding: '1rem', borderRadius: 'var(--radius-sm)' }}>
                  <h4 style={{ color: 'var(--accent-red)', marginBottom: '0.5rem' }}>Areas to Improve</h4>
                  <ul style={{ paddingLeft: '1rem', fontSize: '0.9rem' }}>
                    {quizResult.improvements.map((s, i) => <li key={i}>{s}</li>)}
                  </ul>
                </div>
              </div>

              <div style={{ background: 'var(--bg-primary)', padding: '1rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-color)' }}>
                <h4 style={{ color: 'var(--text-secondary)', marginBottom: '0.5rem', fontSize: '0.9rem', textTransform: 'uppercase' }}>Model Answer Reference</h4>
                <p style={{ fontSize: '0.9rem', color: 'var(--text-primary)' }}>{activeQuiz.data.question.model_answer}</p>
              </div>
            </div>
          )}

          <button className="btn btn-secondary" style={{ width: '100%', marginTop: '2rem' }} onClick={() => { setActiveQuiz(null); setQuizResult(null); }}>Back to Topics</button>
        </div>
      )}

      {/* --- TOPIC SELECTOR --- */}
      {!loading && !activeQuiz && currentPath && currentPath.parsed && (
        <div className="animate-fade-in">
          <p style={{ color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>Select a subtopic below to generate a custom task.</p>
          {currentPath.parsed.map(main => (
            <div key={main.idx} style={{ marginBottom: '2rem' }}>
              <h3 style={{ fontSize: '1.2rem', marginBottom: '1rem', color: 'var(--text-primary)' }}>{main.idx + 1}. {main.title}</h3>
              <div style={{ display: 'grid', gap: '1rem' }}>
                {main.subtopics.map(sub => (
                  <div key={sub.idx} className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '1.2rem 1.5rem' }}>
                    <div style={{ fontWeight: 500 }}>{sub.title}</div>
                    <div style={{ display: 'flex', gap: '0.5rem' }}>
                      <button className="btn btn-secondary" style={{ fontSize: '0.8rem', padding: '0.5rem 1rem' }} onClick={() => handleGenerate('mcq', main.idx, sub.idx, sub.title)}>
                        MCQ Quiz
                      </button>
                      <button className="btn btn-primary" style={{ fontSize: '0.8rem', padding: '0.5rem 1rem' }} onClick={() => handleGenerate('short', main.idx, sub.idx, sub.title)}>
                        Deep Question
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
