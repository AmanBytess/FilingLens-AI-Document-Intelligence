import re
from sqlalchemy import select
from ..models import DocumentPage

STOPWORDS = {
    "what","was","were","the","is","are","of","in","for","a","an","and","to","how",
    "much","many","does","did","company","its","their","this","that","with","from",
    "show","tell","me","about","please","give"
}

def terms(text):
    return [w for w in re.findall(r"[a-zA-Z0-9]+", text.lower()) if len(w) > 2 and w not in STOPWORDS]

def retrieve_pages(db, question, document_id=None, limit=5):
    query_terms = terms(question)
    stmt = select(DocumentPage)
    if document_id is not None:
        stmt = stmt.where(DocumentPage.document_id == document_id)
    pages = db.scalars(stmt).all()
    scored = []
    for page in pages:
        content = page.content or ""
        low = content.lower()
        score = sum(low.count(term) for term in query_terms)
        if score:
            scored.append((score, page))
    scored.sort(key=lambda item: (item[0], -item[1].page_number), reverse=True)
    return [page for _, page in scored[:limit]]
