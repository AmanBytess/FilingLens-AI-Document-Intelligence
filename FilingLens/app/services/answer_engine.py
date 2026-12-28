import os
from openai import OpenAI

def build_local_answer(question, pages):
    if not pages:
        return (
            "I could not find relevant evidence in the uploaded document. "
            "Try using the exact financial term from the report, or upload a clearer PDF.",
            "local-extractive"
        )
    snippets = []
    for page in pages[:4]:
        text = " ".join((page.content or "").split())
        if len(text) > 900:
            text = text[:900] + "..."
        snippets.append(f"Page {page.page_number}: {text}")
    answer = (
        "I found potentially relevant information in the document. "
        "Review the cited page excerpts below before relying on the result:\n\n"
        + "\n\n".join(snippets)
    )
    return answer, "local-extractive"

def generate_answer(question, pages):
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return build_local_answer(question, pages)
    if not pages:
        return build_local_answer(question, pages)
    context = "\n\n".join(
        f"[PAGE {p.page_number}]\n{(p.content or '')[:6000]}" for p in pages[:6]
    )
    try:
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            temperature=0,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You answer questions using only the supplied company filing excerpts. "
                        "Do not invent values. If evidence is insufficient, say so. "
                        "Preserve units and reporting periods. Cite every factual claim with "
                        "the source page in the format [Page N]. Do not calculate financial "
                        "figures mentally; state the inputs and say when calculation is needed."
                    )
                },
                {
                    "role": "user",
                    "content": f"Question: {question}\n\nDocument excerpts:\n{context}"
                }
            ]
        )
        return response.choices[0].message.content or build_local_answer(question, pages)[0], "openai"
    except Exception:
        return build_local_answer(question, pages)
