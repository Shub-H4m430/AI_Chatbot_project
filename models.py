from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
#mysql configuration 
db = SQLAlchemy()

class Faculty(db.Model):
    __tablename__ = "faculty"
    faculty_code = db.Column(db.String(10), primary_key = True, nullable = False)
    faculty_name = db.Column(db.String(100), index = True, nullable = False)
    email = db.Column(db.String(100), nullable = True)
    phone = db.Column(db.String(15), nullable = True)

    def to_dict(self):
        return {
            "faculty_code" : self.faculty_code,
            "faculty_name" : self.faculty_name,
            "email" : self.email,
            "phone" : self.phone
        }
    
class Days(db.Model):
    __tablename__ = "days"
    day_name = db.Column(db.String(15), primary_key=True, nullable=False)
    day_order = db.Column(db.Integer, unique=True, nullable=False)
    is_working_day = db.Column(db.Boolean, default=True, nullable=True)

    def to_dict(self):
        return { 
            "day_name" : self.day_name,
            "day_order" : self.day_order,
            "is_working_day" : self.is_working_day       
            }

class Room(db.Model):
    __tablename__ = "classrooms"

    room_code = db.Column(db.String(10), primary_key=True, nullable=False)
    room_type = db.Column(
        db.Enum('classroom', 'lab', 'auditorium', 'seminar_hall'),
        nullable=False
    )
    capacity = db.Column(db.Integer, nullable=True, default=60)
    building = db.Column(db.String(20), nullable=True)
    floor = db.Column(db.Integer, nullable=True)

    def to_dict(self):
        return {
            "room_code": self.room_code,
            "room_type": self.room_type,
            "capacity": self.capacity,
            "building": self.building,
            "floor": self.floor
        }
    
class Subject(db.Model):
    __tablename__ = "subjects"

    subject_code = db.Column(db.String(10), primary_key=True, nullable=False)
    subject_name = db.Column(db.String(100), nullable=False)
    subject_type = db.Column(
        db.Enum('theory', 'lab', 'practical'),
        nullable=False
    )
    credits = db.Column(db.Integer, nullable=True, default=3)

    def to_dict(self):
        return {
            "subject_code": self.subject_code,
            "subject_name": self.subject_name,
            "subject_type": self.subject_type,
            "credits": self.credits
        }
    
class TimeSlot(db.Model):
    __tablename__ = "time_slot"

    start_time = db.Column(db.Time, primary_key=True, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    is_break = db.Column(db.Boolean, nullable=True, default=False)

    def to_dict(self):
        return {
            "start_time": str(self.start_time),
            "end_time": str(self.end_time),
            "is_break": self.is_break
        }

class TimetableEntry(db.Model):
    __tablename__ = "timetable"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    day_name = db.Column(db.String(15), nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    subject_code = db.Column(db.String(10), db.ForeignKey('subjects.subject_code'), nullable=False)
    faculty_code = db.Column(db.String(10), db.ForeignKey('faculty.faculty_code'), nullable=False)
    room_code = db.Column(db.String(10), db.ForeignKey('classrooms.room_code'), nullable=False)
    batch = db.Column(db.String(10), nullable=True)
    is_lab_session = db.Column(db.Boolean, default=False)
    notes = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = db.Column(db.String(50), default='admin')

    def to_dict(self):
        return {
            "id": self.id,
            "day_name": self.day_name,
            "start_time": str(self.start_time),
            "subject_code": self.subject_code,
            "faculty_code": self.faculty_code,
            "room_code": self.room_code,
            "batch": self.batch,
            "is_lab_session": self.is_lab_session,
            "notes": self.notes,
            "is_active": self.is_active,
            "created_at": str(self.created_at),
            "updated_at": str(self.updated_at),
            "created_by": self.created_by
        }
    
class TimetableInfo(db.Model):
    __tablename__ = "timetables_info"
    __bind_key__ = "global"   # 👈 maps to college_chatbot database

    timetable_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    type = db.Column(db.Enum('Regular', 'MSE', 'ESE'), nullable=False)
    year = db.Column(db.String(50), nullable=False)
    branch = db.Column(db.String(50), nullable=False)
    division = db.Column(db.String(10), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "timetable_id": self.timetable_id,
            "type": self.type,
            "year": self.year,
            "branch": self.branch,
            "division": self.division,
            "file_path": self.file_path,
            "upload_date": str(self.upload_date) if self.upload_date else None
        }


class FormFillingGuide(db.Model):
    __tablename__ = "form_filling_guides"
    __bind_key__ = "global"   # 👈 maps to college_chatbot database

    guide_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    form_name = db.Column(db.String(255), nullable=False)
    instructions = db.Column(db.Text, nullable=True)
    links = db.Column(db.String(255), nullable=True)

    def to_dict(self):
        return {
            "guide_id": self.guide_id,
            "form_name": self.form_name,
            "instructions": self.instructions,
            "links": self.links
        }
    
class NotesInfo(db.Model):
    __tablename__ = "NotesInfo"
    __bind_key__ = "global"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    subject = db.Column(db.String(100), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "subject": self.subject,
            "file_path": self.file_path,
            "upload_date": str(self.upload_date) if self.upload_date else None
        }



class Student(db.Model):
    __tablename__ = "students"
    __bind_key__ = "student"
    
    student_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    roll_no = db.Column(db.String(20), unique=True, nullable=False)
    branch = db.Column(db.String(50))
    division = db.Column(db.String(10))
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False) # Hashed password
    
    # Relationship to documents
    documents = db.relationship('Document', backref='student', lazy=True)

    def to_dict(self):
        return {
            "student_id": self.student_id,
            "roll_no": self.roll_no,
            "branch": self.branch,
            "division": self.division,
            "name": self.name,
            "email": self.email
        }

class DocumentType(db.Model):
    __tablename__ = "document_types"
    __bind_key__ = "student"
    
    document_type_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    type_name = db.Column(db.String(255), unique=True, nullable=False)
    
    # Relationship to documents
    documents = db.relationship('Document', backref='document_type', lazy=True)

    def to_dict(self):
        return {
            "document_type_id": self.document_type_id,
            "type_name": self.type_name
        }

class Document(db.Model):
    __tablename__ = "documents"
    __bind_key__ = "student"
    
    document_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.student_id'), nullable=False)
    document_type_id = db.Column(db.Integer, db.ForeignKey('document_types.document_type_id'), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    upload_date = db.Column(db.TIMESTAMP, default=datetime.utcnow)

    def to_dict(self):
        return {
            "document_id": self.document_id,
            "student_id": self.student_id,
            "document_type_id": self.document_type_id,
            "file_path": self.file_path,
            "upload_date": str(self.upload_date)
        }