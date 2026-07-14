# Use Case Diagram — ResolveAI Enterprise

```mermaid
flowchart LR
    Employee((Employee))
    Engineer((Engineer))
    TeamLead((Team Lead))
    Manager((Manager))
    Admin((Super Admin))

    subgraph Ticket Lifecycle
        UC1[Raise Ticket\ntext / screenshot / voice]
        UC2[View Ticket Status & History]
        UC3[Chat with Engineer]
        UC4[Close Ticket & Give Feedback]
        UC5[Accept / Reject Ticket]
        UC6[Update Ticket Status]
    end

    subgraph AI Features
        UC7[AI Chatbot Support]
        UC8[Knowledge Base Search]
    end

    subgraph Management
        UC9[View Analytics Dashboard]
        UC10[Export PDF / Excel Reports]
        UC11[Manage Users]
        UC12[Manage Departments & Branches]
        UC13[View Audit Logs]
        UC14[Database Backup & Restore]
        UC15[Escalation Handling]
    end

    Employee --> UC1
    Employee --> UC2
    Employee --> UC3
    Employee --> UC4
    Employee --> UC7
    Employee --> UC8

    Engineer --> UC5
    Engineer --> UC6
    Engineer --> UC3
    Engineer --> UC2

    TeamLead --> UC9
    TeamLead --> UC15
    TeamLead --> UC2

    Manager --> UC9
    Manager --> UC10
    Manager --> UC15

    Admin --> UC11
    Admin --> UC12
    Admin --> UC13
    Admin --> UC14
    Admin --> UC9
    Admin --> UC10
```
