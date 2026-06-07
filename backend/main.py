from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import json

# Import logic from our modular files
from api import generate_learning_path, get_youtube_videos
from database import (
    save_learning_path, get_all_paths, get_path_by_id, delete_path,
    upsert_subtopic_progress, get_progress_for_path, get_streak, get_total_study_days,
    create_quiz_session, complete_quiz_session, get_quiz_history, get_quiz_stats,
    save_submission, get_submissions
)
from tasks import generate_mcqs, generate_deep_question, grade_mcqs, grade_short_answer
from reviewer import extract_text, review_submission
from progress import parse_learning_path

app = FastAPI(title="LearnPath API")

# Allow the React frontend to communicate with this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to the frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pydantic Models for Request Validation ---

class GeneratePathRequest(BaseModel):
    topic: str
    level: str = "Beginner"
    duration: str = "30 days"

class ProgressUpdateRequest(BaseModel):
    path_id: int
    main_idx: int
    main_name: str
    sub_idx: int
    sub_name: str
    is_done: bool

class GenerateQuizRequest(BaseModel):
    subject: str
    subtopic: str
    level: str = "Beginner"
    type: str # "mcq" or "short"

class GradeMCQRequest(BaseModel):
    questions: List[Dict[str, Any]]
    answers: Dict[int, str]
    path_id: int
    main_topic_idx: int
    subtopic_idx: int
    subtopic_name: str
    subject: str

class GradeShortRequest(BaseModel):
    question: Dict[str, Any]
    student_answer: str
    path_id: int
    main_topic_idx: int
    subtopic_idx: int
    subtopic_name: str
    subject: str


# --- Routes ---

@app.get("/")
def read_root():
    return {"message": "LearnPath API is running!"}

# -- Paths --

@app.post("/api/paths")
def create_path(req: GeneratePathRequest):
    if not req.topic.strip():
        raise HTTPException(status_code=400, detail="Topic is required")
        
    path_text = generate_learning_path(req.topic)
    if path_text.startswith("[Groq error]") or path_text.startswith("Error:"):
        raise HTTPException(status_code=500, detail=path_text)
        
    path_id = save_learning_path(req.topic, path_text, req.level, req.duration)
    videos = get_youtube_videos(f"{req.topic} tutorial {req.level.lower()}")
    
    # Parse immediately so frontend gets the structured data
    parsed_path = parse_learning_path(path_text)
    
    return {
        "path_id": path_id, 
        "topic": req.topic, 
        "parsed_path": parsed_path, 
        "raw_text": path_text,
        "videos": videos
    }

@app.get("/api/paths")
def list_paths():
    return get_all_paths()

@app.get("/api/paths/{path_id}")
def get_path(path_id: int):
    path_data = get_path_by_id(path_id)
    if not path_data:
        raise HTTPException(status_code=404, detail="Path not found")
        
    # Get progress dict and restructure it for the frontend
    progress_raw = get_progress_for_path(path_id)
    # Convert tuple keys to string keys for JSON serialization
    progress_json = {f"{k[0]}_{k[1]}": v for k, v in progress_raw.items()}
    
    return {
        "path": path_data,
        "parsed_path": parse_learning_path(path_data["path_text"]),
        "progress": progress_json
    }

@app.delete("/api/paths/{path_id}")
def remove_path(path_id: int):
    delete_path(path_id)
    return {"message": "Deleted"}

# -- Progress & Stats --

@app.post("/api/progress")
def update_progress(req: ProgressUpdateRequest):
    upsert_subtopic_progress(
        req.path_id, req.main_idx, req.main_name, req.sub_idx, req.sub_name, req.is_done
    )
    return {"message": "Progress updated"}

@app.get("/api/stats")
def get_stats():
    return {
        "streak": get_streak(),
        "total_days": get_total_study_days()
    }

# -- Quizzes --

@app.post("/api/quiz/generate")
def generate_quiz(req: GenerateQuizRequest):
    try:
        if req.type == "mcq":
            return {"questions": generate_mcqs(req.subject, req.subtopic, req.level)}
        elif req.type == "short":
            return {"question": generate_deep_question(req.subject, req.subtopic, req.level)}
        else:
            raise HTTPException(status_code=400, detail="Invalid quiz type")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/quiz/grade/mcq")
def grade_mcq_session(req: GradeMCQRequest):
    # Grade it
    result = grade_mcqs(req.questions, req.answers)
    
    # Save session
    session_id = create_quiz_session(
        req.path_id, req.main_topic_idx, req.subtopic_idx, req.subtopic_name,
        "MCQ", req.subject, json.dumps(req.questions)
    )
    complete_quiz_session(
        session_id, json.dumps(req.answers), result["score"], json.dumps(result), req.path_id
    )
    return result

@app.post("/api/quiz/grade/short")
def grade_short_session(req: GradeShortRequest):
    # Grade it
    result = grade_short_answer(req.question, req.student_answer)
    
    # Save session
    session_id = create_quiz_session(
        req.path_id, req.main_topic_idx, req.subtopic_idx, req.subtopic_name,
        "Short Answer", req.subject, json.dumps(req.question)
    )
    complete_quiz_session(
        session_id, json.dumps({"student_answer": req.student_answer}), 
        result["score"], json.dumps(result), req.path_id
    )
    return result

# -- Reviews --

@app.post("/api/review")
async def review_file(
    file: UploadFile = File(...),
    subject: str = Form(...),
    assignment_type: str = Form(...),
    path_id: Optional[int] = Form(None)
):
    try:
        contents = await file.read()
        extracted_text = extract_text(contents, file.content_type, file.filename)
        
        review_data = review_submission(extracted_text, subject, assignment_type)
        
        # Save to database
        save_submission(
            subject=subject,
            assignment_type=assignment_type,
            file_name=file.filename,
            file_type=file.content_type,
            score=review_data.get("score"),
            grade=review_data.get("grade"),
            feedback_json=json.dumps(review_data),
            path_id=path_id
        )
        
        return {"extracted_text": extracted_text, "review": review_data}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/review/{path_id}")
def get_reviews(path_id: int):
    return get_submissions(path_id=path_id)
