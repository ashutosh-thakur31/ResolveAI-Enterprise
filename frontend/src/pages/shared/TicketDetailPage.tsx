import { useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery, useQueryClient, useMutation } from "@tanstack/react-query";
import { ticketsApi } from "@/api/endpoints";
import { useAuth } from "@/context/AuthContext";
import { Card, LoadingState } from "@/components/shared/Card";
import { PriorityBadge, StatusBadge, CategoryTag } from "@/components/shared/Badges";
import { SlaRing } from "@/components/shared/SlaRing";
import { format } from "date-fns";
import type { TicketStatus } from "@/types";

export function TicketDetailPage() {
  const { id } = useParams<{ id: string }>();
  const ticketId = Number(id);
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [chatText, setChatText] = useState("");
  const [rejectReason, setRejectReason] = useState("");
  const [showReject, setShowReject] = useState(false);
  const [resolutionNote, setResolutionNote] = useState("");
  const [feedbackRating, setFeedbackRating] = useState(5);
  const [feedbackComment, setFeedbackComment] = useState("");

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ["ticket", ticketId] });
    queryClient.invalidateQueries({ queryKey: ["ticket-history", ticketId] });
    queryClient.invalidateQueries({ queryKey: ["tickets"] });
  };

  const { data: ticket, isLoading } = useQuery({
    queryKey: ["ticket", ticketId],
    queryFn: () => ticketsApi.get(ticketId).then((r) => r.data),
    refetchInterval: 30000,
  });

  const { data: history } = useQuery({
    queryKey: ["ticket-history", ticketId],
    queryFn: () => ticketsApi.history(ticketId).then((r) => r.data),
  });

  const { data: analysis } = useQuery({
    queryKey: ["ticket-analysis", ticketId],
    queryFn: () => ticketsApi.analysis(ticketId).then((r) => r.data),
    enabled: !!ticket,
  });

  const { data: messages } = useQuery({
    queryKey: ["ticket-chat", ticketId],
    queryFn: () => ticketsApi.chatList(ticketId).then((r) => r.data),
    refetchInterval: 10000,
  });

  const acceptMutation = useMutation({ mutationFn: () => ticketsApi.accept(ticketId), onSuccess: invalidate });
  const rejectMutation = useMutation({
    mutationFn: () => ticketsApi.reject(ticketId, rejectReason),
    onSuccess: () => { invalidate(); setShowReject(false); setRejectReason(""); },
  });
  const closeMutation = useMutation({ mutationFn: () => ticketsApi.close(ticketId), onSuccess: invalidate });
  const statusMutation = useMutation({
    mutationFn: (status: TicketStatus) => ticketsApi.updateStatus(ticketId, status, resolutionNote),
    onSuccess: () => { invalidate(); setResolutionNote(""); },
  });
  const chatMutation = useMutation({
    mutationFn: () => ticketsApi.chatSend(ticketId, chatText),
    onSuccess: () => { setChatText(""); queryClient.invalidateQueries({ queryKey: ["ticket-chat", ticketId] }); },
  });
  const feedbackMutation = useMutation({
    mutationFn: () => ticketsApi.feedback(ticketId, feedbackRating, feedbackComment),
    onSuccess: invalidate,
  });

  if (isLoading || !ticket) return <LoadingState />;

  const isOwner = user?.id === ticket.employee_id;
  const isAssignedEngineer = user?.id === ticket.assigned_engineer_id;
  const canManage = user?.role === "manager" || user?.role === "super_admin" || user?.role === "team_lead";

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="flex items-start justify-between flex-wrap gap-4">
        <div>
          <p className="font-mono text-xs text-signal mb-1">{ticket.ticket_number}</p>
          <h2 className="font-display font-semibold text-xl">{ticket.issue_title}</h2>
          <div className="flex items-center gap-2 mt-2">
            <PriorityBadge priority={ticket.priority} />
            <StatusBadge status={ticket.status} />
            <CategoryTag category={ticket.category} />
          </div>
        </div>
        <SlaRing ticket={ticket} size={72} tickMs={15000} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <Card>
            <h3 className="font-medium mb-2">Description</h3>
            <p className="text-sm text-muted whitespace-pre-wrap">{ticket.description}</p>
            {ticket.attachment_path && (
              <p className="text-xs text-signal mt-3">📎 Attachment on file (visible to assigned staff)</p>
            )}
          </Card>

          {analysis && (
            <Card>
              <h3 className="font-medium mb-3">AI analysis</h3>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
                <div><p className="text-xs text-muted">Confidence</p><p className="font-mono">{Math.round(analysis.confidence_score * 100)}%</p></div>
                <div><p className="text-xs text-muted">Urgency</p><p className="font-mono">{Math.round(analysis.urgency_score * 100)}%</p></div>
                <div><p className="text-xs text-muted">Est. Resolution</p><p className="font-mono">{analysis.estimated_resolution_hours}h</p></div>
                <div><p className="text-xs text-muted">Similar Tickets</p><p className="font-mono">{analysis.similar_ticket_ids.length}</p></div>
              </div>
              {analysis.is_possible_duplicate && (
                <p className="text-xs text-amber mt-3">
                  ⚠ This looks similar to ticket #{analysis.duplicate_ticket_id} — possible duplicate.
                </p>
              )}
            </Card>
          )}

          <Card>
            <h3 className="font-medium mb-3">Activity</h3>
            <div className="space-y-3">
              {(history || []).map((h) => (
                <div key={h.id} className="flex gap-3 text-sm">
                  <div className="w-1.5 h-1.5 rounded-full bg-signal mt-1.5 shrink-0" />
                  <div>
                    <p className="text-primary">
                      {h.old_status ? `${h.old_status} → ${h.new_status}` : `Created (${h.new_status})`}
                    </p>
                    {h.note && <p className="text-muted text-xs">{h.note}</p>}
                    <p className="text-muted text-[11px]">{format(new Date(h.created_at), "dd MMM yyyy, HH:mm")}</p>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <h3 className="font-medium mb-3">Chat</h3>
            <div className="space-y-3 max-h-72 overflow-y-auto mb-3">
              {(messages || []).length === 0 && <p className="text-sm text-muted">No messages yet.</p>}
              {(messages || []).map((m) => (
                <div key={m.id} className={`text-sm ${m.sender_id === user?.id ? "text-right" : ""}`}>
                  <div
                    className={`inline-block px-3 py-2 rounded-lg max-w-[80%] ${
                      m.sender_id === user?.id ? "bg-signal/15 text-primary" : "bg-surface-2 text-primary"
                    }`}
                  >
                    {m.message}
                  </div>
                  <p className="text-[10px] text-muted mt-0.5">{format(new Date(m.created_at), "HH:mm")}</p>
                </div>
              ))}
            </div>
            {(isOwner || isAssignedEngineer || canManage) && (
              <form
                onSubmit={(e) => { e.preventDefault(); if (chatText.trim()) chatMutation.mutate(); }}
                className="flex gap-2"
              >
                <input
                  value={chatText}
                  onChange={(e) => setChatText(e.target.value)}
                  placeholder="Type a message…"
                  className="flex-1 bg-surface-2 border border-line rounded-lg px-3 py-2 text-sm focus:border-signal outline-none"
                />
                <button className="bg-signal text-void px-4 rounded-lg text-sm font-medium">Send</button>
              </form>
            )}
          </Card>
        </div>

        <div className="space-y-6">
          {isAssignedEngineer && ticket.status === "assigned" && (
            <Card>
              <h3 className="font-medium mb-3">Engineer actions</h3>
              <div className="space-y-2">
                <button
                  onClick={() => acceptMutation.mutate()}
                  className="w-full bg-mint/15 text-mint border border-mint/40 rounded-lg py-2 text-sm font-medium hover:bg-mint/25"
                >
                  Accept ticket
                </button>
                {!showReject ? (
                  <button
                    onClick={() => setShowReject(true)}
                    className="w-full bg-ember/10 text-ember border border-ember/30 rounded-lg py-2 text-sm font-medium hover:bg-ember/20"
                  >
                    Reject
                  </button>
                ) : (
                  <div className="space-y-2">
                    <textarea
                      value={rejectReason}
                      onChange={(e) => setRejectReason(e.target.value)}
                      placeholder="Reason for rejecting…"
                      rows={2}
                      className="w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-xs"
                    />
                    <button
                      onClick={() => rejectMutation.mutate()}
                      disabled={!rejectReason.trim()}
                      className="w-full bg-ember text-white rounded-lg py-2 text-sm font-medium disabled:opacity-50"
                    >
                      Confirm reject & reassign
                    </button>
                  </div>
                )}
              </div>
            </Card>
          )}

          {isAssignedEngineer && ticket.status === "in_progress" && (
            <Card>
              <h3 className="font-medium mb-3">Update status</h3>
              <textarea
                value={resolutionNote}
                onChange={(e) => setResolutionNote(e.target.value)}
                placeholder="Resolution note (used in knowledge base)…"
                rows={3}
                className="w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-xs mb-2"
              />
              <button
                onClick={() => statusMutation.mutate("resolved")}
                className="w-full bg-mint/15 text-mint border border-mint/40 rounded-lg py-2 text-sm font-medium hover:bg-mint/25"
              >
                Mark resolved
              </button>
            </Card>
          )}

          {isOwner && ticket.status === "resolved" && (
            <Card>
              <h3 className="font-medium mb-3">Close ticket</h3>
              <p className="text-xs text-muted mb-3">Confirm the issue is fixed to close this ticket.</p>
              <button
                onClick={() => closeMutation.mutate()}
                className="w-full bg-signal text-void rounded-lg py-2 text-sm font-medium"
              >
                Close ticket
              </button>
            </Card>
          )}

          {isOwner && ticket.status === "closed" && (
            <Card>
              <h3 className="font-medium mb-3">Rate this resolution</h3>
              <div className="flex gap-1 mb-3">
                {[1, 2, 3, 4, 5].map((n) => (
                  <button
                    key={n}
                    onClick={() => setFeedbackRating(n)}
                    className={`text-xl ${n <= feedbackRating ? "text-amber" : "text-muted"}`}
                  >
                    ★
                  </button>
                ))}
              </div>
              <textarea
                value={feedbackComment}
                onChange={(e) => setFeedbackComment(e.target.value)}
                placeholder="Optional comment…"
                rows={2}
                className="w-full bg-surface-2 border border-line rounded-lg px-3 py-2 text-xs mb-2"
              />
              <button
                onClick={() => feedbackMutation.mutate()}
                className="w-full bg-signal text-void rounded-lg py-2 text-sm font-medium"
              >
                Submit feedback
              </button>
            </Card>
          )}

          <Card>
            <h3 className="font-medium mb-3">Details</h3>
            <dl className="text-sm space-y-2">
              <div className="flex justify-between"><dt className="text-muted">Escalation</dt><dd className="capitalize">{ticket.escalation_level.replace("_", " ")}</dd></div>
              <div className="flex justify-between"><dt className="text-muted">Created</dt><dd>{format(new Date(ticket.created_at), "dd MMM, HH:mm")}</dd></div>
              {ticket.closed_at && <div className="flex justify-between"><dt className="text-muted">Closed</dt><dd>{format(new Date(ticket.closed_at), "dd MMM, HH:mm")}</dd></div>}
            </dl>
          </Card>
        </div>
      </div>
    </div>
  );
}
