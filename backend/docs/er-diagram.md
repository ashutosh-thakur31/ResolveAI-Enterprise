# ER Diagram — ResolveAI Enterprise

Renders in GitHub, GitLab, and any Mermaid-aware Markdown viewer (or paste
into https://mermaid.live to view/export as an image).

```mermaid
erDiagram
    DEPARTMENTS ||--o{ USERS : "has"
    BRANCHES ||--o{ USERS : "has"
    USERS ||--o| ENGINEER_PROFILES : "extends (if engineer)"
    USERS ||--o{ RESUMES : "uploads/generates"
    USERS ||--o{ TICKETS : "raises"
    USERS ||--o{ TICKETS : "assigned to"
    DEPARTMENTS ||--o{ TICKETS : "scoped to"
    BRANCHES ||--o{ TICKETS : "scoped to"
    TICKETS ||--o{ TICKET_HISTORY : "has"
    TICKETS ||--o{ ASSIGNMENTS : "has"
    TICKETS ||--o{ CHAT_MESSAGES : "has"
    TICKETS ||--o| FEEDBACK : "has"
    TICKETS ||--o{ ESCALATIONS : "has"
    TICKETS ||--o| KNOWLEDGE_BASE : "sources"
    USERS ||--o{ NOTIFICATIONS : "receives"
    USERS ||--o{ AUDIT_LOGS : "performs"
    USERS ||--o{ PERFORMANCE : "tracked by period"

    USERS {
        int id PK
        string employee_code
        string full_name
        string email
        string role
        int department_id FK
        int branch_id FK
        bool is_active
        bool is_blocked
    }
    ENGINEER_PROFILES {
        int id PK
        int user_id FK
        string skills
        float experience_years
        float expertise_score
        int current_workload
        bool is_available
        float avg_rating
    }
    TICKETS {
        int id PK
        string ticket_number
        int employee_id FK
        int assigned_engineer_id FK
        string category
        string priority
        string status
        float ai_confidence_score
        datetime sla_deadline
        string escalation_level
        int duplicate_of_ticket_id FK
    }
    ASSIGNMENTS {
        int id PK
        int ticket_id FK
        int engineer_id FK
        float match_score
        bool accepted
    }
    ESCALATIONS {
        int id PK
        int ticket_id FK
        string level
        int escalated_to_id FK
    }
    RESUMES {
        int id PK
        int user_id FK
        string extracted_skills
        float expertise_score
    }
    KNOWLEDGE_BASE {
        int id PK
        string title
        string category
        int source_ticket_id FK
    }
```
