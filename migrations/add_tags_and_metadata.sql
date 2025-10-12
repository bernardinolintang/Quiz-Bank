PRAGMA foreign_keys=OFF;

BEGIN TRANSACTION;
-- add new columns (if your questions table exists)
ALTER TABLE questions ADD COLUMN course TEXT;
ALTER TABLE questions ADD COLUMN concepts TEXT;   -- store JSON string
ALTER TABLE questions ADD COLUMN difficulty REAL;

-- create tags and association tables
CREATE TABLE IF NOT EXISTS tags (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS question_tags (
  question_id TEXT NOT NULL,
  tag_id INTEGER NOT NULL,
  PRIMARY KEY (question_id, tag_id),
  FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE,
  FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
);
COMMIT;