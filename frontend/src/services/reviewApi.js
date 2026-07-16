// src/services/reviewApi.js
import { request } from "./api";

/** 리뷰 목록. GET /places/{id}/reviews */
export async function fetchReviews(placeId) {
  return request(`/places/${placeId}/reviews`);
}

/** 리뷰 작성. POST /places/{id}/reviews */
export async function createReview(placeId, { authorName, password, rating, content }) {
  return request(`/places/${placeId}/reviews`, {
    method: "POST",
    body: JSON.stringify({ authorName, password, rating, content }),
  });
}

/** 리뷰 수정. PUT /places/{id}/reviews/{reviewId} — 비밀번호로 본인 확인 */
export async function updateReview(placeId, reviewId, { password, rating, content }) {
  return request(`/places/${placeId}/reviews/${reviewId}`, {
    method: "PUT",
    body: JSON.stringify({ password, rating, content }),
  });
}

/** 리뷰 삭제. DELETE /places/{id}/reviews/{reviewId}?password=... (성공 시 204) */
export async function deleteReview(placeId, reviewId, password) {
  return request(
    `/places/${placeId}/reviews/${reviewId}?password=${encodeURIComponent(password)}`,
    { method: "DELETE" },
  );
}
