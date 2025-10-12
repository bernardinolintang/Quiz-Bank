-- Run: sqlite3 instance/dev.db < migrations\add_questions_fts.sql

PRAGMA foreign_keys=OFF;
BEGIN TRANSACTION;

-- create virtual FTS5 table referencing questions content (if not exists)
CREATE VIRTUAL TABLE IF NOT EXISTS questions_fts USING fts5(
  title, content, tags, concepts, course, content='questions', content_rowid='id'
);

-- trigger: insert into fts on insert
CREATE TRIGGER IF NOT EXISTS questions_ai AFTER INSERT ON questions BEGIN
  INSERT INTO questions_fts(rowid, title, content, tags, concepts, course)
  VALUES (new.id, new.title, new.content, coalesce(new.tags,''), coalesce(new.concepts,''), coalesce(new.course,''));
END;

-- trigger: delete from fts on delete
CREATE TRIGGER IF NOT EXISTS questions_ad AFTER DELETE ON questions BEGIN
  DELETE FROM questions_fts WHERE rowid = old.id;
END;

-- trigger: update fts on update
CREATE TRIGGER IF NOT EXISTS questions_au AFTER UPDATE ON questions BEGIN
  UPDATE questions_fts SET title = new.title, content = new.content, tags = coalesce(new.tags,''), concepts = coalesce(new.concepts,''), course = coalesce(new.course,'') WHERE rowid = new.id;
END;

COMMIT;