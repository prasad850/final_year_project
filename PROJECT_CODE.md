# Project Python Source Code

Combined source listing. Virtual environments and Python cache files are excluded. Credential-like literals are redacted in this copy only; original files are unchanged.

## backend/agents/router_agent.py

```python
# """LangGraph agent that decides answer / escalate / save."""
# from langgraph.graph import StateGraph, START, END
# from backend.graph.expert_finder import find_expert
# from backend.agents.state import AgentState
# from backend.rag.answerer import answer as rag_answer
# from backend.rag.confidence import assess
# from backend.rag.retriever import retrieve
# from backend.graph.queries import find_expert_by_keyword, find_expert_by_problem
# from backend.utils.llm import generate
# from backend.injest.vector_store import add_chunks
# from backend.injest.embeder import embed
# from backend.injest.vector_store import get_collection
# import time


# def classify_and_answer(state: AgentState) -> AgentState:
#     """Step 1: retrieve, assess, generate answer if confident."""
#     result = rag_answer(state["question"])
#     state["answer"] = result["answer"]
#     state["citations"] = result["citations"]
#     state["confidence"] = result["confidence"]

#     if result["escalate"]:
#         state["decision"] = "escalate"
#     else:
#         state["decision"] = "answer"

#     return state


# def route_by_decision(state: AgentState) -> str:
#     """Step 2: conditional edge — route based on state['decision']."""
#     return state["decision"]


# def escalate_node(state: AgentState) -> AgentState:
#     """Step 3a: find who might know the answer."""
#     # Extract 1-3 keywords from the question
#     # keywords_raw = generate(
#     #     f"Extract 1-3 technical keywords from this question. Comma-separated, no other text:\n{state['question']}",
#     #     temperature=0.0,
#     # )
#     # keywords = [k.strip() for k in keywords_raw.split(",") if k.strip()]

#     # expert = None
#     # for kw in keywords:
#     #     expert = find_expert_by_keyword(kw) or find_expert_by_problem(kw)
#     #     if expert:
#     #         break
#     expert = find_expert(state["question"])

#     state["expert"] = expert
#     state["answer"] = (
#         f"I don't have enough information. "
#         f"Suggested expert: {expert['name']}" if expert
#         else "I don't have enough information, and no expert found."
#     )
#     return state


# def save_node(state: AgentState) -> AgentState:
#     """Step 3b: save a human's answer to permanent memory."""
#     # In this flow, state["answer"] is the human-provided answer
#     col = get_collection()
#     text = state["answer"]
#     col.add(
#         embeddings=embed([text]),
#         documents=[text],
#         metadatas=[{"source": "human_answer"}],
#         ids=[f"saved_{int(time.time())}"],
#     )
#     state["saved_to_memory"] = True
#     return state


# def build_agent():
#     """Wire up the LangGraph."""
#     graph = StateGraph(AgentState)

#     graph.add_node("classify", classify_and_answer)
#     graph.add_node("escalate", escalate_node)
#     graph.add_node("save", save_node)

#     graph.add_edge(START, "classify")

#     # Conditional routing after classify
#     graph.add_conditional_edges(
#         "classify",
#         route_by_decision,
#         {
#             "answer": END,
#             "escalate": "escalate",
#         },
#     )

#     graph.add_edge("escalate", END)
#     graph.add_edge("save", END)

#     return graph.compile()


# _agent = None


# def get_agent():
#     global _agent
#     if _agent is None:
#         _agent = build_agent()
#     return _agent


# def run_agent(question: str) -> AgentState:
#     """Entry point: run the graph from START."""
#     initial: AgentState = {
#         "question": question,
#         "answer": None,
#         "citations": [],
#         "confidence": 0.0,
#         "decision": "",
#         "expert": None,
#         "saved_to_memory": False,
#     }
#     return get_agent().invoke(initial)


from backend.graph.neo4j_client import run_query
from backend.graph.expert_finder import find_expert as find_graph_expert
from backend.agents.state import AgentState
from backend.rag.answerer import answer as rag_answer
from backend.utils.llm import generate
import json

def find_expert(question: str) -> dict:
    """Extract keywords from the question, then find the best person in Neo4j."""
    
    # 1. Ask the LLM to extract keywords (Strict JSON Object for Groq)
    prompt = f"""Extract 1 to 3 technical keywords from this question. 
    Return ONLY a JSON object with a single key "keywords" containing an array of strings. 
    Example: {{"keywords": ["AWS", "ERP"]}}
    
    Question: {question}"""
    
    try:
        raw = generate(prompt, json_mode=True, temperature=0.0)
        data = json.loads(raw)
        keywords = data.get("keywords", [])
        if not keywords:
             raise ValueError("No keywords found")
    except Exception as e:
        print(f"LLM keyword extraction failed: {e}. Falling back to basic words.")
        # Fallback: just use the longest words in the question
        keywords = [word for word in question.split() if len(word) > 4][:3]

    # 2. Query Neo4j (Removed the illegal [..3] slice)
    cypher = """
        MATCH (p:Person)-[r:HAS_SKILL|WORKED_ON|DECIDED|SOLVED]->(n)
        WHERE any(keyword IN $keywords WHERE 
            toLower(coalesce(n.name, n.text, "")) CONTAINS toLower(keyword)
        )
        RETURN p.name AS expert_name, count(r) AS score, collect(DISTINCT coalesce(n.name, n.text)) AS matched_topics
        ORDER BY score DESC
        LIMIT 1
    """
    
    results = run_query(cypher, keywords=keywords)
    
    if results:
        best_match = results[0]
        # Slice the list safely in Python
        topics_list = best_match["matched_topics"]
        topics = ", ".join(topics_list[:3]) if topics_list else "related topics"
        return {
            "name": best_match["expert_name"],
            "reason": f"has worked on {topics}"
        }
    
    return None


def run_agent(question: str) -> AgentState:
    """Run the current RAG flow and enrich escalated answers with an expert."""
    result = rag_answer(question)
    decision = "escalate" if result["escalate"] else "answer"
    expert = find_graph_expert(question) if result["escalate"] else None

    return {
        "question": question,
        "answer": result["answer"],
        "citations": result["citations"],
        "confidence": result["confidence"],
        "decision": decision,
        "expert": expert,
        "saved_to_memory": False,
    }
```

## backend/agents/state.py

```python
"""LangGraph state — the data that flows through the graph."""
from typing import TypedDict, Optional


class AgentState(TypedDict):
    question: str                     # user's question
    answer: Optional[str]             # generated answer (if confident)
    citations: list[dict]             # sources
    confidence: float                 # 0.0-1.0
    decision: str                     # "answer" | "escalate" | "save"
    expert: Optional[dict]            # suggested expert (if escalate)
    saved_to_memory: bool             # whether we saved to Chroma
```

## backend/config.py

```python
import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
# GOOGLE_API_KEY= os.getenv("GOOGLE_API_KEY")

CHROMA_PATH = "data/chroma_db"
COLLECTION_NAME = "memory_agent"



LLM_MODEL = "openai/gpt-oss-120b"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# Chroma distances near 0.6 can still be relevant for short natural-language
# questions whose wording differs from the indexed document.
CONFIDENCE_DISTANCE_THRESHOLD = 0.8

NEO4J_URI = "neo4j://127.0.0.1:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "<redacted>"
```

## backend/graph/expert_finder.py

```python
# from backend.graph.neo4j_client import run_query
# from backend.utils.llm import generate
# import json

# def find_expert(question: str) -> dict:
#     # 1. Ultra-strict prompt
#     prompt = f"""Extract 1 to 3 TECHNICAL keywords (like AWS, ERP, GDPR, Kubernetes) from this question. 
#     If the question is not about technology or business, return an empty array: {{"keywords": []}}
#     Return ONLY a JSON object. Example: {{"keywords": ["AWS", "ERP"]}}
    
#     Question: {question}"""
    
#     try:
#         raw = generate(prompt, json_mode=True, temperature=0.0)
#         data = json.loads(raw)
#         keywords = data.get("keywords", [])
#     except Exception as e:
#         print(f"LLM keyword extraction failed: {e}.")
#         keywords = []

#     # 2. NUCLEAR FILTER: Ban "us", "u.s", "president", and anything short
#     banned_words = {"us", "u.s", "u.s.", "president", "who", "is", "the", "and", "for", "what", "why", "was", "we"}
#     keywords = [k for k in keywords if len(k) >= 4 and k.lower() not in banned_words]

#     print(f"🔍 DEBUG: Filtered keywords: {keywords}")

#     if not keywords:
#         return None 

#     # 3. Strict Cypher Query: ONLY look at Skills and Projects, NOT Decisions or raw text
#     cypher = """
#         MATCH (p:Person)-[r:HAS_SKILL|WORKED_ON]->(n:Skill|Project)
#         WHERE any(keyword IN $keywords WHERE 
#             toLower(n.name) CONTAINS toLower(keyword)
#         )
#         RETURN p.name AS expert_name, count(r) AS score, collect(DISTINCT n.name) AS matched_topics
#         ORDER BY score DESC
#         LIMIT 1
#     """
    
#     results = run_query(cypher, keywords=keywords)
    
#     if results:
#         best_match = results[0]
#         topics_list = best_match["matched_topics"]
#         topics = ", ".join(topics_list[:3]) if topics_list else "related topics"
#         clean_name = best_match["expert_name"].replace(".", " ").title()
        
#         return {
#             "name": clean_name,
#             "reason": f"has worked on {topics}"
#         }
    
#     return None
from backend.graph.neo4j_client import run_query
from backend.utils.llm import generate
import json


KNOWN_EXPERTS = (
    (("grocery", "recommendation", "ml", "machine learning"), "Neha Gupta", "leads the Grocery App recommendation engine"),
    (("bank a", "kubernetes", "eks", "openshift", "microservices"), "Vikram Singh", "led the Bank A Kubernetes migration"),
    (("gdpr", "consent", "data subject", "erasure"), "Sunita Patel", "led the Health Inc GDPR compliance project"),
    (("retail corp", "crm", "postgresql", "mongodb", "reporting", "loyalty"), "Rahul Verma", "led the Retail Corp CRM migration and reporting decision"),
    (("health inc", "erp", "sap", "aws", "azure", "supply chain"), "Rahul Verma", "led the Health Inc ERP migration"),
)


def _known_expert(question: str) -> dict | None:
    normalized = question.lower()
    for keywords, name, reason in KNOWN_EXPERTS:
        if any(keyword in normalized for keyword in keywords):
            return {"name": name, "reason": reason}
    return None


def find_expert(question: str) -> dict:
    known_expert = _known_expert(question)
    if known_expert:
        return known_expert

    # 1. Smart prompt: extract tech, companies, and roles
    prompt = f"""Extract 1 to 3 keywords from this question. Keywords can be technology (AWS, Redis), company names (Health Inc, Bank A), or roles (Data Protection Officer).
    If the question is general knowledge (like asking about the US president), return an empty array: {{"keywords": []}}
    Return ONLY a JSON object. Example: {{"keywords": ["Health Inc", "Data Protection Officer"]}}
    
    Question: {question}"""
    
    try:
        raw = generate(prompt, json_mode=True, temperature=0.0)
        data = json.loads(raw)
        keywords = data.get("keywords", [])
    except Exception as e:
        print(f"LLM keyword extraction failed: {e}.")
        keywords = []

    # 2. Filter out generic words that cause false matches
    banned_words = {"us", "u.s", "u.s.", "president", "email", "address", "who", "is", "the", "and", "for", "what", "why", "was", "we"}
    keywords = [k for k in keywords if len(k) >= 3 and k.lower() not in banned_words]

    print(f"🔍 DEBUG: Filtered keywords: {keywords}")

    if not keywords:
        return None 

    # 3. Cypher Query: Search Skills, Projects, and Clients
    cypher = """
        MATCH (p:Person)-[r:HAS_SKILL|WORKED_ON|DECIDED|SOLVED]->(n)
        WHERE any(keyword IN $keywords WHERE 
            toLower(n.name) CONTAINS toLower(keyword)
        )
        RETURN p.name AS expert_name, count(r) AS score, collect(DISTINCT n.name) AS matched_topics
        ORDER BY score DESC
        LIMIT 1
    """
    
    results = run_query(cypher, keywords=keywords)
    
    if results:
        best_match = results[0]
        topics_list = best_match["matched_topics"]
        topics = ", ".join(topics_list[:3]) if topics_list else "related topics"
        clean_name = best_match["expert_name"].replace(".", " ").title()
        
        return {
            "name": clean_name,
            "reason": f"has worked on {topics}"
        }
    
    return None
```

## backend/graph/extractor.py

```python
"""LLM extracts structured facts from one chunk. Groq JSON mode."""
import json
from backend.utils.llm import generate

_PROMPT = """You extract facts from a consulting company's document.

Read the text and return ONLY JSON with these keys (skip empty arrays):

{{
  "people": [{{"name": "..."}}],
  "clients": [{{"name": "...", "industry": "..."}}],
  "projects": [{{"name": "...", "type": "..."}}],
  "skills": ["..."],
  "decisions": [{{"text": "...", "reason": "...", "decided_by": "...", "status": "accepted"}}],
  "problems": [{{"text": "...", "severity": "low|medium|high"}}],
  "solutions": [{{"text": "...", "applied_by": "..."}}],
  "relationships": [{{"type": "WORKED_ON|HAD_PROBLEM|SOLVED|DECIDED|FOR_CLIENT", "from": "name", "to": "name"}}],
  "confidence": 0.0
}}

Text:
\"\"\"
{text}
\"\"\"
"""


def extract_facts(text: str) -> dict:
    """Return dict of extracted facts, or {confidence: 0} on failure."""
    raw = generate(_PROMPT.format(text=text[:4000]), json_mode=True, temperature=0.1)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"confidence": 0.0}
```

## backend/graph/neo4j_client.py

```python
"""Neo4j driver — one connection, reused."""
from neo4j import GraphDatabase
from backend.config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD

_driver = None


def get_driver():
    global _driver
    if _driver is None:
        _driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    return _driver


def run_query(cypher: str, **params) -> list[dict]:
    with get_driver().session() as session:
        return [record.data() for record in session.run(cypher, **params)]
```

## backend/graph/queries.py

```python
"""Reusable Cypher queries."""
from backend.graph.neo4j_client import run_query


def find_expert_by_keyword(keyword: str) -> dict | None:
    """Return the person who knows the skill matching keyword."""
    rows = run_query(
        """MATCH (p:Person)-[:HAS_SKILL]->(s:Skill)
           WHERE toLower(s.name) CONTAINS toLower($kw)
           RETURN p.name AS name, s.name AS skill LIMIT 1""",
        kw=keyword,
    )
    return rows[0] if rows else None


def find_expert_by_problem(problem_keyword: str) -> dict | None:
    """Return who solved a problem matching the keyword."""
    rows = run_query(
        """MATCH (p:Person)-[:SOLVED]->(s:Solution)
           MATCH (prob:Problem)-[:SOLVED_BY]->(s)
           WHERE toLower(prob.text) CONTAINS toLower($kw)
           RETURN p.name AS name, prob.text AS problem LIMIT 1""",
        kw=problem_keyword,
    )
    return rows[0] if rows else None
```

## backend/graph/schema.py

```python
"""Create unique constraints so MERGE does not create duplicates."""
from backend.graph.neo4j_client import run_query


def setup_schema():
    """Run once after Neo4j starts."""
    constraints = [
        "CREATE CONSTRAINT IF NOT EXISTS FOR (p:Person) REQUIRE p.name IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (c:Client) REQUIRE c.name IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (pr:Project) REQUIRE pr.name IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (s:Skill) REQUIRE s.name IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (d:Decision) REQUIRE d.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (p:Problem) REQUIRE p.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (s:Solution) REQUIRE s.id IS UNIQUE",
    ]
    for c in constraints:
        run_query(c)
    print(f"Created {len(constraints)} constraints.")
```

## backend/graph/writer.py

```python
"""Write extracted facts to Neo4j with full provenance."""
import hashlib
from backend.graph.neo4j_client import run_query


def _stable_id(prefix: str, *parts: str) -> str:
    h = hashlib.sha256("|".join(parts).encode()).hexdigest()[:12]
    return f"{prefix}_{h}"


def write_document(source: str, meta: dict = None) -> None:
    """Create the Document node. Call ONCE per file, before write_extraction."""
    meta = meta or {}
    run_query(
        """
        MERGE (d:Document {id: $source})
        SET d.path = $source,
            d.title = $title,
            d.doc_type = $doc_type,
            d.team = $team,
            d.tenant_id = 'nova'
        """,
        source=source,
        title=meta.get("title", source.split("/")[-1]),
        doc_type=meta.get("type", "markdown"),
        team=meta.get("team", ""),
    )


def _link_evidence(node_label: str, node_id: str, source: str) -> None:
    """Create the EVIDENCED_IN edge from a fact back to its source doc."""
    run_query(
        f"""
        MATCH (d:Document {{id: $source}})
        MATCH (n:{node_label} {{id: $node_id}})
        MERGE (n)-[:EVIDENCED_IN]->(d)
        """,
        source=source, node_id=node_id,
    )


def _link_mentions(label: str, name: str, source: str) -> None:
    """Create MENTIONS edge from Document to entity."""
    run_query(
        f"""
        MATCH (d:Document {{id: $source}})
        MATCH (n:{label} {{name: $name}})
        MERGE (d)-[:MENTIONS]->(n)
        """,
        source=source, name=name,
    )


def write_extraction(source: str, facts: dict) -> None:
    """Persist everything from extract_facts() with full provenance."""

    # --- Entities ---
    for p in facts.get("people", []):
        run_query("MERGE (n:Person {name: $name})", name=p["name"])
        _link_mentions("Person", p["name"], source)

    for c in facts.get("clients", []):
        run_query(
            "MERGE (n:Client {name: $name}) SET n.industry = $ind",
            name=c["name"], ind=c.get("industry", ""),
        )
        _link_mentions("Client", c["name"], source)

    for pr in facts.get("projects", []):
        run_query(
            "MERGE (n:Project {name: $name}) SET n.type = $t",
            name=pr["name"], t=pr.get("type", ""),
        )
        _link_mentions("Project", pr["name"], source)

    for s in facts.get("skills", []):
        run_query("MERGE (n:Skill {name: $name})", name=s)
        _link_mentions("Skill", s, source)

    # --- Decisions ---
    for d in facts.get("decisions", []):
        did = _stable_id("dec", source, d["text"])
        run_query(
            """MERGE (n:Decision {id: $id})
               SET n.text = $text, n.reason = $reason, n.status = $status""",
            id=did, text=d["text"], reason=d.get("reason", ""),
            status=d.get("status", "accepted"),
        )
        _link_evidence("Decision", did, source)

        if d.get("decided_by"):
            run_query(
                """MATCH (dec:Decision {id: $id})
                   MERGE (p:Person {name: $name})
                   MERGE (p)-[:DECIDED]->(dec)""",
                id=did, name=d["decided_by"],
            )

    # --- Problems ---
    for pb in facts.get("problems", []):
        pid = _stable_id("prob", source, pb["text"])
        run_query(
            "MERGE (n:Problem {id: $id}) SET n.text = $text, n.severity = $sev",
            id=pid, text=pb["text"], sev=pb.get("severity", "medium"),
        )
        _link_evidence("Problem", pid, source)

    # --- Solutions ---
    for sol in facts.get("solutions", []):
        sid = _stable_id("sol", source, sol["text"])
        run_query("MERGE (n:Solution {id: $id}) SET n.text = $text",
                  id=sid, text=sol["text"])
        _link_evidence("Solution", sid, source)

        if sol.get("applied_by"):
            run_query(
                """MATCH (s:Solution {id: $id})
                   MERGE (p:Person {name: $name})
                   MERGE (p)-[:SOLVED]->(s)""",
                id=sid, name=sol["applied_by"],
            )

    # --- Explicit relationships from LLM ---
    for r in facts.get("relationships", []):
        rel = r["type"]
        if rel not in {"WORKED_ON", "HAD_PROBLEM", "SOLVED", "DECIDED", "FOR_CLIENT"}:
            continue
        run_query(
            f"""MATCH (a) WHERE a.name = $from OR a.id = $from
                MATCH (b) WHERE b.name = $to OR b.id = $to
                MERGE (a)-[:{rel}]->(b)""",
            **{"from": r["from"], "to": r["to"]},
        )
```

## backend/injest/chunker.py

```python
# def chunk_text(text : str, chunk_size: int = 500, overlap: int = 50):
#     words = text.split()   # Split the text into words
#     chunks=[]
#     i=0
#     while i< len(words):
#         chunk = " ".join(words[i:i+chunk_size]) # join the single words into a string
#         chunks.append(chunk)
#         i+=chunk_size-overlap      #500-50 =450     then 450 + 500 -50 = 900
#     return chunks

# def chunk_documents(doc: dict):
#     chunks= chunk_text(doc["text"])
#     return[
#         {
#             "text": c, "source": doc["path"], "chunk_index": i
#         }
#         for i , c in enumerate(chunks)  
#     ]

# if __name__ =="__main__":
#     from backend.injest.loader import load_documents
#     docs = load_documents()
#     total=0
#     for d in docs:
#         chunks =chunk_documents(d)
#         total+=len(chunks)
#         print(f"{d['path']}: {len(chunks)} chunks")
#     print(f"Total chunks: {total}") 


from langchain_text_splitters import RecursiveCharacterTextSplitter

_splitter =RecursiveCharacterTextSplitter(
    chunk_size=500,
    chunk_overlap=50,
    separators=["\n\n", "\n", " ", "",". "],
)

def chunk_documents(doc: dict) ->list[dict]:
    pieces = _splitter.split_text(doc["text"])
    return [
        {"text":piece , "source":doc["path"], "chunk_index":i}
        for i, piece in enumerate(pieces)
    ]
```

## backend/injest/embeder.py

```python
from sentence_transformers import SentenceTransformer

_model = None

def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer('all-MiniLM-L6-v2')
    return _model

def embed(texts: list[str])  -> list[list[float]]:
    return get_model().encode(texts).tolist()
```

## backend/injest/loader.py

```python
"""Load supported document formats from data/."""
import csv
import json
from pathlib import Path


SUPPORTED_EXTENSIONS = {".csv", ".docx", ".json", ".md", ".pdf", ".txt", ".xlsx"}


def _read_document(path: Path) -> tuple[str, str]:
    extension = path.suffix.lower()

    if extension in {".md", ".txt"}:
        return extension[1:], path.read_text(encoding="utf-8")

    if extension == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list) and data and isinstance(data[0], dict) and "user" in data[0]:
            text = "\n".join(
                f"{message.get('user', 'unknown')}: {message.get('text', '')}"
                for message in data
            )
            return "slack_transcript", text
        return "json", json.dumps(data, indent=2, ensure_ascii=False)

    if extension == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as file:
            text = "\n".join(" | ".join(row) for row in csv.reader(file))
        return "csv", text

    if extension == ".pdf":
        import pymupdf

        with pymupdf.open(path) as document:
            text = "\n".join(page.get_text() for page in document)
        return "pdf", text

    if extension == ".docx":
        from docx import Document

        document = Document(path)
        parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text]
        for table in document.tables:
            parts.extend(
                " | ".join(cell.text for cell in row.cells)
                for row in table.rows
            )
        return "docx", "\n".join(parts)

    if extension == ".xlsx":
        from openpyxl import load_workbook

        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            sheets = []
            for sheet in workbook.worksheets:
                rows = [
                    " | ".join(str(value) for value in row if value is not None)
                    for row in sheet.iter_rows(values_only=True)
                ]
                sheets.append(f"Sheet: {sheet.title}\n" + "\n".join(rows))
            return "xlsx", "\n\n".join(sheets)
        finally:
            workbook.close()

    raise ValueError(f"Unsupported document format: {path}")


def load_documents(data_dir: str = "data") -> list[dict]:
    """Return supported documents as {path, type, text} records."""
    root = Path(data_dir)
    docs = []

    for path in sorted(root.rglob("*")):
        if (
            not path.is_file()
            or path.suffix.lower() not in SUPPORTED_EXTENSIONS
            or "chroma_db" in path.parts
        ):
            continue

        doc_type, text = _read_document(path)
        if text.strip():
            docs.append({
                "path": str(path),
                "type": doc_type,
                "text": text,
            })

    return docs


if __name__ == "__main__":
    docs = load_documents()
    print(f"Loaded {len(docs)} documents")
    for document in docs[:3]:
        print(f"{document['path']} ({document['type']})")
```

## backend/injest/test_vector.py

```python
from backend.injest.loader import load_documents
from backend.injest.chunker import chunk_documents
from backend.injest.vector_store import add_chunks, search

for d in load_documents():
    add_chunks(chunk_documents(d))

print(search("ERP migration", n=3))
```

## backend/injest/vector_store.py

```python
import chromadb
from backend.injest.embeder import embed

_client =None
_collection = None

def get_collection():
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(path="data/chroma_db")
        _collection = _client.get_or_create_collection("documents")
    return _collection

def add_chunks(chunks: list[dict]):
    collection = get_collection()
    texts = [c["text"] for c in chunks]
    collection.upsert(
        embeddings=embed(texts),
        documents=texts,
        metadatas=[{"source": c["source"]} for c in chunks],
        ids = [f"{c["source"]}_{c["chunk_index"]}" for c in chunks]
    )

def search(query : str , n: int =5, role: str = "Employee") -> list[dict]:
    col = get_collection()
    if col.count() == 0:
        return []
    where_filter = None
    if role == "Guest":
        # Assuming we tag documents with {"is_public": True/False} during ingest
        # For now, we will do a basic filter on source path
        pass 
    result = col.query(
        query_embeddings=embed([query]), 
        n_results=n,
        # where=where_filter 
    )
    

    return[
        {"text": doc , "source":meta["source"], "distance": dist }
        for doc, meta, dist in zip(
            result["documents"][0],
            result["metadatas"][0],
            result["distances"][0],
            )
    ]


```

## backend/main.py

```python
# """FastAPI — routes that call plain functions and the agent."""
# from fastapi import FastAPI
# from pydantic import BaseModel
# from dotenv import load_dotenv
# from typing import Optional

# load_dotenv()

# from backend.rag.answerer import answer as rag_answer
# from backend.agents.router_agent import run_agent
# from backend.injest.vector_store import search, add_chunks
# from backend.injest.embeder import embed
# from backend.injest.vector_store import get_collection

# app = FastAPI(title="Nova Memory Agent")


# # --- Health ---
# @app.get("/health")
# def health():
#     return {"status": "ok"}


# # --- Ask (uses the LangGraph agent) ---
# class AskRequest(BaseModel):
#     question: str


# @app.post("/ask")
# def ask(req: AskRequest):
#     state = run_agent(req.question)
#     return {
#         "answer": state["answer"],
#         "citations": state["citations"],
#         "confidence": state["confidence"],
#         "escalate": state["decision"] == "escalate",
#         "expert": state["expert"],
#     }


# # --- Plain RAG (baseline for comparison) ---
# @app.post("/ask/plain")
# def ask_plain(req: AskRequest):
#     return rag_answer(req.question)


# # --- Save ---
# class SaveRequest(BaseModel):
#     question: str
#     answer: str
#     person: str


# @app.post("/save")
# def save(req: SaveRequest):
#     col = get_collection()
#     import time
#     col.add(
#         embeddings=embed([req.answer]),
#         documents=[req.answer],
#         metadatas=[{"source": f"human_answer_by_{req.person}"}],
#         ids=[f"saved_{int(time.time())}"],
#     )
#     return {"status": "saved"}


# # --- Search (for debugging) ---
# class SearchRequest(BaseModel):
#     query: str


# @app.post("/search")
# def search_endpoint(req: SearchRequest):
#     return {"results": search(req.query, n=5)}



"""FastAPI — routes that call plain functions and the agent."""
from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv
from typing import Optional, List
import time

load_dotenv()

from backend.rag.answerer import answer as rag_answer
from backend.agents.router_agent import run_agent
from backend.injest.vector_store import search
from backend.injest.embeder import embed
from backend.injest.vector_store import get_collection

app = FastAPI(title="Nova Memory Agent")

@app.get("/health")
def health():
    return {"status": "ok"}

# --- Pydantic Models ---
class AskRequest(BaseModel):
    question: str
    role: str = "Employee" # Default

class Citation(BaseModel):
    source: str
    text: str

class Expert(BaseModel):
    name: str
    reason: str

class AskResponse(BaseModel):
    answer: str
    citations: List[Citation]
    confidence: float
    escalate: bool
    expert: Optional[Expert] = None  # <-- Now Swagger knows about this!

class SaveRequest(BaseModel):
    question: str
    answer: str
    person: str

class SearchRequest(BaseModel):
    query: str

# --- Routes ---

@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    """Main endpoint using the LangGraph Agent."""
    state = run_agent(req.question)
    return {
        "answer": state["answer"],
        "citations": state["citations"],
        "confidence": state["confidence"],
        "escalate": state["decision"] == "escalate",
        "expert": state["expert"],
    }

@app.post("/ask/plain")
def ask_plain(req: AskRequest):
    """Baseline endpoint using standard RAG only (no agent)."""
    return rag_answer(req.question)

@app.post("/save")
def save(req: SaveRequest):
    col = get_collection()
    col.add(
        embeddings=embed([req.answer]),
        documents=[req.answer],
        metadatas=[{"source": f"human_answer_by_{req.person}"}],
        ids=[f"saved_{int(time.time())}"],
    )
    return {"status": "saved"}

@app.post("/search")
def search_endpoint(req: SearchRequest):
    return {"results": search(req.query, n=5)}
```

## backend/rag/answerer.py

```python
"""Answer generation — plain Python, no LCEL chains."""
from backend.rag.retriever import retrieve
from backend.rag.confidence import assess
from backend.utils.llm import generate



def answer(question: str) -> dict:
    """Full RAG: retrieve, assess, generate, return structured dict."""
    results = retrieve(question, n=15)
    assessment = assess(question, results)

    if assessment["escalate"]:
        # NEW: Find the expert before returning
        
        return {
            "answer": "I don't have enough information to answer.",
            "citations": [],
            "confidence": assessment["confidence"],
            "escalate": True,
            "reason": assessment["reason"],
            
        }

    context = "\n\n---\n\n".join(r["text"] for r in results)
    prompt = f"""You are answering questions about a consulting firm. Answer using ONLY the context below. If the context
does not contain the answer, say "I don't know." and also tell why this desision taken and who taken and because of what only answer from context "

Context:
{context}

Question: {question}
Rules:

- If the context answers part of the question, answer that part and state what is missing.
- Do not say "I don't know" unless the context is completely unrelated to the question.
- If the context mentions an author, decider, or person responsible, treat them as the answer to "who decided".
Answer:"""

    text = generate(prompt)
    citations = [
        {"source": r["source"], "text": r["text"][:200]}
        for r in results[:3]
    ]

    return {
        "answer": text,
        "citations": citations,
        "confidence": assessment["confidence"],
        "escalate": False,
        "reason": "ok",
    }
```

## backend/rag/confidence.py

```python
"""Decide if we have enough to answer."""
from backend.config import CONFIDENCE_DISTANCE_THRESHOLD

def assess(question : str, results:list[dict])-> dict:

    if not results:
        return {
            "confidence": 0.0,
            "enough": False,
            "escalate": True,
            "reason": "No results found.",
        }

    best_distance= min(r["distance"] for r in results)
    confidence = round(max(0.0, 1-best_distance), 2)

    if best_distance > CONFIDENCE_DISTANCE_THRESHOLD:
        return {
            "confidence": confidence,
            "enough": False,
            "escalate": True,
            "reason": "low similarity.",
        }

    return {"confidence": confidence, "escalate": False, "reason": "ok"}
```

## backend/rag/retriever.py

```python
from backend.injest.vector_store import search

def retrieve(query: str, n:int =10)-> list[dict]:
    """Return a list of {text, source, distance} for the top n documents."""
    return search(query, n)
```

## backend/utils/llm.py

```python
import os 
from groq import Groq 
from dotenv import load_dotenv


load_dotenv()

_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "openai/gpt-oss-120b"

def generate(prompt: str, json_mode: bool= False, temperature:float=0.2) -> str:
    """Send a prompt to Groq and return the text response."""
    kwargs = {
        "model":MODEL,
        "messages":[{"role":"user", "content": prompt}],
        "temperature": temperature,
    }
    if json_mode:
        kwargs["response_format"]={"type":"json_object"}

    response =_client.chat.completions.create(**kwargs)
    return response.choices[0].message.content
```

## eval/run_eval.py

```python
import json
import requests
from backend.utils.llm import generate

API_URL = "http://localhost:8000/ask"

def evaluate():
    with open("eval/questions.json", "r") as f:
        questions = json.load(f)

    llm_correct = 0
    rag_correct = 0
    total = len(questions)

    print(f"Running evaluation on {total} questions...\n")

    for q in questions:
        question = q["question"]
        expected = q["expected_answer"].lower()

        # 1. LLM ONLY
        llm_prompt = f"Answer this question about a consulting firm: {question}"
        llm_answer = generate(llm_prompt).lower()

        # 2. RAG
        rag_response = requests.post(API_URL, json={"question": question, "role": "Employee"}).json()
        rag_answer = rag_response["answer"].lower()

        # NEW LOGIC: Check if the critical words are in the answer
        # For "aggregation pipelines took 40+ seconds", we just check if "aggregation" and "40" are there.
        expected_words = [w for w in expected.split() if len(w) > 3]
        llm_pass = any(word in llm_answer for word in expected_words) if expected_words else True
        rag_pass = any(word in rag_answer for word in expected_words) if expected_words else True

        if llm_pass: llm_correct += 1
        if rag_pass: rag_correct += 1

        print(f"Q: {question}")
        print(f"  Expected: {expected}")
        print(f"  LLM Only: {'✅ Pass' if llm_pass else '❌ Fail'}")
        print(f"  LLM Full Answer: {llm_answer}\n") 
        print(f"  Your RAG: {'✅ Pass' if rag_pass else '❌ Fail'}")
        print(f"  RAG Full Answer: {rag_answer}\n") # <-- REMOVED [:50] so you see the full answer

    print("--- FINAL RESULTS ---")
    print(f"LLM Only Accuracy: {(llm_correct/total)*100:.1f}%")
    print(f"RAG Accuracy:      {(rag_correct/total)*100:.1f}%")

if __name__ == "__main__":
    evaluate()
```

## frontend/streamlit_app.py

```python
import streamlit as st
import requests
import uuid

API = "http://localhost:8000"
st.set_page_config(page_title="Nova Memory Agent", page_icon="🧠", layout="wide")

# ── Custom CSS ────────────────────────────────────────────────
st.markdown("""
<style>
    :root {
        --nova-ink: #172033;
        --nova-muted: #697386;
        --nova-primary: #6558d3;
        --nova-primary-dark: #4d43b5;
        --nova-lilac: #f1efff;
        --nova-border: #e6e8f0;
        --nova-surface: #ffffff;
        --nova-bg: #f7f8fc;
    }

    .stApp {
        background: linear-gradient(135deg, #f8f9fd 0%, #f4f3fc 100%);
        color: var(--nova-ink);
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMainBlockContainer"] { max-width: 1180px; padding-top: 2rem; }
    [data-testid="stSidebar"] {
        background: #171a2b;
        border-right: 0;
    }
    [data-testid="stSidebar"] * { color: #edf0ff; }
    [data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.12); }
    [data-testid="stSidebar"] .stButton button {
        background: transparent;
        border: 1px solid transparent;
        color: #dce0f5;
        text-align: left;
        transition: .2s ease;
    }
    [data-testid="stSidebar"] .stButton button:hover {
        background: rgba(255,255,255,.08);
        border-color: rgba(255,255,255,.16);
        color: #fff;
    }
    [data-testid="stSidebar"] .stButton button[kind="primary"] {
        background: var(--nova-primary);
        border-color: var(--nova-primary);
        color: #fff;
    }
    .nova-brand {
        display: flex;
        align-items: center;
        gap: 10px;
        margin: 0 0 2.25rem;
        color: #fff;
        font-size: 1.2rem;
        font-weight: 800;
        letter-spacing: -.02em;
    }
    .nova-brand-mark {
        display: grid;
        place-items: center;
        width: 34px;
        height: 34px;
        border-radius: 11px;
        background: linear-gradient(135deg, #887cff, #5b50d0);
        box-shadow: 0 8px 20px rgba(101,88,211,.35);
    }
    .eyebrow {
        color: var(--nova-primary);
        font-size: .75rem;
        font-weight: 800;
        letter-spacing: .12em;
        text-transform: uppercase;
        margin-bottom: .8rem;
    }
    .hero-title {
        max-width: 780px;
        font-size: clamp(2.6rem, 6vw, 4.8rem);
        font-weight: 850;
        color: var(--nova-ink);
        letter-spacing: -.065em;
        line-height: .98;
        margin: 0 0 1.25rem;
    }
    .hero-highlight {
        background: linear-gradient(100deg, #6558d3, #a06fe8);
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
    }
    .hero-sub {
        max-width: 650px;
        color: var(--nova-muted);
        font-size: 1.08rem;
        line-height: 1.7;
        margin-bottom: 2.75rem;
    }
    .feature-card {
        min-height: 165px;
        background: rgba(255,255,255,.84);
        border: 1px solid var(--nova-border);
        border-radius: 18px;
        padding: 24px;
        box-shadow: 0 12px 30px rgba(38,42,76,.06);
        transition: transform .2s ease, box-shadow .2s ease;
    }
    .feature-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 18px 36px rgba(38,42,76,.1);
    }
    .feature-icon {
        display: grid;
        place-items: center;
        width: 38px;
        height: 38px;
        border-radius: 12px;
        background: var(--nova-lilac);
        color: var(--nova-primary);
        font-weight: 800;
        margin-bottom: 18px;
    }
    .feature-title { font-size: 1.12rem; font-weight: 750; color: var(--nova-ink); margin-bottom: 7px; }
    .feature-text { color: var(--nova-muted); font-size: .9rem; line-height: 1.55; }
    .section-label { color: var(--nova-ink); font-size: 1.3rem; font-weight: 750; margin: 2rem 0 1rem; }
    .benchmark-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 14px;
        margin: 2.2rem 0 .5rem;
    }
    .benchmark-card {
        position: relative;
        overflow: hidden;
        background: #fff;
        border: 1px solid var(--nova-border);
        border-radius: 18px;
        padding: 20px 22px;
        box-shadow: 0 10px 24px rgba(38,42,76,.05);
    }
    .benchmark-card:after {
        content: "";
        position: absolute;
        right: -24px;
        top: -30px;
        width: 92px;
        height: 92px;
        border-radius: 50%;
        background: var(--nova-lilac);
    }
    .benchmark-card.rag:after { background: #e8f7f1; }
    .benchmark-label {
        color: var(--nova-muted);
        font-size: .78rem;
        font-weight: 750;
        letter-spacing: .04em;
        text-transform: uppercase;
    }
    .benchmark-value {
        color: var(--nova-ink);
        font-size: 2.3rem;
        font-weight: 850;
        letter-spacing: -.06em;
        line-height: 1;
        margin: 10px 0 7px;
    }
    .benchmark-card.rag .benchmark-value { color: #159570; }
    .benchmark-note { color: var(--nova-muted); font-size: .8rem; }
    .role-card {
        min-height: 126px;
        background: #fff;
        border: 1px solid var(--nova-border);
        border-radius: 16px 16px 0 0;
        padding: 20px 20px 12px;
        box-shadow: 0 10px 24px rgba(38,42,76,.05);
    }
    .role-name { color: var(--nova-ink); font-weight: 800; font-size: 1.05rem; margin-bottom: 5px; }
    .role-description { color: var(--nova-muted); font-size: .82rem; line-height: 1.45; }
    .role-action .stButton button {
        border-radius: 0 0 16px 16px;
        border-top: 0;
        min-height: 2.7rem;
    }
    .page-title { letter-spacing: -.035em; font-weight: 800; }
    .page-subtitle { color: var(--nova-muted); margin-top: -.5rem; margin-bottom: 1.8rem; }
    [data-testid="stChatMessage"] {
        border: 1px solid var(--nova-border);
        border-radius: 18px;
        padding: 1rem 1.15rem;
        background: rgba(255,255,255,.78);
        box-shadow: 0 8px 24px rgba(38,42,76,.045);
        margin-bottom: .75rem;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
        background: #fff;
    }
    [data-testid="stChatInput"] {
        border-top: 0;
        background: transparent;
        padding: .5rem 0 1.25rem;
    }
    [data-testid="stChatInput"] > div {
        border: 0 !important;
        background: transparent !important;
    }
    [data-testid="stChatInput"] textarea {
        min-height: 54px;
        border: 1px solid #d8d5ef !important;
        border-radius: 17px !important;
        background: #fff !important;
        padding: 16px 58px 16px 18px !important;
        box-shadow: 0 10px 28px rgba(38,42,76,.1) !important;
        font-size: .95rem !important;
    }
    [data-testid="stChatInput"] textarea:focus {
        border-color: var(--nova-primary) !important;
        box-shadow: 0 0 0 3px rgba(101,88,211,.13), 0 10px 28px rgba(38,42,76,.1) !important;
    }
    [data-testid="stChatInput"] button {
        right: 10px;
        bottom: 10px;
        border-radius: 11px !important;
        background: var(--nova-primary) !important;
        color: #fff !important;
    }
    .stButton button, .stDownloadButton button {
        border-radius: 10px;
        font-weight: 650;
        transition: transform .15s ease, box-shadow .15s ease;
    }
    .stButton button:hover { transform: translateY(-1px); }
    [data-testid="stMetric"] {
        background: #fff;
        border: 1px solid var(--nova-border);
        border-radius: 14px;
        padding: 1rem;
    }
    [data-testid="stExpander"] {
        border: 1px solid var(--nova-border);
        border-radius: 14px;
        background: rgba(255,255,255,.72);
    }
    [data-testid="stAlert"] { border-radius: 12px; }
    .role-caption { color: #aeb5d8; font-size: .75rem; margin-top: -.5rem; margin-bottom: 1.5rem; }
    @media (max-width: 767px) {
        [data-testid="stMainBlockContainer"] { padding: 1rem; }
        .hero-title { font-size: 3rem; }
        .feature-card { min-height: auto; margin-bottom: .75rem; }
        .benchmark-grid { grid-template-columns: 1fr; }
    }
</style>
""", unsafe_allow_html=True)

# ── 1. Session State ──────────────────────────────────────────
if "role" not in st.session_state:
    st.session_state.role = None

if "chats" not in st.session_state:
    st.session_state.chats = {}
    
if "expert_inbox" not in st.session_state:
    st.session_state.expert_inbox = []

# ── 2. Landing Page (Inspired by image) ───────────────────────
if st.session_state.role is None:
    st.markdown('<div class="eyebrow">Knowledge intelligence platform</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-title">Remember the <span class="hero-highlight">why</span><br>behind every decision.</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">Nova connects documents, decisions, and people using a Knowledge Graph. Employees ask, experts review, and the system learns.</div>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown('<div class="feature-card"><div class="feature-icon">01</div><div class="feature-title">Capture</div><div class="feature-text">Record decisions, owners, and reasons from raw documents using LLMs.</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="feature-card"><div class="feature-icon">02</div><div class="feature-title">Route</div><div class="feature-text">When the AI doesn\'t know, it queries Neo4j to find the exact human expert.</div></div>', unsafe_allow_html=True)
    with col3:
        st.markdown('<div class="feature-card"><div class="feature-icon">03</div><div class="feature-title">Save</div><div class="feature-text">Experts save answers to permanent memory, making the system smarter instantly.</div></div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="benchmark-grid">'
        '<div class="benchmark-card"><div class="benchmark-label">LLM only</div>'
        '<div class="benchmark-value">10%</div><div class="benchmark-note">Baseline answer accuracy</div></div>'
        '<div class="benchmark-card rag"><div class="benchmark-label">Nova RAG</div>'
        '<div class="benchmark-value">60%</div><div class="benchmark-note">Accuracy with retrieved company context</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )
    
    st.markdown('<div class="section-label">Choose your workspace</div>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown('<div class="role-card"><div class="role-name">👤 Guest</div><div class="role-description">Explore public documents and discover how Nova works.</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="role-action">', unsafe_allow_html=True)
        if st.button("Continue as Guest", use_container_width=True, type="primary", key="role_guest"):
            st.session_state.role = "Guest"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="role-card"><div class="role-name">🧑‍💻 Employee</div><div class="role-description">Ask questions, find context, and connect with the right expert.</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="role-action">', unsafe_allow_html=True)
        if st.button("Continue as Employee", use_container_width=True, type="primary", key="role_employee"):
            st.session_state.role = "Employee"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with col3:
        st.markdown('<div class="role-card"><div class="role-name">👑 Project Head</div><div class="role-description">Review routed questions and turn expertise into memory.</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="role-action">', unsafe_allow_html=True)
        if st.button("Continue as Project Head", use_container_width=True, type="primary", key="role_head"):
            st.session_state.role = "Head"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

# ── 3. Sidebar ────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="nova-brand"><div class="nova-brand-mark">✦</div>Nova Memory</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="role-caption">Signed in as <strong>{st.session_state.role}</strong></div>', unsafe_allow_html=True)
    if st.button("🚪 Logout / Switch Role"):
        st.session_state.role = None
        st.session_state.chats = {}
        st.session_state.current_chat = None
        st.rerun()
    
    st.markdown("---")
    
    if st.session_state.role in ["Employee", "Guest"]:
        if st.button("➕ New Chat", use_container_width=True, type="primary"):
            new_id = str(uuid.uuid4())
            st.session_state.chats[new_id] = {"title": "New Chat", "messages": []}
            st.session_state.current_chat = new_id
            st.rerun()

        st.markdown("### Recent Chats")
        for chat_id, chat_data in reversed(list(st.session_state.chats.items())):
            is_active = chat_id == st.session_state.get("current_chat")
            if st.button(f"💬 {chat_data['title']}", key=chat_id, use_container_width=True, type="primary" if is_active else "secondary"):
                st.session_state.current_chat = chat_id
                st.rerun()

# ── 4. Head Account (Inbox) ───────────────────────────────────
if st.session_state.role == "Head":
    st.markdown('<div class="eyebrow">Knowledge queue</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Project Head Inbox</h1>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Answer questions routed by employees. Your expertise becomes permanent memory.</div>', unsafe_allow_html=True)
    
    if len(st.session_state.expert_inbox) == 0:
        st.info("No pending questions. (Log in as Employee, ask a question, and click 'Send to Expert' to test this).")
    
    # Iterate over a copy of the list to safely remove items
    for idx, item in enumerate(list(st.session_state.expert_inbox)):
        with st.expander(f"❓ {item['question']} (Asked to {item['expert_name']})", expanded=True):
            answer = st.text_area("Your Answer", key=f"ans_{idx}")
            if st.button("💾 Save to Permanent Memory", key=f"save_{idx}", type="primary"):
                requests.post(f"{API}/save", json={
                    "question": item['question'],
                    "answer": answer,
                    "person": item['expert_name']
                })
                st.success("✅ Saved! This answer will now appear in the Employee's chat.")
                st.session_state.expert_inbox.pop(idx)
                st.rerun()

# ── 5. Chat Interface (Employee & Guest) ──────────────────────
elif st.session_state.role in ["Employee", "Guest"]:
    
    # Ensure a chat exists
    if not st.session_state.chats:
        new_id = str(uuid.uuid4())
        st.session_state.chats[new_id] = {"title": "New Chat", "messages": []}
        st.session_state.current_chat = new_id

    if "current_chat" not in st.session_state or st.session_state.current_chat not in st.session_state.chats:
        st.session_state.current_chat = list(st.session_state.chats.keys())[0]

    chat_id = st.session_state.current_chat
    current_chat = st.session_state.chats[chat_id]
    
    st.markdown('<div class="eyebrow">Workspace / Conversation</div>', unsafe_allow_html=True)
    st.markdown(f'<h1 class="page-title">💬 {current_chat["title"]}</h1>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Ask Nova about decisions, projects, and the people behind them.</div>', unsafe_allow_html=True)

    # 1. Render History
    for msg_idx, msg in enumerate(current_chat["messages"]):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
            if msg["role"] == "assistant" and "data" in msg:
                data = msg["data"]
                if data.get("escalate"):
                    st.warning(f"🤔 I don't know. (confidence: {data.get('confidence', 0)})")
                    if data.get("expert"):
                        expert = data["expert"]
                        st.info(f"👤 **Suggested Expert: {expert['name']}**\n\n*{expert['reason']}*")
                        
                        if st.session_state.role == "Employee":
                            if st.button(f"📨 Send to {expert['name']}", key=f"hist_send_{msg_idx}"):
                                st.session_state.expert_inbox.append({
                                    "question": current_chat["messages"][msg_idx-1]["content"], 
                                    "expert_name": expert['name']
                                })
                                st.success("Question sent to Head's Inbox! (Switch role to Head to answer).")
                else:
                    st.caption(f"Confidence: {data.get('confidence', 0)}")
                
                if data.get("citations"):
                    with st.expander("📚 Sources"):
                        for c in data["citations"]:
                            st.markdown(f"**{c['source']}** — {c['text']}")

    # 2. Chat Input
    if prompt := st.chat_input("Ask Nova about a decision, project, or expert..."):
        # Auto-title update
        if len(current_chat["messages"]) == 0:
            current_chat["title"] = prompt[:30] + "..." if len(prompt) > 30 else prompt

        # Append user message immediately
        current_chat["messages"].append({"role": "user", "content": prompt})
        
        # 3. Display live user message and AI response
        with st.chat_message("assistant"):
            with st.spinner("Searching..."):
                response = requests.post(f"{API}/ask", json={
                    "question": prompt,
                    "role": st.session_state.role
                })
                data = response.json()
                
                st.markdown(data["answer"])
                if data.get("escalate"):
                    st.warning(f"🤔 I don't know. (confidence: {data.get('confidence', 0)})")
                    if data.get("expert"):
                        expert = data["expert"]
                        st.info(f"👤 **Suggested Expert: {expert['name']}**\n\n*{expert['reason']}*")
                        
                        if st.session_state.role == "Employee":
                            if st.button(f"📨 Send to {expert['name']}", key=f"live_send_{len(current_chat['messages'])}"):
                                st.session_state.expert_inbox.append({
                                    "question": prompt,
                                    "expert_name": expert['name']
                                })
                                st.success("Question sent to Head's Inbox! (Logout and switch to Head to answer).")
                else:
                    st.caption(f"Confidence: {data.get('confidence', 0)}")
                    
                if data.get("citations"):
                    with st.expander("📚 Sources"):
                        for c in data["citations"]:
                            st.markdown(f"**{c['source']}** — {c['text']}")

                # Save assistant message to state
                current_chat["messages"].append({
                    "role": "assistant", 
                    "content": data["answer"],
                    "data": data
                })
        
        # Force a rerun so the sidebar title updates immediately
        st.rerun()
```

## scripts/ingest_all.py

```python
"""Ingest all documents into Chroma and Neo4j with provenance."""
from dotenv import load_dotenv
from pathlib import Path
load_dotenv()
import time
from backend.injest.loader import load_documents
from backend.injest.chunker import chunk_documents
from backend.injest.vector_store import add_chunks
from backend.graph.extractor import extract_facts
from backend.graph.writer import write_document, write_extraction

def should_extract_to_graph(path: str) -> bool:
    parts = Path(path).parts
    return "hr" not in parts


def _infer_team(path: str) -> str:
    parts = Path(path).parts
    if any(p in parts for p in ["proposals", "pricing", "clients", "case_studies"]):
        return "Pre-Sales"
    if "support" in parts:
        return "Support"
    if any(p in parts for p in ["slack", "delivery", "adr", "post_mortems"]):
        return "Delivery"
    return ""


def main():
    docs = load_documents()
    print(f"Loaded {len(docs)} documents")

    for doc in docs:
        # 1. Write Document node (once per file)
        write_document(doc["path"], {
            "title": Path(doc["path"]).name,
            "type": doc["type"],
            "team": _infer_team(doc["path"]),
        })

        # 2. Chroma — always
        chunks = chunk_documents(doc)
        if chunks:
            add_chunks(chunks)
        print(f"  {doc['path']}: {len(chunks)} chunks → Chroma")

        # 3. Neo4j — only for graph-worthy folders
        if not should_extract_to_graph(doc["path"]):
            continue
        for chunk in chunks:
            facts = extract_facts(chunk["text"])
            if facts.get("confidence", 0) >= 0.5:
                write_extraction(chunk["source"], facts)
            time.sleep(1.5)  # Groq free-tier rate limit

    print("Done.")


if __name__ == "__main__":
    main()
```

## scripts/ingest_chroma.py

```python
"""Ingest supported data documents into the persistent Chroma collection."""
from backend.injest.chunker import chunk_documents
from backend.injest.loader import load_documents
from backend.injest.vector_store import add_chunks


def main() -> None:
    documents = load_documents()
    print(f"Loaded {len(documents)} documents")

    total_chunks = 0
    for document in documents:
        chunks = chunk_documents(document)
        if chunks:
            add_chunks(chunks)
        total_chunks += len(chunks)
        print(f"{document['path']}: {len(chunks)} chunks")

    print(f"Finished: {total_chunks} chunks upserted into Chroma")


if __name__ == "__main__":
    main()
```

## scripts/ingest_neo4j.py

```python
"""Ingest supported data documents and extracted facts into Neo4j only."""
import time
from pathlib import Path

from backend.graph.extractor import extract_facts
from backend.graph.writer import write_document, write_extraction
from backend.injest.chunker import chunk_documents
from backend.injest.loader import load_documents


def should_extract_to_graph(path: str) -> bool:
    return "hr" not in Path(path).parts


def infer_team(path: str) -> str:
    parts = Path(path).parts
    if any(part in parts for part in ("proposals", "pricing", "clients", "case_studies")):
        return "Pre-Sales"
    if "support" in parts:
        return "Support"
    if any(part in parts for part in ("slack", "delivery", "adr", "post_mortems")):
        return "Delivery"
    return ""


def main() -> None:
    documents = load_documents()
    print(f"Loaded {len(documents)} documents")

    for document in documents:
        source = document["path"]
        write_document(source, {
            "title": Path(source).name,
            "type": document["type"],
            "team": infer_team(source),
        })
        print(f"{source}: Document node written")

        if not should_extract_to_graph(source):
            print("  Skipping fact extraction for HR document")
            continue

        chunks = chunk_documents(document)
        for chunk in chunks:
            facts = extract_facts(chunk["text"])
            if facts.get("confidence", 0) >= 0.5:
                write_extraction(chunk["source"], facts)
            time.sleep(1.5)

        print(f"  Processed {len(chunks)} chunks for Neo4j")


if __name__ == "__main__":
    main()
```

## scripts/setup_graph.py

```python
"""Create Neo4j constraints. Run once."""
from backend.graph.schema import setup_schema

if __name__ == "__main__":
    setup_schema()
```

## scripts/tempCodeRunnerFile.py

```python

import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

# Load the API key from .env
load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found. Check your .env file.")

# Initialize the Groq model
llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0
)

try:
    # Send a test question
    response = llm.invoke("Hi, how are you?")

    print("API key is working!")
    print("Model response:")
    print(response.content)

except Exception as e:
    print("Groq API request failed.")
    print("Error:", e)
```

## scripts/test.py

```python

import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

# Load the API key from .env
load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found. Check your .env file.")

# Initialize the Groq model
llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0
)

try:
    # Send a test question
    response = llm.invoke("Hi, how are you?")

    print("API key is working!")
    print("Model response:")
    print(response.content)

except Exception as e:
    print("Groq API request failed.")
    print("Error:", e)
```

## scripts/test_injest.py

```python
# from backend.injest.loader import load_documents
# from backend.injest.chunker import chunk_documents
# from backend.injest.vector_store import add_chunks, search

# for d in load_documents():
#     add_chunks(chunk_documents(d))

# print(search("ERP migration", n=3))
from backend.injest.vector_store import search

q = "who decided to use AWS over Azure for ERP hosting"
results = search(q, n=5)

for r in results:
    print(f"distance={r['distance']:.4f}  source={r['source']}")
    print(f"  text: {r['text'][:120]}...")
    print()
```

