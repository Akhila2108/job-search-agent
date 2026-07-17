import requests

JOBLENS_API_URL = "https://joblens-j6mq.onrender.com/api/v1/analyze"


def match_resume_to_jd(resume_text: str, job_description: str) -> dict:
    try:
        response = requests.post(
            JOBLENS_API_URL,
            json={"resume_text": resume_text, "job_description": job_description},
            timeout=45,
        )

        if response.status_code == 200:
            data = response.json()
            return {
                "match_score": data.get("match_score"),
                "matched_skills": data.get("matched_skills"),
                "missing_skills": data.get("missing_skills"),
                "strong_points": data.get("strong_points"),
                "improvement_suggestions": data.get("improvement_suggestions"),
                "summary": data.get("summary"),
            }

        try:
            error_detail = response.json().get("detail")
        except ValueError:
            error_detail = response.text
        return {"error": error_detail}

    except requests.Timeout:
        return {"error": "JobLens API is warming up, please retry in a moment"}
    except Exception as exception:
        return {"error": str(exception)}


if __name__ == "__main__":
    sample_resume = """
    Akhil Agorakala
    Software Engineer with 4 years of experience building backend services in Python and Go.
    Designed and shipped REST APIs on AWS (Lambda, ECS, DynamoDB) serving 1M+ daily requests.
    Led migration from monolith to microservices, reducing deployment time by 60%.
    Proficient in Docker, Kubernetes, PostgreSQL, and CI/CD pipelines with GitHub Actions.
    B.S. in Computer Science, University of Texas at Austin.
    """

    sample_job_description = """
    We are hiring a Backend Software Engineer to join our platform team.
    Requirements:
    - 3+ years of experience with Python or Go
    - Experience designing and scaling REST APIs
    - Hands-on experience with AWS services (Lambda, ECS, S3)
    - Familiarity with containerization (Docker, Kubernetes)
    - Experience with relational databases such as PostgreSQL
    - Bonus: experience with CI/CD and infrastructure as code
    """

    result = match_resume_to_jd(sample_resume, sample_job_description)
    print(result)
