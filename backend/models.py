from backend.app import db
import datetime as dt


class QuestionVersion(db.Model):
    __tablename__ = 'question_versions'
    id = db.Column(db.String, primary_key=True)
    question_id = db.Column(db.String, index=True)
    diff_json = db.Column(db.Text)
    editor = db.Column(db.String)
    message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow)


class CohortResult(db.Model):
    __tablename__ = 'cohort_results'
    id = db.Column(db.String, primary_key=True)
    question_id = db.Column(db.String, index=True)
    cohort = db.Column(db.String)
    attempts = db.Column(db.Integer)
    correct = db.Column(db.Integer)
    avg_time = db.Column(db.Float)
    last_seen_at = db.Column(db.DateTime)


class SimilarPair(db.Model):
    __tablename__ = 'similar_pairs'
    id = db.Column(db.String, primary_key=True)
    question_a = db.Column(db.String, index=True)
    question_b = db.Column(db.String, index=True)
    score = db.Column(db.Float)
