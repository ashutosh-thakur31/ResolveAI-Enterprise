# Class Diagram — ResolveAI Enterprise

Shows the core ORM entities plus the key service classes that implement the
AI/business logic (kept separate from the ORM layer by design — see
`app/services/`).

```mermaid
classDiagram
    class User {
        +int id
        +str employee_code
        +str full_name
        +str email
        +UserRole role
        +int department_id
        +int branch_id
        +bool is_active
        +bool is_blocked
    }

    class EngineerProfile {
        +int user_id
        +str skills
        +float experience_years
        +float expertise_score
        +int current_workload
        +bool is_available
        +float avg_rating
    }

    class Ticket {
        +str ticket_number
        +int employee_id
        +int assigned_engineer_id
        +TicketCategory category
        +TicketPriority priority
        +TicketStatus status
        +float ai_confidence_score
        +datetime sla_deadline
        +EscalationLevel escalation_level
    }

    class TicketClassifier {
        -Pipeline _pipeline
        +predict(text) ClassificationResult
        +retrain_from_tickets(resolved_tickets)
    }

    class AIEngine {
        +analyze_ticket(title, description, corpus) AnalysisResult
        +find_similar_tickets(text, corpus) List~SimilarTicket~
    }

    class AssignmentEngine {
        +assign_engineer(category, priority, candidates) AssignmentDecision
        +assign_from_queue(queued_tickets, candidates) List
        -_score_engineer(engineer, category, priority) float
    }

    class SlaEngine {
        +calculate_sla_deadline(priority, created_at) datetime
        +run_sla_check(db) dict
        +escalate_ticket(db, ticket, reason) Escalation
    }

    class ResumeParser {
        +parse_resume_text(raw_text) ParsedResume
    }

    class OCRService {
        +extract_text_from_image(path) str
    }

    User "1" -- "0..1" EngineerProfile : has profile
    User "1" -- "many" Ticket : raises
    User "1" -- "many" Ticket : assigned to
    Ticket ..> AIEngine : analyzed by
    AIEngine ..> TicketClassifier : uses
    Ticket ..> AssignmentEngine : assigned by
    AssignmentEngine ..> EngineerProfile : scores
    Ticket ..> SlaEngine : monitored by
    Ticket ..> OCRService : screenshot text extracted by
    User ..> ResumeParser : resume parsed by
```
