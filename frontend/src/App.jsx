import { Routes, Route, NavLink } from 'react-router-dom';
import { Home as HomeIcon, BarChart2, CheckSquare, Search } from 'lucide-react';
import Home from './pages/Home';
import Progress from './pages/Progress';
import Tasks from './pages/Tasks';
import Review from './pages/Review';

export default function App() {
  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <aside className="sidebar">
        <div>
          <h2 className="sidebar-title">🎓 LearnPath</h2>
          <div className="sidebar-subtitle">AI-powered learning paths</div>
        </div>
        
        <nav className="nav-links">
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: '0.4rem', marginTop: '1rem' }}>
            Navigate
          </div>
          <NavLink to="/" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <HomeIcon size={18} /> Home
          </NavLink>
          <NavLink to="/progress" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <BarChart2 size={18} /> Progress Tracker
          </NavLink>
          <NavLink to="/tasks" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <CheckSquare size={18} /> Tasks
          </NavLink>
          <NavLink to="/review" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <Search size={18} /> Review
          </NavLink>
        </nav>
      </aside>

      {/* Main Content Area */}
      <main className="main-content">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/progress" element={<Progress />} />
          <Route path="/tasks" element={<Tasks />} />
          <Route path="/review" element={<Review />} />
        </Routes>
      </main>
    </div>
  );
}
