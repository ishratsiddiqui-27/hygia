// Demo-mode report storage. Reports are saved ONLY in this browser (localStorage) until the
// backend exists. Every report starts as "Under Review / Unverified".
// Backend needed (PROPOSED): POST /reports, GET /reports?mine=true

export interface LocalReport {
  id: string;
  restaurantId: string;
  restaurantName: string;
  description: string;
  observedOn: string | null;
  evidenceFileName: string | null;
  suggestedCategory: string | null;
  suggestedConfidence: number | null;
  status: "Under Review";
  verification: "Unverified";
  createdAt: string;
}

const KEY = "hygia.reports.v1";

export function loadReports(): LocalReport[] {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as LocalReport[]) : [];
  } catch {
    return [];
  }
}

export function saveReport(r: Omit<LocalReport, "id" | "status" | "verification" | "createdAt">): LocalReport {
  const report: LocalReport = {
    ...r,
    id: `LOCAL-${Date.now().toString(36).toUpperCase()}`,
    status: "Under Review",
    verification: "Unverified",
    createdAt: new Date().toISOString(),
  };
  try {
    localStorage.setItem(KEY, JSON.stringify([report, ...loadReports()]));
  } catch {
    /* storage unavailable: the report still shows on the confirmation screen */
  }
  return report;
}

export interface Classification {
  category: string | null;
  confidence: number;
}

/**
 * Machine assistance only. Calls POST {NEXT_PUBLIC_NLP_URL}/ml/classify when configured.
 * Returns null on any failure so the form keeps working without the service.
 * A predicted category is NOT proof that a complaint is genuine.
 */
export async function classifyComplaint(text: string): Promise<Classification | null> {
  const base = process.env.NEXT_PUBLIC_NLP_URL;
  if (!base) return null;
  try {
    const res = await fetch(`${base}/ml/classify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ complaint_text: text }),
    });
    if (!res.ok) return null;
    const data = (await res.json()) as {
      success: boolean;
      predicted_category: string | null;
      model_confidence: number;
    };
    if (!data.success) return null;
    return { category: data.predicted_category, confidence: data.model_confidence };
  } catch {
    return null;
  }
}