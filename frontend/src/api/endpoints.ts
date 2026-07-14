import { api } from "./client";
import type {
  User, Department, Branch, Ticket, TicketHistoryEntry, ChatMessage,
  Notification, EngineerProfile, DashboardSummary, CategoryBreakdown,
  PriorityBreakdown, EngineerPerformance, TicketAIAnalysis, TicketStatus, TicketPriority,
} from "@/types";

// ---------------------------------------------------------------------------
// Auth
// ---------------------------------------------------------------------------
export const authApi = {
  login: (email: string, password: string) =>
    api.post<{ access_token: string; refresh_token: string }>("/auth/login", { email, password }),
  register: (payload: Record<string, unknown>) => api.post<User>("/auth/register", payload),
  me: () => api.get<User>("/auth/me"),
  forgotPassword: (email: string) => api.post("/auth/forgot-password", { email }),
  resetPassword: (token: string, new_password: string) => api.post("/auth/reset-password", { token, new_password }),
  changePassword: (old_password: string, new_password: string) =>
    api.post("/auth/change-password", { old_password, new_password }),
  verifyEmail: (token: string) => api.post("/auth/verify-email", { token }),
};

// ---------------------------------------------------------------------------
// Org (departments / branches)
// ---------------------------------------------------------------------------
export const orgApi = {
  departments: () => api.get<Department[]>("/departments"),
  branches: () => api.get<Branch[]>("/branches"),
  createDepartment: (name: string, description?: string) => api.post<Department>("/departments", { name, description }),
  createBranch: (name: string, location?: string) => api.post<Branch>("/branches", { name, location }),
  deleteDepartment: (id: number) => api.delete(`/departments/${id}`),
  deleteBranch: (id: number) => api.delete(`/branches/${id}`),
};

// ---------------------------------------------------------------------------
// Users
// ---------------------------------------------------------------------------
export const usersApi = {
  list: (params?: Record<string, unknown>) => api.get<User[]>("/users", { params }),
  get: (id: number) => api.get<User>(`/users/${id}`),
  update: (id: number, payload: Record<string, unknown>) => api.put<User>(`/users/${id}`, payload),
  remove: (id: number) => api.delete(`/users/${id}`),
  block: (id: number) => api.post(`/users/${id}/block`),
  unblock: (id: number) => api.post(`/users/${id}/unblock`),
  resetPassword: (id: number, new_password: string) =>
    api.post(`/users/${id}/reset-password`, null, { params: { new_password } }),
  engineerProfile: (id: number) => api.get<EngineerProfile>(`/users/${id}/engineer-profile`),
  updateEngineerProfile: (id: number, payload: Partial<EngineerProfile>) =>
    api.put<EngineerProfile>(`/users/${id}/engineer-profile`, payload),
  listEngineers: (params?: Record<string, unknown>) => api.get<EngineerProfile[]>("/users/engineers/list", { params }),
};

// ---------------------------------------------------------------------------
// Tickets
// ---------------------------------------------------------------------------
export const ticketsApi = {
  list: (params?: Record<string, unknown>) => api.get<Ticket[]>("/tickets", { params }),
  get: (id: number) => api.get<Ticket>(`/tickets/${id}`),
  create: (formData: FormData) =>
    api.post<Ticket>("/tickets", formData, { headers: { "Content-Type": "multipart/form-data" } }),
  createVoice: (formData: FormData) =>
    api.post<Ticket>("/tickets/voice", formData, { headers: { "Content-Type": "multipart/form-data" } }),
  update: (id: number, payload: Record<string, unknown>) => api.put<Ticket>(`/tickets/${id}`, payload),
  accept: (id: number) => api.post<Ticket>(`/tickets/${id}/accept`),
  reject: (id: number, reason: string) => api.post<Ticket>(`/tickets/${id}/reject`, { reason }),
  updateStatus: (id: number, new_status: TicketStatus, resolution_note?: string) =>
    api.put<Ticket>(`/tickets/${id}/status`, null, { params: { new_status, resolution_note } }),
  close: (id: number) => api.post<Ticket>(`/tickets/${id}/close`),
  history: (id: number) => api.get<TicketHistoryEntry[]>(`/tickets/${id}/history`),
  analysis: (id: number) => api.get<TicketAIAnalysis>(`/tickets/${id}/analysis`),
  chatList: (id: number) => api.get<ChatMessage[]>(`/tickets/${id}/chat`),
  chatSend: (id: number, message: string) => api.post<ChatMessage>(`/tickets/${id}/chat`, { message }),
  feedback: (id: number, rating: number, comment?: string) =>
    api.post(`/tickets/${id}/feedback`, { rating, comment }),
};

// ---------------------------------------------------------------------------
// Resumes
// ---------------------------------------------------------------------------
export const resumesApi = {
  upload: (formData: FormData) =>
    api.post("/resumes/upload", formData, { headers: { "Content-Type": "multipart/form-data" } }),
  generate: (userId: number) => api.post(`/resumes/generate/${userId}`),
  forUser: (userId: number) => api.get(`/resumes/user/${userId}`),
};

// ---------------------------------------------------------------------------
// Notifications
// ---------------------------------------------------------------------------
export const notificationsApi = {
  list: (unreadOnly = false) => api.get<Notification[]>("/notifications", { params: { unread_only: unreadOnly } }),
  markRead: (id: number) => api.post(`/notifications/${id}/read`),
  markAllRead: () => api.post("/notifications/read-all"),
};

// ---------------------------------------------------------------------------
// Chatbot / Knowledge base
// ---------------------------------------------------------------------------
export const chatbotApi = {
  query: (message: string) => api.post("/chatbot/query", { message }),
  knowledgeBase: (q = "") => api.get("/knowledge-base", { params: { q } }),
};

// ---------------------------------------------------------------------------
// Dashboard
// ---------------------------------------------------------------------------
export const dashboardApi = {
  summary: () => api.get<DashboardSummary>("/dashboard/summary"),
  categoryBreakdown: () => api.get<CategoryBreakdown[]>("/dashboard/category-breakdown"),
  priorityBreakdown: () => api.get<PriorityBreakdown[]>("/dashboard/priority-breakdown"),
  engineerPerformance: () => api.get<EngineerPerformance[]>("/dashboard/engineer-performance"),
  monthlyTrend: (months = 6) => api.get("/dashboard/monthly-trend", { params: { months } }),
  branchComparison: () => api.get("/dashboard/branch-comparison"),
  departmentComparison: () => api.get("/dashboard/department-comparison"),
  exportExcelUrl: "/api/dashboard/export/excel",
  exportPdfUrl: "/api/dashboard/export/pdf",
};

// ---------------------------------------------------------------------------
// Admin
// ---------------------------------------------------------------------------
export const adminApi = {
  auditLogs: (limit = 200) => api.get("/admin/audit-logs", { params: { limit } }),
  settings: () => api.get("/admin/settings"),
  updateSetting: (key: string, value: string) => api.put(`/admin/settings/${key}`, null, { params: { value } }),
  backup: () => api.post("/admin/backup"),
  listBackups: () => api.get<string[]>("/admin/backups"),
};

export type { TicketPriority };
