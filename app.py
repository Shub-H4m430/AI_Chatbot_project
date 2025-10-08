from flask import Flask, jsonify, request, send_from_directory, redirect, url_for, session, render_template, send_file, abort
from werkzeug.security import check_password_hash
from flask_cors import CORS
from models import *
from sqlalchemy import text
import re
import os
from flask_session import Session
import spacy
import joblib

nlp = spacy.load("en_core_web_sm")
try:
    intent_classifier = joblib.load('intent_classifier.joblib')
except FileNotFoundError:
    print("FATAL ERROR: 'intent_classifier.joblib' not found.")
    print("Please run your model training script first.")
    exit()

app = Flask(__name__)
CORS(app)
# A secret key is required to use sessions for user login
app.secret_key = 'Shubham@2005'

app.config['SESSION_TYPE'] = 'filesystem'  # Or 'redis', 'mongodb', etc.
Session(app)

# MySQL Config
# Default DB (chatbot)
app.config['SQLALCHEMY_DATABASE_URI'] = "mysql+pymysql://root:root@localhost/chatbot"
# Additional DBs
app.config['SQLALCHEMY_BINDS'] = {
    "student": "mysql+pymysql://root:root@localhost/student_doc",
    "global": "mysql+pymysql://root:root@localhost/college_chatbot"
}
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)



# ==============================================================================
# 2. NLP NORMALIZATION & SYNONYM MAPPING (NEW)
# This section adds the intelligence for handling variations in user input.
# ==============================================================================
SUBJECT_SYNONYMS = {
    "distributed system": ["ds", "distributed systems","DS"],
    "data warehousing and mining": ["dwm", "data warehousing mining"],
    "artificial intelligence": ["ai", "artificial intelegence"], # Handles misspelling
    "software engineering": ["se"],
    "cloud computing": ["ccl", "cloud computing lab"],
    "ds lab": ["ds_lab"],
    "dwm lab": ["dwm_lab"],
    "ai lab": ["ai_lab"]
}

FACULTY_SYNONYMS = {
    "divya surve": ["dn", "divya survey"],
    "Mahesh Khandle": ["mak", "mahesh", "prof mahesh", "mahesh khandale"]  # Added "khandale" as synonym
}

def _normalize_entities(kwargs):
    """Checks for known entities in regex results and normalizes them."""
    if 'subject' in kwargs:
        canonical_subject = _find_canonical_name(kwargs['subject'], SUBJECT_SYNONYMS)
        if canonical_subject:
            kwargs['subject'] = canonical_subject
            
    if 'faculty' in kwargs:
        canonical_faculty = _find_canonical_name(kwargs['faculty'], FACULTY_SYNONYMS)
        if canonical_faculty:
            kwargs['faculty'] = canonical_faculty
            
    return kwargs

def _find_canonical_name(text, synonyms_map):
    """Helper to find the standard name for an entity using the synonym maps."""
    text_lower = text.lower()
    for canonical_name, synonyms in synonyms_map.items():
        if re.search(r'\b' + re.escape(canonical_name) + r'\b', text_lower):
            return canonical_name
        for synonym in synonyms:
            if re.search(r'\b' + re.escape(synonym) + r'\b', text_lower):
                return canonical_name
    return None


# ==============================================================================
# 3. NLP ENTITY EXTRACTION FUNCTIONS (NEW)
# These functions extract specific details (entities) from the user's sentence.
# ==============================================================================
def _extract_day(doc):
    days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    for token in doc:
        if token.lemma_.lower() in days:
            return token.lemma_.lower()
    return None

def _extract_subject(doc):
    canonical_subject = _find_canonical_name(doc.text, SUBJECT_SYNONYMS)
    if canonical_subject:
        return canonical_subject
    
    # --- FIX APPLIED HERE ---
    # Convert generator to a list to allow indexing
    noun_chunks_list = list(doc.noun_chunks)
    if noun_chunks_list:
        return noun_chunks_list[-1].text # Fallback to last noun phrase
    return ""

def _extract_faculty(doc):
    canonical_faculty = _find_canonical_name(doc.text, FACULTY_SYNONYMS)
    if canonical_faculty:
        return canonical_faculty
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            return ent.text
            
    # --- FIX APPLIED HERE ---
    # Convert generator to a list to allow indexing
    noun_chunks_list = list(doc.noun_chunks)
    if noun_chunks_list:
        return noun_chunks_list[-1].text # Fallback to last noun phrase
    return ""



# ------------------- Credential Validation -------------------
def validation_credentials(roll_no, password):
    """
    Validates user credentials against the database using SQLAlchemy.
    On success, returns the student object. On failure, returns None.
    """
    try:
        # Fetch the student from the database by roll number
        student = Student.query.filter_by(roll_no=roll_no).first()

        # Check if a student was found and if the password hash matches
        if student and check_password_hash(student.password, password):
            return student  # <-- Return the whole student object on success
            
    except Exception as e:
        # Log the error for debugging purposes
        print(f"Database error during login: {e}")
        return None
        
    # If no student is found or password doesn't match, return None
    return None

def extract_branch_division():
    roll_no = session.get("roll_no", "").strip()

    match = re.search(r"(\d+[A-Z])(\d+)([A-Z]+)$", roll_no, re.I)
    if match:
        division = match.group(1)[-1].upper()
        branch = match.group(3).upper()
        return roll_no, branch, division

    return roll_no, None, None



def unknown_handler(sentence=""):
    return {
        "error": "I am sorry, I don't understand that question.",
        "original": sentence
    }


# ------------------- Handler Functions -------------------

def get_timetable_by_day(day):
    """Fetches the full timetable for a specific day."""
    query_str = """
        SELECT 
            tt.start_time, s.subject_name, f.faculty_name, tt.room_code
        FROM timetable AS tt
        JOIN subjects AS s ON tt.subject_code = s.subject_code
        JOIN faculty AS f ON tt.faculty_code = f.faculty_code
        WHERE LOWER(tt.day_name) = LOWER(:day)
        ORDER BY tt.start_time ASC;
    """
    result = db.session.execute(text(query_str), {"day": day}).fetchall()
    
    # --- FIX APPLIED HERE ---
    # Process the results to make them JSON-friendly
    timetable_data = []
    for row in result:
        # Convert the row to a mutable dictionary
        row_dict = dict(row._mapping)
        
        # Explicitly convert the 'start_time' object to a string
        if 'start_time' in row_dict and row_dict['start_time'] is not None:
            row_dict['start_time'] = str(row_dict['start_time'])
            
        timetable_data.append(row_dict)
        
    return timetable_data


def faculty_with_subjects(columns, table, related):
    table_mapping = {"faculties": "faculty", "subjects": "subjects"}
    column_mapping = {
        "name": "faculty_name",
        "subject": "subject_name",
        "email": "email",
        "phone": "phone"
    }
    faculty_col = column_mapping.get(columns, columns)

    query_str = f"""
    SELECT DISTINCT f.{faculty_col} AS faculty, s.subject_name AS subject
    FROM {table_mapping[table]} f
    JOIN timetable t ON f.faculty_code = t.faculty_code
    JOIN {table_mapping[related]} s ON s.subject_code = t.subject_code;
    """
    result = db.session.execute(text(query_str)).fetchall()
    return [{"faculty": r.faculty, "subject": r.subject} for r in result]

def faculty_by_subject(subject):
    query_str = """
    SELECT DISTINCT f.faculty_name AS faculty
    FROM faculty f
    JOIN timetable t ON f.faculty_code = t.faculty_code
    JOIN subjects s ON s.subject_code = t.subject_code
    WHERE LOWER(s.subject_name) LIKE :subject
    """
    result = db.session.execute(
        text(query_str), {"subject": f"%{subject.lower()}%"}
    ).fetchall()
    return [{"faculty": r.faculty} for r in result]

def email_of_faculty(faculty):
    query_str = "SELECT email FROM faculty WHERE LOWER(faculty_name) LIKE :faculty"
    result = db.session.execute(
        text(query_str), {"faculty": f"%{faculty.lower()}%"}
    ).fetchall()
    return [{"email": r.email} for r in result]

def list_all_faculty():
    query_str = "SELECT faculty_name AS faculty FROM faculty"
    result = db.session.execute(text(query_str)).fetchall()
    return [{"faculty": r.faculty} for r in result]

def faculty_lab_sessions():
    query_str = """
    SELECT DISTINCT f.faculty_name AS faculty
    FROM faculty f
    JOIN timetable t ON f.faculty_code = t.faculty_code
    WHERE t.is_lab_session = 1
    """
    result = db.session.execute(text(query_str)).fetchall()
    return [{"faculty": r.faculty} for r in result]

def subjects_on_day(day):
    query_str = """
    SELECT DISTINCT s.subject_name AS subject
    FROM subjects s
    JOIN timetable t ON s.subject_code = t.subject_code
    WHERE LOWER(t.day_name) LIKE :day
    """
    result = db.session.execute(
        text(query_str), {"day": f"%{day.lower()}%"}
    ).fetchall()
    return [{"subject": r.subject} for r in result]

def credits_of_subject(subject):
    subject = subject.strip().rstrip("?")
    query_str = "SELECT credits FROM subjects WHERE LOWER(subject_name) LIKE :subject"
    result = db.session.execute(
        text(query_str), {"subject": f"%{subject.lower()}%"}
    ).fetchall()
    return [{"credits": r.credits} for r in result]

def all_lab_subjects():
    query_str = "SELECT subject_name AS subject FROM subjects WHERE LOWER(subject_type) = 'lab'"
    result = db.session.execute(text(query_str)).fetchall()
    return [{"subject": r.subject} for r in result]

def classroom_by_subject(subject):
    query_str = """
    SELECT DISTINCT r.room_code AS room
    FROM timetable t
    JOIN subjects s ON t.subject_code = s.subject_code
    JOIN classrooms r ON t.room_code = r.room_code
    WHERE LOWER(s.subject_name) LIKE LOWER(:subject)
    """
    result = db.session.execute(
        text(query_str), {"subject": f"%{subject}%"}
    ).fetchall()
    return [{"room": r.room} for r in result]

# ----------------- Queries from 'global' database ----------------------------------


def timetable_path_only(division=None, branch=None):
    if not division or not branch:
        return {"error": "Please specify both division and branch"}

    result = TimetableInfo.query.filter_by(
        division=division.upper(),
        branch=branch.upper()
    ).order_by(TimetableInfo.upload_date.desc()).first()

    if result and result.file_path:
        filename = os.path.basename(result.file_path)
        view_url = url_for("view_file", filename=filename, _external=True)
        return {"view_url": view_url}
    else:
        return {"error": "No timetable found for the specified division and branch"}

def get_notes_by_subject(subject=None):
    if not subject:
        return {"error": "Please specify a subject name"}

    try:
        # Normalize input to lowercase to match stored values
        search_subject = subject.lower()

        # Query the most recent matching note
        result = NotesInfo.query.filter(
            NotesInfo.subject.ilike(f"%{subject.lower().strip()}%")
        ).order_by(NotesInfo.upload_date.desc()).first()

        if result and result.file_path:
            filename = os.path.basename(result.file_path)
            view_url = url_for("view_file", filename=filename, _external=True)
            return {
                "subject": result.subject,
                "view_url": view_url,
                "message": f"Click to open notes for '{result.subject}'"
            }

        else:
            return {"error": f"No notes found for subject '{subject}'"}
    except Exception as e:
        print(f"Error fetching notes: {e}")
        return {"error": "An error occurred while retrieving the notes"}



# ==============================================================================
# 6. NLP INTENT-TO-HANDLER MAPPING (NEW)
# This dictionary connects the NLP model's output to your database functions.
# ==============================================================================
INTENT_HANDLERS = {
    "get_timetable": get_timetable_by_day,
    "find_faculty_by_subject": faculty_by_subject,
    "find_faculty_email": email_of_faculty,
    "get_subject_credits": credits_of_subject,
    "find_classroom": classroom_by_subject,
    "list_all_faculty": list_all_faculty,
    "get_notes": get_notes_by_subject,
    "all_lab_subjects": all_lab_subjects,
    # Add other intent -> function mappings here
}


# ==============================================================================
# 7. THE MAIN NLP HANDLER FUNCTION (NEW)
# This function orchestrates the NLP process.
# ==============================================================================
def nlp_handler(sentence):
    """
    Processes a sentence using the NLP model as a fallback.
    1. Predicts intent.
    2. Extracts entities using helper functions.
    3. Calls the appropriate handler from the INTENT_HANDLERS map.
    """
    # 1. Predict the intent
    intent = intent_classifier.predict([sentence])[0]
    handler = INTENT_HANDLERS.get(intent)
    
    if not handler:
        return unknown_handler(sentence)

    # 2. Extract entities
    doc = nlp(sentence)
    kwargs = {}

    if intent == 'get_timetable':
        day = _extract_day(doc)
        if day: kwargs['day'] = day
            
    elif intent in ['find_faculty_by_subject', 'get_subject_credits', 'find_classroom', 'get_notes']:
        subject = _extract_subject(doc)
        if subject: kwargs['subject'] = subject

    elif intent == 'find_faculty_email':
        faculty = _extract_faculty(doc)
        if faculty: kwargs['faculty'] = faculty
    
    # 3. Call the handler
    print(f"--> NLP routing to intent '{intent}' with args: {kwargs}")
    
    # Safety check: if the handler requires arguments but we found none, fail gracefully.
    if handler.__code__.co_argcount > 0 and not kwargs:
        return unknown_handler(sentence) 

    return handler(**kwargs) if kwargs else handler()



# ------------------- Patterns List -------------------
PATTERNS = [
    # NEW: Simple query for logged-in user's timetable
    # {"regex": r"(?:what is|what's|show|get|give me)\s*(?:my\s+)?timetable\s*\??$", "handler": timetable_for_logged_in_user},

    # Timetable queries: "timetable for monday", "monday's timetable", "what is the timetable for tuesday"
    {"regex": r"(?:what is|show me|get)?\s*(?:the\s+)?timetable for\s+(?P<day>\w+)", "handler": get_timetable_by_day},
    {"regex": r"(?:what is|show me|get)?\s*(?:the\s+)?(?P<day>\w+)'s\s+timetable", "handler": get_timetable_by_day},

    # Generic query for showing columns of a table
    {"regex": r"(?:show|list|what are)\s*(?:the\s+)?(?P<columns>\w+)\s+of\s+(?:all\s+)?(?P<table>\w+)(?:\s+(?:with|and)\s+(?:their\s+)?(?P<related>\w+))?", "handler": faculty_with_subjects},

    # Faculty by subject: "who teaches os", "faculty for operating systems"
    {"regex": r"(?:who teaches|who is the faculty for|which faculty teaches|faculty for)\s+(?P<subject>.+)", "handler": faculty_by_subject},
    
    # Email of faculty: "email of albus dumbledore", "what is dumbledore's email"
    {"regex": r"(?:what is|what's|give me)?\s*(?:the\s+)?email of\s+(?P<faculty>.+)", "handler": email_of_faculty},
    {"regex": r"(?P<faculty>.+)'s\s+email", "handler": email_of_faculty},

    # List all faculty: "list all faculty", "show me all the faculties"
    {"regex": r"(?:list|show|who are)\s+(?:me\s+)?all\s+(?:the\s+)?facult(?:y|ies)(?:\s+members)?", "handler": list_all_faculty},

    # Faculty for lab sessions: "who teaches labs", "list faculty for lab sessions"
    {"regex": r"(?:which faculty teaches|who teaches|list faculty for)\s+(?:lab|labs)(?:\s+sessions)?", "handler": faculty_lab_sessions},

    # Subjects on a given day: "subjects on monday", "monday subjects", "what subjects are taught on tuesday"
    {"regex": r"(?:what are the|which)?\s*subjects\s*(?:taught|on|for)\s+(?P<day>\w+)", "handler": subjects_on_day},
    {"regex": r"(?P<day>\w+)\s+subjects", "handler": subjects_on_day},

    # Credits for a subject: "how many credits is DSA", "credits for data structures"
    {"regex": r"(?:how many|what are the)?\s*credits\s*(?:is|for)\s+(?P<subject>.+)", "handler": credits_of_subject},

    # List all lab subjects: "show all lab subjects", "what are the lab subjects"
    {"regex": r"(?:show|list|what are)\s*(?:all|the)?\s*lab\s+subjects", "handler": all_lab_subjects},

    # Classroom for a subject: "where is cns class", "classroom for cryptography"
    {"regex": r"(?:in which classroom|where is|what is the classroom for|classroom for)\s+(?P<subject>.+?)(?:\s+(?:is|class))?\??","handler": classroom_by_subject},
    # timetable by branch and Division 
    {"regex": r"(?:show|get|give me)\s+(?:only\s+)?timetable\s+path\s+for\s+division\s+(?P<division>[A-Za-z]+)\s+branch\s+(?P<branch>[A-Za-z]+)", "handler": timetable_path_only},
    # notes by subject
    {"regex": r"(?:give|show|get)\s+(?:me\s+)?notes\s+(?:on|for|of)\s+(?P<subject>[\w\s]+)","handler": get_notes_by_subject}
]


# ------------------- Main Routes -------------------
@app.route("/ask", methods=["POST"])
def ask():
    """
    Main endpoint for handling user questions.
    It now uses a Regex -> NLP fallback strategy.
    """
    # def timetable_for_logged_in_user():
    #   roll_no, branch, division = extract_branch_division()
    #   print("checking",roll_no,branch,division)

    #   if not all([division, branch]):
    #       return [{"error": "You must be logged in to see your timetable."}]

    #   try:
    #       # Default to the 'Regular' timetable
    #       result = TimetableInfo.query.filter_by(
    #           division=division,
    #           branch=branch,
    #           type='Regular'
    #       ).order_by(TimetableInfo.upload_date.desc()).first()

    #       if result and result.file_path:
    #           # Extract filename from stored path
    #           filename = os.path.basename(result.file_path)

    #           # Generate URL for opening in new tab
    #           view_url = url_for("view_file", filename=filename, _external=True)

    #           return [{
    #                 "message": "Here is the timetable for your class:",
    #                 "view_url": view_url  # This opens in a new tab
    #           }]
    #       else:
    #           return [{"error": "No regular timetable was found for your division and branch."}]
    #   except Exception as e:
    #       print(f"Error querying for user timetable: {e}")
    #       return [{"error": "An error occurred while searching for your timetable."}]

    data = request.get_json(silent=True) or {}
    sentence = (data.get("question") or data.get("message") or "").strip()

    if not sentence:
        return jsonify({"error": "No question provided."}), 400

    # --- STRATEGY 1: Try to match a specific REGEX pattern first ---
    for pattern in PATTERNS:
        match = re.search(pattern["regex"], sentence, re.I)
        if match:
            print(f"--> Matched REGEX: {pattern['regex']}")
            handler = pattern["handler"]
            kwargs = match.groupdict()
            kwargs = _normalize_entities(kwargs)
            result = handler(**kwargs) if kwargs else handler()
            return jsonify(result)

    # --- STRATEGY 2: If no regex matches, use the NLP HANDLER as a fallback ---
    print("--> No REGEX match. Falling back to NLP handler.")
    result = nlp_handler(sentence)
    return jsonify(result)


@app.route("/")
def login_page():
    return render_template("login.html")

@app.route("/login", methods=["POST"])
def login_check():
    roll_no = request.form.get('roll_no', '').strip()
    password = request.form.get('password', '').strip()

    # Validate credentials
    student = validation_credentials(roll_no, password)
    if not student:
        return "Invalid credentials", 401

    # Extract division and branch from roll number
    match = re.search(r"(\d+[A-Z])(\d+)([A-Z]+)$", roll_no, re.I)
    if match:
        division = match.group(1)[-1].upper()
        branch = match.group(3).upper()
    else:
        division, branch = None, None

    # Store in session
    session['roll_no'] = roll_no
    session['branch'] = branch
    session['division'] = division

    print("Session set at login:", dict(session))
    return redirect(url_for("chat"))


@app.route("/view_file/<filename>")
def view_file(filename):
    directory = "C:/Users/Shubham/Videos/college/students_doc/time_tables"
    return send_from_directory(directory, filename)


@app.route('/chat')
def chat():
    if 'roll_no' not in session:
        return redirect(url_for('login_page'))
    print("Session contents:", dict(session))
    return render_template('chat.html')


if __name__ == "__main__":
    app.run(debug=True)
