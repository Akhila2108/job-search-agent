import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from tools import lookup_salary_range, match_resume_to_jd, web_search_company

load_dotenv()

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

SYSTEM_PROMPT = """You are a job search assistant. You have access to three tools:
- match_resume_to_jd: compares a resume against a job description
- web_search_company: looks up recent info about a company
- lookup_salary_range: returns an estimated salary range for a role

Rules:
- Only call a tool if the user's question actually requires that specific information. Do not call a tool "just in case."
- If the user provides both a resume and a job description, use match_resume_to_jd before giving any opinion on fit.
- Give a direct, concise final answer once you have what you need. Do not pad your answer with filler or repeat the raw tool output — synthesize it into a clear response.
- If a tool returns an error, tell the user plainly what went wrong instead of making up an answer."""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "match_resume_to_jd",
            "description": (
                "Compares a candidate's resume against a specific job description and returns a "
                "match score, matched/missing skills, strengths, and improvement suggestions. "
                "Use this when the user provides both a resume and a job description (or a role they "
                "are applying/interviewing for) and wants to know how well they fit."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "resume_text": {
                        "type": "string",
                        "description": "The full text of the candidate's resume.",
                    },
                    "job_description": {
                        "type": "string",
                        "description": "The full text of the job description to compare against.",
                    },
                },
                "required": ["resume_text", "job_description"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search_company",
            "description": (
                "Looks up recent news and information about a specific company. Use this when the "
                "user asks about a company's background, recent news, funding, or general standing, "
                "not for questions about salary or resume fit."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "company_name": {
                        "type": "string",
                        "description": "The name of the company to search for.",
                    },
                },
                "required": ["company_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_salary_range",
            "description": (
                "Returns an estimated salary range for a given tech role and location. Use this when "
                "the user asks about compensation, pay, or salary expectations for a role, not for "
                "company news or resume matching."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "role": {
                        "type": "string",
                        "description": "The job title or role, e.g. 'Backend Engineer'.",
                    },
                    "location": {
                        "type": "string",
                        "description": "The location for the role, e.g. 'Remote' or 'San Francisco, CA'.",
                    },
                },
                "required": ["role", "location"],
            },
        },
    },
]

AVAILABLE_FUNCTIONS = {
    "match_resume_to_jd": match_resume_to_jd,
    "web_search_company": web_search_company,
    "lookup_salary_range": lookup_salary_range,
}

MAX_ITERATIONS = 5


def summarize_result(tool_name: str, result: dict) -> str:
    if isinstance(result, dict) and "error" in result:
        return f"error: {result['error']}"

    if tool_name == "match_resume_to_jd":
        return f"match_score: {result.get('match_score')}"
    if tool_name == "web_search_company":
        return f"{len(result.get('results', []))} results found"
    if tool_name == "lookup_salary_range":
        return result.get("salary_range")

    return str(result)


def run_agent(user_message: str) -> tuple[str, list]:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]
    trace = []

    for _ in range(MAX_ITERATIONS):
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=TOOLS,
        )

        message = response.choices[0].message

        if not message.tool_calls:
            return message.content, trace

        messages.append(message)

        for tool_call in message.tool_calls:
            function_name = tool_call.function.name

            try:
                arguments = json.loads(tool_call.function.arguments)
            except json.JSONDecodeError:
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": "Error: the arguments provided for this tool call were malformed and could not be parsed.",
                    }
                )
                continue

            function = AVAILABLE_FUNCTIONS.get(function_name)
            if function is None:
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": f"Error: unknown tool '{function_name}'.",
                    }
                )
                continue

            result = function(**arguments)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result),
                }
            )
            trace.append(
                {
                    "step": len(trace) + 1,
                    "tool": function_name,
                    "arguments": arguments,
                    "result_summary": summarize_result(function_name, result),
                }
            )

    return "The agent could not complete the request in a reasonable number of steps.", trace


if __name__ == "__main__":
    sample_resume = """
    Akhil Agorakala
    Software Engineer with 4 years of experience building backend services in Python and Go.
    Designed and shipped REST APIs on AWS (Lambda, ECS, DynamoDB) serving 1M+ daily requests.
    Led migration from monolith to microservices, reducing deployment time by 60%.
    Proficient in Docker, Kubernetes, PostgreSQL, and CI/CD pipelines with GitHub Actions.
    B.S. in Computer Science, University of Texas at Austin.
    """

    test_message = f"""I have an interview at Stripe for a Backend Engineer role — how does my resume stack up, and what should I expect on comp? My resume: {sample_resume}"""

    answer, trace = run_agent(test_message)
    print("Answer:")
    print(answer)
    print("\nTrace:")
    print(json.dumps(trace, indent=2))
