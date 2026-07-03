import os
import shutil
from database import SessionLocal
from models import Candidate, Job, Recruiter

def full_cleanup():
    db = SessionLocal()
    try:
        # Delete candidates first due to foreign keys
        deleted_candidates = db.query(Candidate).delete()
        deleted_jobs = db.query(Job).delete()
        deleted_recruiters = db.query(Recruiter).delete()
        db.commit()
        print(f"Deleted: {deleted_candidates} candidate(s), {deleted_jobs} job(s), {deleted_recruiters} recruiter(s).")
    except Exception as e:
        db.rollback()
        print(f"Error during database cleanup: {e}")
    finally:
        db.close()

    # Clean uploads folder
    uploads_dir = os.path.join(os.path.dirname(__file__), "uploads")
    if os.path.exists(uploads_dir):
        for filename in os.listdir(uploads_dir):
            file_path = os.path.join(uploads_dir, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
            except Exception as e:
                print(f"Failed to delete {file_path}. Reason: {e}")
        print("Uploads folder cleared.")

if __name__ == "__main__":
    full_cleanup()
