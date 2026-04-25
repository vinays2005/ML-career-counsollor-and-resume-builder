import re


def parse_resume(text):

    email = re.findall(r"\S+@\S+", text)
    phone = re.findall(r"\b\d{10}b", text)
    links = re.findall(r"https?://\S+", text)

    lines = [l.strip() for l in text.split("\n") if l.strip()]

    return {
        "name": lines[0] if lines else "",
        "email": email[0] if email else "",
        "phone": phone[0] if phone else "",
        "skills": extract_section(text, "skills"),
        "projects": extract_section(text, "projects"),
        "education": extract_section(text, "education"),
        "experince": extract_section(text, "experince"),
        "links": ", ".join(links)
    }


def extract_section(text, keyword):
    pattern = rf"{keyword}[:\n](.*?)(\n\n|\Z)"
    match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else ""
