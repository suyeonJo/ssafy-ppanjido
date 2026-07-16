// src/services/api.js
// 공통 fetch 래퍼. 모든 API 모듈이 이걸 통해 백엔드를 호출함.

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api";

export async function request(path, options = {}) {
  const response = await fetch(`${BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    ...options,
  });

  if (!response.ok) {
    // FastAPI 에러 형식: { detail: "..." }
    let detail = `요청 실패 (${response.status})`;
    try {
      const body = await response.json();
      if (body.detail) detail = body.detail;
    } catch {
      /* JSON이 아니면 기본 메시지 유지 */
    }
    throw new Error(detail);
  }

  // 204 No Content(삭제 성공 등)는 본문이 없으므로 json() 호출하면 안 됨
  if (response.status === 204) return null;

  return response.json();
}
