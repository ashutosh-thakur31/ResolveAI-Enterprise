# Data Flow Diagram — ResolveAI Enterprise

## Level 0 (Context)

```mermaid
flowchart LR
    Employee((Employee))
    Engineer((Engineer))
    Manager((Manager / Team Lead / Admin))

    System[ResolveAI Service Desk System]

    Employee -->|Raises ticket, chats, gives feedback| System
    System -->|Status updates, notifications| Employee

    Engineer -->|Accepts/rejects, updates status| System
    System -->|Assigned tickets, SLA alerts| Engineer

    Manager -->|Manages users, views analytics| System
    System -->|Reports, dashboards| Manager
```

## Level 1 (Major processes)

```mermaid
flowchart TB
    subgraph Input
        A[Employee submits ticket\ntext / screenshot / voice]
    end

    A --> B[1.0 AI Analysis\nclassify category + priority\nOCR on screenshots\nsimilarity / duplicate check]
    B --> C[(Tickets DB)]
    B --> D[2.0 Smart Assignment\nscore available engineers\nqueue if none free]
    D --> C
    D --> E[Notify engineer + employee]

    C --> F[3.0 SLA Monitor\nruns every 2 minutes]
    F -->|approaching deadline| G[Send warning notification]
    F -->|breached| H[4.0 Escalation Engine\nTeam Lead -> Manager -> Dept Head -> Super Admin]
    H --> E

    C --> I[5.0 Analytics & Reporting\nsummary, charts, PDF/Excel export]
    I --> J[Manager / Admin Dashboard]

    C --> K[6.0 Knowledge Base\nresolved tickets feed the chatbot]
    K --> L[Employee Chatbot Query]
```
