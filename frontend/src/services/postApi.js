// src/services/postApi.js
// 커뮤니티 게시글/댓글 API. 백엔드 응답(camelCase)을 기존 템플릿 필드명으로 변환.

import { request } from "./api";

/** 서버 날짜(ISO) -> 화면 표기 "2026.07.15" */
function toDisplayDate(iso) {
  return iso ? iso.slice(0, 10).replaceAll("-", ".") : "";
}

/** 백엔드 PostListItem/PostDetail -> 프론트 post 형태 변환 */
export function toPost(post) {
  return {
    id: post.id,
    title: post.title,
    category: post.category,
    author: post.authorName,
    date: toDisplayDate(post.createdAt),
    comments: post.commentsCount,
    views: post.views,
    likes: post.likes,
    thumbnail: post.thumbnail ?? "🍞",
    content: post.content ?? "",
  };
}

/** 백엔드 CommentOut -> 프론트 comment 형태 변환 */
export function toComment(comment) {
  return {
    id: comment.id,
    postId: comment.postId,
    author: comment.authorName,
    content: comment.content,
    date: toDisplayDate(comment.createdAt),
  };
}

/**
 * 게시글 목록 (검색·카테고리·페이지네이션은 서버가 처리).
 * GET /posts?category=&keyword=&page=&per_page=
 */
export async function fetchPosts({ category, keyword, page = 1, perPage = 3 } = {}) {
  const params = new URLSearchParams({ page, per_page: perPage });
  if (category && category !== "전체") params.set("category", category);
  if (keyword) params.set("keyword", keyword);

  const data = await request(`/posts?${params}`);
  return {
    items: data.items.map(toPost),
    total: data.total,
    page: data.page,
    totalPages: data.totalPages,
  };
}

/** 게시글 상세. GET /posts/{id} — 서버가 조회수 +1 */
export async function fetchPost(postId) {
  const data = await request(`/posts/${postId}`);
  return toPost(data);
}

/** 게시글 작성. POST /posts */
export async function createPost({ authorName, password, title, category, content, thumbnail }) {
  const data = await request(`/posts`, {
    method: "POST",
    body: JSON.stringify({ authorName, password, title, category, content, thumbnail }),
  });
  return toPost(data);
}

/** 게시글 수정. PUT /posts/{id} — 비밀번호로 본인 확인 */
export async function updatePost(postId, { password, title, category, content, thumbnail }) {
  const data = await request(`/posts/${postId}`, {
    method: "PUT",
    body: JSON.stringify({ password, title, category, content, thumbnail }),
  });
  return toPost(data);
}

/** 게시글 삭제. DELETE /posts/{id}?password=... (성공 시 204) */
export async function deletePost(postId, password) {
  return request(`/posts/${postId}?password=${encodeURIComponent(password)}`, {
    method: "DELETE",
  });
}

/** 좋아요 +1. POST /posts/{id}/like */
export async function likePost(postId) {
  const data = await request(`/posts/${postId}/like`, { method: "POST" });
  return toPost(data);
}

/** 댓글 목록. GET /posts/{id}/comments */
export async function fetchComments(postId) {
  const data = await request(`/posts/${postId}/comments`);
  return data.map(toComment);
}

/** 댓글 작성. POST /posts/{id}/comments */
export async function createComment(postId, { authorName, password, content }) {
  const data = await request(`/posts/${postId}/comments`, {
    method: "POST",
    body: JSON.stringify({ authorName, password, content }),
  });
  return toComment(data);
}

/** 댓글 삭제. DELETE /posts/comments/{commentId}?password=... (성공 시 204) */
export async function deleteComment(commentId, password) {
  return request(`/posts/comments/${commentId}?password=${encodeURIComponent(password)}`, {
    method: "DELETE",
  });
}
