# Sequence Diagram — Ticket Creation, AI Analysis & Assignment

```mermaid
sequenceDiagram
    actor Employee
    participant API as FastAPI /api/tickets
    participant OCR as OCR Service
    participant AI as AI Engine (classifier + similarity)
    participant DB as PostgreSQL
    participant Assign as Assignment Engine
    participant Notif as Notification Service
    actor Engineer

    Employee->>API: POST /api/tickets (title, description, attachment?)
    API->>DB: Save ticket (status=open)
    alt attachment is a screenshot
        API->>OCR: extract_text_from_image()
        OCR-->>API: extracted error text
    end
    API->>AI: analyze_ticket(title, description [+ OCR text], recent tickets)
    AI-->>API: category, priority, confidence, urgency,\nestimated hours, similar/duplicate tickets
    API->>DB: Update ticket with AI results + SLA deadline
    API->>Assign: assign_engineer(category, priority, candidates)
    Assign-->>API: engineer_id or queued
    API->>DB: Update ticket (assigned_engineer_id, status)
    API->>Notif: notify(employee, "ticket created")
    API->>Notif: notify(engineer, "ticket assigned")
    Notif-->>Employee: Email + in-app notification
    Notif-->>Engineer: Email + in-app notification
    API-->>Employee: 201 Created (ticket JSON)

    Engineer->>API: POST /api/tickets/{id}/accept
    API->>DB: status = in_progress
    Engineer->>API: PUT /api/tickets/{id}/status (resolved)
    API->>DB: status = resolved, update engineer performance
    API->>DB: Insert into knowledge_base
    Employee->>API: POST /api/tickets/{id}/close
    API->>DB: status = closed, closed_at = now
```
