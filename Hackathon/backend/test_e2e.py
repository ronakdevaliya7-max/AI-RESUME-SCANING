import os
import requests
import glob

BASE_URL = "http://localhost:8000"

def run_test():
    print("=== 1. Creating a Job ===")
    job_payload = {
        "role_name": "Senior Software Engineer",
        "description": "Looking for an experienced engineer with strong Python and database skills.",
        "required_skills": ["Python", "SQL", "Database", "Engineering", "Machine Learning"],
        "experience_required": "3 years",
        "qualification": "B.Tech"
    }
    
    res = requests.post(f"{BASE_URL}/api/job/add", json=job_payload)
    if res.status_code != 200:
        print("Failed to create job:", res.text)
        return
        
    job_data = res.json()["data"]
    job_id = job_data["id"]
    print(f"Created Job ID: {job_id}")

    print("\n=== 2. Uploading Real PDFs (from docs/data/data/ENGINEERING) ===")
    pdfs = glob.glob(os.path.join(os.path.dirname(__file__), "..", "docs", "data", "data", "ENGINEERING", "*.pdf"))[:5]  # take first 5
    
    if not pdfs:
        print("No PDFs found in the specified directory.")
        return
        
    files = []
    for pdf in pdfs:
        files.append(("files", (os.path.basename(pdf), open(pdf, "rb"), "application/pdf")))
        
    upload_res = requests.post(
        f"{BASE_URL}/api/resume/upload",
        data={"job_id": job_id},
        files=files
    )
    
    if upload_res.status_code != 200:
        print("Failed to upload resumes:", upload_res.text)
        return
        
    print(f"Uploaded and parsed {upload_res.json()['data']['count']} resumes successfully.")
    
    print("\n=== 3. Running Matching Engine ===")
    match_res = requests.post(f"{BASE_URL}/api/match/{job_id}")
    if match_res.status_code != 200:
        print("Failed matching:", match_res.text)
        return
        
    print("Matching complete.")
    candidates = match_res.json()["data"]
    
    print("\n=== 4. Ranked Output (Real Data from DB) ===")
    for c in candidates:
        name = c.get("name") or "Unknown"
        score = c.get("match_score")
        rank = c.get("rank")
        status = c.get("status")
        skills = ", ".join(c.get("skills", [])[:5]) + "..."
        print(f"Rank {rank}: {name} | Score: {score} | Status: {status}")
        print(f"  -> Extracted Skills: {skills}")
        print("-" * 50)

if __name__ == "__main__":
    try:
        run_test()
    except Exception as e:
        print("Test script failed with error:", e)
