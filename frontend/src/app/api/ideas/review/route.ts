const BACKEND_API_BASE_URL =
  process.env.BACKEND_API_BASE_URL ?? process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

type BackendError = {
  detail?: unknown;
};

function errorMessageFromPayload(payload: BackendError): string {
  if (typeof payload.detail === "string") {
    return payload.detail;
  }
  return "Idea review backend request failed.";
}

export async function POST(request: Request) {
  try {
    const token = new URL(request.url).searchParams.get("token") ?? "";
    const payload = await request.json();
    const backendPath = token ? `/ideas/review?token=${encodeURIComponent(token)}` : "/ideas/review";
    const response = await fetch(`${BACKEND_API_BASE_URL}${backendPath}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload),
      cache: "no-store"
    });
    const body = await response.json().catch(() => ({}));

    if (!response.ok) {
      return Response.json(
        {
          error: errorMessageFromPayload(body)
        },
        { status: response.status }
      );
    }

    return Response.json(body);
  } catch {
    return Response.json(
      {
        error: "Idea review backend is unreachable."
      },
      { status: 502 }
    );
  }
}
