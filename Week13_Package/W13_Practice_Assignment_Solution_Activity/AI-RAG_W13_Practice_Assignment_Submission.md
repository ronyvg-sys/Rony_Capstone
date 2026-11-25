# AI-RAG · Week 13 — Practice Assignment Submission
## The Tool-Design Clinic

**Learner:** Rony George  
**Activity:** Week 13 Practice Assignment  
**Execution environment:** Vocareum, Python 3.10.14  
**Reference:** `AI-RAG_W13_Practice_Assignment.md`

---

## Part 1 — Diagnose the six broken tools

Each case was inspected using `cmd_run()` and checked using `cmd_grade()`. All six diagnoses were accepted by the notebook grader.

| Case | Symptom | Principle it breaks | Why | The fix |
|---|---|---|---|---|
| C1 — The tool called `data` | The model almost never calls it, and when it does, it selects it for the wrong things. | **Naming** | `data` is a noun, not an action, and tells the model nothing about what the tool does. | Rename it to a specific verb phrase, such as `get_weather` or `fetch_exchange_rate`. |
| C2 — The loose schema | The model passes wrong or missing arguments, and calls fail at runtime. | **Schema** | The parameters are untyped, so the model cannot tell what input shape is expected. | Type every parameter, mark required fields, and give optional fields sensible defaults using a typed schema such as Pydantic. |
| C3 — The silent description | The model cannot tell when to pick this tool instead of another tool. | **Description** | “Gets the status.” does not explain when to use the tool or what it returns. | Write a model-facing description that clearly says when to use the tool and what information it returns. |
| C4 — The unsafe retry | After a timeout and retry, users receive duplicate notifications. | **Idempotency** | Sending a notification has a side effect, but the tool is marked idempotent. A retry can therefore send the notification twice. | Mark the tool `idempotent=False`, declare its side effect, and use a deduplication key before retrying. |
| C5 — The overloaded `handle` | One tool tries to do three jobs, so the model selects it unpredictably. | **Naming** | `handle` is vague, and the tool combines order lookup, refund processing and customer email in one operation. | Split it into separate, single-purpose tools with specific verb names, such as `lookup_order`, `issue_refund` and `send_customer_email`. |
| C6 — The catch-all description | The tool is selected for almost every question, crowding out better tools. | **Description** | The description claims that it can answer any question, so the model reaches for it by default. | Scope the description to the tool’s actual capability and state what it must not be used for. |

### Part 1 validation record

The following notebook grading commands were executed and returned **Correct**:

```python
cmd_grade('C1', 'naming')
cmd_grade('C2', 'schema')
cmd_grade('C3', 'description')
cmd_grade('C4', 'idempotency')
cmd_grade('C5', 'naming')
cmd_grade('C6', 'description')
```

**Result: 6/6 diagnoses passed.**

---

## Part 2 — See what good looks like

The notebook command `cmd_lint('good')` was executed. All three reference tools passed all four principles.

| Reference tool | Naming | Schema | Description | Idempotency |
|---|---|---|---|---|
| `search_web` | Pass | Pass | Pass | Pass |
| `query_sql` | Pass | Pass | Pass | Pass |
| `calculate` | Pass | Pass | Pass | Pass |

**Result: 12/12 checks passed.**

### What the reference tools demonstrate

- **Naming:** Each tool has a clear, verb-first `snake_case` name.
- **Schema:** All parameters are typed.
- **Description:** Each description is clear, scoped and written to guide the model.
- **Idempotency:** Idempotency is declared consistently with the tool’s side effects.

---

## Part 3 — Apply the principles to the capstone

### Selected tool: `search_project_documents`

**Purpose:** Retrieve relevant passages from internal project documents to answer project-related questions.

The tool is intended for document sources such as:
- Project status reports
- Risk registers
- Meeting minutes
- Project dependency documents

### 3.1 Name

```python
name = "search_project_documents"
```

The name is specific, verb-first and uses `snake_case`.

### 3.2 Typed Pydantic schema

```python
from pydantic import BaseModel, Field

class SearchProjectDocumentsInput(BaseModel):
    query: str = Field(
        description="The project-related question or search query."
    )

    document_types: list[str] = Field(
        default_factory=list,
        description=(
            "Optional document types to search, such as "
            "risk_register, status_report or meeting_minutes. "
            "An empty list searches all supported document types."
        )
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Maximum number of relevant document chunks to return."
    )
```

**Schema decisions:**
- `query` is required.
- `document_types` is optional and defaults to an empty list, allowing the search to cover all supported project-document types when no filter is supplied.
- `top_k` is optional and defaults to `5`; validation restricts it to a value between 1 and 20.

### 3.3 Model-facing description

```python
description = """
Use this tool when the user asks questions about project information
contained in internal project documents, including project status
reports, risk registers, meeting minutes and project dependencies.

Returns the most relevant document passages with their source
information.

Do NOT use this tool for external web searches, live Jira queries
or database calculations.
"""
```

The description identifies when the tool should be selected, what it returns and which tasks belong to other tools.

### 3.4 Idempotency and side effects

```python
idempotent = True
has_side_effects = False
```

This tool is designed for read-only document retrieval. It does not modify documents or project records, so repeating the same search does not create additional side effects.

### 3.5 Complete tool specification

| Principle | Definition |
|---|---|
| Naming | `search_project_documents` |
| Schema | `SearchProjectDocumentsInput` — typed Pydantic model |
| Description | Model-facing description with usage guidance and exclusions |
| Idempotency | `True` |
| Side effects | `False` |

### 3.6 Validate the custom tool using Notebook 1's linter

The notebook defines `ToolSpec` and `lint(spec)`. After executing the clinic implementation cell in Notebook 1, run the following in a new code cell:

```python
from pydantic import BaseModel, Field

class SearchProjectDocumentsInput(BaseModel):
    query: str = Field(
        description="The project-related question or search query."
    )
    document_types: list[str] = Field(
        default_factory=list,
        description=(
            "Optional document types to search, such as "
            "risk_register, status_report or meeting_minutes. "
            "An empty list searches all supported document types."
        )
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Maximum number of relevant document chunks to return."
    )

description = """
Use this tool when the user asks questions about project information
contained in internal project documents, including project status
reports, risk registers, meeting minutes and project dependencies.
Returns the most relevant document passages with their source information.
Do NOT use this tool for external web searches, live Jira queries
or database calculations.
"""

schema = SearchProjectDocumentsInput.model_json_schema()

custom_spec = ToolSpec(
    name="search_project_documents",
    description=description,
    properties=schema["properties"],
    required=schema.get("required", []),
    idempotent=True,
    has_side_effects=False
)

_print_lint("search_project_documents (capstone)", custom_spec)

# Confirm that all four checks pass.
assert all(ok for _, ok, _ in lint(custom_spec))
print("\nAll four custom-tool checks passed.")
```

**Expected validation:** naming, schema, description and idempotency should all pass. This tests the tool specification against the notebook's four-principle linter; it does not implement or execute the actual document-retrieval function.

### 3.7 Reflection — principle that required the most thought

The principle I had to think hardest about was **Description**. Since the Project Management Knowledge Assistant will have multiple tools for retrieving project documents, accessing Jira information and generating reports, I need to clearly define when each tool should be selected. I included both usage boundaries and exclusions in the description to prevent the agent from selecting the wrong tool.

---

## Completion checklist

- [x] All six broken tools diagnosed and graded correct.
- [x] All three reference tools linted successfully against all four principles.
- [x] One capstone tool designed with a specific name, typed Pydantic schema, model-facing description and declared idempotency.
- [ ] Run the custom-tool linter cell and retain its successful output.
- [ ] Save this submission in the Week 13 assignment folder.
- [ ] Commit and push the Week 13 course-work changes to the intended GitHub repository.
- [ ] Pull the changes into local VS Code and validate the work there.

**Scope note:** `search_project_documents` is a tool-design specification for this assignment. The actual document-search implementation and integration into the capstone agent are separate development work.
