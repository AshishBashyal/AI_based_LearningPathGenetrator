# Complete System Design & Code Reference
**Project:** AI-Based Learning Path Generator

---

## PART 1: SYSTEM OVERVIEW & DESIGN

### 1. What We Did
We successfully migrated a legacy monolithic Streamlit application into a modern, production-grade web application architecture. 
- **Before:** The UI, Database, and API logic were tangled together in a single Python script.
- **After:** We split the application into a **Frontend (React)** and a **Backend (FastAPI)**. They now communicate seamlessly over a network using JSON.

### 2. How the System is Designed
The architecture follows the **Separation of Concerns** principle:
*   **Presentation Layer (Frontend):** Built with React and Vite. It is responsible *only* for rendering the UI, handling user clicks, and sending/receiving data. It knows nothing about the database.
*   **Controller Layer (Backend Router):** Built with FastAPI (`main.py`). It acts as a traffic controller. It listens for HTTP requests from the React frontend, validates them, and routes them to the correct Python module.
*   **Service & Data Layer (Backend Logic):** Modules like `api.py` (external API calls), `prompts.py` (AI instructions), and `database.py` (SQLite persistence). These handle the heavy lifting.
*   **External APIs:** Groq (Llama 3.1) for AI generation/grading, and YouTube Data API for video retrieval.

### 3. How We Can Improve (With Example)
To take this to the next level, the biggest improvement would be adding **User Authentication**. Currently, the app assumes a single user. 
**Improvement:** Implement JWT (JSON Web Tokens) Authentication.

**Example Implementation Concept:**
1.  **Backend:** Create a `/login` endpoint in FastAPI that accepts an email/password, hashes the password, checks the database, and returns a signed JWT token.
2.  **Frontend:** React receives the token and stores it in the browser's `localStorage`.
3.  **Future Requests:** Every time React asks for learning paths (e.g., `axios.get('/paths')`), it attaches the token in the headers:
    ```javascript
    // Example of attaching an auth token
    api.interceptors.request.use(config => {
      const token = localStorage.getItem('token');
      if (token) config.headers.Authorization = `Bearer ${token}`;
      return config;
    });
    ```
4.  **Database:** Update SQLite to link every `path_id` to a `user_id`, ensuring users only see their own learning paths.

---

## PART 2: CODE FUNCTIONALITY & USE CASES

Below is a detailed breakdown of the exact code used to make this system work, and the specific use case for each component.

### A. The Backend Service

#### 1. The Traffic Controller: `backend/main.py`
**Use Case:** This is the entry point for the backend. It defines the URLs (Endpoints) that the frontend is allowed to talk to.
**Key Code:**
```python
@app.post("/api/paths")
def create_path(req: GeneratePathRequest):
    # 1. Calls api.py to get the AI string
    path_text = generate_learning_path(req.topic)
    # 2. Calls database.py to save it to disk
    path_id = save_learning_path(req.topic, path_text, req.level, req.duration)
    # 3. Returns JSON back to React
    return {"path_id": path_id, "topic": req.topic, "raw_text": path_text}
```

#### 2. The AI Brain: `backend/api.py` & `backend/prompts.py`
**Use Case:** `api.py` is the only file allowed to talk to the outside world (Groq & YouTube). `prompts.py` stores the exact psychological framing used to manipulate the AI into returning strict JSON formats.
**Key Code:**
```python
def call_ai_model(prompt: str) -> str:
    # Connects to Groq cloud using the hidden .env API key
    client = Groq(api_key=GROQ_API_KEY)
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content.strip()
```

#### 3. The Memory: `backend/database.py`
**Use Case:** Houses all SQL queries. By keeping all SQL in one file, we ensure the database structure is respected and prevents data corruption.
**Key Code:**
```python
def save_submission(subject, assignment_type, file_name, file_type, score, grade, feedback_json, path_id=None):
    # Inserts an AI graded file into the SQLite database permanently
    conn = _connect()
    conn.execute(
        """INSERT INTO submissions (path_id, subject, assignment_type, file_name, file_type, score, grade, feedback_json)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (path_id, subject, assignment_type, file_name, file_type, score, grade, feedback_json),
    )
    conn.commit()
    conn.close()
```

#### 4. The OCR Engine: `backend/reviewer.py`
**Use Case:** A complex script that figures out what kind of file a user uploaded, extracts the text (even reading images using Llama Vision), and sends that text to Groq for academic grading.

---

### B. The Frontend Application (React)

#### 1. The Bridge: `frontend/src/api.js`
**Use Case:** Abstracting network requests so React components don't have to worry about URLs or headers.
**Key Code:**
```javascript
import axios from 'axios';
export const api = axios.create({ baseURL: 'http://localhost:8000/api' });

// When React calls getPaths(), axios shoots a GET request to FastAPI
export const getPaths = () => api.get('/paths').then(res => res.data);
```

#### 2. The Skeleton: `frontend/src/App.jsx`
**Use Case:** Defines the static Sidebar and uses `react-router-dom` to swap the main content area seamlessly.
**Key Code:**
```javascript
<main className="main-content">
  <Routes>
    {/* If URL is /progress, render the Progress component */}
    <Route path="/progress" element={<Progress />} /> 
    <Route path="/tasks" element={<Tasks />} />
  </Routes>
</main>
```

#### 3. Data Generation: `frontend/src/pages/Home.jsx`
**Use Case:** Takes user input (Topic, Level), triggers the backend AI generation, manages the "Loading..." state so the user knows something is happening, and parses the returned JSON into beautiful HTML cards.

#### 4. State Tracking: `frontend/src/pages/Progress.jsx`
**Use Case:** Fetches the saved path from the database. Uses "Optimistic UI Updates" (updating the screen instantly before the database confirms) to make checkbox ticking feel lightning fast.
**Key Code:**
```javascript
const toggleProgress = async (mainIdx, subIdx) => {
    // 1. Instantly check the box on screen
    setProgressMap(prev => ({ ...prev, [key]: newDone }));
    try {
        // 2. Quietly tell the database to update in the background
        await updateProgress({ path_id: selectedPathId, is_done: newDone });
    } catch (err) {
        // 3. If the internet fails, uncheck the box and throw an error
        setProgressMap(prev => ({ ...prev, [key]: currentlyDone }));
    }
};
```

#### 5. Interactive Quizzes: `frontend/src/pages/Tasks.jsx`
**Use Case:** The most complex React component. It handles dynamic form generation. If the user wants an MCQ, it renders radio buttons. If they want an Essay, it renders a textarea. It prevents submission until all questions are answered.

#### 6. File Handling: `frontend/src/pages/Review.jsx`
**Use Case:** Allows users to upload binary files (PDFs, Images). Because files cannot be sent as standard JSON strings, this component uses `FormData` to package the file for the network transfer.
**Key Code:**
```javascript
const formData = new FormData();
formData.append('file', file); // Attaching the physical file
formData.append('subject', subject);
// Sending the packaged file to FastAPI
const data = await submitReview(formData);
```
