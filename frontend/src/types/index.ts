export type UserRole = "super_admin" | "manager" | "team_lead" | "engineer" | "employee";

export type TicketCategory =
  | "network" | "hardware" | "software" | "printer" | "security"
  | "email" | "cloud" | "database" | "server";

export type TicketPriority = "critical" | "high" | "medium" | "low";

export type TicketStatus =
  | "open" | "queued" | "assigned" | "in_progress"
  | "resolved" | "closed" | "escalated" | "rejected";

export type EscalationLevel = "none" | "team_lead" | "manager" | "department_head" | "super_admin";

export interface User {
  id: number;
  employee_code: string;
  full_name: string;
  email: string;
  phone?: string | null;
  role: UserRole;
  department_id?: number | null;
  branch_id?: number | null;
  designation?: string | null;
  is_active: boolean;
  is_verified: boolean;
  is_blocked: boolean;
  created_at: string;
}

export interface Department {
  id: number;
  name: string;
  description?: string | null;
}

export interface Branch {
  id: number;
  name: string;
  location?: string | null;
}

export interface Ticket {
  id: number;
  ticket_number: string;
  employee_id: number;
  department_id?: number | null;
  branch_id?: number | null;
  issue_title: string;
  description: string;
  attachment_path?: string | null;
  category?: TicketCategory | null;
  priority?: TicketPriority | null;
  status: TicketStatus;
  ai_confidence_score: number;
  ai_urgency_score: number;
  estimated_resolution_hours?: number | null;
  assigned_engineer_id?: number | null;
  sla_deadline?: string | null;
  escalation_level: EscalationLevel;
  duplicate_of_ticket_id?: number | null;
  created_at: string;
  updated_at: string;
  closed_at?: string | null;
}

export interface TicketHistoryEntry {
  id: number;
  old_status?: string | null;
  new_status?: string | null;
  note?: string | null;
  created_at: string;
}

export interface ChatMessage {
  id: number;
  ticket_id: number;
  sender_id: number;
  message: string;
  created_at: string;
}

export interface Notification {
  id: number;
  type: string;
  title: string;
  message: string;
  is_read: boolean;
  related_ticket_id?: number | null;
  created_at: string;
}

export interface EngineerProfile {
  id: number;
  user_id: number;
  skills?: string | null;
  certifications?: string | null;
  experience_years: number;
  expertise_score: number;
  current_workload: number;
  max_capacity: number;
  is_available: boolean;
  is_online: boolean;
  avg_resolution_time_hours: number;
  avg_rating: number;
  tickets_resolved_total: number;
}

export interface DashboardSummary {
  total_tickets: number;
  open_tickets: number;
  in_progress_tickets: number;
  closed_tickets: number;
  critical_tickets: number;
  sla_breached: number;
  avg_resolution_hours: number;
}

export interface CategoryBreakdown { category: string; count: number; }
export interface PriorityBreakdown { priority: string; count: number; }

export interface EngineerPerformance {
  engineer_id: number;
  full_name: string;
  tickets_resolved: number;
  avg_resolution_time_hours: number;
  avg_rating: number;
  current_workload: number;
}

export interface TicketAIAnalysis {
  category: TicketCategory;
  priority: TicketPriority;
  confidence_score: number;
  urgency_score: number;
  estimated_resolution_hours: number;
  similar_ticket_ids: number[];
  is_possible_duplicate: boolean;
  duplicate_ticket_id?: number | null;
}
