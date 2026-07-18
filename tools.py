import os

import requests
from dotenv import load_dotenv

load_dotenv()

JOBLENS_API_URL = "https://joblens-j6mq.onrender.com/api/v1/analyze"
TAVILY_API_URL = "https://api.tavily.com/search"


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


def web_search_company(company_name: str) -> dict:
    try:
        response = requests.post(
            TAVILY_API_URL,
            json={
                "api_key": os.environ.get("TAVILY_API_KEY"),
                "query": f"{company_name} company news",
                "max_results": 3,
            },
            timeout=15,
        )

        if response.status_code == 200:
            data = response.json()
            results = [
                {
                    "title": item.get("title"),
                    "url": item.get("url"),
                    "content": item.get("content"),
                }
                for item in data.get("results", [])
            ]
            return {"company": company_name, "results": results}

        try:
            error_detail = response.json()
        except ValueError:
            error_detail = response.text
        return {"error": error_detail}

    except requests.Timeout:
        return {"error": "Company search timed out, please retry"}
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

    company_result = web_search_company("Stripe")
    print(company_result)
